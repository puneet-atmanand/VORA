import requests
import time
import secrets
import hashlib
import asyncio
from datetime import datetime, timedelta

# Requires motor to insert test data
from motor.motor_asyncio import AsyncIOMotorClient

from config import settings

BASE_URL = settings.backend_url
MONGO_URI = settings.mongodb_uri
DB_NAME = settings.mongodb_db_name

async def insert_test_code(user_id: str, email: str, expired: bool = False) -> str:
    client = AsyncIOMotorClient(MONGO_URI)
    db = client[DB_NAME]
    
    auth_code = secrets.token_urlsafe(32)
    code_hash = hashlib.sha256(auth_code.encode()).hexdigest()
    
    if expired:
        expires_at = datetime.utcnow() - timedelta(seconds=10)
    else:
        expires_at = datetime.utcnow() + timedelta(seconds=30)
        
    await db["auth_codes"].insert_one({
        "code_hash": code_hash,
        "user_id": user_id,
        "email": email,
        "expires_at": expires_at
    })
    
    client.close()
    return auth_code

def test_exchange_flow():
    print("Testing Auth Code Exchange Flow")
    print("-" * 30)

    # 1. Register test user
    test_email = f"test_exchange_{int(time.time())}@example.com"
    test_password = "SecurePassword123!"
    
    print(f"[1] Registering a new test user: {test_email}")
    register_data = {
        "name": "Exchange Test User",
        "email": test_email,
        "password": test_password
    }
    
    reg_response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
    assert reg_response.status_code == 200, f"Failed to register: {reg_response.text}"
    user_id = reg_response.json()["user"]["id"]
    print("    Registration successful.")

    # 2. Test Email/Password still works
    print("\n[2] Testing Email/Password Login (Verifying existing flow)")
    login_response = requests.post(f"{BASE_URL}/api/auth/login", json=register_data)
    assert login_response.status_code == 200, "Email/Password login broke!"
    print("    Email/password login works.")

    # 3. Simulate Google OAuth callback inserting a valid code
    print("\n[3] Simulating Google OAuth generating a valid auth code")
    auth_code = asyncio.run(insert_test_code(user_id, test_email, expired=False))
    
    print("\n[4] Exchanging the valid code")
    exchange_res1 = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": auth_code})
    assert exchange_res1.status_code == 200, f"Exchange failed: {exchange_res1.text}"
    tokens = exchange_res1.json()
    assert "access_token" in tokens and "refresh_token" in tokens, "Tokens missing in exchange response"
    print("    Exchange successful. Tokens received.")
    
    print("\n[5] Testing Replay Attack (Exchanging the same code again)")
    exchange_res2 = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": auth_code})
    assert exchange_res2.status_code == 401, "Replay attack succeeded! (It should have failed)"
    print("    Replay successfully blocked with 401.")

    # 4. Simulate expired code
    print("\n[6] Simulating an expired code")
    expired_code = asyncio.run(insert_test_code(user_id, test_email, expired=True))
    exchange_res3 = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": expired_code})
    assert exchange_res3.status_code == 401, "Expired code succeeded!"
    print("    Expired code successfully blocked with 401.")

    # 5. Random code
    print("\n[7] Testing a completely random/invalid code")
    exchange_res4 = requests.post(f"{BASE_URL}/api/auth/exchange", json={"code": "random_fake_code_12345"})
    assert exchange_res4.status_code == 401, "Random code succeeded!"
    print("    Random code successfully blocked with 401.")
    
    # 6. Test the exchanged token works for protected API
    print("\n[8] Testing authenticated endpoint (/api/auth/me) with exchanged token")
    headers = {
        "Authorization": f"Bearer {tokens['access_token']}"
    }
    me_response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
    assert me_response.status_code == 200, f"Authenticated request failed: {me_response.text}"
    assert me_response.json().get("email") == test_email, "Email mismatch in /me"
    print("    Authenticated endpoint works correctly.")

    print("\nAll Auth Exchange tests passed successfully!")

if __name__ == "__main__":
    test_exchange_flow()
