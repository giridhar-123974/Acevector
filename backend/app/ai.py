"""AI layer: LLM provider abstraction + deterministic fallback + policy RAG.

Set LLM_API_KEY, LLM_BASE_URL (OpenAI-compatible, e.g. https://api.openai.com/v1
or a Gemini OpenAI-compatible endpoint) and LLM_MODEL to enable live LLM
classification and grounded answers. Without them, the deterministic
classifier and extractive RAG run locally — the app works either way, and
every result is labelled with its source. AI output is only a recommendation;
backend rules validate it before anything is created.
"""
import json, math, os, re, urllib.request
from collections import Counter
from .classifier import classify as fallback_classify

DEPARTMENTS = ["HR", "IT", "Admin", "Finance", "Payroll", "Learning and Development"]

def _llm_chat(system: str, user: str):
    key, base, model = os.environ.get("LLM_API_KEY"), os.environ.get("LLM_BASE_URL"), os.environ.get("LLM_MODEL")
    if not (key and base and model):
        return None
    req = urllib.request.Request(
        base.rstrip("/") + "/chat/completions",
        data=json.dumps({"model": model, "temperature": 0, "messages": [
            {"role": "system", "content": system}, {"role": "user", "content": user}]}).encode(),
        headers={"Content-Type": "application/json", "Authorization": f"Bearer {key}"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read())["choices"][0]["message"]["content"]

def classify(message: str) -> dict:
    try:
        raw = _llm_chat(
            "Classify the employee request. Reply with ONLY JSON: "
            '{"department": one of ' + str(DEPARTMENTS) + ', "category": str, '
            '"priority": "Low|Normal|High", "requires_approval": bool, '
            '"human_review": bool, "confidence": 0-1, "reason": str}. '
            "Sensitive topics (payroll, bank details, grievance, personal data) need human_review=true.",
            message)
        if raw:
            data = json.loads(re.search(r"\{.*\}", raw, re.S).group(0))
            if data.get("department") in DEPARTMENTS:
                data["confidence"] = max(0.0, min(1.0, float(data.get("confidence", 0.7))))
                data["source"] = "llm"
                return data
    except Exception:
        pass  # fall through to deterministic classifier
    result = fallback_classify(message)
    result["source"] = "fallback"
    return result

STOP = set("the a an is are do does i my me to of for in on and or how many much when what can".split())
def _tokens(text):
    return [t for t in re.findall(r"[a-z]+", text.lower()) if t not in STOP and len(t) > 2]

def retrieve(question: str, policies: list, top_k: int = 2):
    """TF-IDF cosine retrieval over approved policies (local vector search)."""
    docs = [_tokens(p["title"] + " " + p["body"]) for p in policies]
    df = Counter(t for doc in docs for t in set(doc))
    n = max(len(docs), 1)
    def vec(tokens):
        tf = Counter(tokens)
        return {t: (1 + math.log(c)) * math.log(1 + n / (1 + df.get(t, 0))) for t, c in tf.items()}
    qv = vec(_tokens(question))
    scored = []
    for policy, doc in zip(policies, docs):
        dv = vec(doc)
        dot = sum(qv.get(t, 0) * w for t, w in dv.items())
        norm = math.sqrt(sum(v * v for v in qv.values())) * math.sqrt(sum(v * v for v in dv.values())) or 1
        scored.append((dot / norm, policy))
    return sorted(scored, key=lambda x: -x[0])[:top_k]

def answer_policy(question: str, policies: list) -> dict:
    hits = retrieve(question, policies)
    if not hits or hits[0][0] < 0.08:
        return {"answer": "I could not find this in the approved company policies. Please contact HR or create a request and the right team will help.",
                "source": None, "confidence": round(hits[0][0], 3) if hits else 0, "ai_source": "rag"}
    score, policy = hits[0]
    try:
        llm = _llm_chat("Answer ONLY from the policy text provided. If it does not answer, say so. Be brief.",
                        f"Policy: {policy['title']} v{policy['version']}\n{policy['body']}\n\nQuestion: {question}")
        if llm:
            return {"answer": llm.strip(), "source": f"{policy['title']} v{policy['version']}",
                    "confidence": round(score, 3), "ai_source": "llm+rag"}
    except Exception:
        pass
    sentences = re.split(r"(?<=[.])\s+", policy["body"])
    q = set(_tokens(question))
    best = max(sentences, key=lambda s: len(q & set(_tokens(s))))
    return {"answer": best.strip(), "source": f"{policy['title']} v{policy['version']}",
            "confidence": round(score, 3), "ai_source": "rag"}
