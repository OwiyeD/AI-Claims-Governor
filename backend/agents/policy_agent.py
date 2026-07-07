"""Policy Agent (doc Section 7.2): evaluates deterministic policy and
coverage rules against the evidence graph. No AI involved (doc Section 17:
'Policy Lookup -> No -> Deterministic rule engine').
"""

from backend.governance.scoring import PolicyResult, evaluate_policy
from backend.models import ClaimIntake


def run_policy_agent(claim: ClaimIntake) -> PolicyResult:
    return evaluate_policy(claim)
