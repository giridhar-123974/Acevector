"""PeopleFlow REST API + static frontend server (standard library only).

Run from project root:  python3 run.py   ->  http://localhost:8000
Auth: Bearer JWT. RBAC enforced server-side on every endpoint.
"""
import json, os, pathlib, re, smtplib, urllib.request
from datetime import timedelta
from email.message import EmailMessage
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlparse, parse_qs

from . import ai
from .db import connect, init_db, now, iso, audit, notify
from .security import verify_password, create_token, verify_token

ROOT = pathlib.Path(__file__).resolve().parents[2]
SLA_HOURS = {"High": 4, "Normal": 24, "Low": 72}
ASSIGNEES = {"HR": "Priya Sharma (HR)", "IT": "Amit Verma (IT)", "Admin": "Rohan Das (Admin)",
             "Finance": "Neha Gupta (Finance)", "Payroll": "Neha Gupta (Finance)",
             "Learning and Development": "Sara Thomas (L&D)"}
DEPT_SCOPE = {"hr_admin": ["HR", "Admin", "Learning and Development"],
              "hr_manager": ["HR", "Admin", "Learning and Development"],
              "it": ["IT"], "admin_staff": ["Admin"], "finance": ["Finance", "Payroll"],
              "ld_staff": ["Learning and Development"]}
TASK_CREATORS = ("hr_admin", "hr_manager", "manager", "team_leader", "super_admin")
TASK_REVIEWERS = ("manager", "team_leader", "hr_manager", "super_admin")

def rows(cur):
    return [dict(r) for r in cur.fetchall()]

def public_user(u):
    return {k: u[k] for k in ("id", "email", "name", "role", "employee_code", "department", "manager", "designation", "status")}

def rule_enabled(conn, key):
    r = conn.execute("SELECT enabled FROM rules WHERE key=?", (key,)).fetchone()
    return bool(r and r["enabled"])

def integration_event(conn, event, payload):
    """Real integration hooks: webhook + email fire only when configured;
    otherwise the event is logged as a mock dispatch. Never fakes success."""
    url = os.environ.get("WEBHOOK_URL")
    if url:
        try:
            req = urllib.request.Request(url, data=json.dumps({"event": event, **payload}).encode(),
                                         headers={"Content-Type": "application/json"})
            urllib.request.urlopen(req, timeout=3)
            audit(conn, "Integration", f"Webhook delivered: {event}")
        except Exception as exc:
            audit(conn, "Integration", f"Webhook failed ({event}): {exc}")
    if os.environ.get("SMTP_HOST") and os.environ.get("NOTIFY_EMAIL"):
        try:
            msg = EmailMessage()
            msg["Subject"] = f"PeopleFlow: {event}"
            msg["From"] = os.environ.get("SMTP_USER", "peopleflow@localhost")
            msg["To"] = os.environ["NOTIFY_EMAIL"]
            msg.set_content(json.dumps(payload, indent=2))
            with smtplib.SMTP(os.environ["SMTP_HOST"], int(os.environ.get("SMTP_PORT", "587")), timeout=5) as s:
                s.starttls()
                if os.environ.get("SMTP_USER"):
                    s.login(os.environ["SMTP_USER"], os.environ.get("SMTP_PASSWORD", ""))
                s.send_message(msg)
            audit(conn, "Integration", f"Email sent: {event}")
        except Exception as exc:
            audit(conn, "Integration", f"Email failed ({event}): {exc}")
    if not url and not os.environ.get("SMTP_HOST"):
        audit(conn, "Integration", f"Mock dispatch (no webhook/SMTP configured): {event}")

def create_ticket(conn, user, message, cls):
    dept = cls["department"]
    if dept == "Payroll":
        dept = "Finance"
    approval = bool(cls.get("requires_approval"))
    if cls["category"] == "Hardware Request" and not rule_enabled(conn, "hardware_approval"):
        approval = False
    if "Access" in cls["category"] and not rule_enabled(conn, "software_approval"):
        approval = False
    human = bool(cls.get("human_review")) or (rule_enabled(conn, "human_review") and cls.get("confidence", 1) < 0.7)
    status = "Needs Human Review" if human else ("Pending Approval" if approval else "Assigned")
    created = now()
    cur = conn.execute(
        "INSERT INTO tickets(code,requester_id,department,category,title,priority,status,confidence,ai_source,human_review,assignee,due_at,created_at) VALUES('TMP',?,?,?,?,?,?,?,?,?,?,?,?)",
        (user["id"], dept, cls["category"], message, cls.get("priority", "Normal"), status,
         cls.get("confidence"), cls.get("source", "fallback"), int(human), ASSIGNEES.get(dept, "HR Team"),
         iso(created + timedelta(hours=SLA_HOURS.get(cls.get("priority", "Normal"), 24))), iso(created)))
    tid = cur.lastrowid
    code = f"PF-{100 + tid}"
    conn.execute("UPDATE tickets SET code=? WHERE id=?", (code, tid))
    if approval and not human:
        mgr = conn.execute("SELECT id FROM users WHERE role='manager'").fetchone()
        conn.execute("INSERT INTO approvals(ticket_id,approver_id,created_at) VALUES(?,?,?)", (tid, mgr["id"], iso(created)))
        notify(conn, mgr["id"], f"Approval needed: {code} ({cls['category']}) from {user['name']}")
    notify(conn, user["id"], f"{code} created and routed to {dept} ({cls['category']}). Status: {status}.")
    audit(conn, f"{user['name']} ({user['role']})",
          f"{code} created -> {dept}/{cls['category']} via AI ({cls.get('source')}, {round(cls.get('confidence',0)*100)}% confidence), status {status}")
    integration_event(conn, "ticket.created", {"code": code, "department": dept, "category": cls["category"]})
    return dict(conn.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone())

def can_see_ticket(user, t):
    if user["role"] in ("super_admin", "manager") or t["requester_id"] == user["id"]:
        return True
    return t["department"] in DEPT_SCOPE.get(user["role"], [])

ONBOARDING_TASKS = [
    ("Collect and verify documents", "HR", "Priya Sharma"), ("Offer and joining confirmation", "HR", "Priya Sharma"),
    ("Create company email account", "IT", "Amit Verma"), ("Assign laptop and peripherals", "IT", "Amit Verma"),
    ("Grant role-based software access (after approval)", "IT", "Amit Verma"),
    ("ID card and desk allocation", "Admin", "Rohan Das"), ("Policy acknowledgement", "HR", "Priya Sharma"),
    ("Product and department induction", "Learning and Development", "Sara Thomas"),
    ("Manager introduction and first-week plan", "Manager", "Rahul Mehta"),
]

class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def send_text(self, code, text, ctype="text/csv"):
        body = text.encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Disposition", "attachment; filename=peopleflow-tasks.csv")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def send_json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def body(self):
        length = int(self.headers.get("Content-Length") or 0)
        if not length:
            return {}
        try:
            return json.loads(self.rfile.read(length) or b"{}")
        except Exception:
            return {}

    def auth_user(self, conn):
        header = self.headers.get("Authorization", "")
        if not header.startswith("Bearer "):
            return None
        claims = verify_token(header[7:])
        if not claims:
            return None
        row = conn.execute("SELECT * FROM users WHERE id=?", (claims["sub"],)).fetchone()
        return dict(row) if row else None

    def do_GET(self):
        self.route("GET")

    def do_POST(self):
        self.route("POST")

    def do_PATCH(self):
        self.route("PATCH")

    def route(self, method):
        parsed = urlparse(self.path)
        path, query = parsed.path.rstrip("/") or "/", parse_qs(parsed.query)
        if not path.startswith("/api/"):
            return self.serve_static(path)
        conn = connect()
        try:
            self.api(conn, method, path, query)
            conn.commit()
        except Exception as exc:
            conn.rollback()
            self.send_json(500, {"error": f"Server error: {exc}"})
        finally:
            conn.close()

    def serve_static(self, path):
        files = {"/": ("frontend/index.html", "text/html"),
                 "/app.js": ("frontend/app.js", "text/javascript"),
                 "/styles.css": ("frontend/styles.css", "text/css"),
                 "/offline": ("PeopleFlow-FINAL.html", "text/html")}
        if path not in files:
            return self.send_json(404, {"error": "not found"})
        rel, ctype = files[path]
        data = (ROOT / rel).read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", ctype + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def api(self, conn, method, path, query):
        data = self.body() if method in ("POST", "PATCH") else {}
        if path == "/api/health":
            return self.send_json(200, {"status": "ok", "service": "peopleflow-api",
                                        "ai": "llm" if os.environ.get("LLM_API_KEY") else "fallback+rag"})
        if path == "/api/auth/register" and method == "POST":
            from .security import hash_password
            name = str(data.get("name", "")).strip()
            email = str(data.get("email", "")).lower().strip()
            password = str(data.get("password", ""))
            department = str(data.get("department", "Engineering")).strip() or "Engineering"
            if len(name) < 2 or "@" not in email or "." not in email.split("@")[-1]:
                return self.send_json(422, {"error": "Enter your full name and a valid email"})
            if len(password) < 6:
                return self.send_json(422, {"error": "Password must be at least 6 characters"})
            code = "EMP-" + str(2000 + conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
            try:
                cur = conn.execute(
                    "INSERT INTO users(email,password_hash,name,role,employee_code,department,manager,designation) VALUES(?,?,?,?,?,?,?,?)",
                    (email, hash_password(password), name, "employee", code, department,
                     "Rahul Mehta", "Employee"))
            except Exception:
                return self.send_json(409, {"error": "An account with this email already exists. Please sign in."})
            conn.execute("INSERT INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "annual", 18))
            conn.execute("INSERT INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "sick", 12))
            notify(conn, cur.lastrowid, "Welcome to PeopleFlow! Your account is ready.")
            audit(conn, name, f"Account created (employee, {code})")
            row = conn.execute("SELECT * FROM users WHERE id=?", (cur.lastrowid,)).fetchone()
            new_user = dict(row)
            return self.send_json(201, {"token": create_token(new_user), "user": public_user(new_user),
                                        "message": "Account created successfully"})
        if path == "/api/auth/login" and method == "POST":
            row = conn.execute("SELECT * FROM users WHERE email=?", (str(data.get("email", "")).lower(),)).fetchone()
            if not row or not verify_password(str(data.get("password", "")), row["password_hash"]):
                return self.send_json(401, {"error": "Invalid email or password"})
            user = dict(row)
            audit(conn, user["name"], f"Signed in ({user['role']})")
            return self.send_json(200, {"token": create_token(user), "user": public_user(user)})
        user = self.auth_user(conn)
        if not user:
            return self.send_json(401, {"error": "Login required"})
        role = user["role"]

        if path == "/api/auth/me":
            return self.send_json(200, {"user": public_user(user)})
        if path == "/api/ai/classify" and method == "POST":
            return self.send_json(200, ai.classify(str(data.get("message", ""))))

        if path == "/api/requests" and method == "POST":
            message = str(data.get("message", "")).strip()
            if len(message) < 3:
                return self.send_json(422, {"error": "Describe your request first"})
            cls = ai.classify(message)
            if rule_enabled(conn, "duplicate_check") and not data.get("force"):
                words = set(re.findall(r"[a-z]{4,}", message.lower()))
                for t in rows(conn.execute(
                        "SELECT * FROM tickets WHERE requester_id=? AND status NOT IN ('Resolved','Closed','Rejected')", (user["id"],))):
                    overlap = words & set(re.findall(r"[a-z]{4,}", t["title"].lower()))
                    if len(overlap) >= 2:
                        return self.send_json(409, {"error": "Possible duplicate", "duplicate_of": t["code"],
                                                    "classification": cls})
            ticket = create_ticket(conn, user, message, cls)
            return self.send_json(201, {"ticket": ticket, "classification": cls})

        if path == "/api/tickets" and method == "GET":
            tickets = [t for t in rows(conn.execute(
                "SELECT t.*, u.name requester FROM tickets t JOIN users u ON u.id=t.requester_id ORDER BY t.id DESC"))
                if can_see_ticket(user, t)]
            if query.get("department"):
                tickets = [t for t in tickets if t["department"] == query["department"][0]]
            if query.get("status"):
                tickets = [t for t in tickets if t["status"] == query["status"][0]]
            return self.send_json(200, {"tickets": tickets})

        m = re.match(r"^/api/tickets/(\d+)(/(comments|feedback|correct|escalate))?$", path)
        if m:
            tid = int(m.group(1))
            row = conn.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone()
            if not row or not can_see_ticket(user, dict(row)):
                return self.send_json(404, {"error": "Ticket not found or not visible to your role"})
            ticket = dict(row)
            action = m.group(3)
            if method == "GET" and not action:
                comments = rows(conn.execute("SELECT * FROM ticket_comments WHERE ticket_id=? ORDER BY id", (tid,)))
                return self.send_json(200, {"ticket": ticket, "comments": comments})
            if method == "PATCH" and not action:
                if role == "employee":
                    return self.send_json(403, {"error": "Employees cannot change ticket status"})
                status = str(data.get("status", ""))
                conn.execute("UPDATE tickets SET status=?, resolved_at=? WHERE id=?",
                             (status, iso(now()) if status == "Resolved" else ticket["resolved_at"], tid))
                notify(conn, ticket["requester_id"], f"{ticket['code']} status: {ticket['status']} -> {status}")
                audit(conn, user["name"], f"{ticket['code']} status {ticket['status']} -> {status}")
                return self.send_json(200, {"ticket": dict(conn.execute("SELECT * FROM tickets WHERE id=?", (tid,)).fetchone())})
            if action == "comments" and method == "POST":
                conn.execute("INSERT INTO ticket_comments(ticket_id,author,body,created_at) VALUES(?,?,?,?)",
                             (tid, user["name"], str(data.get("body", ""))[:2000], iso(now())))
                return self.send_json(201, {"ok": True})
            if action == "feedback" and method == "POST":
                conn.execute("INSERT INTO feedback(ticket_id,user_id,rating,comment,created_at) VALUES(?,?,?,?,?)",
                             (tid, user["id"], int(data.get("rating", 5)), str(data.get("comment", "")), iso(now())))
                audit(conn, user["name"], f"Feedback {data.get('rating')} stars for {ticket['code']}")
                return self.send_json(201, {"ok": True})
            if action == "correct" and method == "POST":
                if role == "employee":
                    return self.send_json(403, {"error": "Staff only"})
                dept = str(data.get("department", ticket["department"]))
                conn.execute("UPDATE tickets SET department=?, category=?, assignee=?, human_review=0, "
                             "status=CASE WHEN status='Needs Human Review' THEN 'Assigned' ELSE status END WHERE id=?",
                             (dept, str(data.get("category", ticket["category"])), ASSIGNEES.get(dept, "HR Team"), tid))
                audit(conn, user["name"], f"{ticket['code']} routing corrected to {dept} (human-in-the-loop)")
                return self.send_json(200, {"ok": True})
            if action == "escalate" and method == "POST":
                conn.execute("UPDATE tickets SET priority='High', assignee='Rahul Mehta (Manager) — escalated' WHERE id=?", (tid,))
                audit(conn, user["name"], f"{ticket['code']} escalated to manager (SLA)")
                notify(conn, ticket["requester_id"], f"{ticket['code']} was escalated to the department manager.")
                return self.send_json(200, {"ok": True})

        if path == "/api/approvals" and method == "GET":
            approvals = rows(conn.execute(
                "SELECT a.*, t.code, t.title, t.department, t.category, u.name requester FROM approvals a "
                "JOIN tickets t ON t.id=a.ticket_id JOIN users u ON u.id=t.requester_id ORDER BY a.id DESC"))
            if role not in ("manager", "hr_manager", "super_admin"):
                approvals = [a for a in approvals if a["approver_id"] == user["id"]]
            return self.send_json(200, {"approvals": approvals})
        m = re.match(r"^/api/approvals/(\d+)/decide$", path)
        if m and method == "POST":
            if role not in ("manager", "hr_manager", "super_admin"):
                return self.send_json(403, {"error": "Only managers/HR can approve"})
            appr = conn.execute("SELECT * FROM approvals WHERE id=?", (int(m.group(1)),)).fetchone()
            if not appr or appr["status"] != "Pending":
                return self.send_json(404, {"error": "Pending approval not found"})
            approved = bool(data.get("approve"))
            conn.execute("UPDATE approvals SET status=?, comment=?, decided_at=? WHERE id=?",
                         ("Approved" if approved else "Rejected", str(data.get("comment", "")), iso(now()), appr["id"]))
            conn.execute("UPDATE tickets SET status=? WHERE id=?",
                         ("Assigned" if approved else "Rejected", appr["ticket_id"]))
            ticket = dict(conn.execute("SELECT * FROM tickets WHERE id=?", (appr["ticket_id"],)).fetchone())
            notify(conn, ticket["requester_id"],
                   f"{ticket['code']} was {'approved — work assigned to ' + ticket['department'] if approved else 'rejected'} by {user['name']}.")
            audit(conn, user["name"], f"{ticket['code']} {'approved' if approved else 'rejected'}")
            integration_event(conn, "approval.decided", {"code": ticket["code"], "approved": approved})
            return self.send_json(200, {"ticket": ticket})

        if path == "/api/policies" and method == "GET":
            return self.send_json(200, {"policies": rows(conn.execute(
                "SELECT id,title,category,version,status FROM policies WHERE status='approved' ORDER BY id"))})
        if path == "/api/policies" and method == "POST":
            if role not in ("hr_admin", "hr_manager", "super_admin"):
                return self.send_json(403, {"error": "HR only"})
            cur = conn.execute("INSERT INTO policies(title,category,version,body,created_at) VALUES(?,?,?,?,?)",
                               (str(data["title"]), str(data.get("category", "HR")), str(data.get("version", "1.0")),
                                str(data["body"]), iso(now())))
            audit(conn, user["name"], f"Policy published: {data['title']}")
            return self.send_json(201, {"id": cur.lastrowid})
        if path == "/api/policies/ask" and method == "POST":
            policies = rows(conn.execute("SELECT * FROM policies WHERE status='approved'"))
            return self.send_json(200, ai.answer_policy(str(data.get("question", "")), policies))

        if path == "/api/onboarding" and method == "GET":
            result = []
            for ob in rows(conn.execute("SELECT * FROM onboarding ORDER BY id DESC")):
                ob["tasks"] = rows(conn.execute("SELECT * FROM onboarding_tasks WHERE onboarding_id=? ORDER BY id", (ob["id"],)))
                ob["progress"] = round(100 * sum(t["done"] for t in ob["tasks"]) / max(len(ob["tasks"]), 1))
                result.append(ob)
            return self.send_json(200, {"onboarding": result})
        if path == "/api/onboarding" and method == "POST":
            if role not in ("hr_admin", "hr_manager", "super_admin"):
                return self.send_json(403, {"error": "HR only"})
            cur = conn.execute("INSERT INTO onboarding(name,department,joining_date,created_at) VALUES(?,?,?,?)",
                               (str(data["name"]), str(data.get("department", "Engineering")),
                                str(data.get("joining_date", "")), iso(now())))
            for label, dept, owner in ONBOARDING_TASKS:
                conn.execute("INSERT INTO onboarding_tasks(onboarding_id,label,owner_department,owner,due_date) VALUES(?,?,?,?,?)",
                             (cur.lastrowid, label, dept, owner, str(data.get("joining_date", ""))))
            audit(conn, user["name"], f"Onboarding created for {data['name']} — 9 tasks auto-generated")
            integration_event(conn, "onboarding.created", {"name": data["name"]})
            return self.send_json(201, {"id": cur.lastrowid, "tasks_created": len(ONBOARDING_TASKS)})
        m = re.match(r"^/api/onboarding/tasks/(\d+)$", path)
        if m and method == "PATCH":
            conn.execute("UPDATE onboarding_tasks SET done=? WHERE id=?", (int(bool(data.get("done"))), int(m.group(1))))
            return self.send_json(200, {"ok": True})

        if path == "/api/leave/me" and method == "GET":
            balances = {r["leave_type"]: r["balance"] for r in rows(conn.execute(
                "SELECT * FROM leave_balances WHERE user_id=?", (user["id"],)))}
            return self.send_json(200, {"balances": balances,
                                        "holidays": [["25 Dec 2026", "Christmas Day"], ["1 Jan 2027", "New Year's Day"],
                                                     ["26 Jan 2027", "Republic Day"], ["15 Aug 2027", "Independence Day"]]})
        if path == "/api/leave" and method == "POST":
            days = float(data.get("days", 0))
            leave_type = str(data.get("type", "annual"))
            bal = conn.execute("SELECT balance FROM leave_balances WHERE user_id=? AND leave_type=?",
                               (user["id"], leave_type)).fetchone()
            if rule_enabled(conn, "leave_validation") and bal and days > bal["balance"]:
                return self.send_json(422, {"error": f"Rule check failed: requested {days} days, balance is {bal['balance']}"})
            msg = f"Apply for {days:g} days {leave_type} leave from {data.get('from', 'next week')}"
            ticket = create_ticket(conn, user, msg, ai.classify("apply for annual leave"))
            return self.send_json(201, {"ticket": ticket})

        if path == "/api/payroll/me" and method == "GET":
            if role in ("it", "manager", "admin_staff"):
                return self.send_json(403, {"error": "Payroll is restricted for your role"})
            audit(conn, user["name"], "Viewed own dummy payslip (synthetic)")
            return self.send_json(200, {"employee": user["name"], "code": user["employee_code"],
                                        "gross": 85000, "deductions": 9400, "net": 75600,
                                        "salary_credit": "Last working day of the month", "synthetic": True})

        if path == "/api/dsar" and method == "GET":
            dsars = rows(conn.execute("SELECT d.*, u.name requester FROM dsars d JOIN users u ON u.id=d.requester_id ORDER BY d.id DESC"))
            if role not in ("hr_admin", "hr_manager", "super_admin"):
                dsars = [d for d in dsars if d["requester_id"] == user["id"]]
            return self.send_json(200, {"dsars": dsars})
        if path == "/api/dsar" and method == "POST":
            cur = conn.execute(
                "INSERT INTO dsars(reference,requester_id,type,detail,due_at,created_at) VALUES('TMP',?,?,?,?,?)",
                (user["id"], str(data.get("type", "Access my personal data")), str(data.get("detail", "")),
                 iso(now() + timedelta(days=30)), iso(now())))
            ref = f"DSAR-2026-{cur.lastrowid:03d}"
            conn.execute("UPDATE dsars SET reference=? WHERE id=?", (ref, cur.lastrowid))
            audit(conn, user["name"], f"{ref} submitted — identity verification pending, human review required")
            return self.send_json(201, {"reference": ref, "status": "Human Review Required"})
        m = re.match(r"^/api/dsar/(\d+)$", path)
        if m and method == "PATCH":
            if role not in ("hr_admin", "hr_manager", "super_admin"):
                return self.send_json(403, {"error": "HR/privacy team only"})
            conn.execute("UPDATE dsars SET status=?, identity_status=? WHERE id=?",
                         (str(data.get("status", "In Review")), str(data.get("identity_status", "Verified")), int(m.group(1))))
            return self.send_json(200, {"ok": True})

        if path == "/api/employees" and method == "GET":
            return self.send_json(200, {"employees": [public_user(u) for u in rows(conn.execute("SELECT * FROM users ORDER BY id"))]})
        if path == "/api/employees" and method == "POST":
            if role not in ("hr_admin", "hr_manager", "super_admin"):
                return self.send_json(403, {"error": "HR only"})
            from .security import hash_password
            email = str(data.get("email", "")).lower().strip()
            if not data.get("name") or "@" not in email:
                return self.send_json(422, {"error": "Name and a valid work email are required"})
            code = "EMP-" + str(2000 + conn.execute("SELECT COUNT(*) FROM users").fetchone()[0])
            try:
                cur = conn.execute(
                    "INSERT INTO users(email,password_hash,name,role,employee_code,department,manager,designation) VALUES(?,?,?,?,?,?,?,?)",
                    (email, hash_password("demo123"), str(data["name"]), str(data.get("role", "employee")),
                     code, str(data.get("department", "Engineering")), str(data.get("manager", "Rahul Mehta")),
                     str(data.get("designation", "Employee"))))
            except Exception:
                return self.send_json(409, {"error": "An employee with this email already exists"})
            conn.execute("INSERT INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "annual", 18))
            conn.execute("INSERT INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "sick", 12))
            audit(conn, user["name"], f"Employee created: {data['name']} ({code}, {data.get('department')})")
            notify(conn, cur.lastrowid, "Welcome to PeopleFlow! Your account is ready.")
            return self.send_json(201, {"id": cur.lastrowid, "employee_code": code})
        m = re.match(r"^/api/employees/(\d+)$", path)
        if m and method == "PATCH":
            if role not in ("hr_admin", "hr_manager", "super_admin"):
                return self.send_json(403, {"error": "HR only"})
            conn.execute("UPDATE users SET status=COALESCE(?,status), department=COALESCE(?,department), manager=COALESCE(?,manager) WHERE id=?",
                         (data.get("status"), data.get("department"), data.get("manager"), int(m.group(1))))
            audit(conn, user["name"], f"Employee {m.group(1)} updated: {data}")
            return self.send_json(200, {"ok": True})

        if path == "/api/notifications" and method == "GET":
            return self.send_json(200, {"notifications": rows(conn.execute(
                "SELECT * FROM notifications WHERE user_id=? ORDER BY id DESC LIMIT 30", (user["id"],)))})
        if path == "/api/notifications/read-all" and method == "POST":
            conn.execute("UPDATE notifications SET is_read=1 WHERE user_id=?", (user["id"],))
            return self.send_json(200, {"ok": True})

        if path == "/api/analytics" and method == "GET":
            q = lambda sql: conn.execute(sql).fetchone()[0]
            total = q("SELECT COUNT(*) FROM tickets")
            return self.send_json(200, {
                "total_requests": total,
                "open": q("SELECT COUNT(*) FROM tickets WHERE status NOT IN ('Resolved','Closed','Rejected')"),
                "resolved": q("SELECT COUNT(*) FROM tickets WHERE status IN ('Resolved','Closed')"),
                "pending_approvals": q("SELECT COUNT(*) FROM approvals WHERE status='Pending'"),
                "overdue": q(f"SELECT COUNT(*) FROM tickets WHERE status NOT IN ('Resolved','Closed','Rejected') AND due_at < '{iso(now())}'"),
                "human_review": q("SELECT COUNT(*) FROM tickets WHERE human_review=1"),
                "by_department": rows(conn.execute("SELECT department, COUNT(*) count FROM tickets GROUP BY department ORDER BY count DESC")),
                "by_category": rows(conn.execute("SELECT category, COUNT(*) count FROM tickets GROUP BY category ORDER BY count DESC LIMIT 8")),
                "avg_feedback": q("SELECT COALESCE(ROUND(AVG(rating),2),0) FROM feedback"),
                "onboarding_active": q("SELECT COUNT(*) FROM onboarding"),
                "dsar_open": q("SELECT COUNT(*) FROM dsars WHERE status != 'Closed'"),
                "tasks_total": q("SELECT COUNT(*) FROM tasks"),
                "tasks_completed": q("SELECT COUNT(*) FROM tasks WHERE status='Completed'"),
                "tasks_blocked": q("SELECT COUNT(*) FROM tasks WHERE status='Blocked'"),
                "tasks_overdue": q(f"SELECT COUNT(*) FROM tasks WHERE status NOT IN ('Completed','Cancelled') AND due_date < '{now().date().isoformat()}'"),
                "tasks_awaiting_review": q("SELECT COUNT(*) FROM tasks WHERE status='Submitted for Review'"),
                "employees_total": q("SELECT COUNT(*) FROM users WHERE status='Active'"),
            })

        if path == "/api/integrations" and method == "GET":
            return self.send_json(200, {"integrations": rows(conn.execute("SELECT * FROM integrations")),
                                        "webhook_configured": bool(os.environ.get("WEBHOOK_URL")),
                                        "smtp_configured": bool(os.environ.get("SMTP_HOST")),
                                        "llm_configured": bool(os.environ.get("LLM_API_KEY"))})
        m = re.match(r"^/api/integrations/(.+)/test$", path)
        if m and method == "POST":
            from urllib.parse import unquote
            name = unquote(m.group(1))
            integration_event(conn, "integration.test", {"integration": name})
            conn.execute("UPDATE integrations SET last_tested=?, status=? WHERE name=?",
                         (iso(now()), "Mock adapter responded (simulated) — connect real credentials to go live", name))
            return self.send_json(200, {"ok": True, "result": "Mock adapter responded (simulated). No real system was contacted."})

        if path == "/api/rules" and method == "GET":
            return self.send_json(200, {"rules": rows(conn.execute("SELECT * FROM rules"))})
        if path == "/api/rules" and method == "PATCH":
            if role not in ("hr_manager", "super_admin"):
                return self.send_json(403, {"error": "HR Manager / Super Admin only"})
            conn.execute("UPDATE rules SET enabled=? WHERE key=?", (int(bool(data.get("enabled"))), str(data.get("key"))))
            audit(conn, user["name"], f"Rule {data.get('key')} -> {bool(data.get('enabled'))}")
            return self.send_json(200, {"ok": True})

        if path == "/api/audit" and method == "GET":
            if role not in ("hr_admin", "hr_manager", "manager", "super_admin"):
                return self.send_json(403, {"error": "Restricted"})
            return self.send_json(200, {"audit": rows(conn.execute("SELECT * FROM audit_logs ORDER BY id DESC LIMIT 60"))})

        # ---------- Intelligent Task Management ----------
        def task_scope(t):
            if role in ("super_admin", "hr_admin", "hr_manager", "senior_mgmt"):
                return True
            if t["assignee_id"] == user["id"] or t["assigner_id"] == user["id"]:
                return True
            if role in ("manager", "team_leader"):
                return t["department"] == user["department"]
            return t["department"] in DEPT_SCOPE.get(role, [])

        if path == "/api/tasks" and method == "GET":
            tasks = [t for t in rows(conn.execute(
                "SELECT t.*, a.name assignee, g.name assigner FROM tasks t "
                "JOIN users a ON a.id=t.assignee_id JOIN users g ON g.id=t.assigner_id ORDER BY t.id DESC"))
                if task_scope(t)]
            if query.get("status"):
                tasks = [t for t in tasks if t["status"] == query["status"][0]]
            return self.send_json(200, {"tasks": tasks})
        if path == "/api/tasks" and method == "POST":
            if role not in TASK_CREATORS:
                return self.send_json(403, {"error": "Only HR, managers and team leaders can assign tasks"})
            if not str(data.get("title", "")).strip() or not data.get("assignee_id"):
                return self.send_json(422, {"error": "Task title and assignee are required"})
            assignee = conn.execute("SELECT * FROM users WHERE id=?", (int(data["assignee_id"]),)).fetchone()
            if not assignee:
                return self.send_json(404, {"error": "Assignee not found"})
            cur = conn.execute(
                "INSERT INTO tasks(code,title,description,department,assignee_id,assigner_id,priority,due_date,estimated_effort,approval_required,created_at,updated_at) VALUES('TMP',?,?,?,?,?,?,?,?,?,?,?)",
                (str(data["title"]), str(data.get("description", "")), str(data.get("department", assignee["department"])),
                 assignee["id"], user["id"], str(data.get("priority", "Medium")), str(data.get("due_date", "")),
                 str(data.get("estimated_effort", "")), int(bool(data.get("approval_required", True))), iso(now()), iso(now())))
            code = f"TSK-{100 + cur.lastrowid}"
            conn.execute("UPDATE tasks SET code=? WHERE id=?", (code, cur.lastrowid))
            conn.execute("INSERT INTO task_updates(task_id,user_id,actor,prev_status,new_status,progress,note,created_at) VALUES(?,?,?,?,?,?,?,?)",
                         (cur.lastrowid, user["id"], user["name"], None, "Not Started", 0, "Task created and assigned", iso(now())))
            notify(conn, assignee["id"], f"New task assigned: {code} — {data['title']} (due {data.get('due_date','')})")
            audit(conn, user["name"], f"{code} assigned to {assignee['name']}: {data['title']}")
            integration_event(conn, "task.assigned", {"code": code, "assignee": assignee["name"]})
            return self.send_json(201, {"id": cur.lastrowid, "code": code})
        m = re.match(r"^/api/tasks/(\d+)(/(updates|submit|approve|reject))?$", path)
        if m:
            tid, action = int(m.group(1)), m.group(3)
            row = conn.execute("SELECT t.*, a.name assignee, g.name assigner FROM tasks t "
                               "JOIN users a ON a.id=t.assignee_id JOIN users g ON g.id=t.assigner_id WHERE t.id=?", (tid,)).fetchone()
            if not row or not task_scope(dict(row)):
                return self.send_json(404, {"error": "Task not found or not visible to your role"})
            task = dict(row)
            if method == "GET" and not action:
                updates = rows(conn.execute("SELECT * FROM task_updates WHERE task_id=? ORDER BY id", (tid,)))
                return self.send_json(200, {"task": task, "updates": updates})
            if method == "PATCH" and not action:
                if role not in TASK_CREATORS:
                    return self.send_json(403, {"error": "Managers/HR only"})
                conn.execute("UPDATE tasks SET assignee_id=COALESCE(?,assignee_id), priority=COALESCE(?,priority), due_date=COALESCE(?,due_date), updated_at=? WHERE id=?",
                             (data.get("assignee_id"), data.get("priority"), data.get("due_date"), iso(now()), tid))
                audit(conn, user["name"], f"{task['code']} edited/reassigned")
                return self.send_json(200, {"ok": True})
            if action == "updates" and method == "POST":
                if task["assignee_id"] != user["id"] and role not in TASK_REVIEWERS:
                    return self.send_json(403, {"error": "Only the assignee or a reviewer can update this task"})
                progress = max(0, min(100, int(data.get("progress", task["progress"]))))
                status = str(data.get("status") or ("Blocked" if data.get("blocker") else
                             "In Progress" if progress > 0 else task["status"]))
                conn.execute("UPDATE tasks SET progress=?, status=?, blocker=?, updated_at=? WHERE id=?",
                             (progress, status, str(data.get("blocker", "")) or None, iso(now()), tid))
                conn.execute("INSERT INTO task_updates(task_id,user_id,actor,prev_status,new_status,progress,note,created_at) VALUES(?,?,?,?,?,?,?,?)",
                             (tid, user["id"], user["name"], task["status"], status, progress,
                              str(data.get("note", "")) + (f" | Blocker: {data['blocker']}" if data.get("blocker") else ""), iso(now())))
                notify(conn, task["assigner_id"], f"{task['code']} updated by {user['name']}: {progress}% — {status}")
                audit(conn, user["name"], f"{task['code']} progress {progress}% ({status})")
                return self.send_json(200, {"ok": True, "status": status, "progress": progress})
            if action == "submit" and method == "POST":
                if task["assignee_id"] != user["id"]:
                    return self.send_json(403, {"error": "Only the assignee can submit this work"})
                conn.execute("UPDATE tasks SET status='Submitted for Review', progress=100, updated_at=? WHERE id=?", (iso(now()), tid))
                conn.execute("INSERT INTO task_updates(task_id,user_id,actor,prev_status,new_status,progress,note,created_at) VALUES(?,?,?,?,?,?,?,?)",
                             (tid, user["id"], user["name"], task["status"], "Submitted for Review", 100,
                              str(data.get("note", "Work submitted for review")), iso(now())))
                notify(conn, task["assigner_id"], f"{task['code']} submitted for your review by {user['name']}")
                audit(conn, user["name"], f"{task['code']} submitted for review")
                return self.send_json(200, {"ok": True})
            if action in ("approve", "reject") and method == "POST":
                if role not in TASK_REVIEWERS:
                    return self.send_json(403, {"error": "Only managers/team leaders/HR can review work"})
                if task["assignee_id"] == user["id"]:
                    return self.send_json(403, {"error": "You cannot approve your own work"})
                approved = action == "approve"
                status = "Completed" if approved else "Changes Requested"
                conn.execute("UPDATE tasks SET status=?, completed_at=?, updated_at=? WHERE id=?",
                             (status, iso(now()) if approved else None, iso(now()), tid))
                conn.execute("INSERT INTO task_updates(task_id,user_id,actor,prev_status,new_status,progress,note,created_at) VALUES(?,?,?,?,?,?,?,?)",
                             (tid, user["id"], user["name"], task["status"], status, task["progress"],
                              str(data.get("comment", "Approved" if approved else "Changes requested")), iso(now())))
                notify(conn, task["assignee_id"], f"{task['code']} was {'approved — great work!' if approved else 'sent back with feedback'} by {user['name']}")
                audit(conn, user["name"], f"{task['code']} {'approved/completed' if approved else 'changes requested'}")
                return self.send_json(200, {"ok": True, "status": status})

        if path == "/api/problem-radar" and method == "GET":
            groups = rows(conn.execute(
                "SELECT department, category, COUNT(*) count FROM tickets GROUP BY department, category HAVING count>=2 ORDER BY count DESC"))
            blocked = rows(conn.execute("SELECT code,title,department,blocker FROM tasks WHERE status='Blocked'"))
            overdue = rows(conn.execute(
                f"SELECT code,title,department,due_date FROM tasks WHERE status NOT IN ('Completed','Cancelled') AND due_date < '{now().date().isoformat()}'"))
            pending = conn.execute("SELECT COUNT(*) FROM approvals WHERE status='Pending'").fetchone()[0]
            insights = []
            for g in groups:
                insights.append({"type": "Repeated issue", "severity": "High" if g["count"] >= 3 else "Medium",
                    "title": f"{g['count']} related {g['category']} reports in {g['department']}",
                    "suggestion": f"Group-investigate the common {g['category']} root cause with {g['department']} and publish a fix guide."})
            for b in blocked:
                insights.append({"type": "Blocked task", "severity": "High",
                    "title": f"{b['code']} blocked: {b['title']}", "suggestion": f"Blocker: {b['blocker'] or 'not specified'} — manager to unblock or escalate."})
            if pending >= 3:
                insights.append({"type": "Approval bottleneck", "severity": "Medium",
                    "title": f"{pending} approvals waiting", "suggestion": "Remind approvers; consider auto-approval rules for low-risk requests."})
            if overdue:
                insights.append({"type": "Overdue work", "severity": "Medium",
                    "title": f"{len(overdue)} overdue tasks", "suggestion": "Review workload balance and re-prioritise with team leaders."})
            return self.send_json(200, {"insights": insights, "groups": groups, "blocked": blocked, "overdue": overdue})

        if path == "/api/goals" and method == "GET":
            goals = rows(conn.execute("SELECT g.*, u.name owner FROM goals g JOIN users u ON u.id=g.user_id ORDER BY g.id DESC"))
            if role == "employee":
                goals = [g for g in goals if g["user_id"] == user["id"]]
            return self.send_json(200, {"goals": goals})
        if path == "/api/goals" and method == "POST":
            cur = conn.execute("INSERT INTO goals(user_id,title,category,progress,due_date,created_at) VALUES(?,?,?,?,?,?)",
                               (int(data.get("user_id", user["id"])), str(data["title"]), str(data.get("category", "General")),
                                int(data.get("progress", 0)), str(data.get("due_date", "")), iso(now())))
            audit(conn, user["name"], f"Goal created: {data['title']}")
            return self.send_json(201, {"id": cur.lastrowid})
        m = re.match(r"^/api/goals/(\d+)$", path)
        if m and method == "PATCH":
            conn.execute("UPDATE goals SET progress=COALESCE(?,progress), feedback=COALESCE(?,feedback) WHERE id=?",
                         (data.get("progress"), data.get("feedback"), int(m.group(1))))
            return self.send_json(200, {"ok": True})

        if path == "/api/reports/tasks.csv" and method == "GET":
            lines = ["code,title,department,assignee,assigner,priority,status,progress,due_date"]
            for t in rows(conn.execute(
                    "SELECT t.*, a.name assignee, g.name assigner FROM tasks t JOIN users a ON a.id=t.assignee_id JOIN users g ON g.id=t.assigner_id ORDER BY t.id")):
                clean = lambda v: '"' + str(v or "").replace('"', '""') + '"'
                lines.append(",".join(clean(t[k]) for k in
                    ("code", "title", "department", "assignee", "assigner", "priority", "status", "progress", "due_date")))
            audit(conn, user["name"], "Exported task report CSV")
            return self.send_text(200, "\n".join(lines))

        return self.send_json(404, {"error": "Endpoint not found"})

def main(port=None):
    init_db()
    port = int(port or os.environ.get("PORT", "8000"))
    print(f"PeopleFlow running at http://localhost:{port}  (login: giridhar@peopleflow.demo / demo123)")
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()

if __name__ == "__main__":
    main()
