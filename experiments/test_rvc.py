#!/usr/bin/env python3
"""
Test RVC Voice Conversion Engine (Malay Voices)
Menguji pertukaran audio vokal ke model suara_lelaki_1 & suara_wanita_1.
"""

import os
import asyncio
import tempfile
import subprocess
from pathlib import Path
import edge_tts
from infer_rvc_python import BaseLoader

PROJECT_ROOT = Path(__file__).resolve().parent.parent
MODELS_DIR = PROJECT_ROOT / "models" / "rvc"
OUTPUT_DIR = PROJECT_ROOT / "output"
OUTPUT_DIR.mkdir(exist_ok=True)

# Laluan Model
MALE_PTH = str(MODELS_DIR / "suara_lelaki_1.pth")
MALE_INDEX = str(MODELS_DIR / "suara_lelaki_1.index")
FEMALE_PTH = str(MODELS_DIR / "suara_wanita_1.pth")
FEMALE_INDEX = str(MODELS_DIR / "suara_wanita_1.index")


async def generate_raw_tts(text: str, voice: str, output_path: str):
    """Menjana audio sebutan asas."""
    communicate = edge_tts.Communicate(text=text, voice=voice, rate="-2%")
    await communicate.save(output_path)


def run_test():
    print("\n" + "=" * 65)
    print("🎙️  [RVC TEST] MEMULAKAN UJIAN PERTUKARAN SUARA WATAK MELAYU")
    print("=" * 65)

    # 1. Inisialisasi Enjin RVC (Guna GPU GTX 1650)
    print("\n⚙️  Memuatkan enjin RVC ke GPU NVIDIA...")
    converter = BaseLoader(only_cpu=False)

    # Konfigurasi Model Lelaki
    converter.apply_conf(
        tag="lelaki",
        file_model=MALE_PTH,
        pitch_algo="rmvpe",
        pitch_lvl=0,
        file_index=MALE_INDEX,
        index_influence=0.75,
        envelope_ratio=0.25,
        consonant_breath_protection=0.5
    )

    # Konfigurasi Model Wanita
    converter.apply_conf(
        tag="wanita",
        file_model=FEMALE_PTH,
        pitch_algo="rmvpe",
        pitch_lvl=0,
        file_index=FEMALE_INDEX,
        index_influence=0.75,
        envelope_ratio=0.25,
        consonant_breath_protection=0.5
    )

    with tempfile.TemporaryDirectory() as tmp_dir:
        raw_male_mp3 = os.path.join(tmp_dir, "raw_male.mp3")
        raw_male_wav = os.path.join(tmp_dir, "raw_male.wav")
        raw_female_mp3 = os.path.join(tmp_dir, "raw_female.mp3")
        raw_female_wav = os.path.join(tmp_dir, "raw_female.wav")

        out_male_wav = OUTPUT_DIR / "test_suara_lelaki_rvc.wav"
        out_female_wav = OUTPUT_DIR / "test_suara_wanita_rvc.wav"

        # 2. Ujian Suara Lelaki
        lirik_lelaki = "Langkah bermula di padang yang luas, mencari makna di jiwa yang lemas."
        print(f"\n🗣️  [1/2] Menjana & menukar vokal lelaki...")
        print(f"    Teks: \"{lirik_lelaki}\"")
        asyncio.run(generate_raw_tts(lirik_lelaki, "ms-MY-OsmanNeural", raw_male_mp3))
        
        # Tukar ke WAV 44.1kHz
        subprocess.run(["ffmpeg", "-y", "-i", raw_male_mp3, "-ar", "44100", "-ac", "1", raw_male_wav],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # Proses RVC
        res_m = converter(raw_male_wav, "lelaki")
        subprocess.run(["ffmpeg", "-y", "-i", res_m[0], "-ar", "44100", "-ac", "2", str(out_male_wav)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"    ✅ Siap: {out_male_wav}")

        # 3. Ujian Suara Wanita
        lirik_wanita = "Di sini aku menanti khabar, mengharap sinar di langit yang lebar."
        print(f"\n🗣️  [2/2] Menjana & menukar vokal wanita...")
        print(f"    Teks: \"{lirik_wanita}\"")
        asyncio.run(generate_raw_tts(lirik_wanita, "ms-MY-YasminNeural", raw_female_mp3))
        
        subprocess.run(["ffmpeg", "-y", "-i", raw_female_mp3, "-ar", "44100", "-ac", "1", raw_female_wav],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        
        # Proses RVC
        res_f = converter(raw_female_wav, "wanita")
        subprocess.run(["ffmpeg", "-y", "-i", res_f[0], "-ar", "44100", "-ac", "2", str(out_female_wav)],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        print(f"    ✅ Siap: {out_female_wav}")

    print("\n" + "=" * 65)
    print("🎉 UJIAN SELESAI! Sila dengar kedua-dua fail di folder 'output/':")
    print(f"1. {out_male_wav}")
    print(f"2. {out_female_wav}")
    print("=" * 65 + "\n")


if __name__ == "__main__":
    run_test()