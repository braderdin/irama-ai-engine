#!/usr/bin/env python3
"""
FluidSynth SoundFont Audio Synthesizer & DSP Mastering Engine
Menyintesis muzik minus-one studio sebenar daripada fail MIDI SoundFont
dan mengadun trek vokal duet menggunakan Studio DSP.
"""

import os
import re
import tempfile
import subprocess
import numpy as np
import soundfile as sf
from pathlib import Path
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3

from src.midi_composer import create_rock_ballad_midi
from src.vocal_router import vocal_router, parse_vocal_sections, SECTION_MELODIC_PRESETS

PROJECT_ROOT = Path(__file__).resolve().parent.parent

# Laluan SoundFont Sistem Standard di Ubuntu / WSL
SOUNDFONT_PATHS = [
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/default.sf2",
    "/usr/share/soundfonts/default.sf2"
]


def find_system_soundfont() -> str:
    """Mencari fail SoundFont .sf2 di dalam sistem WSL."""
    for p in SOUNDFONT_PATHS:
        if os.path.exists(p):
            return p
    return ""


def parse_duration_to_seconds(duration_str: str, default_sec: int = 210) -> int:
    if not duration_str or ":" not in str(duration_str):
        return default_sec
    try:
        parts = str(duration_str).split(":")
        return int(parts[0]) * 60 + int(parts[1])
    except Exception:
        return default_sec


class AudioSynthesizer:
    def synthesize_song(self, song_data: dict, output_dir: Path) -> Path:
        title = song_data.get("title", "Irama AI Song")
        blueprint = song_data.get("director_blueprint", {})
        raw_lyrics = song_data.get("full_lyrics", "")

        bpm = blueprint.get("bpm", 80)
        target_duration = blueprint.get("target_duration", "3:30")
        duration_sec = parse_duration_to_seconds(target_duration, default_sec=210)
        sample_rate = 44100
        total_samples = duration_sec * sample_rate

        output_dir.mkdir(parents=True, exist_ok=True)
        clean_name = "".join([c if c.isalnum() else "_" for c in title.lower()])
        final_mp3 = output_dir / f"song_{clean_name}.mp3"

        with tempfile.TemporaryDirectory() as tmp_dir:
            tmp_midi = os.path.join(tmp_dir, "backing.mid")
            tmp_backing_wav = os.path.join(tmp_dir, "backing.wav")
            tmp_master_vocal_wav = os.path.join(tmp_dir, "master_vocal.wav")

            # 1. Bina Fail MIDI Multi-Trek
            print(f"🎼 [MIDI ENGINE] Mengarang fail notasi MIDI multi-trek ({duration_sec}s @ {bpm} BPM)...")
            create_rock_ballad_midi(tmp_midi, duration_sec=duration_sec, bpm=bpm)

            # 2. Render MIDI Menggunakan SoundFont Studio (FluidSynth)
            sf_path = find_system_soundfont()
            if sf_path:
                print(f"🎹 [SOUNDFONT ENGINE] Memainkan instrumen studio menggunakan '{Path(sf_path).name}'...")
                fluidsynth_cmd = [
                    "fluidsynth", "-ni", sf_path, tmp_midi,
                    "-F", tmp_backing_wav,
                    "-r", "44100"
                ]
                subprocess.run(fluidsynth_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                print("⚠️ [SOUNDFONT WARN]: Fail SoundFont tidak dijumpai, beralih ke mod sintesis pantas FFmpeg...")
                subprocess.run([
                    "ffmpeg", "-y", "-i", tmp_midi,
                    "-ar", "44100", "-ac", "2",
                    tmp_backing_wav
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # 3. Susun Vokal Berbilang Watak ke Garis Masa
            sections = parse_vocal_sections(raw_lyrics)
            print(f"🎙️  [VOCAL ENGINE] Menyusun {len(sections)} rangkap vokal duet...")

            vocal_master_buffer = np.zeros((total_samples, 2), dtype=np.float32)
            current_cursor_sample = int(12.0 * sample_rate) # Vokal bermula saat ke-12

            for idx, sec in enumerate(sections, start=1):
                sec_wav = Path(tmp_dir) / f"sec_{idx}.wav"
                vocal_router.render_section_vocal(sec, sec_wav)

                if sec_wav.exists():
                    audio_data, sr = sf.read(str(sec_wav), dtype="float32")
                    if audio_data.ndim == 1:
                        audio_data = np.column_stack((audio_data, audio_data))

                    sec_len = len(audio_data)
                    if current_cursor_sample + sec_len < total_samples:
                        vocal_master_buffer[current_cursor_sample:current_cursor_sample + sec_len] += audio_data
                        sec_type = sec["section_type"]
                        delay_after = SECTION_MELODIC_PRESETS.get(sec_type, {}).get("delay_after", 2.0)
                        current_cursor_sample += sec_len + int(delay_after * sample_rate)

            sf.write(tmp_master_vocal_wav, vocal_master_buffer, sample_rate)

            # 4. Adunan Akhir: Instrumen Studio + Vokal Duet + DSP Reverb
            print("🎚️  [AUDIO DSP] Mengadun trek instrumen SoundFont bersama vokal duet...")

            filter_complex = (
                "[0:a]volume=0.85,stereotools=mlev=0.9:slev=1.2[inst_wide];"
                "[1:a]highpass=f=100,"
                "equalizer=f=3000:t=q:w=1.2:g=3.0,"
                "compand=attacks=0.03:decays=0.2:points=-80/-80|-30/-15|0/-2:soft-knee=6,"
                "aecho=0.8:0.8:50|120:0.3|0.2,"
                "volume=2.0[vocal_wet];"
                "[inst_wide][vocal_wet]amix=inputs=2:duration=first:dropout_transition=3,"
                "alimiter=limit=0.95:attack=5:release=50[out]"
            )

            ffmpeg_cmd = [
                "ffmpeg", "-y",
                "-i", tmp_backing_wav,
                "-i", tmp_master_vocal_wav,
                "-filter_complex", filter_complex,
                "-map", "[out]",
                "-ac", "2",
                "-b:a", "256k",
                str(final_mp3)
            ]

            result = subprocess.run(ffmpeg_cmd, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True)
            if result.returncode != 0:
                print(f"⚠️ [FFMPEG ERROR]: {result.stderr}")
                raise RuntimeError("Gagal mengadun audio melalui FFmpeg.")

        # 5. Tulis Metadata ID3
        try:
            audio = MP3(str(final_mp3), ID3=EasyID3)
            audio["title"] = title
            audio["artist"] = "Irama AI Studio (MIDI SoundFont Duet)"
            audio["album"] = "Irama AI Studio Vol. 1"
            audio["genre"] = song_data.get("genre", "Malay Rock Duet Ballad")
            audio["date"] = "2026"
            audio.save()
        except Exception as e:
            print(f"⚠️ [ID3 TAG WARN]: {e}")

        return final_mp3


audio_synthesizer = AudioSynthesizer()