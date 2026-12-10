#!/usr/bin/env python3
"""Generate an original, fully procedural cinematic score and railway/action SFX.

No existing songs or external audio assets are used. The output duration follows
out/manifest.json so it can be mixed directly under the dialogue animatic.
"""
from __future__ import annotations

import json
import math
import os
import pathlib
import wave

import numpy as np

ROOT = pathlib.Path(__file__).resolve().parent.parent
OUT = ROOT / "out"
RATE = int(os.getenv("AUDIO_SAMPLE_RATE", "22050"))
CHANNELS = 2
BLOCK_SECONDS = 1.0
GAP = 0.4
BPM = 92.0


def midi_hz(note: float) -> float:
    return 440.0 * (2.0 ** ((note - 69.0) / 12.0))


def score_length() -> float:
    override = os.getenv("SCORE_DURATION_SECONDS")
    if override:
        return max(1.0, float(override))
    manifest_path = OUT / "manifest.json"
    if manifest_path.exists():
        manifest = json.loads(manifest_path.read_text(encoding="utf-8"))
        if manifest:
            return sum(max(0.1, float(item.get("duration", 1.0))) + GAP for item in manifest)
    return 90.0


def phase_data(progress: float):
    if progress < 0.16:
        return "Станция на закате", [(48, 52, 55), (44, 48, 51), (41, 45, 48), (43, 47, 50)], 0.45, 0.35
    if progress < 0.31:
        return "Появление Хоумлендера", [(50, 53, 57), (46, 50, 53), (48, 51, 55), (45, 48, 52)], 0.72, 0.72
    if progress < 0.45:
        return "Тема Аркадия", [(53, 57, 60), (48, 52, 55), (50, 53, 57), (55, 59, 62)], 0.78, 0.46
    if progress < 0.64:
        return "Битва", [(50, 53, 57), (46, 50, 53), (48, 52, 55), (43, 47, 50)], 1.0, 1.0
    if progress < 0.76:
        return "Тема Солдатика", [(38, 41, 45), (40, 43, 47), (37, 40, 44), (35, 38, 42)], 0.96, 1.08
    if progress < 0.92:
        return "Красный сигнал", [(43, 47, 50), (45, 48, 52), (43, 47, 50), (38, 42, 45)], 0.82, 0.86
    return "Развязка", [(48, 52, 55), (53, 57, 60), (55, 59, 62), (48, 52, 55)], 0.62, 0.42


def synth_score_block(start: float, count: int, total: float) -> np.ndarray:
    t = start + np.arange(count, dtype=np.float64) / RATE
    progress = np.clip(t / max(total, 1.0), 0.0, 0.999999)
    phase = float(start / max(total, 1.0))
    _, progressions, energy, rhythm = phase_data(phase)

    beats = t * BPM / 60.0
    bars = np.floor(beats / 4.0).astype(np.int64)
    chord_indices = bars % len(progressions)
    chord_notes = np.asarray(progressions, dtype=np.float64)[chord_indices]

    pad = np.zeros(count, dtype=np.float64)
    for voice, midi_notes in enumerate((chord_notes[:, 0], chord_notes[:, 1], chord_notes[:, 2])):
        f = midi_hz(midi_notes)
        detune = 1.0 + (voice - 1) * 0.002
        wave_voice = np.sin(2.0 * np.pi * f * t * detune)
        wave_voice += 0.22 * np.sin(2.0 * np.pi * f * 2.01 * t * detune)
        wave_voice += 0.08 * np.sin(2.0 * np.pi * f * 3.0 * t * detune)
        pad += wave_voice * (0.032 / (voice + 1))
    breath = 0.78 + 0.22 * np.sin(2.0 * np.pi * 0.11 * t)
    pad *= breath

    beat_phase = np.mod(beats, 1.0)
    beat_number = np.floor(beats).astype(np.int64) % 4
    kick_gate = np.exp(-beat_phase * 15.0) * (beat_number % 2 == 0)
    kick = np.sin(2.0 * np.pi * (47.0 - 12.0 * beat_phase) * t) * kick_gate * 0.15 * rhythm
    bass_note = chord_notes[:, 0] - 12.0
    bass = np.sin(2.0 * np.pi * midi_hz(bass_note) * t) * (0.045 + 0.035 * rhythm)

    eighth_phase = np.mod(beats * 2.0, 1.0)
    eighth_gate = np.exp(-eighth_phase * 20.0)
    arp_note_index = (np.floor(beats * 2.0).astype(np.int64) % 3)
    arp_midi = chord_notes[np.arange(count), arp_note_index]
    arp = np.sin(2.0 * np.pi * midi_hz(arp_midi + 12) * t) * eighth_gate * 0.028 * rhythm

    hero_mask = ((progress >= 0.31) & (progress < 0.45)) | (progress >= 0.92)
    melody_step = np.floor(beats * 0.5).astype(np.int64) % 8
    hero_scale = np.asarray([0, 4, 7, 12, 7, 4, 2, 0], dtype=np.float64)
    hero_root = np.where(progress >= 0.92, 60.0, 53.0)
    hero_freq = midi_hz(hero_root + hero_scale[melody_step])
    hero_env = np.clip(np.sin(np.pi * np.mod(beats * 0.5, 1.0)), 0.0, 1.0)
    brass = np.sin(2.0 * np.pi * hero_freq * t)
    brass += 0.32 * np.sin(2.0 * np.pi * hero_freq * 2.0 * t)
    brass += 0.12 * np.sin(2.0 * np.pi * hero_freq * 3.0 * t)
    brass *= hero_mask * hero_env * 0.055

    rng = np.random.default_rng(int(start * 1000) + 171)
    noise = rng.standard_normal(count) * (0.0025 * rhythm)
    action_swell = 0.5 + 0.5 * np.sin(2.0 * np.pi * 0.07 * t)

    mono = (pad + kick + bass + arp + brass + noise * action_swell) * energy
    fade_in = np.clip(t / 1.8, 0.0, 1.0)
    fade_out = np.clip((total - t) / 2.5, 0.0, 1.0)
    mono *= fade_in * fade_out

    left = mono
    right = (pad * 0.93 + kick + bass * 0.98 + arp * 1.04 + brass * 0.96 + noise * action_swell) * energy
    stereo = np.column_stack((left, right))
    return np.clip(stereo * 0.82, -0.95, 0.95)


def sfx_events(total: float):
    return [
        (min(1.0, total * 0.015), "crossing_bell", 1.4),
        (total * 0.16, "train_horn", 2.8),
        (total * 0.31, "impact", 1.2),
        (total * 0.48, "laser", 1.4),
        (total * 0.67, "impact", 1.1),
        (total * 0.70, "radiation_burst", 3.2),
        (total * 0.84, "train_horn", 2.4),
        (max(0.0, total - 2.6), "crossing_bell", 2.2),
    ]


def render_event(kind: str, local: np.ndarray, rng: np.random.Generator) -> np.ndarray:
    alive = local >= 0.0
    x = np.maximum(local, 0.0)
    if kind == "crossing_bell":
        env = np.exp(-x * 2.0) * alive
        tone = np.sin(2 * np.pi * 880 * x) + 0.48 * np.sin(2 * np.pi * 1320 * x)
        return tone * env * 0.12
    if kind == "train_horn":
        env = np.minimum(x / 0.25, 1.0) * np.clip((3.0 - x) / 0.45, 0.0, 1.0) * alive
        wobble = 1.0 + 0.012 * np.sin(2 * np.pi * 2.2 * x)
        return (np.sin(2 * np.pi * 110 * x * wobble) + 0.55 * np.sin(2 * np.pi * 165 * x * wobble)) * env * 0.14
    if kind == "laser":
        env = np.exp(-x * 2.5) * alive
        phase = 2 * np.pi * (280.0 * x + 0.5 * (900.0 / 1.1) * x * x)
        return (np.sin(phase) + 0.25 * np.sin(phase * 2.0)) * env * 0.10
    if kind == "radiation_burst":
        rise = np.clip(x / 0.75, 0.0, 1.0)
        env = rise * np.exp(-x * 1.15) * alive
        phase = 2 * np.pi * (42.0 * x + 62.0 * x * x)
        pulse = np.sin(phase) + 0.42 * np.sin(phase * 2.03)
        static = rng.standard_normal(len(local)) * np.exp(-x * 2.4)
        return (pulse * 0.16 + static * 0.035) * env
    env = np.exp(-x * 13.0) * alive
    crack = rng.standard_normal(len(local)) * np.exp(-x * 35.0) * alive
    sub = np.sin(2 * np.pi * (58.0 - 18.0 * np.clip(x, 0.0, 1.0)) * x) * env
    return (crack * 0.08 + sub * 0.22) * alive


def write_wav(path: pathlib.Path, total: float, kind: str):
    frames = int(math.ceil(total * RATE))
    path.parent.mkdir(parents=True, exist_ok=True)
    events = sfx_events(total) if kind == "sfx" else []
    with wave.open(str(path), "wb") as handle:
        handle.setnchannels(CHANNELS)
        handle.setsampwidth(2)
        handle.setframerate(RATE)
        for start in range(0, frames, int(RATE * BLOCK_SECONDS)):
            count = min(int(RATE * BLOCK_SECONDS), frames - start)
            seconds = start / RATE
            if kind == "score":
                block = synth_score_block(seconds, count, total)
            else:
                t = seconds + np.arange(count, dtype=np.float64) / RATE
                mono = np.zeros(count, dtype=np.float64)
                rng = np.random.default_rng(start + 4421)
                for event_start, event_kind, event_duration in events:
                    local = t - event_start
                    if np.any((local >= 0) & (local <= event_duration)):
                        mono += render_event(event_kind, local, rng)
                block = np.column_stack((mono, mono * 0.97))
            pcm = np.asarray(np.clip(block, -1.0, 1.0) * 32767, dtype="<i2")
            handle.writeframesraw(pcm.tobytes())


def main():
    total = score_length()
    music_dir = OUT / "music"
    sfx_dir = OUT / "sfx"
    music_dir.mkdir(parents=True, exist_ok=True)
    sfx_dir.mkdir(parents=True, exist_ok=True)
    print(f"Создаю оригинальную музыкальную дорожку: {total:.1f} сек, {RATE} Hz")
    write_wav(music_dir / "original_score.wav", total, "score")
    print("Создаю звуковой дизайн: сигнал переезда, гудок поезда, лазер, удары")
    write_wav(sfx_dir / "sound_design.wav", total, "sfx")
    notes = {
        "title": "The Signal — original procedural score",
        "duration_seconds": round(total, 3),
        "sample_rate": RATE,
        "tempo_bpm": BPM,
        "source": "Original procedural synthesis; no sampled or copyrighted music.",
        "sections": [
            {"range": "0–16%", "name": "Станция на закате", "mood": "тёплая тревожная атмосфера"},
            {"range": "16–31%", "name": "Появление Хоумлендера", "mood": "низкие струны и нарастающий гул"},
            {"range": "31–45%", "name": "Тема Аркадия", "mood": "героический медный мотив"},
            {"range": "45–64%", "name": "Битва", "mood": "ритмический остинато и ударные"},
            {"range": "64–76%", "name": "Выброс Солдатика", "mood": "низкий военный пульс и радиоактивный гул"},
            {"range": "76–92%", "name": "Красный сигнал", "mood": "напряжение перед ловушкой"},
            {"range": "92–100%", "name": "Развязка", "mood": "светлая героическая кода"},
        ],
        "sound_effects": ["railway crossing bell", "freight train horn", "laser charge", "radiation burst", "cinematic impacts"],
    }
    (music_dir / "score_notes.json").write_text(
        json.dumps(notes, ensure_ascii=False, indent=2), encoding="utf-8"
    )
    print(f"Готово: {music_dir / 'original_score.wav'} и {sfx_dir / 'sound_design.wav'}")


if __name__ == "__main__":
    main()
