"""Constant audio offset for short clips. Positive d means t_B = t_A + d."""

import subprocess

import numpy as np

RATE = 8000
LIMIT = 120


def _decode(path, ffmpeg):
    # Fill gaps and honor stream delays relative to container start.
    cmd = [str(ffmpeg), "-nostdin", "-v", "error", "-i", str(path),
           "-map", "0:a:0", "-t", str(LIMIT), "-ac", "1",
           "-af", f"aresample={RATE}:async=1:first_pts=0",
           "-f", "f32le", "-"]
    result = subprocess.run(cmd, capture_output=True, timeout=90)
    if result.returncode:
        return None
    return np.frombuffer(result.stdout, dtype="<f4")


def _fail(reason):
    return dict(offset=0.0, reliable=False, confidence=0.0, reason=reason)


def overlap_similarity(a, b, lag):
    """Compare only the common part so a longer overlap cannot win a tie."""
    x,y=a[max(-lag,0):],b[max(lag,0):]
    n=min(len(x),len(y))
    x=x[:n].astype(np.float64)
    y=y[:n].astype(np.float64)
    x-=x.mean()
    y-=y.mean()
    return float(abs(np.sum(x*y))/max(1e-12,np.sqrt(np.sum(x*x)*np.sum(y*y))))


def _match(a, b):
    """Partially whitened cross-correlation, with ambiguity and noise gates."""
    shortest = min(len(a), len(b))
    if shortest < RATE:
        return _fail("audio_shorter_than_1s")
    n = 1 << (len(a) + len(b) - 2).bit_length()
    lo, hi = round(n * 120 / RATE), round(n * 3500 / RATE)
    spectra = []
    for data in (a, b):
        x = data.astype(np.float64)
        x -= x.mean()
        if not np.isfinite(x).all() or np.mean(x * x) < 1e-10:
            return _fail("silent_or_invalid")
        # Fade cut boundaries to avoid matching artificial start/end clicks.
        fade = np.linspace(0., 1., RATE // 50)
        x[:len(fade)] *= fade
        x[-len(fade):] *= fade[::-1]
        s = np.fft.rfft(x, n)[lo:hi]
        amp = np.abs(s)
        if amp.max() < 1e-6 or amp.sum() / amp.max() < 10:
            return _fail("insufficient_bandwidth")
        # Exponent < 1 keeps weak noisy bins from dominating the peak.
        s /= (amp + 0.05 * amp.mean()) ** 0.75
        spectra.append(s / np.sqrt(np.sum(np.abs(s) ** 2)))
    cross = np.zeros(n // 2 + 1, dtype=np.complex128)
    cross[lo:hi] = spectra[0].conj() * spectra[1]
    corr = np.abs(np.fft.irfft(cross, n)) * (n / 2)
    required = min(3 * RATE, max(int(0.8 * RATE), shortest // 5))
    neg = len(a) - required
    peaks = np.concatenate((corr[n - neg:], corr[:len(b) - required + 1]))
    k = int(peaks.argmax())
    delay = (k - neg) / RATE
    peak = float(peaks[k])
    # Ignore nearby reflections of the same peak when looking for ties.
    radius = int(0.06 * RATE)
    peaks[max(0, k - radius):k + radius + 1] = 0
    uniqueness = peak / max(1e-12, float(peaks.max()))
    strength = peak / max(1e-12, float(np.sqrt(np.mean(peaks ** 2))))
    # A heuristic score, not a calibrated probability. Prefer manual sync
    # to a false match on repeated music, weak audio or unrelated clips.
    quality = min(peak / 0.02, strength / 9., (uniqueness - 1.) / 0.18)
    if quality>=1:
        primary=overlap_similarity(a,b,k-neg)
        for _ in range(4):
            j=int(peaks.argmax())
            if peaks[j]<peak*.1:
                break
            alternate=overlap_similarity(a,b,j-neg)
            if alternate>=max(.75,primary*.95):
                quality=0.
                break
            peaks[max(0,j-radius):j+radius+1]=0
    ok = quality >= 1.
    return dict(offset=delay if ok else 0., candidate_offset=delay,
                reliable=ok, confidence=round(max(0., min(1., quality / 2)), 4),
                peak=round(peak, 5), peak_to_rms=round(strength, 3),
                peak_ratio=round(uniqueness, 3),
                reason="ok" if ok else "weak_or_ambiguous_match")


def estimate(a, b, ffmpeg):
    """Return JSON-safe diagnostics. If unreliable, request manual alignment."""
    try:
        x, y = _decode(a, ffmpeg), _decode(b, ffmpeg)
    except subprocess.TimeoutExpired:
        return _fail("decode_timeout")
    if x is None or y is None:
        return _fail("missing_audio_or_decode_failure")
    return _match(x, y)
