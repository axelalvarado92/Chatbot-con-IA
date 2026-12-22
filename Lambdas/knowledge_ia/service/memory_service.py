from service.helpers import convert_decimals
from datetime import datetime

def obtener_memoria(
    table,
    user_id,
    business_config
):

    response = table.get_item(
        Key={"user_id": user_id}
    )

    lead_management = business_config.get(
            "lead_management",
            {}
        )

    lead_management_enabled = lead_management.get(
            "enabled",
            False
        )

    crm_config = business_config.get(
        "crm",
        {}
    )

    crm_enabled = crm_config.get(
        "enabled",
        False
    )
    
    business_rules = business_config.get(
        "business_rules",
        {}
    )
    
    budget_validation_enabled = business_rules.get(
        "budget_validation",
        False
    )

    rejection_config = business_config.get(
        "rejection_detection",
        {}
    )
    
    rejection_detection_enabled = rejection_config.get(
        "enabled",
        False
    )

    signal_tracking_config = business_config.get(
        "signal_tracking",
        {}
    )
    
    signal_tracking_enabled = signal_tracking_config.get(
        "enabled",
        False
    )

    if "Item" in response:
        memory = response["Item"]
        memory.setdefault("created_at", None)
        memory.setdefault("last_interaction", None)
        memory.setdefault("channel", None)
        memory.setdefault("conversation_partition", "ALL")
    
        user_type_config = business_config.get(
            "user_type_management",
            {}
        )
    
        if not user_type_config.get("enabled", False):
            memory.pop("user_type", None)
        
        if not lead_management_enabled:
            memory.pop("lead_status", None)

        if not budget_validation_enabled:
            memory.pop("budget_unknown", None)
            memory.pop("budget_status", None)

        if not rejection_detection_enabled:
            memory.pop("campos_rechazados", None)

        if signal_tracking_enabled:
            memory.setdefault("signals", {})
        else:
            memory.pop("signals", None)
    
        return memory

    required_fields = business_config.get(
        "required_fields",
        []
    )

    optional_fields = business_config.get(
        "optional_fields",
        []
    )

    memory = {
        "user_id": user_id,

        "history": [],

        "conversation_owner": "bot",
        "last_human_interaction": None,

        "user_type": None,
        "phone_contact": None,

        "name": None,

        "policy": None,
        "bot_disabled_until": None,

        "created_at": None,
        "last_interaction": None,
        "channel": None,
        "conversation_partition": "ALL",

    }

    if rejection_detection_enabled:
        memory["campos_rechazados"] = []

    if lead_management_enabled:
        memory["lead_status"] = "cold"

    if signal_tracking_enabled:
        memory["signals"] = {}

    if crm_enabled:
        memory["lead_sent"] = False
        memory["lead_id"] = None

    for campo in required_fields:
        memory[campo] = None

    for campo in optional_fields:
        if campo not in memory:
            memory[campo] = None

    return memory

def sincronizar_memoria(
    memory,
    extracted,
    required_fields,
    optional_fields,
    channel,
    ai_response=None,
    simulate=False
):

    print("=== SYNC INPUT ===", "extracted:", extracted, "ai_response:", ai_response)
    campos_memoria = required_fields.copy()

    for campo in optional_fields:
        if campo not in campos_memoria:
            campos_memoria.append(campo)

    if "phone_contact" not in campos_memoria:
        campos_memoria.append("phone_contact")

    for key in campos_memoria:
        val = extracted.get(key)
        if val and str(val).lower() not in ["null", "none"]:
            if key == "phone_contact" and channel == "whatsapp":
                continue
            memory[key] = val
    
    # Leer inteligencia del modelo desde ai_response (ahora limpio, no desde extracted)
    if ai_response:

        if ai_response.get("intent"):
            memory["last_intent"] = ai_response["intent"]

        if ai_response.get("confidence"):
            memory["last_confidence"] = ai_response["confidence"]

        if ai_response.get("user_type"):
           memory["user_type"] = ai_response["user_type"]

        if ai_response.get("next_action"):
            memory["last_next_action"] = ai_response["next_action"]

        if (
            ai_response.get("next_action") == "derivar_humano"
            and not simulate
        ):
            memory["conversation_owner"] = "human"
            memory["last_human_interaction"] = datetime.utcnow().isoformat()

        if ai_response.get("reasoning"):
            memory["last_reasoning"] = ai_response["reasoning"]    
    
    # Guardar historial de next_actions para detectar ciclos (opcional pero útil)
        if "next_actions_history" not in memory:
            memory["next_actions_history"] = []
        if memory.get("last_next_action"):
            memory["next_actions_history"].append(memory["last_next_action"])
            memory["next_actions_history"] = memory["next_actions_history"][-10:]

    return memory

def guardar_memoria(
    table,
    memory,
    user_question,
    ai_response,
    new_status,
    channel
):

    now = datetime.utcnow().isoformat()

    if not memory.get("created_at"):
        memory["created_at"] = now

    memory["last_interaction"] = now
    memory["channel"] = channel
    memory["conversation_partition"] = "ALL"

    if new_status is not None:
        memory["lead_status"] = new_status

    history = memory.get("history", [])

    history.append({
        "user": user_question,
        "assistant": ai_response.get("answer", "")
    })

    memory["history"] = history[-20:]

    table.put_item(
        Item=convert_decimals(memory)
    )