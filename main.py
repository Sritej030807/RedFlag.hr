from fastapi import FastAPI

app = FastAPI(title="RedFlag.hr API")

@app.get("/")
def home():
    return {
        "app": "RedFlag.hr",
        "message": "Your Python server is alive!"
    }

@app.get("/api/health")
def health_check():
    return {"status": "ok", "app": "RedFlag.hr"}