import re

from decimal import Decimal
# --- UTILIDADES ---

def convert_decimals(obj):
    if isinstance(obj, list): return [convert_decimals(i) for i in obj]
    elif isinstance(obj, dict): return {k: convert_decimals(v) for k, v in obj.items()}
    elif isinstance(obj, Decimal): return int(obj) if obj % 1 == 0 else float(obj)
    return obj

def extraer_telefono(texto):

    patron = r'(\+?\d[\d\s\-\(\)]{7,20}\d)'

    match = re.search(patron, texto)

    if match:
        return match.group(1)

    return None

def normalizar_extracciones(
    extracted,
    user_question
):

    print(
        f"=== NORMALIZAR input: "
        f"extracted={extracted}, "
        f"question={user_question}"
    )

    telefono = extraer_telefono(
        user_question
    )

    if telefono:
        extracted["phone_contact"] = telefono

    print(
        f"=== NORMALIZAR output: "
        f"extracted={extracted}"
    )

    return extracted



def evaluar_presupuesto(
    amount,
    reference,
    quantity,
    reference_values,
    thresholds,
    decimal_separator="."
):
    if amount is None:
        return None

    try:
        thousands_separator = (
            "," if decimal_separator == "." else "."
        )
        
        amount_clean = re.sub(
            rf"[^\d{re.escape(decimal_separator)}-]",
            "",
            str(amount)
        )
        
        amount_clean = amount_clean.replace(
            thousands_separator,
            ""
        )
        
        amount_clean = amount_clean.replace(
            decimal_separator,
            "."
        )

        amount_value = float(amount_clean)

        reference_value = reference_values.get(
            str(reference).lower().strip()
        )

        if reference_value is None:
            return None

        if quantity is not None:
            reference_value *= float(quantity)

        if amount_value < reference_value * thresholds.get(
            "low_below_ratio",
            1.0
        ):
            return "low"

        elif amount_value < reference_value * thresholds.get(
            "adjusted_below_ratio",
            1.3
        ):
            return "adjusted"

        return "good"

    except (ValueError, TypeError) as e:
        print(f"ERROR EVALUANDO PRESUPUESTO: {e}")
        return None

    

def formatear_historial(history, assistant_name="Asistente"):
    if not history:
        return "No hay historial previo."

    texto = f"--- CONVERSACIÓN CON IA {assistant_name.upper()} ---\n"

    for msg in history:
        u = msg.get('user', 'Usuario')
        a = msg.get('assistant', assistant_name)

        texto += f"Cliente: {u}\n"
        texto += f"Asistente: {a}\n"
        texto += "----------------\n"

    return texto