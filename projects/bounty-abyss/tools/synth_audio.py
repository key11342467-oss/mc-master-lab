#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""M0-3 音频探针：纯 Python 合成 5 首无缝循环 BGM + 10 个 SFX（OGG Vorbis）。

依据来源：M0-3 技术探针任务（lead 派发，2026-12-28）。
自研理由：Minecraft 资源包要求 OGG Vorbis；仓库内无现成程序化音频工具，
          find-wheel 未找到现成轮子；用 numpy + soundfile 合成可完全离线复现。

用法（DSH 捆绑 Python 带 numpy；soundfile 可装到 %TEMP%\\m0-audio-deps）：
    python -m pip install --target "%TEMP%\\m0-audio-deps" soundfile
    python tools/synth_audio.py [--out DIR] [--seed 20261228]

设计要点：
- BGM 用“环形缓冲区”（所有事件的下标 mod N 写入），任何音符尾音/混响尾巴都会
  自动绕回开头，产物在数学上严格 N 样本周期；首尾无缝循环。
- 混响用 FFT 循环卷积（同样保持周期），不使用会破坏循环的线性 IIR 状态。
- 每个 BGM 峰值归一化到 0.86；SFX 峰值 0.85；均低于 0.95 判据，给 Vorbis 编码
  过冲留余量。
- 输入 seed 确定性生成（numpy default_rng）。同一环境重复运行，解码后的 PCM 逐样本
  一致（实测 maxdiff=0）；OGG 容器每次写入会带不同的流序列号，故文件字节不全同。
- 循环点：合成结果先做圆周混响/归一，再整段圆周位移 0.1875 拍（np.roll），把切点
  从下拍起音挪到十六分音符间隙，避免首尾 10ms 能量突变；周期性不变。
"""
from __future__ import annotations

import argparse
import json
import math
import os
import sys
import tempfile
import time
from pathlib import Path

import numpy as np

FS = 44100
SEED_DEFAULT = 20261228
HERE = Path(__file__).resolve().parent
PROJECT_ROOT = HERE.parent
DEFAULT_OUT = PROJECT_ROOT / "assets" / "audio-probe"


# --------------------------------------------------------------------------
# soundfile 加载（不修改 DSH 安装层，仅把本地 deps 目录追加进 sys.path）
# --------------------------------------------------------------------------
def _load_soundfile():
    try:
        import soundfile as sf
        return sf
    except ImportError:
        pass
    candidates = []
    env = os.environ.get("M0_AUDIO_DEPS")
    if env:
        candidates.append(env)
    candidates.append(os.path.join(tempfile.gettempdir(), "m0-audio-deps"))
    candidates.append(str(HERE / "_audio_deps"))
    for c in candidates:
        if c and os.path.isdir(c) and c not in sys.path:
            sys.path.append(c)
    try:
        import soundfile as sf
        return sf
    except ImportError as exc:
        raise SystemExit(
            "缺少 soundfile。请先运行:\n"
            '  python -m pip install --target "%TEMP%\\m0-audio-deps" soundfile\n'
            "或设置 M0_AUDIO_DEPS 指向已安装目录。\n"
            f"原始错误: {exc}"
        )


sf = _load_soundfile()


# --------------------------------------------------------------------------
# 基础音乐工具
# --------------------------------------------------------------------------
NOTE_PC = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5,
           "F#": 6, "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10,
           "B": 11}
MAJOR = [0, 2, 4, 5, 7, 9, 11]
MINOR = [0, 2, 3, 5, 7, 8, 10]
HARMONIC_MINOR = [0, 2, 3, 5, 7, 8, 11]
CHORD_INTERVALS = {
    "maj": [0, 4, 7], "min": [0, 3, 7],
    "maj7": [0, 4, 7, 11], "min7": [0, 3, 7, 10], "dom7": [0, 4, 7, 10],
    "7sus4": [0, 5, 7, 10], "sus4": [0, 5, 7],
}


def nm(name: str) -> int:
    """音名转 MIDI，如 nm('A3') = 57。"""
    return 12 * (int(name[-1]) + 1) + NOTE_PC[name[:-1]]


def hz(midi) -> float:
    return 440.0 * 2.0 ** ((np.asarray(midi, dtype=np.float64) - 69.0) / 12.0)


def scale_pitches(tonic_pc: int, mode: str, low: int = 24, high: int = 132):
    steps = {"major": MAJOR, "minor": MINOR, "harmonic_minor": HARMONIC_MINOR}[mode]
    pcs = {(tonic_pc + s) % 12 for s in steps}
    return [m for m in range(low, high + 1) if m % 12 in pcs]


def degree_note(scale, root: int, degree: int, low: int, high: int) -> int:
    """以和弦根音为第 0 级，在调内音阶上取第 degree 级，并挪入 [low, high]。"""
    idx = next(i for i, m in enumerate(scale) if m % 12 == root % 12)
    p = scale[idx + degree]
    while p < low:
        p += 12
    while p > high:
        p -= 12
    return int(p)


def norm_peak(x, peak: float = 1.0):
    m = float(np.max(np.abs(x))) if len(x) else 0.0
    if m <= 1e-15:
        return x
    return x * (peak / m)


def _t(n: int, sr: int = FS):
    return np.arange(n, dtype=np.float64) / sr


def fade_env(n: int, sr: int, attack: float, release: float):
    """余弦形 attack/release 包络，起止斜率为 0，避免爆音。"""
    if n <= 0:
        return np.zeros(0)
    t = np.arange(n, dtype=np.float64) / sr
    dur = n / sr
    a = np.clip(t / max(attack, 1e-6), 0.0, 1.0)
    r = np.clip((dur - t) / max(release, 1e-6), 0.0, 1.0)
    e = np.minimum(a, r)
    return 0.5 - 0.5 * np.cos(np.pi * e)


def additive(f: float, n: int, sr: int, harmonics: int = 5, rolloff: float = 1.3):
    """带 1/k^rolloff 衰减的加性波形（近似锯齿/方波，无混叠：超过 0.45fs 的谐波丢弃）。"""
    t = _t(n, sr)
    out = np.zeros(n)
    norm = 0.0
    for k in range(1, harmonics + 1):
        fk = f * k
        if fk >= sr * 0.45:
            break
        w = 1.0 / (k ** rolloff)
        out += w * np.sin(2.0 * np.pi * fk * t)
        norm += abs(w)
    return out / norm if norm else out


def fm_bell(f: float, n: int, sr: int, ratio: float = 2.0, index: float = 1.5,
            decay: float = 0.2):
    t = _t(n, sr)
    mod = index * np.exp(-t / max(decay, 1e-3)) * np.sin(2.0 * np.pi * f * ratio * t)
    return np.sin(2.0 * np.pi * f * t + mod)


def chirp(f0: float, f1: float, n: int, sr: int = FS, sweep_tau: float | None = None):
    """指数扫频正弦（带相位累积，f0→f1）。sweep_tau=None 表示整段完成扫频。"""
    t = _t(n, sr)
    if sweep_tau is None:
        ratio = (f1 / f0) ** (t / max(t[-1], 1e-9)) if n > 1 else np.ones(n)
    else:
        ratio = 1.0 + (f1 / f0 - 1.0) * (1.0 - np.exp(-t / max(sweep_tau, 1e-9)))
    f = f0 * ratio
    return np.sin(2.0 * np.pi * np.cumsum(f) / sr)


# --------------------------------------------------------------------------
# 乐器音色（全部返回峰值 1 的单声道数组，编排时用 amp 控制比例）
# --------------------------------------------------------------------------
def inst_pad(f, n, sr, harmonics=5, attack=0.35, release=0.7, detune=5.0, rolloff=1.6):
    if n <= 8:
        return np.zeros(max(n, 0))
    env = fade_env(n, sr, attack, release)
    a = additive(f * 2.0 ** (-detune / 1200.0), n, sr, harmonics, rolloff)
    b = additive(f * 2.0 ** (detune / 1200.0), n, sr, harmonics, rolloff)
    t = _t(n, sr)
    lfo = 1.0 - 0.08 * (0.5 - 0.5 * np.cos(2.0 * np.pi * 0.17 * t))
    return norm_peak(0.5 * (a + b) * env * lfo)


def inst_bass(f, n, sr, character="saw"):
    if n <= 8:
        return np.zeros(max(n, 0))
    t = _t(n, sr)
    tau = max(0.35, (n / sr) * 1.1)
    env = fade_env(n, sr, 0.008, min(0.07, n / sr * 0.25)) * np.exp(-t / tau)
    if character == "soft":
        w = 0.75 * np.sin(2.0 * np.pi * f * t) + 0.25 * np.sin(2.0 * np.pi * 2.0 * f * t)
    elif character == "square":
        w = additive(f, n, sr, 5, 1.0)
    else:
        w = additive(f, n, sr, 6, 1.2)
    return norm_peak(w * env)


def inst_lead(f, n, sr, character="saw"):
    if n <= 8:
        return np.zeros(max(n, 0))
    t = _t(n, sr)
    env = fade_env(n, sr, 0.012, min(0.09, n / sr * 0.3))
    if character == "bell":
        w = fm_bell(f, n, sr, 2.0, 1.2, 0.18)
        env = env * np.exp(-t / max(0.45, (n / sr) * 0.8))
    elif character == "soft":
        w = (0.80 * np.sin(2.0 * np.pi * f * t)
             + 0.20 * np.sin(2.0 * np.pi * 2.0 * f * t)
             + 0.07 * np.sin(2.0 * np.pi * 3.0 * f * t))
        env = env * np.exp(-t / max(0.8, (n / sr) * 1.2))
    elif character == "square":
        w = additive(f, n, sr, 7, 1.0)
        env = env * np.exp(-t / max(0.6, n / sr))
    else:
        w = additive(f, n, sr, 6, 1.25)
        env = env * np.exp(-t / max(0.7, n / sr))
    return norm_peak(w * env)


def inst_pluck(f, n, sr, character="synth"):
    if n <= 8:
        return np.zeros(max(n, 0))
    t = _t(n, sr)
    env = fade_env(n, sr, 0.004, min(0.04, n / sr * 0.25)) * np.exp(-t / max(0.10, n / sr * 0.5))
    if character == "bell":
        w = fm_bell(f, n, sr, 1.5, 1.0, 0.08)
    elif character == "soft":
        w = additive(f, n, sr, 3, 1.8)
    else:
        w = additive(f, n, sr, 4, 1.2)
    return norm_peak(w * env)


def inst_kick(sr, rng, dur=0.30, f_start=150.0, f_end=44.0, decay=0.11, click=0.25):
    n = int(dur * sr)
    t = _t(n, sr)
    f = f_end + (f_start - f_end) * np.exp(-t / 0.035)
    body = np.sin(2.0 * np.pi * np.cumsum(f) / sr) * np.exp(-t / decay)
    ck = rng.standard_normal(n) * np.exp(-t / 0.004)
    ck = np.diff(ck, prepend=0.0)
    out = (body + click * ck) * fade_env(n, sr, 0.001, min(0.02, dur * 0.25))
    return norm_peak(out)


def inst_snare(sr, rng, dur=0.22, tone=185.0, decay=0.055, noise_tau=0.085):
    n = int(dur * sr)
    t = _t(n, sr)
    noise = np.diff(rng.standard_normal(n), prepend=0.0)
    body = (np.sin(2.0 * np.pi * tone * t) + 0.5 * np.sin(2.0 * np.pi * tone * 1.6 * t)) \
        * np.exp(-t / decay) * 0.55
    out = body + 0.9 * noise * np.exp(-t / noise_tau)
    return norm_peak(out * fade_env(n, sr, 0.001, 0.03))


def inst_hat(sr, rng, dur=0.06, decay=0.018):
    n = int(dur * sr)
    t = _t(n, sr)
    noise = rng.standard_normal(n)
    noise = np.diff(noise, n=2, prepend=[0.0, 0.0])  # 粗高通，突出高频
    env = fade_env(n, sr, 0.001, min(0.01, dur * 0.3)) * np.exp(-t / decay)
    return norm_peak(noise * env)


def inst_tom(sr, rng, f=110.0, dur=0.28, decay=0.085):
    n = int(dur * sr)
    t = _t(n, sr)
    fr = f + 0.55 * f * np.exp(-t / 0.04)
    body = np.sin(2.0 * np.pi * np.cumsum(fr) / sr) * np.exp(-t / decay)
    ck = np.diff(rng.standard_normal(n) * np.exp(-t / 0.004), prepend=0.0) * 0.25
    return norm_peak((body + ck) * fade_env(n, sr, 0.001, 0.03))


# --------------------------------------------------------------------------
# 环形混音器与循环卷积混响
# --------------------------------------------------------------------------
class CircularMix:
    """所有写入取模环绕，结果天然是 N 样本周期信号（无缝循环的关键）。"""

    def __init__(self, n: int):
        self.n = int(n)
        self.buf = np.zeros((self.n, 2), dtype=np.float64)

    def add_mono(self, x, onset, amp=1.0, pan=0.0):
        if len(x) == 0 or amp == 0.0:
            return
        idx = (int(round(onset)) + np.arange(len(x))) % self.n
        ang = (max(-1.0, min(1.0, float(pan))) + 1.0) * math.pi / 4.0
        gl = math.cos(ang) * math.sqrt(2.0)   # pan=0 时左右各 1.0
        gr = math.sin(ang) * math.sqrt(2.0)
        self.buf[idx, 0] += x * (amp * gl)
        self.buf[idx, 1] += x * (amp * gr)


def circular_reverb(buf, sr, rng, decay=1.4, wet=0.14, predelay=0.018):
    """FFT 循环卷积混响：IR 与整段做圆周卷积，输出仍然严格周期。"""
    n = len(buf)
    m = min(n, int(decay * sr))
    t = np.arange(m) / sr
    env = np.exp(-t / (decay / 6.9))  # 到 t=decay 时 -60 dB
    out = buf.copy()
    pre = min(m, int(predelay * sr))
    for ch in range(2):
        ir = rng.standard_normal(m) * env
        ir = np.convolve(ir, np.ones(3) / 3.0, mode="same")  # 轻微低通，混响更暖
        ir[:pre] = 0.0
        e = float(np.sqrt(np.sum(ir * ir)))
        if e > 1e-12:
            ir /= e
        wet_sig = np.fft.irfft(np.fft.rfft(buf[:, ch]) * np.fft.rfft(ir, n), n)
        out[:, ch] = (1.0 - wet) * buf[:, ch] + wet * wet_sig
    return out


# --------------------------------------------------------------------------
# BGM 旋律/节奏素材
# --------------------------------------------------------------------------
# 旋律 pattern: (拍偏移, 时值拍, 相对和弦根音的调内音级)
# 音级 0=根音, 2=三音, 4=五音, 7=高八度根音
CAMP_MEL = [
    [(0, 1.0, 4), (1, 0.5, 2), (1.5, 0.5, 4), (2, 1.0, 5), (3, 0.8, 4)],
    [(0, 1.5, 0), (1.5, 0.5, 2), (2, 1.0, 4), (3, 0.5, 2), (3.5, 0.4, 1)],
    [(0, 0.9, 2), (0.9, 0.6, 4), (1.5, 0.5, 2), (2, 1.2, 0), (3.2, 0.4, 2), (3.6, 0.3, 4)],
    [(0.5, 0.5, 4), (1.0, 1.0, 7), (2, 0.5, 5), (2.5, 0.5, 4), (3, 0.9, 2)],
]
CAMP_ORDER = [0, 1, 0, 2, 1, 0, 2, 1, 0, 1, 0, 2, 3, 1, 2, 3]

ACT1_MEL = [
    [(0, 0.45, 4), (0.5, 0.45, 4), (1, 0.45, 2), (1.5, 0.45, 4), (2, 0.9, 5), (3, 0.45, 4), (3.5, 0.45, 2)],
    [(0, 0.9, 7), (1, 0.45, 5), (1.5, 0.45, 4), (2, 0.45, 5), (2.5, 0.45, 4), (3, 0.45, 2), (3.5, 0.45, 0)],
    [(0, 0.45, 0), (0.5, 0.45, 2), (1, 0.45, 4), (1.5, 0.45, 5), (2, 0.9, 4), (3, 0.45, 2), (3.5, 0.45, 4)],
    [(0, 0.9, 5), (1, 0.45, 4), (1.5, 0.45, 2), (2, 0.45, 4), (2.5, 0.45, 5), (3, 0.9, 7)],
]
ACT1_ORDER = [0, 1, 0, 2, 1, 0, 2, 3, 0, 1, 0, 2, 1, 0, 3, 2, 0, 1, 0, 2, 3, 1, 2, 3]

ACT2_MEL = [
    [(0, 0.4, 4), (0.5, 0.25, 2), (0.75, 0.25, 0), (1, 0.4, 2), (1.5, 0.25, 4), (1.75, 0.25, 5),
     (2, 0.4, 4), (2.5, 0.4, 2), (3, 0.25, 4), (3.25, 0.25, 5), (3.5, 0.4, 7)],
    [(0, 0.75, 7), (1.0, 0.25, 5), (1.25, 0.25, 4), (1.5, 0.4, 2), (2, 0.75, 0), (3.0, 0.25, 2),
     (3.25, 0.25, 4), (3.5, 0.4, 5)],
    [(0, 0.25, 0), (0.25, 0.25, 2), (0.5, 0.25, 4), (0.75, 0.25, 5), (1, 0.4, 7), (1.5, 0.25, 5),
     (1.75, 0.25, 4), (2, 0.9, 2), (3, 0.25, 4), (3.25, 0.25, 5), (3.5, 0.4, 4)],
    [(0, 0.5, 5), (0.5, 0.25, 4), (0.75, 0.25, 2), (1, 0.9, 4), (2, 0.4, 2), (2.5, 0.4, 0),
     (3, 0.25, 2), (3.25, 0.25, 4), (3.5, 0.45, 2)],
]
ACT2_ORDER = [0, 0, 2, 1, 0, 0, 2, 3, 0, 2, 1, 0, 2, 0, 3, 1, 0, 0, 2, 1, 2, 0, 3, 3]

ACT3_MEL = [
    [(0, 0.6, 4), (0.75, 0.35, 2), (1.0, 0.35, 4), (1.5, 0.35, 5), (2.0, 0.6, 4), (2.75, 0.35, 7),
     (3.0, 0.35, 5), (3.5, 0.35, 4)],
    [(0, 0.35, 0), (0.5, 0.35, 2), (0.75, 0.35, 4), (1.5, 0.35, 5), (2.0, 0.85, 7), (3.0, 0.35, 5),
     (3.5, 0.35, 4)],
    [(0, 0.35, 4), (0.5, 0.35, 5), (1.0, 0.35, 7), (1.5, 0.35, 5), (2.0, 0.35, 4), (2.5, 0.35, 2),
     (3.0, 0.35, 4), (3.5, 0.5, 2)],
    [(0, 0.85, 5), (1.0, 0.35, 4), (1.5, 0.35, 2), (2.0, 0.35, 0), (2.5, 0.35, 2), (3.0, 0.85, 4)],
]
ACT3_ORDER = [0, 1, 0, 2, 1, 0, 2, 3, 0, 1, 0, 2, 1, 0, 3, 2, 0, 1, 0, 2, 1, 0, 2, 3, 0, 1, 0, 3]

BOSS_MEL = [
    [(0, 0.35, 0), (0.5, 0.2, 0), (0.75, 0.2, 0), (1.0, 0.35, 2), (1.5, 0.35, 4), (2.0, 0.35, 0),
     (2.5, 0.2, 0), (2.75, 0.2, 0), (3.0, 0.35, 5), (3.5, 0.35, 4)],
    [(0, 0.7, 7), (0.75, 0.35, 5), (1.5, 0.35, 4), (2.0, 0.35, 5), (2.5, 0.35, 4), (3.0, 0.35, 2),
     (3.5, 0.35, 0)],
    [(0, 0.35, 4), (0.5, 0.2, 4), (1.0, 0.35, 5), (1.5, 0.35, 4), (2.0, 0.2, 2), (2.25, 0.2, 2),
     (2.5, 0.35, 4), (3.0, 0.2, 5), (3.25, 0.2, 4), (3.5, 0.35, 2)],
    [(0, 0.8, 2), (1.0, 0.35, 4), (1.5, 0.35, 5), (2.0, 0.35, 7), (2.5, 0.35, 5), (3.0, 0.35, 4),
     (3.5, 0.35, 5)],
]
BOSS_ORDER = [0, 1, 0, 2, 1, 0, 2, 3, 0, 1, 0, 2, 1, 0, 3, 2,
              0, 1, 0, 2, 1, 0, 2, 3, 0, 1, 0, 2, 3, 1, 2, 3]


def _arp(degrees, step, gate=0.8):
    return [(i * step, step * gate, d) for i, d in enumerate(degrees)]


ARP_CAMP = _arp([7, 9, 11, 14, 11, 9, 11, 14], 0.5, 0.9)
ARP_ACT1 = _arp([7, 9, 11, 14, 11, 9, 7, 9], 0.5, 0.8)
ARP_ACT2 = _arp([7, 9, 11, 14, 11, 9, 7, 9, 7, 9, 11, 14, 11, 9, 7, 9], 0.25, 0.8)
ARP_ACT3 = _arp([7, 9, 11, 14, 11, 9, 7, 9, 11, 14, 11, 9, 7, 9, 11, 7], 0.25, 0.8)
ARP_BOSS = _arp([7, 7, 9, 11, 7, 7, 9, 11, 7, 7, 9, 11, 7, 9, 11, 14], 0.25, 0.8)


def _bass_drive():
    return [(i * 0.5, 0.42, 0, 0) for i in range(8)]


def _bass_sync():
    return [(0, 0.35, 0, 0), (0.5, 0.2, 0, 0), (0.75, 0.35, 0, 0), (1.5, 0.35, 0, 0),
            (2, 0.35, 0, 0), (2.5, 0.2, 0, 0), (3.0, 0.35, 0, 0), (3.5, 0.35, 2, 0)]


def _bass_pump16():
    pat = []
    for i in range(16):
        b = i * 0.25
        octv = 1 if i in (2, 6, 10, 14) else 0
        pat.append((b, 0.2, 0, octv))
    return pat


def _bass_gallop():
    pat = []
    for beat in range(4):
        pat += [(beat, 0.28, 0, 0), (beat + 0.5, 0.2, 0, 0), (beat + 0.75, 0.2, 0, 0)]
    pat[-1] = (3.75, 0.2, 2, 0)
    return pat


def _hats(step):
    k = int(round(4.0 / step))
    return [round(i * step, 4) for i in range(k) if i * step < 4.0 - 1e-9]


BGM_SPECS = [
    dict(
        key="bgm_camp", title="营地", seed_offset=11, bpm=72, bars=16,
        tonic_pc=2, mode="major",
        progression=[("D3", "maj7", 2), ("B2", "min7", 2), ("G3", "maj7", 2), ("A2", "7sus4", 2),
                     ("D3", "maj7", 2), ("F#3", "min7", 2), ("G3", "maj7", 2), ("A2", "dom7", 2)],
        pad=dict(amp=0.52, harmonics=4, attack=0.55, release=1.1, detune=4.0, rolloff=1.7),
        bass=dict(amp=0.25, character="soft", pattern=[(0, 1.8, 0, 0), (2, 0.9, 0, 0), (3, 0.9, 2, 0)]),
        arp=dict(amp=0.16, wave="soft", pattern=ARP_CAMP, pan=0.40),
        lead=dict(amp=0.30, character="bell", low=67, high=86, pan=0.10,
                  patterns=CAMP_MEL, order=CAMP_ORDER),
        drums=dict(kick=[0.0, 2.5], kick_amp=0.20, kick_dur=0.26, kick_f0=90.0, kick_f1=45.0,
                   kick_decay=0.10, kick_click=0.10, snare=[], snare_amp=0.0,
                   hat=_hats(0.5), hat_amp=0.045, hat_dur=0.05, hat_decay=0.012, fill=0),
        reverb=0.22, reverb_decay=1.8, peak=0.86,
    ),
    dict(
        key="bgm_act1", title="第一幕战斗", seed_offset=23, bpm=132, bars=24,
        tonic_pc=9, mode="minor",
        progression=[("A2", "min", 2), ("F3", "maj", 2), ("C3", "maj", 2), ("G3", "maj", 2),
                     ("A2", "min", 2), ("F3", "maj", 2), ("C3", "maj", 2), ("G3", "maj", 2),
                     ("D3", "min", 2), ("A2", "min", 2), ("F3", "maj", 2), ("E3", "min", 2)],
        pad=dict(amp=0.30, harmonics=5, attack=0.25, release=0.6, detune=5.0, rolloff=1.5),
        bass=dict(amp=0.42, character="saw", pattern=_bass_drive()),
        arp=dict(amp=0.15, wave="synth", pattern=ARP_ACT1, pan=0.45),
        lead=dict(amp=0.32, character="saw", low=64, high=88, pan=0.08,
                  patterns=ACT1_MEL, order=ACT1_ORDER),
        drums=dict(kick=[0.0, 2.0], kick_amp=0.75, snare=[1.0, 3.0], snare_amp=0.44,
                   hat=_hats(0.5), hat_amp=0.11, hat_dur=0.06, hat_decay=0.018,
                   open_hat=[3.5], open_hat_amp=0.10, fill=8),
        reverb=0.12, reverb_decay=1.2, peak=0.86,
    ),
    dict(
        key="bgm_act2", title="第二幕战斗", seed_offset=37, bpm=140, bars=24,
        tonic_pc=2, mode="minor",
        progression=[("D3", "min", 2), ("Bb2", "maj", 2), ("F3", "maj", 2), ("C3", "maj", 2),
                     ("D3", "min", 2), ("Bb2", "maj", 2), ("G3", "min", 2), ("A2", "min", 2),
                     ("D3", "min", 2), ("Bb2", "maj", 2), ("F3", "maj", 2), ("A2", "min", 2)],
        pad=dict(amp=0.28, harmonics=5, attack=0.20, release=0.5, detune=7.0, rolloff=1.4),
        bass=dict(amp=0.42, character="saw", pattern=_bass_sync()),
        arp=dict(amp=0.13, wave="synth", pattern=ARP_ACT2, pan=0.45),
        lead=dict(amp=0.30, character="square", low=64, high=88, pan=0.08,
                  patterns=ACT2_MEL, order=ACT2_ORDER),
        drums=dict(kick=[0.0, 1.5, 2.5], kick_amp=0.78, snare=[1.0, 3.0], snare_amp=0.46,
                   hat=_hats(0.25), hat_amp=0.085, hat_dur=0.05, hat_decay=0.014,
                   open_hat=[0.5, 1.5, 2.5, 3.5], open_hat_amp=0.10, open_hat_dur=0.16, fill=8),
        reverb=0.13, reverb_decay=1.3, peak=0.86,
    ),
    dict(
        key="bgm_act3", title="第三幕战斗", seed_offset=53, bpm=150, bars=28,
        tonic_pc=4, mode="minor",
        progression=[("E3", "min", 2), ("C3", "maj", 2), ("G3", "maj", 2), ("D3", "maj", 2),
                     ("E3", "min", 2), ("C3", "maj", 2), ("A2", "min", 2), ("B2", "min", 2),
                     ("E3", "min", 2), ("C3", "maj", 2), ("G3", "maj", 2), ("D3", "maj", 2),
                     ("E3", "min", 1), ("C3", "maj", 1), ("B2", "min", 2)],
        pad=dict(amp=0.26, harmonics=5, attack=0.18, release=0.45, detune=6.0, rolloff=1.4),
        bass=dict(amp=0.40, character="saw", pattern=_bass_pump16()),
        arp=dict(amp=0.13, wave="synth", pattern=ARP_ACT3, pan=0.45),
        lead=dict(amp=0.32, character="saw", low=64, high=88, pan=0.08,
                  patterns=ACT3_MEL, order=ACT3_ORDER),
        drums=dict(kick=[0.0, 1.0, 2.0, 3.0], kick_amp=0.76, snare=[1.0, 3.0], snare_amp=0.44,
                   hat=_hats(0.25), hat_amp=0.08, hat_dur=0.05, hat_decay=0.013,
                   open_hat=[0.5, 1.5, 2.5, 3.5], open_hat_amp=0.13, open_hat_dur=0.20, fill=8),
        reverb=0.12, reverb_decay=1.2, peak=0.86,
    ),
    dict(
        key="bgm_boss", title="首领战", seed_offset=71, bpm=160, bars=32,
        tonic_pc=0, mode="harmonic_minor",
        progression=[("C3", "min", 2), ("Ab3", "maj", 2), ("F3", "min", 2), ("G3", "maj", 2),
                     ("C3", "min", 2), ("Ab3", "maj", 2), ("F3", "min", 2), ("G3", "maj", 2),
                     ("C3", "min", 1), ("Ab3", "maj", 1), ("F3", "min", 1), ("G3", "maj", 1),
                     ("C3", "min", 1), ("Ab3", "maj", 1), ("G3", "maj", 2),
                     ("C3", "min", 2), ("Ab3", "maj", 2), ("F3", "min", 2), ("G3", "maj", 2)],
        pad=dict(amp=0.28, harmonics=6, attack=0.15, release=0.4, detune=6.0, rolloff=1.3),
        bass=dict(amp=0.42, character="saw", pattern=_bass_gallop()),
        arp=dict(amp=0.12, wave="synth", pattern=ARP_BOSS, pan=0.45),
        lead=dict(amp=0.32, character="saw", low=64, high=89, pan=0.08,
                  patterns=BOSS_MEL, order=BOSS_ORDER),
        drums=dict(kick=[0.0, 0.75, 1.5, 2.0, 2.75, 3.5], kick_amp=0.80, snare=[1.0, 3.0],
                   snare_amp=0.48, hat=_hats(0.25), hat_amp=0.08, hat_dur=0.05, hat_decay=0.013,
                   open_hat=[0.5, 1.5, 2.5, 3.5], open_hat_amp=0.12, open_hat_dur=0.18, fill=8),
        reverb=0.12, reverb_decay=1.2, peak=0.86,
    ),
]


def build_bgm(spec, seed: int):
    """按 spec 合成一首严格 N 样本周期的立体声 BGM，返回 (N, 2) float64。"""
    sr = FS
    rng = np.random.default_rng(seed)
    bpm = float(spec["bpm"])
    bars = int(spec["bars"])
    total_beats = bars * 4
    n = int(round(total_beats * 60.0 / bpm * sr))

    def pos(beat: float) -> int:
        return int(round(beat * n / total_beats))

    chord_bars = []
    for root_name, quality, nb in spec["progression"]:
        chord_bars += [(nm(root_name), quality)] * nb
    if len(chord_bars) != bars:
        raise ValueError(f"{spec['key']}: 和弦小节数 {len(chord_bars)} != bars {bars}")

    scale = scale_pitches(spec["tonic_pc"], spec["mode"], low=24, high=132)
    mix = CircularMix(n)

    # ---- 1) Pad 铺底：按连续和弦段渲染，尾音超界自动环绕 ----
    pad = spec.get("pad")
    if pad:
        attack = pad["attack"]
        release = pad["release"]
        rel_n = int(round(release * sr))
        att_n = int(round(attack * sr))
        b0 = 0
        while b0 < bars:
            root, quality = chord_bars[b0]
            b1 = b0 + 1
            while b1 < bars and chord_bars[b1] == (root, quality):
                b1 += 1
            start_s = pos(b0 * 4)
            end_s = pos(b1 * 4)
            note_len = (end_s - start_s) + rel_n
            onset = start_s - att_n if b0 == 0 else start_s  # 首和弦预先起音，循环点处已是稳态
            tones = [root + 12 + iv for iv in CHORD_INTERVALS[quality]]
            for i, m in enumerate(tones):
                pan = -0.45 + 0.9 * i / max(1, len(tones) - 1)
                w = inst_pad(hz(m), note_len, sr, harmonics=pad["harmonics"],
                             attack=attack, release=release,
                             detune=pad.get("detune", 5.0), rolloff=pad.get("rolloff", 1.6))
                mix.add_mono(w, onset, amp=pad["amp"] / math.sqrt(len(tones)), pan=pan)
            b0 = b1

    # ---- 2) Bass 贝斯 ----
    bass = spec.get("bass")
    if bass:
        for bar in range(bars):
            root, quality = chord_bars[bar]
            ivs = CHORD_INTERVALS[quality]
            bass_root = root - 12
            for (b, d, tone_idx, octv) in bass["pattern"]:
                m = bass_root + ivs[min(tone_idx, len(ivs) - 1)] + 12 * octv
                start = pos(bar * 4 + b)
                length = max(32, pos(bar * 4 + b + d) - start)
                w = inst_bass(hz(m), int(length * 0.94), sr, character=bass.get("character", "saw"))
                mix.add_mono(w, start, amp=bass["amp"], pan=0.0)

    # ---- 3) Arp 分解和弦 ----
    arp = spec.get("arp")
    if arp:
        for bar in range(bars):
            root, quality = chord_bars[bar]
            for j, (b, d, deg) in enumerate(arp["pattern"]):
                m = degree_note(scale, root, deg, 55, 96)
                start = pos(bar * 4 + b)
                length = max(int(0.06 * sr), pos(bar * 4 + b + d) - start)
                w = inst_pluck(hz(m), length, sr, character=arp.get("wave", "synth"))
                pan = arp.get("pan", 0.45 if j % 2 else -0.45)
                mix.add_mono(w, start, amp=arp["amp"], pan=pan)

    # ---- 4) Lead 主旋律 ----
    lead = spec.get("lead")
    if lead:
        for bar in range(bars):
            root, quality = chord_bars[bar]
            pat = lead["patterns"][lead["order"][bar % len(lead["order"])]]
            for (b, d, deg) in pat:
                m = degree_note(scale, root, deg, lead["low"], lead["high"])
                start = pos(bar * 4 + b)
                length = max(int(0.05 * sr), pos(bar * 4 + b + d) - start)
                w = inst_lead(hz(m), int(length * 0.95), sr, character=lead.get("character", "saw"))
                mix.add_mono(w, start, amp=lead["amp"], pan=lead.get("pan", 0.08))

    # ---- 5) Drums 鼓组 ----
    drums = spec.get("drums")
    if drums:
        fill_every = int(drums.get("fill", 0))
        for bar in range(bars):
            fill_bar = bool(fill_every) and ((bar + 1) % fill_every == 0)
            for b in drums.get("kick", []):
                w = inst_kick(sr, rng, dur=drums.get("kick_dur", 0.30),
                              f_start=drums.get("kick_f0", 150.0),
                              f_end=drums.get("kick_f1", 44.0),
                              decay=drums.get("kick_decay", 0.11),
                              click=drums.get("kick_click", 0.25))
                mix.add_mono(w, pos(bar * 4 + b), amp=drums.get("kick_amp", 0.7), pan=0.0)
            for b in drums.get("snare", []):
                if fill_bar and abs(b - 3.0) < 1e-9:
                    continue  # 由 fill 接管第 4 拍的军鼓
                w = inst_snare(sr, rng)
                mix.add_mono(w, pos(bar * 4 + b), amp=drums.get("snare_amp", 0.42), pan=0.04)
            for b in drums.get("hat", []):
                w = inst_hat(sr, rng, dur=drums.get("hat_dur", 0.06),
                             decay=drums.get("hat_decay", 0.018))
                mix.add_mono(w, pos(bar * 4 + b), amp=drums.get("hat_amp", 0.10), pan=-0.15)
            for b in drums.get("open_hat", []):
                w = inst_hat(sr, rng, dur=drums.get("open_hat_dur", 0.25), decay=0.09)
                mix.add_mono(w, pos(bar * 4 + b), amp=drums.get("open_hat_amp", 0.10), pan=0.20)
            if fill_bar:
                for i, b in enumerate([3.0, 3.25, 3.5, 3.75]):
                    if i < 2:
                        w = inst_snare(sr, rng, dur=0.16)
                        mix.add_mono(w, pos(bar * 4 + b), amp=drums.get("snare_amp", 0.42) * 0.85,
                                     pan=0.04)
                    else:
                        w = inst_tom(sr, rng, f=115.0 if i == 2 else 88.0)
                        mix.add_mono(w, pos(bar * 4 + b), amp=drums.get("snare_amp", 0.42) * 1.05,
                                     pan=-0.25 if i == 2 else 0.25)

    # ---- 6) 混响 + 去直流 + 峰值归一 ----
    wet = float(spec.get("reverb", 0.12))
    if wet > 0.0:
        mix.buf = circular_reverb(mix.buf, sr, rng, decay=spec.get("reverb_decay", 1.4), wet=wet)
    buf = mix.buf
    buf -= buf.mean(axis=0, keepdims=True)
    buf = norm_peak(buf, spec.get("peak", 0.86))
    # 循环点定位：整段信号已是严格 N 样本周期，这里只做圆周位移（np.roll），
    # 把循环切点从“小节线下拍起音”挪到十六分音符间隙（0.1875 拍处），
    # 使切点两侧 10ms 窗口都不含鼓/贝斯/主旋律的瞬态起音，首尾能量更均衡；
    # 圆周位移不改变信号的周期性，无缝循环仍由“第 N 样本 == 第 0 样本”保证。
    seam_shift = int(round(0.1875 * n / total_beats))
    buf = np.roll(buf, -seam_shift, axis=0)
    return buf


# --------------------------------------------------------------------------
# SFX
# --------------------------------------------------------------------------
def write_ogg(path, data, sr=FS, block=8192):
    """分块写 OGG Vorbis。

    注意：本机 libsndfile 1.2.2 + soundfile 0.14.0 对 40s 级立体声一次性
    sf.write() 会 Windows stack overflow（sf_writef_double 栈溢出）；按 8192
    帧分块用 SoundFile.write 可稳定写入（实测 45s 立体声 0.6s 内完成）。
    """
    x = np.ascontiguousarray(data, dtype=np.float32)
    channels = 1 if x.ndim == 1 else x.shape[1]
    with sf.SoundFile(str(path), "w", samplerate=sr, channels=channels,
                      format="OGG", subtype="VORBIS") as f:
        for i in range(0, len(x), block):
            f.write(x[i:i + block])
    return path


def mix_add(buf, x, at=0.0, sr=FS, amp=1.0):
    if len(x) == 0:
        return
    i = int(round(at * sr))
    if i >= len(buf):
        return
    if i < 0:
        x = x[-i:]
        i = 0
    j = min(len(buf), i + len(x))
    if j > i:
        buf[i:j] += amp * x[: j - i]


def finish_sfx(x, peak=0.85, sr=FS):
    """去直流、5ms/15ms 边缘淡入淡出、峰值归一，防爆音。"""
    x = np.asarray(x, dtype=np.float64).copy()
    x -= x.mean()
    n = len(x)
    fi = min(n // 2, int(0.004 * sr))
    fo = min(n // 2, int(0.015 * sr))
    if fi > 1:
        x[:fi] *= 0.5 - 0.5 * np.cos(np.pi * np.arange(fi) / (fi - 1))
    if fo > 1:
        x[-fo:] *= 0.5 + 0.5 * np.cos(np.pi * np.arange(fo) / (fo - 1))
    return norm_peak(x, peak)


def _note_segment(f, dur, tau, attack=0.002, release=0.03, harmonics=(1.0, 0.35, 0.18)):
    m = int(dur * FS)
    t = np.arange(m) / FS
    w = np.zeros(m)
    for k, a in enumerate(harmonics, start=1):
        if f * k < FS * 0.45:
            w += a * np.sin(2.0 * np.pi * f * k * t)
    env = fade_env(m, FS, attack, release) * np.exp(-t / tau)
    return w * env


def sfx_card_pick(rng):
    dur = 0.38
    n = int(dur * FS)
    t = np.arange(n) / FS
    buf = np.zeros(n)
    # 抽牌“刷”声：上扫频 + 短促拨弦
    m = int(0.16 * FS)
    fwip = chirp(600.0, 6600.0, m, FS, sweep_tau=0.05) * np.exp(-np.arange(m) / FS / 0.06)
    mix_add(buf, fwip, 0.0, amp=0.45)
    pluck = (0.8 * np.sin(2 * np.pi * 880.0 * t) + 0.4 * np.sin(2 * np.pi * 1320.0 * t))
    buf += 0.7 * pluck * np.exp(-t / 0.07) * fade_env(n, FS, 0.003, 0.05)
    sp = (np.sin(2 * np.pi * 2637.0 * t) + 0.6 * np.sin(2 * np.pi * 3520.0 * t))
    buf += 0.18 * sp * np.exp(-np.maximum(t - 0.10, 0) / 0.06) * (t >= 0.10)
    return finish_sfx(buf)


def sfx_door_open(rng):
    dur = 1.30
    n = int(dur * FS)
    t = np.arange(n) / FS
    buf = np.zeros(n)
    # 开门轴转吱呀：缓慢上行的锯齿音 + 抖动
    f = 88.0 + 66.0 * np.clip(t / 0.9, 0.0, 1.0) ** 0.7
    wob = 1.0 + 0.045 * np.sin(2.0 * np.pi * 9.0 * t)
    phase = 2.0 * np.pi * np.cumsum(f * wob) / FS
    creak = sum(np.sin(k * phase) / (k ** 1.25) for k in range(1, 5))
    creak *= fade_env(n, FS, 0.07, 0.35) * np.exp(-t / 0.9) * (0.85 + 0.15 * np.sin(2 * np.pi * 3.0 * t))
    buf += 0.55 * creak
    # 门扇摩擦噪声
    nz = np.diff(rng.standard_normal(n), prepend=0.0)
    buf += 0.10 * nz * fade_env(n, FS, 0.08, 0.35) * np.exp(-t / 0.45)
    # 起始闷响
    thud_n = int(0.28 * FS)
    thud = chirp(130.0, 52.0, thud_n, FS, sweep_tau=0.04) * np.exp(-np.arange(thud_n) / FS / 0.09)
    mix_add(buf, thud, 0.0, amp=0.6)
    # 门锁“咔哒”
    cn = int(0.06 * FS)
    ct = np.arange(cn) / FS
    click = np.diff(rng.standard_normal(cn), prepend=0.0) * np.exp(-ct / 0.008)
    mix_add(buf, click, 1.02, amp=0.35)
    mix_add(buf, _note_segment(760.0, 0.12, 0.04, 0.001, 0.03), 1.02, amp=0.18)
    return finish_sfx(buf)


def sfx_hit(rng):
    dur = 0.28
    n = int(dur * FS)
    t = np.arange(n) / FS
    buf = np.zeros(n)
    thump = chirp(210.0, 55.0, n, FS, sweep_tau=0.03) * np.exp(-t / 0.055)
    buf += 0.95 * thump
    noise = np.diff(rng.standard_normal(n), prepend=0.0)
    buf += 0.42 * noise * np.exp(-t / 0.028)
    buf += 0.25 * np.sin(2 * np.pi * 240.0 * t) * np.exp(-t / 0.03)
    return finish_sfx(buf, 0.86)


def sfx_hurt(rng):
    dur = 0.50
    n = int(dur * FS)
    t = np.arange(n) / FS
    buf = np.zeros(n)
    # 下坠的受伤音（220→110Hz），叠加颤音
    f = 150.0 + 300.0 * np.exp(-t / 0.18)
    wob = 1.0 + 0.04 * np.sin(2 * np.pi * 22.0 * t)
    phase = 2.0 * np.pi * np.cumsum(f * wob) / FS
    w = sum(np.sin(k * phase) / (k ** 1.2) for k in range(1, 6))
    buf += 0.6 * w * fade_env(n, FS, 0.01, 0.12) * np.exp(-t / 0.22)
    nz = np.diff(rng.standard_normal(n), prepend=0.0)
    buf += 0.30 * nz * np.exp(-t / 0.035)
    thud = chirp(140.0, 60.0, n, FS, sweep_tau=0.04) * np.exp(-t / 0.08)
    buf += 0.5 * thud
    return finish_sfx(buf)


def sfx_coin(rng):
    dur = 0.55
    n = int(dur * FS)
    buf = np.zeros(n)
    mix_add(buf, _note_segment(987.77, 0.11, 0.08, harmonics=(1.0, 0.35, 0.18)), 0.0, amp=0.7)
    mix_add(buf, _note_segment(1318.51, 0.45, 0.14, harmonics=(1.0, 0.35, 0.18)), 0.075, amp=0.95)
    mix_add(buf, _note_segment(2637.02, 0.25, 0.05, harmonics=(1.0, 0.2)), 0.075, amp=0.12)
    return finish_sfx(buf, 0.86)


def sfx_relic(rng):
    dur = 1.60
    n = int(dur * FS)
    buf = np.zeros(n)
    # 上行钟声琶音（E 大调：E5 G#5 B5 E6）+ 轻回声
    for f, st in [(659.25, 0.0), (830.61, 0.11), (987.77, 0.22), (1318.51, 0.34)]:
        m = int(0.75 * FS)
        tt = np.arange(m) / FS
        env = fade_env(m, FS, 0.003, 0.25) * np.exp(-tt / 0.28)
        sig = fm_bell(f, m, FS, 2.0, 1.6, 0.15) * env
        mix_add(buf, sig, st, amp=0.5)
        mix_add(buf, sig, st + 0.18, amp=0.15)
    # 高频微光
    ts = np.arange(n) / FS
    sh = np.diff(rng.standard_normal(n), prepend=0.0)
    buf += 0.045 * sh * np.exp(-((ts - 0.25) / 0.25) ** 2)
    return finish_sfx(buf)


def sfx_death(rng):
    dur = 1.75
    n = int(dur * FS)
    t = np.arange(n) / FS
    buf = np.zeros(n)
    # 下坠的小三和弦滑音（约 1.4 个八度）
    glide = 2.0 ** (-t / 1.3)
    fbase = 330.0 * glide
    for ratio, amp in [(1.0, 0.6), (1.189, 0.35), (0.5, 0.5)]:
        phase = 2.0 * np.pi * np.cumsum(fbase * ratio) / FS
        w = sum(np.sin(k * phase) / (k ** 1.3) for k in range(1, 5))
        buf += amp * w * fade_env(n, FS, 0.02, 0.25) * np.exp(-t / 0.75)
    # 低频轰鸣
    rum = np.convolve(rng.standard_normal(n), np.ones(40) / 40.0, mode="same")
    buf += 0.45 * rum * fade_env(n, FS, 0.03, 0.3) * np.exp(-t / 0.6)
    buf += 0.30 * np.sin(2 * np.pi * 55.0 * t) * fade_env(n, FS, 0.05, 0.3) * np.exp(-t / 0.5)
    return finish_sfx(buf)


def sfx_victory(rng):
    dur = 1.80
    n = int(dur * FS)
    buf = np.zeros(n)

    def brass(f, dur_s, tau, harmonics=6):
        m = int(dur_s * FS)
        tt = np.arange(m) / FS
        env = fade_env(m, FS, 0.012, 0.18) * np.exp(-tt / tau)
        w = np.zeros(m)
        for k in range(1, harmonics + 1):
            if f * k < FS * 0.45:
                w += np.sin(2.0 * np.pi * f * k * tt) / (k ** 1.1)
        return w * env

    # 号角式上行琶音 C5 E5 G5 C6
    for f, st in [(523.25, 0.0), (659.25, 0.10), (783.99, 0.20), (1046.5, 0.30)]:
        mix_add(buf, brass(f, 0.55, 0.30), st, amp=0.5)
    # 收束大和弦
    for f, amp in [(523.25, 0.28), (659.25, 0.24), (783.99, 0.22), (1046.5, 0.14)]:
        mix_add(buf, brass(f, 1.25, 0.8), 0.42, amp=amp)
    mix_add(buf, brass(130.81, 1.30, 0.9, 4), 0.05, amp=0.40)
    # 高音铃铛
    m = int(0.7 * FS)
    tt = np.arange(m) / FS
    bell = fm_bell(2093.0, m, FS, 2.0, 1.0, 0.12) * np.exp(-tt / 0.25) * fade_env(m, FS, 0.003, 0.1)
    mix_add(buf, bell, 0.50, amp=0.14)
    mix_add(buf, bell, 0.68, amp=0.09)
    return finish_sfx(buf)


def sfx_event(rng):
    dur = 0.95
    n = int(dur * FS)
    t = np.arange(n) / FS
    buf = np.zeros(n)
    # 神秘涌起：上行五度泛音 + 噪声气流 + 钟声 ping
    f = 196.0 + 80.0 * (t / dur) ** 1.5
    swell = np.sin(np.pi * np.clip(t / dur, 0.0, 1.0)) ** 1.2
    for ratio, amp in [(1.0, 0.5), (1.5, 0.30), (2.0, 0.18)]:
        ph = 2.0 * np.pi * np.cumsum(f * ratio) / FS
        w = np.sin(ph) + 0.3 * np.sin(2.0 * ph) + 0.15 * np.sin(3.0 * ph)
        buf += amp * w * swell
    nz = np.convolve(rng.standard_normal(n), np.ones(12) / 12.0, mode="same")
    buf += 0.30 * nz * swell ** 2
    m = int(0.7 * FS)
    tt = np.arange(m) / FS
    ping = fm_bell(880.0, m, FS, 1.5, 1.8, 0.15) * np.exp(-tt / 0.25) * fade_env(m, FS, 0.003, 0.2)
    mix_add(buf, ping, 0.12, amp=0.35)
    mix_add(buf, ping, 0.42, amp=0.14)
    return finish_sfx(buf)


def sfx_shop(rng):
    dur = 0.70
    n = int(dur * FS)
    buf = np.zeros(n)
    # 收银机按键
    cn = int(0.06 * FS)
    ct = np.arange(cn) / FS
    clack = np.diff(rng.standard_normal(cn), prepend=0.0) * np.exp(-ct / 0.012)
    mix_add(buf, clack, 0.0, amp=0.5)
    # 叮当双音
    mix_add(buf, _note_segment(1567.98, 0.55, 0.12, harmonics=(1.0, 0.4, 0.2)), 0.05, amp=0.5)
    mix_add(buf, _note_segment(2093.0, 0.55, 0.15, harmonics=(1.0, 0.4, 0.2)), 0.12, amp=0.55)
    mix_add(buf, _note_segment(1567.98, 0.35, 0.10, harmonics=(1.0, 0.3)), 0.30, amp=0.28)
    mix_add(buf, _note_segment(2637.0, 0.40, 0.14, harmonics=(1.0, 0.3)), 0.30, amp=0.28)
    return finish_sfx(buf)


SFX_SPECS = [
    ("sfx_card_pick", "选牌", sfx_card_pick),
    ("sfx_door_open", "开门", sfx_door_open),
    ("sfx_hit", "命中", sfx_hit),
    ("sfx_hurt", "受伤", sfx_hurt),
    ("sfx_coin", "金币", sfx_coin),
    ("sfx_relic", "遗物获得", sfx_relic),
    ("sfx_death", "死亡", sfx_death),
    ("sfx_victory", "胜利", sfx_victory),
    ("sfx_event", "事件", sfx_event),
    ("sfx_shop", "商店购买", sfx_shop),
]


# --------------------------------------------------------------------------
# 产物检查
# --------------------------------------------------------------------------
def analyze_audio(path: Path):
    info = {"path": str(path), "file": path.name}
    if not path.is_file():
        info.update(exists=False, ogg_magic=False, bytes=0)
        return info
    info["exists"] = True
    info["bytes"] = path.stat().st_size
    with open(path, "rb") as fh:
        info["ogg_magic"] = fh.read(4) == b"OggS"
    data, sr = sf.read(str(path), dtype="float64", always_2d=True)
    frames, channels = data.shape
    win = max(1, int(round(0.010 * sr)))
    head = data[:win]
    tail = data[frames - win:]
    rms_head = float(np.sqrt(np.mean(head ** 2)))
    rms_tail = float(np.sqrt(np.mean(tail ** 2)))
    eps = 1e-12
    energy_db = abs(20.0 * math.log10((rms_head + eps) / (rms_tail + eps)))
    diff = np.abs(np.diff(data, axis=0))
    info.update(
        frames=int(frames),
        channels=int(channels),
        samplerate=int(sr),
        duration=frames / float(sr),
        peak=float(np.max(np.abs(data))),
        rms=float(np.sqrt(np.mean(data ** 2))),
        head_rms=rms_head,
        tail_rms=rms_tail,
        head_tail_db=float(energy_db),
        seam_step=float(np.max(np.abs(data[0] - data[-1]))),
        diff_rms=float(np.sqrt(np.mean(diff ** 2))),
        diff_p999=float(np.percentile(diff, 99.9)),
        clipped_samples=int(np.sum(np.abs(data) >= 0.999)),
    )
    return info


def _db(x: float) -> str:
    return f"{20.0 * math.log10(max(x, 1e-12)):.2f}"


def evaluate(out_dir: Path, seed: int):
    bgm_rows = []
    for spec in BGM_SPECS:
        path = out_dir / f"{spec['key']}.ogg"
        info = analyze_audio(path)
        ok = bool(
            info.get("exists") and info.get("ogg_magic")
            and 30.0 <= info.get("duration", 0.0) <= 60.0
            and info.get("samplerate") == FS
            and info.get("peak", 1.0) < 0.95
            and info.get("head_tail_db", 99.0) <= 3.0
            and info.get("seam_step", 1.0) <= info.get("diff_p999", 0.0)
            and info.get("seam_step", 1.0) <= 0.05
        )
        info.update(key=spec["key"], title=spec["title"], bpm=spec["bpm"], bars=spec["bars"], ok=ok)
        bgm_rows.append(info)

    sfx_rows = []
    for i, (key, title, fn) in enumerate(SFX_SPECS):
        path = out_dir / f"{key}.ogg"
        info = analyze_audio(path)
        ok = bool(
            info.get("exists") and info.get("ogg_magic")
            and 0.0 < info.get("duration", 0.0) <= 2.0
            and info.get("samplerate") == FS
            and info.get("peak", 1.0) < 0.95
        )
        info.update(key=key, title=title, ok=ok)
        sfx_rows.append(info)

    all_ok = all(r["ok"] for r in bgm_rows) and all(r["ok"] for r in sfx_rows) and len(bgm_rows) == 5 and len(sfx_rows) == 10
    return {"seed": seed, "bgm": bgm_rows, "sfx": sfx_rows, "all_ok": all_ok}


def render_checks_md(result, out_dir: Path, env_note: str):
    lines = []
    lines.append("# M0-3 音频探针自动检查结果")
    lines.append("")
    lines.append(f"- 生成时间（本地）: {time.strftime('%Y-%m-%d %H:%M:%S')}")
    lines.append(f"- seed: {result['seed']}")
    lines.append(f"- 环境: {env_note}")
    lines.append(f"- 输出目录: `{out_dir}`")
    lines.append("- 生成命令: `python tools/synth_audio.py`（默认输出到 `assets/audio-probe/`）")
    lines.append("")
    lines.append("## BGM（5 首）")
    lines.append("判据：文件存在且 OggS 魔数；时长 30–60 s；采样率 44100 Hz；峰值 < 0.95；首尾 10 ms RMS 能量差 ≤ 3 dB；循环接缝跳变 ≤ 文件内相邻样本差 99.9 分位且 ≤ 0.05（绝对）。")
    lines.append("")
    lines.append("| 文件 | 时长 s | 采样率 | 声道 | 峰值 | RMS dBFS | 首尾10ms能量差 dB | 接缝跳变 | 文件内 diff p99.9 | 结论 |")
    lines.append("|---|---:|---:|---:|---:|---:|---:|---:|---:|---|")
    for r in result["bgm"]:
        if not r.get("exists"):
            lines.append(f"| {r['key']}.ogg | - | - | - | - | - | - | - | - | FAIL（不存在） |")
            continue
        lines.append(
            f"| {r['key']}.ogg | {r['duration']:.3f} | {r['samplerate']} | {r['channels']} | "
            f"{r['peak']:.4f} | {_db(r['rms'])} | {r['head_tail_db']:.2f} | {r['seam_step']:.4f} | "
            f"{r['diff_p999']:.4f} | {'PASS' if r['ok'] else 'FAIL'} |"
        )
    lines.append("")
    lines.append("## SFX（10 个）")
    lines.append("判据：文件存在且 OggS 魔数；时长 ≤ 2 s；采样率 44100 Hz；峰值 < 0.95。")
    lines.append("")
    lines.append("| 文件 | 时长 s | 采样率 | 声道 | 峰值 | RMS dBFS | 结论 |")
    lines.append("|---|---:|---:|---:|---:|---:|---|")
    for r in result["sfx"]:
        if not r.get("exists"):
            lines.append(f"| {r['key']}.ogg | - | - | - | - | - | FAIL（不存在） |")
            continue
        lines.append(
            f"| {r['key']}.ogg | {r['duration']:.3f} | {r['samplerate']} | {r['channels']} | "
            f"{r['peak']:.4f} | {_db(r['rms'])} | {'PASS' if r['ok'] else 'FAIL'} |"
        )
    lines.append("")
    total_bytes = sum(r.get("bytes", 0) for r in result["bgm"] + result["sfx"])
    bgm_ok = sum(1 for r in result["bgm"] if r["ok"])
    sfx_ok = sum(1 for r in result["sfx"] if r["ok"])
    lines.append("## 汇总")
    lines.append("")
    lines.append(f"- BGM: {bgm_ok}/{len(result['bgm'])} PASS；SFX: {sfx_ok}/{len(result['sfx'])} PASS")
    lines.append(f"- 20 个 OGG 总大小: {total_bytes} bytes ({total_bytes / 1024 / 1024:.2f} MB)")
    lines.append(f"- 离线合成与产物检查总判定: **{'PASS' if result['all_ok'] else 'FAIL'}**")
    lines.append("- 游戏内资源包加载 / `/playsound` 播放：**未验证**（本探针不启动服务端）。")
    lines.append("")
    return "\n".join(lines) + "\n"


def print_summary(result):
    print("=" * 78)
    print(f"{'file':<22} {'dur_s':>8} {'sr':>6} {'ch':>3} {'peak':>8} {'head/tail dB':>12} {'seam':>8} {'result':>7}")
    print("-" * 78)
    for r in result["bgm"]:
        if not r.get("exists"):
            print(f"{r['key'] + '.ogg':<22} MISSING  -> FAIL")
            continue
        print(f"{r['key'] + '.ogg':<22} {r['duration']:>8.3f} {r['samplerate']:>6} {r['channels']:>3} "
              f"{r['peak']:>8.4f} {r['head_tail_db']:>12.2f} {r['seam_step']:>8.4f} {'PASS' if r['ok'] else 'FAIL':>7}")
    for r in result["sfx"]:
        if not r.get("exists"):
            print(f"{r['key'] + '.ogg':<22} MISSING  -> FAIL")
            continue
        print(f"{r['key'] + '.ogg':<22} {r['duration']:>8.3f} {r['samplerate']:>6} {r['channels']:>3} "
              f"{r['peak']:>8.4f} {'-':>12} {'-':>8} {'PASS' if r['ok'] else 'FAIL':>7}")
    print("-" * 78)
    total_bytes = sum(r.get("bytes", 0) for r in result["bgm"] + result["sfx"])
    print(f"BGM PASS {sum(1 for r in result['bgm'] if r['ok'])}/{len(result['bgm'])} | "
          f"SFX PASS {sum(1 for r in result['sfx'] if r['ok'])}/{len(result['sfx'])} | "
          f"total {total_bytes} bytes ({total_bytes / 1024 / 1024:.2f} MB) | "
          f"OVERALL {'PASS' if result['all_ok'] else 'FAIL'}")
    print("=" * 78)


# --------------------------------------------------------------------------
# 主流程
# --------------------------------------------------------------------------
def main(argv=None):
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    ap = argparse.ArgumentParser(description="合成 5 首循环 BGM + 10 个 SFX（OGG Vorbis）并做产物检查")
    ap.add_argument("--out", default=str(DEFAULT_OUT), help="输出目录（默认 projects/bounty-abyss/assets/audio-probe）")
    ap.add_argument("--seed", type=int, default=SEED_DEFAULT, help="随机种子（确定性生成）")
    ap.add_argument("--only", choices=["all", "bgm", "sfx"], default="all")
    ap.add_argument("--skip-render", action="store_true", help="只检查已有产物，不重新合成")
    args = ap.parse_args(argv)

    out_dir = Path(args.out).resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    t0 = time.time()

    if not args.skip_render:
        if args.only in ("all", "bgm"):
            for spec in BGM_SPECS:
                t1 = time.time()
                arr = build_bgm(spec, args.seed + spec["seed_offset"])
                path = out_dir / f"{spec['key']}.ogg"
                write_ogg(path, arr, FS)
                print(f"[bgm] {path.name} rendered in {time.time() - t1:.1f}s "
                      f"({arr.shape[0] / FS:.2f}s, {path.stat().st_size} bytes)")
        if args.only in ("all", "sfx"):
            for i, (key, title, fn) in enumerate(SFX_SPECS):
                rng = np.random.default_rng(args.seed + 500 + i * 17)
                x = fn(rng)
                if not (0 < len(x) <= int(2.0 * FS)):
                    raise RuntimeError(f"{key}: 时长超出 2 秒: {len(x) / FS:.3f}s")
                path = out_dir / f"{key}.ogg"
                write_ogg(path, x, FS)
                print(f"[sfx] {path.name} rendered ({len(x) / FS:.3f}s, {path.stat().st_size} bytes)")

    result = evaluate(out_dir, args.seed)
    result["generated_at"] = time.strftime("%Y-%m-%d %H:%M:%S")
    result["elapsed_s"] = round(time.time() - t0, 2)
    result["numpy"] = np.__version__
    result["soundfile"] = getattr(sf, "__version__", "?")
    result["libsndfile"] = getattr(sf, "__libsndfile_version__", "?")
    result["python"] = sys.version.split()[0]
    result["out_dir"] = str(out_dir)

    json_path = out_dir / "audio_probe_checks.json"
    md_path = out_dir / "audio_probe_checks.md"
    with open(json_path, "w", encoding="utf-8") as fh:
        json.dump(result, fh, ensure_ascii=False, indent=2)
    env_note = (f"Python {result['python']} / numpy {result['numpy']} / "
                f"soundfile {result['soundfile']} (libsndfile {result['libsndfile']})")
    md = render_checks_md(result, out_dir, env_note)
    with open(md_path, "w", encoding="utf-8") as fh:
        fh.write(md)
    print_summary(result)
    print(f"checks written: {md_path}")
    print(f"                {json_path}")
    return 0 if result["all_ok"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
