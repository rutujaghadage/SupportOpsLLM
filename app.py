from collections import defaultdict, deque

from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel, Field
from dotenv import load_dotenv
import os, time

app = FastAPI(title="SupportOps")
load_dotenv()
API_KEY = os.getenv("SUPPORTOPS_API_KEY")
RATE_LIMIT = 3
RATE_LIMIT_WINDOW = 60
request_times = defaultdict(deque)

def require_api_key(x_api_key: str = Header(default="")):
    if x_api_key != API_KEY:
        raise HTTPException(status_code=401, detail="Unauthorized")
    return True


def rate_limit(x_api_key:str = Depends(require_api_key)):
    now = time.time()
    times = request_times[x_api_key]

    while times and times[0] < now - RATE_LIMIT_WINDOW:
        times.popleft()
    if len(times) > RATE_LIMIT:
        raise HTTPException(status_code=429, detail="Rate limit exceeded", headers={"Retry-After": str(RATE_LIMIT_WINDOW - (now - times[0]))})
    times.append(now)
    return x_api_key



class ClassifyRequest(BaseModel):
    ticket_text: str = Field(min_length=1)

class ClassifyResponse(BaseModel):
    category: str
    severity: str
    confidence: float
    summary: str

@app.get("/health")
def health():
    return {"status": "ok"}

@app.post("/classify", response_model=ClassifyResponse, dependencies=[Depends(rate_limit)])
def classify(req: ClassifyRequest):
    # call your existing classifier logic here, do not call OpenAI directly in app.py

    from classifier import classify as classify_ticket
    result = classify_ticket(req.ticket_text)
    return result
