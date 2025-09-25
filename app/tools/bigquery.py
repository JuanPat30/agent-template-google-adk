from typing import Dict, Any, Optional
from google.adk.tools.tool_context import ToolContext
from google.cloud import bigquery
import pandas as pd
import decimal

# Authentication uses Application Default Credentials (ADC) which should resolve
# to the service account in Agent Engine. No per-user credentials are used.

def bigquery_tool(tool_context: ToolContext, query: str) -> Dict[str, Any]:
    """
    Runs a BigQuery query and returns the results as a list of dictionaries.

    Args:
        tool_context (ToolContext): Optional tool context (unused for auth).
        query (str): The BigQuery SQL query to execute. Use your own dataset/table.

    Returns:
        Dict[str, Any]: A dictionary with the query result or an error message.
    """
    print("--- Tool: bigquery_tool called ---")
    try:
        # NOTE: Replace the project or rely on GOOGLE_CLOUD_PROJECT from env/ADC
        client = bigquery.Client()
        print(f"--- Tool: Executing query: {query} ---")
        df = client.query(query).to_dataframe()

        if df.empty:
            return {"result": "La consulta no arrojó resultados."}

        # Limit the number of rows to prevent token overflow
        MAX_ROWS = 100
        original_count = len(df)
        
        if len(df) > MAX_ROWS:
            df = df.head(MAX_ROWS)
            print(f"--- Tool: Limiting results from {original_count} to {MAX_ROWS} rows to prevent token overflow ---")

        # Convert datetime columns to string to ensure JSON serializability
        for col in df.select_dtypes(include=['datetime64[ns]', 'dbdate']).columns:
            df[col] = df[col].astype(str)

        # Convert Decimal columns to string for JSON serializability
        for col in df.columns:
            if df[col].dtype == 'object':
                # Check if the column contains Decimal objects and convert them to string
                non_null_series = df[col].dropna()
                if not non_null_series.empty and isinstance(non_null_series.iloc[0], decimal.Decimal):
                    df[col] = df[col].astype(str)

        # Convert dataframe to a list of dictionaries for better JSON serialization
        result = {"result": df.to_dict(orient="records")}
        
        # Add information if results were truncated
        if original_count > MAX_ROWS:
            result["info"] = f"Se muestran los primeros {MAX_ROWS} resultados de {original_count} totales. Para obtener más datos, considera refinar tu consulta."
        
        return result

    except Exception as e:
        error_msg = f"Error executing BigQuery query: {str(e)}"
        print(f"--- Tool: {error_msg} ---")
        return {
            "status": "error",
            "error_message": error_msg,
            "query": query
        } 