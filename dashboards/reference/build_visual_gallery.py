"""Builds visual_gallery.json: one working example of every AI/BI dashboard visual, on synthetic inline data.

Reference only: not a bundle resource and not part of the demo. Copy widget specs from here.
Run: python3 dashboards/reference/build_visual_gallery.py
The output is deliberately not named .lvdash.json, so a bundle sync does not turn it into a dashboard.
"""
import json
import pathlib

PALETTE = ["#2272B4", "#D99A00", "#139C80", "#7D55C7", "#FF3621"]  # color-blind checked, light mode
GOOD, BAD, NAVY = "#139C80", "#FF3621", "#1B3139"

# ---------------------------------------------------------------- datasets
SALES = """SELECT w.week, r.region, c.channel,
  ROUND((r.base * c.share) * (1 + 0.006 * w.n) * (1 + 0.10 * SIN(w.n / 5.0)) * (0.9 + pmod(hash(w.n, r.region, c.channel), 100) / 500.0), 0) AS revenue,
  ROUND((r.base * c.share) * (1 + 0.004 * w.n) * 0.62, 0) AS cost,
  ROUND((r.base * c.share) * (1 + 0.005 * w.n), 0) AS target,
  CAST(20 + pmod(hash(w.n, c.channel, r.region, 1), 60) AS INT) AS orders
FROM (SELECT posexplode(sequence(DATE'2025-11-03', DATE'2026-11-16', INTERVAL 7 DAYS)) AS (n, week)) w
CROSS JOIN (VALUES ('East', 42000), ('North', 36000), ('South', 30000), ('West', 47000)) AS r(region, base)
CROSS JOIN (VALUES ('Online', 0.5), ('Retail', 0.3), ('Partner', 0.2)) AS c(channel, share)"""
KPI = f"""WITH s AS ({SALES}), w AS (SELECT week, SUM(revenue) AS revenue, SUM(revenue - cost) / SUM(revenue) AS margin FROM s GROUP BY week)
SELECT week, revenue, margin,
  SUM(CASE WHEN week > DATE'2026-10-19' THEN revenue END) OVER () AS revenue_last_4w,
  SUM(CASE WHEN week > DATE'2026-09-21' AND week <= DATE'2026-10-19' THEN revenue END) OVER () AS revenue_prior_4w
FROM w"""
FORECAST = f"""WITH s AS ({SALES}), a AS (SELECT CAST(week AS TIMESTAMP) AS week, CAST(SUM(revenue) AS DOUBLE) AS revenue FROM s GROUP BY week),
f AS (SELECT * FROM AI_FORECAST(TABLE(a), horizon => '2027-02-15', time_col => 'week', value_col => 'revenue'))
SELECT week, revenue, CAST(NULL AS DOUBLE) AS fc, CAST(NULL AS DOUBLE) AS hi, CAST(NULL AS DOUBLE) AS lo FROM a WHERE week < '2026-11-16'
UNION ALL SELECT week, revenue, revenue, revenue, revenue FROM a WHERE week = '2026-11-16'
UNION ALL SELECT week, CAST(NULL AS DOUBLE), revenue_forecast, revenue_upper, revenue_lower FROM f"""
BRIDGE = """SELECT * FROM VALUES (1, 'Prior revenue', 1200), (2, 'New customers', 340), (3, 'Price', 120), (4, 'Churn', -260), (5, 'Discounts', -90) AS t(step_order, step, amount) ORDER BY step_order"""
FUNNEL = """SELECT * FROM VALUES (1, 'Visited', 12000), (2, 'Signed up', 5400), (3, 'Trial', 2600), (4, 'Purchased', 1150) AS t(stage_order, stage, customers) ORDER BY stage_order"""
FLOW = """SELECT * FROM VALUES ('Web','Online','Kept',540),('Web','Online','Returned',90),('Web','Retail','Kept',160),('Referral','Online','Kept',210),('Referral','Partner','Kept',130),('Referral','Partner','Returned',45),('Event','Retail','Kept',120),('Event','Retail','Returned',30) AS t(source, channel, outcome, orders)"""
STATES = """SELECT * FROM VALUES ('California',920),('Texas',760),('New York',680),('Florida',590),('Illinois',410),('Washington',380),('Georgia',330),('Colorado',290),('Ohio',270),('Arizona',250) AS t(state, revenue)"""
CITIES = """SELECT * FROM VALUES ('New York',40.71,-74.01,680,'East'),('Los Angeles',34.05,-118.24,540,'West'),('Chicago',41.88,-87.63,410,'North'),('Houston',29.76,-95.37,390,'South'),('Seattle',47.61,-122.33,380,'West'),('Miami',25.76,-80.19,300,'South'),('Boston',42.36,-71.06,260,'East'),('Denver',39.74,-104.99,220,'West') AS t(city, latitude, longitude, revenue, region)"""
ROUTES = """SELECT * FROM VALUES ('Route A',1,47.61,-122.33),('Route A',2,39.74,-104.99),('Route A',3,41.88,-87.63),('Route B',1,29.76,-95.37),('Route B',2,33.75,-84.39),('Route B',3,40.71,-74.01) AS t(route, stop, latitude, longitude)"""
TASKS = """SELECT task, subtask, CAST(s AS DATE) AS start_at, CAST(e AS DATE) AS end_at, status FROM VALUES ('Rollout','Pilot','2026-12-01','2026-12-19','On track'),('Rollout','Region launch','2026-12-15','2027-01-30','On track'),('Data','Automate feeds','2026-12-08','2027-01-09','At risk'),('Data','Monitoring','2027-01-05','2027-02-06','Planned') AS t(task, subtask, s, e, status)"""
COHORT = """SELECT cohort, CAST(m AS INT) AS month_number, ROUND(POW(0.86, m) - pmod(hash(cohort), 10) / 200.0 * m / 5, 3) AS retention
FROM (SELECT explode(array('2026-06','2026-07','2026-08','2026-09')) AS cohort) CROSS JOIN (SELECT explode(sequence(0, 5)) AS m)"""
SCORE = f"""WITH s AS ({SALES}) SELECT region, SUM(revenue) AS revenue, SUM(target) AS target, SUM(revenue) / SUM(target) AS attainment, SUM(revenue - cost) / SUM(revenue) AS margin, SUM(orders) AS orders FROM s GROUP BY region ORDER BY revenue DESC"""
GAUGE = f"""WITH s AS ({SALES}) SELECT SUM(revenue) / SUM(target) AS attainment FROM s WHERE week > DATE'2026-10-19'"""

DATASETS = {"sales": SALES, "kpi": KPI, "forecast": FORECAST, "bridge": BRIDGE, "funnel": FUNNEL, "flow": FLOW, "states": STATES,
            "cities": CITIES, "routes": ROUTES, "tasks": TASKS, "cohort": COHORT, "scorecard": SCORE, "gauge": GAUGE}

# ---------------------------------------------------------------- helpers
USD = {"type": "number-currency", "currencyCode": "USD", "abbreviation": "compact", "decimalPlaces": {"type": "max", "places": 1}}
PCT = {"type": "number-percent", "decimalPlaces": {"type": "max", "places": 1}}


def f(name, expr=None):
    return {"name": name, "expression": expr or f"`{name}`"}


def agg(fn, col):
    return {"name": f"{fn.lower()}({col})", "expression": f"{fn}(`{col}`)"}


WEEK = {"name": "weekly(week)", "expression": 'DATE_TRUNC("WEEK", `week`)'}
Q, N, T = "quantitative", "categorical", "temporal"


def e(field, scale, label=None, **kw):
    d = {"fieldName": field, "scale": {"type": scale}, "displayName": label or field}
    d.update(kw)
    return d


def viz(name, title, kind, version, ds, fields, encodings, disagg=False, desc=None, **spec):
    frame = {"showTitle": True, "title": title}
    if desc:
        frame.update({"description": desc, "showDescription": True})
    return {"name": name,
            "queries": [{"name": "main_query", "query": {"datasetName": ds, "fields": fields, "disaggregated": disagg}}],
            "spec": {"version": version, "widgetType": kind, "encodings": encodings, "frame": frame, **spec}}


def text(name, *lines):
    return {"name": name, "multilineTextboxSpec": {"lines": list(lines)}}


def vega(name, title, ds, fields, spec, disagg=False):
    full = {"$schema": "https://vega.github.io/schema/vega-lite/v6.json", "data": {"name": "databricks_query"}, "width": "container",
            "height": "container", "config": {"autosize": {"type": "fit", "contains": "padding"}}, **spec}
    w = viz(name, title, "custom-vega-viz", 1, ds, fields, {"fields": [{"fieldName": x["name"]} for x in fields]}, disagg,
            data={"queryName": "main_query"}, jsonSpec={"type": "vega-lite", "spec": json.dumps(full)})
    return w


def combo(name, title, ds, layers):
    """Version 2 with layers: the format the UI saves. layers: (visual, column, label)."""
    w = viz(name, title, "combo", 2, ds, [], {"x": xweek, "y": {"scale": {"type": Q}, "layers": []}})
    w["queries"] = []
    for i, (visual, column, label) in enumerate(layers, 1):
        q, m = f"combo_primary_{i}", agg("SUM", column)
        w["queries"].append({"name": q, "query": {"datasetName": ds, "fields": [WEEK, m], "disaggregated": False}})
        w["spec"]["encodings"]["y"]["layers"].append({"visual": visual, "queryName": q, "encodings": {
            "label": {"show": False}, "value": {"fields": [{"fieldName": m["name"], "displayName": label}]}}})
    return w


def page(name, title, rows):
    """rows: list of (height, [(width, widget), ...]); widths in a row sum to 12."""
    layout, y = [], 0
    for h, cells in rows:
        x = 0
        for w, widget in cells:
            layout.append({"widget": widget, "position": {"x": x, "y": y, "width": w, "height": h}})
            x += w
        assert x == 12, (name, y, x)
        y += h
    return {"name": name, "displayName": title, "pageType": "PAGE_TYPE_CANVAS", "layoutVersion": "GRID_V1", "layout": layout}


FUNNEL_ORDER = {"type": N, "sort": {"by": "custom-order", "orderedValues": ["Visited", "Signed up", "Trial", "Purchased"]}}
region_color = {"fieldName": "region", "displayName": "Region", "scale": {"type": N, "mappings": [
    {"value": r, "color": c} for r, c in zip(["East", "North", "South", "West"], PALETTE)]}}
rev = agg("SUM", "revenue")
sr = "sum(revenue)"
yrev = e(sr, Q, "Revenue", format=USD)
xweek = e("weekly(week)", T, "Week")

# ---------------------------------------------------------------- pages
p1 = page("kpis_trends", "1 KPIs and trends", [
    (2, [(12, text("t1", "# Visual gallery\n", "\n", "Synthetic data. Reference only, not part of the demo."))]),
    (4, [(3, viz("k_plain", "Counter, formatted", "counter", 2, "sales", [rev], {"value": {"fieldName": sr, "displayName": "Revenue", "format": USD}})),
         (3, viz("k_spark", "Counter with sparkline", "counter", 2, "kpi", [f("sum(revenue)", "SUM(`revenue`)"), WEEK],
                 {"value": {"fieldName": sr, "displayName": "Revenue", "format": USD}, "period": {"fieldName": "weekly(week)"}})),
         (3, viz("k_compare", "Counter vs prior 4 weeks", "counter", 2, "kpi", [f("now", "MAX(`revenue_last_4w`)"), f("before", "MAX(`revenue_prior_4w`)")],
                 {"value": {"fieldName": "now", "displayName": "Last 4 weeks", "format": USD}, "target": {"fieldName": "before", "displayName": "Prior 4 weeks", "format": USD}})),
         (3, viz("k_pct", "Counter, percent with subtitle", "counter", 2, "scorecard", [f("att", "AVG(`attainment`)")],
                 {"value": {"fieldName": "att", "displayName": "Target attainment", "format": PCT}}, desc="Average across regions"))]),
    (6, [(6, viz("line_events", "Line with target line and event marker", "line", 3, "sales", [rev, WEEK], {"x": xweek, "y": yrev}, annotations=[
            {"type": "vertical-line", "encodings": {"x": {"dataValue": "2026-06-01T00:00:00.000", "dataType": "DATETIME"}, "label": {"value": "Campaign"}, "color": {"value": NAVY}}},
            {"type": "horizontal-line", "encodings": {"y": {"dataValue": "180000", "dataType": "INTEGER"}, "label": {"value": "Target"}, "color": {"value": BAD}}}])),
         (6, viz("forecast", "Forecast with confidence band (AI_FORECAST)", "forecast-line", 1, "forecast", [f("week"), f("revenue"), f("fc"), f("hi"), f("lo")],
                 {"x": e("week", T, "Week"), "y": {"scale": {"type": Q}, "original": {"fieldName": "revenue", "displayName": "Actual"},
                  "prediction": {"fieldName": "fc", "displayName": "Forecast"}, "predictionUpper": {"fieldName": "hi"}, "predictionLower": {"fieldName": "lo"}}}, True))]),
    (6, [(6, viz("area_stack", "Stacked area", "area", 3, "sales", [rev, WEEK, f("region")], {"x": xweek, "y": yrev, "color": region_color})),
         (6, viz("facet_line", "Small multiples (facet)", "line", 3, "sales", [rev, WEEK, f("region")], {"x": xweek, "y": yrev},
                 facet={"type": "wrap", "fieldName": "region", "scale": {"type": N}, "layout": {"column": {"type": "count", "value": 2}}}))])])

p2 = page("compare", "2 Compare and compose", [
    (6, [(4, viz("bar_h", "Horizontal ranked bar", "bar", 3, "sales", [rev, f("region")],
                 {"x": yrev, "y": {"fieldName": "region", "displayName": "Region", "scale": {"type": N, "sort": {"by": "x-reversed"}}}, "label": {"show": True}})),
         (4, viz("bar_group", "Grouped bar", "bar", 3, "sales", [rev, f("region"), f("channel")],
                 {"x": e("region", N, "Region"), "y": yrev, "color": e("channel", N, "Channel")}, mark={"layout": "group"})),
         (4, viz("bar_100", "100% stacked bar", "bar", 3, "sales", [rev, f("region"), f("channel")],
                 {"x": e("region", N, "Region"), "y": yrev, "color": e("channel", N, "Channel")}, mark={"layout": "stack-100"}))]),
    (6, [(4, combo("combo", "Combo: bars plus line", "sales", [("bar", "revenue", "Revenue"), ("line", "target", "Target")])),
         (4, viz("pie", "Pie", "pie", 3, "sales", [rev, f("channel")], {"angle": e(sr, Q, "Revenue", format=USD), "color": e("channel", N, "Channel"), "label": {"show": True}})),
         (4, viz("waterfall", "Waterfall (bridge)", "waterfall", 3, "bridge", [f("step"), agg("SUM", "amount")],
                 {"x": {"fieldName": "step", "displayName": "Step", "scale": {"type": N, "sort": {"by": "custom-order", "orderedValues": ["Prior revenue", "New customers", "Price", "Churn", "Discounts"]}}},
                  "y": e("sum(amount)", Q, "Change (USD K)")}, data={"queryName": "main_query"}))]),
    (6, [(4, viz("scatter", "Scatter", "scatter", 3, "sales", [f("orders"), f("revenue"), f("channel")],
                 {"x": e("orders", Q, "Orders"), "y": e("revenue", Q, "Revenue", format=USD), "color": e("channel", N, "Channel")}, True)),
         (4, viz("bubble", "Bubble (scatter with size)", "scatter", 3, "scorecard", [f("revenue"), f("margin"), f("orders"), f("region")],
                 {"x": e("revenue", Q, "Revenue", format=USD), "y": e("margin", Q, "Margin", format=PCT), "size": e("orders", Q, "Orders"), "color": region_color}, True)),
         (4, viz("heatmap", "Heatmap", "heatmap", 3, "sales", [f("region"), f("channel"), rev],
                 {"x": e("channel", N, "Channel"), "y": e("region", N, "Region"), "color": {"fieldName": sr, "displayName": "Revenue", "scale": {"type": Q, "colorRamp": {"mode": "custom-sequential", "colors": {"start": "#DCE9F5", "end": "#0E538B"}}}}}))])])

p3 = page("flow", "3 Flow and distribution", [
    (6, [(6, viz("funnel", "Funnel", "funnel", 3, "funnel", [f("stage"), agg("SUM", "customers")],
                 {"x": e("sum(customers)", Q, "Customers"), "y": {"fieldName": "stage", "displayName": "Stage", "scale": FUNNEL_ORDER}, "color": {"fieldName": "stage", "displayName": "Stage", "scale": FUNNEL_ORDER}}, data={"queryName": "main_query"})),
         (6, viz("sankey", "Sankey", "sankey", 1, "flow", [f("source"), f("channel"), f("outcome"), agg("SUM", "orders")],
                 {"value": {"fieldName": "sum(orders)", "displayName": "Orders"}, "stages": [{"fieldName": "source"}, {"fieldName": "channel"}, {"fieldName": "outcome"}]}))]),
    (6, [(6, viz("histogram", "Histogram", "histogram", 3, "sales", [f("bin(revenue, binWidth=2000)", "BIN_FLOOR(`revenue`, 2000)"), f("count(*)", "COUNT(`*`)")],
                 {"x": e("bin(revenue, binWidth=2000)", Q, "Weekly revenue"), "y": e("count(*)", Q, "Rows")})),
         (6, viz("box", "Box plot", "box", 3, "sales", [f("region"), agg("MIN", "revenue"), f("q1(revenue)", "PERCENTILE(`revenue`, 0.25)"), agg("MEDIAN", "revenue"),
                 f("q3(revenue)", "PERCENTILE(`revenue`, 0.75)"), agg("MAX", "revenue")],
                 {"x": e("region", N, "Region"), "y": {"whiskerStart": {"fieldName": "min(revenue)"}, "boxStart": {"fieldName": "q1(revenue)"}, "boxMid": {"fieldName": "median(revenue)"},
                  "boxEnd": {"fieldName": "q3(revenue)"}, "whiskerEnd": {"fieldName": "max(revenue)"}, "scale": {"type": Q}}}, data={"queryName": "main_query"}))]),
    (6, [(12, viz("gantt", "Gantt (roadmap)", "gantt", 1, "tasks", [f("task"), f("subtask"), f("min(start_at)", "MIN(`start_at`)"), f("max(end_at)", "MAX(`end_at`)"), f("first(status)", "FIRST(`status`)")],
                  {"rows": [{"fieldName": "task"}, {"fieldName": "subtask"}], "range": {"start": {"fieldName": "min(start_at)"}, "end": {"fieldName": "max(end_at)"}, "scale": {"type": T}},
                   "color": {"fieldName": "first(status)", "displayName": "Status", "scale": {"type": N, "mappings": [{"value": "On track", "color": GOOD}, {"value": "At risk", "color": BAD}, {"value": "Planned", "color": PALETTE[0]}]}}}))])])

p4 = page("maps", "4 Maps", [
    (8, [(6, viz("choropleth", "Choropleth (US states)", "choropleth-map", 1, "states", [f("state"), rev],
                 {"region": {"regionType": "mapbox-v4-admin", "admin0": {"type": "value", "value": "United States", "geographicRole": "admin0-name"}, "admin1": {"fieldName": "state", "type": "field", "geographicRole": "admin1-name"}},
                  "color": {"fieldName": sr, "displayName": "Revenue", "scale": {"type": Q, "colorRamp": {"mode": "custom-sequential", "colors": {"start": "#DCE9F5", "end": "#0E538B"}}}}})),
         (6, viz("symbol_map", "Point map (size and color)", "symbol-map", 2, "cities", [f("city"), f("latitude"), f("longitude"), f("revenue"), f("region")],
                 {"coordinates": {"latitude": {"fieldName": "latitude"}, "longitude": {"fieldName": "longitude"}}, "color": region_color, "size": e("revenue", Q, "Revenue")}, True, mark={"opacity": 0.7}))]),
    (8, [(12, viz("path_map", "Path map (routes)", "path-map", 1, "routes", [f("route"), f("latitude"), f("longitude"), f("stop")],
                  {"path": {"pathType": "longitude-latitude-sequence", "latitude": {"fieldName": "latitude"}, "longitude": {"fieldName": "longitude"}, "order": {"fieldName": "stop"}}, "color": e("route", N, "Route")}, True))])])

rule = lambda op, v, color: {"condition": {"operand": {"type": "data-value", "value": v}, "operator": op}, "backgroundColor": {"hex": color}}
p5 = page("tables", "5 Tables", [
    (5, [(12, viz("scorecard", "Table with red/green rules, tooltip", "table", 2, "scorecard", [f(x) for x in ["region", "revenue", "target", "attainment", "margin", "orders"]],
                  {"columns": [{"fieldName": "region", "displayName": "Region"}, {"fieldName": "revenue", "displayName": "Revenue", "format": USD}, {"fieldName": "target", "displayName": "Target", "format": USD},
                   {"fieldName": "attainment", "displayName": "Attainment", "format": PCT, "style": {"type": "basic", "rules": [rule(">=", "1", "#BFE6DC"), rule("<", "1", "#FFD2CC")]}, "tooltip": {"templatedText": "{{region}}: revenue divided by target"}},
                   {"fieldName": "margin", "displayName": "Margin", "format": PCT}, {"fieldName": "orders", "displayName": "Orders"}]}, True))]),
    (6, [(6, viz("pivot", "Pivot with totals", "pivot", 3, "sales", [f("region"), f("channel"), rev],
                 {"rows": [{"fieldName": "region", "total": {"show": True}}], "columns": [{"fieldName": "channel", "total": {"show": True}}], "cell": {"type": "multi-cell", "fields": [{"fieldName": sr, "cellType": "text", "format": USD}]}})),
         (6, viz("cohort", "Cohort retention (pivot, color scale)", "pivot", 3, "cohort", [f("cohort"), f("month_number"), agg("AVG", "retention")],
                 {"rows": [{"fieldName": "cohort"}], "columns": [{"fieldName": "month_number"}], "cell": {"type": "multi-cell", "fields": [{"fieldName": "avg(retention)", "cellType": "color-scale", "format": PCT}]}}))])])

bullet_layers = {"encoding": {"y": {"field": "regionName", "type": "nominal", "title": None}, "x": {"type": "quantitative", "title": "Revenue vs target", "axis": {"format": "$.2s"}},
                              "tooltip": [{"field": "regionName"}, {"field": "actual", "format": "$,.0f"}, {"field": "goal", "format": "$,.0f"}]},
                 "layer": [{"mark": {"type": "bar", "opacity": 0.2, "size": 24}, "encoding": {"x": {"field": "goal"}}},
                           {"mark": {"type": "bar", "size": 10, "color": PALETTE[0]}, "encoding": {"x": {"field": "actual"}}},
                           {"mark": {"type": "tick", "thickness": 2, "size": 28, "color": NAVY}, "encoding": {"x": {"field": "goal"}}}]}
gauge_spec = {"layer": [{"mark": {"type": "arc", "innerRadius": 60, "outerRadius": 85, "theta": -1.5708, "theta2": 1.5708, "color": "#EEEDE9"}},
                        {"mark": {"type": "arc", "innerRadius": 60, "outerRadius": 85, "color": GOOD}, "encoding": {"theta": {"field": "att", "type": "quantitative", "stack": None, "scale": {"domain": [0, 1.2], "range": [-1.5708, 1.5708]}}}},
                        {"mark": {"type": "text", "fontSize": 24, "fontWeight": "bold"}, "encoding": {"text": {"field": "att", "type": "quantitative", "format": ".0%"}}}]}
slope_spec = {"mark": {"type": "line", "point": {"size": 80}, "strokeWidth": 3}, "encoding": {"x": {"field": "wk", "type": "temporal", "title": None}, "y": {"field": "rv", "type": "quantitative", "title": "Revenue", "axis": {"format": "$.2s"}}, "tooltip": [{"field": "rv", "format": "$,.0f"}]}}
p6 = page("custom", "6 Custom (Vega-Lite, Public Preview)", [
    (6, [(6, vega("bullet", "Bullet chart: actual vs target", "scorecard", [f("regionName", "`region`"), f("actual", "SUM(`revenue`)"), f("goal", "SUM(`target`)")], bullet_layers)),
         (6, vega("gauge", "Gauge", "gauge", [f("att", "AVG(`attainment`)")], gauge_spec))]),
    (5, [(12, vega("vega_line", "Line via Vega-Lite (full styling control)", "kpi", [f("wk", "`week`"), f("rv", "`revenue`")], slope_spec, True))])])


def filt(name, title, kind, ds, fields, enc):
    return {"name": name, "queries": [{"name": "q", "query": {"datasetName": ds, "fields": fields, "disaggregated": False}}],
            "spec": {"version": 2, "widgetType": kind, "encodings": {"fields": [enc]}, "frame": {"showTitle": True, "title": title}}}


gf = {"name": "filters", "displayName": "Filters", "pageType": "PAGE_TYPE_GLOBAL_FILTERS", "layoutVersion": "GRID_V1", "layout": [
    {"widget": filt("gf_region", "Region", "filter-multi-select", "sales", [f("region")], {"fieldName": "region", "displayName": "Region", "queryName": "q"}), "position": {"x": 0, "y": 0, "width": 4, "height": 2}},
    {"widget": filt("gf_date", "Week", "filter-date-range-picker", "sales", [f("week")], {"fieldName": "week", "displayName": "Week", "queryName": "q"}), "position": {"x": 0, "y": 2, "width": 4, "height": 2}},
    {"widget": filt("gf_orders", "Orders", "range-slider", "sales", [f("min(orders)", "MIN(`orders`)"), f("max(orders)", "MAX(`orders`)")], {"fieldName": "orders", "queryName": "q"}), "position": {"x": 0, "y": 4, "width": 4, "height": 2}}]}

THEME = {"canvasBackgroundColor": {"light": "#F9F7F4", "dark": "#1B3139"}, "widgetBackgroundColor": {"light": "#FFFFFF", "dark": "#11171C"},
         "widgetBorderColor": {"light": "#FFFFFF", "dark": "#11171C"}, "fontColor": {"light": NAVY, "dark": "#F9F7F4"}, "selectionColor": {"light": "#2272B4", "dark": "#8ACAFF"},
         "visualizationColors": PALETTE, "widgetHeaderAlignment": "LEFT", "fontFamily": "DM Sans", "widgetCornerRadius": 8}

dash = {"datasets": [{"name": k, "displayName": k, "queryLines": [v]} for k, v in DATASETS.items()], "pages": [p1, p2, p3, p4, p5, p6, gf], "uiSettings": {"theme": THEME}}

if __name__ == "__main__":
    out = pathlib.Path(__file__).with_name("visual_gallery.json")
    out.write_text(json.dumps(dash, indent=2) + "\n")
    print(out, sum(len(p["layout"]) for p in dash["pages"]), "widgets")
