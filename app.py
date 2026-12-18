from pathlib import Path
import pandas as pd
import plotly.express as px
import streamlit as st
st.set_page_config(
    page_title="Sales Analysis Dashboard",
    page_icon=":bar_chart:",
    layout="wide",
)
st.markdown(
    """
    <style>
    .block-container {padding-top: 1.2rem; padding-bottom: 1rem;}
    .title-banner {
        background: linear-gradient(90deg, #1f4e79, #2e86c1);
        padding: 18px 24px; border-radius: 12px; margin-bottom: 18px;
    }
    .title-banner h1 {color: white; margin: 0; font-size: 2rem;}
    .title-banner p {color: #d6eaf8; margin: 4px 0 0 0; font-size: 0.95rem;}
    .kpi-card {
        background: linear-gradient(135deg, #1f4e79, #2e86c1);
        padding: 16px 10px; border-radius: 12px; text-align: center;
        box-shadow: 0 3px 8px rgba(0,0,0,0.20);
    }
    .kpi-label {color: #d6eaf8; font-size: 0.85rem; letter-spacing: 0.5px;}
    .kpi-value {color: white; font-size: 1.7rem; font-weight: 700; margin-top: 4px;}
    </style>
    """,
    unsafe_allow_html=True,
)
st.markdown(
    """
    <div class="title-banner">
        <h1>Sales Analysis Dashboard</h1>
        <p>Superstore Sales | Interactive Business Intelligence Report</p>
    </div>
    """,
    unsafe_allow_html=True,
)
DATA_FILE = Path(__file__).resolve().parent / "Cleaned_Sales.csv"
@st.cache_data
def load_data(file_path):
    data = pd.read_csv(file_path, parse_dates=["order_date", "ship_date"])
    return data
if not DATA_FILE.exists():
    st.error(f"Data file not found: {DATA_FILE}. Run the EDA notebook first.")
    st.stop()
df = load_data(DATA_FILE)
COLORS = ["#1f4e79", "#2e86c1", "#5dade2", "#e67e22", "#27ae60", "#8e44ad",
          "#c0392b", "#16a085", "#f1c40f", "#7f8c8d", "#34495e"]
def money(value):
    """1234567 -> '$ 1.23M',  45678 -> '$ 45.7K'"""
    if abs(value) >= 1_000_000:
        return f"$ {value / 1_000_000:.2f}M"
    if abs(value) >= 1_000:
        return f"$ {value / 1_000:.1f}K"
    return f"$ {value:.2f}"
def kpi_card(label, value):
    return (
        f'<div class="kpi-card"><div class="kpi-label">{label}</div>'
        f'<div class="kpi-value">{value}</div></div>'
    )
def style_chart(fig, title, height=380):
    fig.update_layout(
        title=dict(text=title, font=dict(size=17, color="#1f4e79")),
        template="plotly_white",
        height=height, autosize=True,
        margin=dict(l=10, r=10, t=55, b=10),
        legend_title_text="",
    )
    return fig
def show_chart(fig):
        st.plotly_chart(fig, use_container_width=True, theme=None)
st.sidebar.title("Filters")
# 1) Region
region_list = sorted(df["region"].unique())
selected_regions = st.sidebar.multiselect("Region", region_list, default=region_list)
# 2) Category
category_list = sorted(df["category"].unique())
selected_categories = st.sidebar.multiselect("Category", category_list, default=category_list)
# 3) Sub-Category (depends on the selected categories)
sub_list = sorted(df[df["category"].isin(selected_categories)]["sub_category"].unique())
selected_subs = st.sidebar.multiselect("Sub-Category", sub_list, default=sub_list)
# 4) Customer Segment
segment_list = sorted(df["segment"].unique())
selected_segments = st.sidebar.multiselect("Customer Segment", segment_list, default=segment_list)
# 5) Order Date
min_date = df["order_date"].min().date()
max_date = df["order_date"].max().date()
date_range = st.sidebar.date_input(
    "Order Date", value=(min_date, max_date), min_value=min_date, max_value=max_date
)
if len(date_range) != 2:
    st.info("Please select both a start date and an end date in the sidebar.")
    st.stop()
start_date, end_date = date_range
mask = (
    df["region"].isin(selected_regions)
    & df["category"].isin(selected_categories)
    & df["sub_category"].isin(selected_subs)
    & df["segment"].isin(selected_segments)
    & (df["order_date"] >= pd.Timestamp(start_date))
    & (df["order_date"] < pd.Timestamp(end_date) + pd.Timedelta(days=1))
)
filtered = df[mask]
if filtered.empty:
    st.warning("No data matches the selected filters. Please change the filters.")
    st.stop()
total_sales = filtered["sales"].sum()
total_profit = filtered["profit"].sum()
total_orders = filtered["order_id"].nunique()
total_quantity = filtered["quantity"].sum()
average_order_value = total_sales / total_orders
col1, col2, col3, col4, col5 = st.columns(5)
col1.markdown(kpi_card("TOTAL SALES", money(total_sales)), unsafe_allow_html=True)
col2.markdown(kpi_card("TOTAL PROFIT (EST.)", money(total_profit)), unsafe_allow_html=True)
col3.markdown(kpi_card("TOTAL ORDERS", f"{total_orders:,}"), unsafe_allow_html=True)
col4.markdown(kpi_card("TOTAL QUANTITY", f"{total_quantity:,}"), unsafe_allow_html=True)
aov_text = f"$ {average_order_value:,.2f}"
col5.markdown(kpi_card("AVG ORDER VALUE", aov_text), unsafe_allow_html=True)
st.write("")
left, right = st.columns([2, 1])
with left:
    monthly = filtered.set_index("order_date")["sales"].resample("MS").sum().reset_index()
    fig = px.line(monthly, x="order_date", y="sales", markers=True,
                  color_discrete_sequence=[COLORS[0]],
                  labels={"order_date": "Month", "sales": "Sales ($)"})
    fig.update_traces(fill="tozeroy", fillcolor="rgba(46,134,193,0.15)")
    show_chart(style_chart(fig, "Monthly Sales Trend"))
with right:
    segment_sales = filtered.groupby("segment")["sales"].sum().reset_index()
    fig = px.pie(segment_sales, names="segment", values="sales", hole=0.45,
                 color_discrete_sequence=COLORS)
    fig.update_traces(textinfo="percent+label")
    show_chart(style_chart(fig, "Sales by Customer Segment"))
    left, right = st.columns(2)
with left:
    region_sales = filtered.groupby("region")["sales"].sum().sort_values(ascending=False)
    region_sales = region_sales.reset_index()
    fig = px.bar(region_sales, x="region", y="sales", color="region", text_auto=".2s",
                 color_discrete_sequence=COLORS,
                 labels={"region": "Region", "sales": "Sales ($)"})
    fig.update_layout(showlegend=False)
    show_chart(style_chart(fig, "Sales by Region"))
with right:
    category_profit = filtered.groupby("category")["profit"].sum().sort_values().reset_index()
    fig = px.bar(category_profit, x="profit", y="category", orientation="h",
                 color_discrete_sequence=[COLORS[1]],
                 labels={"profit": "Estimated Profit ($)", "category": ""})
    show_chart(style_chart(fig, "Profit by Category"))
left, right = st.columns(2)
with left:
    sub_sales = filtered.groupby("sub_category")["sales"].sum().nlargest(15)
    sub_sales = sub_sales.sort_values().reset_index()
    fig = px.bar(sub_sales, x="sales", y="sub_category", orientation="h",
                 color_discrete_sequence=[COLORS[0]],
                 labels={"sales": "Sales ($)", "sub_category": ""})
    show_chart(style_chart(fig, "Sales by Sub-Category", height=450))
with right:
    top_customers = filtered.groupby("customer_name")["sales"].sum().nlargest(10)
    top_customers = top_customers.sort_values().reset_index()
    fig = px.bar(top_customers, x="sales", y="customer_name", orientation="h",
                 color_discrete_sequence=[COLORS[3]],
                 labels={"sales": "Sales ($)", "customer_name": ""})
    show_chart(style_chart(fig, "Top 10 Customers by Sales", height=450))
    left, right = st.columns(2)
with left:
    category_quantity = filtered.groupby("category")["quantity"].sum().sort_values()
    category_quantity = category_quantity.reset_index()
    fig = px.bar(category_quantity, x="quantity", y="category", orientation="h",
                 color_discrete_sequence=[COLORS[4]],
                 labels={"quantity": "Items Sold", "category": ""})
    show_chart(style_chart(fig, "Quantity Sold by Category", height=450))
with right:
    scatter_data = filtered.groupby(["category", "sub_category"]).agg(
        sales=("sales", "sum"),
        profit=("profit", "sum"),
        quantity=("quantity", "sum"),
    ).reset_index()
    fig = px.scatter(scatter_data, x="sales", y="profit", size="quantity",
                     color="category", hover_name="sub_category",
                     color_discrete_sequence=COLORS, size_max=40,
                     labels={"sales": "Sales ($)", "profit": "Estimated Profit ($)"})
    show_chart(style_chart(fig, "Sales vs Profit Analysis", height=450))
left, right = st.columns(2)
with left:
    ship = filtered["ship_mode"].value_counts().reset_index()
    ship.columns = ["ship_mode", "items"]
    fig = px.pie(ship, names="ship_mode", values="items", hole=0.45,
                 color_discrete_sequence=COLORS)
    fig.update_traces(textinfo="percent+label")
    show_chart(style_chart(fig, "Items Sold by Ship Mode"))
with right:
    state_sales = filtered.groupby("state")["sales"].sum().nlargest(10).reset_index()
    fig = px.bar(state_sales, x="state", y="sales", text_auto=".2s",
                 color_discrete_sequence=[COLORS[1]],
                 labels={"state": "State", "sales": "Sales ($)"})
    show_chart(style_chart(fig, "Top 10 States by Sales"))
    # Row 6: two optional extra charts
left, right = st.columns(2)

with left:
    yearly = filtered.groupby("year")["sales"].sum().reset_index()
    fig = px.bar(yearly, x="year", y="sales", text_auto=".2s",
                 color_discrete_sequence=[COLORS[0]],
                 labels={"year": "Year", "sales": "Sales ($)"})
    fig.update_xaxes(type="category")
    show_chart(style_chart(fig, "Sales by Year"))

with right:
    shipping = filtered.groupby("ship_mode")["shipping_days"].mean().reset_index()
    fig = px.bar(shipping, x="ship_mode", y="shipping_days", text_auto=".1f",
                 color_discrete_sequence=[COLORS[3]],
                 labels={"ship_mode": "Ship Mode", "shipping_days": "Average Days"})
    show_chart(style_chart(fig, "Average Shipping Days by Ship Mode"))
with st.expander("View filtered data"):
    st.dataframe(filtered.head(500))
    csv_data = filtered.to_csv(index=False).encode("utf-8")
    st.download_button("Download CSV", csv_data, "filtered_sales.csv", "text/csv")
st.caption(
    "Note: the dataset has no Profit or Quantity columns. Estimated Profit = Sales x "
    "category margin (Furniture 5%, Office Supplies 17%, Technology 14%, assumed). "
    "Quantity = number of order lines. Data: Superstore Sales (Kaggle), 2015-2018, USD."
)
