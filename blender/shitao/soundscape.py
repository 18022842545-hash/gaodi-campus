# SPDX-License-Identifier: MIT
"""Original, fully synthetic, 20-second stereo outdoor ambience.

Run with Python 3, numpy and scipy. No recordings or external resources.
The reconstructed sound is illustrative, not a recording from the campus.
"""
from pathlib import Path
import wave
import numpy as np
from scipy.signal import butter, sosfilt, fftconvolve

RATE = 48000
LENGTH = 20 * RATE
T = np.arange(LENGTH) / RATE
TWOPI = 2 * np.pi


def unit(x):
    return x / max(1e-15, np.mean(x * x) ** .5)


def filtering(x, lo, hi):
    sos = butter(3, [lo, hi], btype="band", fs=RATE, output="sos")
    return sosfilt(sos, x)


def band(rng, lo, hi, n=LENGTH):
    # Start before the audible segment so that the IIR filters can settle.
    x = rng.standard_normal(n + 8192)
    return unit(filtering(x, lo, hi)[8192:])


def gaussian(t, center, width):
    return np.exp(-.5 * ((t - center) / width) ** 2)


def variation(rng, t, step):
    knots = np.arange(-step, t[-1] + 2 * step, step)
    # Adjacent fluctuations blend without abrupt amplitude changes.
    return np.interp(t, knots, rng.uniform(-1, 1, len(knots)))


def spatial(rng, lo, hi, shared):
    common = np.sqrt(shared) * band(rng, lo, hi)
    a = np.sqrt(1 - shared)
    return np.column_stack([common + a * band(rng, lo, hi) for _ in range(2)])


def pan(p):
    a = (np.asarray(p) + 1.) * (np.pi / 4)
    return np.stack([np.cos(a), np.sin(a)], axis=-1) * np.sqrt(2)


def air_and_leaves(rng):
    # Low distant rumble and a much softer, wide foreground canopy.
    air = spatial(rng, 49, 160, .85) * .47
    air += spatial(rng, 137, 430, .57) * .36
    air += spatial(rng, 360, 960, .31) * .19
    air += spatial(rng, 790, 1820, .16) * .075
    air *= (1. + .12 * variation(rng, T, 1.4))[:, None]
    for p, peaks in [(-.74, (2.7, 5.4, 14.9, 17.3)), (.68, (4.4, 6.3, 13.1, 18.0))]:
        gust = .13 + sum(gaussian(T, s, rng.uniform(.57, 1.36))
                         * rng.uniform(.42, .95) for s in peaks)
        gust *= 1 + .21 * variation(rng, T, .22) + .11 * variation(rng, T, .042)
        soft = .15 * spatial(rng, 490, 1380, .22)
        soft += .085 * spatial(rng, 1150, 3200, .12)
        soft += .043 * spatial(rng, 2750, 7500, .08)
        air += soft * gust[:, None] * pan(p)
        # Groups of nearby leaves rub briefly as each breeze arrives.
        for _ in range(225):
            start = int(rng.uniform(0, LENGTH - RATE * .29))
            n = int(rng.uniform(.018, .28) * RATE)
            t = np.arange(n) / n
            shape = (np.sin(np.pi * t) ** rng.uniform(1.3, 4.))
            flick = filtering(rng.standard_normal(n), rng.uniform(800, 2600),
                              rng.uniform(3800, 9500))
            v = shape * flick * gust[start:start + n] * rng.uniform(.016, .088)
            air[start:start + n] += v[:, None] * pan(p + rng.uniform(-.19, .19))
    return air


def roadway(rng):
    # A single muted vehicle on a road outside the courtyard. Frequency
    # follows the radial component of its velocity, not a linear siren glide.
    velocity, offset = 12.6, 35.
    x = (T - 9.35) * velocity
    distance = np.hypot(offset, x)
    gain = (offset / distance) ** 1.65
    radial = velocity * x / distance
    p = .67 * x / distance
    base = 75.5 + 1.25 * np.tanh(x / 28.) + .67 * variation(rng, T, .85)
    phase = (TWOPI / RATE) * np.cumsum(base * (343 / (343 + radial)))
    motor = sum(a * np.sin(phase * k + rng.uniform(0, TWOPI))
                for a, k in [(.096, 1), (.104, 2), (.053, 3), (.032, 4)])
    motor += .25 * band(rng, 72, 255)
    motor += .18 * band(rng, 250, 630)
    wheels = .26 * spatial(rng, 470, 1180, .62) + .11 * spatial(rng, 1030, 2210, .44)
    wheels *= (1 + .1 * variation(rng, T, .19))[:, None]
    passing = wheels * gain[:, None] ** .45 + motor[:, None]
    return passing * gain[:, None] * pan(p)


def bird_note(rng, duration, contour, rasp):
    # Asymmetric air onset and release, slow pitch curvature, throat noise,
    # jitter and independent harmonic colouring for each syllable.
    n = int(round(duration * RATE))
    t = np.arange(n) / RATE
    q = t / duration
    hz = np.interp(q, np.linspace(0, 1, len(contour)), contour)
    hz *= 1 + .013 * variation(rng, t, .006) + .006 * variation(rng, t, .0014)
    hz *= 1 + rng.uniform(.009, .022) * np.sin(TWOPI * rng.uniform(30, 54) * t)
    phi = TWOPI / RATE * np.cumsum(hz)
    envelope = np.sin(np.pi * q) ** .8 * (1.42 - .93 * q)
    envelope *= 1 + .19 * variation(rng, t, .012)
    envelope *= 1 + rasp * np.sin(TWOPI * rng.uniform(75, 115) * t)
    tone = np.sin(phi) + rng.uniform(.08, .2) * np.sin(2 * phi - .53)
    tone += .042 * np.sin(3 * phi + np.cos(phi * .024))
    tone += .105 * band(rng, 2100, 7450, n)
    tone *= 1 + .06 * band(rng, 37, 430, n)
    return envelope * tone


def birds(rng):
    # time, side, direct level, air cutoff and independently drawn syllables
    calls = [
        (1.12, -.61, 1.42, 7450, [
            (0., .124, [2310, 2760, 3210, 3320, 2940, 2510], .10),
            (.183, .085, [3090, 3620, 3460, 2440], .22),
            (.402, .157, [2320, 2340, 2950, 3530, 2940, 2120], .14)]),
        (3.86, .43, .52, 4100, [
            (0., .073, [3390, 3910, 4200, 3760], .28),
            (.121, .083, [3530, 4050, 3870, 3600], .27)]),
        (6.94, -.48, .90, 6650, [
            (0., .112, [2590, 2830, 3440, 3260, 2470], .14),
            (.179, .122, [2620, 3210, 3340, 2770, 2240], .17)]),
        (11.78, .51, .64, 4650, [
            (0., .084, [3620, 4100, 3380], .31),
            (.149, .063, [3650, 4290, 3620], .33),
            (.266, .071, [3700, 4150, 3810], .27),
            (.401, .056, [3820, 4170, 3460], .37)]),
        (15.94, -.34, 1.17, 6950, [
            (0., .158, [2170, 2390, 2980, 3200, 3190, 2430], .09),
            (.246, .082, [3380, 3640, 3170, 2490], .24),
            (.51, .12, [2850, 3250, 3180, 2660, 2230], .11)]),
        (18.26, .65, .40, 3900, [
            (0., .071, [3660, 4330, 3910, 3730], .28),
            (.154, .057, [3320, 3750, 4120, 3500], .35)])]
    out = np.zeros((LENGTH, 2))
    for start, side, level, cutoff, notes in calls:
        direct = np.zeros(RATE)
        for at, length, pitch, rasp in notes:
            y = bird_note(rng, length, pitch, rasp)
            i = round(at * RATE)
            direct[i:i + len(y)] += y * rng.uniform(.77, 1.12)
        direct = filtering(direct * level, 1150, cutoff)
        # Short outdoor reflections from two walls plus a sparser diffuse tail.
        for channel in [0, 1]:
            first = round(.00056 * RATE * max(0, side * (1 - 2 * channel)))
            impulse = np.zeros(round(.55 * RATE))
            impulse[first] = pan(side)[channel]
            for lag, strength in [(.023, .109), (.042, .082), (.077, .055), (.113, .032)]:
                impulse[round((lag + rng.uniform(-.003, .003)) * RATE)] += strength
            tau = np.arange(len(impulse)) / RATE
            diffuse = band(rng, 1400, 5200, len(tau)) * np.exp(-tau * 12) * (tau > .036)
            impulse += diffuse / np.linalg.norm(diffuse) * .096
            wavelet = fftconvolve(direct, impulse)
            i = round(start * RATE)
            out[i:i + len(wavelet), channel] += wavelet
    return out


def main():
    rng = np.random.default_rng(241239)
    sound = air_and_leaves(rng) + roadway(rng) + birds(rng)
    envelope = np.minimum(1, np.minimum(T / .39, (20 - T) / .75))
    sound *= np.sin(envelope[:, None] * np.pi / 2) ** 2
    sound = unit(sound) * 10 ** (-32. / 20)
    assert sound.shape == (LENGTH, 2) and np.max(np.abs(sound)) < .98
    pcm = np.rint(sound * 32767 + rng.random(sound.shape) - rng.random(sound.shape)).astype('<i2')
    path = Path(__file__).resolve().with_name("ambience.wav")
    with wave.open(str(path), 'wb') as dst:
        dst.setparams((2, 2, RATE, LENGTH, 'NONE', 'not compressed'))
        dst.writeframes(pcm.tobytes())
    with wave.open(str(path), 'rb') as src:
        assert src.getparams()[:4] == (2, 2, RATE, LENGTH)
        x = np.frombuffer(src.readframes(LENGTH), '<i2').astype(float) / 32768
    assert path.stat().st_size == 44 + LENGTH * 4
    print("ambience.wav 20.000 s stereo 48000 Hz PCM16, RMS %.2f dBFS, peak %.2f dBFS"
          % (10*np.log10(np.mean(x*x)), 20*np.log10(np.max(abs(x)))))


if __name__ == "__main__":
    main()
