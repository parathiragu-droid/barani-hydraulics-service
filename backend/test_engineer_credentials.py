import urllib.request
import urllib.parse
import urllib.error
import json

BASE_URL = "http://127.0.0.1:8000"

def post_form(url, data_dict):
    encoded = urllib.parse.urlencode(data_dict).encode('utf-8')
    req = urllib.request.Request(url, data=encoded, headers={"Content-Type": "application/x-www-form-urlencoded"})
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode('utf-8'))

def post_json(url, json_dict, token=None):
    encoded = json.dumps(json_dict).encode('utf-8')
    headers = {"Content-Type": "application/json"}
    if token:
        headers["Authorization"] = f"Bearer {token}"
    req = urllib.request.Request(url, data=encoded, headers=headers)
    with urllib.request.urlopen(req) as resp:
        return resp.status, json.loads(resp.read().decode('utf-8'))

def test_credentials():
    print("--- 1. Testing existing engineer login ('arun' / '123') ---")
    status, data = post_form(f"{BASE_URL}/api/auth/login", {"username": "arun", "password": "123"})
    print("Status:", status, "Role:", data.get("role"))
    assert status == 200 and data.get("role") == "ENGINEER"

    print("\n--- 2. Testing existing engineer login by Full Name ('Arun Kumar' / '123') ---")
    status, data = post_form(f"{BASE_URL}/api/auth/login", {"username": "Arun Kumar", "password": "123"})
    print("Status:", status, "Role:", data.get("role"))
    assert status == 200 and data.get("role") == "ENGINEER"

    print("\n--- 3. Testing Admin login ---")
    status, data = post_form(f"{BASE_URL}/api/auth/login", {"username": "admin", "password": "admin123"})
    assert status == 200
    token = data["access_token"]

    print("\n--- 4. Creating new engineer via Admin endpoint ---")
    eng_payload = {
        "name": "Naveen Test 2",
        "department_id": 7,
        "specialization": "CAD & Mechanical Design",
        "phone": "9876500112",
        "email": "naveen2@test.com",
        "location": "Chennai"
    }
    status, created_data = post_json(f"{BASE_URL}/api/admin/engineers", eng_payload, token=token)
    print("Create Engineer Response Status:", status)
    print("Created Engineer Details:", created_data)
    assert status == 200
    new_username = created_data["username"]

    print(f"\n--- 5. Testing Login for newly created engineer ('{new_username}' / '123') ---")
    status, data = post_form(f"{BASE_URL}/api/auth/login", {"username": new_username, "password": "123"})
    print("Status:", status, "Role:", data.get("role"))
    assert status == 200 and data.get("role") == "ENGINEER"

    print("\n--- 6. Testing Login for newly created engineer by exact Name ('Naveen Test 2' / '123') ---")
    status, data = post_form(f"{BASE_URL}/api/auth/login", {"username": "Naveen Test 2", "password": "123"})
    print("Status:", status, "Role:", data.get("role"))
    assert status == 200 and data.get("role") == "ENGINEER"

    print("\n>>> ALL CREDENTIAL TESTS PASSED 100% SUCCESSFULLY! <<<")

if __name__ == "__main__":
    test_credentials()
