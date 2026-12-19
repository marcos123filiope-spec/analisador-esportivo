from __future__ import annotations

import streamlit as st

from charts import probability_bar_chart
from db import init_db, list_predictions, save_prediction, update_actual_outcome
from engine import SEED_TEAMS, simulate_matchup

st.set_page_config(page_title="Analisador Esportivo & Esports", layout="wide")
init_db()

st.title("Analisador Estatístico — Futebol & Esports")
st.caption("Ferramenta analítica e educacional com base mockada e auditoria em SQLite.")

tab_sim, tab_hist, tab_method = st.tabs(
    ["Simular Confronto", "Histórico & Acertos", "Metodologia"]
)

with tab_sim:
    sports = list(SEED_TEAMS.keys())
    sport = st.selectbox("Modalidade", sports)
    known_teams = list(SEED_TEAMS[sport].keys())

    col1, col2 = st.columns(2)
    with col1:
        team_a = st.text_input("Equipa / Time A", value=known_teams[0])
    with col2:
        team_b = st.text_input("Equipa / Time B", value=known_teams[1])

    if team_a.strip().lower() == team_b.strip().lower():
        st.warning("Selecione duas equipas diferentes para simular o confronto.")
    elif st.button("Calcular e Guardar Análise", type="primary"):
        result = simulate_matchup(sport, team_a, team_b)
        pred_id = save_prediction(
            {
                "sport": sport,
                "team_a": result["team_a"].name,
                "team_b": result["team_b"].name,
                "prob_a": result["prob_a"],
                "prob_draw": result["prob_draw"],
                "prob_b": result["prob_b"],
                "suggested_outcome": result["suggested_outcome"],
            }
        )

        m1, m2, m3 = st.columns(3)
        m1.metric(result["team_a"].name, f"{result['prob_a']*100:.1f}%")
        if sport == "Futebol":
            m2.metric("Empate", f"{result['prob_draw']*100:.1f}%")
        else:
            m2.metric("Cenário sugerido", result["suggested_outcome"])
        m3.metric(result["team_b"].name, f"{result['prob_b']*100:.1f}%")

        fig = probability_bar_chart(
            result["team_a"].name,
            result["team_b"].name,
            result["prob_a"],
            result["prob_draw"],
            result["prob_b"],
            has_draw=(sport == "Futebol"),
        )
        st.plotly_chart(fig, use_container_width=True)
        st.success(f"Análise #{pred_id} guardada no SQLite.")

with tab_hist:
    filter_sport = st.selectbox("Filtrar modalidade", ["Todas"] + list(SEED_TEAMS.keys()))
    rows = list_predictions(filter_sport)

    resolved = [r for r in rows if r["actual_outcome"] is not None]
    c1, c2, c3 = st.columns(3)
    c1.metric("Registos totais", len(rows))
    if resolved:
        acc = sum(r["correct"] or 0 for r in resolved) / len(resolved) * 100
        brier = sum(r["brier_score"] or 0.0 for r in resolved) / len(resolved)
        c2.metric("Taxa de acerto", f"{acc:.1f}%")
        c3.metric("Brier score médio", f"{brier:.4f}")
    else:
        c2.metric("Taxa de acerto", "—")
        c3.metric("Brier score médio", "—")

    st.dataframe(rows, use_container_width=True)

    pending = [r for r in rows if r["actual_outcome"] is None]
    if pending:
        st.subheader("Atualizar resultado real")
        options = {
            f"#{r['id']} — {r['sport']}: {r['team_a']} vs {r['team_b']}": r for r in pending
        }
        selected_label = st.selectbox("Confronto pendente", list(options.keys()))
        selected = options[selected_label]
        choices = ["A", "B"] + (["DRAW"] if selected["sport"] == "Futebol" else [])
        outcome = st.radio("Resultado real", choices, horizontal=True)
        if st.button("Guardar Resultado"):
            update_actual_outcome(selected["id"], outcome)
            st.rerun()

with tab_method:
    st.markdown(
        """
        - **Base inicial:** Rating Elo adaptado por modalidade, com fallback automático para equipas fora da lista inicial.
        - **Contexto:** Ajustes simples de forma recente, confronto direto (H2H) e fator casa no futebol.
        - **Auditoria:** Cada simulação é gravada em `analytics.db` e avaliada via acerto binário e *Brier score* após o resultado real.
        """
    )
