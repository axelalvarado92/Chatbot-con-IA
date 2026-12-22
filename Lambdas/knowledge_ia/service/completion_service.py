
def calcular_completitud(
    memory,
    required_fields,
    business_config
):
    campos_rechazados = memory.get(
        "campos_rechazados",
        []
    )

    last_intent = memory.get("last_intent")

    field_deferral = business_config.get(
        "field_deferral",
        {}
    )

    deferral_enabled = field_deferral.get(
        "enabled",
        False
    )

    deferral_rules = field_deferral.get(
        "rules",
        []
    )

    missing_fields = [
        field
        for field in required_fields
        if not memory.get(field)
    ]

    rejected_fields = [
        field
        for field in missing_fields
        if field in campos_rechazados
    ]

    deferred_fields = []

    if deferral_enabled:
        for field in missing_fields:
            deferred = any(
                rule.get("field") == field
                and (
                    not rule.get("intents")
                    or last_intent in rule.get("intents", [])
                )
                for rule in deferral_rules
            )

            if deferred:
                deferred_fields.append(field)

    memory["completion"] = {
        "status": (
            "complete"
            if not missing_fields
            else "incomplete"
        ),
        "missing_fields": missing_fields,
        "rejected_fields": rejected_fields,
        "deferred_fields": deferred_fields
    }

    return memory
