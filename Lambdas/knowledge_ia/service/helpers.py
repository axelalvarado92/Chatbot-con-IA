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


def calcular_estado_presupuesto(
    destination,
    people,
    budget,
    budget_ranges
):

    if not destination or not people or not budget:
        return None

    try:

        print(f"Destino recibido: {destination}")
        print(f"Personas recibidas: {people}")
        print(f"Budget recibido: {budget}")

        destino = str(destination).lower().strip()

        budget_clean = re.sub(
            r"[^\d]",
            "",
            str(budget)
        )

        presupuesto_total = float(budget_clean)

        viajeros = int(people)

        minimo_persona = budget_ranges.get(destino)

        if not minimo_persona:
            return None

        minimo_total = minimo_persona * viajeros

        print(f"Presupuesto limpio: {presupuesto_total}")
        print(f"Minimo requerido: {minimo_total}")

        if presupuesto_total < minimo_total:
            return "low"

        elif presupuesto_total < minimo_total * 1.3:
            return "adjusted"

        else:
            return "good"

    except Exception as e:
        print(f"ERROR PRESUPUESTO: {e}")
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