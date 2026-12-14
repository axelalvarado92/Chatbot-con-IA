import requests
from service.helpers import formatear_historial


def construir_campos_bitrix(memory, crm_config):
    field_mapping = crm_config.get("field_mapping", {})
    value_mapping = crm_config.get("value_mapping", {})
    origin_mapping = crm_config.get("origin_mapping", {})

    fields = {}

    for memory_field, bitrix_field in field_mapping.items():
        value = memory.get(memory_field)

        if value is None or value == "":
            continue

        mapping = None

        if memory_field == "destination":
            mapping = value_mapping
        elif memory_field == "origin":
            mapping = origin_mapping

        if mapping:
            normalized_value = str(value).lower().strip()
            value = mapping.get(normalized_value)

            if value is None:
                continue

        fields[bitrix_field] = value

    phone = memory.get("phone_contact")

    if phone:
        fields["PHONE"] = [{
            "VALUE": phone,
            "VALUE_TYPE": "WORK"
        }]

    return fields


def enviar_lead_bitrix(
    memory,
    user_id,
    user_question,
    ai_response,
    new_status,
    business_config,
    BITRIX_WEBHOOK
):
    if new_status == "hot" and not memory.get("lead_sent") and BITRIX_WEBHOOK:

        crm_config = business_config.get(
            "crm",
            {}
        )

        fields = {
            "TITLE": f"{business_config['company_name']} - {user_id}",
            "DESCRIPTION": charla_texto,
            "COMMENTS": charla_texto
        }

        fields.update(
            construir_campos_bitrix(
                memory=memory,
                crm_config=crm_config
            )
        )

        if memory.get("budget_unknown"):
            fields["COMMENTS"] += "\n\nPresupuesto: NO DEFINIDO POR EL CLIENTE"

        bitrix_payload = {
            "fields": fields
        }

        try:
            res = requests.post(f"{BITRIX_WEBHOOK}crm.lead.add.json", json=bitrix_payload, timeout=15)
            new_id = res.json().get("result")
            if new_id:
                memory["lead_sent"] = True
                memory["lead_id"] = new_id
                memory["budget_unknown"] = False
                base_url = BITRIX_WEBHOOK.split('/crm.lead.add.json')[0]
                requests.post(
                    f"{base_url}/crm.timeline.comment.add.json",
                    json={
                        "fields": {
                            "ENTITY_ID": new_id,
                            "ENTITY_TYPE": "lead",
                            "COMMENT": charla_texto
                        }
                    }
                )
        except Exception as b_err:
            print(f"Error en comunicación con Bitrix: {b_err}")

    # 6. UPDATE SI EL LEAD YA EXISTE
    elif new_status == "hot" and memory.get("lead_id") and BITRIX_WEBHOOK:
        lead_id = memory.get("lead_id")
        temp_history = memory.get("history", []) + [
            {"user": user_question, "assistant": ai_response.get("answer")}
        ]
        charla_texto = formatear_historial(
            temp_history,
            business_config["assistant_name"]
        )
        
        try:
            requests.post(
                f"{BITRIX_WEBHOOK}crm.lead.update.json",
                json={
                    "id": lead_id,
                    "fields": construir_campos_bitrix(
                        memory=memory,
                        crm_config=business_config.get("crm", {})
                    )
                },
                timeout=10
            )
            base_url = BITRIX_WEBHOOK.split('/crm.lead.add.json')[0]
            requests.post(
                f"{base_url}/crm.timeline.comment.add.json",
                json={
                    "fields": {
                        "ENTITY_ID": lead_id,
                        "ENTITY_TYPE": "lead",
                        "COMMENT": f"NUEVO MENSAJE:\n{user_question}\n\nRespuesta IA:\n{ai_response.get('answer')}"
                    }
                },
                timeout=10
            )
        except Exception as e:
            print(f"Error actualizando lead: {e}")