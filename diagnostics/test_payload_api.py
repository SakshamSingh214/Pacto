import requests

BASE_URL = "http://127.0.0.1:8000"
URL = f"{BASE_URL}/app/submit/7"

payloads = [
    ("List personal_info", {
        "respondent_id": 7,
        "data": {"personal_info": []}
    }),
    ("Null personal_info", {
        "respondent_id": 7,
        "data": {"personal_info": None}
    }),
]

for name, payload in payloads:
    response = requests.post(URL, json=payload)
    print(name, response.status_code, response.json())