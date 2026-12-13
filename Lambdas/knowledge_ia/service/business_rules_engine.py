from service.helpers import evaluar_presupuesto

def aplicar_reglas_negocio(
    memory,
    ai_response,
    policy,
    user_question,
    business_config,
    channel,
):

    rules = business_config.get(
        "business_rules",
        {}
    )

    if rules.get("budget_validation", False):

        memory = aplicar_reglas_presupuesto(
            memory=memory,
            ai_response=ai_response,
            policy=policy,
            user_question=user_question,
            rules=rules,
            channel=channel,
        )

    return memory
    
def aplicar_reglas_presupuesto(
    memory,
    ai_response,
    policy,
    user_question,
    rules,
    channel,
):

    evaluation = rules.get(
        "budget_evaluation",
        {}
    )

    decimal_separator=evaluation.get(
        "decimal_separator",
        "."
    )

    amount_field = evaluation.get(
        "amount_field",
        "budget"
    )

    reference_field = evaluation.get(
        "reference_field"
    )

    quantity_field = evaluation.get(
        "quantity_field"
    )

    required_context_fields = evaluation.get(
        "required_context_fields",
        []
    )

    reference_values = evaluation.get(
        "reference_values",
        {}
    )

    thresholds = evaluation.get(
        "thresholds",
        {}
    )

    amount = memory.get(amount_field)

    amount_missing = (
        amount is None
        or (
            isinstance(amount, str)
            and not amount.strip()
        )
    )

    reference = (
        memory.get(reference_field)
        if reference_field
        else None
    )

    quantity = (
        memory.get(quantity_field)
        if quantity_field
        else None
    )

    context_complete = all(
        memory.get(field)
        for field in required_context_fields
    )

    if not amount_missing:
        memory["budget_unknown"] = False

    puede_pedir_telefono = (
        policy.get("ask_phone", False)
        and channel != "whatsapp"
    )

    texto_normalizado = user_question.lower().strip()

    if (
        context_complete
        and amount_missing
        and texto_normalizado in [
            "no se",
            "no sé",
            "nose",
            "ni idea",
            "desconozco",
            "no lo se",
            "no lo sé"
        ]
    ):
        memory["budget_unknown"] = True

    memory["budget_status"] = evaluar_presupuesto(
        amount=amount,
        reference=reference,
        quantity=quantity,
        reference_values=reference_values,
        thresholds=thresholds,
        decimal_separator=decimal_separator
    )

    print("IMPORTE:", amount)
    print("REFERENCIA:", reference)
    print("CANTIDAD:", quantity)
    print("BUDGET STATUS:", memory.get("budget_status"))
    print("BUDGET UNKNOWN:", memory.get("budget_unknown"))

    responses = rules.get(
        "budget_responses",
        {}
    )

    if (
        context_complete
        and memory.get("budget_unknown")
        and puede_pedir_telefono
        and not memory.get("phone_contact")
    ):
        answer = responses.get("unknown")

        if answer:
            ai_response["answer"] = answer

        ai_response["next_action"] = "request_phone"

    elif (
        memory.get("budget_unknown")
        and memory.get("phone_contact")
    ):
        answer = responses.get(
            "unknown_contact_received"
        )

        if answer:
            ai_response["answer"] = answer

        ai_response["next_action"] = "derivar_humano"

    elif (
        memory.get("budget_status") == "low"
        and context_complete
        and puede_pedir_telefono
        and not memory.get("phone_contact")
    ):
        answer = responses.get("low")

        if answer:
            ai_response["answer"] = answer

        ai_response["next_action"] = "request_phone"

    elif (
        memory.get("budget_status") == "low"
        and memory.get("phone_contact")
    ):
        answer = responses.get(
            "low_contact_received"
        )

        if answer:
            ai_response["answer"] = answer

        ai_response["next_action"] = "derivar_humano"

    return memory

 
