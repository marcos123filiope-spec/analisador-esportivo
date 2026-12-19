from __future__ import annotations

import plotly.graph_objects as go


def probability_bar_chart(
    team_a: str,
    team_b: str,
    prob_a: float,
    prob_draw: float,
    prob_b: float,
    has_draw: bool,
) -> go.Figure:
    labels = [team_a]
    values = [prob_a * 100]
    if has_draw:
        labels.append("Empate")
        values.append(prob_draw * 100)
    labels.append(team_b)
    values.append(prob_b * 100)

    fig = go.Figure(
        data=[go.Bar(x=labels, y=values, text=[f"{v:.1f}%" for v in values], textposition="auto")]
    )
    fig.update_layout(
        title="Distribuição estimada de resultados (%)",
        yaxis_title="Probabilidade (%)",
        yaxis_range=[0, 100],
        height=340,
        margin=dict(t=45, b=20, l=20, r=20),
    )
    return fig
