import requests
from service.helpers import formatear_historial


def construir_campos_bitrix(memory, crm_config):
    field_mapping = crm_config.get("field_mapping", {})
    value_mapping = crm_config.get("value_mapping", {})
    origin_mapping = crm_config.get("origin", {})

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

    email = memory.get("email")

    if email:
        fields["EMAIL"] = [{
            "VALUE": email,
            "VALUE_TYPE": "WORK"
        }]

    return fields



def enviar_lead_bitrix(
    memory,
    user_id,
    user_question,
    ai_response,
    business_config,
    BITRIX_WEBHOOK
):
    if not BITRIX_WEBHOOK:
        return

    def post_bitrix(endpoint, payload, timeout):
        response = requests.post(
            f"{base_url}/{endpoint}",
            json=payload,
            timeout=timeout
        )

        response.raise_for_status()

        data = response.json()

        if not isinstance(data, dict):
            raise ValueError("Respuesta JSON inválida de Bitrix")

        if data.get("error"):
            raise RuntimeError(
                f"{data.get('error')}: "
                f"{data.get('error_description', 'Error desconocido')}"
            )

        result = data.get("result")

        if result is None or result is False or result == "":
            raise ValueError(
                f"Bitrix no devolvió un resultado válido: {endpoint}"
            )

        return result

    crm_config = business_config.get("crm", {})

    temp_history = memory.get("history", []) + [
        {
            "user": user_question,
            "assistant": ai_response.get("answer")
        }
    ]

    charla_texto = formatear_historial(
        temp_history,
        business_config["assistant_name"]
    )

    fields = construir_campos_bitrix(memory, crm_config)

    if memory.get("budget_unknown"):
        fields["COMMENTS"] = (
            fields.get("COMMENTS", "")
            + "\n\nPresupuesto: NO DEFINIDO POR EL CLIENTE"
        )

    base_url = BITRIX_WEBHOOK.rstrip("/")

    # CREAR LEAD
    if not memory.get("lead_id"):
        fields.update({
            "TITLE": f"{business_config['company_name']} - {user_id}",
            "DESCRIPTION": charla_texto,
            "COMMENTS": fields.get("COMMENTS", charla_texto)
        })

        try:
            lead_id = post_bitrix(
                "crm.lead.add.json",
                {"fields": fields},
                15
            )

            memory["lead_id"] = lead_id
            memory["lead_sent"] = True
            memory["budget_unknown"] = False

        except Exception as e:
            print(f"Error creando lead en Bitrix: {e}")
            return

        # COMENTARIO INICIAL: OPERACIÓN INDEPENDIENTE
        try:
            post_bitrix(
                "crm.timeline.comment.add.json",
                {
                    "fields": {
                        "ENTITY_ID": lead_id,
                        "ENTITY_TYPE": "lead",
                        "COMMENT": charla_texto
                    }
                },
                10
            )

        except Exception as e:
            print(f"Error agregando comentario inicial en Bitrix: {e}")

    # ACTUALIZAR LEAD
    else:
        lead_id = memory["lead_id"]

        try:
            post_bitrix(
                "crm.lead.update.json",
                {
                    "id": lead_id,
                    "fields": fields
                },
                15
            )

        except Exception as e:
            print(f"Error actualizando lead en Bitrix: {e}")

        # COMENTARIO: OPERACIÓN INDEPENDIENTE DE LA ACTUALIZACIÓN
        try:
            post_bitrix(
                "crm.timeline.comment.add.json",
                {
                    "fields": {
                        "ENTITY_ID": lead_id,
                        "ENTITY_TYPE": "lead",
                        "COMMENT": (
                            f"NUEVO MENSAJE:\n{user_question}"
                            f"\n\nRespuesta IA:\n{ai_response.get('answer')}"
                        )
                    }
                },
                10
            )

        except Exception as e:
            print(f"Error agregando comentario en Bitrix: {e}")
