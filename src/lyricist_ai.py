#!/usr/bin/env python3
"""
Lyricist AI Persona (Gemma 4 26B) - High-Diversity & Memory-Aware Edition
Sasterawan & Penulis Lirik Melayu Tulen dengan Sistem Duet, 40 Seed,
Sub-Plot Dinamik, dan Integrasi Maklum Balas Vektor Anti-Duplikasi.
"""

import os
import re
import random
import requests
from typing import Optional, List, Dict
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()

# 40 Seed Tajuk Lagu Pelbagai Variasi Budaya & Metafora Melayu
MALAY_SONG_SEEDS = [
    "Bayangan Rindu di Lembah Gemas", "Bicara Hati di Hujung Senja",
    "Gerimis Mengundang Memori", "Gelora Jiwa yang Terluka",
    "Langkah Terhenti di Persimpangan", "Mahligai Kasih yang Hancur",
    "Suara Angin Malam Sepi", "Titian Asmara yang Retak",
    "Menggapai Bintang di Gelap Gelita", "Sumpah Setia di Bawah Purnama",
    "Bunga Hati Layu di Taman", "Melodi Syahdu Kota Usang",
    "Rintihan Jiwa yang Terpasung", "Perjalanan Menuju Ketenangan",
    "Jejak Semalam yang Hilang", "Ombak Rindu di Pantai Sepi",
    "Sirna Kasih Bersama Waktu", "Nyanyian Kalbu sang Pengelana",
    "Pelangi di Balik Awan Kelabu", "Jeritan Batin dalam Sunyi",
    "Menanti Fajar di Ufuk Timur", "Terperangkap dalam Kenangan",
    "Denting Gitar Pemecah Hening", "Rahsia Hati sang Perindu",
    "Sayap Patah Mengharap Terbang", "Sandiwara Cinta Tak Bertepi",
    "Tabir Malam Menutup Duka", "Hujan Emas di Negeri Asing",
    "Di Bawah Lembayung Senja", "Semarak Jiwa Pejuang Cinta",
    "Lembah Sunyi Seribu Janji", "Terlerai Ikatan Kasih Abadi",
    "Dendam Kasih sang Pujangga", "Meniti Hari Tanpa Bayangmu",
    "Gemersik Daun Membawa Rindu", "Cinta Terpendam Sepanjang Hayat",
    "Pelabuhan Hati yang Hilang", "Melakar Impian di Kanvas Usang",
    "Mengukir Nama di Batu Bersurat", "Kembali ke Lembah Kedamaian"
]

# Variasi Sudut Cerita (Sub-Plot Injections) bagi memecahkan persamaan semantik Vector
DIVERSE_THEME_ANGLES = [
    "Pertemuan semula dua insan di sebuah stesen kereta api lama setelah bertahun terpisah.",
    "Perasaan sepi seorang perantau di tengah deru kesibukan kota raya pada dinihari.",
    "Keinsafan diri menatap lautan bergelora sambil melepaskan duka masa silam.",
    "Kesetiaan seorang kekasih yang setia menanti kepulangan pejuang di pelabuhan usang.",
    "Dialog batin antara dua hati yang saling mencintai namun terhalang darjat dan takdir.",
    "Memori manis di desa kelahiran yang kini hanya tinggal runtuhan dan kenangan.",
    "Perjalanan seorang musafir mencari erti ketenangan dan cahaya keredaan Ilahi."
]

MALAY_ANCHOR_WORDS = {
    "yang", "dan", "di", "ke", "hati", "jiwa", "cinta", "rindu",
    "bayang", "malam", "sepi", "kasih", "bila", "rasa", "tak", "ada",
    "hidup", "mimpi", "sayang", "abadi", "terbang", "hancur", "pergi"
}


def clean_lyrics_output(text: str) -> str:
    """Membersihkan token LLM, simbol rosak, dan mukadimah AI."""
    if not text:
        return ""

    text = re.sub(r'<pad>|<unk>|<s>|</s>|\[PAD\]|\[UNK\]|<\|.*?\|>', '', text, flags=re.IGNORECASE)
    text = re.sub(r'(?i)^\s*(?:ini\s*lirik|lirik\s*lagu|berikut\s*ialah)[^\n]*\n+', '', text)
    text = re.sub(r'```(?:markdown|text)?', '', text)
    text = re.sub(r'```', '', text)

    lines = [line.strip() for line in text.splitlines()]
    return "\n".join([line for line in lines if line]).strip()


def is_valid_lyrics(text: str) -> bool:
    """Memastikan lirik mengandungi perkataan asas Melayu dan struktur yang sah."""
    if not text or len(text.strip()) < 120:
        return False
    
    words = [w.lower() for w in re.findall(r'\b[a-zA-Z]+\b', text)]
    unique_words = set(words)
    matching_anchors = unique_words.intersection(MALAY_ANCHOR_WORDS)
    
    return len(matching_anchors) >= 2


class LyricistAI:
    def __init__(self):
        self.base_url = (os.getenv("OPENROUTER_BASE_URL") or "https://openrouter.ai/api/v1").strip().rstrip("/")
        self.model = (os.getenv("OPENROUTER_MODEL-01") or os.getenv("OPENROUTER_MODEL_01") or "").strip()
        self.api_key = os.getenv("OPENROUTER_API_KEY", "").strip()

    def generate_candidate_titles(
        self,
        genre: str,
        mood: str,
        previous_memories: Optional[List[Dict[str, str]]] = None
    ) -> List[str]:
        """Gemma 4 26B menjana 10 cadangan tajuk lagu unik berbahasa Melayu."""
        sample_seeds = random.sample(MALAY_SONG_SEEDS, 5)
        seed_samples_str = "\n".join([f"- {s}" for s in sample_seeds])

        memory_context = ""
        if previous_memories and len(previous_memories) > 0:
            formatted_mems = "\n".join([f"- {m.get('title')}" for m in previous_memories[:5]])
            memory_context = f"\nTAJUK LEPAS (DILARANG ULANG ATAU TIRU):\n{formatted_mems}\n"

        if not self.api_key or not self.model:
            return random.sample(MALAY_SONG_SEEDS, 10)

        system_prompt = f"""
Anda ialah seorang komposer dan pencipta tajuk lagu tersohor di Malaysia.
Tugas anda adalah menjana TEPAT 10 cadangan tajuk lagu Bahasa Melayu yang puitis, segar, berjiwa, dan menepati genre {genre}.

CONTOH GAYA TAJUK:
{seed_samples_str}
{memory_context}
SYARAT FORMAT (SANGAT KETAT):
1. Berikan TEPAT 10 tajuk lagu dalam format senarai bernombor (1. Tajuk Satu, 2. Tajuk Dua, ... 10. Tajuk Sepuluh).
2. WAJIB 100% Bahasa Melayu tulen.
3. DILARANG sebarang mukadimah, ulasan, atau teks penerangan.
"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8",
            "HTTP-Referer": "https://github.com/braderdin/irama-ai-engine",
            "X-Title": "Irama AI Title Crafter",
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt.strip()},
                {"role": "user", "content": f"Jana 10 cadangan tajuk lagu baharu untuk genre '{genre}' dengan mood '{mood}'."}
            ],
            "temperature": 0.85,
            "max_tokens": 300
        }

        try:
            res = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=25)
            res.encoding = "utf-8"
            if res.status_code == 200:
                data = res.json()
                if "choices" in data and len(data["choices"]) > 0:
                    raw_text = data["choices"][0]["message"]["content"].strip()
                    lines = raw_text.splitlines()
                    extracted_titles = []
                    for line in lines:
                        clean_line = re.sub(r'^\d+[\.\)\-]\s*', '', line).strip().strip('"').strip("'")
                        if len(clean_line) >= 4 and not clean_line.lower().startswith(("here", "tajuk", "cadangan")):
                            extracted_titles.append(clean_line)
                    if len(extracted_titles) >= 5:
                        return extracted_titles[:10]
        except Exception as e:
            print(f"⚠️ [Title Gen AI Warn]: {e}")

        return random.sample(MALAY_SONG_SEEDS, 10)

    def generate_lyrics(
        self,
        title: str,
        genre: str,
        mood: str,
        theme: str,
        previous_memories: Optional[List[Dict[str, str]]] = None,
        rejected_feedback: Optional[str] = None
    ) -> str:
        """
        Menjana lirik lagu lengkap berformat duet & solo bertag watak.
        Dilengkapi arahan penolakan klise (rejected_feedback) untuk mengelak persamaan semantik.
        """
        if not self.api_key or not self.model:
            return "RALAT: Konfigurasi API atau Model 01 tidak lengkap."

        # Pilih sudut metafora visual secara rawak untuk menjamin kepelbagaian vektor
        selected_angle = random.choice(DIVERSE_THEME_ANGLES)

        memory_context = ""
        if previous_memories and len(previous_memories) > 0:
            formatted_mems = "\n".join([
                f"- Tajuk '{m.get('title')}': {m.get('summary', '')[:100]}..."
                for m in previous_memories[:5]
            ])
            memory_context = f"""
INGATAN KARYA LEPAS (DILARANG TIRU TEMA / PERKATAAN SAMA):
{formatted_mems}
"""

        feedback_instruction = ""
        if rejected_feedback:
            feedback_instruction = f"""
AMARAN PENTING (PERCUBAAN ULANGAN):
Lirik sebelum ini DITOLAK kerana: {rejected_feedback}
Sila gunakan metafora BAHARU, perkataan rima berbeza, dan elakkan jalan cerita klise!
"""

        system_prompt = f"""
Anda ialah seorang sasterawan, komposer, dan penulis lirik tersohor di Malaysia yang mahir menggubah lirik lagu puitis, berima indah, dan menusuk kalbu.
{memory_context}
{feedback_instruction}
SUDUT PENCERITAAN KHUSUS LAGU INI:
"{selected_angle}"

PANDUAN PENULISAN LIRIK DUET & SOLO (SANGAT KETAT):
1. BAHASA: 100% Bahasa Melayu tulen & sastera puitis. DILARANG menggunakan slanga rojak atau bahasa luar.
2. STRUKTUR LIRIK & TAG WATAK (Wajib gunakan tag spesifik ini):
   [Intro]
   [Verse 1 (Lelaki)]
   [Pre-Chorus (Lelaki)]
   [Chorus (Duet Bersama)]
   [Verse 2 (Wanita)]
   [Pre-Chorus (Wanita)]
   [Chorus (Duet Bersama)]
   [Bridge (Duet Bersahutan)]
   [Chorus (Duet Harmoni)]
   [Outro]
3. RIMA & KETUKAN: Setiap baris mesti mempunyai rima hujung (a-a-b-b atau a-b-a-b) yang tersusun rapi mengikut irama lagu.
4. HANYA keluarkan teks lirik bersama tag bahagian lagu tanpa sebarang ulasan sistem.
"""

        user_prompt = f"""
Tajuk Lagu: {title}
Genre: {genre}
Mood / Emosi: {mood}
Tema Asas: {theme}

Sila tuliskan lirik lagu duet penuh sekarang:
"""

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json; charset=utf-8",
            "HTTP-Referer": "https://github.com/braderdin/irama-ai-engine",
            "X-Title": "Irama AI Lyricist Engine",
        }
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt.strip()},
                {"role": "user", "content": user_prompt.strip()}
            ],
            "temperature": 0.80,
            "max_tokens": 1200
        }

        for attempt in range(2):
            try:
                res = requests.post(f"{self.base_url}/chat/completions", headers=headers, json=payload, timeout=40)
                res.encoding = "utf-8"
                if res.status_code == 200:
                    data = res.json()
                    if "choices" in data and len(data["choices"]) > 0:
                        raw_content = data["choices"][0]["message"]["content"].strip()
                        cleaned = clean_lyrics_output(raw_content)
                        if is_valid_lyrics(cleaned):
                            return cleaned
            except Exception as e:
                print(f"⚠️ [Lyricist AI Attempt {attempt+1} Warn]: {e}")

        return (
            f"[Intro]\n(Petikan melodi {genre} bermula...)\n\n"
            f"[Verse 1 (Lelaki)]\nLembayung senja melakar duka semalam\nLangkah terhenti mencari sinar harapan\n\n"
            f"[Verse 2 (Wanita)]\nWalau gelora melanda jiwa yang kelam\nJanji setiaku takkan pernah tenggelam\n\n"
            f"[Chorus (Duet Bersama)]\nBiar takdir memisahkan raga kita\nKasih abadi tetap mekar bercahaya\n\n"
            f"[Outro]\n(Melodi perlahan pudar...)"
        )


lyricist_engine = LyricistAI()