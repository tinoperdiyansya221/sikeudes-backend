import requests
import json

# Test login dari frontend dengan format yang sama
def test_frontend_login():
    url = "http://localhost:8000/api/auth/login/"
    
    # Data login yang sama seperti yang dikirim frontend
    login_data = {
        "email": "admin@desa.go.id",
        "password": "admin123"
    }
    
    # Headers yang sama seperti frontend
    headers = {
        "Content-Type": "application/json",
        "Origin": "http://localhost:3001",
        "Referer": "http://localhost:3001/",
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
    }
    
    print("Testing login with frontend-like request...")
    print(f"URL: {url}")
    print(f"Data: {json.dumps(login_data, indent=2)}")
    print(f"Headers: {json.dumps(headers, indent=2)}")
    print("-" * 50)
    
    try:
        response = requests.post(
            url, 
            data=json.dumps(login_data),
            headers=headers
        )
        
        print(f"Status Code: {response.status_code}")
        print(f"Response Headers: {dict(response.headers)}")
        print(f"Response Text: {response.text}")
        
        if response.status_code == 200:
            print("✅ Login berhasil!")
            data = response.json()
            print(f"Access Token: {data.get('access', 'N/A')[:50]}...")
            print(f"User: {data.get('user', {})}")
        else:
            print("❌ Login gagal!")
            try:
                error_data = response.json()
                print(f"Error Details: {json.dumps(error_data, indent=2)}")
            except:
                print(f"Raw Error: {response.text}")
                
    except Exception as e:
        print(f"Exception occurred: {e}")

if __name__ == "__main__":
    test_frontend_login()