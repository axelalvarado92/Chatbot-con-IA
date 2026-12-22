from datetime import datetime, timezone


def _tiene_valor(memory, field):
    value = memory.get(field)

    if value is None:
        return False

    if isinstance(value, str) and not value.strip():
        return False

    return True


def evaluar_elegibilidad_crm(memory, channel, crm_config):
    if not crm_config.get("enabled", False):
        memory.pop("crm_eligibility", None)
        return None
    
    eligibility_config = crm_config.get("eligibility", {})
    
    if not eligibility_config.get("enabled", False):
        memory.pop("crm_eligibility", None)
        return None

    channel_config = eligibility_config.get(
        "by_channel", {}
    ).get(channel)

    if not isinstance(channel_config, dict):
        result = {
            "eligible": False,
            "channel": channel,
            "missing_requirements": ["channel_not_configured"],
            "evaluated_at": datetime.now(timezone.utc).isoformat()
        }

        memory["crm_eligibility"] = result
        return result

    all_of = channel_config.get("all_of", [])
    any_of = channel_config.get("any_of", [])

    missing_requirements = []

    for field in all_of:
        if not _tiene_valor(memory, field):
            missing_requirements.append(field)

    if any_of and not any(
        _tiene_valor(memory, field)
        for field in any_of
    ):
        missing_requirements.append({
            "type": "any_of",
            "fields": any_of
        })

    result = {
        "eligible": not missing_requirements,
        "channel": channel,
        "missing_requirements": missing_requirements,
        "evaluated_at": datetime.now(timezone.utc).isoformat()
    }

    memory["crm_eligibility"] = result

    return result
