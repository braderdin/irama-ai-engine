#!/usr/bin/env python3
"""
MIDI Multi-Track Composer Engine
Menjana fail standard MIDI (.mid) multi-trek (Piano, Guitar, Bass, Rock Drums)
berdasarkan tempo BPM dan susunan garis masa lagu.
"""

import os
from pathlib import Path
import mido
from mido import Message, MidiFile, MidiTrack, MetaMessage

# Pemetaan Instrumen General MIDI (GM)
INST_PIANO = 0        # Acoustic Grand Piano
INST_CLEAN_GUITAR = 27 # Electric Guitar (Clean)
INST_DIST_GUITAR = 29  # Overdriven / Distortion Guitar
INST_BASS = 33        # Electric Bass (Finger)
INST_STRINGS = 48     # String Ensemble 1

# Kord Standard Rock Ballad (E Minor Key)
CHORD_PROGRESSION = [
    {"name": "Em", "root": 40, "notes": [40, 47, 52, 55, 59, 64]},  # E minor
    {"name": "C",  "root": 36, "notes": [36, 48, 52, 55, 60, 64]},  # C Major
    {"name": "G",  "root": 43, "notes": [43, 47, 50, 55, 59, 67]},  # G Major
    {"name": "D",  "root": 38, "notes": [38, 45, 50, 57, 62, 66]},  # D Major
]


def create_rock_ballad_midi(output_midi_path: str, duration_sec: int = 210, bpm: int = 80):
    """Membina fail MIDI 4-Trek untuk adunan minus-one studio sebenar."""
    mid = MidiFile(type=1, ticks_per_beat=480)
    ticks_per_beat = 480
    tempo = mido.bpm2tempo(bpm)

    # 1. Trek Tempo & Masa
    track_meta = MidiTrack()
    mid.tracks.append(track_meta)
    track_meta.append(MetaMessage('set_tempo', tempo=tempo, time=0))
    track_meta.append(MetaMessage('time_signature', numerator=4, denominator=4, time=0))

    # 2. Trek Piano & Pad Strings (Saluran 0 & 1)
    track_keys = MidiTrack()
    mid.tracks.append(track_keys)
    track_keys.append(Message('program_change', channel=0, program=INST_PIANO, time=0))
    track_keys.append(Message('program_change', channel=1, program=INST_STRINGS, time=0))

    # 3. Trek Gitar Elektrik & Solo (Saluran 2)
    track_guitar = MidiTrack()
    mid.tracks.append(track_guitar)
    track_guitar.append(Message('program_change', channel=2, program=INST_CLEAN_GUITAR, time=0))

    # 4. Trek Bass (Saluran 3)
    track_bass = MidiTrack()
    mid.tracks.append(track_bass)
    track_bass.append(Message('program_change', channel=3, program=INST_BASS, time=0))

    # 5. Trek Dram Rock (Saluran 9 / GM Channel 10)
    track_drums = MidiTrack()
    mid.tracks.append(track_drums)

    # Kira bilangan bar diperlukan
    sec_per_beat = 60.0 / bpm
    sec_per_bar = sec_per_beat * 4
    total_bars = int(duration_sec / sec_per_bar) + 2

    ticks_per_bar = ticks_per_beat * 4
    ticks_quarter = ticks_per_beat
    ticks_eighth = ticks_per_beat // 2

    for bar_idx in range(total_bars):
        chord = CHORD_PROGRESSION[bar_idx % len(CHORD_PROGRESSION)]
        root = chord["root"]
        notes = chord["notes"]

        # --- Susun Piano & Strings (Sustain Pad) ---
        for n in notes[:4]:
            track_keys.append(Message('note_on', channel=0, note=n, velocity=75, time=0))
            track_keys.append(Message('note_on', channel=1, note=n + 12, velocity=50, time=0))
        
        # Off pada akhir bar
        track_keys.append(Message('note_off', channel=0, note=notes[0], velocity=64, time=ticks_per_bar))
        for n in notes[1:4]:
            track_keys.append(Message('note_off', channel=0, note=n, velocity=64, time=0))
            track_keys.append(Message('note_off', channel=1, note=n + 12, velocity=64, time=0))

        # --- Susun Petikan Arpeggio Gitar ---
        for beat in range(4):
            note_to_play = notes[beat % len(notes)]
            track_guitar.append(Message('note_on', channel=2, note=note_to_play, velocity=85, time=0))
            track_guitar.append(Message('note_off', channel=2, note=note_to_play, velocity=64, time=ticks_quarter))

        # --- Susun Rentak Bass (Root Notes) ---
        for beat in range(4):
            track_bass.append(Message('note_on', channel=3, note=root, velocity=95, time=0))
            track_bass.append(Message('note_off', channel=3, note=root, velocity=64, time=ticks_quarter))

        # --- Susun Dram Rock (Kick=36, Snare=38, Closed Hi-Hat=42, Crash=49) ---
        for eighth in range(8):
            drum_notes_on = [42] # Hi-hat sentiasa ada setiap 1/8 note
            
            # Kick pada beat 1 dan 3
            if eighth in [0, 4]:
                drum_notes_on.append(36)
            # Snare pada beat 2 dan 4
            if eighth in [2, 6]:
                drum_notes_on.append(38)
            # Crash cymbal pada awal 8 bar
            if bar_idx % 8 == 0 and eighth == 0:
                drum_notes_on.append(49)

            for d in drum_notes_on:
                track_drums.append(Message('note_on', channel=9, note=d, velocity=100, time=0))
            
            track_drums.append(Message('note_off', channel=9, note=drum_notes_on[0], velocity=64, time=ticks_eighth))
            for d in drum_notes_on[1:]:
                track_drums.append(Message('note_off', channel=9, note=d, velocity=64, time=0))

    mid.save(output_midi_path)
    return output_midi_path