"""Deterministic fallback classifier for employee requests.

This is the safety net used when no LLM is configured, and the validator's
baseline when one is: AI output is a recommendation, backend rules decide.
Pure standard library so it can be tested anywhere.
"""
from dataclasses import asdict, dataclass

RULES = [
    # department, category, keywords, requires_approval, human_review
    ("IT", "Hardware Request", ["laptop", "monitor", "keyboard", "mouse", "headset", "charger"], True, False),
    ("IT", "Access Request", ["access to", "github", "vpn", "software", "application access", "login", "password", "email access", "cannot access", "can't access"], True, False),
    ("IT", "IT Support", ["not working", "broken", "error", "crash", "slow laptop", "wifi", "wi-fi", "printer"], False, False),
    ("Payroll", "Payslip / Payroll Query", ["payslip", "salary", "payroll", "deduction", "tax document", "form 16", "pf ", "provident"], False, False),
    ("Finance", "Reimbursement", ["reimbursement", "reimburse", "expense", "invoice", "travel claim"], True, False),
    ("HR", "Leave Request", ["leave", "work from home", "wfh", "holiday"], True, False),
    ("HR", "Document Request", ["experience letter", "relieving letter", "offer letter", "bonafide", "employment letter"], True, False),
    ("HR", "Personal Data Update", ["bank details", "bank account", "update my address", "update my phone"], True, True),
    ("HR", "DSAR", ["personal data", "dsar", "delete my data", "data access request", "my data"], False, True),
    ("HR", "Grievance", ["grievance", "harassment", "complaint against", "workplace issue", "discrimination"], False, True),
    ("HR", "Onboarding", ["joining", "onboarding", "new joiner", "first day"], False, False),
    ("Admin", "Facilities", ["maintenance", "chair", "desk", "id card", "access card", "transport", "cab", "office supplies", "air conditioning"], False, False),
    ("Learning and Development", "Training", ["training", "course", "learning", "certification", "workshop"], True, False),
]
URGENT = ["urgent", "immediately", "blocked", "cannot work", "can't work", "asap"]

@dataclass
class Classification:
    department: str
    category: str
    priority: str
    requires_approval: bool
    human_review: bool
    confidence: float
    reason: str

def classify(message: str) -> dict:
    text = " " + (message or "").lower().strip() + " "
    best, best_hits = None, []
    for rule in RULES:
        hits = [k for k in rule[2] if k in text]
        if len(hits) > len(best_hits):
            best, best_hits = rule, hits
    priority = "High" if any(u in text for u in URGENT) else "Normal"
    if best is None or not best_hits:
        result = Classification("HR", "General Query", priority, False, True, 0.35,
            "No rule matched confidently; routed to HR for human triage.")
    else:
        dept, category, _kw, approval, review = best
        if category == "Grievance":
            priority = "High"
        confidence = min(0.95, 0.55 + 0.15 * len(best_hits))
        result = Classification(dept, category, priority, approval, review,
            round(confidence, 2),
            "Matched keyword(s): " + ", ".join(best_hits) + " -> " + dept + " / " + category + ".")
    return asdict(result)
