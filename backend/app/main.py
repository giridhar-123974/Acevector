"""PeopleFlow FastAPI entry point (Phase 1).

Run after: pip install -r backend/requirements.txt
Then:      uvicorn app.main:app --reload   (from backend/)
Auth, database models and the remaining routers land in Phase 1;
only endpoints that actually work are exposed here.
"""
from fastapi import FastAPI
from pydantic import BaseModel, Field
from app.classifier import classify

app = FastAPI(title="PeopleFlow API", version="0.1.0")

class ClassifyRequest(BaseModel):
    message: str = Field(min_length=1, max_length=2000)

@app.get("/health")
def health():
    return {"status": "ok", "service": "peopleflow-api"}

@app.post("/api/v1/requests/classify")
def classify_request(payload: ClassifyRequest):
    return classify(payload.message)
