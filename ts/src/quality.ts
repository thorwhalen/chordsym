/**
 * The detailed quality of a chord: one of 17 (`maj7`, `min7`, `hdim7`, `sus4`, ...).
 * TypeScript twin of chordsym/quality.py; the table is generated from chordsym/_grammar.py.
 */
import type { DialectOptions } from "./dialects.js";
import { resolveDialect } from "./dialects.js";
import { QUALITIES, QUALITY_IDS as IDS } from "./grammar.generated.js";
import { chordTones, parseChord, strip, whole } from "./parse.js";

/** One of the 17 quality ids. */
export type QualityId = keyof typeof QUALITIES;

/** A quality's table row (see `QUALITIES` in chordsym/_grammar.py). */
export interface QualityInfo {
  intervals: number[];
  roles: string[];
  short: string;
  symbol: string;
  minorish: boolean;
  mark: string;
}

/** The 17 quality ids, in table order. */
export const QUALITY_IDS: readonly QualityId[] = IDS;

const ROOT_RE = whole("root");

/** The table row of `quality`. Throws RangeError (Python: ValueError) for an unknown name. */
export function qualityInfo(quality: string): QualityInfo {
  if (typeof quality !== "string" || !Object.hasOwn(QUALITIES, quality)) {
    throw new RangeError(
      `chordsym: unknown chord quality ${JSON.stringify(quality)}; one of ${QUALITY_IDS.join(", ")}`,
    );
  }
  const row = QUALITIES[quality as QualityId];
  return { ...row, intervals: [...row.intervals], roles: [...row.roles] };
}

/**
 * The detailed quality id of `symbol`, or null for a non-chord. Read from the chord's tones:
 * extensions and alterations fold onto the nearest quality (`C9`, `C13`, `C7b5` are `7`,
 * `Cmaj9` is `maj7`, `Cm6/9` is `min6`, `C7sus4` is `sus4`); an augmented seventh is `aug`.
 */
export function chordQuality(symbol: string, options: DialectOptions = {}): QualityId | null {
  const parsed = parseChord(symbol, options);
  const tones = chordTones(symbol, { ...options, bassFirst: false });
  if (parsed === null || tones === null) return null;
  const [root, coarse] = parsed;
  const degrees = new Set(tones.map((tone) => (((tone - root) % 12) + 12) % 12));
  const match = ROOT_RE.exec(strip(resolveDialect(options.dialect)(symbol)));
  const rest = match?.[3] ?? "";
  if (coarse === "open") {
    if (degrees.has(5)) return "sus4";
    return degrees.has(2) ? "sus2" : "5";
  }
  if (coarse === "diminished") {
    if (degrees.has(9)) return "dim7";
    return degrees.has(10) || rest.includes("ø") ? "hdim7" : "dim";
  }
  if (coarse === "minor") {
    // Cm7b5 spelled C-7b5: a diminished fifth
    if (degrees.has(6) && !degrees.has(7)) return degrees.has(10) ? "hdim7" : "dim";
    if (degrees.has(11)) return "minmaj7";
    if (degrees.has(10)) return "min7";
    return degrees.has(9) ? "min6" : "min";
  }
  if (degrees.has(8) && !degrees.has(7) && !degrees.has(6)) return degrees.has(11) ? "augmaj7" : "aug";
  if (degrees.has(11)) return "maj7";
  if (degrees.has(10)) return "7";
  if (degrees.has(9)) return "maj6";
  return degrees.has(2) ? "add9" : "maj";
}
