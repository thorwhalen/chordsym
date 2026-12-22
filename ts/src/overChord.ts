/**
 * What a note is over a chord: its role (`3`, `b7`, `#11`) and whether it fits.
 * TypeScript twin of chordsym/over_chord.py, whose docstring states the rules.
 */
import { ALTERED_TENSIONS, NOTE_RULES_VERSION, UPPER_NAMES } from "./grammar.generated.js";
import { mod } from "./parse.js";

/** The version of the classification rules; it changes when a role or a class does. */
export const RULES_VERSION: number = NOTE_RULES_VERSION;

export type NoteClass = "chord_tone" | "tension" | "avoid" | "outside";

const ALTERED: ReadonlySet<string> = new Set(ALTERED_TENSIONS);

/** The name, within a chord, of its tone `interval` semitones above its root. */
function chordToneName(interval: number, tones: ReadonlySet<number>): string {
  const hasThird = tones.has(3) || tones.has(4);
  const seventh = tones.has(10) || tones.has(11);
  switch (interval) {
    case 0: return "R";
    case 1: return "b9";
    case 2: return hasThird ? "9" : "2";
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
  for (const c of chord) tones.add(mod(c, 12));
  const interval = mod(pitch - root, 12);
  if (tones.has(interval)) return [chordToneName(interval, tones), "chord_tone"];
  // A minor third is a b3 over a chord without a major third (sus, power), else a #9.
  const role = interval === 3 && !tones.has(4) ? "b3" : UPPER_NAMES[interval]!;
  const altered = ALTERED.has(role);
  const sus4 = tones.has(5) && !tones.has(3) && !tones.has(4);
  const dominant = tones.has(10) && (tones.has(4) || sus4);
  if (interval === 4 && sus4) return [role, "avoid"]; // the third against a suspended fourth
  if (tones.has(mod(interval - 1, 12)) && !(dominant && altered)) return [role, "avoid"]; // a half step above a chord tone
  const statesSeventh = tones.has(9) || tones.has(10) || tones.has(11);
  if (interval >= 10 && !statesSeventh) return [role, "tension"]; // a seventh the chord does not state
  if (altered && !dominant) {
    const lydian = role === "#11" && tones.has(4);
    const locrian = role === "b13" && tones.has(3) && tones.has(6);
    return [role, lydian || locrian ? "tension" : "outside"];
  }
  return [role, "tension"];
}
