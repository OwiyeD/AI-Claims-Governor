"""Evidence Agent (doc Section 7.2): collects and normalizes system outputs
into the evidence graph (Section 8) -- nodes carry confidence/provenance/
timestamp, edges show how signals reinforce or conflict.
"""

from backend.mocks.connectors import ALL_CONNECTORS
from backend.models import ClaimIntake


def build_evidence_nodes(claim: ClaimIntake) -> list[dict]:
    return [connector(claim) for connector in ALL_CONNECTORS]


def build_evidence_edges(claim: ClaimIntake) -> list[dict]:
    """Simple heuristic edges for graph visualization: which signals reinforce
    or conflict with each other. Not used in scoring -- purely explanatory.
    """
    edges = []

    if claim.deduplication.status == "FAIL" and claim.fraud_model.risk_level in ("MEDIUM", "HIGH"):
        edges.append({"source": "Deduplication Engine", "target": "Fraud Risk Model v2 (simulated)", "relation": "reinforces"})

    if claim.vendor_database.garage_status == "FLAGGED" and claim.deduplication.status == "FAIL":
        edges.append({"source": "Vendor Database", "target": "Deduplication Engine", "relation": "reinforces"})

    if claim.fraud_model.risk_level == "HIGH" and claim.claimant.ekyc_status == "PASS" and claim.aml_screening.status == "PASS":
        edges.append({"source": "e-KYC Service", "target": "Fraud Risk Model v2 (simulated)", "relation": "conflicts"})

    if claim.claimant.ekyc_status != "PASS":
        edges.append({"source": "e-KYC Service", "target": "Policy Administration System", "relation": "supports_review"})

    return edges


def fully_attributed_count(nodes: list[dict]) -> int:
    return sum(1 for n in nodes if n.get("provenance") and n.get("timestamp") and n.get("confidence") is not None)
