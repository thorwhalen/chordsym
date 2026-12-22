"""Notes over chords and key finding, against facts known apart from the implementation.

The golden cases record what the code answers; these say what it should.
"""

import pytest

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


@pytest.mark.parametrize("bad", [[1] * 11, [float("nan")] * 12, [-1] + [1] * 11])
def test_a_histogram_that_is_not_one_is_refused(bad):
    with pytest.raises(ValueError):
        key_from_histogram(bad)
