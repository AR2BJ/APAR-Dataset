import os
import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("TARS_API_KEY")
BASE_URL = (os.getenv("TARS_BASE_URL") or "").rstrip("/")


def test_model(model_name, text_length=5000):
    print(f"\n{'='*60}")
    print(f"Testing model: {model_name}")
    print(f"Text length: {text_length} chars")
    print('='*60)

    if not API_KEY or not BASE_URL:
        print("❌ Missing TARS_API_KEY or TARS_BASE_URL in environment.")
        return

    long_text = "این یک جمله تستی است. " * (text_length // 25)
    prompt = f"متن زیر را فقط با کلمه OK خلاصه کن:\n\n{long_text}"

    try:
        resp = requests.post(
            f"{BASE_URL}/chat/completions",
            headers={
                "Authorization": f"Bearer {API_KEY}",
                "Content-Type": "application/json",
            },
            json={
                "model": model_name,
                "messages": [{"role": "user", "content": prompt}],
                "max_tokens": 20,
                "temperature": 0.0,
            },
            timeout=120,
        )

        print(f"Status: {resp.status_code}")
        data = resp.json()

        if "usage" in data:
            print(f"✅ Usage: {data['usage']}")

        if "choices" in data:
            msg = data["choices"][0].get("message", {}).get("content", "N/A")
            print(f"✅ Message: {msg}")
        elif "error" in data:
            print(f"❌ Error: {data['error']}")

    except Exception as e:
        print(f"❌ Exception: {e}")


if __name__ == "__main__":
    raw_models = os.getenv("TARS_TEST_MODELS", "")
    models = [m.strip() for m in raw_models.split(",") if m.strip()]
    if not models:
        print("⚠️ Set TARS_TEST_MODELS (comma-separated model IDs from tars.chat) to run.")
    for m in models:
        test_model(m, text_length=5000)