"""SQLite database (zero-install default). Schema mirrors database/schema.sql;
production swaps the connection for PostgreSQL + pgvector via DATABASE_URL."""
import os, pathlib, sqlite3
from datetime import datetime, timedelta, timezone
from .security import hash_password

ROOT = pathlib.Path(__file__).resolve().parents[2]
DB_PATH = os.environ.get("PEOPLEFLOW_DB", str(ROOT / "peopleflow.db"))

def now():
    return datetime.now(timezone.utc)

def iso(dt):
    return dt.astimezone(timezone.utc).isoformat()

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

SCHEMA = """
CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, email TEXT UNIQUE NOT NULL,
  password_hash TEXT NOT NULL, name TEXT NOT NULL, role TEXT NOT NULL,
  employee_code TEXT UNIQUE NOT NULL, department TEXT NOT NULL, manager TEXT,
  designation TEXT, status TEXT NOT NULL DEFAULT 'Active');
CREATE TABLE IF NOT EXISTS tickets(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL,
  requester_id INTEGER NOT NULL REFERENCES users(id), department TEXT NOT NULL,
  category TEXT NOT NULL, title TEXT NOT NULL, priority TEXT NOT NULL DEFAULT 'Normal',
  status TEXT NOT NULL DEFAULT 'Submitted', confidence REAL, ai_source TEXT,
  human_review INTEGER NOT NULL DEFAULT 0, assignee TEXT, due_at TEXT,
  created_at TEXT NOT NULL, resolved_at TEXT);
CREATE TABLE IF NOT EXISTS ticket_comments(id INTEGER PRIMARY KEY,
  ticket_id INTEGER NOT NULL REFERENCES tickets(id), author TEXT NOT NULL,
  body TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS approvals(id INTEGER PRIMARY KEY,
  ticket_id INTEGER NOT NULL REFERENCES tickets(id), approver_id INTEGER NOT NULL,
  status TEXT NOT NULL DEFAULT 'Pending', comment TEXT, created_at TEXT NOT NULL, decided_at TEXT);
CREATE TABLE IF NOT EXISTS policies(id INTEGER PRIMARY KEY, title TEXT NOT NULL,
  category TEXT NOT NULL, version TEXT NOT NULL DEFAULT '1.0', status TEXT NOT NULL DEFAULT 'approved',
  body TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS onboarding(id INTEGER PRIMARY KEY, name TEXT NOT NULL,
  department TEXT NOT NULL, joining_date TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS onboarding_tasks(id INTEGER PRIMARY KEY,
  onboarding_id INTEGER NOT NULL REFERENCES onboarding(id), label TEXT NOT NULL,
  owner_department TEXT NOT NULL, owner TEXT NOT NULL, due_date TEXT, done INTEGER NOT NULL DEFAULT 0);
CREATE TABLE IF NOT EXISTS leave_balances(user_id INTEGER NOT NULL, leave_type TEXT NOT NULL,
  balance REAL NOT NULL, PRIMARY KEY(user_id, leave_type));
CREATE TABLE IF NOT EXISTS dsars(id INTEGER PRIMARY KEY, reference TEXT UNIQUE NOT NULL,
  requester_id INTEGER NOT NULL, type TEXT NOT NULL, detail TEXT,
  identity_status TEXT NOT NULL DEFAULT 'Verification Pending',
  status TEXT NOT NULL DEFAULT 'Human Review Required', due_at TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS notifications(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
  text TEXT NOT NULL, is_read INTEGER NOT NULL DEFAULT 0, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS audit_logs(id INTEGER PRIMARY KEY, actor TEXT NOT NULL,
  action TEXT NOT NULL, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS feedback(id INTEGER PRIMARY KEY, ticket_id INTEGER NOT NULL,
  user_id INTEGER NOT NULL, rating INTEGER NOT NULL, comment TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS rules(key TEXT PRIMARY KEY, label TEXT NOT NULL, enabled INTEGER NOT NULL DEFAULT 1);
CREATE TABLE IF NOT EXISTS tasks(id INTEGER PRIMARY KEY, code TEXT UNIQUE NOT NULL,
  title TEXT NOT NULL, description TEXT, department TEXT NOT NULL,
  assignee_id INTEGER NOT NULL REFERENCES users(id), assigner_id INTEGER NOT NULL REFERENCES users(id),
  priority TEXT NOT NULL DEFAULT 'Medium', status TEXT NOT NULL DEFAULT 'Not Started',
  progress INTEGER NOT NULL DEFAULT 0, due_date TEXT, estimated_effort TEXT,
  approval_required INTEGER NOT NULL DEFAULT 1, blocker TEXT,
  created_at TEXT NOT NULL, updated_at TEXT NOT NULL, completed_at TEXT);
CREATE TABLE IF NOT EXISTS task_updates(id INTEGER PRIMARY KEY,
  task_id INTEGER NOT NULL REFERENCES tasks(id), user_id INTEGER NOT NULL, actor TEXT NOT NULL,
  prev_status TEXT, new_status TEXT, progress INTEGER, note TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS goals(id INTEGER PRIMARY KEY, user_id INTEGER NOT NULL,
  title TEXT NOT NULL, category TEXT, progress INTEGER NOT NULL DEFAULT 0,
  due_date TEXT, feedback TEXT, created_at TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS integrations(name TEXT PRIMARY KEY, description TEXT NOT NULL,
  status TEXT NOT NULL DEFAULT 'Mock adapter — not connected', last_tested TEXT);
"""

USERS = [
    ("giridhar@peopleflow.demo", "Giridhar Naik", "employee", "EMP-1042", "Engineering", "Rahul Mehta", "Software Developer"),
    ("kavita@peopleflow.demo", "Kavita Rao", "hr_admin", "EMP-0215", "HR", "Priya Sharma", "HR Administrator"),
    ("priya@peopleflow.demo", "Priya Sharma", "hr_manager", "EMP-0210", "HR", None, "HR Manager"),
    ("rahul@peopleflow.demo", "Rahul Mehta", "manager", "EMP-0087", "Engineering", None, "Department Manager"),
    ("amit@peopleflow.demo", "Amit Verma", "it", "EMP-0331", "IT", "Sana Khan", "IT Support"),
    ("rohan@peopleflow.demo", "Rohan Das", "admin_staff", "EMP-0512", "Admin", "Sana Khan", "Admin Staff"),
    ("neha@peopleflow.demo", "Neha Gupta", "finance", "EMP-0455", "Finance", "Vikram Rao", "Finance / Payroll"),
    ("admin@peopleflow.demo", "System Admin", "super_admin", "EMP-0001", "IT", None, "Super Administrator"),
    ("arjun@peopleflow.demo", "Arjun Patil", "team_leader", "EMP-0610", "Engineering", "Rahul Mehta", "Team Leader"),
    ("sara@peopleflow.demo", "Sara Thomas", "ld_staff", "EMP-0715", "Learning and Development", "Priya Sharma", "L&D Staff"),
    ("vikram@peopleflow.demo", "Vikram Rao", "senior_mgmt", "EMP-0010", "Operations", None, "Senior Management"),
]
POLICIES = [
    ("Leave Policy", "HR", "3.2", "Employees receive 18 annual leave days and 12 sick leave days per calendar year. Annual leave should be applied at least 3 working days in advance and requires manager approval. Unused annual leave up to 5 days can be carried forward."),
    ("Payroll Schedule and Payslip SOP", "Finance", "1.4", "Salary is credited on the last working day of every month. Payslips are available within 2 working days of salary credit. Payroll queries are handled by Finance and are never visible to other employees."),
    ("Work From Home Policy", "HR", "2.0", "Employees may work from home up to 2 days per week with manager approval. Requests must be submitted one day in advance. Employees must be reachable during core hours, 10 AM to 4 PM."),
    ("Reimbursement Policy", "Finance", "1.8", "Business travel and approved expenses are reimbursed within 7 working days of manager approval. Claims must be submitted within 30 days with receipts attached."),
    ("IT Access and Equipment SOP", "IT", "2.1", "New laptops are issued by IT within 2 working days of manager approval. Software access requires manager approval and is provisioned within 1 working day. Account lockouts are resolved by IT Support within 4 working hours."),
    ("Code of Conduct", "HR", "1.0", "Employees must treat colleagues with respect. Harassment or discrimination must be reported through the confidential grievance channel and is reviewed only by authorized HR reviewers."),
]
RULES = [
    ("hardware_approval", "Hardware requests require manager approval"),
    ("software_approval", "Software access requires manager approval"),
    ("leave_validation", "Leave validated against balance"),
    ("duplicate_check", "Duplicate detection before ticket creation"),
    ("human_review", "Human review for low-confidence and sensitive requests"),
]
INTEGRATIONS = [
    ("Keka HRMS", "Employee records, leave and attendance stay in Keka; PeopleFlow orchestrates on top."),
    ("Google Workspace / Sheets", "Onboarding trackers and policy documents via Sheets / Drive APIs."),
    ("Email Notifications", "Approval and status emails via SMTP when SMTP_* env vars are set."),
    ("Webhook", "Ticket events POSTed to WEBHOOK_URL when configured (Slack/Teams/custom)."),
    ("Learning Management System", "Training enrolment and completion tracking."),
]

def audit(conn, actor, action):
    conn.execute("INSERT INTO audit_logs(actor,action,created_at) VALUES(?,?,?)", (actor, action, iso(now())))

def notify(conn, user_id, text):
    conn.execute("INSERT INTO notifications(user_id,text,created_at) VALUES(?,?,?)", (user_id, text, iso(now())))

def init_db():
    conn = connect()
    conn.executescript(SCHEMA)
    if conn.execute("SELECT COUNT(*) c FROM users").fetchone()["c"] == 0:
        pw = hash_password("demo123")
        for email, name, role, code, dept, mgr, title in USERS:
            cur = conn.execute(
                "INSERT INTO users(email,password_hash,name,role,employee_code,department,manager,designation) VALUES(?,?,?,?,?,?,?,?)",
                (email, pw, name, role, code, dept, mgr, title))
            conn.execute("INSERT INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "annual", 13))
            conn.execute("INSERT INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "sick", 9))
        for title, cat, ver, body in POLICIES:
            conn.execute("INSERT INTO policies(title,category,version,body,created_at) VALUES(?,?,?,?,?)",
                         (title, cat, ver, body, iso(now())))
        for key, label in RULES:
            conn.execute("INSERT INTO rules VALUES(?,?,1)", (key, label))
        for name, desc in INTEGRATIONS:
            conn.execute("INSERT INTO integrations(name,description) VALUES(?,?)", (name, desc))
        t = now()
        seed_tickets = [
            (1, "IT", "Network / VPN", "VPN keeps disconnecting when I work from home", "Normal", "In Progress", 0.92, "Amit Verma (IT)", -5),
            (1, "Finance", "Reimbursement", "Travel reimbursement for the client visit to Delhi", "Normal", "Resolved", 0.93, "Neha Gupta (Finance)", -72),
            (5, "Admin", "Office Facilities", "Office chair at my desk is broken, please replace it", "Normal", "Submitted", 0.90, "Rohan Das (Admin)", -80),
        ]
        for uid, dept, cat, title, pri, status, conf, assignee, hours in seed_tickets:
            created = t + timedelta(hours=hours)
            sla = {"High": 4, "Normal": 24, "Low": 72}[pri]
            cur = conn.execute(
                "INSERT INTO tickets(code,requester_id,department,category,title,priority,status,confidence,ai_source,assignee,due_at,created_at,resolved_at) VALUES('TMP',?,?,?,?,?,?,?,?,?,?,?,?)",
                (uid, dept, cat, title, pri, status, conf, "fallback", assignee,
                 iso(created + timedelta(hours=sla)), iso(created),
                 iso(created + timedelta(hours=20)) if status == "Resolved" else None))
            conn.execute("UPDATE tickets SET code=? WHERE id=?", (f"PF-{100 + cur.lastrowid}", cur.lastrowid))
        audit(conn, "System", "PeopleFlow database seeded with synthetic demo data")
    pw = hash_password("demo123")
    for email, name, role, code, dept, mgr, title in USERS:
        cur = conn.execute(
            "INSERT OR IGNORE INTO users(email,password_hash,name,role,employee_code,department,manager,designation) VALUES(?,?,?,?,?,?,?,?)",
            (email, pw, name, role, code, dept, mgr, title))
        if cur.lastrowid:
            conn.execute("INSERT OR IGNORE INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "annual", 13))
            conn.execute("INSERT OR IGNORE INTO leave_balances VALUES(?,?,?)", (cur.lastrowid, "sick", 9))
    if conn.execute("SELECT COUNT(*) c FROM tasks").fetchone()["c"] == 0:
        t = now()
        uid = lambda email: conn.execute("SELECT id FROM users WHERE email=?", (email,)).fetchone()["id"]
        sample = [
            ("Build PeopleFlow AI request classifier", "Structured JSON classification with rule-based fallback and human review for sensitive requests.",
             "Engineering", "giridhar@peopleflow.demo", "rahul@peopleflow.demo", "High", "In Progress", 60, 3),
            ("Prepare onboarding SOP document", "Document HR, IT, Admin and L&D onboarding steps with owners and deadlines.",
             "HR", "kavita@peopleflow.demo", "priya@peopleflow.demo", "Medium", "Not Started", 0, 7),
            ("Resolve VPN access issues", "Investigate repeated VPN disconnect reports and publish a fix guide.",
             "IT", "amit@peopleflow.demo", "rahul@peopleflow.demo", "Critical", "Blocked", 40, 1),
            ("Q1 payroll audit checklist", "Verify payroll inputs, deductions and approval trail before salary credit.",
             "Finance", "neha@peopleflow.demo", "priya@peopleflow.demo", "High", "Submitted for Review", 100, 2),
        ]
        for title, desc, dept, assignee, assigner, pri, status, prog, due_days in sample:
            cur = conn.execute(
                "INSERT INTO tasks(code,title,description,department,assignee_id,assigner_id,priority,status,progress,due_date,blocker,created_at,updated_at) VALUES('TMP',?,?,?,?,?,?,?,?,?,?,?,?)",
                (title, desc, dept, uid(assignee), uid(assigner), pri, status, prog,
                 (t + timedelta(days=due_days)).date().isoformat(),
                 "Waiting for network team logs" if status == "Blocked" else None, iso(t), iso(t)))
            conn.execute("UPDATE tasks SET code=? WHERE id=?", (f"TSK-{100 + cur.lastrowid}", cur.lastrowid))
            conn.execute("INSERT INTO task_updates(task_id,user_id,actor,prev_status,new_status,progress,note,created_at) VALUES(?,?,?,?,?,?,?,?)",
                         (cur.lastrowid, uid(assigner), "System", None, status, prog, "Task created and assigned", iso(t)))
        for email, title, cat, prog in [
                ("giridhar@peopleflow.demo", "Ship PeopleFlow AI MVP", "Feature delivery", 65),
                ("giridhar@peopleflow.demo", "Code quality and test coverage", "Reliability", 50),
                ("amit@peopleflow.demo", "SLA adherence for IT requests", "SLA adherence", 80)]:
            conn.execute("INSERT INTO goals(user_id,title,category,progress,due_date,created_at) VALUES(?,?,?,?,?,?)",
                         (uid(email), title, cat, prog, (t + timedelta(days=30)).date().isoformat(), iso(t)))
    conn.commit()
    conn.close()
