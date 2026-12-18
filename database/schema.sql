-- PeopleFlow PostgreSQL schema (Phase 1 draft, not yet applied by migrations).
-- Passwords are stored hashed only. Salary data is synthetic in development.
CREATE EXTENSION IF NOT EXISTS vector;

CREATE TABLE departments (id SERIAL PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE roles (id SERIAL PRIMARY KEY, name TEXT UNIQUE NOT NULL);
CREATE TABLE users (
  id SERIAL PRIMARY KEY, email TEXT UNIQUE NOT NULL, password_hash TEXT NOT NULL,
  role_id INT NOT NULL REFERENCES roles(id), is_active BOOLEAN NOT NULL DEFAULT TRUE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE employees (
  id SERIAL PRIMARY KEY, user_id INT UNIQUE REFERENCES users(id),
  employee_code TEXT UNIQUE NOT NULL, name TEXT NOT NULL,
  department_id INT REFERENCES departments(id), designation TEXT,
  manager_id INT REFERENCES employees(id), joining_date DATE,
  status TEXT NOT NULL DEFAULT 'active');
CREATE TABLE tickets (
  id SERIAL PRIMARY KEY, ticket_code TEXT UNIQUE NOT NULL,
  employee_id INT NOT NULL REFERENCES employees(id),
  department_id INT NOT NULL REFERENCES departments(id),
  category TEXT NOT NULL, title TEXT NOT NULL, description TEXT NOT NULL,
  priority TEXT NOT NULL DEFAULT 'Normal',
  status TEXT NOT NULL DEFAULT 'Submitted',
  ai_confidence NUMERIC(4,3), human_review BOOLEAN NOT NULL DEFAULT FALSE,
  assigned_to INT REFERENCES employees(id), due_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now(), updated_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE ticket_comments (
  id SERIAL PRIMARY KEY, ticket_id INT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
  author_id INT NOT NULL REFERENCES employees(id), body TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE approvals (
  id SERIAL PRIMARY KEY, ticket_id INT NOT NULL REFERENCES tickets(id) ON DELETE CASCADE,
  approver_id INT NOT NULL REFERENCES employees(id),
  status TEXT NOT NULL DEFAULT 'Pending', comment TEXT, decided_at TIMESTAMPTZ);
CREATE TABLE policies (
  id SERIAL PRIMARY KEY, title TEXT NOT NULL, category TEXT, version INT NOT NULL DEFAULT 1,
  status TEXT NOT NULL DEFAULT 'draft', body TEXT NOT NULL,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE onboarding_records (
  id SERIAL PRIMARY KEY, employee_id INT NOT NULL REFERENCES employees(id),
  status TEXT NOT NULL DEFAULT 'in_progress', created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE onboarding_tasks (
  id SERIAL PRIMARY KEY, record_id INT NOT NULL REFERENCES onboarding_records(id) ON DELETE CASCADE,
  title TEXT NOT NULL, owner_department TEXT NOT NULL, due_date DATE,
  status TEXT NOT NULL DEFAULT 'pending');
CREATE TABLE leave_balances (
  employee_id INT NOT NULL REFERENCES employees(id), leave_type TEXT NOT NULL,
  balance NUMERIC(5,1) NOT NULL DEFAULT 0, PRIMARY KEY (employee_id, leave_type));
CREATE TABLE dsar_requests (
  id SERIAL PRIMARY KEY, reference TEXT UNIQUE NOT NULL,
  requester_email TEXT NOT NULL, category TEXT NOT NULL,
  identity_verified BOOLEAN NOT NULL DEFAULT FALSE,
  status TEXT NOT NULL DEFAULT 'Submitted', due_at TIMESTAMPTZ,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE notifications (
  id SERIAL PRIMARY KEY, user_id INT NOT NULL REFERENCES users(id),
  title TEXT NOT NULL, body TEXT, is_read BOOLEAN NOT NULL DEFAULT FALSE,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE TABLE audit_logs (
  id SERIAL PRIMARY KEY, actor_id INT REFERENCES users(id), action TEXT NOT NULL,
  entity TEXT NOT NULL, entity_id TEXT, detail JSONB,
  created_at TIMESTAMPTZ NOT NULL DEFAULT now());
CREATE INDEX idx_tickets_status ON tickets(status);
CREATE INDEX idx_tickets_department ON tickets(department_id);
CREATE INDEX idx_audit_entity ON audit_logs(entity, entity_id);
