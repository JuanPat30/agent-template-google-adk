import decimal
from typing import Any, Dict

from google.adk.tools.tool_context import ToolContext
from google.cloud import bigquery

from app.config import settings


def bigquery_tool(tool_context: ToolContext, query: str) -> Dict[str, Any]:
    """Execute a BigQuery SQL query and return rows as a list of dicts.

    Args:
        tool_context: ADK tool context (carries session state; unused for auth).
        query: Valid BigQuery Standard SQL. Use fully-qualified table references
               (project.dataset.table) as configured in .env.

    Returns:
        {"result": [{"col": val, ...}, ...]} on success, or
        {"status": "error", "error_message": "...", "query": "..."} on failure.
    """
    print(f"--- Tool: bigquery_tool — query: {query} ---")
    max_rows = settings.bigquery_max_rows
    try:
        client = bigquery.Client()
        df = client.query(query).to_dataframe()

        if df.empty:
            return {"result": []}

        original_count = len(df)
        if original_count > max_rows:
            df = df.head(max_rows)
            print(f"--- Tool: truncating {original_count} → {max_rows} rows ---")

        for col in df.select_dtypes(include=["datetime64[ns]", "dbdate"]).columns:
            df[col] = df[col].astype(str)

        for col in df.columns:
            if df[col].dtype == "object":
                non_null = df[col].dropna()
                if not non_null.empty and isinstance(non_null.iloc[0], decimal.Decimal):
                    df[col] = df[col].astype(str)

        result: Dict[str, Any] = {"result": df.to_dict(orient="records")}
        if original_count > max_rows:
            result["truncated"] = True
            result["total_rows"] = original_count
            result["returned_rows"] = max_rows

        return result

    except Exception as exc:
        error_msg = f"BigQuery error: {exc}"
        print(f"--- Tool: {error_msg} ---")
        return {"status": "error", "error_message": error_msg, "query": query}
