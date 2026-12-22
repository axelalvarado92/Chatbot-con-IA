
import sys
from pathlib import Path

# Permitir importar los servicios de la Lambda
PROJECT_PATH = Path(__file__).resolve().parent
sys.path.insert(0, str(PROJECT_PATH))

from service.completion_service import calcular_completitud


BUSINESS_CONFIG = {
    "field_deferral": {
        "enabled": True,
        "rules": [
            {
                "field": "date",
                "intents": ["consultar_disponibilidad"]
            },
            {
                "field": "budget",
                "intents": ["consultar_precio"]
            }
        ]
    }
}


def run_test(name, memory, required_fields, business_config, expected):
    result = calcular_completitud(
        memory=memory,
        required_fields=required_fields,
        business_config=business_config
    )

    actual = result.get("completion", {})

    if actual == expected:
        print(f"PASS: {name}")
        return True

    print(f"FAIL: {name}")
    print(f"  Esperado: {expected}")
    print(f"  Obtenido: {actual}")
    return False


def main():

    results = []

    # 1. Todos los campos completos
    results.append(run_test(
        "Todos los campos completos",
        {
            "destination": "Italia",
            "people": 2,
            "date": "2027-05",
            "budget": 3000
        },
        ["destination", "people", "date", "budget"],
        BUSINESS_CONFIG,
        {
            "status": "complete",
            "missing_fields": [],
            "rejected_fields": [],
            "deferred_fields": []
        }
    ))

    # 2. Campos faltantes
    results.append(run_test(
        "Campos faltantes",
        {
            "destination": "Italia",
            "people": 2
        },
        ["destination", "people", "date", "budget"],
        BUSINESS_CONFIG,
        {
            "status": "incomplete",
            "missing_fields": ["date", "budget"],
            "rejected_fields": [],
            "deferred_fields": []
        }
    ))

    # 3. Campo rechazado
    results.append(run_test(
        "Campo rechazado",
        {
            "destination": "Italia",
            "campos_rechazados": ["budget"]
        },
        ["destination", "budget"],
        BUSINESS_CONFIG,
        {
            "status": "incomplete",
            "missing_fields": ["budget"],
            "rejected_fields": ["budget"],
            "deferred_fields": []
        }
    ))

    # 4. Campo postergado según última intención
    results.append(run_test(
        "Campo postergado",
        {
            "destination": "Italia",
            "last_intent": "consultar_disponibilidad"
        },
        ["destination", "date"],
        BUSINESS_CONFIG,
        {
            "status": "incomplete",
            "missing_fields": ["date"],
            "rejected_fields": [],
            "deferred_fields": ["date"]
        }
    ))

    # 5. La intención no coincide con la regla
    results.append(run_test(
        "Intención no coincide con postergación",
        {
            "destination": "Italia",
            "last_intent": "consultar_precio"
        },
        ["destination", "date"],
        BUSINESS_CONFIG,
        {
            "status": "incomplete",
            "missing_fields": ["date"],
            "rejected_fields": [],
            "deferred_fields": []
        }
    ))

    # 6. Postergación deshabilitada
    disabled_deferral_config = {
        "field_deferral": {
            "enabled": False,
            "rules": BUSINESS_CONFIG["field_deferral"]["rules"]
        }
    }

    results.append(run_test(
        "Postergación deshabilitada",
        {
            "destination": "Italia",
            "last_intent": "consultar_disponibilidad"
        },
        ["destination", "date"],
        disabled_deferral_config,
        {
            "status": "incomplete",
            "missing_fields": ["date"],
            "rejected_fields": [],
            "deferred_fields": []
        }
    ))

    # 7. Campo rechazado y postergado simultáneamente
    results.append(run_test(
        "Campo rechazado y postergado",
        {
            "destination": "Italia",
            "last_intent": "consultar_disponibilidad",
            "campos_rechazados": ["date"]
        },
        ["destination", "date"],
        BUSINESS_CONFIG,
        {
            "status": "incomplete",
            "missing_fields": ["date"],
            "rejected_fields": ["date"],
            "deferred_fields": ["date"]
        }
    ))

    # 8. Rechazo de un campo que ya tiene valor
    results.append(run_test(
        "Rechazo de campo ya completado",
        {
            "destination": "Italia",
            "date": "2027-05",
            "campos_rechazados": ["date"]
        },
        ["destination", "date"],
        BUSINESS_CONFIG,
        {
            "status": "complete",
            "missing_fields": [],
            "rejected_fields": [],
            "deferred_fields": []
        }
    ))

    # 9. Sin configuración de postergación
    results.append(run_test(
        "Sin configuración de postergación",
        {
            "destination": "Italia",
            "last_intent": "consultar_disponibilidad"
        },
        ["destination", "date"],
        {},
        {
            "status": "incomplete",
            "missing_fields": ["date"],
            "rejected_fields": [],
            "deferred_fields": []
        }
    ))

    # 10. Sin campos obligatorios
    results.append(run_test(
        "Sin campos obligatorios",
        {},
        [],
        BUSINESS_CONFIG,
        {
            "status": "complete",
            "missing_fields": [],
            "rejected_fields": [],
            "deferred_fields": []
        }
    ))

    passed = sum(results)
    total = len(results)

    print(f"\nResultado: {passed}/{total} pruebas correctas")

    if passed != total:
        sys.exit(1)


if __name__ == "__main__":
    main()
