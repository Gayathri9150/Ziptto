"""
Reusable dark-navy CFO-styled Plotly charts for the Zippto Night Owl dashboard.
"""

import plotly.graph_objects as go

# CFO Palette (Dark Navy + White + Crisp Accents)
NAVY = "#0B1F3A"
NAVY_MID = "#1E3A5F"
BLUE = "#2563EB"
SKY = "#38BDF8"
SLATE = "#64748B"
GRID = "#E2E8F0"
GREEN = "#059669"
RED = "#DC2626"
AMBER = "#D97706"
BG_WHITE = "#FFFFFF"

CITY_COLORS = {
    "Bengaluru": "#0B1F3A",
    "Mumbai": "#2563EB",
    "Gurugram": "#D97706",
    "Hyderabad": "#DC2626",
}


def apply_cfo_layout(fig, title="", height=360, yaxis_title="", xaxis_title="", barmode="group", show_legend=True):
    fig.update_layout(
        title=dict(text=f"<b>{title}</b>", font=dict(size=14.5, color=NAVY), x=0.015, y=0.95),
        height=height,
        paper_bgcolor=BG_WHITE,
        plot_bgcolor=BG_WHITE,
        font=dict(family="Inter, Segoe UI, Arial, sans-serif", size=12, color="#1E293B"),
        margin=dict(l=52, r=28, t=58, b=48),
        barmode=barmode,
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1.0, font=dict(size=11, color="#334155")),
        hovermode="x unified",
        hoverlabel=dict(bgcolor=NAVY, font_color="#FFFFFF", font_size=12, bordercolor=NAVY),
        xaxis=dict(
            title=dict(text=xaxis_title, font=dict(size=11.5, color="#475569")),
            showgrid=False,
            linecolor="#CBD5E1",
            tickfont=dict(size=11, color="#334155"),
        ),
        yaxis=dict(
            title=dict(text=yaxis_title, font=dict(size=11.5, color="#475569")),
            showgrid=True,
            gridcolor="#EDF2F7",
            gridwidth=1,
            zeroline=True,
            zerolinecolor="#94A3B8",
            tickfont=dict(size=11, color="#334155"),
        ),
    )
    return fig


def chart_weekly_orders(weekly_df):
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=weekly_df["week_label"],
            y=weekly_df["day_orders"],
            name="Day Orders (04:00–23:59)",
            marker_color=BLUE,
            hovertemplate="Day: %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=weekly_df["week_label"],
            y=weekly_df["night_orders"],
            name="Night Orders (00:00–03:59)",
            marker_color=NAVY,
            hovertemplate="Night: %{y:,.0f}<extra></extra>",
        )
    )
    apply_cfo_layout(fig, "Weekly Delivered Orders (Day vs Night)", height=360, yaxis_title="Orders", barmode="stack")
    return fig


def chart_hourly_demand(hourly_df):
    colors = [NAVY if 0 <= h < 4 else BLUE for h in hourly_df["order_hour_ist"]]
    fig = go.Figure(
        go.Bar(
            x=hourly_df["hour_label"],
            y=hourly_df["orders"],
            marker_color=colors,
            hovertemplate="Hour %{x} IST<br>Orders: %{y:,.0f}<extra></extra>",
            name="Orders",
        )
    )
    apply_cfo_layout(fig, "Orders by Hour of Day (IST — Dark Navy = Night Window)", height=340, yaxis_title="Orders", show_legend=False)
    return fig


def chart_night_vs_day_metrics(categories, night_vals, day_vals, title, yaxis_title, fmt_prefix="", fmt_suffix="", decimals=2):
    fig = go.Figure()
    fig.add_trace(
        go.Bar(
            x=categories,
            y=night_vals,
            name="Night (00:00–03:59 IST)",
            marker_color=NAVY,
            text=[f"{fmt_prefix}{v:,.{decimals}f}{fmt_suffix}" for v in night_vals],
            textposition="outside",
            hovertemplate=f"Night: {fmt_prefix}%{{y:,.{decimals}f}}{fmt_suffix}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Bar(
            x=categories,
            y=day_vals,
            name="Day (04:00–23:59 IST)",
            marker_color=BLUE,
            text=[f"{fmt_prefix}{v:,.{decimals}f}{fmt_suffix}" for v in day_vals],
            textposition="outside",
            hovertemplate=f"Day: {fmt_prefix}%{{y:,.{decimals}f}}{fmt_suffix}<extra></extra>",
        )
    )
    apply_cfo_layout(fig, title, height=340, yaxis_title=yaxis_title, barmode="group")
    fig.update_layout(hovermode="closest")
    fig.update_yaxes(automargin=True)
    return fig


def chart_city_net_gmv(city_df):
    fig = go.Figure(
        go.Bar(
            x=city_df["city"],
            y=city_df["net_gmv"],
            marker_color=[CITY_COLORS.get(c, BLUE) for c in city_df["city"]],
            text=[f"₹{v / 1e7:.2f} Cr" for v in city_df["net_gmv"]],
            textposition="outside",
            customdata=city_df[["gross_gmv", "refunded_gmv", "orders"]].values,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Net GMV: ₹%{y:,.2f}<br>"
                "Gross GMV: ₹%{customdata[0]:,.2f}<br>"
                "Refunded: ₹%{customdata[1]:,.2f}<br>"
                "Orders: %{customdata[2]:,.0f}<extra></extra>"
            ),
        )
    )
    apply_cfo_layout(fig, "Net GMV by City (GMV Minus Refunds)", height=360, yaxis_title="Net GMV (₹)", show_legend=False)
    fig.update_layout(hovermode="closest")
    return fig


def chart_city_night_cm(city_night_df):
    colors = [GREEN if v >= 0 else RED for v in city_night_df["cm_per_order_primary"]]
    fig = go.Figure(
        go.Bar(
            x=city_night_df["city"],
            y=city_night_df["cm_per_order_primary"],
            marker_color=colors,
            text=[f"₹{v:,.2f}" for v in city_night_df["cm_per_order_primary"]],
            textposition="outside",
            customdata=city_night_df[["orders", "cm_var_per_order_primary", "store_cost_per_order"]].values,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Fully Loaded CM/Order: ₹%{y:,.2f}<br>"
                "Variable CM/Order: ₹%{customdata[1]:,.2f}<br>"
                "Store Fixed Cost/Order: ₹%{customdata[2]:,.2f}<br>"
                "Night Orders: %{customdata[0]:,.0f}<extra></extra>"
            ),
        )
    )
    apply_cfo_layout(fig, "Fully Loaded Night CM per Order by City", height=360, yaxis_title="₹ per Night Order", show_legend=False)
    fig.update_layout(hovermode="closest")
    fig.add_hline(y=0, line_width=1.5, line_color=NAVY)
    return fig


def chart_night_cm_waterfall(econ):
    goods_margin = 0.22 * (econ["gross_gmv"] - econ["discount"]) / econ["orders"] if econ["orders"] else 0
    fee = econ["fee_per_order"]
    rider = -econ["rider_per_order"]
    pack = -econ["pack_per_order"]
    store = -econ["store_cost_per_order"]
    cm = econ["cm_per_order_primary"]

    fig = go.Figure(
        go.Waterfall(
            name="Night Unit Economics",
            orientation="v",
            measure=["relative", "relative", "relative", "relative", "total", "relative", "total"],
            x=[
                "22% Goods<br>Margin",
                "Delivery<br>Fee",
                "Rider<br>Cost",
                "Packaging<br>Cost",
                "Variable<br>CM",
                "Night Store<br>Fixed Cost",
                "Fully Loaded<br>CM",
            ],
            y=[goods_margin, fee, rider, pack, 0, store, 0],
            text=[
                f"+₹{goods_margin:.2f}",
                f"+₹{fee:.2f}",
                f"₹{rider:.2f}",
                f"₹{pack:.2f}",
                f"₹{econ['cm_var_per_order_primary']:.2f}",
                f"₹{store:.2f}",
                f"₹{cm:.2f}",
            ],
            textposition="outside",
            connector={"line": {"color": "#94A3B8"}},
            increasing={"marker": {"color": GREEN}},
            decreasing={"marker": {"color": RED}},
            totals={"marker": {"color": NAVY}},
            hovertemplate="%{x}: ₹%{y:,.2f}<extra></extra>",
        )
    )
    apply_cfo_layout(fig, "Night Order Unit Economics Bridge (₹ / Order)", height=400, yaxis_title="₹ per Order", show_legend=False)
    fig.update_layout(hovermode="closest")
    fig.add_hline(y=0, line_width=1.2, line_color="#475569", line_dash="dash")
    return fig


def chart_store_profitability(store_df):
    colors = [GREEN if v >= 0 else RED for v in store_df["cm_full_primary"]]
    fig = go.Figure(
        go.Bar(
            y=store_df["store_id"] + " (" + store_df["city"].str[:3].str.upper() + ")",
            x=store_df["cm_full_primary"],
            orientation="h",
            marker_color=colors,
            text=[f"₹{v:,.0f}" for v in store_df["cm_full_primary"]],
            textposition="outside",
            customdata=store_df[["orders", "orders_per_night", "cm_variable", "fixed_store_cost"]].values,
            hovertemplate=(
                "<b>%{y}</b><br>"
                "Fully Loaded CM: ₹%{x:,.2f}<br>"
                "Variable CM: ₹%{customdata[2]:,.2f}<br>"
                "Fixed Cost: ₹%{customdata[3]:,.2f}<br>"
                "Orders: %{customdata[0]:,.0f} (%{customdata[1]:.1f}/night)<extra></extra>"
            ),
        )
    )
    apply_cfo_layout(fig, "Store-Level Total Night Contribution Margin (₹)", height=520, xaxis_title="Total Night CM (₹)", show_legend=False)
    fig.update_layout(hovermode="closest", margin=dict(l=110, r=60, t=56, b=48))
    fig.add_vline(x=0, line_width=1.5, line_color=NAVY)
    return fig


def chart_refund_buckets(buckets_df):
    fig = go.Figure(
        go.Bar(
            x=buckets_df["bucket"],
            y=buckets_df["count"],
            marker_color=[SKY, BLUE, NAVY_MID, NAVY, RED],
            text=[f"{c:,}" for c in buckets_df["count"]],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Refunds: %{y:,.0f}<extra></extra>",
        )
    )
    apply_cfo_layout(fig, "Refund Distribution: % of Parent Order GMV Refunded", height=340, yaxis_title="Refund Count", show_legend=False)
    fig.update_layout(hovermode="closest")
    return fig


def chart_weekly_refund_rate(weekly_ref_df):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=weekly_ref_df["week_label"],
            y=weekly_ref_df["night_refund_rate"],
            mode="lines+markers",
            name="Night Refund Rate (GMV %)",
            line=dict(color=RED, width=2.5),
            marker=dict(size=7),
            hovertemplate="Night: %{y:.2f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=weekly_ref_df["week_label"],
            y=weekly_ref_df["day_refund_rate"],
            mode="lines+markers",
            name="Day Refund Rate (GMV %)",
            line=dict(color=BLUE, width=2.5),
            marker=dict(size=7),
            hovertemplate="Day: %{y:.2f}%<extra></extra>",
        )
    )
    apply_cfo_layout(fig, "Weekly Refund Rate Trend (GMV %)", height=340, yaxis_title="Refund Rate (%)")
    return fig


def chart_delivery_time_dist(night_times, day_times):
    fig = go.Figure()
    fig.add_trace(
        go.Histogram(
            x=day_times,
            name="Day Delivered Min (10m promise)",
            marker_color=BLUE,
            opacity=0.65,
            histnorm="percent",
            xbins=dict(start=3.5, end=27.5, size=1),
            hovertemplate="Day %{x} min: %{y:.2f}%<extra></extra>",
        )
    )
    fig.add_trace(
        go.Histogram(
            x=night_times,
            name="Night Delivered Min (15m promise)",
            marker_color=NAVY,
            opacity=0.72,
            histnorm="percent",
            xbins=dict(start=3.5, end=27.5, size=1),
            hovertemplate="Night %{x} min: %{y:.2f}%<extra></extra>",
        )
    )
    fig.add_vline(x=10, line_dash="dash", line_color=BLUE, annotation_text="Day Promise (10m)", annotation_position="top left")
    fig.add_vline(x=15, line_dash="dash", line_color=NAVY, annotation_text="Night Promise (15m)", annotation_position="top right")
    apply_cfo_layout(fig, "Delivery Time Distribution (% of Orders)", height=360, xaxis_title="Delivered Minutes", yaxis_title="Share of Orders (%)", barmode="overlay")
    return fig


def chart_experiment_ci(labels, means, ci_lows, ci_highs, title, yaxis_title, fmt_prefix="", fmt_suffix="", decimals=4, colors=None):
    if colors is None:
        colors = [BLUE, NAVY]
    err_plus = [h - m for m, h in zip(means, ci_highs)]
    err_minus = [m - l for m, l in zip(means, ci_lows)]
    fig = go.Figure(
        go.Bar(
            x=labels,
            y=means,
            marker_color=colors,
            error_y=dict(type="data", symmetric=False, array=err_plus, arrayminus=err_minus, thickness=2, width=8, color="#334155"),
            text=[f"{fmt_prefix}{m:,.{decimals}f}{fmt_suffix}" for m in means],
            textposition="inside",
            insidetextfont=dict(color="#FFFFFF", size=13),
            hovertemplate=(
                f"<b>%{{x}}</b><br>Estimate: {fmt_prefix}%{{y:,.{decimals}f}}{fmt_suffix}<extra></extra>"
            ),
        )
    )
    apply_cfo_layout(fig, title, height=340, yaxis_title=yaxis_title, show_legend=False)
    fig.update_layout(hovermode="closest")
    return fig


def chart_hour_band_cm(hb_df):
    colors = [GREEN if v >= 0 else RED for v in hb_df["full_cm_per_order"]]
    fig = go.Figure(
        go.Bar(
            x=hb_df["hour_band"],
            y=hb_df["full_cm_per_order"],
            marker_color=colors,
            text=[f"₹{v:,.2f}" for v in hb_df["full_cm_per_order"]],
            textposition="outside",
            customdata=hb_df[["orders", "var_cm_per_order", "fixed_store_cost_per_order", "rider_cost_per_order"]].values,
            hovertemplate=(
                "<b>%{x}</b><br>"
                "Fully Loaded CM/Order: ₹%{y:,.2f}<br>"
                "Variable CM/Order: ₹%{customdata[1]:,.2f}<br>"
                "Fixed Store Cost/Order: ₹%{customdata[2]:,.2f}<br>"
                "Rider Cost/Order: ₹%{customdata[3]:,.2f}<br>"
                "Orders: %{customdata[0]:,.0f}<extra></extra>"
            ),
        )
    )
    apply_cfo_layout(fig, "Contribution Margin per Order by Hour Band (IST)", height=360, yaxis_title="₹ per Order", show_legend=False)
    fig.update_layout(hovermode="closest")
    fig.add_hline(y=0, line_width=1.5, line_color=NAVY)
    return fig


def chart_novelty_lift(nov_df):
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=nov_df["week_label"],
            y=nov_df["lift_ci_high_pct"],
            mode="lines",
            line=dict(width=0),
            showlegend=False,
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=nov_df["week_label"],
            y=nov_df["lift_ci_low_pct"],
            mode="lines",
            line=dict(width=0),
            fill="tonexty",
            fillcolor="rgba(37, 99, 235, 0.16)",
            name="95% CI Band",
            hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=nov_df["week_label"],
            y=nov_df["lift_pct"],
            mode="lines+markers+text",
            name="Weekly Lift (%)",
            line=dict(color=NAVY, width=2.8),
            marker=dict(size=8, color=[GREEN if v > 0 else RED for v in nov_df["lift_pct"]]),
            text=[f"{v:+.1f}%" for v in nov_df["lift_pct"]],
            textposition="top center",
            hovertemplate="<b>%{x}</b><br>Lift: %{y:+.2f}%<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_width=1.5, line_dash="dash", line_color=RED)
    apply_cfo_layout(fig, "Weekly Novelty Effect: Free-Delivery Orders/User Lift % (W9–W16)", height=370, yaxis_title="Relative Lift (%)")
    return fig


def chart_novelty_cm(nov_df):
    fig = go.Figure(
        go.Bar(
            x=nov_df["week_label"],
            y=nov_df["var_cm_diff_per_user"],
            marker_color=RED,
            text=[f"₹{v:.2f}" for v in nov_df["var_cm_diff_per_user"]],
            textposition="outside",
            hovertemplate="<b>%{x}</b><br>Var CM/User Diff: ₹%{y:,.2f}<extra></extra>",
        )
    )
    fig.add_hline(y=0, line_width=1.5, line_color=NAVY)
    apply_cfo_layout(fig, "Weekly Variable Night CM Erosion per Assigned User (₹)", height=340, yaxis_title="₹ Diff (Treat − Control)", show_legend=False)
    fig.update_layout(hovermode="closest")
    return fig


def chart_4w_forecast(fc_df):
    hist = fc_df[fc_df["type"] == "actual"]
    fut = fc_df[fc_df["type"] == "forecast"]
    fig = go.Figure()
    fig.add_trace(
        go.Scatter(
            x=hist["date"], y=hist["orders"],
            mode="lines+markers", name="Actual Night Orders (W9–W16)",
            line=dict(color=NAVY, width=2.2), marker=dict(size=5),
            hovertemplate="%{x}<br>Actual: %{y:,.0f}<extra></extra>",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=fut["date"], y=fut["ci95_high"],
            mode="lines", line=dict(width=0), showlegend=False, hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=fut["date"], y=fut["ci95_low"],
            mode="lines", line=dict(width=0), fill="tonexty",
            fillcolor="rgba(37, 99, 235, 0.16)", name="95% Prediction Interval", hoverinfo="skip",
        )
    )
    fig.add_trace(
        go.Scatter(
            x=fut["date"], y=fut["orders"],
            mode="lines+markers", name="Forecast (W17–W20, OLS + DoW)",
            line=dict(color=BLUE, width=2.5, dash="dash"), marker=dict(size=5),
            hovertemplate="%{x}<br>Forecast: %{y:,.1f}<extra></extra>",
        )
    )
    apply_cfo_layout(fig, "Daily Night Order Demand: Actual (W9–W16) & 4-Week Forecast (W17–W20)", height=380, yaxis_title="Night Orders / Day")
    return fig


def chart_city_hourband_heatmap(hbc_df, hour_band_order):
    """Executive Red-to-Green CM/Order heatmap across City x Hour Band."""
    pivot = hbc_df.pivot(index="city", columns="hour_band", values="full_cm_per_order")
    cols = [c for c in hour_band_order if c in pivot.columns]
    pivot = pivot[cols].reindex(["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]).dropna(how="all")
    text = [[f"₹{v:,.1f}" for v in row] for row in pivot.values]
    fig = go.Figure(
        go.Heatmap(
            z=pivot.values,
            x=list(pivot.columns),
            y=list(pivot.index),
            text=text,
            texttemplate="<b>%{text}</b>",
            textfont=dict(size=11.5),
            colorscale=[
                [0.0, "#B91C1C"],
                [0.28, "#FCA5A5"],
                [0.35, "#FEF2F2"],
                [0.50, "#ECFDF5"],
                [1.0, "#047857"],
            ],
            zmid=0,
            colorbar=dict(title=dict(text="CM/Ord (₹)", font=dict(size=11)), tickprefix="₹"),
            hovertemplate="<b>%{y} · %{x}</b><br>Fully Loaded CM/Order: ₹%{z:,.2f}<extra></extra>",
        )
    )
    apply_cfo_layout(fig, "Profitability Heatmap: Fully Loaded CM per Order (City × Hour Band)", height=330, show_legend=False)
    fig.update_layout(hovermode="closest", margin=dict(l=90, r=30, t=58, b=52))
    fig.update_yaxes(showgrid=False)
    return fig


def chart_store_breakeven_scatter(store_df):
    """Strategic scatter: Orders/Night vs Variable CM/Order with breakeven thresholds."""
    fig = go.Figure()
    for city in ["Bengaluru", "Mumbai", "Gurugram", "Hyderabad"]:
        sub = store_df[store_df["city"] == city]
        if sub.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=sub["orders_per_night"],
                y=sub["cm_var_per_order"],
                mode="markers+text",
                name=city,
                text=sub["store_id"],
                textposition="top center",
                textfont=dict(size=9.5, color="#334155"),
                marker=dict(
                    size=18,
                    color=CITY_COLORS.get(city, BLUE),
                    line=dict(width=2, color="#FFFFFF"),
                    opacity=0.9,
                ),
                customdata=sub[["orders", "cm_full_primary", "cm_full_per_order"]].values,
                hovertemplate=(
                    "<b>%{text} (" + city + ")</b><br>"
                    "Orders/Night: %{x:.1f}<br>"
                    "Variable CM/Order: ₹%{y:,.2f}<br>"
                    "Total Night Orders: %{customdata[0]:,.0f}<br>"
                    "Fully Loaded CM: ₹%{customdata[1]:,.2f} (₹%{customdata[2]:,.2f}/ord)<extra></extra>"
                ),
            )
        )
    fig.add_vline(x=47.2, line_dash="dash", line_color=RED, line_width=1.6, annotation_text="Blended Breakeven (47.2/night)", annotation_position="top right", annotation_font=dict(size=10, color=RED))
    fig.add_vline(x=37.1, line_dash="dot", line_color=GREEN, line_width=1.8, annotation_text="₹25 Fee Breakeven (37.1/night)", annotation_position="bottom left", annotation_font=dict(size=10, color=GREEN))
    apply_cfo_layout(
        fig,
        "Store Density vs Margin Matrix — Who Clears Breakeven?",
        height=420,
        xaxis_title="Avg Night Orders per Store-Night",
        yaxis_title="Variable CM per Order (₹)",
    )
    fig.update_layout(hovermode="closest")
    fig.update_xaxes(showgrid=True, gridcolor="#EDF2F7", range=[18, 53])
    return fig
