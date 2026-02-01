from dash import Input, Output
import dash_bootstrap_components as dbc
import plotly.graph_objects as go
from datetime import datetime, timedelta

from .data import (
    get_summary_data,
    get_alerts,
    get_semantic_history,
    get_violation_rate,
)
from ..ai import advisor

# ---------------- Parameters ----------------
WINDOW_SECONDS = 60
ALPHA = 0.3
MAX_VISIBLE_ALERTS = 5


# ---------------- Helpers ----------------
def ewma(values):
    if not values:
        return []
    smoothed = [values[0]]
    for v in values[1:]:
        smoothed.append(ALPHA * v + (1 - ALPHA) * smoothed[-1])
    return smoothed


def empty_fig(message):
    fig = go.Figure()
    fig.update_layout(
        paper_bgcolor="#0b0f14",
        plot_bgcolor="#0b0f14",
        xaxis=dict(visible=False),
        yaxis=dict(visible=False),
        annotations=[
            dict(
                text=message,
                xref="paper",
                yref="paper",
                showarrow=False,
                font=dict(color="#9ca3af", size=14),
            )
        ],
    )
    return fig


# ---------------- Callbacks ----------------
def register_callbacks(app):

    # ---------- Top summary ----------
    @app.callback(
        Output("total-ecus", "children"),
        Output("anomalous-ecus", "children"),
        Output("last-anomaly-time", "children"),
        Input("refresh", "n_intervals"),
    )
    def update_summary(_):
        data = get_summary_data()

        last = data.get("last_anomaly")
        if last:
            last = datetime.fromisoformat(
                last.replace("Z", "")
            ).strftime("%H:%M:%S")
        else:
            last = "—"

        return (
            data.get("active_ecus", "—"),
            data.get("anomalous_ecus", "—"),
            last,
        )

    # ---------- Active alerts ----------
    @app.callback(
        Output("alerts-list", "children"),
        Input("refresh", "n_intervals"),
    )
    def update_alerts(_):
        alerts = get_alerts()

        if not alerts:
            return "No active anomalies"

        return [
            dbc.Alert(
                f"{a['id']} · {a['severity']} · {a['confidence']}%",
                color="danger",
                className="alert",
            )
            for a in alerts[:MAX_VISIBLE_ALERTS]
        ]

    # ---------- AI advisory ----------
    @app.callback(
        Output("ai-analysis", "children"),
        Input("refresh", "n_intervals"),
    )
    def update_ai(_):
        alerts = get_alerts()

        if not alerts:
            return "No AI analysis available."

        analysis = advisor.get_analysis(alerts)

        return (
            f"Summary:\n{analysis.get('summary', '—')}\n\n"
            f"Likely cause:\n{analysis.get('likely_cause', '—')}\n\n"
            f"Recommended action:\n{analysis.get('recommended_action', '—')}\n\n"
            f"Confidence: {analysis.get('confidence', '—')}"
        )

    # ---------- Vehicle risk score (EWMA) ----------
    @app.callback(
        Output("anomaly-trend", "figure"),
        Input("refresh", "n_intervals"),
    )
    def update_risk(_):
        history = get_semantic_history()

        if not history:
            return empty_fig("Waiting for data")

        now = datetime.utcnow()
        cutoff = now - timedelta(seconds=WINDOW_SECONDS)

        filtered = [
            h for h in history
            if datetime.fromisoformat(
                h["timestamp"].replace("Z", "")
            ) >= cutoff
        ]

        if not filtered:
            return empty_fig("Waiting for data")

        times = [
            datetime.fromisoformat(h["timestamp"].replace("Z", ""))
            for h in filtered
        ]
        values = ewma([h["confidence"] for h in filtered])

        fig = go.Figure(
            go.Scatter(
                x=times,
                y=values,
                mode="lines",
                line=dict(color="#38bdf8", width=2),
                fill="tozeroy",
                fillcolor="rgba(56,189,248,0.18)",
            )
        )

        # Thresholds
        fig.add_hline(y=30, line_dash="dot", line_color="#22c55e")
        fig.add_hline(y=60, line_dash="dot", line_color="#facc15")
        fig.add_hline(y=80, line_dash="dot", line_color="#ef4444")

        fig.update_layout(
            yaxis=dict(
                range=[0, 100],
                gridcolor="#1f2937",
                tickfont=dict(color="#e5e7eb"),
                title="Risk Score",
            ),
            xaxis=dict(
                range=[cutoff, now],
                gridcolor="#1f2937",
                tickfont=dict(color="#e5e7eb"),
                title="Time",
            ),
            paper_bgcolor="#0b0f14",
            plot_bgcolor="#0b0f14",
            font=dict(color="#e5e7eb"),
            margin=dict(l=40, r=20, t=20, b=40),
        )

        return fig

    # ---------- Violation rate ----------
    @app.callback(
        Output("violation-rate", "figure"),
        Input("refresh", "n_intervals"),
    )
    def update_rate(_):
        data = get_violation_rate()

        if not data:
            return empty_fig("No violations")

        fig = go.Figure(
            go.Bar(
                x=[d["time"] for d in data],
                y=[d["count"] for d in data],
                marker_color="#f87171",
            )
        )

        fig.update_layout(
            yaxis=dict(
                gridcolor="#1f2937",
                tickfont=dict(color="#e5e7eb"),
                title="Violations / 10s",
            ),
            xaxis=dict(
                gridcolor="#1f2937",
                tickfont=dict(color="#e5e7eb"),
                title="Time",
            ),
            paper_bgcolor="#0b0f14",
            plot_bgcolor="#0b0f14",
            font=dict(color="#e5e7eb"),
            margin=dict(l=40, r=20, t=20, b=40),
        )

        return fig
