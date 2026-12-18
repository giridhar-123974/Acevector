# Build phases (each phase: implement, test, fix, verify, then continue)
- Phase 0 (done): working offline prototype, classifier + tests, demo API,
  schema draft, this folder.
- Phase 1: FastAPI + PostgreSQL + Alembic, auth (hashed passwords, JWT),
  roles/permissions, employees/departments, smart requests + tickets end to
  end, audit logs. Next.js shell with login + employee home + my requests.
  Acceptance: unauthorized user cannot read another employee's ticket (tested).
- Phase 2: approval workflow engine, SLA/escalation, notifications, rules
  engine (routing/approval/leave/priority/escalation), duplicate detection.
- Phase 3: policy upload, text extraction, embeddings, pgvector RAG with
  sources and versioning; 50+ classification test cases with measured accuracy.
- Phase 4: onboarding, leave, payroll support/documents, DSAR workflows.
- Phase 5: integration adapters (Sheets/email first; Keka only with authorized
  API access), analytics from real records, hardening, README + demo accounts.
