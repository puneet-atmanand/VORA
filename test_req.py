import urllib.request as r
import json
req = r.Request(
    url='http://localhost:8000/api/auth/forgot-password',
    data=json.dumps({"email": "test@test.com"}).encode(),
    headers={'Content-Type': 'application/json'},
    method='POST'
)
try:
    print(r.urlopen(req).read().decode())
except Exception as e:
    print("Code:", e.code)
    print("Body:", e.read().decode())
