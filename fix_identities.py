import os
from supabase import create_client

for line in open("backend/.env", encoding="utf-8"):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k, v)

sb = create_client(os.environ["SUPABASE_URL"], os.environ["SUPABASE_SERVICE_KEY"])

DOCTOR = "00000000-0000-0000-0000-000000000001"
NURSE = "00000000-0000-0000-0000-000000000002"

# 1. Clear transactional tables
for t in ("verification_logs", "alerts", "administration_records"):
    sb.table(t).delete().gt("id", "00000000-0000-0000-0000-000000000000").execute()
    print("cleared", t)

# 2. Check prescription FKs referencing seed users
for r in sb.table("prescriptions").select("*").execute().data:
    print("  rx references prescribed_by:", r["prescribed_by"])

# 3. Delete & recreate auth users via Admin API (recreates identities properly)
for uid, email, meta in (
    (DOCTOR, "sameer@mediguard.test", {"name": "Dr. Sameer Khan", "role": "doctor", "ward": "Cardiology"}),
    (NURSE, "priya@mediguard.test", {"name": "Nurse Priya Patel", "role": "nurse", "ward": "Ward-A"}),
):
    try:
        sb.auth.admin.delete_user(uid)
        print("deleted", email)
    except Exception as e:
        print("delete failed", email, e)

for uid, email, meta in (
    (DOCTOR, "sameer@mediguard.test", {"name": "Dr. Sameer Khan", "role": "doctor", "ward": "Cardiology"}),
    (NURSE, "priya@mediguard.test", {"name": "Nurse Priya Patel", "role": "nurse", "ward": "Ward-A"}),
):
    try:
        sb.auth.admin.create_user({
            "uid": uid,
            "email": email,
            "password": "MediGuard@123",
            "email_confirm": True,
            "user_metadata": meta,
        })
        print("created", email)
    except Exception as e:
        print("create failed", email, e)