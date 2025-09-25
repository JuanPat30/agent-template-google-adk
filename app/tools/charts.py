from typing import Optional, Dict, Any, List
import json
from google.adk.tools.tool_context import ToolContext


def _to_string(value: Any) -> str:
    try:
        # Handle date/datetime-like values
        if hasattr(value, "isoformat"):
            return value.isoformat()
    except Exception:
        pass
    return "" if value is None else str(value)


def build_echarts(
    tool_context: ToolContext,
    rows_json: str,
    group_by_csv: Optional[str] = None,
    chart_type: Optional[str] = None,  # e.g., 'line', 'bar', 'pie', 'stacked', 'grouped'
    title: Optional[str] = None,
    measure_key: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Construye un JSON de opción para Apache ECharts a partir de datos ya provistos.

    Parámetros:
    - data: Puede ser una lista de diccionarios (filas) o un dict con clave "result"
      que contenga dicha lista. Ejemplo de filas:
        [{"fecha": "2025-01-01", "categoria": "A", "value": 10}, ...]
    - group_by_csv: Dimensiones separadas por coma para agrupar (p.ej. "fecha,categoria").
    - chart_type: 'line' | 'bar' | 'pie' | 'stacked' | 'grouped' (auto-detecta si no se define).
    - title: Título del gráfico.
    - measure_key: Nombre de la métrica a graficar. Si no se provee, se intenta detectar.

    Retorna:
    - {"type": "echarts", "option": {...}}
    """
    print("--- Tool: build_echarts called (generic, data-driven) ---")

    group_by: List[str] = [g.strip() for g in (group_by_csv or "").split(",") if g and g.strip()]

    # Normalizar entrada de datos desde JSON (lista de filas o dict con 'result')
    rows: List[Dict[str, Any]] = []
    try:
        parsed = json.loads(rows_json) if rows_json else None
        if isinstance(parsed, list):
            rows = parsed
        elif isinstance(parsed, dict) and "result" in parsed:
            rows = parsed.get("result") or []
    except Exception:
        return {"status": "error", "error_message": "rows_json debe ser un JSON válido (lista o {result: [...]})"}

    if not rows:
        return {"type": "echarts", "option": {"title": {"text": title or "Sin datos"}}}

    # Detect measure key
    # Determinar métrica a usar
    if not measure_key:
        candidate_measures = ["value", "count", "total", "sum", "unidades", "monto"]
        for cm in candidate_measures:
            if cm in rows[0]:
                measure_key = cm
                break
        if not measure_key:
            # Fallback: primer campo numérico que no sea de agrupación
            for k, v in rows[0].items():
                if k not in group_by and isinstance(v, (int, float)):
                    measure_key = k
                    break
        if not measure_key:
            # Último recurso: primer campo que no esté en group_by
            measure_key = next((k for k in rows[0].keys() if k not in group_by), list(rows[0].keys())[0])

    # Utility to sort date-like strings
    def sort_dates(vals: List[str]) -> List[str]:
        try:
            return sorted(vals)
        except Exception:
            return vals

    option: Dict[str, Any] = {
        "title": {"text": title or "Análisis"},
        "tooltip": {"trigger": "axis"},
        "legend": {"orient": "vertical", "right": 0, "top": "center"},
        "grid": {"left": "3%", "right": "15%", "bottom": "3%", "containLabel": True},
        "color": [
            "#5470C6", "#91CC75", "#EE6666", "#73C0DE", "#FAC858",
            "#3BA272", "#FC8452", "#9A60B4", "#EA7CCC"
        ],
    }

    chosen = chart_type
    date_keys = {"fecha", "fecha_factura", "date"}
    if not chosen:
        if any(dk in group_by for dk in date_keys) and len(group_by) == 1:
            chosen = "line"
        elif any(dk in group_by for dk in date_keys) and len(group_by) >= 2:
            chosen = "stacked"
        elif len(group_by) == 1:
            chosen = "bar"
        elif len(group_by) >= 2:
            chosen = "grouped"
        else:
            chosen = "bar"

    if group_by:
        if chosen in ("line", "bar", "stacked", "grouped"):
            # Build categories and series
            x_key = None
            for dk in ["fecha_factura", "fecha", "date"]:
                if dk in group_by:
                    x_key = dk
                    break
            other_keys = [g for g in group_by if g != x_key] if x_key else group_by[1:]

            if x_key:
                # X categories are dates
                x_categories = sort_dates(list({_to_string(r.get(x_key, "")) for r in rows}))
                s_key = other_keys[0] if other_keys else None
                series_names = list({ _to_string(r.get(s_key, "")) for r in rows}) if s_key else ["value"]

                data_map: Dict[str, Dict[str, float]] = {sn: {xc: 0 for xc in x_categories} for sn in series_names}
                for r in rows:
                    xc = _to_string(r.get(x_key, ""))
                    if not xc:
                        continue
                    sn = _to_string(r.get(s_key, "")) if s_key else "value"
                    data_map.setdefault(sn, {xc2: 0 for xc2 in x_categories})
                    try:
                        data_map[sn][xc] = float(r.get(measure_key, 0) or 0)
                    except Exception:
                        data_map[sn][xc] = 0

                option["xAxis"] = {"type": "category", "data": x_categories}
                option["yAxis"] = {"type": "value"}
                series = []
                for sn, points in data_map.items():
                    serie: Dict[str, Any] = {
                        "name": sn or "",
                        "type": "bar" if chosen in ("bar", "stacked", "grouped") else "line",
                        "data": [points[xc] for xc in x_categories],
                        "emphasis": {"focus": "series"},
                    }
                    if chosen == "stacked":
                        serie["stack"] = "total"
                    if chosen == "line":
                        serie["smooth"] = True
                        serie["areaStyle"] = {}
                    series.append(serie)
                option["series"] = series
                option["legend"]["data"] = [sn for sn in data_map.keys()]
                if len(x_categories) > 20:
                    option["dataZoom"] = [{"type": "slider", "start": 0, "end": 30}]
            else:
                # Non-date categories
                x_key = group_by[0]
                second = group_by[1] if len(group_by) > 1 else None
                if second:
                    cats = list({_to_string(r.get(x_key, "")) for r in rows})
                    series_names = list({_to_string(r.get(second, "")) for r in rows})
                    counts = {sn: {c: 0 for c in cats} for sn in series_names}
                    for r in rows:
                        sn = _to_string(r.get(second, ""))
                        c = _to_string(r.get(x_key, ""))
                        try:
                            counts[sn][c] = float(r.get(measure_key, 0) or 0)
                        except Exception:
                            counts[sn][c] = 0
                    # Order cats by total
                    totals: Dict[str, float] = {}
                    for c in cats:
                        totals[c] = sum(counts[sn][c] for sn in series_names)
                    ordered_cats = [c for c, _ in sorted(totals.items(), key=lambda x: x[1], reverse=True)]
                    option["xAxis"] = {"type": "category", "data": ordered_cats}
                    option["yAxis"] = {"type": "value"}
                    option["tooltip"]["trigger"] = "axis"
                    series = []
                    for sn in series_names:
                        series.append({
                            "name": sn,
                            "type": "bar",
                            "emphasis": {"focus": "series"},
                            "data": [counts[sn][c] for c in ordered_cats],
                        })
                    option["series"] = series
                    option["legend"]["data"] = series_names
                else:
                    cat_vals: Dict[str, float] = {}
                    for r in rows:
                        k = _to_string(r.get(x_key, ""))
                        try:
                            cat_vals[k] = cat_vals.get(k, 0) + float(r.get(measure_key, 0) or 0)
                        except Exception:
                            cat_vals[k] = cat_vals.get(k, 0) + 0
                    ordered = sorted(cat_vals.items(), key=lambda x: x[1], reverse=True)
                    cats = [k for k, _ in ordered]
                    vals = [v for _, v in ordered]
                    if chosen == "pie":
                        option["tooltip"]["trigger"] = "item"
                        option["series"] = [{
                            "name": title or x_key,
                            "type": "pie",
                            "radius": ["40%", "70%"],
                            "avoidLabelOverlap": True,
                            "itemStyle": {"borderRadius": 6, "borderColor": "#fff", "borderWidth": 2},
                            "label": {"show": False, "position": "center"},
                            "emphasis": {"label": {"show": True, "fontSize": 14, "fontWeight": "bold"}},
                            "labelLine": {"show": False},
                            "data": [{"name": c, "value": v} for c, v in ordered],
                        }]
                    else:
                        option["xAxis"] = {"type": "category", "data": cats}
                        option["yAxis"] = {"type": "value"}
                        option["series"] = [{
                            "name": title or x_key,
                            "type": "bar",
                            "data": vals,
                            "emphasis": {"focus": "series"},
                        }]
                        option["legend"]["data"] = [title or x_key]
                    if len(cats) > 20:
                        option["dataZoom"] = [{"type": "slider", "start": 0, "end": 30}]
        elif chosen == "pie" and group_by:
            dim = group_by[0]
            cat_vals = { _to_string(r.get(dim, "")): float(r.get(measure_key, 0) or 0) for r in rows }
            ordered = sorted(cat_vals.items(), key=lambda x: x[1], reverse=True)
            option.update({
                "tooltip": {"trigger": "item"},
                "series": [{
                    "name": title or dim,
                    "type": "pie",
                    "radius": ["40%", "70%"],
                    "itemStyle": {"borderRadius": 6, "borderColor": "#fff", "borderWidth": 2},
                    "label": {"show": False, "position": "center"},
                    "emphasis": {"label": {"show": True, "fontSize": 14, "fontWeight": "bold"}},
                    "labelLine": {"show": False},
                    "data": [{"name": c, "value": v} for c, v in ordered],
                }],
            })
    else:
        # No grouping provided: fallback to simple bar by first field found
        first_key = next(iter(rows[0].keys()))
        cat_counts: Dict[str, float] = {}
        for r in rows:
            k = _to_string(r.get(first_key, ""))
            cat_counts[k] = cat_counts.get(k, 0) + 1
        ordered = sorted(cat_counts.items(), key=lambda x: x[1], reverse=True)
        cats = [k for k, _ in ordered]
        vals = [v for _, v in ordered]
        option.update({
            "xAxis": {"type": "category", "data": cats},
            "yAxis": {"type": "value"},
            "series": [{"name": "count", "type": "bar", "data": vals}],
            "legend": {"data": ["count"]},
        })

    return {"type": "echarts", "option": option}