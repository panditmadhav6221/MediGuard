import os
from supabase import create_client

for line in open("backend/.env", encoding="utf-8"):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k, v)

sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])

sb.table("medicines").update({"expiry_date": "2027-12-31"}).eq("medicine_code", "MED-3344").execute()

rx = sb.table("prescriptions").select("*").eq("patient_id", "e95c9e8c-13d4-49a4-9b68-e1c887c03bd4").eq("medicine_id", "c5c7ebb6-902b-4cf2-96e5-08687332720c").execute()
if not rx.data:
    sb.table("prescriptions").insert({
        "patient_id": "e95c9e8c-13d4-49a4-9b68-e1c887c03bd4",
        "medicine_id": "c5c7ebb6-902b-4cf2-96e5-08687332720c",
        "dosage": "10ml",
        "frequency": "Three times a day",
        "route": "Oral",
        "start_date": "2026-01-01",
        "end_date": "2026-12-31",
        "prescribed_by": "00000000-0000-0000-0000-000000000001",
        "status": "ACTIVE",
    }).execute()
    print("added active cough syrup rx for P002")
else:
    print("cough syrup rx already present")

m = sb.table("medicines").select("*").eq("medicine_code", "MED-3344").execute()
print("MED-3344 expiry now:", m.data[0]["expiry_date"])
p = sb.table("prescriptions").select("patient_code,medicine_code,status", count=None).execute()
for r in sb.table("prescriptions").select("*").execute().data:
    print(" rx:", r["patient_id"][:8], r["medicine_id"][:8], r["status"], r["dosage"])