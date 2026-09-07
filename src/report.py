"""Generates a reproducible Markdown analytical report plus supporting
charts, from the outputs of quality/profiling/anomaly/product analysis.

Answers, in order: what the data contains, whether it is reliable, what
problems exist, what patterns/statistics exist, what product/business
insight follows, and what action the analysis suggests.
"""
from __future__ import annotations

from datetime import datetime
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

from .config import OUTPUTS_DIR
from .quality import QualityReport


def _save_funnel_chart(funnel_table: pd.DataFrame, path: Path) -> None:
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.bar(funnel_table["stage"].astype(str), funnel_table["users"], color="#2c6e91")
    for i, row in funnel_table.iterrows():
        ax.text(i, row["users"], f"{row['pct_of_top']:.0f}%", ha="center", va="bottom", fontsize=9)
    ax.set_title("Sign-up funnel (synthetic data): users reaching each stage")
    ax.set_ylabel("Users")
    plt.xticks(rotation=20, ha="right")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def _save_quality_chart(quality_report: QualityReport, path: Path) -> None:
    dims = {
        "Completeness": quality_report.completeness["overall_pct"],
        "Validity": quality_report.validity["overall_pct"],
        "Uniqueness": round(100 - quality_report.uniqueness["duplicate_row_pct"], 2),
        "Consistency": quality_report.consistency["overall_pct"],
    }
    if quality_report.timeliness.get("overall_pct") is not None:
        dims["Timeliness"] = quality_report.timeliness["overall_pct"]

    fig, ax = plt.subplots(figsize=(6, 4))
    ax.bar(dims.keys(), dims.values(), color="#8a4baf")
    ax.set_ylim(0, 100)
    ax.set_ylabel("Score (%)")
    ax.set_title("Data quality by dimension: job_postings.csv")
    plt.xticks(rotation=20, ha="right")
    fig.tight_layout()
    fig.savefig(path, dpi=120)
    plt.close(fig)


def build_report(quality_report: QualityReport, profile: dict, anomalies: dict, product: dict) -> Path:
    OUTPUTS_DIR.mkdir(parents=True, exist_ok=True)
    quality_chart_path = OUTPUTS_DIR / "quality_by_dimension.png"
    funnel_chart_path = OUTPUTS_DIR / "funnel_chart.png"
    _save_quality_chart(quality_report, quality_chart_path)
    _save_funnel_chart(product["funnel_overall"], funnel_chart_path)

    funnel_table = product["funnel_overall"]
    exp_lines = []
    for res in product["experiment_results"]:
        if "error" in res:
            continue
        exp_lines.append(
            f"- **{res['outcome_metric']}**: control {res['rate_a']:.2%} vs treatment "
            f"{res['rate_b']:.2%} ({res['absolute_difference']:+.2%} abs, "
            f"{res['relative_uplift_pct']:+.1f}% relative), p={res['p_value']:.4f} "
            f"({'significant' if res['significant_at_alpha'] else 'not significant'} at alpha=0.05)"
        )

    seg_value = product["segment_value"]
    top_segment = seg_value["revenue_per_user"].idxmax()
    incentive = product["incentive_profitability"]

    lines = [
        f"# Analytical Report — Data Audit & Analytics Pipeline",
        f"_Generated {datetime.now().isoformat(timespec='seconds')}_",
        "",
        "## 1. What does the data contain?",
        f"- `job_postings.csv`: {profile['row_count']} rows, {profile['column_count']} columns "
        f"({profile['duplicate_rows']} exact duplicate rows).",
        "- Synthetic product dataset: 5,000 users through a 5-stage sign-up funnel "
        "(signup → verification → activation → first transaction → day-30 retention), "
        "with an A/B onboarding experiment and a linked transactions table for unit economics. "
        "**This product dataset is synthetic and generated for demonstration.**",
        "",
        "## 2. Is the data reliable?",
        f"- Overall quality score: **{quality_report.quality_score}/100** "
        f"(completeness {quality_report.completeness['overall_pct']}%, "
        f"validity {quality_report.validity['overall_pct']}%, "
        f"duplicate rows {quality_report.uniqueness['duplicate_row_pct']}%, "
        f"consistency {quality_report.consistency['overall_pct']}%).",
        f"![Data quality by dimension]({quality_chart_path.name})",
        "",
        "## 3. What problems were detected?",
        f"- Anomaly detection on `salary` (IQR + z-score): {anomalies['rows_flagged']} / "
        f"{anomalies['total_rows']} rows flagged ({anomalies['flagged_pct']}%).",
        f"- {quality_report.uniqueness['duplicate_rows']} duplicate row(s) detected in job_postings.csv.",
        "",
        "## 4. What patterns / statistical evidence exist?",
        f"- Salary descriptive statistics: {product['job_salary_stats']}",
        "- Sign-up funnel (synthetic):",
        "",
        funnel_table.to_markdown(index=False),
        "",
        f"![Funnel chart]({funnel_chart_path.name})",
        "",
        "## 5. Experiment results (synthetic onboarding A/B test)",
        *exp_lines,
        "",
        "## 6. Product / business insights",
        f"- Highest revenue-per-converted-user segment (synthetic): **{top_segment}**.",
        f"- Profitable acquisition channels net of incentive cost (synthetic, first-transaction only): "
        f"{', '.join(incentive['profitable_channels']) or 'none'}.",
        f"- Unprofitable on this narrow measure: {', '.join(incentive['unprofitable_channels']) or 'none'}.",
        f"  _{incentive['caveat']}_",
        "",
        "## 7. What action would the analysis suggest?",
        "- Investigate and fix the source of duplicate rows and out-of-range salary values before "
        "any downstream reporting relies on job_postings.csv.",
        "- If the onboarding experiment's verification/activation lift replicates outside synthetic "
        "data, prioritise shipping the simplified flow to the full population.",
        "- Re-examine acquisition spend on channels that are unprofitable on first-transaction revenue "
        "alone, but only after including full CAC and a longer revenue horizon (see caveat above).",
        "",
    ]
    report_path = OUTPUTS_DIR / "analytical_report.md"
    report_path.write_text("\n".join(str(line) for line in lines))
    return report_path
