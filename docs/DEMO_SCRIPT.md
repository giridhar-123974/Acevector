# Demo script (about 3 minutes)
1. IT request: "I need a new laptop" -> IT classification, confidence, ticket,
   SLA, manager approval, notification. Say: one request, correct department.
2. Policy: "How many annual leaves can I take?" -> grounded answer + source
   document. Say: no invented policies; unknown means ask HR / create request.
3. Onboarding: HR adds a joiner -> HR/IT/Admin/L&D tasks auto-created with
   owners and deadlines, progress visible.
4. Approval: reimbursement request -> correct approver, approve/reject with
   comment, employee notified, audit log entry.
5. DSAR: personal-data request -> identity verification, data owners, human
   review, secure fulfilment status, audit trail.
Close: prototype today proves the workflows; production path is auth + real
database + RAG + integrations in phases (docs/PHASES.md). Do not claim the
full production system is already built.
