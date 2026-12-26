from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from analyzer import analyze_offer

app = FastAPI(title="RedFlag.hr API", version="0.3.0")

app.mount("/static", StaticFiles(directory="static"), name="static")
class OfferRequest(BaseModel):
    text: str
    sender_email: str = ""

@app.get("/")
def home():
    return FileResponse("static/index.html")

@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "RedFlag.hr"}

@app.post("/api/analyze")
def analyze(payload: OfferRequest):
    if not payload.text.strip():
        raise HTTPException(
            status_code=400,
            detail="Please paste an offer message to analyze.",
        )
    return analyze_offer(payload.text, payload.sender_email)