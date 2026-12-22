import json

def construir_datos_obtenidos(memory, required_fields):

    lineas = []

    for campo in required_fields:

        valor = memory.get(campo)

        if valor:
            lineas.append(f"{campo}: {valor}")

    if not lineas:
        return "Ningún dato obtenido todavía."

    return "\n".join(lineas)

def construir_datos_faltantes(faltantes):

    if not faltantes:
        return "No faltan datos."

    return "\n".join(f"- {campo}" for campo in faltantes)

def construir_secciones_prompt(prompt_config):
    secciones = []
    
    for clave, valor in prompt_config.items():
        # Solo procesar listas de strings puros
        if not isinstance(valor, list):
            continue
        if not all(isinstance(v, str) for v in valor):
            continue
        
        titulo = clave.replace("_", " ").upper()
        contenido = "\n".join(valor)
        secciones.append(f"{titulo}:\n{contenido}\n")
    
    return "\n".join(secciones)

def construir_system_prompt(
    prompt_config,
    agency_knowledge,
    safe_memory,
    datos_obtenidos,
    datos_faltantes,
    memory,
    json_extraccion,
    user_type_config,
    channel,
    budget_validation_enabled=False,
):

    # 1. Armar textos de intenciones y acciones
    intents = prompt_config.get("intents", {})
    next_actions = prompt_config.get("next_actions", {})
    intent_behavior = prompt_config.get("intent_behavior", {})
    handoff_rules = prompt_config.get("handoff_rules",[])
    user_types = user_type_config.get("types",[])
    
    intents_text = "\n".join([f'- {k}: {v}' for k, v in intents.items()])
    next_actions_text = "\n".join([f'- {k}: {v}' for k, v in next_actions.items()])
    intent_behavior_text = "\n".join([f"- {k}: {v}" for k, v in intent_behavior.items()])
    handoff_rules_text = "\n".join(f"- {rule}"for rule in handoff_rules)
    user_types_text = "\n".join(f"- {tipo}"for tipo in user_types)
    

    # 2. Armar ejemplos para el prompt
    ejemplos_raw = prompt_config.get("examples", [])
    ejemplos_texto = ""
    
    if ejemplos_raw:
        lineas = ["EJEMPLOS DE RESPUESTAS ESPERADAS:"]
        for i, ex in enumerate(ejemplos_raw, 1):
            resp = ex.get("response", {})
            lineas.append(f"\nEjemplo {i}:")
            lineas.append(f'  Usuario: "{ex.get("user", "")}"')
            lineas.append(f'  → Respuesta: "{resp.get("answer", "")}"')
            lineas.append(f'  → Intent: {resp.get("intent", "")}')
            lineas.append(f'  → Next_action: {resp.get("next_action", "")}')
            lineas.append(f'  → Extracted_data: {json.dumps(resp.get("extracted_data", {}), ensure_ascii=False)}')
        ejemplos_texto = "\n".join(lineas) + "\n\n"

    # 3. Armar el resto de secciones
    secciones_prompt = construir_secciones_prompt(prompt_config)

    budget_context = ""

    if budget_validation_enabled:
        budget_context = (
            f"ESTADO PRESUPUESTO:\n"
            f"{memory.get('budget_status')}\n"
        )

    return f"""
CONOCIMIENTO DEL NEGOCIO:
{agency_knowledge}

{prompt_config["assistant_role"]}

MEMORIA CLIENTE:
{safe_memory}

TIPOS DE USUARIO CONFIGURADOS:
{user_types_text}

DATOS YA OBTENIDOS:
{datos_obtenidos}

INFORMACIÓN QUE AÚN NO TENEMOS (contexto de referencia):
{datos_faltantes}

{budget_context}

CANAL ACTUAL:
{channel}

INTENCIONES POSIBLES DEL USUARIO:
{intents_text}

COMPORTAMIENTO SEGÚN INTENCIÓN:
{intent_behavior_text}

ACCIONES POSIBLES PARA TU SIGUIENTE PASO:
{next_actions_text}

REGLAS DE DERIVACIÓN HUMANA:
{handoff_rules_text}

INSTRUCCIÓN CRÍTICA:
Antes de responder, clasificá la intención del último mensaje del usuario.
Elegí la acción que debe seguir tu respuesta. 
Si el usuario está consultando (no proporcionando datos), tu acción debe ser INFORMATIVA, no extractiva.
Si el usuario rechazó dar un dato, no insistas con el mismo tema.
Nunca pidas un dato que ya figure en "DATOS YA OBTENIDOS".

REGLA DE CANAL:
El canal actual es: {channel}

Si el canal es WhatsApp:
- Si el CANAL ACTUAL es whatsapp, nunca elijas request_phone.
- Si la conversación requiere intervención humana, seleccioná derivar_humano.
- En WhatsApp el chat_id ya identifica la conversación y el asesor puede continuar desde el CRM.

{secciones_prompt}

{ejemplos_texto}
RESPONDE SIEMPRE EN JSON:
{json_extraccion}
"""


def construir_json_extraccion(
    prompt_config,
    required_fields,
    optional_fields,
    user_type_config,
    field_definitions,
    lead_scoring,
    signal_tracking
):

    # Construir extracted_data según los campos configurados
    extracted = {
        campo: None
        for campo in required_fields
    }

    for campo in optional_fields:
        if campo not in extracted:
            extracted[campo] = None

    # Obtener las opciones válidas de conversación
    intents = list(prompt_config.get("intents", {}).keys())
    next_actions = list(prompt_config.get("next_actions", {}).keys())

    intents_str = (
        " | ".join(intents)
        if intents
        else "proporcionar_dato | consultar | rechazar"
    )

    next_actions_str = (
        " | ".join(next_actions)
        if next_actions
        else "continue_collecting | ask_destination"
    )

    # Configuración de tipos de usuario
    user_types = user_type_config.get("types", [])

    user_types_str = (
        " | ".join(user_types)
        if user_types
        else "null"
    )

    user_type_instruction = (
        f"Clasificá al usuario solamente si corresponde a uno de estos tipos: {user_types_str}"
        if user_type_config.get("enabled", False)
        else "No clasifiques al usuario; devolvé null."
    )

    # Obtener señales comerciales habilitadas
    signal_tracking_enabled = signal_tracking.get(
        "enabled",
        False
    )

    signals_config = lead_scoring.get("signals", {})

    enabled_signals = {
        signal_id: signal_config
        for signal_id, signal_config in signals_config.items()
        if (
            signal_tracking_enabled
            and signal_config.get("detection", {}).get("enabled", False)
        )
    }

    detected_signals_template = {
        signal_id: None
        for signal_id in enabled_signals
    }

    # Construir estructura de respuesta
    schema = {
        "answer": "Tu respuesta conversacional para el usuario.",
        "extracted_data": extracted,
        "detected_signals": detected_signals_template,
        "intent": f"Una de: {intents_str}",
        "user_type": user_type_instruction,
        "confidence": "high | low",
        "next_action": f"Una de: {next_actions_str}",
        "reasoning": "Breve explicación de por qué elegiste esta intención y acción.",
        "reset_signals": [],
    }

    # Instrucciones semánticas para extraer cada campo
    field_instructions = []

    for campo in extracted:
        definition = field_definitions.get(campo, {})

        description = definition.get("description", "")
        extraction_instructions = definition.get(
            "extraction_instructions",
            ""
        )

        instruction = (
            extraction_instructions
            if extraction_instructions
            else description
        )

        field_instructions.append(
            f"- {campo}: {description}\n"
            f"  Instrucción: {instruction}"
        )

    # Instrucciones para detectar señales comerciales
    signal_instructions = []

    for signal_id, signal_config in enabled_signals.items():
        description = signal_config.get("description", "")

        detection_instructions = signal_config.get(
            "detection",
            {}
        ).get("instructions", "")

        signal_instructions.append(
            f"- {signal_id}: {description}\n"
            f"  Instrucción: {detection_instructions}"
        )

    # Construir instrucciones adicionales al contrato JSON
    instructions = [
        "ESTRUCTURA DE RESPUESTA JSON:",
        json.dumps(schema, indent=2, ensure_ascii=False),
        "",
        "INSTRUCCIONES DE EXTRACCIÓN DE DATOS:",
        "\n".join(field_instructions) if field_instructions else "No hay campos configurados.",
        "",
        "INSTRUCCIONES DE DETECCIÓN DE SEÑALES COMERCIALES:",
        "\n".join(signal_instructions) if signal_instructions else "No hay señales comerciales habilitadas.",
        "",
        "REGLAS PARA detected_signals:",
        "- Cada señal configurada admite únicamente true, false o null.",
        "- true significa que la señal está confirmada.",
        "- false significa que existe evidencia suficiente para descartarla.",
        "- null significa que no hay información suficiente y no modifica el estado anterior.",
        "- Incluí únicamente señales cuyo estado haya cambiado o pueda determinarse con evidencia suficiente.",
        "- Omití las señales sin información suficiente o sin cambios.",
        "- No inventes señales ni utilices IDs que no estén configurados.",
        "- No calcules puntajes ni determines lead_status."

        "REGLAS PARA reset_signals:",
        "- reset_signals debe ser una lista de IDs de señales.",
        "- Incluí una señal únicamente cuando el usuario retracte o corrija explícitamente información anterior.",
        "- No reinicies señales por falta de información, cambio de tema o ausencia de respuesta.",
        "- Solo podés reiniciar señales configuradas con persistence.allow_reset=true.",
        "- Una señal no puede aparecer simultáneamente en detected_signals y reset_signals.",
        "- Si no corresponde reiniciar ninguna señal, devolvé una lista vacía.",
    ]

    return "\n".join(instructions)
