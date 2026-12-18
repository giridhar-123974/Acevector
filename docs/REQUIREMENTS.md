# PeopleFlow requirements (summary of master prompt)
Vision: one request, correct department, automated workflow, complete resolution.
Orchestration layer over existing tools (e.g. Keka), not a replacement HRMS.

Roles: Employee, HR Administrator, HR Manager, Department Manager, IT Support,
Admin Staff, Finance/Payroll Staff, Super Administrator. Backend enforces
permissions; frontend hiding is never the security boundary.

Modules: 1 Auth + employee management. 2 Smart natural-language requests with
structured AI classification validated by business rules + deterministic
fallback. 3 Ticket management. 4 Policy/SOP knowledge base with RAG, sources,
no invented policies. 5 Approval workflow engine; AI never approves sensitive
requests. 6 Onboarding automation. 7 Leave management with configurable rules.
8 Payroll support + documents, read-only, synthetic data in dev. 9 DSAR with
identity verification, human review, secure delivery, configurable deadlines.
10 Notifications. 11 Analytics computed from real records only. 12 Integrations
with mock adapters until real credentials are tested.

Stack: Next.js/TypeScript/Tailwind/shadcn/ui; FastAPI/Pydantic/SQLAlchemy/
Alembic; PostgreSQL + pgvector; LLM behind a provider abstraction with
structured JSON output; JWT/session auth, hashed passwords, audit logs.
