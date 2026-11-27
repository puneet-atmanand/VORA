import requests
import json
import time

BASE_URL = "http://localhost:8000"

def test_jwt_flow():
    print("Testing JWT Authentication Flow")
    print("-" * 30)

    # Note: Replace these credentials with a valid test user or we can register one.
    # Let's register a temporary user for testing.
    test_email = f"test_jwt_{int(time.time())}@example.com"
    test_password = "SecurePassword123!"
    
    print(f"[1] Registering a new test user: {test_email}")
    register_data = {
        "name": "JWT Test User",
        "email": test_email,
        "password": test_password
    }
    
    reg_response = requests.post(f"{BASE_URL}/api/auth/register", json=register_data)
    
    if reg_response.status_code == 400 and "already registered" in reg_response.text:
        # If user exists, we'll just login
        print("    User already exists, proceeding to login.")
    else:
        assert reg_response.status_code == 200, f"Failed to register: {reg_response.text}"
        print("    Registration successful.")

    print("\n[2] Testing login to obtain JWT")
    login_data = {
        "email": test_email,
        "password": test_password
    }
    
    login_response = requests.post(f"{BASE_URL}/api/auth/login", json=login_data)
    assert login_response.status_code == 200, f"Login failed: {login_response.text}"
    
    token_data = login_response.json()
    access_token = token_data.get("access_token")
    
    assert access_token is not None, "Access token not found in response"
    print("    Login successful. JWT obtained.")
    
    print("\n[3] Testing authenticated endpoint (/api/auth/me) with valid token")
    headers = {
        "Authorization": f"Bearer {access_token}"
    }
    me_response = requests.get(f"{BASE_URL}/api/auth/me", headers=headers)
    assert me_response.status_code == 200, f"Authenticated request failed: {me_response.text}"
    user_data = me_response.json()
    assert user_data.get("email") == test_email, "Email mismatch in user profile"
    print("    Authenticated endpoint works correctly.")
    
    print("\n[4] Testing invalid token")
    invalid_headers = {
        "Authorization": f"Bearer {access_token}invalid"
    }
    invalid_response = requests.get(f"{BASE_URL}/api/auth/me", headers=invalid_headers)
    assert invalid_response.status_code == 401, "Invalid token did not return 401"
    print("    Invalid token correctly rejected with 401.")
    
    print("\n[5] Testing missing token")
    missing_response = requests.get(f"{BASE_URL}/api/auth/me")
    assert missing_response.status_code == 403, "Missing token did not return 403"
    print("    Missing token correctly rejected with 403.")
    
    print("\nAll JWT tests passed successfully!")

if __name__ == "__main__":
    test_jwt_flow()
