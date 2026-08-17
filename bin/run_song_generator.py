#!/usr/bin/env python3
"""
Irama AI Engine - Full Pipeline with Auto-Retry & Live Terminal Inspection
Dilengkapi Gelung Auto-Retry (Max 5 Attempts), Maklum Balas Vektor Dinamik,
dan Paparan Visual Lirik Penuh di Terminal.
"""

import os
import sys
import json
import time
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

# Muat tetapan .env.local
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()

from src.lyricist_ai import lyricist_engine
from src.director_ai import director_engine
from src.arranger_ai import arranger_engine
from src.audio_synthesizer import audio_synthesizer
from src.redis_db import is_song_title_posted, mark_song_posted, get_recent_song_memories
from src.vector_db import is_similar_lyrics_posted, mark_lyrics_vector_posted


def print_section_divider(title: str, symbol: str = "="):
    print("\n" + symbol * 75)
    print(title)
    print(symbol * 75)


def run_pipeline(genre: str, mood: str, theme: str, max_retries: int = 5):
    print_section_divider("🎵 [IRAMA AI ENGINE] MEMULAKAN PRODUKSI LAGU BAHARU")

    # Membaca kelayakan Upstash
    redis_url = os.getenv("UPSTASH_REDIS_REST_URL", "").strip()
    redis_token = os.getenv("UPSTASH_REDIS_REST_TOKEN", "").strip()
    vector_url = os.getenv("UPSTASH_VECTOR_REST_URL", "").strip()
    vector_token = os.getenv("UPSTASH_VECTOR_REST_TOKEN", "").strip()

    # 1. Ambil 5 Memori Lagu Terakhir dari Redis
    recent_memories = []
    if redis_url and redis_token:
        print("\n🧠 [STEP 1] Menarik 5 memori karya terdahulu dari Upstash Redis...")
        recent_memories = get_recent_song_memories(redis_url, redis_token, limit=5)
        print(f"✅ {len(recent_memories)} memori karya dimuatkan.")

    # 2. Jana 10 Cadangan Tajuk Lagu Melalui Gemma 4 26B
    print(f"\n💡 [STEP 2] Gemma 4 26B menjana 10 cadangan tajuk baharu untuk genre '{genre}'...")
    candidate_titles = lyricist_engine.generate_candidate_titles(
        genre=genre,
        mood=mood,
        previous_memories=recent_memories
    )
    print(f"📋 Calon Tajuk: {candidate_titles}")

    # Tapis calon tajuk bebas duplikasi 7 hari
    valid_titles = []
    for candidate in candidate_titles:
        if redis_url and redis_token and is_song_title_posted(redis_url, redis_token, candidate):
            continue
        valid_titles.append(candidate)

    if not valid_titles:
        valid_titles = [f"{t} (Variasi {int(time.time()) % 1000})" for t in candidate_titles[:5]]

    print(f"🎯 {len(valid_titles)} tajuk lulus tapisan Redis.")

    # 3. Gelung Penjanaan Lirik & Semakan Vector DB (Auto-Retry Loop)
    selected_title = None
    final_lyrics = None
    rejected_feedback = None

    for attempt in range(1, max_retries + 1):
        # Ambil tajuk mengikut giliran cubaan
        current_title = valid_titles[(attempt - 1) % len(valid_titles)]
        print_section_divider(f"✍️  [CUBAAN {attempt}/{max_retries}] Menjana Lirik untuk: \"{current_title}\"", symbol="-")

        if rejected_feedback:
            print(f"🔄 [FEEDBACK LOOP AKTIF]: Mengarahkan Gemma mengubah sudut cerita & rima...")

        # Jana lirik
        lyrics = lyricist_engine.generate_lyrics(
            title=current_title,
            genre=genre,
            mood=mood,
            theme=theme,
            previous_memories=recent_memories,
            rejected_feedback=rejected_feedback
        )

        # Cetak teks lirik terus ke terminal untuk semakan visual
        print("\n📜 ════════════════════ [TEKS LIRIK PENUH DIJANA GEMMA 4] ════════════════════")
        print(lyrics)
        print("═══════════════════════════════════════════════════════════════════════════════\n")

        # Semakan Vector DB
        if vector_url and vector_token:
            print("🔍 Menyemak kemiripan semantik lirik di Upstash Vector DB...")
            is_duplicate = is_similar_lyrics_posted(
                vector_url=vector_url,
                vector_token=vector_token,
                lyrics_text=lyrics,
                similarity_threshold=0.90,
                window_days=7
            )

            if is_duplicate:
                print(f"⚠️ [DITOLAK - ATTEMPT {attempt}] Lirik terlalu mirip (>90%) dengan arkib lama. Mengulang dengan tajuk & plot berbeza...")
                rejected_feedback = f"Lirik '{current_title}' dikesan mirip >90% dengan lagu lalu. Wajib tukar rima korus dan perbendaharaan kata."
                time.sleep(1.5)
                continue

        # Jika lulus tapisan
        print("✅ [LULUS TAPISAN] Lirik unik, segar, dan melepasi semakan Vector DB!")
        selected_title = current_title
        final_lyrics = lyrics
        break

    if not final_lyrics:
        print(f"\n❌ [ABORT] Gagal menjana lirik unik selepas {max_retries} cubaan. Sila ubah tema asas.")
        return

    # 4. Rangka Pelan Struktur (Nemotron Nano Omni)
    print_section_divider("🎼 [STEP 5] Nemotron Nano Omni merangka pelan struktur audio", symbol="-")
    director_plan = director_engine.analyze_and_direct(genre=genre, mood=mood, lyrics=final_lyrics)
    
    print("📋 [DIRECTOR BLUEPRINT]:")
    print(f"   • Durasi Sasaran: {director_plan.get('target_duration', '3:30')}")
    print(f"   • BPM           : {director_plan.get('bpm', 80)}")
    print(f"   • Skala Nada    : {director_plan.get('key_signature', 'Em')}")
    print(f"   • Gaya Vokal    : {director_plan.get('vocal_style', 'Duet Ballad')}")
    print(f"   • Instrumen     : {', '.join(director_plan.get('instrumentation', []))}")

    # 5. Format Audio Prompt (Nemotron 3.5 Lightning)
    print_section_divider("⚡ [STEP 6] Nemotron 3.5 Lightning menyusun Audio Prompt", symbol="-")
    audio_prompt = arranger_engine.generate_music_prompt(genre=genre, mood=mood, director_plan=director_plan)
    print(f"🎧 [AUDIO PROMPT]: \"{audio_prompt}\"")

    # 6. Simpan Cetak Biru JSON
    output_payload = {
        "title": selected_title,
        "genre": genre,
        "mood": mood,
        "theme": theme,
        "audio_synthesis_prompt": audio_prompt,
        "director_blueprint": director_plan,
        "full_lyrics": final_lyrics,
        "created_at": time.strftime("%Y-%m-%d %H:%M:%S")
    }

    data_dir = PROJECT_ROOT / "data"
    data_dir.mkdir(exist_ok=True)
    clean_filename = "".join([c if c.isalnum() else "_" for c in selected_title.lower()])
    json_path = data_dir / f"song_{clean_filename}.json"

    with open(json_path, "w", encoding="utf-8") as f:
        json.dump(output_payload, f, ensure_ascii=False, indent=2)

    # 7. Render MP3 ke output/ dengan Studio DSP
    output_dir = PROJECT_ROOT / "output"
    print_section_divider(f"🎛️  [STEP 7] Menjana fail fizikal MP3 ke folder: '{output_dir.name}/'", symbol="-")
    mp3_path = audio_synthesizer.synthesize_song(output_payload, output_dir=output_dir)

    # 8. Rekod ke Redis & Vector DB
    if redis_url and redis_token:
        print("\n💾 [STEP 8] Merekodkan tajuk & korus baharu ke Upstash Redis (TTL 7 Hari)...")
        mark_song_posted(
            redis_url=redis_url,
            redis_token=redis_token,
            title=selected_title,
            genre=genre,
            full_lyrics=final_lyrics,
            ttl_seconds=604800
        )

    if vector_url and vector_token:
        print("💾 Menyimpan vektor embedding lirik baharu ke Upstash Vector DB...")
        mark_lyrics_vector_posted(
            vector_url=vector_url,
            vector_token=vector_token,
            title=selected_title,
            genre=genre,
            lyrics_text=final_lyrics
        )

    print_section_divider("🎉 KESELURUHAN PRODUKSI SELESAI DENGAN JAYANYA!")
    print(f"🎵 Tajuk Lagu Terhasil: \"{selected_title}\"")
    print(f"📁 Lokasi Fail MP3    : {mp3_path}")
    print(f"📄 Lokasi Fail JSON   : {json_path}")
    print("=" * 75 + "\n")


if __name__ == "__main__":
    song_genre = "90s Malay Rock Duet Ballad"
    song_mood = "Syahdu, Romantis, Bertenaga di Chorus"
    song_theme = "Kisah dua jiwa yang terpisah jarak namun disatukan oleh kesetiaan dan rindu abadi"

    run_pipeline(genre=song_genre, mood=song_mood, theme=song_theme, max_retries=5)