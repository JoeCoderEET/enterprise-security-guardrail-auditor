import os
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

API_BASE_URL = os.environ.get("API_BASE_URL", "http://localhost:8000")

SEVERITY_COLORS = {
    "CRITICAL": "#d32f2f",
    "HIGH": "#f57c00",
    "MEDIUM": "#fbc02d",
    "LOW": "#388e3c",
}

st.set_page_config(page_title="Security Guardrail Auditor", layout="wide", page_icon="🛡️")

# Sidebar
with st.sidebar:
    st.title("🛡️ Security Guardrail Auditor")
    try:
        r = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if r.status_code == 200:
            st.success("● API Online")
        else:
            st.error("● API Degraded")
    except Exception:
        st.error("● API Offline")
    nav = st.radio("Navigation", ["🔍 Scan", "📋 History"])


@st.cache_data(ttl=30)
def fetch_scans():
    try:
        return requests.get(f"{API_BASE_URL}/scans", timeout=5).json()
    except Exception:
        return {"jobs": [], "total": 0}


def render_scan_page():
    st.title("Upload & Scan Terraform File")
    uploaded = st.file_uploader("Upload a .tf file", type=["tf"])
    if st.button("Run Scan", disabled=uploaded is None):
        with st.spinner("Scanning..."):
            try:
                resp = requests.post(
                    f"{API_BASE_URL}/scans",
                    files={"file": (uploaded.name, uploaded.getvalue(), "text/plain")},
                    timeout=30,
                )
                if resp.status_code == 200:
                    job = resp.json()
                    detail = requests.get(f"{API_BASE_URL}/scans/{job['id']}", timeout=5).json()
                    score = job.get("risk_score") or 0
                    label = job.get("risk_label", "LOW")
                    by_sev = detail.get("findings_by_severity", {})

                    col1, col2, col3 = st.columns(3)
                    col1.metric("Risk Score", f"{score:.0f}/100")
                    col2.metric("Total Findings", job.get("finding_count", 0))
                    col3.metric("Critical", by_sev.get("CRITICAL", 0))

                    if score < 30:
                        st.success(f"Risk Level: {label}")
                    elif score < 60:
                        st.warning(f"Risk Level: {label}")
                    else:
                        st.error(f"Risk Level: {label}")

                    if by_sev:
                        fig = px.pie(
                            names=list(by_sev.keys()),
                            values=list(by_sev.values()),
                            hole=0.4,
                            color=list(by_sev.keys()),
                            color_discrete_map=SEVERITY_COLORS,
                            title="Findings by Severity",
                        )
                        st.plotly_chart(fig, use_container_width=True)

                    findings = detail.get("findings", [])
                    if findings:
                        df = pd.DataFrame(findings)[["severity", "resource_type", "resource_name", "description", "remediation_cmd"]]
                        st.dataframe(df, use_container_width=True)
                else:
                    st.error(f"Scan failed: {resp.json().get('detail', 'Unknown error')}")
            except Exception as exc:
                st.error(f"API error: {exc}")


def render_history_page():
    st.title("Scan History")
    fetch_scans.clear()
    data = fetch_scans()
    jobs = data.get("jobs", [])
    if not jobs:
        st.info("No scans yet. Upload a .tf file on the Scan page.")
        return

    scores = [j.get("risk_score") or 0 for j in jobs]
    col1, col2, col3 = st.columns(3)
    col1.metric("Total Scans", len(jobs))
    col2.metric("Avg Risk Score", f"{sum(scores)/len(scores):.1f}" if scores else "—")
    col3.metric("High Risk Scans", sum(1 for s in scores if s >= 80))

    df = pd.DataFrame(jobs)
    if not df.empty:
        df["filename_short"] = df["filename"].str[:25]
        fig = px.bar(
            df, x="filename_short", y="risk_score",
            color="risk_label",
            color_discrete_map={"LOW": "#388e3c", "MEDIUM": "#fbc02d", "HIGH": "#f57c00", "CRITICAL": "#d32f2f"},
            title="Risk Score by Scan",
            labels={"risk_score": "Risk Score", "filename_short": "File"},
        )
        st.plotly_chart(fig, use_container_width=True)
        st.dataframe(df[["id", "filename", "submitted_at", "status", "risk_score", "finding_count"]], use_container_width=True)

    job_ids = [j["id"] for j in jobs]
    selected_id = st.selectbox("Select scan for detail view", job_ids)
    if selected_id:
        try:
            detail = requests.get(f"{API_BASE_URL}/scans/{selected_id}", timeout=5).json()
            findings = detail.get("findings", [])
            if findings:
                st.subheader(f"Findings for Scan #{selected_id}")
                st.dataframe(pd.DataFrame(findings)[["severity", "resource_type", "resource_name", "description", "remediation_cmd"]], use_container_width=True)
            else:
                st.info("No findings for this scan.")
        except Exception as exc:
            st.error(f"Could not load detail: {exc}")

        if st.button(f"Delete Scan #{selected_id}", type="secondary"):
            requests.delete(f"{API_BASE_URL}/scans/{selected_id}", timeout=5)
            st.success("Scan deleted.")
            st.rerun()


if nav == "🔍 Scan":
    render_scan_page()
else:
    render_history_page()
