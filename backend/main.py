from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from routers import auth, patients, medicines, prescriptions, verification, records, alerts, dashboard

app = FastAPI(
    title="MediGuard API",
    description="Intelligent Medication Safety & Verification System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router)
app.include_router(patients.router)
app.include_router(medicines.router)
app.include_router(prescriptions.router)
app.include_router(verification.router)
app.include_router(records.router)
app.include_router(alerts.router)
app.include_router(dashboard.router)


@app.get("/", tags=["Health"])
def health_check():
    return {"status": "online", "service": "MediGuard API", "version": "1.0.0"}
