from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st

DATA_DIR = Path(__file__).resolve().parent.parent / "Dataset" / "cleaned"

BLUE, ORANGE = "#257de0", "#f47230"
INK, INK_2, GRID, AXIS, MUTED = "#191919", "#666666", "#e7e7e7", "#c2c2c2", "#c9c9c9"
FONT = "system-ui, -apple-system, 'Segoe UI', sans-serif"

# 2016 and Sep–Oct 2018 hold only a handful of orders: the edges of data collection, not real demand.
FIRST_FULL_MONTH, LAST_FULL_MONTH = "2017-01", "2018-08"

DELAY_BINS = [-np.inf, -14, -7, 0, 3, 7, 14, np.inf]
DELAY_LABELS = ["14+ days early", "7–14 early", "0–7 early", "1–3 late", "4–7 late", "8–14 late", "14+ days late"]

CLUSTER_ACTIONS = {
    "Dormant Big Spenders": "Win-back offer built on the category of their first purchase; promote installments on high-ticket items.",
    "Unhappy Customers": "Service recovery first (apology + voucher). Hold promotions until delivery issues in their region are fixed.",
    "Dormant Low Spenders": "Automated email/push only. A free-shipping threshold can lift basket size.",
    "Recent Happy Buyers": "Second-purchase nudge within 90 days, while the good experience is fresh.",
    "Repeat Buyers": "Loyalty perks and early access. Interview a sample to learn why they came back.",
}

st.set_page_config(page_title="Olist marketplace performance", layout="wide")


@st.cache_data
def load_orders() -> pd.DataFrame:
    columns = [
        "order_id", "order_status", "purchase_month", "customer_state", "main_category",
        "order_value", "review_score", "is_delivered", "is_late", "delay_days",
        "delivery_days", "estimated_days",
    ]
    orders = pd.read_parquet(DATA_DIR / "orders_master.parquet", columns=columns)
    orders = orders[orders["purchase_month"].between(FIRST_FULL_MONTH, LAST_FULL_MONTH)].copy()
    orders["is_sold"] = ~orders["order_status"].isin(["canceled", "unavailable"]) & orders["order_value"].notna()
    orders["delay_bucket"] = pd.cut(orders["delay_days"], DELAY_BINS, labels=DELAY_LABELS)
    return orders


@st.cache_data
def load_customer_segments() -> pd.DataFrame:
    return pd.read_parquet(DATA_DIR / "customer_segments.parquet")


def format_brl(value: float) -> str:
    if value >= 1e6:
        return f"R$ {value / 1e6:.1f}M"
    if value >= 1e3:
        return f"R$ {value / 1e3:.0f}K"
    return f"R$ {value:,.0f}"


def style_figure(fig: go.Figure, height: int = 340) -> go.Figure:
    axis_style = dict(gridcolor=GRID, linecolor=AXIS, zeroline=False, tickfont=dict(color=INK_2), title_font=dict(color=INK_2))
    fig.update_layout(
        height=height,
        margin=dict(l=0, r=16, t=8, b=0),
        font=dict(family=FONT, size=13, color=INK),
        plot_bgcolor="white",
        paper_bgcolor="white",
        barcornerradius=4,
        bargap=0.3,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="left", x=0, title=None),
        hoverlabel=dict(bgcolor="white", bordercolor=GRID, font=dict(family=FONT, color=INK)),
    )
    fig.update_xaxes(**axis_style)
    fig.update_yaxes(**axis_style)
    return fig


def show_chart(fig: go.Figure, table: pd.DataFrame, height: int = 340) -> None:
    st.plotly_chart(style_figure(fig, height), width="stretch", config={"displayModeBar": False})
    with st.expander("Data table"):
        st.dataframe(table, width="stretch")


orders = load_orders()
customer_segments = load_customer_segments()

st.title("Olist marketplace performance, 2017–2018")
st.caption(
    "Orders from Olist, a Brazilian marketplace connecting small sellers to large retail channels "
    "(public dataset, Kaggle). Revenue = item price + freight on orders that were not canceled."
)

months = sorted(orders["purchase_month"].unique())
states_by_volume = orders["customer_state"].value_counts().index.tolist()

filter_months, filter_states = st.columns([3, 2])
start_month, end_month = filter_months.select_slider(
    "Purchase month", options=months, value=(months[0], months[-1])
)
selected_states = filter_states.multiselect(
    "Customer state", states_by_volume, placeholder="All states (ordered by number of orders)"
)

in_scope = orders["purchase_month"].between(start_month, end_month)
if selected_states:
    in_scope &= orders["customer_state"].isin(selected_states)
scoped = orders[in_scope]
sold = scoped[scoped["is_sold"]]
delivered = scoped[scoped["is_delivered"] & scoped["delay_days"].notna()]

if sold.empty:
    st.warning("No sold orders match this month range and state selection. Widen the month range or clear the state filter.")
    st.stop()

tab_sales, tab_delivery, tab_customers = st.tabs(["Sales", "Delivery & reviews", "Customer segments"])

with tab_sales:
    revenue_col, orders_col, aov_col, review_col = st.columns(4)
    revenue_col.metric("Revenue", format_brl(sold["order_value"].sum()))
    orders_col.metric("Orders sold", f"{len(sold):,}")
    aov_col.metric("Average order value", f"R$ {sold['order_value'].mean():,.2f}")
    review_col.metric("Average review", f"{sold['review_score'].mean():.2f} ★")

    monthly = (
        sold.groupby("purchase_month")
            .agg(revenue=("order_value", "sum"), orders=("order_id", "count"))
            .reset_index()
    )
    peak = monthly.loc[monthly["revenue"].idxmax()]
    peak_label = pd.Period(peak["purchase_month"]).strftime("%B %Y")
    if len(monthly) == 1:
        st.subheader(f"Revenue in {peak_label}: {format_brl(peak['revenue'])}")
    else:
        st.subheader(f"Revenue peaked in {peak_label} at {format_brl(peak['revenue'])}")
    if peak["purchase_month"] == "2017-11":
        st.caption("November 2017 includes Black Friday (24 Nov), the single biggest sales day in the data.")
    monthly_fig = go.Figure(go.Scatter(
        x=pd.PeriodIndex(monthly["purchase_month"], freq="M").to_timestamp(),
        y=monthly["revenue"],
        mode="lines+markers",
        line=dict(color=BLUE, width=2),
        marker=dict(size=7, line=dict(color="white", width=2)),
        customdata=monthly["orders"],
        hovertemplate="%{x|%b %Y}<br>Revenue: R$ %{y:,.0f}<br>Orders: %{customdata:,}<extra></extra>",
    ))
    monthly_fig.update_yaxes(title="Revenue (R$)", rangemode="tozero")
    show_chart(monthly_fig, monthly.rename(columns={"purchase_month": "month"}))

    category_col, state_col = st.columns(2)
    with category_col:
        by_category = sold.groupby("main_category")["order_value"].agg(revenue="sum", orders="count")
        by_category = by_category.sort_values("revenue", ascending=False)
        top_categories = by_category.head(10)
        top_share = top_categories["revenue"].sum() / by_category["revenue"].sum()
        st.subheader(f"The top 10 of {len(by_category)} categories bring in {top_share:.0%} of revenue")
        category_fig = go.Figure(go.Bar(
            x=top_categories["revenue"][::-1],
            y=top_categories.index[::-1].str.replace("_", " "),
            orientation="h",
            marker_color=BLUE,
            customdata=top_categories["orders"][::-1],
            hovertemplate="%{y}<br>Revenue: R$ %{x:,.0f}<br>Orders: %{customdata:,}<extra></extra>",
        ))
        category_fig.update_xaxes(title="Revenue (R$), by the order's main category")
        category_fig.update_yaxes(showgrid=False)
        show_chart(category_fig, by_category, height=380)

    with state_col:
        by_state = sold.groupby("customer_state")["order_value"].agg(revenue="sum", orders="count")
        by_state = by_state.sort_values("revenue", ascending=False)
        by_state["revenue_share"] = by_state["revenue"] / by_state["revenue"].sum()
        top_states = by_state.head(10)
        if len(by_state) >= 3:
            leaders = ", ".join(by_state.index[:3])
            st.subheader(f"{leaders} account for {by_state['revenue_share'].iloc[:3].sum():.0%} of revenue")
        else:
            st.subheader("Revenue by customer state")
        state_fig = go.Figure(go.Bar(
            x=top_states["revenue"][::-1],
            y=top_states.index[::-1],
            orientation="h",
            marker_color=BLUE,
            customdata=np.stack([top_states["orders"][::-1], top_states["revenue_share"][::-1]], axis=-1),
            hovertemplate="%{y}<br>Revenue: R$ %{x:,.0f}<br>Share: %{customdata[1]:.1%}<br>Orders: %{customdata[0]:,}<extra></extra>",
        ))
        state_fig.update_xaxes(title="Revenue (R$)")
        state_fig.update_yaxes(showgrid=False)
        show_chart(state_fig, by_state, height=380)

with tab_delivery:
    if delivered.empty:
        st.info("No delivered orders in this selection, so delivery metrics are unavailable.")
    else:
        late_rate = delivered["is_late"].mean()
        reviewed = delivered.dropna(subset=["review_score"])
        late_score = reviewed.loc[reviewed["is_late"] == 1, "review_score"].mean()
        ontime_score = reviewed.loc[reviewed["is_late"] == 0, "review_score"].mean()

        headline = f"{late_rate:.1%} of delivered orders arrived late"
        if not np.isnan(late_score):
            headline += f", and those orders average {late_score:.1f} ★ against {ontime_score:.1f} ★ for on-time ones"
        st.subheader(headline)

        actual_col, promised_col, late_col, bad_col = st.columns(4)
        actual_col.metric("Median delivery time", f"{delivered['delivery_days'].median():.1f} days")
        promised_col.metric("Median promised time", f"{delivered['estimated_days'].median():.1f} days")
        late_col.metric("Late deliveries", f"{late_rate:.1%}")
        late_reviews = reviewed.loc[reviewed["is_late"] == 1, "review_score"]
        if not late_reviews.empty:
            bad_col.metric("1–2 ★ reviews on late orders", f"{(late_reviews <= 2).mean():.0%}")

        st.markdown("##### Average review by days delivered vs. promised")
        by_delay = (
            reviewed.groupby("delay_bucket", observed=True)
                    .agg(avg_review=("review_score", "mean"), orders=("order_id", "count"))
                    .reset_index()
        )
        delay_colors = [ORANGE if "late" in str(bucket) else BLUE for bucket in by_delay["delay_bucket"]]
        delay_fig = go.Figure(go.Bar(
            x=by_delay["delay_bucket"].astype(str),
            y=by_delay["avg_review"],
            marker_color=delay_colors,
            text=by_delay["avg_review"].map("{:.2f}".format),
            textposition="outside",
            customdata=by_delay["orders"],
            hovertemplate="%{x}<br>Average review: %{y:.2f} ★<br>Orders: %{customdata:,}<extra></extra>",
        ))
        delay_fig.update_yaxes(title="Average review (★)", range=[0, 5.3])
        delay_fig.update_xaxes(title="Delivered vs. promised date  (blue = on time, orange = late)", showgrid=False)
        show_chart(delay_fig, by_delay)

        state_late_col, monthly_late_col = st.columns(2)
        with state_late_col:
            by_state_late = (
                delivered.groupby("customer_state")
                         .agg(late_rate=("is_late", "mean"), orders=("order_id", "count"),
                              median_days=("delivery_days", "median"))
                         .query("orders >= 100")
                         .sort_values("late_rate", ascending=False)
            )
            st.markdown("##### Late-delivery rate by state")
            st.caption(f"States with 100+ delivered orders. Orange = above the overall rate of {late_rate:.1%}.")
            if by_state_late.empty:
                st.info("Too few delivered orders per state in this selection. Widen the month range to compare states.")
            else:
                state_late_fig = go.Figure(go.Bar(
                    x=by_state_late.index,
                    y=by_state_late["late_rate"],
                    marker_color=[ORANGE if rate > late_rate else MUTED for rate in by_state_late["late_rate"]],
                    customdata=np.stack([by_state_late["orders"], by_state_late["median_days"]], axis=-1),
                    hovertemplate="%{x}<br>Late: %{y:.1%}<br>Median delivery: %{customdata[1]:.0f} days"
                                  "<br>Orders: %{customdata[0]:,}<extra></extra>",
                ))
                state_late_fig.update_yaxes(title="Late deliveries", tickformat=".0%")
                state_late_fig.update_xaxes(showgrid=False)
                show_chart(state_late_fig, by_state_late)

        with monthly_late_col:
            monthly_late = delivered.groupby("purchase_month")["is_late"].mean().reset_index()
            worst = monthly_late.loc[monthly_late["is_late"].idxmax()]
            worst_label = pd.Period(worst["purchase_month"]).strftime("%b %Y")
            st.markdown("##### Late-delivery rate by purchase month")
            st.caption(f"Worst month: {worst_label} at {worst['is_late']:.1%}.")
            monthly_late_fig = go.Figure(go.Scatter(
                x=pd.PeriodIndex(monthly_late["purchase_month"], freq="M").to_timestamp(),
                y=monthly_late["is_late"],
                mode="lines+markers",
                line=dict(color=ORANGE, width=2),
                marker=dict(size=7, line=dict(color="white", width=2)),
                hovertemplate="%{x|%b %Y}<br>Late: %{y:.1%}<extra></extra>",
            ))
            monthly_late_fig.update_yaxes(title="Late deliveries", tickformat=".0%", rangemode="tozero")
            show_chart(monthly_late_fig, monthly_late.rename(columns={"is_late": "late_rate"}))

with tab_customers:
    segments_in_scope = customer_segments
    if selected_states:
        segments_in_scope = customer_segments[customer_segments["state"].isin(selected_states)]
    st.caption(
        "Customers are grouped with K-Means on recency, frequency, spend and review score, using their full purchase "
        "history up to Sep 2018. The state filter applies here; the month filter does not."
    )

    cluster_summary = (
        segments_in_scope.groupby("cluster_name")
            .agg(customers=("customer_unique_id", "count"), revenue=("monetary", "sum"),
                 median_days_since_purchase=("recency", "median"), median_spend=("monetary", "median"),
                 avg_review=("avg_review", "mean"), repeat_rate=("is_repeat", "mean"))
            .sort_values("revenue", ascending=False)
    )
    cluster_summary["customer_share"] = cluster_summary["customers"] / cluster_summary["customers"].sum()
    cluster_summary["revenue_share"] = cluster_summary["revenue"] / cluster_summary["revenue"].sum()

    top_cluster = cluster_summary.index[0]
    st.subheader(
        f"{top_cluster} are {cluster_summary.loc[top_cluster, 'customer_share']:.0%} of customers "
        f"and {cluster_summary.loc[top_cluster, 'revenue_share']:.0%} of revenue"
    )

    ordered = cluster_summary.sort_values("revenue_share")
    share_fig = go.Figure([
        go.Bar(name="Share of revenue", y=ordered.index, x=ordered["revenue_share"], orientation="h",
               marker_color=ORANGE, text=ordered["revenue_share"].map("{:.0%}".format), textposition="outside",
               hovertemplate="%{y}<br>Revenue share: %{x:.1%}<extra></extra>"),
        go.Bar(name="Share of customers", y=ordered.index, x=ordered["customer_share"], orientation="h",
               marker_color=BLUE, text=ordered["customer_share"].map("{:.0%}".format), textposition="outside",
               hovertemplate="%{y}<br>Customer share: %{x:.1%}<extra></extra>"),
    ])
    share_fig.update_layout(barmode="group", bargroupgap=0.08, legend_traceorder="reversed")
    share_fig.update_xaxes(tickformat=".0%", range=[0, ordered[["revenue_share", "customer_share"]].max().max() * 1.15])
    share_fig.update_yaxes(showgrid=False)
    show_chart(share_fig, cluster_summary, height=360)

    st.markdown("##### What to do with each segment")
    # A markdown table, because st.dataframe truncates long text instead of wrapping it.
    playbook_rows = [
        "| Segment | Customers | Median spend | Days since last order | Avg review | Recommended action |",
        "|---|--:|--:|--:|--:|---|",
    ]
    for cluster_name, row in cluster_summary.iterrows():
        playbook_rows.append(
            f"| **{cluster_name}** | {row['customers']:,.0f} | R$ {row['median_spend']:,.0f} "
            f"| {row['median_days_since_purchase']:.0f} | {row['avg_review']:.2f} ★ | {CLUSTER_ACTIONS[cluster_name]} |"
        )
    st.markdown("\n".join(playbook_rows))

    st.markdown("##### Export a segment for a campaign")
    chosen_cluster = st.selectbox("Segment", cluster_summary.index)
    campaign_list = (
        segments_in_scope.loc[segments_in_scope["cluster_name"] == chosen_cluster,
                              ["customer_unique_id", "state", "last_purchase", "frequency", "monetary", "avg_review", "rfm_segment"]]
        .sort_values("monetary", ascending=False)
    )
    st.caption("Top 200 by total spend shown; the download contains the whole segment.")
    st.dataframe(
        campaign_list.head(200),
        width="stretch",
        hide_index=True,
        column_config={
            "customer_unique_id": "Customer ID",
            "state": "State",
            "last_purchase": st.column_config.DatetimeColumn("Last purchase", format="YYYY-MM-DD"),
            "frequency": st.column_config.NumberColumn("Orders", format="%d"),
            "monetary": st.column_config.NumberColumn("Total spend", format="R$ %.2f"),
            "avg_review": st.column_config.NumberColumn("Avg review", format="%.1f ★"),
            "rfm_segment": "RFM segment",
        },
    )
    st.download_button(
        f"Download all {len(campaign_list):,} customers in {chosen_cluster} (CSV)",
        campaign_list.to_csv(index=False).encode("utf-8"),
        file_name=f"segment_{chosen_cluster.lower().replace(' ', '_')}.csv",
        mime="text/csv",
    )
