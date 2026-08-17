#!/usr/bin/env python3
"""
Arranger & Audio Prompt AI Persona (Nemotron 3.5 Lightning)
Penyusun Prompt Muzik Pantas & Pakej Sintesis Audio (Glitch-Proof).
"""

import os
import re
import requests
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()


def clean_meta_text(text: str) -> str:
    """Membersihkan reasoning, thinking process, dan teks penerangan."""
    if not text:
        return ""
    
    # Buang tag <think>...</think>
    text = re.sub(r'<think>[\s\S]*?</think>', '', text, flags=re.IGNORECASE)
    # Buang teks gaya "Here's a thinking process..." sehingga garisan pemisah/poin
    text = re.sub(r'(?i)here[\'\’]?s\s+(?:a\s+)?thinking\s+process[\s\S]*?(?:\n\s*\n|\d+\.\s+|$)', '', text)
    # Buang sebarang format markdown quote/bold di awal baris
    text = re.sub(r'^[>\s\*\#\-]+', '', text)
    
    # Ambil baris pertama yang bermakna
    lines = [l.strip().strip('"').strip("'") for l in text.splitlines() if l.strip() and not l.strip().startswith(('-', '*', '1.', '2.'))]
    return lines[0] if lines else text.strip().strip('"')


class ArrangerAI:
    def __init__(self):
        self.base_url = (os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").strip().rstrip("/")
        self.model = (os.getenv("OPENROUTER_MODEL-03") or os.getenv("OPENROUTER_MODEL_03") or "").strip()
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    def generate_music_prompt(self, genre: str, mood: str, director_plan: dict) -> str:
        """Menjana 1 baris Prompt Audio Berketumpatan Tinggi untuk enjin sintesis muzik."""
        bpm = director_plan.get("bpm", 80)
        vocal_style = director_plan.get("vocal_style", "Melodic emotional vocal")
        instruments = ", ".join(director_plan.get("instrumentation", ["Acoustic Guitar", "Drums"]))

        if not self.api_key or not self.model:
            return f"{genre}, {mood}, {vocal_style}, {instruments}, {bpm} bpm, studio master"

        system_prompt = """
You are a Master Audio Prompt Engineer.
Convert the musical parameters into EXACTLY ONE LINE of high-density English technical music prompt.

Example Output:
90s Malay slow rock ballad, melancholic acoustic intro, soaring electric guitar solo, emotional male vocals, 75 bpm, stereo master studio sound

NEGATIVE CONSTRAINTS:
- DO NOT output any thinking process, reasoning, intros, or numbered lists.
- Output ONLY the single-line prompt string.
"""

        user_prompt = f"Genre: {genre}, Mood: {mood}, BPM: {bpm}, Vocal Style: {vocal_style}, Instruments: {instruments}"

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8",
            "HTTP-Referer": "https://github.com/braderdin/irama-ai-engine",
            "X-Title": "Irama AI Arranger Engine",
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt.strip()},
                {"role": "user", "content": user_prompt.strip()}
            ],
            "temperature": 0.3,
            "max_tokens": 100
        }

        try:
            res = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=20)
            res.encoding = "utf-8"
            if res.status_code == 200:
                data = res.json()
                if "choices" in data and len(data["choices"]) > 0:
                    raw_text = data["choices"][0]["message"]["content"].strip()
                    cleaned = clean_meta_text(raw_text)
                    if len(cleaned) > 15:
                        return cleaned
        except Exception as e:
            print(f"⚠️ [Arranger AI Warn]: {e}")

        return f"{genre}, {mood}, {vocal_style}, {instruments}, {bpm} bpm, stereo studio master"


arranger_engine = ArrangerAI()