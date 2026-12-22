from service.memory_service import sincronizar_memoria
from service.business_rules_engine import aplicar_reglas_negocio
from service.completion_service import calcular_completitud



def _actualizar_senales(memory, ai_response, business_config):
    signal_tracking = business_config.get("signal_tracking", {})

    if not signal_tracking.get("enabled", False):
        return memory

    if not isinstance(ai_response, dict):
        raise ValueError("AI response debe ser un objeto")

    lead_scoring = business_config.get("lead_scoring", {})
    signals_config = lead_scoring.get("signals", {})

    if not isinstance(signals_config, dict):
        raise ValueError("La configuración de señales debe ser un objeto")

    detected_signals = ai_response.get("detected_signals", {})
    reset_signals = ai_response.get("reset_signals", [])

    if not isinstance(detected_signals, dict):
        raise ValueError("detected_signals debe ser un objeto")

    if not isinstance(reset_signals, list):
        raise ValueError("reset_signals debe ser una lista")

    # Validar los tipos de los IDs antes de comparar las estructuras.
    if not all(isinstance(signal_id, str) for signal_id in reset_signals):
        raise ValueError("Todos los elementos de reset_signals deben ser strings")
    
    # Validar que no haya IDs duplicados entre ambas operaciones.
    duplicated_ids = set(detected_signals) & set(reset_signals)

    if duplicated_ids:
        raise ValueError(
            f"Una señal no puede actualizarse y reiniciarse simultáneamente: "
            f"{sorted(duplicated_ids)}"
        )

    # Validar todas las detecciones antes de modificar la memoria.
    for signal_id, value in detected_signals.items():
        signal_config = signals_config.get(signal_id)

        if not isinstance(signal_id, str) or not signal_config:
            raise ValueError(f"Señal no configurada: {signal_id}")

        detection_enabled = signal_config.get(
            "detection", {}
        ).get("enabled", False)

        persistence_config = signal_config.get("persistence", {})
        persistence_enabled = persistence_config.get("enabled", False)

        if not detection_enabled or not persistence_enabled:
            raise ValueError(
                f"La señal no tiene detección y persistencia habilitadas: {signal_id}"
            )

        if value is not None and not isinstance(value, bool):
            raise ValueError(
                f"Valor inválido para la señal {signal_id}: {value}"
            )

    # Validar todos los reinicios antes de modificar la memoria.
    for signal_id in reset_signals:
        if not isinstance(signal_id, str):
            raise ValueError(f"ID inválido en reset_signals: {signal_id}")

        signal_config = signals_config.get(signal_id)

        if not signal_config:
            raise ValueError(f"Señal no configurada para reset: {signal_id}")

        persistence_config = signal_config.get("persistence", {})

        if (
            not signal_config.get("detection", {}).get("enabled", False)
            or not persistence_config.get("enabled", False)
            or not persistence_config.get("allow_reset", False)
        ):
            raise ValueError(
                f"La señal no permite reinicio: {signal_id}"
            )

    # Comprobar la memoria antes de aplicar cambios.
    memory_signals = memory.get("signals")

    if memory_signals is None:
        memory_signals = {}
    elif not isinstance(memory_signals, dict):
        raise ValueError("memory['signals'] debe ser un objeto")

    # Aplicar los cambios únicamente después de validar todo.
    for signal_id, value in detected_signals.items():
        if value is not None:
            memory_signals[signal_id] = value

    for signal_id in reset_signals:
        memory_signals[signal_id] = None

    memory["signals"] = memory_signals

    return memory



def actualizar_memoria(
    memory,
    extracted,
    user_question,
    ai_response,
    required_fields,
    policy,
    channel,
    business_config,
    simulate=False
):

    optional_fields = business_config.get(
        "optional_fields",
        []
    )

    print(
        "=== DATOS EXTRAIDOS ANTES DE SYNC ===",
        extracted
    )

    memory = sincronizar_memoria(
        memory=memory,
        extracted=extracted,
        required_fields=required_fields,
        optional_fields=optional_fields,
        channel=channel,
        ai_response=ai_response,
        simulate=simulate
    )

    memory = _actualizar_senales(
        memory=memory,
        ai_response=ai_response,
        business_config=business_config
    )

    memory = aplicar_reglas_negocio(
        memory=memory,
        ai_response=ai_response,
        policy=policy,
        user_question=user_question,
        business_config=business_config,
        channel=channel,
    )

    memory = calcular_completitud(
        memory=memory,
        required_fields=required_fields,
        business_config=business_config
    )

    return memory