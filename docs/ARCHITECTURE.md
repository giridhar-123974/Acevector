# Architecture
Employee message -> API -> classifier (LLM structured JSON, or deterministic
fallback in `backend/app/ai/classifier.py`) -> business-rule validation
(department, priority, approval, permissions) -> ticket + approval + audit log
in one transaction -> notifications -> department queue -> resolution ->
employee feedback. Policy questions go through RAG over approved documents
only, answer with source, or say unavailable and offer to create a request.
Low-confidence or sensitive items (grievances, bank details, DSAR) always go
to human review. Integrations are adapters with retry + idempotency; mock
adapters are labelled as mock until real credentials pass tests.
