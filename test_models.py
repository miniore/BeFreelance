from google import genai
import os

client = genai.Client(api_key=os.getenv("GOOGLE_API_KEY"))

print("Modelos disponibles:")
try:
    for model in client.models.list():
        print(f"- {model}")
except Exception as e:
    print(f"Error: {e}")
    import traceback
    traceback.print_exc()
