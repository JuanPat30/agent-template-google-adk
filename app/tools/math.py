def sum_two_numbers(a: float, b: float, tool_context=None) -> float:
    """Suma dos números y devuelve el resultado como float.

    Args:
        a: Primer número.
        b: Segundo número.
        tool_context: Contexto opcional de la tool (no usado, mantenido por compatibilidad).

    Returns:
        float: La suma de a y b.
    """
    print("--- Tool: sum_two_numbers called ---")
    return float(a) + float(b)


