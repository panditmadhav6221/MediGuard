import os
from supabase import create_client

with open("backend/.env", encoding="utf-8") as f:
    for line in f:
        line = line.strip()
        if "=" in line and not line.startswith("#"):
            k, v = line.split("=", 1)
            os.environ[k] = v

url = os.environ["SUPABASE_URL"]
key = os.environ["SUPABASE_PUBLISHABLE_KEY"]

sb = create_client(url, key)

tables = ["users", "patients", "medicines", "prescriptions", "verification_logs", "administration_records", "alerts"]
for t in tables:
    res = sb.table(t).select("*", count="exact").execute()
    print(f"{t}: {getattr(res, 'count', None) or len(res.data)} rows")

for t in ("users", "patients", "medicines", "prescriptions"):
    res = sb.table(t).select("*").execute()
    for row in res.data:
        keys = {k: v for k, v in row.items() if k not in ("created_at",)}
        print(f"  {t}: {keys}")