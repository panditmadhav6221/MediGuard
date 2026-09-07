import os
import httpx

for line in open("backend/.env", encoding="utf-8"):
    line = line.strip()
    if "=" in line and not line.startswith("#"):
        k, v = line.split("=", 1)
        os.environ.setdefault(k, v)

url = os.environ["SUPABASE_URL"]
key = os.environ["SUPABASE_SERVICE_KEY"]
headers = {"apikey": key, "Authorization": f"Bearer {key}", "Accept-Profile": "auth"}

# Fetch seeded users from auth schema
r = httpx.get(f"{url}/rest/v1/users", headers=headers)
print("auth.users status:", r.status_code)
for row in r.json():
    print({k: row.get(k) for k in ("id", "email", "role", "aud", "instance_id", "email_confirmed_at", "is_sso_user")})

# Try direct identity query
r2 = httpx.get(f"{url}/rest/v1/identities", headers=headers)
print("identities status:", r2.status_code, r2.text[:300])