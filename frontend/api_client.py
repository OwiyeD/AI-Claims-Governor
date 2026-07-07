"""Thin wrapper around the FastAPI backend for all Streamlit pages."""

import os

import requests
import streamlit as st

API_BASE = os.environ.get("CLAIMGOV_API_BASE", "http://127.0.0.1:8000")


def _handle(resp: requests.Response):
    if resp.status_code >= 400:
        try:
            detail = resp.json().get("detail", resp.text)
        except Exception:
            detail = resp.text
        st.error(f"API error ({resp.status_code}): {detail}")
        st.stop()
    return resp.json()


def get_samples() -> list[str]:
    return _handle(requests.get(f"{API_BASE}/claims/samples"))["sample_claim_ids"]


def process_sample(claim_id: str) -> dict:
    return _handle(requests.post(f"{API_BASE}/claims/process-sample/{claim_id}"))


def process_raw(claim_payload: dict) -> dict:
    return _handle(requests.post(f"{API_BASE}/claims/process", json=claim_payload))


def list_claims() -> list[dict]:
    return _handle(requests.get(f"{API_BASE}/claims"))


def get_claim(claim_id: str) -> dict:
    return _handle(requests.get(f"{API_BASE}/claims/{claim_id}"))


def submit_override(claim_id: str, reviewer_name: str, reviewer_role: str, action: str, justification: str, manager_approved: bool) -> dict:
    return _handle(
        requests.post(
            f"{API_BASE}/claims/{claim_id}/override",
            json={
                "reviewer_name": reviewer_name,
                "reviewer_role": reviewer_role,
                "action": action,
                "justification": justification,
                "manager_approved": manager_approved,
            },
        )
    )


def get_audit(claim_id: str | None = None) -> list[dict]:
    params = {"claim_id": claim_id} if claim_id else {}
    return _handle(requests.get(f"{API_BASE}/audit", params=params))


def verify_audit(claim_id: str | None = None) -> dict:
    params = {"claim_id": claim_id} if claim_id else {}
    return _handle(requests.get(f"{API_BASE}/audit/verify", params=params))


def get_dashboard_metrics() -> dict:
    return _handle(requests.get(f"{API_BASE}/dashboard/metrics"))


def check_health() -> bool:
    try:
        r = requests.get(f"{API_BASE}/health", timeout=2)
        return r.status_code == 200
    except requests.RequestException:
        return False
