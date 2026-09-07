import os
import sys
sys.path.insert(0, "backend")

for line in open("backend/.env", encoding="utf-8"):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k, v)

from fastapi.testclient import TestClient
from main import app

client = TestClient(app)

print("== GET / ==")
r = client.get("/")
print(r.status_code, r.json())

print("\n== POST /auth/login (nurse) ==")
r = client.post("/auth/login", json={"email": "priya@mediguard.test", "password": "MediGuard@123"})
print(r.status_code, (r.json().get("access_token", "")[:20] + "...") if r.status_code == 200 else r.text)

print("\n== GET /patients/P001 ==")
r = client.get("/patients/P001")
print(r.status_code, r.json())

print("\n== GET /medicines/MED-2291 ==")
r = client.get("/medicines/MED-2291")
print(r.status_code, r.json())

print("\n== GET /prescriptions/patient/<P001 id> ==")
pid = client.get("/patients/P001").json()["id"]
r = client.get(f"/prescriptions/patient/{pid}")
print(r.status_code, r.json())

print("\n== POST /verify-medication (S1 PASS) ==")
r = client.post("/verify-medication", json={
    "patient_code": "P001", "medicine_code": "MED-2291",
    "administered_by": "00000000-0000-0000-0000-000000000002", "dose_given": "500mg"})
print(r.status_code, r.json()["status"], r.json()["risk_level"])
print("\n== POST /verify-medication (S2 WRONG_MED) ==")
r = client.post("/verify-medication", json={
    "patient_code": "P001", "medicine_code": "MED-9002",
    "administered_by": "00000000-0000-0000-0000-000000000002", "dose_given": "250mg"})
print(r.status_code, r.json()["status"], r.json()["risk_level"])

print("\n== GET /records ==")
r = client.get("/records")
print(r.status_code, len(r.json()), "records")

print("\n== GET /alerts ==")
r = client.get("/alerts")
print(r.status_code, len(r.json()), "alerts")

print("\n== GET /dashboard/summary ==")
r = client.get("/dashboard/summary")
print(r.status_code, r.json())