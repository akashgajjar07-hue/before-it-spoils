"""Structured findings for Project 07 The Decision Gap — generated from actual analysis outputs only."""
from __future__ import annotations

import json


def build(analysis: dict | None, censoring: dict | None, mode: str) -> list:
    pend = "PENDING — no analysis outputs yet"
    H = (analysis or {}).get("hypotheses", {})
    def f(q, method, result, evidence, unc, lim, hyp, transfer):
        return {"research_question": q, "method": method, "actual_result": result, "evidence": evidence,
                "uncertainty": unc, "limitations": lim, "hypothesis": hyp, "transferability": transfer,
                "provenance": "SIMULATED" if mode == "research" else mode.upper()}
    out = [
        f("Does richer inventory state (remaining life) improve decisions?", "P2b vs P0 at matched achieved fill, holdout seeds, paired bootstrap",
          H.get("H2", {}).get("verdict", pend), {"estimate_waste_rate": H.get("H2", {}).get("estimate"), "ci95": H.get("H2", {}).get("ci95_unadjusted")},
          "bootstrap CI over seeds; Holm across H2/H4/H6", "fictional network; assumed parameters; DC as controlled source", "H2",
          "Any expiring stock (pharma, blood, fresh food) — state representation question transfers; magnitudes do not"),
        f("Does demand reconstruction improve commercial outcomes?", "P1 vs P0 waste at matched fill; secondary under 2 h profile shift",
          H.get("H4", {}).get("verdict", pend), {"estimate": H.get("H4", {}).get("estimate"), "under_shift": H.get("H4", {}).get("under_2h_shift")},
          "two-sided", "planner profile prior from the same source as simulator truth (misspecification tested only via 2 h shift)", "H4",
          "Censored-demand settings with timestamped availability"),
        f("Does forecast accuracy align with replenishment performance?", "Spearman rank correlation of day-ahead WAPE vs contribution",
          H.get("H5", {}).get("interpretation", pend), {"rho": H.get("H5", {}).get("spearman_accuracy_vs_contribution")},
          "descriptive; no test", "cross-SKU contribution scales differ", "H5", "General forecasting-to-decision gap"),
        f("Does lower waste sacrifice availability?", "Calibration-grid frontier (observed points) and stress table",
          "see frontier.non_dominated and failures" if analysis else pend, {"failures": (analysis or {}).get("failures")},
          "observed simulation points only; interpolation flagged EXPLORATORY", "assumed costs", "H2/H7", "Service–waste trade-offs in perishables"),
        f("Do operational constraints dominate algorithmic sophistication?", "R-CP reason counts, tolerance/override excess, MOQ doubling stress",
          "see stress rows moq_doubled and rcp counters" if analysis else pend, {"unattainable": (analysis or {}).get("unattainable_targets")},
          "attribution of waste to MOQ/case packs is a convention, not established causality", "supplier constraints assumed", "—",
          "Any planning system with pack/MOQ constraints"),
        f("Does missing data limit decision quality?", "Artificial censoring on FreshRetailNet train days (M0/M1/M2)",
          json.dumps({k: (censoring or {}).get(k, {}).get("M2", {}).get("relative_bias") for k in ("random", "demand_dependent")}) if censoring else pend,
          {"censoring": censoring}, "dimensionless relative errors", "Chinese online grocery; normalised sales", "—",
          "Stockout-censored observation everywhere"),
        f("Where does human judgement remain necessary?", "Count of decisions requiring review (overrides, deferrals, capacity truncation); Hold release rules",
          "see Planning Studio review flags" if analysis else pend, {}, "—", "QA, release, rejection and donation are never automated", "—",
          "Universal for safety-relevant inventory"),
    ]
    return out


def to_markdown(findings: list) -> str:
    lines = ["# Before It Spoils — Decision Gap findings", ""]
    for x in findings:
        lines += [f"## {x['research_question']}", f"- Method: {x['method']}", f"- Actual result: {x['actual_result']}",
                  f"- Uncertainty: {x['uncertainty']}", f"- Limitations: {x['limitations']}", f"- Hypothesis: {x['hypothesis']}",
                  f"- Transferability: {x['transferability']}", f"- Provenance: {x['provenance']}", ""]
    return "\n".join(lines)
