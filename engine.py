from __future__ import annotations

import math
from dataclasses import dataclass


@dataclass(frozen=True)
class TeamProfile:
    name: str
    sport: str
    elo: float
    recent_form: float  # 0.0 a 1.0
    h2h_advantage: float  # -0.15 a +0.15
    context_delta: float  # fadiga, desfalques, meta/patch (-40 a +40 Elo eq.)


SEED_TEAMS: dict[str, dict[str, TeamProfile]] = {
    "Futebol": {
        "Flamengo": TeamProfile("Flamengo", "Futebol", 1740, 0.76, 0.04, 15),
        "Palmeiras": TeamProfile("Palmeiras", "Futebol", 1735, 0.74, 0.00, 10),
        "Real Madrid": TeamProfile("Real Madrid", "Futebol", 1830, 0.80, 0.05, 12),
        "Manchester City": TeamProfile("Manchester City", "Futebol", 1825, 0.75, 0.00, 5),
    },
    "CS2": {
        "NAVI": TeamProfile("NAVI", "CS2", 1790, 0.72, 0.03, 10),
        "FURIA": TeamProfile("FURIA", "CS2", 1660, 0.62, 0.00, 5),
        "Vitality": TeamProfile("Vitality", "CS2", 1810, 0.78, 0.04, 8),
        "FaZe": TeamProfile("FaZe", "CS2", 1750, 0.66, 0.00, 0),
    },
    "LoL": {
        "T1": TeamProfile("T1", "LoL", 1840, 0.79, 0.05, 15),
        "Gen.G": TeamProfile("Gen.G", "LoL", 1835, 0.77, 0.02, 10),
        "LOUD": TeamProfile("LOUD", "LoL", 1610, 0.60, 0.00, 0),
    },
}


def get_or_fallback_team(sport: str, name: str) -> TeamProfile:
    clean = name.strip() or "Equipa Base"
    sport_map = SEED_TEAMS.get(sport, {})
    for key, profile in sport_map.items():
        if key.lower() == clean.lower():
            return profile
    return TeamProfile(
        name=clean,
        sport=sport,
        elo=1650.0,
        recent_form=0.50,
        h2h_advantage=0.0,
        context_delta=0.0,
    )


def simulate_matchup(
    sport: str,
    team_a_name: str,
    team_b_name: str,
    home_advantage_a: float = 35.0,
) -> dict:
    a = get_or_fallback_team(sport, team_a_name)
    b = get_or_fallback_team(sport, team_b_name)

    effective_a = a.elo + a.context_delta + (home_advantage_a if sport == "Futebol" else 0.0)
    effective_b = b.elo + b.context_delta

    diff = (effective_a - effective_b) / 400.0
    exp_a = 1.0 / (1.0 + math.pow(10.0, -diff))
    exp_b = 1.0 - exp_a

    # Ajuste leve por forma recente e H2H
    adj = (a.recent_form - b.recent_form) * 0.08 + a.h2h_advantage
    exp_a = max(0.05, min(0.92, exp_a + adj))
    exp_b = max(0.05, min(0.92, 1.0 - exp_a))

    if sport == "Futebol":
        draw_prob = max(0.10, 0.28 * (1.0 - abs(exp_a - exp_b)))
        scale = (1.0 - draw_prob) / (exp_a + exp_b)
        prob_a = exp_a * scale
        prob_b = exp_b * scale
        prob_draw = draw_prob
    else:
        total = exp_a + exp_b
        prob_a = exp_a / total
        prob_b = exp_b / total
        prob_draw = 0.0

    # Normalização final para somar 1.0
    s = prob_a + prob_draw + prob_b
    prob_a, prob_draw, prob_b = prob_a / s, prob_draw / s, prob_b / s

    candidates = [("A", prob_a), ("B", prob_b)]
    if sport == "Futebol":
        candidates.append(("DRAW", prob_draw))
    suggested = max(candidates, key=lambda item: item[1])[0]

    return {
        "team_a": a,
        "team_b": b,
        "prob_a": round(prob_a, 4),
        "prob_draw": round(prob_draw, 4),
        "prob_b": round(prob_b, 4),
        "suggested_outcome": suggested,
    }
