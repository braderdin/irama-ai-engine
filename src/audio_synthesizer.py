#!/usr/bin/env python3
"""
Audio Synthesizer & Mixing Engine
Menggabungkan trek instrumental SoundFont bersama vokal nyanyian melodi.
"""

import os
import tempfile
import subprocess
import numpy as np
import soundfile as sf
from pathlib import Path
from mutagen.easyid3 import EasyID3
from mutagen.mp3 import MP3

from src.midi_composer import create_rock_ballad_midi
from src.vocal_router import vocal_router, clean_and_parse_lyrics

SOUNDFONT_PATHS = [
    "/usr/share/sounds/sf2/FluidR3_GM.sf2",
    "/usr/share/sounds/sf2/default.sf2",
    "/usr/share/soundfonts/default.sf2"
]


def find_system_soundfont() -> str:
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
        key = blueprint.get("key_signature", "Am")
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

            # 1. Karang Fail MIDI Multi-Trek
            print(f"🎼 [MIDI ENGINE] Mengarang susunan muzik ({duration_sec}s @ {bpm} BPM | Key: {key})...")
            create_rock_ballad_midi(tmp_midi, duration_sec=duration_sec, bpm=bpm)

            # 2. Mainkan Instrumen SoundFont
            sf_path = find_system_soundfont()
            if sf_path:
                print(f"🎹 [SOUNDFONT ENGINE] Memainkan trek instrumental...")
                subprocess.run([
                    "fluidsynth", "-ni", sf_path, tmp_midi,
                    "-F", tmp_backing_wav, "-r", "44100"
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            else:
                subprocess.run([
                    "ffmpeg", "-y", "-i", tmp_midi,
                    "-ar", "44100", "-ac", "2", tmp_backing_wav
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            # 3. Tapis Lirik & Jana Vokal Nyanyian Melodi
            sections = clean_and_parse_lyrics(raw_lyrics)
            print(f"🎙️  [MELODIC SINGING ENGINE] Menyusun {len(sections)} rangkap vokal bernada melodi...")

            vocal_master_buffer = np.zeros((total_samples, 2), dtype=np.float32)
            current_cursor_sample = int(12.0 * sample_rate)

            for idx, sec in enumerate(sections, start=1):
                sec_wav = Path(tmp_dir) / f"sec_{idx}.wav"
                vocal_router.render_section_vocal(sec, sec_wav, key=key)

                if sec_wav.exists():
                    audio_data, sr = sf.read(str(sec_wav), dtype="float32")
                    if audio_data.ndim == 1:
                        audio_data = np.column_stack((audio_data, audio_data))

                    sec_len = len(audio_data)
                    if current_cursor_sample + sec_len < total_samples:
                        vocal_master_buffer[current_cursor_sample:current_cursor_sample + sec_len] += audio_data
                        current_cursor_sample += sec_len + int(2.0 * sample_rate)

            sf.write(tmp_master_vocal_wav, vocal_master_buffer, sample_rate)

            # 4. DSP Mastering (Adunan Rock Band + Vokal Studio)
            print("🎚️  [AUDIO DSP] Mengadun vokal nyanyian bersama rock backing track...")
            filter_complex = (
                "[0:a]volume=0.80,stereotools=mlev=0.85:slev=1.15[inst_wide];"
                "[1:a]highpass=f=120,equalizer=f=3200:t=q:w=1.2:g=3.5,"
                "compand=attacks=0.02:decays=0.15:points=-80/-80|-30/-12|0/-1:soft-knee=6,"
                "aecho=0.8:0.7:60|140:0.3|0.2,volume=2.2[vocal_wet];"
                "[inst_wide][vocal_wet]amix=inputs=2:duration=first:dropout_transition=3,"
                "alimiter=limit=0.95:attack=5:release=50[out]"
            )

            subprocess.run([
                "ffmpeg", "-y",
                "-i", tmp_backing_wav,
                "-i", tmp_master_vocal_wav,
                "-filter_complex", filter_complex,
                "-map", "[out]",
                "-ac", "2",
                "-b:a", "256k",
                str(final_mp3)
            ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # 5. Metadata ID3
        try:
            audio = MP3(str(final_mp3), ID3=EasyID3)
            audio["title"] = title
            audio["artist"] = "Irama AI Melodic Engine"
            audio["album"] = "Irama AI Studio Vol. 1"
            audio["genre"] = song_data.get("genre", "90s Malay Rock Duet")
            audio["date"] = "2026"
            audio.save()
        except Exception:
            pass

        return final_mp3


audio_synthesizer = AudioSynthesizer()