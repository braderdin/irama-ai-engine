#!/usr/bin/env python3
"""
Melodic F0 Pitch Snapper Engine (WORLD Vocoder)
Menukar gelombang suara pertuturan biasa kepada nyanyian bernada melodi
berasaskan frekuensi not MIDI dan modulasi vibrato manusia.
"""

import numpy as np
import pyworld as pw
import soundfile as sf
from pathlib import Path


def midi_to_hz(midi_note: float) -> float:
    """Menukar nombor not MIDI kepada nilai frekuensi Hertz (Hz)."""
    return 440.0 * (2.0 ** ((midi_note - 69.0) / 12.0))


# Tangga Nada Vokal Melodi (Skala A Minor & E Minor untuk Rock Ballad)
MELODY_SCALE_AM = [57, 60, 62, 64, 65, 67, 69, 72]  # A3, C4, D4, E4, F4, G4, A4, C5
MELODY_SCALE_EM = [52, 55, 57, 59, 60, 62, 64, 67]  # E3, G3, A3, B3, C4, D4, E4, G4


def snap_speech_to_singing(
    input_wav: str,
    output_wav: str,
    target_notes: list = None,
    key: str = "Am",
    vibrato_rate: float = 5.5,
    vibrato_depth: float = 0.03
):
    """
    Mengekstrak F0 dari audio pertuturan dan memprogramkan semula
    kontur pic mengikut susunan tangga nada melodi nyanyian.
    """
    x, fs = sf.read(input_wav)
    if x.ndim > 1:
        x = np.mean(x, axis=1)
    x = x.astype(np.float64)

    # 1. Analisis Spektrum Suara Menggunakan Algoritma WORLD
    f0, time_axis = pw.harvest(x, fs, frame_period=5.0)
    sp = pw.cheaptrick(x, f0, time_axis, fs)
    ap = pw.d4c(x, f0, time_axis, fs)

    # Pilih tangga nada
    scale = MELODY_SCALE_AM if "A" in key.upper() else MELODY_SCALE_EM
    if target_notes:
        note_pool = [midi_to_hz(n) for n in target_notes]
    else:
        note_pool = [midi_to_hz(n) for n in scale]

    # 2. Programkan Semula Garis Frekuensi Asas (F0)
    voiced_indices = np.where(f0 > 0)[0]
    if len(voiced_indices) == 0:
        sf.write(output_wav, x, fs)
        return output_wav

    # Bahagikan suku kata kepada segmen bernada
    new_f0 = np.zeros_like(f0)
    chunk_size = int(len(voiced_indices) / max(1, len(note_pool)))
    
    current_note_idx = 0
    for i, idx in enumerate(voiced_indices):
        if chunk_size > 0 and i % chunk_size == 0:
            current_note_idx = (current_note_idx + 1) % len(note_pool)
        
        target_hz = note_pool[current_note_idx]
        
        # Tambah modulasi gelombang vibrato semula jadi pada nada panjang
        t = time_axis[idx]
        vibrato = 1.0 + vibrato_depth * np.sin(2.0 * np.pi * vibrato_rate * t)
        new_f0[idx] = target_hz * vibrato

    # 3. Sintesis Semula Audio Nyanyian Melodi
    y = pw.synthesize(new_f0, sp, ap, fs, frame_period=5.0)
    y = np.clip(y, -1.0, 1.0)

    sf.write(output_wav, y, fs)
    return output_wav