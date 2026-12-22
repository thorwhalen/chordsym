/**
 * chordsym: chord symbols without dependencies — parse, pitch classes, keys, transposition.
 *
 * The TypeScript twin of the Python package `chordsym` (same repository). Both read one
 * grammar (generated from chordsym/_grammar.py) and pass the same golden cases
 * (fixtures/cases.json). Names are camelCase; Python's keyword arguments are an options
 * object.
 *
 * @example
 * parseChord("Am7");                         // [9, "minor"]
 * transposeChord("C/E", 3, { flats: true }); // "Eb/G"
 * estimateKey(["Am", "Dm", "E7"]);           // { tonic: 9, minor: true }
 */
export { chordTones, isChordToken, parseChord, slashBass, type Quality } from "./parse.js";
export {
  DIALECTS,
  harte,
  registerDialect,
  resolveDialect,
  unregisterDialect,
  type Dialect,
  type DialectOptions,
} from "./dialects.js";
export {
  chordFunction,
  estimateKey,
  KEY_PROFILES,
  keyEquals,
  keyFromHistogram,
  keyScores,
  makeKey,
  type ChordFunction,
  type Key,
  type KeyProfile,
  type KeyProfileName,
  type KeyProfileOptions,
} from "./keys.js";
export { NOTE_RULES_VERSION } from "./grammar.generated.js";
export { noteOverChord, type NoteClass } from "./overChord.js";
export { realise } from "./roman.js";
export {
  chordQuality,
  QUALITY_IDS,
  qualityInfo,
  type QualityId,
  type QualityInfo,
} from "./quality.js";
export {
  keyName,
  respell,
  transposeChord,
  transpositionTable,
  usesFlats,
  type TranspositionTable,
} from "./transpose.js";
