/**
 * What a note is over a chord: its role (`3`, `b7`, `#11`) and whether it fits.
 * TypeScript twin of chordsym/over_chord.py, whose docstring states the rules.
 */
import { ALTERED_TENSIONS, UPPER_NAMES } from "./grammar.generated.js";
import { mod } from "./parse.js";

export type NoteClass = "chord_tone" | "tension" | "avoid" | "outside";

const ALTERED: ReadonlySet<string> = new Set(ALTERED_TENSIONS);

/** `n` modulo 12, for a whole number; anything else throws, as in Python. */
function pitchClass(n: number): number {
  if (!Number.isInteger(n)) throw new TypeError(`chordsym: pitches and chord tones are whole numbers, not ${String(n)}`);
  return mod(n, 12);
}

/** The name, within a chord, of its tone `interval` semitones above its root. */
function toneName(interval: number, tones: ReadonlySet<number>): string {
  const hasThird = tones.has(3) || tones.has(4);
  const seventh = tones.has(10) || tones.has(11);
  switch (interval) {
    case 0: return "R";
    case 1: return "b9";
    case 2: return hasThird || (tones.has(5) && seventh) ? "9" : "2";
    case 3: return tones.has(4) ? "#9" : "b3";
    case 4: return "3";
    case 5: return hasThird ? "11" : "4";
    case 6: return tones.has(7) ? "#11" : "b5";
    case 7: return "5";
    case 8: return tones.has(7) ? "b13" : "#5";
    case 9: return tones.has(3) && tones.has(6) && !seventh ? "bb7" : seventh ? "13" : "6";
    case 10: return "b7";
    default: return "7";
  }
}

/**
 * `[role, class]` of `pitch` over a chord. `pitch` and `root` are pitch classes or MIDI notes
 * (only their difference counts); `chord` is the chord's tones as semitones above its root.
 * All are whole numbers (anything else throws a TypeError).
 *
 * @example
 * noteOverChord(5, { root: 0, chord: [0, 4, 7] });      // ["11", "avoid"]: F over C
 * noteOverChord(1, { root: 0, chord: [0, 4, 7, 10] });  // ["b9", "tension"]: Db over C7
 */
export function noteOverChord(
  pitch: number,
  { root, chord }: { root: number; chord: Iterable<number> },
): [string, NoteClass] {
  const tones = new Set([0]);
  for (const c of chord) tones.add(pitchClass(c));
  const interval = mod(pitchClass(pitch) - pitchClass(root), 12);
  if (tones.has(interval)) return [toneName(interval, tones), "chord_tone"];
  // A minor third is a b3 over a chord without a major third (sus, power), else a #9.
  const role = interval === 3 && !tones.has(4) ? "b3" : UPPER_NAMES[interval]!;
  const altered = ALTERED.has(role);
  const sus4 = tones.has(5) && !tones.has(3) && !tones.has(4);
  const dominant = tones.has(10) && (tones.has(4) || sus4);
  if (interval === 4 && sus4) return [role, "avoid"]; // the third against a suspended fourth
  if (tones.has(mod(interval - 1, 12)) && !(dominant && altered)) return [role, "avoid"]; // a half step above a chord tone
  if (interval === 10 && tones.has(11)) return [role, "outside"]; // a b7 against a stated major seventh
  if (altered && !dominant) {
    const lydian = role === "#11" && tones.has(4);
    const locrian = role === "b13" && tones.has(3) && tones.has(6);
    return [role, lydian || locrian ? "tension" : "outside"];
  }
  return [role, "tension"];
}
