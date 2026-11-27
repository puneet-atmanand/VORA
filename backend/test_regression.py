import requests
import time
import secrets
import hashlib
import asyncio
from datetime import datetime, timedelta
from jose import jwt

# Requires motor to insert test data
from motor.motor_asyncio import AsyncIOMotorClient

from config import settings

BASE_URL = settings.backend_url
MONGO_URI = settings.mongodb_uri
DB_NAME = settings.mongodb_db_name
JWT_SECRET = settings.jwt_secret

async def insert_test_code(user_id: str, email: str) -> str:
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]
    
    auth_code = secrets.token_urlsafe(32)
    code_hash = hashlib.sha256(auth_code.encode()).hexdigest()
    
    expires_at = datetime.utcnow() + timedelta(seconds=30)
        
    await db["auth_codes"].insert_one({
        "code_hash": code_hash,
        "user_id": user_id,
        "email": email,
        "expires_at": expires_at
    })
    
    client.close()
    return auth_code

def test_regression():
    print("Running Regression Security Tests")
    print("-" * 30)
    
    # 1. Setup user
    test_email = f"test_regression_{int(time.time())}@example.com"
    test_password = "SecurePassword123!"
    reg_response = requests.post(f"{BASE_URL}/api/auth/register", json={
        "name": "Regression Test",
        "email": test_email,
        "password": test_password
    })
    user_id = reg_response.json()["user"]["id"]
    
    auth_code = asyncio.run(insert_test_code(user_id, test_email))
    exchange_res = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": auth_code})
    tokens = exchange_res.json()
    access_token = tokens["access_token"]
    refresh_token = tokens["refresh_token"]

    results = []

    def report(name, condition):
        status = "PASS" if condition else "FAIL"
        results.append(f"{status} - {name}")
        print(f"{status} - {name}")

    # Test 1: Access JWT submitted to /exchange
    res1 = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": access_token})
    report("Test 1: Access JWT submitted to /exchange rejected", res1.status_code == 401)

    # Test 2: Refresh JWT submitted to /exchange
    res2 = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": refresh_token})
    report("Test 2: Refresh JWT submitted to /exchange rejected", res2.status_code == 401)

    # Test 3: VORA access JWT works with /me
    res3 = requests.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": f"Bearer {access_token}"})
    report("Test 3: VORA access JWT works with /me", res3.status_code == 200)

    # Test 4: VORA refresh token works with /refresh
    res4 = requests.post(f"{BASE_URL}/api/auth/refresh", headers={"Authorization": f"Bearer {refresh_token}"})
    report("Test 4: VORA refresh token works with /refresh", res4.status_code == 200)
    new_access_token = res4.json().get("access_token")

    # Test 5: Refreshed access token works with /me
    res5 = requests.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": f"Bearer {new_access_token}"})
    report("Test 5: Refreshed access token works with /me", res5.status_code == 200)

    # Test 6: Expired access token rejected
    # Create an expired token manually
    expired_payload = {"sub": user_id, "email": test_email, "type": "access", "exp": datetime.utcnow() - timedelta(seconds=10)}
    expired_token = jwt.encode(expired_payload, JWT_SECRET, algorithm="HS256")
    res6 = requests.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": f"Bearer {expired_token}"})
    report("Test 6: Expired access token rejected", res6.status_code == 401)

    # Test 7: Tampered access token rejected
    tampered_token = access_token[:-5] + "aaaaa"
    res7 = requests.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": f"Bearer {tampered_token}"})
    report("Test 7: Tampered access token rejected", res7.status_code == 401)

    # Test 8: Refresh token cannot be used against protected endpoint (/me)
    res8 = requests.get(f"{BASE_URL}/api/auth/me", headers={"Authorization": f"Bearer {refresh_token}"})
    report("Test 8: Refresh token rejected at /me endpoint", res8.status_code == 401)

    # Test 9: Access token cannot be used where refresh token expected
    res9 = requests.post(f"{BASE_URL}/api/auth/refresh", headers={"Authorization": f"Bearer {access_token}"})
    report("Test 9: Access token rejected at /refresh endpoint", res9.status_code == 401)

    # Test 10: Exchange code impossible to reuse
    res10 = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": auth_code})
    report("Test 10: One-time exchange code impossible to reuse", res10.status_code == 401)


if __name__ == "__main__":
    test_regression()
