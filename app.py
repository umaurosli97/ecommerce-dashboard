import os
import pandas as pd
from sqlalchemy import create_engine, text
import dash
from dash import dcc, html, Input, Output
from dash import dash_table
import plotly.express as px
from dotenv import load_dotenv

# -------------------------
# Config
# -------------------------
load_dotenv()
DB_URL = os.getenv("SUPABASE_DB_URL")
if not DB_URL:
    raise ValueError("SUPABASE_DB_URL not found in .env")

TABLE_NAME = "online_retail"  # <-- tukar ikut table sebenar, contoh: "public.online_retail_95k"
engine = create_engine(DB_URL)

app = dash.Dash(__name__)
server = app.server

app.title = "E-Commerce Analytics"

# -------------------------
# Helpers
# -------------------------
def fetch_df(sql: str, params: dict):
    with engine.connect() as conn:
        return pd.read_sql(text(sql), conn, params=params)

def get_date_bounds():
    df = fetch_df(
        f"select min(invoice_date)::date as min_d, max(invoice_date)::date as max_d from {TABLE_NAME}",
        {}
    )
    return str(df.loc[0, "min_d"]), str(df.loc[0, "max_d"])

def get_countries():
    df = fetch_df(
        f"select distinct country from {TABLE_NAME} where country is not null and country <> '' order by country",
        {}
    )
    return df["country"].tolist()

def fmt_money(x):
    try:
        return f"{float(x):,.2f}"
    except Exception:
        return "0.00"

def fmt_int(x):
    try:
        return f"{int(x):,}"
    except Exception:
        return "0"

def fmt_pct(x):
    try:
        return f"{float(x)*100:.1f}%"
    except Exception:
        return "0.0%"

MIN_DATE, MAX_DATE = get_date_bounds()
COUNTRIES = get_countries()

# -------------------------
# Styles
# -------------------------
card_style = {
    "padding": "12px",
    "border": "1px solid #e5e7eb",
    "borderRadius": "12px",
    "background": "white"
}

box_style = {
    "padding": "12px",
    "border": "1px solid #e5e7eb",
    "borderRadius": "12px",
    "background": "white",
    "marginBottom": "12px"
}

# -------------------------
# UI parts
# -------------------------
def filters_bar():
    return html.Div(
        style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px", "marginBottom": "12px"},
        children=[
            html.Div([
                html.Div("Date range", style={"marginBottom": "6px"}),
                dcc.DatePickerRange(
                    id="date_range",
                    start_date=MIN_DATE,
                    end_date=MAX_DATE,
                    min_date_allowed=MIN_DATE,
                    max_date_allowed=MAX_DATE,
                    display_format="YYYY-MM-DD",
                )
            ]),
            html.Div([
                html.Div("Country", style={"marginBottom": "6px"}),
                dcc.Dropdown(
                    id="country",
                    options=[{"label": "All", "value": "__ALL__"}] +
                            [{"label": c, "value": c} for c in COUNTRIES],
                    value="__ALL__",
                    clearable=False
                )
            ]),
        ]
    )

def kpi_row():
    return html.Div(
        style={"display": "grid", "gridTemplateColumns": "repeat(4, 1fr)", "gap": "12px", "marginBottom": "12px"},
        children=[
            html.Div([html.Div("Total Revenue"), html.H2(id="kpi_revenue")], style=card_style),
            html.Div([html.Div("Total Orders"), html.H2(id="kpi_orders")], style=card_style),
            html.Div([html.Div("Avg Order Value (AOV)"), html.H2(id="kpi_aov")], style=card_style),
            html.Div([html.Div("Unique Customers"), html.H2(id="kpi_customers")], style=card_style),
        ]
    )

def overview_container():
    return html.Div(
        id="container_overview",
        style={"display": "block"},
        children=[
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"},
                children=[
                    dcc.Graph(id="trend_chart"),
                    dcc.Graph(id="dist_chart"),
                    dcc.Graph(id="top_products_chart"),
                    dcc.Graph(id="country_chart"),
                ]
            )
        ]
    )

def insights_container():
    return html.Div(
        id="container_insights",
        style={"display": "none"},
        children=[
            html.Div(
                style=box_style,
                children=[
                    html.H3("Key Insights", style={"marginTop": "0px"}),
                    html.Ul(id="insight_list", style={"marginBottom": "0px"})
                ]
            ),
            html.Div(
                style={"display": "grid", "gridTemplateColumns": "1fr 1fr", "gap": "12px"},
                children=[
                    html.Div(
                        style=box_style,
                        children=[
                            html.H3("Customer Pareto", style={"marginTop": "0px"}),
                            html.Div(id="customer_pareto_text", style={"marginBottom": "8px"}),
                            dcc.Graph(
                                            id="customer_pareto_chart",
                                            style={"height": "360px"},
                                            config={"responsive": True},
                                        )
                                        ,
                        ]
                    ),
                    html.Div(
                        style=box_style,
                        children=[
                            html.H3("Top 5 Outlier Orders", style={"marginTop": "0px"}),
                            html.Div("Highest order values in the selected filter range.", style={"marginBottom": "8px"}),
                            dash_table.DataTable(
                                id="outliers_table",
                                columns=[
                                    {"name": "invoice_no", "id": "invoice_no"},
                                    {"name": "order_value", "id": "order_value"},
                                    {"name": "country", "id": "country"},
                                    {"name": "first_invoice_date", "id": "first_invoice_date"},
                                ],
                                data=[],
                                page_size=5,
                                style_table={"overflowX": "auto"},
                                style_cell={"fontFamily": "Arial", "fontSize": 12, "padding": "6px"},
                                style_header={"fontWeight": "bold"},
                            )
                        ]
                    ),
                ]
            )
        ]
    )

def data_container():
    return html.Div(
        id="container_data",
        style={"display": "none"},
        children=[
            html.Div(
                style=box_style,
                children=[
                    html.H3("Data Snapshot (Top 30 rows)", style={"marginTop": "0px"}),
                    dash_table.DataTable(
                        id="data_preview",
                        columns=[],
                        data=[],
                        page_size=10,
                        style_table={"overflowX": "auto"},
                        style_cell={"fontFamily": "Arial", "fontSize": 12, "padding": "6px"},
                        style_header={"fontWeight": "bold"},
                    )
                ]
            )
        ]
    )

# -------------------------
# Layout
# -------------------------
app.layout = html.Div(
    style={"fontFamily": "Arial", "padding": "16px", "maxWidth": "1200px", "margin": "0 auto"},
    children=[
        html.H1("E-Commerce Analytics Dashboard"),

        filters_bar(),
        kpi_row(),

        dcc.Tabs(
            id="tabs",
            value="tab-overview",
            children=[
                dcc.Tab(label="Overview", value="tab-overview"),
                dcc.Tab(label="Insights", value="tab-insights"),
                dcc.Tab(label="Data", value="tab-data"),
            ]
        ),

        # All containers always exist; we just toggle display
        overview_container(),
        insights_container(),
        data_container(),
    ]
)

# -------------------------
# Tab toggle callback (show/hide containers)
# -------------------------
@app.callback(
    Output("container_overview", "style"),
    Output("container_insights", "style"),
    Output("container_data", "style"),
    Input("tabs", "value"),
)
def toggle_tabs(tab):
    show = {"display": "block"}
    hide = {"display": "none"}
    if tab == "tab-insights":
        return hide, show, hide
    if tab == "tab-data":
        return hide, hide, show
    return show, hide, hide

# -------------------------
# Data update callback (updates everything)
# -------------------------
@app.callback(
    Output("kpi_revenue", "children"),
    Output("kpi_orders", "children"),
    Output("kpi_aov", "children"),
    Output("kpi_customers", "children"),

    Output("trend_chart", "figure"),
    Output("dist_chart", "figure"),
    Output("top_products_chart", "figure"),
    Output("country_chart", "figure"),

    Output("insight_list", "children"),
    Output("customer_pareto_text", "children"),
    Output("customer_pareto_chart", "figure"),
    Output("outliers_table", "data"),

    Output("data_preview", "columns"),
    Output("data_preview", "data"),

    Input("date_range", "start_date"),
    Input("date_range", "end_date"),
    Input("country", "value"),
)
def update_dashboard(start_date, end_date, country):
    where_country = ""
    params = {"start": start_date, "end": end_date}

    if country != "__ALL__":
        where_country = "and country = :country"
        params["country"] = country

    # ---- KPI ----
    kpi = fetch_df(f"""
        select
          sum(revenue) as total_revenue,
          count(distinct invoice_no) as total_orders,
          case when count(distinct invoice_no) = 0 then 0
               else sum(revenue) / count(distinct invoice_no) end as aov,
          count(distinct customer_id) as unique_customers
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
    """, params)

    total_revenue = float(kpi.loc[0, "total_revenue"] or 0)
    total_orders = int(kpi.loc[0, "total_orders"] or 0)
    aov = float(kpi.loc[0, "aov"] or 0)
    unique_customers = int(kpi.loc[0, "unique_customers"] or 0)

    # ---- Trend ----
    trend = fetch_df(f"""
        select date_trunc('month', invoice_date) as month,
               sum(revenue) as revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        group by 1
        order by 1
    """, params)

    # ---- Order value distribution ----
    orders = fetch_df(f"""
        select invoice_no, sum(revenue) as order_value
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        group by invoice_no
    """, params)

    # ---- Top products ----
    top_products = fetch_df(f"""
        select description, sum(revenue) as revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        group by description
        order by revenue desc
        limit 10
    """, params)

    # ---- Revenue by country (top 10) ----
    by_country = fetch_df(f"""
        select country, sum(revenue) as revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        group by country
        order by revenue desc
        limit 10
    """, {"start": start_date, "end": end_date})

    # ---- Charts ----
    fig_trend = px.line(trend, x="month", y="revenue", title="Monthly Revenue Trend")
    fig_dist = px.histogram(orders, x="order_value", nbins=40, title="Order Value Distribution")
    fig_products = px.bar(
        top_products.sort_values("revenue"),
        x="revenue", y="description",
        orientation="h",
        title="Top 10 Products by Revenue"
    )
    fig_country = px.bar(
        by_country.sort_values("revenue"),
        x="revenue", y="country",
        orientation="h",
        title="Top 10 Countries by Revenue"
    )

    # -------------------------
    # INSIGHTS
    # -------------------------
    insights = []

    if not trend.empty:
        best_row = trend.loc[trend["revenue"].idxmax()]
        best_month = best_row["month"].strftime("%Y-%m")
        best_month_rev = float(best_row["revenue"] or 0)
        insights.append(html.Li(f"Highest revenue month: {best_month} (Revenue {fmt_money(best_month_rev)})."))

    if not orders.empty:
        p95 = float(orders["order_value"].quantile(0.95))
        outlier_count = int((orders["order_value"] > p95).sum())
        insights.append(html.Li(f"High-value orders: {outlier_count:,} orders above p95 (p95 = {fmt_money(p95)})."))

    cust_orders = fetch_df(f"""
        select customer_id, count(distinct invoice_no) as orders
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
          and customer_id is not null
          and customer_id <> ''
        group by customer_id
    """, params)

    if not cust_orders.empty:
        total_cust = len(cust_orders)
        repeat_cust = int((cust_orders["orders"] > 1).sum())
        repeat_rate = (repeat_cust / total_cust) if total_cust else 0.0
        insights.append(html.Li(f"Repeat customer rate: {fmt_pct(repeat_rate)} of customers placed more than 1 order."))

    weekday = fetch_df(f"""
        select to_char(invoice_date, 'Dy') as weekday,
               extract(isodow from invoice_date) as weekday_no,
               sum(revenue) as revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        group by 1,2
        order by 3 desc
        limit 1
    """, params)

    if not weekday.empty:
        best_weekday = str(weekday.loc[0, "weekday"]).strip()
        best_weekday_rev = float(weekday.loc[0, "revenue"] or 0)
        insights.append(html.Li(f"Best weekday: {best_weekday} (Revenue {fmt_money(best_weekday_rev)})."))

    dom = fetch_df(f"""
        select extract(day from invoice_date) as day_of_month,
               sum(revenue) as revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        group by 1
        order by 2 desc
        limit 1
    """, params)

    if not dom.empty:
        best_dom = int(dom.loc[0, "day_of_month"])
        best_dom_rev = float(dom.loc[0, "revenue"] or 0)
        insights.append(html.Li(f"Best day-of-month: Day {best_dom} (Revenue {fmt_money(best_dom_rev)})."))

    prod_all = fetch_df(f"""
        select description, sum(revenue) as revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        group by description
        order by revenue desc
    """, params)

    if not prod_all.empty and prod_all["revenue"].sum():
        prod_all = prod_all.sort_values("revenue", ascending=False).reset_index(drop=True)
        total_rev = float(prod_all["revenue"].sum())
        top_n = max(1, int(round(len(prod_all) * 0.20)))
        pareto_share = float(prod_all.loc[:top_n-1, "revenue"].sum() / total_rev)
        insights.append(html.Li(f"Product Pareto: Top 20% products contribute {fmt_pct(pareto_share)} of revenue."))

    if not by_country.empty and by_country["revenue"].sum():
        total_country_rev = float(by_country["revenue"].sum())
        top_row = by_country.loc[by_country["revenue"].idxmax()]
        top_country = str(top_row["country"])
        top_country_share = float(top_row["revenue"] / total_country_rev)
        insights.append(html.Li(f"Top country (within top-10 countries): {top_country} contributes {fmt_pct(top_country_share)} of revenue."))

    # -------------------------
    # Customer Pareto
    # -------------------------
    cust_rev = fetch_df(f"""
        select customer_id, sum(revenue) as revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
          and customer_id is not null
          and customer_id <> ''
        group by customer_id
        order by revenue desc
    """, params)

    customer_pareto_text = "Customer Pareto not available (no customer_id in selected range)."
    fig_cust_pareto = px.bar(
        pd.DataFrame({"segment": [], "revenue_share": []}),
        x="segment", y="revenue_share",
        title="Customer Pareto (Revenue Share)"
    )

    if not cust_rev.empty and cust_rev["revenue"].sum():
        cust_rev = cust_rev.sort_values("revenue", ascending=False).reset_index(drop=True)
        total_cust_rev = float(cust_rev["revenue"].sum())
        top_n_cust = max(1, int(round(len(cust_rev) * 0.20)))
        top_share = float(cust_rev.loc[:top_n_cust-1, "revenue"].sum() / total_cust_rev)
        rest_share = 1 - top_share

        customer_pareto_text = (
            f"Top 20% customers contribute {fmt_pct(top_share)} of revenue "
            f"(remaining 80% contribute {fmt_pct(rest_share)})."
        )

        pareto_df = pd.DataFrame({
            "segment": ["Top 20% customers", "Remaining 80%"],
            "revenue_share": [top_share, rest_share]
        })
        fig_cust_pareto = px.bar(pareto_df, x="segment", y="revenue_share",
                                 title="Customer Pareto (Revenue Share)")

    # -------------------------
    # Top 5 outlier orders
    # -------------------------
    outliers = fetch_df(f"""
        select
          invoice_no,
          sum(revenue) as order_value,
          min(country) as country,
          min(invoice_date)::date as first_invoice_date
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        group by invoice_no
        order by order_value desc
        limit 5
    """, params)

    outliers_data = []
    if not outliers.empty:
        outliers["order_value"] = outliers["order_value"].apply(fmt_money)
        outliers["first_invoice_date"] = outliers["first_invoice_date"].astype(str)
        outliers_data = outliers.to_dict("records")

    # -------------------------
    # Data preview
    # -------------------------
    preview = fetch_df(f"""
        select invoice_no, stock_code, description, quantity, invoice_date, unit_price, customer_id, country, revenue
        from {TABLE_NAME}
        where invoice_date::date between :start and :end
        {where_country}
        order by invoice_date asc
        limit 30
    """, params)

    preview_cols = [{"name": c, "id": c} for c in preview.columns]
    preview_data = preview.to_dict("records")

    return (
        fmt_money(total_revenue),
        fmt_int(total_orders),
        fmt_money(aov),
        fmt_int(unique_customers),

        fig_trend,
        fig_dist,
        fig_products,
        fig_country,

        insights,
        customer_pareto_text,
        fig_cust_pareto,
        outliers_data,

        preview_cols,
        preview_data,
    )

if __name__ == "__main__":
    app.run(debug=True)
