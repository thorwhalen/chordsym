"""Tests for chordsym."""

import random

import pytest

import chordsym

from chordsym import (
    DIALECTS,
    Key,
    chord_function,
    chord_tones,
    estimate_key,
    is_chord_token,
    key_name,
    parse_chord,
    transpose_chord,
    transposition_table,
    uses_flats,
)
from chordsym import _grammar
from chordsym._fixtures import load
from chordsym.keys import _function
from chordsym.dialects import register_dialect, unregister_dialect
from chordsym.parse import PARSE_CACHE_SIZE, _parse


def test_parse_and_tokens():
    assert parse_chord("Bm7b5") == (11, "diminished")
    assert parse_chord("A7sus4") == (9, "open")
    assert parse_chord("Bridge") is None and not is_chord_token("Bridge")
    assert is_chord_token("Bb7(4)(9)")


def test_tones():
    assert chord_tones("Am/G") == (7, 9, 0, 4)
    assert chord_tones("N.C.") is None


def test_keys():
    assert estimate_key([]) is None
    assert estimate_key(["Am", "Dm", "E7", "Am"]) == Key(9, minor=True)
    assert chord_function("Bb", Key(7)) == "outside"
    assert uses_flats(Key(5)) and not uses_flats(None)
    assert key_name(Key(6, minor=True)) == "F#m"


def test_transpose_roundtrip():
    for c in ("G", "F#m7", "C/E", "D7/9", "C6/9", "(Em7)"):
        assert transpose_chord(transpose_chord(c, 5), -5, flats=False) in (
            c,
            transpose_chord(transpose_chord(c, 5), -5),
        )
    assert transpose_chord("N.C.", 4) == "N.C."
    assert transposition_table(["G", "D"], 0)["chords"] == {"G": "G", "D": "D"}


def test_dialects():
    assert parse_chord("Cs") is None and parse_chord("Cs", dialect="chordonomicon") == (
        1,
        "major",
    )
    assert chord_tones("Gno3d", dialect="chordonomicon") == (7, 2)
    assert parse_chord("A:min", dialect="harte") == (9, "minor")
    assert parse_chord("N", dialect="harte") is None
    with pytest.raises(ValueError, match="chordonomicon"):
        parse_chord("C", dialect="nope")


def test_dialects_are_extensible():
    assert parse_chord("am", dialect=str.capitalize) == (9, "minor")  # a function
    assert register_dialect("lower", str.capitalize) is str.capitalize
    try:
        assert parse_chord("am", dialect="lower") == (9, "minor")
        assert estimate_key(["am", "dm", "e7"], dialect="lower") == Key(9, minor=True)
        assert "lower" in DIALECTS
    finally:
        unregister_dialect("lower")
    assert "lower" not in DIALECTS
    with pytest.raises(ValueError):
        unregister_dialect("lower")
    with pytest.raises(ValueError):
        unregister_dialect("harte")


def test_built_in_dialects_are_read_only():
    with pytest.raises(TypeError):
        DIALECTS["mine"] = str.upper
    with pytest.raises(ValueError, match="built-in"):
        register_dialect("harte", str.upper)
    with pytest.raises(TypeError):
        register_dialect("mine", "not a function")
    with pytest.raises(TypeError):
        parse_chord("C", dialect=None)

    class Unhashable:
        __hash__ = None

        def __call__(self, symbol):
            return symbol

    with pytest.raises(TypeError, match="hashable"):
        parse_chord("C", dialect=Unhashable())


def test_parse_chord_is_memoised_on_symbol_and_dialect():
    assert _parse.cache_info().maxsize == PARSE_CACHE_SIZE
    _parse.cache_clear()
    first = parse_chord("Cs", dialect="chordonomicon")
    assert isinstance(first, tuple)  # immutable, so sharing the cached value is safe
    assert (
        parse_chord("Cs", dialect="chordonomicon") is first
    )  # the same object: cached
    assert parse_chord("Cs") is None  # the dialect is part of the key
    calls = []

    def counted(symbol):
        calls.append(symbol)
        return symbol

    assert parse_chord("Am", dialect=counted) == parse_chord("Am", dialect=counted)
    assert calls == ["Am"]  # the second call did not run the dialect


def _estimate_key_per_chord(symbols):
    """estimate_key as it was before counting chords: every occurrence summed in turn."""
    chords = [p for p in map(parse_chord, symbols) if p]
    if not chords:
        return None
    best, best_score = None, float("-inf")
    for tonic in range(12):
        for minor in (False, True):
            key, score = Key(tonic, minor), 0.0
            for parsed in chords:
                score += _grammar.KEY_WEIGHTS[_function(parsed, key)]
            for parsed in (chords[0], chords[-1]):
                if _function(parsed, key) == "tonic":
                    score += _grammar.KEY_WEIGHTS["ends"]
            if score > best_score:
                best, best_score = key, score
    return best


def test_counted_key_scores_are_exact():
    """Scoring distinct chords times their count equals the per-chord sum only because
    the weights are integers (exact in floating point whatever the order)."""
    assert all(float(w).is_integer() for w in _grammar.KEY_WEIGHTS.values())
    tokens = [c["args"][0] for c in load()["cases"] if c["fn"] == "parse_chord"]
    rng = random.Random(0)
    songs = [
        [rng.choice(tokens) for _ in range(rng.randint(0, 80))] for _ in range(2000)
    ]
    songs += [c["args"][0] for c in load()["cases"] if c["fn"] == "estimate_key"]
    for song in songs:
        if all(isinstance(t, str) for t in song):
            assert estimate_key(song) == _estimate_key_per_chord(song), song


# Parser gaps found by fuzzing chord_quality (issue 20); the golden cases pin the rest.
@pytest.mark.parametrize(
    "symbol, tones",
    [
        ("C7M", (0, 4, 7, 11)),
        ("C7+", (0, 4, 7, 11)),
        ("Cm7M", (0, 3, 7, 11)),
        ("C7+5", (0, 4, 8, 10)),  # not a major seventh: the +5 is a raised fifth
        ("Cm7-5", (0, 3, 6, 10)),
        ("Csus24", (0, 2, 5, 7)),
        ("Cadd4", (0, 4, 7, 5)),
        ("Cadd11", (0, 4, 7, 5)),
        ("C2", (0, 4, 7, 2)),
        ("C11", (0, 4, 7, 10, 2, 5)),
        ("C13", (0, 4, 7, 10, 2, 9)),  # the 11 is left out, as voiced
        ("Cma7", (0, 4, 7, 11)),
        ("Cmi7b5", (0, 3, 6, 10)),
        ("CdimM7", (0, 3, 6, 11)),
        ("C7alt", (0, 4, 6, 10, 1, 3, 8)),
        ("C7no3", (0, 7, 10)),
    ],
)
def test_parser_gaps_read_these_tones(symbol, tones):
    assert chordsym.chord_tones(symbol) == tones


@pytest.mark.parametrize("symbol", ["Co", "Cmi", "Ch7", "Go", "Do", "Ami"])
def test_lyric_words_stay_unread(symbol):
    """A bare ``o``, ``mi`` or ``h7`` is not worth reading: ``Go``, ``Do``, ``Ami`` are words."""
    assert not chordsym.is_chord_token(symbol)


def test_madd9_is_still_minor_not_a_ma_chord():
    assert chordsym.parse_chord("Cmadd9") == (0, "minor")
