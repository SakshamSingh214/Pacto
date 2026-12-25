import requests

URL = "http://127.0.0.1:8000/auth/refresh"

old_refresh_token = input("eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9.eyJzdWIiOiIyIiwiaWF0IjoxNzkzNjIxNDAwLCJleHAiOjE3OTM2MjIzMDAsInR5cGUiOiJhY2Nlc3MifQ.FQN9xTW8LDQVMAFToqfhhE6QhKLeX9bs6uprthHzA80").strip()

response = requests.post(
    URL,
    cookies={"refresh_token": old_refresh_token},
)

print("Status:", response.status_code)
print("Response:", response.json())