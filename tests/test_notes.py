"""Notes over chords and key finding, against facts known apart from the implementation.

The golden cases record what the code answers; these say what it should.
"""

import pytest

from chordsym.keys import _best_first
from chordsym import KEY_PROFILES, Key, key_from_histogram, key_scores, note_over_chord

MAJOR, MINOR, DOMINANT = (0, 4, 7), (0, 3, 7), (0, 4, 7, 10)


@pytest.mark.parametrize(
    "pitch, chord, expected",
    [
        (5, MAJOR, ("11", "avoid")),
        (5, DOMINANT, ("11", "avoid")),
        (5, MINOR, ("11", "tension")),
        (1, DOMINANT, ("b9", "tension")),
        (1, MAJOR, ("b9", "avoid")),
        (3, DOMINANT, ("#9", "tension")),
        (3, MAJOR, ("#9", "outside")),
        (8, MINOR, ("b13", "avoid")),
        (8, (0, 3, 6, 10), ("b13", "tension")),
        (11, DOMINANT, ("7", "avoid")),  # a major seventh against a stated b7
        (10, MAJOR, ("b7", "tension")),  # a seventh the chord does not state
        (10, (0, 4, 7, 11), ("b7", "outside")),  # a b7 against a stated major seventh
        (10, (0, 3, 7, 11), ("b7", "outside")),
        (2, (0, 5, 7, 10, 2), ("9", "chord_tone")),  # C9sus4
        (2, (0, 2, 7), ("2", "chord_tone")),  # Csus2
        (2, (0, 2, 7, 10), ("2", "chord_tone")),  # C7sus2: no 4 beside it
        (10, (0, 4, 7, 9, 11), ("b7", "avoid")),  # a half step above the 13
        (2, (0, 5, 7, 2), ("2", "chord_tone")),  # no seventh, so no ninth
        (0, (4, 7, 10), ("R", "chord_tone")),  # a rootless voicing still has its root
    ],
)
def test_note_over_chord(pitch, chord, expected):
    assert note_over_chord(pitch, root=0, chord=chord) == expected
    for shift in (1, 7, 60):  # only the distance to the root counts
        assert note_over_chord(pitch + shift, root=shift, chord=chord) == expected


@pytest.mark.parametrize("name", sorted(KEY_PROFILES))
@pytest.mark.parametrize("minor", [False, True])
def test_a_key_s_own_profile_is_that_key_at_every_tonic(name, minor):
    weights = KEY_PROFILES[name]["minor" if minor else "major"]
    for tonic in range(12):
        histogram = [weights[(pc - tonic) % 12] for pc in range(12)]
        (key, best), *_ = key_scores(histogram, profile=name)
        assert key == Key(tonic, minor)
        assert best == pytest.approx(1.0)


def test_a_minor_melody_is_in_a_minor():
    histogram = [0] * 12
    for pitch in (57, 60, 64, 57, 59, 60, 62, 64, 57):
        histogram[pitch % 12] += 1
    key, confidence = key_from_histogram(histogram)
    assert key == Key(9, minor=True)
    assert 0 < confidence <= 1


def test_ties_go_to_the_lower_tonic_and_leave_no_confidence():
    augmented = [1, 0, 0, 0, 1, 0, 0, 0, 1, 0, 0, 0]  # C, E and G# are alike in it
    for shift in range(4):
        rotated = [augmented[(pc - shift) % 12] for pc in range(12)]
        key, confidence = key_from_histogram(rotated)
        assert key.tonic < 4
        assert confidence == pytest.approx(0, abs=1e-9)


def test_a_tie_at_a_rounding_boundary_is_still_a_tie():
    histogram = [0, 0, 0, 0, 1.28, 0, 1.18, 0, 0, 0, 1.6200000940111914, 0]
    (first, a), (second, b), *_ = key_scores(histogram, profile="temperley")
    assert (first, second) == (Key(11), Key(11, minor=True))
    assert a == pytest.approx(b, abs=1e-12)


@pytest.mark.parametrize("scale", [1e-300, 1e-200, 1e-9, 1e200, 5e307])
def test_only_the_proportions_of_a_histogram_count(scale):
    scale_notes = [2, 0, 1, 0, 1, 1, 0, 1, 0, 1, 0, 1]
    key, confidence = key_from_histogram(scale_notes)
    scaled_key, scaled = key_from_histogram([v * scale for v in scale_notes])
    assert scaled_key == key
    assert scaled == pytest.approx(confidence)


def test_a_histogram_flat_but_for_rounding_has_no_clear_key():
    chromatic, now = [0.0] * 12, 0.0
    for pitch in range(
        48
    ):  # equal notes, timed by adding up: durations differ in the last bits
        end = now + 0.1
        chromatic[pitch % 12] += end - now
        now = end
    assert len(set(chromatic)) > 1
    assert key_from_histogram(chromatic) == (Key(0), 0.0)
    assert key_from_histogram([2**53 + 1] + [2**53] * 11) == (Key(0), 0.0)


def test_near_ties_are_measured_from_the_best_not_from_each_other():
    third = 0.6e-9
    scores = [(Key(2), 0.5 - 2 * third), (Key(1), 0.5 - third), (Key(0), 0.5)]
    assert [key.tonic for key, _ in _best_first(scores)] == [1, 0, 2]
    apart = [(Key(1), 0.5 - 1e-7), (Key(0), 0.5)]
    assert [key.tonic for key, _ in _best_first(apart)] == [0, 1]


def test_a_tie_never_has_negative_confidence():
    for shift in range(12):
        whole_tone = [(pc + shift) % 2 * 0.1 for pc in range(12)]
        assert key_from_histogram(whole_tone)[1] >= 0


def test_a_mapping_is_not_read_by_its_keys():
    with pytest.raises(ValueError):
        key_from_histogram({pc: 1 for pc in range(12)})


@pytest.mark.parametrize(
    "bad",
    [
        [1] * 11,
        [float("nan")] * 12,
        [float("inf")] + [1] * 11,
        [-1] + [1] * 11,
        [10**400] + [1] * 11,
        ["1"] * 12,
        [None] * 12,
        [True] * 12,
    ],
)
def test_a_histogram_that_is_not_one_is_refused(bad):
    with pytest.raises(ValueError):
        key_from_histogram(bad)


def test_a_profile_without_a_mode_is_refused_by_name():
    with pytest.raises(ValueError, match="minor"):
        key_scores([1] * 12, profile={"major": [1] * 12})


@pytest.mark.parametrize(
    "pitch, root, chord",
    [
        (5.0, 0, MAJOR),
        (5, 0.5, MAJOR),
        (5, 0, "G7"),
        (5, 0, (0, 4.0)),
        (True, 0, MAJOR),
    ],
)
def test_a_pitch_is_a_whole_number(pitch, root, chord):
    with pytest.raises(TypeError):
        note_over_chord(pitch, root=root, chord=chord)
