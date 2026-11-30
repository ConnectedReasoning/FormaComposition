# Forma piece JSON: field cheat sheet (alphabetical)

Source: schemas.py, harmony.py, rhythm.py, percussion.py from your d4d23526 zip. Enums were read from the live code, and ranges were spot-checked by validating test pieces.

Notation: `a | b` = pick one. `= x` = default. `*` = required. `int 1–127` = type and range. `[x]` = list. Unknown keys: at section level they only warn, at piece level they pass silently, and inside `voices[]`, `harmony_rhythm`, `drums` and `rhythm_pattern` they are errors. Fields are alphabetical within each table.

---

## 1. Piece (top level)

| Field | Options / type |
|---|---|
| `form` * | `[ "section_name" \| {exact_repeat, section} ]`, every name must exist in `sections`. Repeats allowed. |
| `form_type` | `"song"` (only value) |
| `key` * | `C C# D D# E F F# G G# A A# B Db Eb Gb Ab Bb` |
| `melody_engine` | `v1 \| v2` = v1 |
| `mode` * | `ionian dorian phrygian lydian mixolydian aeolian locrian harmonic_minor melodic_minor pentatonic_major pentatonic_minor blues whole_tone diminished augmented_hexatonic pelog arabic hirajoshi insen` |
| `motif` | Motif (single) |
| `motifs` | `[Motif]`, non-empty, wins over `motif`. First = primary. |
| `name` | str |
| `phrase_chords` | int 1–8 = 2 |
| `phrase_form` | str `^[a-z]{1,8}$` (e.g. `aaba`), v2 only, off if unset |
| `phrase_restate` | `exact \| sequence \| invert` = exact |
| `sections` * | `{ name: Section }` |
| `seed` | int = 42 |
| `tempo` | int 20–300, or `{max: int 20–300, min: int 20–300}` (min ≤ max; range → midpoint). Unset → 120. |
| `title` | str |
| `transform_sequence` | `[Transform]`, wraps if shorter than form |

**form entry:** `exact_repeat` bool = false · `section` str *

---

## 2. Section

| Field | Options / type |
|---|---|
| `arc` | `swell \| fade \| build \| plateau \| decay \| fade_in \| fade_out \| breath \| none` = swell |
| `bars` | float. Default 8 if no `chord_bars`. If the chord cell is shorter, it tiles (must divide evenly). Otherwise the chord total wins. |
| `bass_complement` | `thin` |
| `bass_motif` | motif name (str) or Motif dict (`bass_style: motif`) |
| `bass_offset` | float 0 to <4 (`pulse` only) |
| `bass_register` | `{max: int 0–127, min: int 0–127}`, max > min (unset = seed-derived) |
| `bass_rest_probability` | float 0–1 = 0 (ignored on `walking`, `melodic`) |
| `bass_style` | `root_fifth \| walking \| pedal \| root_only \| melodic \| steady \| pulse \| motif` = root_fifth |
| `bass_subdivision` | float >0 to 4 (`pulse` only) |
| `bass_velocity` | int 1–127 (default 70) |
| `beats_per_bar` | int 1–16 = 4 |
| `density` | `low \| sparse \| medium \| full` = medium |
| `drums` | `"pattern"` string or Drums object (section 6) |
| `fugal_techniques` | `{canon_interval: float beats, canonic_imitation: bool, motif_transform: Transform, stretto_compression: float, subject_fragmentation: int}` (needs `develop`) |
| `groove` | `straight push backbeat syncopated halftime shuffle broken clave waltz offbeat driving` |
| `harmony` ⟷ `progression` * | **Pick one, never both.** `harmony: [{bars: float >0, chord: str}]` (`bars` on all entries or none). `progression: [str]` + optional `chord_bars: [float]` (same length). |
| `harmony_register` | `{max: int 0–127, min: int 0–127}`, max > min (unset = seed-derived) |
| `harmony_rest_probability` | float 0–1 = 0 (no-op on `sustain`) |
| `harmony_rhythm` | object (below). A bare string is an error. |
| `harmony_velocity` | int 1–127 (default 65) |
| `key` | same list as piece key |
| `melodic_arc` | `{apex_degree: int (1-indexed) \| null, apex_position: float 0–1 = 0.7, resolve_every_cycle: bool = false}` |
| `melodic_variation` | `isorhythmic` |
| `melody` | `lyrical \| generative \| sparse \| develop` = generative (string only; use `voices[0]` for anything more) |
| `melody_register` | `{max: int 0–127, min: int 0–127}`, max > min (unset = seed-derived) |
| `mode` | `ionian dorian phrygian lydian mixolydian aeolian locrian` (the 7 church modes only; narrower than piece-level) |
| `name` | str |
| `note_length_range` | `{max: float ≥ min, min: float >0, quantum: float >0 = 0.25}` |
| `notes` | str |
| `rest_probability` | float 0–1 = 0 (melody) |
| `rhythm` * | `motif \| pattern \| free` (`pattern` needs `rhythm_pattern`; `motif` needs a motif with `rhythm`) |
| `rhythm_pattern` | object (below) |
| `swing` | float 0–1 = 0 |
| `voices` | `[Voice]`, max 5 (1 lead + 4 peers) |
| `voicing` | `closed \| open \| drop2` (unset = seed-derived) |

**Retired (hard error):** `counterpoint`, `motif`, `motifs`, `percussion`, `second_melody`. Use `voices[]` / piece-level `motifs`.

### harmony_rhythm
| Field | Options / type |
|---|---|
| `density` | `low \| sparse \| medium \| full` |
| `groove` | groove list above (inert with `motif`) |
| `motif` | name or Motif dict |
| `rhythm` | `sustain \| free \| motif` |
| `swing` | float 0–1 = 0 |

### rhythm_pattern
| Field | Options / type |
|---|---|
| `durations` * | `[float]` (same length as onsets) |
| `length_beats` | float >0 = 8 |
| `onsets` * | `[float]` |
| `velocities` | `[float 0–1]` (same length as onsets) |

---

## 3. Voice (`voices[]`, `voices[0]` = lead)

| Field | Options / type |
|---|---|
| `answer_interval` | int semitones (only with `answer`; default +7) |
| `behavior` | `lyrical \| generative \| sparse \| develop` = lyrical |
| `canon_offset` | float ≥0 beats (ignored on lead, warns) |
| `dissonance` | `none \| passing \| neighbor \| free` = passing |
| `entry_role` | `subject \| answer` (needs `motif`; excludes `species`) |
| `groove` | groove list |
| `leap_probability` | float 0–1 = 0 (`lyrical` only) |
| `melody_engine` | `v1 \| v2` |
| `motif` | name or Motif dict |
| `note_length_range` | same as section |
| `phrase_chords` | int 1–8 |
| `phrase_form` | str `^[a-z]{1,8}$` |
| `phrase_restate` | `exact \| sequence \| invert` |
| `register` | `soprano alto tenor baritone bass` (legacy: `high mid low_mid low`) = mid. `above`/`below` removed. |
| `rest_probability` | float 0–1 |
| `rhythm_density` | `sparse \| medium \| full` = medium (free species only) |
| `rhythm_pattern` | same as section |
| `species` | `first \| free` (others fail) |
| `velocity` | int 1–127 = 64 |

**Register bounds (MIDI):** soprano 63–81 · alto 58–76 · tenor 51–69 · baritone 46–64 · bass 39–57 · high 67–85 · mid 60–78 · low_mid 48–66 · low 36–54

---

## 4. Motif

| Field | Options / type |
|---|---|
| `events` | `[{beats: float, rest: bool, step: int = 0, velocity: float 0–1}]`. Replaces `intervals/rhythm/rests/velocities` (not both). `beats` and `velocity` on all events or none. |
| `intervals` * | `[int]`, ≥1 item. Diatonic steps between successive notes, not semitones. The first is counted from the tonic. |
| `melodic_scale` | `ionian dorian phrygian lydian mixolydian aeolian locrian pentatonic_major pentatonic_minor blues` |
| `name` | str (used for references) |
| `rests` | `[bool]`, same length as `rhythm` |
| `rhythm` | `[float]` beats. Total must be a whole multiple of `beats_per_bar` (error when used). |
| `transform_pool` | `[Transform]` (develop only) |
| `velocities` | `[float 0–1]`, same length as `rhythm` |

**Transform:** `augmentation compress diminution expand inversion original retrograde retrograde_inversion sequence shuffle transpose_down transpose_up`

---

## 5. Chord symbols (in `harmony[].chord` / `progression[]`)

`[b|#]` + Roman `I–VII` (case sets the default quality) + optional quality + optional `(tensions)`

| Part | Options |
|---|---|
| Alteration | `b` flat, `#` sharp (prefix) |
| Roman | `I II III IV V VI VII` / `i ii iii iv v vi vii` |
| Quality | `maj min dim aug maj7 m7 7 dim7 m9 maj9 9 m11 11 5` |
| Tensions | `(9)`, `(9,13)`, `(#9,b13)`, `(add13)`; degrees `9 11 13`, prefix `add \| b \| #`; the same degree can't carry two accidentals |
| No quality | derived from the mode and `density` (sparse → triad, medium → +7th, full → 9th) |

No commas outside parentheses. Keep to degrees that exist in the mode (I–VI for pelog, I–V for pentatonics, or numerals alias).

---

## 6. Drums

| Field | Options / type |
|---|---|
| `accelerando` | object below |
| `density` | `low \| sparse \| medium \| full` (inherits section) |
| `fills` | object below |
| `groove` | groove list (inherits) |
| `pattern` | `four_on_floor \| backbeat \| halftime \| minimal \| sideclick` = four_on_floor |
| `swing` | float (inherits; no range check) |
| `trap_hats` | object below |

Drum instruments: `hi_hat kick ride sidestick snare tom_hi tom_lo tom_mid`

**accelerando:** `bars` int ≥1 = 4 · `curve` `exponential|linear` = exponential · `instrument` = snare · `phrase_bars` int ≥1 = 8 · `placement` `phrase_end|section_end` = section_end · `probability` 0–1 = 1.0 · `subdivision_end` float >0–1 = 0.0625 · `subdivision_start` float >0–1 = 0.25 · `velocity_end` 0–1 = 1.0 · `velocity_start` 0–1 = 0.5

**fills:** `bars` int ≥1 = 1 · `instrument` = hi_hat · `phrase_bars` int ≥1 = 8 · `placement` `phrase_end|section_end` = phrase_end · `probability` 0–1 = 1.0 · `subdivision` float >0–1 = 0.25 · `velocity_end` 0–1 = 1.0 · `velocity_start` 0–1 = 0.5

**trap_hats:** `accent_probability` 0–1 = 0.3 · `accent_velocity` 0–1 = 1.0 · `base_subdivision` float >0–1 = 0.25 · `burst_probability` 0–1 = 0.15 · `burst_span_beats` float >0–4 = 0.5 · `burst_subdivision` `0.125|0.0833` = 0.125 · `ghost_velocity` 0–1 = 0.35 · `instrument` `hi_hat` only · `open_hat_probability` 0–1 = 0.15
