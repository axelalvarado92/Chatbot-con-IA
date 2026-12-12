from service.memory_service import obtener_memoria


def detectar_rechazos(user_question, memory, business_config):

    rejection_config = business_config.get(
        "rejection_detection",
        {}
    )

    if not rejection_config.get("enabled", False):
        return memory

    texto = user_question.lower().strip()

    campos_rechazados = memory.setdefault(
        "campos_rechazados",
        []
    )

    ultima_intent = memory.get("last_intent")

    for rule in rejection_config.get("rules", []):

        field = rule.get("field")
        phrases = rule.get("phrases", [])
        intents = rule.get("intents", [])

        # Si la regla requiere una intención específica,
        # verificar que coincida con la última intención
        if intents and ultima_intent not in intents:
            continue

        # Detectar si alguna frase coincide con el mensaje
        if any(phrase in texto for phrase in phrases):

            if field not in campos_rechazados:
                campos_rechazados.append(field)

    return memory


def preparar_contexto_usuario(
    table,
    user_id,
    user_question,
    business_config
):

    memory = obtener_memoria(
        table,
        user_id,
        business_config
    )

    memory = detectar_rechazos(
        user_question,
        memory,
        business_config
    )

    return memory