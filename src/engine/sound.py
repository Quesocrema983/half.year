"""Sintetizador de sonidos retro generados con numpy (sin archivos).

Imita la paleta sonora de un PC de epoca: bocina del BIOS, clicks de
interfaz, "dings" de dialogo, fanfarrias de logros y el chime de arranque
(una version rosa y magica del clasico de Windows 98).
"""
import math

import numpy as np
import pygame

SR = 22050


def _t(dur):
    return np.arange(int(SR * dur)) / SR


def _env(n, attack=0.004, decay=0.12, curve=4.0):
    """Envolvente ataque-decaimiento exponencial."""
    env = np.ones(n)
    a = max(1, int(attack * SR))
    env[:a] = np.linspace(0.0, 1.0, a)
    d = max(1, n - a)
    env[a:] = np.exp(-curve * np.arange(d) / d) * (decay if decay < 1 else 1.0)
    return env


def _norm(sig, peak=0.92):
    m = np.max(np.abs(sig))
    if m < 1e-9:
        return sig
    return sig / m * peak


def _sine(freq, dur, vol=1.0, attack=0.004, curve=4.0):
    s = np.sin(2 * math.pi * freq * _t(dur)) * vol
    return s * _env(len(s), attack=attack, curve=curve)


def _square(freq, dur, vol=1.0, duty=0.5, curve=5.0):
    ph = (_t(dur) * freq) % 1.0
    s = np.where(ph < duty, 1.0, -1.0) * vol
    return s * _env(len(s), curve=curve)


def _tri(freq, dur, vol=1.0, curve=4.0):
    ph = (_t(dur) * freq) % 1.0
    s = (4.0 * np.abs(ph - 0.5) - 1.0) * vol
    return s * _env(len(s), curve=curve)


def _sweep(f0, f1, dur, vol=1.0, curve=4.0, wave="sine"):
    tt = _t(dur)
    freq = np.linspace(f0, f1, len(tt))
    phase = 2 * math.pi * np.cumsum(freq) / SR
    if wave == "square":
        s = np.sign(np.sin(phase)) * vol
    else:
        s = np.sin(phase) * vol
    return s * _env(len(s), curve=curve)


def _mix_at(dst, sig, at, vol=1.0):
    i0 = int(at * SR)
    i1 = min(len(dst), i0 + len(sig))
    if i1 <= i0:
        return
    dst[i0:i1] += sig[: i1 - i0] * vol


def _with_echo(sig, delay=0.16, fb=0.32, damp=0.7):
    out = np.copy(sig)
    n = len(sig)
    d = int(delay * SR)
    e = sig
    while d < n * 1.6:
        e = np.concatenate([np.zeros(min(d, len(e)))[:len(e)], e])[:n] * fb * damp
        out[: len(e)] += e
        fb *= 0.72
        if fb < 0.03:
            break
    return out


def _pad(freqs, dur, vol=0.5):
    """Acorde suave tipo pad con leve desafinacion analogica."""
    tt = _t(dur)
    s = np.zeros(len(tt))
    for f in freqs:
        s += np.sin(2 * math.pi * f * tt) * 0.6
        s += np.sin(2 * math.pi * f * 1.003 * tt) * 0.4
    s /= max(1, len(freqs))
    envl = np.minimum(1.0, tt / 0.5) * np.minimum(1.0, (dur - tt) / 0.9)
    return s * envl * vol


def _to_sound(sig):
    arr = (np.clip(sig, -1.0, 1.0) * 32767).astype(np.int16)
    stereo = np.column_stack([arr, arr])
    return pygame.sndarray.make_sound(np.ascontiguousarray(stereo))


# ---------------------------------------------------------------- recetas
def _s_beep():
    return _square(950, 0.09, vol=0.5)


def _s_beep2():
    d = np.zeros(int(SR * 0.28))
    _mix_at(d, _square(880, 0.09, vol=0.5), 0.0)
    _mix_at(d, _square(1320, 0.12, vol=0.5), 0.14)
    return d


def _s_click():
    d = np.zeros(int(SR * 0.045))
    _mix_at(d, _sine(1900, 0.012, vol=0.8, curve=9.0), 0.0)
    _mix_at(d, _sine(950, 0.02, vol=0.35, curve=8.0), 0.004)
    return _norm(d, 0.5)


def _s_tick():
    d = np.zeros(int(SR * 0.03))
    _mix_at(d, _sine(2400, 0.008, vol=0.7, curve=10.0), 0.0)
    return _norm(d, 0.35)


def _s_hover():
    return _norm(_sine(1200, 0.03, vol=0.5, curve=10.0), 0.25)


def _s_open():
    return _norm(_sweep(430, 660, 0.09, vol=0.6), 0.45)


def _s_close():
    return _norm(_sweep(660, 430, 0.10, vol=0.55), 0.42)


def _s_minimize():
    return _norm(_sweep(700, 300, 0.13, vol=0.5), 0.38)


def _s_maximize():
    return _norm(_sweep(320, 680, 0.11, vol=0.5), 0.38)


def _s_menu():
    return _norm(_sine(1400, 0.035, vol=0.6, curve=9.0), 0.3)


def _s_ding():
    d = np.zeros(int(SR * 0.5))
    _mix_at(d, _sine(987, 0.42, vol=0.8, curve=5.0), 0.0)
    _mix_at(d, _sine(1975, 0.18, vol=0.22, curve=7.0), 0.0)
    return _norm(d, 0.5)


def _s_error():
    d = np.zeros(int(SR * 0.62))
    for i, f in enumerate((659, 523, 415)):
        _mix_at(d, _tri(f, 0.22, vol=0.75, curve=5.0), 0.0 + i * 0.11)
    return _norm(_with_echo(d, delay=0.13, fb=0.18), 0.5)


def _s_mail():
    d = np.zeros(int(SR * 0.75))
    _mix_at(d, _sine(1319, 0.3, vol=0.6, curve=5.0), 0.0)
    _mix_at(d, _sine(1760, 0.5, vol=0.6, curve=4.5), 0.13)
    _mix_at(d, _sine(2637, 0.3, vol=0.2, curve=6.0), 0.13)
    return _norm(_with_echo(d, delay=0.18, fb=0.25), 0.5)


def _s_notify():
    d = np.zeros(int(SR * 0.5))
    _mix_at(d, _sine(880, 0.16, vol=0.6, curve=6.0), 0.0)
    _mix_at(d, _sine(1175, 0.3, vol=0.6, curve=5.0), 0.09)
    return _norm(d, 0.45)


def _s_boot():
    """El chime de arranque: arpegio calido F-Fmaj9 con eco espacial."""
    dur = 3.4
    d = np.zeros(int(SR * dur))
    _mix_at(d, _pad([174.6, 261.6, 349.2], dur, vol=0.32), 0.0)
    notes = [(349.2, 0.0, 0.5), (440.0, 0.28, 0.5), (523.3, 0.56, 0.55),
             (698.5, 0.92, 0.6), (880.0, 1.3, 0.45)]
    for f, at, v in notes:
        _mix_at(d, _sine(f, 1.5, vol=v, curve=2.2), at)
        _mix_at(d, _sine(f * 2, 1.0, vol=v * 0.18, curve=3.0), at)
    for f, at, v in [(2093, 1.55, 0.16), (2637, 1.75, 0.13), (3136, 1.95, 0.1)]:
        _mix_at(d, _sine(f, 0.9, vol=v, curve=4.0), at)
    return _norm(_with_echo(d, delay=0.22, fb=0.3, damp=0.75), 0.85)


def _s_shutdown():
    dur = 2.4
    d = np.zeros(int(SR * dur))
    _mix_at(d, _pad([349.2, 440.0, 523.3], 1.2, vol=0.3), 0.0)
    for f, at, v in [(523.3, 0.1, 0.5), (440.0, 0.45, 0.5), (349.2, 0.8, 0.55),
                     (261.6, 1.15, 0.6)]:
        _mix_at(d, _sine(f, 1.1, vol=v, curve=2.6), at)
    return _norm(d, 0.75)


def _s_achieve():
    d = np.zeros(int(SR * 1.15))
    for i, f in enumerate((523.3, 659.3, 784.0, 1046.5)):
        _mix_at(d, _sine(f, 0.42, vol=0.55, curve=4.5), i * 0.085)
        _mix_at(d, _square(f, 0.1, vol=0.1, curve=6.0), i * 0.085)
    _mix_at(d, _sine(2093, 0.5, vol=0.18, curve=5.0), 0.42)
    return _norm(_with_echo(d, delay=0.12, fb=0.22), 0.6)


def _s_key():
    return _norm(_sine(1010, 0.035, vol=0.6, curve=10.0), 0.3)


def _s_jump():
    return _norm(_sweep(300, 620, 0.09, vol=0.5, wave="square"), 0.33)


def _s_pickup():
    d = np.zeros(int(SR * 0.22))
    _mix_at(d, _square(988, 0.07, vol=0.4, curve=6.0), 0.0)
    _mix_at(d, _square(1319, 0.13, vol=0.45, curve=5.0), 0.055)
    return _norm(d, 0.4)


def _s_hurt():
    return _norm(_sweep(210, 90, 0.18, vol=0.6, wave="square", curve=6.0), 0.45)


def _s_levelup():
    d = np.zeros(int(SR * 0.95))
    for i, f in enumerate((392, 523, 659, 784)):
        _mix_at(d, _tri(f, 0.3, vol=0.55, curve=5.0), i * 0.09)
    _mix_at(d, _tri(1046, 0.45, vol=0.6, curve=4.0), 0.38)
    return _norm(_with_echo(d, delay=0.15, fb=0.2), 0.55)


def _s_heart():
    d = np.zeros(int(SR * 0.9))
    _mix_at(d, _sine(660, 0.5, vol=0.4, curve=3.5), 0.0)
    _mix_at(d, _sine(880, 0.6, vol=0.4, curve=3.0), 0.12)
    _mix_at(d, _sine(1320, 0.3, vol=0.12, curve=5.0), 0.12)
    return _norm(_with_echo(d, delay=0.2, fb=0.28), 0.5)


RECIPES = {
    "beep": (_s_beep, 0.55), "beep2": (_s_beep2, 0.55),
    "click": (_s_click, 0.9), "tick": (_s_tick, 0.7), "hover": (_s_hover, 0.5),
    "open": (_s_open, 0.75), "close": (_s_close, 0.7),
    "minimize": (_s_minimize, 0.7), "maximize": (_s_maximize, 0.7),
    "menu": (_s_menu, 0.7), "ding": (_s_ding, 0.8), "error": (_s_error, 0.8),
    "mail": (_s_mail, 0.85), "notify": (_s_notify, 0.8),
    "boot": (_s_boot, 0.95), "shutdown": (_s_shutdown, 0.9),
    "achieve": (_s_achieve, 0.8), "key": (_s_key, 0.6),
    "jump": (_s_jump, 0.5), "pickup": (_s_pickup, 0.6),
    "hurt": (_s_hurt, 0.55), "levelup": (_s_levelup, 0.7),
    "heart": (_s_heart, 0.7),
}


class SoundManager:
    """Genera, cachea y reproduce los sonidos del sistema."""

    def __init__(self, enabled=True):
        self.enabled = enabled and pygame.mixer.get_init() is not None
        self._cache = {}
        self.muted = False

    def play(self, name, vol=1.0):
        if not self.enabled or self.muted:
            return
        try:
            snd = self._cache.get(name)
            if snd is None:
                recipe, base = RECIPES[name]
                snd = _to_sound(recipe())
                snd.set_volume(min(1.0, base))
                self._cache[name] = snd
            snd.set_volume(min(1.0, RECIPES[name][1] * vol))
            snd.play()
        except Exception:
            self.enabled = False

    def toggle_mute(self):
        self.muted = not self.muted
        return self.muted
