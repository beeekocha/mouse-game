"""
Sound effects, synthesized in code (no sound files needed). If there is no audio device the game runs silent.

Listen to every sound without playing:  python game/sfx.py   ->  previews/sounds/*.wav

Each name can have several VARIANTS (slightly different pitch / shape); play() picks one at random
so repeated sounds (footsteps!) don't sound like a machine gun.
"""
import math
import random
from array import array

import pygame

TAU = 2 * math.pi


def _render(rate, secs, fn):
    return [fn(i / rate) for i in range(int(rate * secs))]


def _lowpass(samples, k):
    out, s = [], 0.0
    for v in samples:
        s += (v - s) * k
        out.append(s)
    return out


# ============================================================================ alarm / room
def alarm(rate):
    """old bell alarm clock: a hammer rattling between two bells, ~0.6 s ringing + 0.35 s pause (loop it)"""
    def f(t):
        if t > .6:
            return 0.0
        hammer = .55 + .45 * math.sin(TAU * 26 * t)                     # 26 hits per second
        bell = (math.sin(TAU * 2093 * t) + .6 * math.sin(TAU * 2637 * t) + .25 * math.sin(TAU * 4186 * t))
        env = min(1.0, t / .01) * min(1.0, (.6 - t) / .03)
        return bell * hammer * env * .45
    return _render(rate, .95, f)


def click(rate):
    rnd = random.Random(1)
    return _render(rate, .07, lambda t: (rnd.uniform(-1, 1) * .5 + math.sin(TAU * 900 * t) * .5)
                   * math.exp(-t * 70) * .8)


def swish(rate):
    """curtains sliding open: filtered noise, swelling then fading"""
    rnd = random.Random(2)
    noise = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * .45))], .12)
    n = len(noise)
    return [v * math.sin(math.pi * min(i / n / .9, 1)) * 1.6 for i, v in enumerate(noise)]


# ============================================================================ the mouse
def squeak(rate, dur, contour, vib=35, seed=0):
    """a mouse squeak: a high, thin, wobbly whistle.
    contour = list of (time 0..1, frequency Hz) points the pitch glides through"""
    rnd = random.Random(seed)
    vib_phase = rnd.random() * TAU
    phase, out = 0.0, []
    n = int(rate * dur)
    for i in range(n):
        k = i / n
        for (k0, f0), (k1, f1) in zip(contour, contour[1:]):
            if k0 <= k <= k1:
                freq = f0 + (f1 - f0) * (k - k0) / (k1 - k0)
                break
        freq *= 1 + .035 * math.sin(TAU * vib * i / rate + vib_phase)     # wobble
        phase += TAU * freq / rate
        env = min(1.0, k / .08) * min(1.0, (1 - k) / .35)                  # quick attack, soft tail
        s = math.sin(phase) + .35 * math.sin(2 * phase) + .12 * math.sin(3 * phase)
        out.append(s * env * .5)
    return out


def squeaks(rate):
    """little accents: short 'eep!' / 'eek!' shapes at a few pitches"""
    shapes = [
        (.09, [(0, 2600), (.4, 3700), (1, 3300)]),       # eep!
        (.12, [(0, 3000), (.3, 3900), (1, 2700)]),       # eek!
        (.08, [(0, 3300), (.5, 4200), (1, 4000)]),       # ip!
        (.11, [(0, 2400), (.5, 3400), (1, 3000)]),       # lower eep
    ]
    return [squeak(rate, d, c, seed=i) for i, (d, c) in enumerate(shapes)]


def squeak_double(rate):
    """'ee-ee!' - excited, when she starts running"""
    out = []
    for seed, base in ((0, 1.0), (1, 1.08)):
        a = squeak(rate, .07, [(0, 2900 * base), (.5, 3900 * base), (1, 3500 * base)], seed=seed)
        b = squeak(rate, .09, [(0, 3200 * base), (.4, 4300 * base), (1, 3600 * base)], seed=seed + 5)
        out.append(a + [0.0] * int(rate * .03) + b)
    return out


def squeak_jump(rate):
    """'wheee!' rising squeak for a jump"""
    return [squeak(rate, .2, [(0, 1900), (.7, 4100), (1, 4300)], vib=28, seed=s) for s in (3, 4)]


def _step(rate, pitch, decay, click_amt, brush_amt, seed, dur=.06):
    """one tiny footstep: a woody knock + a little click (claws) + a brush of noise (fur / fabric)"""
    rnd = random.Random(seed)
    noise = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * dur))], .35)
    out = []
    for i, nz in enumerate(noise):
        t = i / rate
        knock = math.sin(TAU * pitch * t) * math.exp(-t * decay)
        clk = nz * math.exp(-t * 900) * click_amt
        brush = nz * math.exp(-t * 60) * brush_amt
        out.append((knock * .7 + clk + brush) * .8)
    return out


def steps_wood(rate):
    """little paws on floorboards: tip-tap (each variant a slightly different board)"""
    return [_step(rate, p, 95, 1.0, .15, s) for s, p in enumerate((240, 265, 220, 285))]


def steps_rug(rate):
    """on the braided rug: soft, muffled pats"""
    return [_step(rate, p, 70, .05, .45, s + 10, .07) for s, p in enumerate((150, 165, 140, 175))]


def land(rate):
    """landing from a jump: small thump"""
    return [_step(rate, p, 38, .6, .4, s + 20, .12) for s, p in enumerate((115, 130))]


class _Resonator:
    """2-pole band-pass filter: rings at one frequency, like air in a body cavity"""

    def __init__(self, rate, freq, bandwidth):
        r = math.exp(-math.pi * bandwidth / rate)
        self.a1, self.a2 = 2 * r * math.cos(TAU * freq / rate), -r * r
        self.g = 1 - r
        self.y1 = self.y2 = 0.0

    def __call__(self, x):
        y = self.g * x + self.a1 * self.y1 + self.a2 * self.y2
        self.y2, self.y1 = self.y1, y
        return y


def _fart(rate, dur, flaps, cavity, wet=.25, air=.3, rasp=1.0, gaps=(), seed=0):
    """How a real one works: the 'valve' flaps open and shut (an irregular train of little air bursts),
    and every flap rings the cavity behind it (resonators). Flap rate = the pitch you hear.
      flaps   list of (time 0..1, flaps per second) - the pitch contour
      cavity  list of (frequency, bandwidth, gain) resonances - low = big & boomy, high = thin squeaker
      wet     how irregular / sputtery the flaps are   air  hiss of escaping air (pfff)
      rasp    soft-clip drive (raspy)                  gaps (start, end) bits of silence (sputter)"""
    rnd = random.Random(seed)
    res = [(_Resonator(rate, f, bw), g) for f, bw, g in cavity]
    n = int(rate * dur)
    out, next_flap, flap_left, flap_amp = [], 0, 0, 0.0
    hiss = 0.0
    for i in range(n):
        k = i / n
        for (k0, f0), (k1, f1) in zip(flaps, flaps[1:]):
            if k0 <= k <= k1:
                fr = f0 + (f1 - f0) * (k - k0) / (k1 - k0)
                break
        silent = any(a <= k < b for a, b in gaps)
        x = 0.0
        if i >= next_flap and not silent:                     # the valve opens: a short burst of air
            period = rate / fr * (1 + rnd.uniform(-wet, wet))
            next_flap = i + max(8, int(period))
            flap_left = max(3, int(period * rnd.uniform(.18, .35)))
            flap_amp = rnd.uniform(1 - wet, 1.0)
        if flap_left > 0:
            x = flap_amp
            flap_left -= 1
        hiss += (rnd.uniform(-1, 1) - hiss) * .3
        env = min(1.0, k / .03) * min(1.0, (1 - k) / .08)
        if silent:
            env = 0.0
        exc = x + hiss * air * (1.2 if k < .08 else .5)       # extra 'pff' at the start
        y = sum(r(exc) * g for r, g in res)
        out.append(math.tanh(y * rasp * 3) * env)
    # high-pass ~100 Hz: laptop speakers can't play the deep flap rate itself, but the ear still hears
    # it through the overtones - so move the energy to where it's audible
    a = 1 / (1 + TAU * 100 / rate)
    hp, px, py = [], 0.0, 0.0
    for v in out:
        py = a * (py + v - px)
        px = v
        hp.append(py)
    out = hp
    peak = max(abs(v) for v in out) or 1.0
    return [v / peak * .9 for v in out]


BIG = [(160, 90, 1.0), (420, 160, .45), (900, 300, .15)]          # boomy belly
MID = [(240, 110, 1.0), (620, 220, .4), (1300, 400, .12)]
SQUEAK = [(520, 120, 1.0), (1100, 260, .35)]                     # tight and thin


def farts(rate):
    """five personalities, picked at random"""
    return [
        _fart(rate, .42, [(0, 58), (.5, 52), (1, 44)], MID, wet=.25, air=.25, seed=1),            # pfrrrrt
        _fart(rate, .2, [(0, 42), (1, 38)], BIG, wet=.15, air=.1, rasp=1.6, seed=2),              # BRAP!
        _fart(rate, .38, [(0, 95), (.6, 160), (.85, 230), (1, 260)], SQUEAK, wet=.08, air=.15, seed=3),  # pweeee? (squeaker)
        _fart(rate, .7, [(0, 50), (.25, 68), (.5, 46), (.75, 62), (1, 38)], BIG, wet=.3, air=.2, seed=4),  # long trumpet
        _fart(rate, .5, [(0, 60), (1, 50)], MID, wet=.45, air=.35, seed=5,
              gaps=((.16, .26), (.36, .44), (.6, .66))),                                           # pt-pt-prrrt (sputter)
    ]


# ============================================================================ husband / monster / level 1 wake-up
def _voice(rate, dur, pitch, formants, env, rasp=1.5, breath=.15, jitter=.06, seed=0):
    """a throaty voice: a buzzy glottal pulse train (pitch = list of (t 0..1, Hz)) through formant resonators.
    env(k) = loudness 0..1 at time k (syllables). Used for snores, mumbles, growls and roars."""
    rnd = random.Random(seed)
    res = [(_Resonator(rate, f, bw), g) for f, bw, g in formants]
    n = int(rate * dur)
    out, phase, hiss = [], 0.0, 0.0
    for i in range(n):
        k = i / n
        for (k0, f0), (k1, f1) in zip(pitch, pitch[1:]):
            if k0 <= k <= k1:
                fr = f0 + (f1 - f0) * (k - k0) / (k1 - k0)
                break
        phase += fr * (1 + rnd.uniform(-jitter, jitter)) / rate
        pulse = 1.0 if (phase % 1.0) < .18 else -.2
        hiss += (rnd.uniform(-1, 1) - hiss) * .4
        exc = pulse + hiss * breath * 4
        y = sum(r(exc) * g for r, g in res)
        out.append(math.tanh(y * rasp) * env(k))
    peak = max(abs(v) for v in out) or 1.0
    return [v / peak * .9 for v in out]


def _syllables(parts):
    """env from a list of (start, end) syllables (0..1) with soft edges"""
    def env(k):
        for a, b in parts:
            if a <= k <= b:
                w = min(k - a, b - k) / max(.001, (b - a))
                return min(1.0, w * 6)
        return 0.0
    return env


THROAT = [(260, 120, 1.0), (620, 200, .5), (1150, 300, .2)]


def _highpass(samples, rate, hz):
    a = 1 / (1 + TAU * hz / rate)
    out, px, py = [], 0.0, 0.0
    for v in samples:
        py = a * (py + v - px)
        px = v
        out.append(py)
    return out


def _norm(samples, level=.9):
    peak = max(abs(v) for v in samples) or 1.0
    return [v / peak * level for v in samples]


def _snore_in(rate, dur, f0, flutter, seed):
    """'HHRRRRNK' - the cartoon snore breath IN.
    What makes a snore read as a snore is the soft palate FLUTTERING (~25-35 times a second): it chops a
    throaty voice + breath into a rattle. The voice sits at an audible pitch (~100 Hz, not a 50 Hz rumble
    that laptop speakers can't play), swells up, and ends in a sudden nasal 'nk' when the palate snaps shut."""
    rnd = random.Random(seed)
    res = [(_Resonator(rate, f, bw), g) for f, bw, g in ((330, 140, 1.0), (820, 240, .55), (2300, 500, .18))]
    nasal = _Resonator(rate, 260, 60)
    n = int(rate * dur)
    out, ph, fl, hiss = [], 0.0, 0.0, 0.0
    for i in range(n):
        k = i / n
        ph += f0 * (1 + .18 * k) * (1 + rnd.uniform(-.04, .04)) / rate
        fl += flutter * (1 + .25 * k) * (1 + rnd.uniform(-.3, .3)) / rate
        pulse = 1.0 if (ph % 1.0) < .2 else -.25
        hiss += (rnd.uniform(-1, 1) - hiss) * .5
        gate = (.5 + .5 * math.sin(TAU * fl)) ** 3                     # the rattle
        exc = (pulse * .7 + hiss * 1.1) * (.2 + .8 * gate)
        y = sum(r(exc) * g for r, g in res)
        if k < .86:
            env = (k / .86) ** 1.6                                     # swells up...
        else:
            env = max(0.0, 1 - (k - .86) / .14) ** .5                  # ...'nk!' snaps shut
            y += nasal(pulse) * 1.5
        out.append(math.tanh(y * 3) * env)
    return _norm(_highpass(out, rate, 120))


def _snore_out(rate, dur, kind, seed):
    """the breath OUT after the snort:
      'whistle'  pshhhh... with a little nose whistle  'weeeoo~'
      'lips'     lips flapping  'puh-puh-pbbbbb'
      'sigh'     a long airy 'hhhaaahhh' """
    rnd = random.Random(seed)
    shh = [(_Resonator(rate, f, bw), g) for f, bw, g in ((1800, 900, 1.0), (3400, 1200, .6))]
    lip = [(_Resonator(rate, f, bw), g) for f, bw, g in ((240, 120, 1.0), (600, 260, .5))]
    hah = [(_Resonator(rate, f, bw), g) for f, bw, g in ((700, 260, 1.0), (1200, 320, .6), (2500, 500, .2))]
    n = int(rate * dur)
    out, ph, fl, hiss = [], 0.0, 0.0, 0.0
    for i in range(n):
        k = i / n
        hiss += (rnd.uniform(-1, 1) - hiss) * .7
        env = min(1.0, k / .06) * (1 - k) ** 1.2
        if kind == "whistle":
            y = sum(r(hiss) * g for r, g in shh) * .9
            f = 900 + 500 * math.sin(math.pi * min(1, k / .8))         # rises then droops: 'weeeoo'
            ph += f * (1 + .02 * math.sin(TAU * 7 * i / rate)) / rate
            w = math.sin(TAU * ph) * .55 * min(1, max(0, (k - .15) / .1)) * min(1, (1 - k) / .3)
            y = y * (1 - .5 * min(1, k / .3)) + w
        elif kind == "lips":
            fl += (22 - 8 * k) * (1 + rnd.uniform(-.2, .2)) / rate       # lip flaps, slowing down
            gate = 1.0 if (fl % 1.0) < .35 else .08
            y = sum(r(hiss * gate) * g for r, g in lip) * 2.2
        else:
            y = sum(r(hiss) * g for r, g in hah) * 1.4
        out.append(math.tanh(y * 2.5) * env)
    return _norm(_highpass(out, rate, 150), .75)


def snore_in(rate):
    """breath in: three different snorers (pitch, rattle speed, length)"""
    return [_snore_in(rate, .95, 100, 28, 0), _snore_in(rate, .85, 88, 24, 1), _snore_in(rate, .9, 115, 33, 2)]


def snore_out(rate):
    return [_snore_out(rate, .8, "whistle", 3), _snore_out(rate, .7, "lips", 4), _snore_out(rate, .75, "sigh", 5)]


def snort(rate):
    """a loud piggy snort (he almost woke up)"""
    return [_voice(rate, .32, [(0, 70), (.5, 95), (1, 60)], [(220, 100, 1.0), (700, 220, .6)],
                   lambda k: min(1, k / .05) * (1 - k) ** .6, rasp=3.0, breath=.7, jitter=.3, seed=s) for s in (2, 3)]


def mumble(rate):
    """'mmh... mm-mmh...' grumpy half-asleep mumbling"""
    out = []
    for s, sy in ((4, [(0, .22), (.32, .5), (.58, .95)]), (5, [(0, .3), (.4, .58), (.66, .8), (.84, 1)])):
        out.append(_voice(rate, 1.0, [(0, 118), (.3, 104), (.5, 125), (1, 92)], THROAT, _syllables(sy),
                          rasp=1.6, breath=.1, seed=s))
    return out


def growl(rate):
    """low rumbling growl from under the quilt"""
    return [_voice(rate, 1.3, [(0, 48), (.5, 58), (1, 44)], [(200, 120, 1.0), (520, 220, .6), (1100, 400, .25)],
                   lambda k: min(1, k / .2) * min(1, (1 - k) / .25), rasp=3.5, breath=.35, jitter=.25, seed=6)]


def roar(rate):
    """the MONSTER ROAR: rising, raspy, huge"""
    return [_voice(rate, 1.7, [(0, 70), (.25, 120), (.6, 105), (1, 60)],
                   [(300, 160, 1.0), (750, 260, .8), (1500, 400, .45), (2600, 600, .2)],
                   lambda k: min(1, k / .08) * min(1, (1 - k) / .35), rasp=5.0, breath=.6, jitter=.3, seed=7)]


def grunt(rate):
    """short angry 'HNGH!' (charging, smashing)"""
    return [_voice(rate, .28, [(0, 90), (1, 70)], THROAT, lambda k: min(1, k / .04) * (1 - k),
                   rasp=4, breath=.4, jitter=.2, seed=s) for s in (8, 9)]


def sleep_sneeze(rate):
    """his big sleepy 'hah... CHOO!'"""
    ah = _voice(rate, .35, [(0, 110), (1, 150)], THROAT, lambda k: k ** 1.5, rasp=1.5, breath=.5, seed=10)
    rnd = random.Random(10)
    choo = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * .25))], .5)
    choo = [v * math.exp(-i / rate * 14) * 1.6 for i, v in enumerate(choo)]
    return ah + choo


def thump(rate, pitch=55, dur=.35, noise=.6, seed=0):
    rnd = random.Random(seed)
    nz = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * dur))], .2)
    out = []
    for i, v in enumerate(nz):
        t = i / rate
        f = pitch * (1 + 1.5 * math.exp(-t * 30))
        out.append((math.sin(TAU * f * t) + v * noise) * math.exp(-t * 9) * .9)
    return out


def stomp(rate):
    """his heavy footsteps"""
    return [thump(rate, p, .3, .5, s) for s, p in enumerate((48, 54, 44))]


def boom(rate):
    """ground pound / landing from the bed"""
    return thump(rate, 38, .8, 1.0, 9)


def crash(rate):
    """furniture smashed to bits: a big crunch + bits of wood clattering down"""
    rnd = random.Random(12)
    n = int(rate * .9)
    out = [0.0] * n
    nz = _lowpass([rnd.uniform(-1, 1) for _ in range(n)], .6)
    for i in range(n):
        out[i] = nz[i] * math.exp(-i / rate * 7) * 1.2
    for _ in range(14):                                               # clattering bits
        t0 = rnd.uniform(.05, .8)
        p = rnd.uniform(300, 900)
        for j in range(int(rate * .05)):
            i = int(t0 * rate) + j
            if i < n:
                out[i] += math.sin(TAU * p * j / rate) * math.exp(-j / rate * 80) * .5
    peak = max(abs(v) for v in out)
    return [v / peak * .9 for v in out]


def boing(rate):
    """bouncing on the bed springs"""
    out = []
    phase = 0.0
    for i in range(int(rate * .5)):
        t = i / rate
        f = 180 + 120 * math.sin(TAU * 9 * t) * math.exp(-t * 3) + 200 * t
        phase += TAU * f / rate
        out.append(math.sin(phase) * math.exp(-t * 5) * .8)
    return out


def splash(rate):
    rnd = random.Random(13)
    n = int(rate * .55)
    nz = _lowpass([rnd.uniform(-1, 1) for _ in range(n)], .45)
    out = [v * math.exp(-i / rate * 7) * min(1, i / rate / .01) for i, v in enumerate(nz)]
    for _ in range(8):                                               # bloops
        t0, p = rnd.uniform(.05, .4), rnd.uniform(500, 1200)
        for j in range(int(rate * .04)):
            i = int(t0 * rate) + j
            if i < n:
                out[i] += math.sin(TAU * (p + 6000 * j / rate) * j / rate) * math.sin(math.pi * j / (rate * .04)) * .4
    peak = max(abs(v) for v in out)
    return [v / peak * .9 for v in out]


def achoo(rate):
    """her sneeze: squeaky 'a-a-' then a little 'CHOO!'"""
    out = []
    for s in (0, 1):
        a = squeak(rate, .22, [(0, 1800), (1, 2600 + 200 * s)], vib=12, seed=20 + s)
        rnd = random.Random(30 + s)
        nz = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * .16))], .7)
        choo = [(v + .5 * math.sin(TAU * 2400 * i / rate)) * math.exp(-i / rate * 22) for i, v in enumerate(nz)]
        out.append(a + [0.0] * int(rate * .05) + choo)
    return out


def splat(rate):
    rnd = random.Random(14)
    nz = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * .18))], .3)
    return [(v + math.sin(TAU * (300 - 900 * i / rate) * i / rate) * .6) * math.exp(-i / rate * 20)
            for i, v in enumerate(nz)]


def giggle(rate):
    """'hee-hee-hee!' tickled squeaky laughing"""
    out = []
    for s in range(3):
        g = []
        for j in range(4):
            base = 3600 - j * 250 + s * 150
            g += squeak(rate, .09, [(0, base), (.4, base + 500), (1, base - 300)], vib=40, seed=40 + 4 * s + j)
            g += [0.0] * int(rate * .05)
        out.append(g)
    return out


def hurt(rate):
    return [squeak(rate, .18, [(0, 4200), (.3, 4600), (1, 2400)], vib=50, seed=50 + s) for s in (0, 1)]


def pickup(rate):
    out = []
    for f, d in ((880, .06), (1320, .09)):
        out += [math.sin(TAU * f * i / rate) * math.exp(-i / rate * 30) * .6 for i in range(int(rate * d))]
    return out


def creak(rate):
    """door hinge creak: slow stick-slip friction"""
    rnd = random.Random(15)
    out, phase = [], 0.0
    n = int(rate * .8)
    for i in range(n):
        k = i / n
        f = 240 + 260 * k + 40 * math.sin(TAU * 5 * k)
        phase += f / rate
        pulse = 1.0 if (phase % 1.0) < .1 * (1 + rnd.uniform(-.5, .5)) else 0.0
        out.append(pulse)
    res = _Resonator(rate, 900, 200)
    out = [res(v) * math.sin(math.pi * i / n) for i, v in enumerate(out)]
    peak = max(abs(v) for v in out)
    return [v / peak * .8 for v in out]


def win(rate):
    out = []
    for f in (523, 659, 784, 1047):
        out += [(math.sin(TAU * f * i / rate) + .3 * math.sin(TAU * 2 * f * i / rate)) * math.exp(-i / rate * 6) * .5
                for i in range(int(rate * .16))]
    out += [(math.sin(TAU * 1047 * i / rate) + .3 * math.sin(TAU * 1568 * i / rate)) * math.exp(-i / rate * 2.5) * .5
            for i in range(int(rate * .7))]
    return out


def whoosh(rate):
    rnd = random.Random(16)
    n = int(rate * .5)
    out, s = [], 0.0
    for i in range(n):
        k = i / n
        s += (rnd.uniform(-1, 1) - s) * (.05 + .4 * k)
        out.append(s * math.sin(math.pi * k) * 2.2)
    return out


def rumble(rate):
    """bed shaking while he transforms: a long low rumble with creaks"""
    rnd = random.Random(17)
    n = int(rate * 2.2)
    nz = _lowpass([rnd.uniform(-1, 1) for _ in range(n)], .03)
    out = [v * 3 * min(1, i / n * 1.5) * (.7 + .3 * math.sin(TAU * 7 * i / rate)) for i, v in enumerate(nz)]
    peak = max(abs(v) for v in out)
    return [v / peak * .9 for v in out]


def slap(rate):
    rnd = random.Random(18)
    return [rnd.uniform(-1, 1) * math.exp(-i / rate * 45) * .9 for i in range(int(rate * .1))]


# ============================================================================ level 2: the kitchen fight
def whip(rate):
    """her tail whip: a fast rising swish ending in a little snap"""
    out = []
    for v in range(3):
        rnd = random.Random(60 + v)
        n = int(rate * (.13 + .02 * v))
        sw, s = [], 0.0
        for i in range(n):
            k = i / n
            s += (rnd.uniform(-1, 1) - s) * (.08 + .6 * k)
            sw.append(s * math.sin(math.pi * k) ** .7 * 2.4)
        snap = [rnd.uniform(-1, 1) * math.exp(-i / rate * 160) * .7 for i in range(int(rate * .03))]
        out.append(sw + snap)
    return out


def thwack(rate):
    """the whip landing on his big soft belly: a meaty thud + a slap"""
    out = []
    for v in range(3):
        rnd = random.Random(70 + v)
        f0 = 150 + 25 * v
        n = int(rate * .16)
        o = []
        for i in range(n):
            t = i / rate
            thud = math.sin(TAU * (f0 - 300 * t) * t) * math.exp(-t * 24)
            slap = rnd.uniform(-1, 1) * math.exp(-t * 70) * .8
            o.append((thud + slap) * .9)
        out.append(o)
    return out


def roll(rate):
    """dodge roll: a quick tumble of soft thumps + a fur brush"""
    out = []
    for v in range(2):
        rnd = random.Random(80 + v)
        nz = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * .3))], .2)
        o = []
        for i, z in enumerate(nz):
            t = i / rate
            bump = sum(math.exp(-((t - c) * 70) ** 2) for c in (.04, .13, .22))
            o.append(z * (.4 + bump) * math.sin(math.pi * i / len(nz)) * 1.2)
        out.append(o)
    return out


def grind(rate):
    """a grinder: crunchy, rattly beans being cracked (loop it) - not used any more, kept for later"""
    rnd = random.Random(90)
    n = int(rate * .5)
    out = [0.0] * n
    for _ in range(70):                                         # bean cracks
        i0 = rnd.randint(0, n - 400)
        f = rnd.uniform(1200, 3200)
        amp = rnd.uniform(.3, .8)
        for j in range(380):
            out[i0 + j] += rnd.uniform(-1, 1) * math.exp(-j / rate * 400) * amp * .8
            out[i0 + j] += math.sin(TAU * f * j / rate) * math.exp(-j / rate * 300) * amp * .3
    hum = [math.sin(TAU * 110 * i / rate) * .08 * (1 + math.sin(TAU * 4 * i / rate)) for i in range(n)]
    out = [a + b for a, b in zip(out, hum)]
    peak = max(abs(v) for v in out)
    return [v / peak * .8 for v in out]


def pound(rate):
    """brass mortar + pestle crushing cardamom (loop it, 0.36 s = one turn of the mortar overlay):
    a dull thud with a brassy ring and a crunch, right when the pestle comes down (0.18 s in)"""
    rnd = random.Random(95)
    n = int(rate * .36)
    out = [0.0] * n
    i0 = int(rate * .18)
    for j in range(n - i0):
        t = j / rate
        thud = math.sin(TAU * (170 - 300 * t) * t) * math.exp(-t * 38) * .9
        ring = sum(a * math.sin(TAU * f * t) for f, a in ((1870, .5), (2830, .3), (4150, .2))) * math.exp(-t * 22) * .35
        crunch = rnd.uniform(-1, 1) * math.exp(-t * 60) * .5
        out[i0 + j] += thud + ring + crunch
    peak = max(abs(v) for v in out)
    return [v / peak * .8 for v in out]


def pour(rate):
    """water running into the pot (loop it): bubbly lowpassed noise"""
    rnd = random.Random(91)
    n = int(rate * .6)
    nz = _lowpass([rnd.uniform(-1, 1) for _ in range(n)], .25)
    out = [v * 1.6 for v in nz]
    for _ in range(22):                                         # little bubble blips
        i0 = rnd.randint(0, n - 800)
        f = rnd.uniform(600, 1400)
        for j in range(700):
            out[i0 + j] += math.sin(TAU * (f + 2200 * j / rate) * j / rate) * math.exp(-j / rate * 70) * .25
    peak = max(abs(v) for v in out)
    return [v / peak * .7 for v in out]


def gurgle(rate):
    """the karak pan boiling on the stove: blub... blub-blub"""
    out = []
    for v in range(3):
        rnd = random.Random(100 + v)
        n = int(rate * .5)
        o = [0.0] * n
        for _ in range(4 + v):
            i0 = rnd.randint(0, n - 3000)
            f = rnd.uniform(180, 320)
            for j in range(2800):
                t = j / rate
                o[i0 + j] += math.sin(TAU * (f + 900 * t) * t) * math.exp(-t * 30) * .6
        peak = max(abs(x) for x in o) or 1
        out.append([x / peak * .7 for x in o])
    return out


def ding(rate):
    """karak's ready: a bright little bell"""
    return [(math.sin(TAU * 1568 * i / rate) + .5 * math.sin(TAU * 2349 * i / rate) + .2 * math.sin(TAU * 3136 * i / rate))
            * math.exp(-i / rate * 3.2) * .45 for i in range(int(rate * .9))]


def slurp(rate):
    """him slurping his karak: noisy air pulled through liquid, pitch rising"""
    out = []
    for v in range(3):
        rnd = random.Random(110 + v)
        n = int(rate * .42)
        o, s = [], 0.0
        res = _Resonator(rate, 700 + 150 * v, 300)
        for i in range(n):
            k = i / n
            s += (rnd.uniform(-1, 1) - s) * (.2 + .5 * k)
            flutter = .6 + .4 * math.sin(TAU * (30 + 40 * k) * i / rate)
            o.append(res(s * flutter) * math.sin(math.pi * k) * 6)
        peak = max(abs(x) for x in o)
        out.append([x / peak * .8 for x in o])
    return out


def gulp(rate):
    return [math.sin(TAU * (240 - 400 * i / rate) * i / rate) * math.exp(-i / rate * 14) * .8
            for i in range(int(rate * .2))]


def shrink(rate):
    """the magic of karak: a long falling sweep with sparkly chimes on top"""
    rnd = random.Random(120)
    n = int(rate * 2.4)
    out, ph = [], 0.0
    for i in range(n):
        k = i / n
        f = 900 * (1 - k) + 140
        ph += TAU * f / rate
        wob = 1 + .3 * math.sin(TAU * 9 * i / rate)
        out.append(math.sin(ph) * wob * .35 * min(1, k * 8) * (1 - k) ** .5)
    for _ in range(30):
        i0 = rnd.randint(0, n - 9000)
        f = rnd.choice((1568, 2093, 2637, 3136, 3520))
        for j in range(8800):
            out[i0 + j] += math.sin(TAU * f * j / rate) * math.exp(-j / rate * 12) * .12
    peak = max(abs(v) for v in out)
    return [v / peak * .8 for v in out]


def sparkle(rate):
    out = []
    for f in (2093, 2637, 3136, 4186):
        out += [math.sin(TAU * f * i / rate) * math.exp(-i / rate * 25) * .5 for i in range(int(rate * .06))]
    return out


def heal(rate):
    """nom: crumb eaten, half a heart back"""
    out = []
    for f, d in ((660, .05), (880, .05), (1320, .12)):
        out += [math.sin(TAU * f * i / rate) * math.exp(-i / rate * 18) * .55 for i in range(int(rate * d))]
    return out


def big_achoo(rate):
    """HIS sneeze: a deep 'HAAAH-' then a huge wet CHOO"""
    out = []
    for v in range(2):
        rnd = random.Random(130 + v)
        a = []
        res = _Resonator(rate, 500 + 80 * v, 220)
        n = int(rate * .35)
        for i in range(n):
            k = i / n
            a.append(res(rnd.uniform(-1, 1)) * 5 * k * .6 + math.sin(TAU * (160 + 120 * k) * i / rate) * .25 * k)
        nz = _lowpass([rnd.uniform(-1, 1) for _ in range(int(rate * .3))], .5)
        choo = [(z + .5 * math.sin(TAU * (380 - 300 * i / rate) * i / rate)) * math.exp(-i / rate * 10) * 1.2
                for i, z in enumerate(nz)]
        o = a + choo
        peak = max(abs(x) for x in o)
        out.append([x / peak * .9 for x in o])
    return out


def bash(rate):
    """him slamming into the other side of the door: a hollow wooden THUD"""
    rnd = random.Random(140)
    res = _Resonator(rate, 180, 60)
    out = [res(rnd.uniform(-1, 1) * math.exp(-i / rate * 30)) * 9 for i in range(int(rate * .5))]
    peak = max(abs(v) for v in out)
    return [v / peak * .9 for v in out]



def pop(rate):
    """his snot bubble bursting: a tiny wet 'plip' - a fast upward chirp + a click of noise"""
    rnd = random.Random(150)
    out = []
    for i in range(int(rate * .09)):
        t = i / rate
        out.append(math.sin(TAU * (700 + 9000 * t) * t) * math.exp(-t * 55) * .8
                   + rnd.uniform(-1, 1) * math.exp(-t * 400) * .5)
    return out

# ============================================================================ the morning rush
def skid(rate):
    """Little rubber soles: a rising skid and a chirp on the rebound."""
    return [squeak(rate, .19, [(0, 420*k), (.42, 1380*k), (.7, 750*k), (1, 960*k)], vib=23)
            for k in (.84, 1, 1.13)]


def squish(rate):
    """A sticky squelch and the little snap when the wax comes off."""
    rnd = random.Random(19)
    wet = _lowpass(_render(rate, .31, lambda t: rnd.uniform(-1, 1)), .16)
    for i in range(len(wet)):
        t = i / rate
        wet[i] *= .48 * math.sin(math.pi * t / .31)
        for start, hz in ((0, 330), (.05, 220), (.12, 380), (.205, 620)):
            u = t - start
            if u > 0:
                wet[i] += .72 * math.sin(TAU * (hz + 1500*u) * u) * math.exp(-u * 36)
    return wet


def mirror_scream(rate):
    """Abrupt horror sting, with a squealing 'AAH!' that cracks halfway up."""
    def envelope(k):
        return min(1., k * 80, (1 - k) * 15) * (.92 + .08 * math.sin(31 * k))

    shout = _voice(rate, .52, [(0, 320), (.055, 595), (.20, 702), (.29, 683),
                               (.38, 749), (.43, 558), (.46, 804), (.66, 775),
                               (.88, 686), (1, 442)],
                   [(845, 160, 1.), (1420, 215, .72), (2910, 340, .52), (3690, 430, .18)],
                   envelope, breath=.38, rasp=2.2, jitter=.16, seed=14)
    # Dissonant bowed strings against a falling drum hit. Short room reflections
    # keep the end of the cry audible in the sudden silence after the cut.
    out = [0.] * int(rate * .82)
    for i, v in enumerate(shout):
        t = i / rate
        strings = sum(math.sin(TAU * (f*t + 68*t*t) + .4*math.sin(40*t)) for f in (997, 1054, 1481))
        hit = math.sin(TAU * (72*t + 2.8*(1-math.exp(-59*t)))) * math.exp(-t*10)
        s = v + .135 * strings * math.exp(-6*t) * min(1., t*250) + .74 * hit
        out[i] += s
        out[i+int(.083*rate)] += s*.18
        out[i+int(.151*rate)] += s*.10
        out[i+int(.247*rate)] += s*.044
    return _norm(out)


def smooch(rate):
    """A rising 'mmm' opening into a lip smack. Twelve of these in a second."""
    out = []
    for i, base in enumerate((390, 475, 540, 620)):
        voice = squeak(rate, .065, [(0, base), (.8, base*2.2), (1, base*1.6)], vib=14, seed=i)
        lip = _render(rate, .056, lambda t: math.sin(TAU*(base*3-8000*t)*t) * math.exp(-t*76))
        out.append(voice + lip)
    return out


def yawn(rate):
    return _voice(rate, 1.7, [(0, 100), (.32, 219), (.58, 156), (.9, 82), (1, 71)],
                  [(590, 130, .9), (1150, 220, .46), (2700, 290, .12)],
                  lambda k: math.sin(math.pi*k)**.65, rasp=1.1, breath=.4, seed=17)


def brush(rate):
    """Soft drag with individual bristles pinging back up."""
    rnd = random.Random(16)
    signal = _lowpass(_render(rate, .25, lambda t: rnd.uniform(-1, 1)), .23)
    for i, sample in enumerate(signal):
        t = i / rate
        u = t % .033
        ping = math.sin(TAU * (700 + 900*t) * u) * math.exp(-u*120)
        signal[i] = (sample + .42*ping) * math.sin(math.pi*t/.25)
    return signal


def cab_horn(rate):
    def honk(t):
        u = t if t < .16 else t - .24
        if u < 0:
            return 0.
        env = min(1, u * 160, (.16 - u) * 45)
        return env * sum(math.sin(TAU * f * u) for f in (396, 499, 792)) / 3
    return _render(rate, .4, honk)


# ============================================================================ player
SOUNDS = {
    # name           make           volume
    "alarm":        (alarm,         .32),
    "click":        (click,         .6),
    "swish":        (swish,         .5),
    "squeak":       (squeaks,       .30),
    "squeak_run":   (squeak_double, .30),
    "squeak_jump":  (squeak_jump,   .30),
    "step_wood":    (steps_wood,    .55),
    "step_rug":     (steps_rug,     .55),
    "land":         (land,          .6),
    "fart":         (farts,         .5),
    # husband / monster
    "snore_in":     (snore_in,      .6),
    "snore_out":    (snore_out,     .45),
    "snort":        (snort,         .5),
    "mumble":       (mumble,        .45),
    "growl":        (growl,         .55),
    "roar":         (roar,          .7),
    "grunt":        (grunt,         .5),
    "sleep_sneeze": (sleep_sneeze,  .5),
    "stomp":        (stomp,         .55),
    "boom":         (boom,          .8),
    "crash":        (crash,         .6),
    "rumble":       (rumble,        .6),
    "slap":         (slap,          .5),
    "whoosh":       (whoosh,        .35),
    # her / the room
    "boing":        (boing,         .45),
    "splash":       (splash,        .5),
    "achoo":        (achoo,         .35),
    "splat":        (splat,         .5),
    "giggle":       (giggle,        .32),
    "hurt":         (hurt,          .35),
    "pickup":       (pickup,        .35),
    "creak":        (creak,         .4),
    "win":          (win,           .4),
    # level 2: the kitchen
    "whip":         (whip,          .45),
    "thwack":       (thwack,        .6),
    "roll":         (roll,          .5),
    "grind":        (grind,         .4),
    "pound":        (pound,         .45),
    "pour":         (pour,          .35),
    "gurgle":       (gurgle,        .4),
    "ding":         (ding,          .45),
    "slurp":        (slurp,         .5),
    "gulp":         (gulp,          .55),
    "shrink":       (shrink,        .5),
    "sparkle":      (sparkle,       .35),
    "heal":         (heal,          .4),
    "big_achoo":    (big_achoo,     .6),
    "bash":         (bash,          .8),
    "pop":          (pop,           .5),
    "skid":         (skid,          .32),
    "squish":       (squish,        .55),
    "cab":          (cab_horn,      .37),
    "mirror_scream": (mirror_scream, .61),
    "smooch":       (smooch,        .56),
    "yawn":         (yawn,          .58),
    "brush":        (brush,         .42),
}


def _to_sound(samples, channels, vol):
    data = [max(-32767, min(32767, int(v * 32767))) for v in samples]
    if channels == 2:
        data = [v for v in data for _ in (0, 1)]
    snd = pygame.mixer.Sound(buffer=array("h", data).tobytes())
    snd.set_volume(vol)
    return snd


class Sfx:
    def __init__(self):
        self.sounds = {}                        # name -> list of variants
        try:
            if not pygame.mixer.get_init():
                pygame.mixer.init()
            rate, _, channels = pygame.mixer.get_init()
            pygame.mixer.set_num_channels(24)   # rapid footsteps + alarm + squeaks at once
        except pygame.error:
            return
        self.stereo = channels == 2
        for name, (make, vol) in SOUNDS.items():
            out = make(rate)
            variants = out if isinstance(out[0], list) else [out]
            self.sounds[name] = [_to_sound(v, channels, vol) for v in variants]

    def play(self, name, loops=0, volume=1.0, pan=0.5):
        """pan 0 = left speaker, 1 = right speaker (use x / screen width)"""
        if name not in self.sounds:
            return
        ch = random.choice(self.sounds[name]).play(loops=loops)
        if ch:
            p = min(max(pan, 0.0), 1.0)
            ch.set_volume(volume * (1 - .55 * p), volume * (1 - .55 * (1 - p)))

    def stop(self, name):
        for snd in self.sounds.get(name, []):
            snd.stop()


if __name__ == "__main__":
    # write every sound as a .wav into previews/sounds/ so you can listen to them
    import wave
    from settings import ROOT
    out = ROOT / "previews" / "sounds"
    out.mkdir(parents=True, exist_ok=True)
    rate = 44100
    for name, (make, vol) in SOUNDS.items():
        res = make(rate)
        variants = res if isinstance(res[0], list) else [res]
        gap = [0.0] * int(rate * .25)
        samples = [v * vol for var in variants for v in var + gap]
        with wave.open(str(out / f"{name}.wav"), "wb") as w:
            w.setnchannels(1)
            w.setsampwidth(2)
            w.setframerate(rate)
            w.writeframes(array("h", [max(-32767, min(32767, int(v * 32767))) for v in samples]).tobytes())
    # the whole snore as it plays in the game: breath in, breath out, breath in, ...
    ins, outs = snore_in(rate), snore_out(rate)
    seq = []
    for a, b in zip(ins, outs):
        for part, vol, pause in ((a, SOUNDS["snore_in"][1], 1.3), (b, SOUNDS["snore_out"][1], 1.3)):
            seq += [v * vol for v in part] + [0.0] * int(rate * (pause - len(part) / rate))
    with wave.open(str(out / "snore.wav"), "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(array("h", [max(-32767, min(32767, int(v * 32767))) for v in seq]).tobytes())
    print("wrote", out)
