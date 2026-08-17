import os
import sys
import requests
from pathlib import Path
from dotenv import load_dotenv

# Muat tetapan .env.local atau .env dari root projek
PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()

BASE_URL = (os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").strip().rstrip("/")
API_KEY = os.getenv("OPENROUTER_API_KEY", "").strip()

# Membaca 3 model secara dinamik mengikut format nama pembolehubah .env anda
MODELS = {
    "Model 01 (Gemma 4 26B)": os.getenv("OPENROUTER_MODEL-01") or os.getenv("OPENROUTER_MODEL_01"),
    "Model 02 (Nemotron 3 Nano Omni)": os.getenv("OPENROUTER_MODEL-02") or os.getenv("OPENROUTER_MODEL_02"),
    "Model 03 (Nemotron 3.5 Lightning)": os.getenv("OPENROUTER_MODEL-03") or os.getenv("OPENROUTER_MODEL_03"),
}

def test_single_model(name: str, model_id: str):
    print(f"\n" + "=" * 60)
    print(f"📡 Menguji: {name}")
    print(f"🏷️  Model ID: {model_id}")
    print("=" * 60)

    if not model_id:
        print(f"❌ [RALAT] Model ID untuk '{name}' tidak dijumpai dalam .env.local!")
        return False

    if not API_KEY:
        print("❌ [RALAT] OPENROUTER_API_KEY tidak dijumpai!")
        return False

    url = f"{BASE_URL}/chat/completions"
    headers = {
        "Authorization": f"Bearer {API_KEY}",
        "Content-Type": "application/json; charset=utf-8",
        "HTTP-Referer": "https://github.com/braderdin/irama-ai-engine",
        "X-Title": "Irama AI Engine Test",
    }
    payload = {
        "model": model_id.strip(),
        "messages": [
            {
                "role": "user",
                "content": "Berikan 1 ayat pendek Bahasa Melayu mengesahkan anda sedia untuk projek penciptaan lagu Irama AI Engine."
            }
        ],
        "max_tokens": 80,
        "temperature": 0.5
    }

    try:
        response = requests.post(url, json=payload, headers=headers, timeout=30)
        response.encoding = "utf-8"

        if response.status_code == 200:
            data = response.json()
            if "choices" in data and len(data["choices"]) > 0:
                reply = data["choices"][0]["message"]["content"].strip()
                print(f"✅ [SUCCESS 200 OK]")
                print(f"💬 Respon AI:\n\"{reply}\"")
                return True
            else:
                print(f"⚠️ [AMARAN] Status 200 tetapi tiada medan 'choices': {data}")
                return False
        else:
            print(f"❌ [GAGAL] HTTP {response.status_code}: {response.text}")
            return False

    except Exception as e:
        print(f"💥 [EXCEPTION]: {e}")
        return False

def run_all_tests():
    print("\n🚀 [START] Ujian Sambungan 3 Model AI Irama Engine")
    print(f"🌐 Base URL: {BASE_URL}")

    results = {}
    for name, model_id in MODELS.items():
        success = test_single_model(name, model_id)
        results[name] = success

    print("\n" + "#" * 60)
    print("📊 KEPUTUSAN KESELURUHAN UJIAN:")
    print("#" * 60)
    all_passed = True
    for name, ok in results.items():
        status = "✅ BERJAYA" if ok else "❌ GAGAL"
        print(f"- {name}: {status}")
        if not ok:
            all_passed = False

    if all_passed:
        print("\n🎉 Semua 3 model sedia digunakan! Anda boleh teruskan ke fasa seterusnya.")
    else:
        print("\n⚠️ Ada model yang gagal. Sila semak semula kunci API atau Model ID dalam .env.local.")

if __name__ == "__main__":
    run_all_tests()