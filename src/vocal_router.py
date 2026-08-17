#!/usr/bin/env python3
"""
Vocal Router & Lyric Cleaner Engine
Menapis lirik mentah, membuang metadata pengenalan, dan menyalurkan
sebutan ke penala pic melodi nyanyian (Pitch Snapper).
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
from src.melodic_pitch_snapper import snap_speech_to_singing

VOICE_MALE = "ms-MY-OsmanNeural"
VOICE_FEMALE = "ms-MY-YasminNeural"

# Corak notasi melodi berbeza mengikut bahagian lagu
SECTION_MELODY_MAP = {
    "intro": [57, 60, 62],
    "verse": [57, 57, 60, 62, 60, 57],
    "pre-chorus": [60, 62, 64, 65, 64, 62],
    "chorus": [64, 67, 69, 67, 65, 64, 62, 64],
    "bridge": [62, 64, 65, 67, 69, 72],
    "outro": [64, 62, 60, 57]
}


def clean_and_parse_lyrics(raw_lyrics: str) -> List[Dict[str, str]]:
    """Membuang semua teks metadata dan hanya mengekstrak lirik nyanyian sebenar."""
    sections = []
    current_tag = "Verse 1"
    current_singer = "male"
    current_lines = []

    # Senarai baris larangan yang sering dijana LLM
    banned_keywords = [
        "tajuk lagu", "genre", "irama", "bpm", "tempo",
        "intro:", "outro:", "verse:", "chorus:", "bridge:"
    ]

    for raw_line in raw_lyrics.splitlines():
        line = raw_line.strip()
        if not line:
            continue

        # Abaikan baris metadata tajuk atau genre
        line_lower = line.lower()
        if any(line_lower.startswith(k) for k in banned_keywords) and not line.startswith("["):
            continue

        # Kesan tag bahagian lagu [Chorus (Duet)], [Verse 1 (Lelaki)], dll.
        tag_match = re.match(r'^\[(.*?)\]$', line)
        if tag_match:
            if current_lines:
                clean_chunk = "\n".join(current_lines).strip()
                if clean_chunk:
                    sections.append({
                        "section_type": _detect_section_type(current_tag),
                        "singer": current_singer,
                        "tag_name": current_tag,
                        "text": clean_chunk
                    })
                current_lines = []

            current_tag = tag_match.group(1)
            current_singer = _detect_singer(current_tag, fallback_idx=len(sections))
            continue

        # Buang teks arahan lakonan dalam kurungan: (Petikan gitar...), (Lelaki):, dll.
        clean_text = re.sub(r'\(.*?\)', '', line)
        clean_text = re.sub(r'^(lelaki|wanita|duet|bersama)\s*:\s*', '', clean_text, flags=re.IGNORECASE)
        clean_text = clean_text.strip()

        if clean_text and len(clean_text) > 2:
            current_lines.append(clean_text)

    if current_lines:
        clean_chunk = "\n".join(current_lines).strip()
        if clean_chunk:
            sections.append({
                "section_type": _detect_section_type(current_tag),
                "singer": current_singer,
                "tag_name": current_tag,
                "text": clean_chunk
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
    if any(k in tag_lower for k in ["duet", "bersama", "both", "harmoni"]):
        return "duet"
    elif any(k in tag_lower for k in ["wanita", "perempuan", "female"]):
        return "female"
    elif any(k in tag_lower for k in ["lelaki", "male", "pemuda"]):
        return "male"
    
    if "chorus" in tag_lower:
        return "duet"
    return "female" if fallback_idx % 2 == 1 else "male"


class VocalRouter:
    async def _render_tts(self, text: str, voice: str, output_file: str):
        communicate = edge_tts.Communicate(text=text, voice=voice, rate="-4%")
        await communicate.save(output_file)

    def render_section_vocal(self, section: Dict[str, str], output_wav: Path, key: str = "Am") -> Path:
        """Menjana sebutan lirik dan menala pic kepada gelombang nyanyian melodi."""
        sec_type = section["section_type"]
        singer = section["singer"]
        text = section["text"]
        target_notes = SECTION_MELODY_MAP.get(sec_type, SECTION_MELODY_MAP["verse"])

        with tempfile.TemporaryDirectory() as tmp_dir:
            raw_male_mp3 = os.path.join(tmp_dir, "raw_male.mp3")
            raw_female_mp3 = os.path.join(tmp_dir, "raw_female.mp3")
            raw_wav = os.path.join(tmp_dir, "raw_tts.wav")
            snapped_wav = os.path.join(tmp_dir, "snapped_singing.wav")

            if singer == "male":
                asyncio.run(self._render_tts(text, VOICE_MALE, raw_male_mp3))
                subprocess.run(["ffmpeg", "-y", "-i", raw_male_mp3, "-ar", "44100", "-ac", "1", raw_wav],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                snap_speech_to_singing(raw_wav, snapped_wav, target_notes=target_notes, key=key)
                subprocess.run(["ffmpeg", "-y", "-i", snapped_wav, "-ar", "44100", "-ac", "2", str(output_wav)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            elif singer == "female":
                asyncio.run(self._render_tts(text, VOICE_FEMALE, raw_female_mp3))
                subprocess.run(["ffmpeg", "-y", "-i", raw_female_mp3, "-ar", "44100", "-ac", "1", raw_wav],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                # Pic wanita 1 oktaf lebih tinggi (+12 semiton)
                female_notes = [n + 12 for n in target_notes]
                snap_speech_to_singing(raw_wav, snapped_wav, target_notes=female_notes, key=key)
                subprocess.run(["ffmpeg", "-y", "-i", snapped_wav, "-ar", "44100", "-ac", "2", str(output_wav)],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

            elif singer == "duet":
                snapped_m = os.path.join(tmp_dir, "snapped_m.wav")
                snapped_f = os.path.join(tmp_dir, "snapped_f.wav")

                asyncio.run(self._render_tts(text, VOICE_MALE, raw_male_mp3))
                asyncio.run(self._render_tts(text, VOICE_FEMALE, raw_female_mp3))

                raw_m_wav = os.path.join(tmp_dir, "raw_m.wav")
                raw_f_wav = os.path.join(tmp_dir, "raw_f.wav")

                subprocess.run(["ffmpeg", "-y", "-i", raw_male_mp3, "-ar", "44100", "-ac", "1", raw_m_wav],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                subprocess.run(["ffmpeg", "-y", "-i", raw_female_mp3, "-ar", "44100", "-ac", "1", raw_f_wav],
                               stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

                snap_speech_to_singing(raw_m_wav, snapped_m, target_notes=target_notes, key=key)
                snap_speech_to_singing(raw_f_wav, snapped_f, target_notes=[n + 12 for n in target_notes], key=key)

                filter_duet = (
                    "[0:a]pan=stereo|c0=0.85*c0|c1=0.35*c0[m];"
                    "[1:a]pan=stereo|c0=0.35*c0|c1=0.85*c0[f];"
                    "[m][f]amix=inputs=2:duration=longest[out]"
                )
                subprocess.run([
                    "ffmpeg", "-y",
                    "-i", snapped_m,
                    "-i", snapped_f,
                    "-filter_complex", filter_duet,
                    "-map", "[out]",
                    "-ar", "44100", "-ac", "2",
                    str(output_wav)
                ], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        return output_wav


vocal_router = VocalRouter()