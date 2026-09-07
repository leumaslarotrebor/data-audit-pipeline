"""Lightweight analytical dashboard (Streamlit).

Run with: streamlit run dashboard/app.py

Shows, in one place: data quality, profiling, anomalies, the sign-up
funnel, the onboarding A/B test, and business/segment value -- the same
numbers the CLI pipeline and API compute, just rendered for quick
visual inspection.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st

from src import anomaly, business, experiment, funnel, profiling, quality
from src.config import EXPERIMENT_CSV, FUNNEL_EVENTS_CSV, JOB_POSTINGS_CSV, TRANSACTIONS_CSV, USERS_CSV

st.set_page_config(page_title="Data Audit & Analytics Pipeline", layout="wide")
st.title("Data Audit & Analytics Pipeline")
st.caption(
    "Job-postings data quality/profiling/anomaly detection, plus a synthetic fintech-style "
    "sign-up funnel, A/B test and business analysis. Product data is synthetic — see the README."
)

tab_quality, tab_funnel, tab_experiment, tab_business = st.tabs(
    ["Data Quality", "Funnel & Cohorts", "A/B Experiment", "Business"]
)

df = pd.read_csv(JOB_POSTINGS_CSV)

with tab_quality:
    report = quality.run_quality_checks(df)
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Overall quality score", f"{report.quality_score}/100")
    c2.metric("Completeness", f"{report.completeness['overall_pct']}%")
    c3.metric("Validity", f"{report.validity['overall_pct']}%")
    c4.metric("Duplicate rows", report.uniqueness["duplicate_rows"])

    st.subheader("Profile")
    st.dataframe(profiling.profile_to_flat_table(profiling.profile_dataset(df)))

    st.subheader("Anomalies (salary)")
    anomalies = anomaly.detect_anomalies(df, "salary")
    st.write(f"{anomalies['rows_flagged']} / {anomalies['total_rows']} rows flagged")
    if anomalies["records"]:
        st.dataframe(pd.DataFrame(anomalies["records"]))

with tab_funnel:
    events = pd.read_csv(FUNNEL_EVENTS_CSV)
    users = pd.read_csv(USERS_CSV)
    funnel_table = funnel.funnel_counts(events)
    st.bar_chart(funnel_table.set_index("stage")["users"])
    st.dataframe(funnel_table)

    dimension = st.selectbox("Break down by", ["acquisition_channel", "segment", "country", "device"])
    st.dataframe(funnel.funnel_by_dimension(events, users, dimension))

    st.subheader("Cohort retention (day 30)")
    st.dataframe(funnel.cohort_retention(events, users))

with tab_experiment:
    exp = pd.read_csv(EXPERIMENT_CSV)
    for stage in ["verification", "activation", "first_transaction"]:
        result = experiment.experiment_summary(exp, stage)
        st.write(f"**{stage}**")
        c1, c2, c3 = st.columns(3)
        c1.metric("Control rate", f"{result['rate_a']:.2%}")
        c2.metric("Treatment rate", f"{result['rate_b']:.2%}", f"{result['absolute_difference']:+.2%}")
        c3.metric("p-value", f"{result['p_value']:.4f}", "significant" if result["significant_at_alpha"] else "n.s.")
        st.divider()

with tab_business:
    transactions = pd.read_csv(TRANSACTIONS_CSV)
    st.subheader("Revenue per user by segment")
    st.bar_chart(business.segment_value(transactions)["revenue_per_user"])
    st.subheader("Net revenue by acquisition channel")
    st.dataframe(business.channel_efficiency(transactions))
