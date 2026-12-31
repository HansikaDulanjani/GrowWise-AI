import os
import requests
from dotenv import load_dotenv

load_dotenv()

API_URL = os.getenv("GROWWISE_AI_API_URL")
API_KEY = os.getenv("GROWWISE_AI_API_KEY")

response = requests.get(
    f"{API_URL}/health",
    timeout=30
)

print("Status:", response.status_code)
print("Response:", response.json())