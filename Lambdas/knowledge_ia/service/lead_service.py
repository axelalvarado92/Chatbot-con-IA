def calcular_estado_lead(
    memory,
    required_fields,
    policy
):
    
    filled = sum(
        1
        for k in required_fields
        if memory.get(k)
    )

    base_complete = all(
        memory.get(field)
        for field in required_fields
    )


    if policy["auto_hot"]:
        new_status = "hot" if base_complete else "warm"
    else:
        if (
            (filled == len(required_fields) and memory.get("phone_contact") and policy["require_phone_for_hot"])
            or
            (base_complete and not policy["require_phone_for_hot"])
        ):
            new_status = "hot"
        elif base_complete:
            new_status = "warm"
        else:
            new_status = "cold"

    return new_status

def obtener_campos_faltantes(
    memory,
    required_fields,
    business_config
):

    last_intent = memory.get("last_intent")

    campos_rechazados = memory.get(
        "campos_rechazados",
        []
    )

    field_deferral = business_config.get(
        "field_deferral",
        {}
    )

    field_deferral_enabled = field_deferral.get(
        "enabled",
        False
    )

    deferral_rules = field_deferral.get(
        "rules",
        []
    )

    faltantes = []

    for campo in required_fields:

        # Si ya existe, no es faltante
        if memory.get(campo):
            continue

        # Si el usuario rechazó proporcionar este dato,
        # no volver a solicitarlo automáticamente
        if campo in campos_rechazados:
            continue

        # Verificar si existe una regla que postergue
        # temporalmente la solicitud de este campo
        if field_deferral_enabled:

            deferred = any(
                rule.get("field") == campo
                and (
                    not rule.get("intents")
                    or last_intent in rule.get("intents", [])
                )
                for rule in deferral_rules
            )

            if deferred:
                continue

        faltantes.append(campo)

    return required_fields, faltantes