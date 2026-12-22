"""What a chord does in a key, and which key it is: from a song's chords, or from its notes.

>>> key = estimate_key(["G", "D", "Em", "C", "G", "D", "G"])
>>> key
Key(tonic=7, minor=False)
>>> [chord_function(symbol, key) for symbol in ["G", "Em", "C", "Bb", "N.C."]]
['tonic', 'diatonic', 'diatonic', 'outside', None]
>>> estimate_key(["Am", "Dm", "E7", "Am"])
Key(tonic=9, minor=True)

From notes, the key is found by Krumhansl and Schmuckler's method: correlate how much each
pitch class sounds with a profile of how well it fits each of the 24 keys
(:data:`KEY_PROFILES`).

>>> key_from_histogram([2, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])  # a C major scale, C twice
(Key(tonic=0, minor=False), 0.6536...)
"""

from __future__ import annotations

import math
from collections import Counter
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import dataclass
from numbers import Real

from chordsym import _grammar
from chordsym.dialects import Dialect, resolve_dialect
from chordsym.parse import parse_chord

_MAJOR_KEY = {degree: set(qs) for degree, qs in _grammar.MAJOR_KEY.items()}
_MINOR_KEY = {degree: set(qs) for degree, qs in _grammar.MINOR_KEY.items()}
_WEIGHTS = _grammar.KEY_WEIGHTS

#: The key profiles by name: 12 weights for a major key and 12 for a minor one, tonic first.
KEY_PROFILES = _grammar.KEY_PROFILES


@dataclass(frozen=True)
class Key:
    """A key: its tonic as a pitch class (C = 0, C# = 1, ... B = 11), major or minor."""

    tonic: int
    minor: bool = False

    def __post_init__(self):
        if isinstance(self.tonic, bool) or not isinstance(self.tonic, int):
            raise TypeError(f"Key tonic must be an int pitch class, not {self.tonic!r}")
        if not 0 <= self.tonic < 12:
            raise ValueError(f"Key tonic must be 0-11 (C = 0), not {self.tonic}")


def _function(parsed: tuple[int, str], key: Key) -> str:
    root, quality = parsed
    degree = (root - key.tonic) % 12
    qualities = (_MINOR_KEY if key.minor else _MAJOR_KEY).get(degree)
    if qualities is None or (quality != "open" and quality not in qualities):
        return "outside"
    return "tonic" if degree == 0 else "diatonic"


def chord_function(
    symbol: str, key: Key, *, dialect: str | Dialect = "default"
) -> str | None:
    """``"tonic"``, ``"diatonic"`` or ``"outside"`` in ``key``; None if ``symbol`` is not a chord.

    ``dialect`` names how ``symbol`` is spelled, as in :func:`chordsym.parse_chord`.
    """
    parsed = parse_chord(symbol, dialect=dialect)
    return None if parsed is None else _function(parsed, key)


def estimate_key(
    symbols: Iterable[str], *, dialect: str | Dialect = "default"
) -> Key | None:
    """The key that best explains a song's chords, in order; None if there are no chords.

    Each chord scores for a key when it belongs to it, and more when it is its
    tonic; a song that starts or ends on a key's tonic chord scores extra for
    that key. Ties go to the major key, and to the lower tonic. ``dialect`` names
    how ``symbols`` are spelled, as in :func:`chordsym.parse_chord`.

    >>> estimate_key(["Cs", "Fs", "Gs", "Cs"], dialect="chordonomicon")
    Key(tonic=1, minor=False)
    """
    normalise = resolve_dialect(
        dialect
    )  # an unknown dialect raises, even with no symbols
    chords = [p for p in (parse_chord(s, dialect=normalise) for s in symbols) if p]
    if not chords:
        return None
    # Each distinct chord is scored once per key, times how often it occurs. That equals
    # adding each occurrence's weight in turn because the weights are integers (exact in
    # floating point in any order; tests/test_chordsym.py checks they stay integers).
    # Still an explicit loop, not sum(), which compensates float rounding on Python 3.12+.
    counts = Counter(chords).items()
    ends = (chords[0], chords[-1])
    best, best_score = None, float("-inf")
    for tonic in range(12):
        for minor in (False, True):
            key = Key(tonic, minor)
            score = 0.0
            for parsed, n in counts:
                score += n * _WEIGHTS[_function(parsed, key)]
            for parsed in ends:
                if _function(parsed, key) == "tonic":
                    score += _WEIGHTS["ends"]
            if score > best_score:
                best, best_score = key, score
    return best


#: Two correlations closer than this are the same fit; float noise is far smaller.
_SAME_FIT = 1e-9

#: A spread this small, in weights whose largest is about 1, is rounding (of float64 durations) and not music.
_FLAT = 1e-9


def _profile(profile: str | dict) -> dict:
    if isinstance(profile, str):
        if profile not in KEY_PROFILES:
            raise ValueError(
                f"Unknown key profile {profile!r}; one of {tuple(KEY_PROFILES)}"
            )
        return KEY_PROFILES[profile]
    missing = [mode for mode in ("major", "minor") if mode not in profile]
    if missing:
        raise ValueError(f"A key profile has 12 weights for each mode; no {missing}")
    return {
        mode: _twelve(profile[mode], "A key profile") for mode in ("major", "minor")
    }


def _twelve(values: Iterable[float], what: str) -> list[float]:
    """``values`` checked (12 finite numbers, none negative), as floats whose largest is 1.

    Only their proportions matter to a correlation, and at that scale its squares can
    neither overflow nor vanish.
    """
    given = [values] if isinstance(values, Mapping) else list(values)
    error = ValueError(f"{what} is 12 finite numbers, none negative, not {given!r}")
    if len(given) != 12 or not all(
        isinstance(v, Real) and not isinstance(v, bool) for v in given
    ):
        raise error
    try:
        out = [float(v) for v in given]
    except OverflowError:  # an int or a fraction beyond the largest float
        raise error from None
    if not all(math.isfinite(v) and v >= 0 for v in out):
        raise error
    largest = max(out)
    return [v / largest for v in out] if largest else out


def _correlation(xs: Sequence[float], ys: Sequence[float]) -> float:
    """Pearson's correlation; 0 when either side is flat (it favours no pitch class), or flat
    but for float noise: twelve equal totals of durations rarely come out equal to the last bit.

    Explicit loops, not ``sum()``, which compensates float rounding on Python 3.12+ and
    would then differ from the TypeScript twin.
    """
    if max(xs) - min(xs) <= _FLAT or max(ys) - min(ys) <= _FLAT:
        return 0.0
    mean_x = mean_y = xy = xx = yy = 0.0
    for x, y in zip(xs, ys):
        mean_x += x
        mean_y += y
    mean_x /= len(xs)
    mean_y /= len(ys)
    for x, y in zip(xs, ys):
        dx, dy = x - mean_x, y - mean_y
        xy += dx * dy
        xx += dx * dx
        yy += dy * dy
    spread = math.sqrt(xx) * math.sqrt(yy)
    return xy / spread if spread else 0.0


def _best_first(scores: list[tuple[Key, float]]) -> list[tuple[Key, float]]:
    """``scores`` sorted, those within 1e-9 of the best of their group in the order given.

    Two keys that fit equally well differ by float noise, which must not pick between them.
    """
    order = {key: i for i, (key, _) in enumerate(scores)}
    out, group = [], []
    for scored in sorted(scores, key=lambda scored: -scored[1]):
        if group and group[0][1] - scored[1] > _SAME_FIT:
            out += sorted(group, key=lambda scored: order[scored[0]])
            group = []
        group.append(scored)
    return out + sorted(group, key=lambda scored: order[scored[0]])


def key_scores(
    histogram: Iterable[float], *, profile: str | dict = "krumhansl_kessler"
) -> list[tuple[Key, float]]:
    """All 24 keys with how well each fits ``histogram`` (a correlation, -1 to 1), best first.

    ``histogram`` is how much each pitch class sounds, C first: 12 counts or total durations
    (a list, not a mapping from pitch class to count).
    ``profile`` is a name in :data:`KEY_PROFILES`, or your own ``{"major": 12 weights,
    "minor": 12 weights}``, tonic first. Ties go to the lower tonic, then to the major key.

    >>> [key for key, _ in key_scores([1, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1])[:2]]
    [Key(tonic=0, minor=False), Key(tonic=9, minor=True)]
    """
    weights = _profile(profile)
    hist = _twelve(histogram, "A pitch-class histogram")
    scores = []
    for tonic in range(12):
        from_tonic = hist[tonic:] + hist[:tonic]
        for minor in (False, True):
            mode = weights["minor" if minor else "major"]
            scores.append((Key(tonic, minor), _correlation(from_tonic, mode)))
    return _best_first(scores)


def key_from_histogram(
    histogram: Iterable[float], *, profile: str | dict = "krumhansl_kessler"
) -> tuple[Key, float] | None:
    """``(key, confidence)`` of the best key for a pitch-class histogram; None if it is empty.

    Arguments as in :func:`key_scores`. The confidence is the best key's correlation, scaled
    down when its lead over the runner-up is under 0.2: near 1 for a clear, well-fitting key,
    near 0 for a near-tie, often between a major key and its relative minor. It ranks results
    and is not a probability.

    >>> key_from_histogram([0] * 12) is None
    True
    >>> key_from_histogram([1] * 12)  # every pitch class alike: no key stands out
    (Key(tonic=0, minor=False), 0.0)
    """
    hist = histogram if isinstance(histogram, Mapping) else list(histogram)
    scores = key_scores(hist, profile=profile)
    if not any(hist):
        return None
    (key, best), (_, second) = scores[:2]
    # A tie's order can put the key that is behind by float noise first: no lead either way.
    lead = min(1.0, max(0.0, best - second) / _grammar.KEY_CLEAR_MARGIN)
    return key, max(best, 0.0) * lead
