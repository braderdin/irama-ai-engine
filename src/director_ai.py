#!/usr/bin/env python3
"""
Music Director AI Persona (Nemotron 3 Nano Omni Reasoning)
Merancang konsep produksi, garis masa durasi (3-5 minit), dan arah tuju muzik.
"""

import os
import re
import json
import requests
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()


def strip_reasoning_and_tags(text: str) -> str:
    """Membuang bahagian thinking process/reasoning dan markdown wrappers."""
    if not text:
        return ""
    # Buang tag <think>...</think>
    text = re.sub(r'<think>[\s\S]*?</think>', '', text, flags=re.IGNORECASE)
    # Buang blok kod ```json
    text = re.sub(r'^```json\s*', '', text.strip(), flags=re.IGNORECASE)
    text = re.sub(r'^```\s*', '', text.strip())
    text = re.sub(r'\s*```$', '', text.strip())
    return text.strip()


class DirectorAI:
    def __init__(self):
        self.base_url = (os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").strip().rstrip("/")
        self.model = (os.getenv("OPENROUTER_MODEL-02") or os.getenv("OPENROUTER_MODEL_02") or "").strip()
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    def analyze_and_direct(self, genre: str, mood: str, lyrics: str) -> dict:
        """Menganalisis lirik dan mengeluarkan pelan struktur produksi dalam format JSON."""
        default_plan = {
            "target_duration": "3:45",
            "bpm": 76,
            "key_signature": "A Minor",
            "vocal_style": "Vokal lelaki bertenaga & beremosi",
            "instrumentation": ["Acoustic Guitar", "Electric Distortion Solo", "Bass", "Rock Drums", "Pad Synth"],
            "arrangement_timeline": [
                {"section": "Intro", "start_time": "0:00", "end_time": "0:25", "energy": "Slow / Ambient"},
                {"section": "Verse 1", "start_time": "0:25", "end_time": "1:00", "energy": "Building"},
                {"section": "Pre-Chorus", "start_time": "1:00", "end_time": "1:20", "energy": "Rising"},
                {"section": "Chorus", "start_time": "1:20", "end_time": "2:00", "energy": "Peak / High"},
                {"section": "Verse 2", "start_time": "2:00", "end_time": "2:35", "energy": "Medium"},
                {"section": "Solo", "start_time": "2:35", "end_time": "3:05", "energy": "High Climax"},
                {"section": "Chorus", "start_time": "3:05", "end_time": "3:30", "energy": "Peak"},
                {"section": "Outro", "start_time": "3:30", "end_time": "3:45", "energy": "Fade out"}
            ]
        }

        if not self.api_key or not self.model:
            return default_plan

        system_prompt = """
Anda ialah Pengarah Muzik & Produser Audio Profesional (Music Director & Audio Architect).
Tugas anda adalah menganalisis lirik lagu, genre, dan emosi yang diberikan, kemudian merangka cetak biru produksi lagu (Song Production Blueprint) berdurasi 3 hingga 5 minit.

ARAHAN FORMAT:
Sila kembalikan output DALAM BENTUK RAW JSON SAHAJA mengikut skema berikut:
{
  "target_duration": "3:30",
  "bpm": 80,
  "key_signature": "E Minor",
  "vocal_style": "Penerangan gaya vokal",
  "instrumentation": ["Instrumen 1", "Instrumen 2"],
  "arrangement_timeline": [
    {"section": "Intro", "start_time": "0:00", "end_time": "0:20", "energy": "Low"},
    {"section": "Verse 1", "start_time": "0:20", "end_time": "0:55", "energy": "Medium"}
  ]
}

DILARANG sertakan sebarang teks intro, outro, atau blok reasoning di luar JSON.
"""

        user_prompt = f"""
Genre: {genre}
Mood: {mood}

Lirik Lagu:
{lyrics}

Sila rancang cetak biru produksi audio dalam format JSON:
"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8",
            "HTTP-Referer": "https://github.com/braderdin/irama-ai-engine",
            "X-Title": "Irama AI Music Director",
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt.strip()},
                {"role": "user", "content": user_prompt.strip()}
            ],
            "temperature": 0.4,
            "max_tokens": 800
        }

        try:
            res = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=35)
            res.encoding = "utf-8"
            if res.status_code == 200:
                data = res.json()
                if "choices" in data and len(data["choices"]) > 0:
                    raw_text = data["choices"][0]["message"]["content"].strip()
                    cleaned_json = strip_reasoning_and_tags(raw_text)
                    return json.loads(cleaned_json)
        except Exception as e:
            print(f"⚠️ [Director AI Warn]: {e}")

        return default_plan


director_engine = DirectorAI()