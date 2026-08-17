#!/usr/bin/env python3
"""
Vocal Router Engine with Strict 44.1kHz Resampling
Menguruskan pemilihan suara duet dan memastikan output audio dikunci pada standard 44100 Hz.
"""

import os
import re
import asyncio
import tempfile
import subprocess
from typing import List, Dict
from pathlib import Path
from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parent.parent
env_local = PROJECT_ROOT / ".env.local"
if env_local.exists():
    load_dotenv(dotenv_path=env_local)
else:
    load_dotenv()

import edge_tts

VOICE_MALE = "ms-MY-OsmanNeural"
VOICE_FEMALE = "ms-MY-YasminNeural"

SECTION_MELODIC_PRESETS = {
    "intro": {"rate": "-4%", "pitch": "-1Hz", "delay_after": 2.5},
    "verse": {"rate": "-2%", "pitch": "+0Hz", "delay_after": 2.0},
    "pre-chorus": {"rate": "+0%", "pitch": "+2Hz", "delay_after": 1.5},
    "chorus": {"rate": "+0%", "pitch": "+3Hz", "delay_after": 2.0},
    "bridge": {"rate": "-2%", "pitch": "+2Hz", "delay_after": 2.5},
    "outro": {"rate": "-6%", "pitch": "-2Hz", "delay_after": 3.0}
}


def parse_vocal_sections(raw_lyrics: str) -> List[Dict[str, str]]:
    """Menganalisis lirik dan membahagikan rangkap mengikut jenis vokal."""
    sections = []
    current_tag = "Verse"
    current_singer = "male"
    current_lines = []

    for line in raw_lyrics.splitlines():
        line = line.strip()
        if not line:
            continue

        tag_match = re.match(r'^\[(.*?)\]$', line)
        if tag_match:
            if current_lines:
                sections.append({
                    "section_type": _detect_section_type(current_tag),
                    "singer": current_singer,
                    "tag_name": current_tag,
                    "text": "\n".join(current_lines)
                })
                current_lines = []

            current_tag = tag_match.group(1)
            current_singer = _detect_singer(current_tag, fallback_idx=len(sections))
            continue

        clean_text = re.sub(r'\(.*?\)', '', line).strip()
        if clean_text:
            current_lines.append(clean_text)

    if current_lines:
        sections.append({
            "section_type": _detect_section_type(current_tag),
            "singer": current_singer,
            "tag_name": current_tag,
            "text": "\n".join(current_lines)
        })

    return sections


def _detect_section_type(tag: str) -> str:
    tag_lower = tag.lower()
    for sec_type in ["intro", "bridge", "pre-chorus", "chorus", "outro", "verse"]:
        if sec_type in tag_lower:
            return sec_type
    return "verse"


def _detect_singer(tag: str, fallback_idx: int = 0) -> str:
    tag_lower = tag.lower()
    if any(k in tag_lower for k in ["duet", "bersama", "both", "semua", "harmoni"]):
        return "duet"
    elif any(k in tag_lower for k in ["wanita", "perempuan", "female", "girl"]):
        return "female"
    elif any(k in tag_lower for k in ["lelaki", "male", "boy", "pemuda"]):
        return "male"
    
    if "chorus" in tag_lower:
        return "duet"
    return "female" if fallback_idx % 2 == 1 else "male"


class VocalRouter:
    async def _render_tts(self, text: str, voice: str, pitch: str, rate: str, output_file: str):
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate, pitch=pitch)
        await communicate.save(output_file)

    def render_section_vocal(self, section: Dict[str, str], output_wav: Path) -> Path:
        """Menjana vokal dan meresample secara tepat kepada 44100Hz Stereo."""
        sec_type = section["section_type"]
        singer = section["singer"]
        text = section["text"]
        preset = SECTION_MELODIC_PRESETS.get(sec_type, SECTION_MELODIC_PRESETS["verse"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            male_mp3 = os.path.join(tmp_dir, "male.mp3")
            female_mp3 = os.path.join(tmp_dir, "female.mp3")

            if singer == "male":
                asyncio.run(self._render_tts(text, VOICE_MALE, preset["pitch"], preset["rate"], male_mp3))
                subprocess.run([
                    "ffmpeg", "-y", "-i", male_mp3,
                    "-ar", "44100", "-ac", "2",
                    str(output_wav)
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            elif singer == "female":
                asyncio.run(self._render_tts(text, VOICE_FEMALE, preset["pitch"], preset["rate"], female_mp3))
                subprocess.run([
                    "ffmpeg", "-y", "-i", female_mp3,
                    "-ar", "44100", "-ac", "2",
                    str(output_wav)
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            elif singer == "duet":
                asyncio.run(self._render_tts(text, VOICE_MALE, preset["pitch"], preset["rate"], male_mp3))
                asyncio.run(self._render_tts(text, VOICE_FEMALE, preset["pitch"], preset["rate"], female_mp3))

                filter_duet = (
                    "[0:a]pan=stereo|c0=0.85*c0|c1=0.45*c0[m];"
                    "[1:a]pan=stereo|c0=0.45*c0|c1=0.85*c0[f];"
                    "[m][f]amix=inputs=2:duration=longest[out]"
                )
                subprocess.run([
                    "ffmpeg", "-y",
                    "-i", male_mp3,
                    "-i", female_mp3,
                    "-filter_complex", filter_duet,
                    "-map", "[out]",
                    "-ar", "44100", "-ac", "2",
                    str(output_wav)
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        return output_wav


vocal_router = VocalRouter()