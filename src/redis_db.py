#!/usr/bin/env python3
"""
Upstash Redis Engine - Irama AI Song Memory & Title Deduplication
Menguruskan memori tajuk (TTL 7 Hari) dan 5 rangkap korus/lirik terdahulu secara terasing.
"""

import os
import re
import json
import hashlib
import requests
from typing import List, Dict, Any, Optional
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()

# Prefix khas untuk mengelakkan pertembungan dengan data sedia ada di Upstash
KEY_PREFIX = "irama_song:"
RECENT_LIST_KEY = f"{KEY_PREFIX}recent_memories"


def _clean_key(text: str) -> str:
    """Menjana hash unik berasaskan tajuk lagu."""
    normalized = "".join(c.lower() for c in text.strip() if c.isalnum())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:24]


def extract_chorus_text(lyrics: str) -> str:
    """Mengekstrak rangkap korus daripada lirik lagu penuh."""
    if not lyrics:
        return ""
    
    # Cari bahagian bermula [Chorus ...] sehingga tag seterusnya
    match = re.search(r'\[Chorus[^\]]*\]\s*([\s\S]*?)(?=\n\s*\[|\Z)', lyrics, flags=re.IGNORECASE)
    if match:
        cleaned_chorus = match.group(1).strip()
        # Buang teks nota muzik dalam kurungan (contoh: (Petikan solo...))
        cleaned_chorus = re.sub(r'\(.*?\)', '', cleaned_chorus)
        return "\n".join([line.strip() for line in cleaned_chorus.splitlines() if line.strip()])
    
    # Fallback: ambil 4 baris terawal jika tiada tag chorus
    lines = [line.strip() for line in lyrics.splitlines() if line.strip() and not line.startswith("[")]
    return "\n".join(lines[:4])


def _execute_redis_command(redis_url: str, redis_token: str, command: List[Any]) -> Optional[Any]:
    """Menjalankan arahan REST API Upstash Redis secara selamat."""
    if not redis_url or not redis_token:
        return None

    url = redis_url.rstrip("/")
    headers = {
        "Authorization": f"Bearer {redis_token}",
        "Content-Type": "application/json"
    }

    try:
        res = requests.post(url, json=command, headers=headers, timeout=10)
        if res.status_code == 200:
            data = res.json()
            return data.get("result")
    except Exception as e:
        print(f"⚠️ [REDIS REST ERROR]: {e}")

    return None


def is_song_title_posted(redis_url: str, redis_token: str, title: str) -> bool:
    """Menyemak sama ada tajuk lagu pernah dijana dalam tempoh 7 hari lepas (100% Match)."""
    if not redis_url or not redis_token or not title:
        return False

    title_key = f"{KEY_PREFIX}title:{_clean_key(title)}"
    result = _execute_redis_command(redis_url, redis_token, ["GET", title_key])
    return result is not None


def mark_song_posted(
    redis_url: str,
    redis_token: str,
    title: str,
    genre: str,
    full_lyrics: str,
    ttl_seconds: int = 604800  # 7 Hari
) -> bool:
    """
    Merekodkan tajuk lagu ke Redis (TTL 7 Hari) dan menyimpan korus penuh
    ke senarai memori aktif untuk rujukan Persona AI.
    """
    if not redis_url or not redis_token or not title:
        return False

    title_key = f"{KEY_PREFIX}title:{_clean_key(title)}"
    
    # 1. Kunci tajuk lagu
    set_ok = _execute_redis_command(redis_url, redis_token, ["SET", title_key, title, "EX", ttl_seconds])

    # 2. Ekstrak korus untuk dijadikan memori
    chorus_text = extract_chorus_text(full_lyrics)

    memory_payload = json.dumps({
        "title": title,
        "genre": genre,
        "chorus": chorus_text,
        "summary": chorus_text.replace("\n", " ")[:180]
    }, ensure_ascii=False)

    # 3. Simpan ke senarai memori aktif (Simpan 10 karya terkini)
    _execute_redis_command(redis_url, redis_token, ["LPUSH", RECENT_LIST_KEY, memory_payload])
    _execute_redis_command(redis_url, redis_token, ["LTRIM", RECENT_LIST_KEY, 0, 9])

    return set_ok is not None


def get_recent_song_memories(redis_url: str, redis_token: str, limit: int = 5) -> List[Dict[str, str]]:
    """Mengambil 5 memori lagu & korus terakhir untuk disuapkan kepada Gemma 4 26B."""
    if not redis_url or not redis_token:
        return []

    raw_list = _execute_redis_command(redis_url, redis_token, ["LRANGE", RECENT_LIST_KEY, 0, limit - 1])
    if not raw_list or not isinstance(raw_list, list):
        return []

    memories = []
    for item in raw_list:
        try:
            parsed = json.loads(item)
            memories.append(parsed)
        except Exception:
            continue

    return memories