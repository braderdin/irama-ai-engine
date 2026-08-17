#!/usr/bin/env python3
"""
Upstash Vector DB Engine - Irama AI Lyrics Semantic Deduplication
Mengesan kemiripan semantik lirik (>90% persamaan dalam 7 hari) bersama metadata korus penuh.
"""

import os
import re
import time
import hashlib
import requests
from typing import Optional, Dict, Any
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()

VECTOR_ID_PREFIX = "irama_lyric_"


def _generate_vector_id(title: str, text: str) -> str:
    """Membina ID unik vektor bagi setiap lirik lagu."""
    raw = f"{title}_{text[:100]}"
    return f"{VECTOR_ID_PREFIX}{hashlib.md5(raw.encode('utf-8')).hexdigest()}"


def _extract_chorus_for_vector(lyrics: str) -> str:
    """Mengekstrak rangkap korus untuk metadata vektor."""
    match = re.search(r'\[Chorus[^\]]*\]\s*([\s\S]*?)(?=\n\s*\[|\Z)', lyrics, flags=re.IGNORECASE)
    if match:
        return match.group(1).strip()
    return lyrics[:200].strip()


def is_similar_lyrics_posted(
    vector_url: str,
    vector_token: str,
    lyrics_text: str,
    similarity_threshold: float = 0.90,
    window_days: int = 7
) -> bool:
    """
    Menyemak sama ada lirik yang baru dijana mempunyai kemiripan semantik >= 90%
    dengan lirik yang pernah dicipta dalam tempoh 7 hari.
    """
    if not vector_url or not vector_token or not lyrics_text or len(lyrics_text.strip()) < 50:
        return False

    url = f"{vector_url.rstrip('/')}/query-data"
    headers = {
        "Authorization": f"Bearer {vector_token}",
        "Content-Type": "application/json"
    }

    # Query menggunakan 1200 aksara terawal lirik (Korus & Rangkap Utama)
    query_payload = {
        "data": lyrics_text[:1200],
        "topK": 3,
        "includeMetadata": True,
        "includeVectors": False
    }

    current_timestamp = int(time.time())
    cutoff_time = current_timestamp - (window_days * 86400)

    try:
        res = requests.post(url, json=query_payload, headers=headers, timeout=12)
        if res.status_code == 200:
            results = res.json().get("result", [])
            for match in results:
                vector_id = str(match.get("id", ""))
                if not vector_id.startswith(VECTOR_ID_PREFIX):
                    continue

                score = float(match.get("score", 0.0))
                metadata = match.get("metadata", {}) or {}
                created_at = int(metadata.get("created_at_ts", current_timestamp))

                if score >= similarity_threshold and created_at >= cutoff_time:
                    matched_title = metadata.get("title", "Lagu Lama")
                    print(f"⚠️ [VECTOR MATCH] Lirik dikesan mirip {score*100:.1f}% dengan lagu '{matched_title}' (< 7 Hari).")
                    return True

    except Exception as e:
        print(f"⚠️ [VECTOR QUERY WARN]: {e}")

    return False


def mark_lyrics_vector_posted(
    vector_url: str,
    vector_token: str,
    title: str,
    genre: str,
    lyrics_text: str
) -> bool:
    """Menyimpan embedding lirik lagu ke Upstash Vector DB bersama korus dan metadata tarikh."""
    if not vector_url or not vector_token or not lyrics_text:
        return False

    url = f"{vector_url.rstrip('/')}/upsert-data"
    headers = {
        "Authorization": f"Bearer {vector_token}",
        "Content-Type": "application/json"
    }

    vector_id = _generate_vector_id(title, lyrics_text)
    current_time = int(time.time())
    chorus_snippet = _extract_chorus_for_vector(lyrics_text)

    payload = {
        "id": vector_id,
        "data": lyrics_text[:1800],
        "metadata": {
            "title": title,
            "genre": genre,
            "chorus_snippet": chorus_snippet[:250],
            "type": "irama_song_lyrics",
            "created_at_ts": current_time,
            "created_at_str": time.strftime("%Y-%m-%d %H:%M:%S")
        }
    }

    try:
        res = requests.post(url, json=payload, headers=headers, timeout=12)
        if res.status_code == 200:
            return True
        else:
            print(f"⚠️ [VECTOR UPSERT WARN]: HTTP {res.status_code} - {res.text}")
    except Exception as e:
        print(f"⚠️ [VECTOR UPSERT ERROR]: {e}")

    return False