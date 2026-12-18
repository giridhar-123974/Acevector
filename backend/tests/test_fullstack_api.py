"""End-to-end API test: real server, real DB, full workflow.
Run: python3 backend/tests/test_fullstack_api.py
"""
import json, os, pathlib, sys, tempfile, threading, urllib.request, urllib.error
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1]))
os.environ["PEOPLEFLOW_DB"] = tempfile.mktemp(suffix=".db")
from http.server import ThreadingHTTPServer
from app.db import init_db
from app.server import Handler

init_db()
server = ThreadingHTTPServer(("127.0.0.1", 8766), Handler)
threading.Thread(target=server.serve_forever, daemon=True).start()
BASE = "http://127.0.0.1:8766"
passed = []

def call(path, method="GET", body=None, token=None, expect=None):
    req = urllib.request.Request(BASE + path, method=method,
        data=json.dumps(body).encode() if body is not None else None,
        headers={"Content-Type": "application/json", **({"Authorization": "Bearer " + token} if token else {})})
    try:
        with urllib.request.urlopen(req, timeout=5) as r:
            code, data = r.status, json.loads(r.read() or b"{}")
    except urllib.error.HTTPError as e:
        code, data = e.code, json.loads(e.read() or b"{}")
    if expect and code != expect:
        raise AssertionError(f"{method} {path}: expected {expect}, got {code}: {data}")
    return code, data

def check(name, cond):
    assert cond, "FAILED: " + name
    passed.append(name); print("PASS", name)

def login(email):
    _, d = call("/api/auth/login", "POST", {"email": email, "password": "demo123"}, expect=200)
    return d["token"]

_, health = call("/api/health", expect=200)
check("health", health["status"] == "ok")
call("/api/tickets", expect=401); check("unauthenticated blocked", True)
call("/api/auth/login", "POST", {"email": "giridhar@peopleflow.demo", "password": "wrong"}, expect=401)
check("wrong password blocked", True)

emp = login("giridhar@peopleflow.demo")
_, cls = call("/api/ai/classify", "POST", {"message": "I need a new laptop"}, emp, 200)
check("AI classify laptop -> IT + approval", cls["department"] == "IT" and cls["requires_approval"])

_, created = call("/api/requests", "POST", {"message": "I need a new laptop for my project"}, emp, 201)
ticket = created["ticket"]
check("request creates ticket routed to IT", ticket["department"] == "IT" and ticket["status"] == "Pending Approval")
call("/api/requests", "POST", {"message": "I need a new laptop again please"}, emp, expect=409)
check("duplicate detection", True)

mgr = login("rahul@peopleflow.demo")
_, approvals = call("/api/approvals", token=mgr, expect=200)
pending = [a for a in approvals["approvals"] if a["status"] == "Pending"]
check("approval workflow created", len(pending) >= 1)
_, decided = call(f"/api/approvals/{pending[0]['id']}/decide", "POST", {"approve": True}, mgr, 200)
check("manager approval assigns ticket", decided["ticket"]["status"] == "Assigned")

_, ans = call("/api/policies/ask", "POST", {"question": "How many annual leaves can I take?"}, emp, 200)
check("RAG policy answer with source", "18" in ans["answer"] and "Leave Policy" in (ans["source"] or ""))
_, unknown = call("/api/policies/ask", "POST", {"question": "What is the company stock price tomorrow?"}, emp, 200)
check("RAG refuses unknown", unknown["source"] is None)

hr = login("priya@peopleflow.demo")
_, ob = call("/api/onboarding", "POST", {"name": "Test Joiner", "department": "Engineering", "joining_date": "2026-12-22"}, hr, 201)
check("onboarding auto-creates 9 tasks", ob["tasks_created"] == 9)
call("/api/onboarding", "POST", {"name": "X"}, emp, expect=403)
check("onboarding HR-only RBAC", True)

call("/api/leave", "POST", {"days": 99, "from": "2027-01-01"}, emp, expect=422)
check("leave balance rule validation", True)
_, leave = call("/api/leave", "POST", {"days": 2, "from": "2027-01-04"}, emp, 201)
check("leave request workflow", leave["ticket"]["department"] == "HR")

it = login("amit@peopleflow.demo")
call("/api/payroll/me", token=it, expect=403)
check("payroll restricted for IT role", True)
_, pay = call("/api/payroll/me", token=emp, expect=200)
check("own payslip visible", pay["net"] == 75600)

_, dsar = call("/api/dsar", "POST", {"type": "Access my personal data"}, emp, 201)
check("DSAR registered with human review", dsar["reference"].startswith("DSAR-"))

_, analytics = call("/api/analytics", token=hr, expect=200)
check("analytics from DB", analytics["total_requests"] >= 5 and analytics["by_department"])
_, notifs = call("/api/notifications", token=emp, expect=200)
check("notifications delivered", len(notifs["notifications"]) >= 2)
_, audit = call("/api/audit", token=hr, expect=200)
check("audit log recorded", len(audit["audit"]) >= 5)
_, integ = call("/api/integrations/Webhook/test", "POST", {}, hr, 200)
check("integration adapter test", integ["ok"])
_, tickets = call("/api/tickets", token=emp, expect=200)
check("employee sees own tickets only", all(t["requester"] == "Giridhar Naik" for t in tickets["tickets"]))

# --- PeopleFlow AI: task management scenario A ---
_, emps = call("/api/employees", token=hr, expect=200)
giridhar_id = [e["id"] for e in emps["employees"] if e["email"].startswith("giridhar")][0]
_, task = call("/api/tasks", "POST", {"title": "Build AI classifier v2", "description": "Structured JSON + fallback",
    "assignee_id": giridhar_id, "priority": "High", "due_date": "2027-01-10"}, hr, 201)
check("HR creates and assigns task", task["code"].startswith("TSK-"))
_, mytasks = call("/api/tasks", token=emp, expect=200)
check("employee sees assigned task", any(t["code"] == task["code"] for t in mytasks["tasks"]))
_, upd = call(f"/api/tasks/{task['id']}/updates", "POST", {"progress": 60, "note": "Core logic done"}, emp, 200)
check("employee updates progress to 60%", upd["progress"] == 60)
_, blk = call(f"/api/tasks/{task['id']}/updates", "POST", {"progress": 60, "blocker": "Waiting for API key"}, emp, 200)
check("employee reports blocker", blk["status"] == "Blocked")
call(f"/api/tasks/{task['id']}/submit", "POST", {"note": "Done"}, emp, 200)
check("employee submits for review", True)
call(f"/api/tasks/{task['id']}/approve", "POST", {}, emp, expect=403)
check("employee cannot self-approve", True)
_, appr = call(f"/api/tasks/{task['id']}/approve", "POST", {"comment": "Great work"}, mgr, 200)
check("manager approves task", appr["status"] == "Completed")
_, detail = call(f"/api/tasks/{task['id']}", token=hr, expect=200)
check("task history persisted", len(detail["updates"]) >= 5)
_, radar = call("/api/problem-radar", token=mgr, expect=200)
check("ProblemRadar insights", "insights" in radar)
_, goal = call("/api/goals", "POST", {"title": "Ship PeopleFlow AI"}, emp, 201)
check("goal created", goal["id"] > 0)
lead = login("arjun@peopleflow.demo")
_, ltasks = call("/api/tasks", token=lead, expect=200)
check("team leader role works", "tasks" in ltasks)
_, newemp = call("/api/employees", "POST", {"name": "Test Person", "email": "test.person@peopleflow.demo",
    "department": "Engineering", "designation": "Developer"}, hr, 201)
check("HR creates employee with login", newemp["employee_code"].startswith("EMP-"))

server.shutdown()
print(f"\nALL {len(passed)} FULL-STACK CHECKS PASSED")
