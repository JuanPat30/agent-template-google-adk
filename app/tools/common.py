import datetime

def get_current_date(tool_context=None) -> str:
    """Returns the current date in DD/MM/YYYY format.

    Args:
        tool_context: Optional tool context (unused). Kept for tool compatibility.

    Returns:
        str: Current date formatted as DD/MM/YYYY
    """
    print("--- Tool: get_current_date called ---")
    current_date = datetime.datetime.now()
    formatted_date = current_date.strftime("%d/%m/%Y")
    return formatted_date
