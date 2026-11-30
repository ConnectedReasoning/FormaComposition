#!/usr/bin/env python3
"""
midi_to_motif.py - turn a short MIDI clip into a Forma motif block.

Usage:
    python midi_to_motif.py clip.mid --key A --mode ionian --name M_hook
    python midi_to_motif.py take.mid --key B --mode mixolydian --name M_x --start-bar 3 --end-bar 4

Needs: pip install mido

What it does
  * Reads the notes of one track (default: first track that has notes).
  * Optionally clips to bars --start-bar .. --end-bar (1-based, inclusive).
  * Snaps onsets to a grid (default 1/16 note = 0.25 beat).
  * Keeps one note per onset (the highest; use --lowest for the lowest).
  * Converts each pitch to a diatonic scale step in --key/--mode, then writes
    the step differences as "intervals" (first interval is always 0).
  * "rhythm" is the time to the NEXT onset, so a rest between notes is folded
    into the earlier note's value (Forma motifs have no rests).
  * The LAST note keeps its real (quantized) length. If that leaves the total
    short of a whole number of bars, the script warns and also prints a
    matching "rhythm_pattern" block that keeps the trailing rest. Pass
    --pad-last to stretch the last note to the bar line instead.
  * "velocities" are scaled so the loudest note is 1.0.

What it cannot carry
  * The starting pitch. Forma picks it from the chord and register; only the
    contour and rhythm travel.
  * Leading rests (the clip is measured from the first note).
  * Notes outside the scale are snapped to the nearest scale tone (reported).
"""
import argparse
import math
import sys

try:
    import mido
except ImportError:
    sys.exit("This script needs mido:  pip install mido")

MODES = {
    "ionian":     [0, 2, 4, 5, 7, 9, 11],
    "dorian":     [0, 2, 3, 5, 7, 9, 10],
    "phrygian":   [0, 1, 3, 5, 7, 8, 10],
    "lydian":     [0, 2, 4, 6, 7, 9, 11],
    "mixolydian": [0, 2, 4, 5, 7, 9, 10],
    "aeolian":    [0, 2, 3, 5, 7, 8, 10],
    "locrian":    [0, 1, 3, 5, 6, 8, 10],
}
NOTE_PC = {"C": 0, "C#": 1, "Db": 1, "D": 2, "D#": 3, "Eb": 3, "E": 4, "F": 5, "F#": 6,
           "Gb": 6, "G": 7, "G#": 8, "Ab": 8, "A": 9, "A#": 10, "Bb": 10, "B": 11}
NAMES = ["C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B"]


def read_notes(path, track_index):
    """Return (notes, ticks_per_beat). notes = [(start_beat, end_beat, pitch, velocity)]."""
    mid = mido.MidiFile(path)
    tpb = mid.ticks_per_beat
    candidates = []
    for ti, tr in enumerate(mid.tracks):
        t = 0
        open_notes = {}
        notes = []
        for msg in tr:
            t += msg.time
            if msg.type == "note_on" and msg.velocity > 0:
                open_notes.setdefault((msg.channel, msg.note), []).append((t, msg.velocity))
            elif msg.type == "note_off" or (msg.type == "note_on" and msg.velocity == 0):
                stack = open_notes.get((msg.channel, msg.note))
                if stack:
                    st, vel = stack.pop(0)
                    notes.append((st / tpb, t / tpb, msg.note, vel))
        if notes:
            candidates.append((ti, sorted(notes)))
    if not candidates:
        sys.exit("No notes found in that MIDI file.")
    if track_index is None:
        return candidates[0][1], tpb
    for ti, notes in candidates:
        if ti == track_index:
            return notes, tpb
    sys.exit(f"Track {track_index} has no notes. Tracks with notes: {[c[0] for c in candidates]}")


def to_step(pitch, tonic_pc, scale):
    """Diatonic step index for a MIDI pitch, plus a flag if it had to be snapped."""
    rel = pitch - tonic_pc
    octave = math.floor(rel / 12)
    pc = rel - octave * 12
    if pc in scale:
        return octave * 7 + scale.index(pc), False
    best = min(range(7), key=lambda i: (abs(scale[i] - pc), scale[i]))
    return octave * 7 + best, True


def fmt_num(x):
    if abs(x - round(x)) < 1e-9:
        return str(int(round(x)))
    return f"{x:.2f}".rstrip("0").rstrip(".")


def aligned_block(name, intervals, rhythm, vels, pool):
    rows = [[str(i) for i in intervals], [fmt_num(r) for r in rhythm], [f"{v:.2f}" for v in vels]]
    n = len(intervals)
    widths = [max(len(r[c]) for r in rows) + 1 for c in range(n)]  # +1 for the comma

    def line(cells):
        parts = [(cells[c] + ("," if c < n - 1 else "")).ljust(widths[c]) for c in range(n)]
        return "[ " + " ".join(parts).rstrip() + " ]"

    pool_txt = ", ".join(f'"{p}"' for p in pool)
    return (f'{{ "name": "{name}",\n'
            f'  "intervals":  {line(rows[0])},\n'
            f'  "rhythm":     {line(rows[1])},\n'
            f'  "velocities": {line(rows[2])},\n'
            f'  "transform_pool": [ {pool_txt} ] }}')


def main():
    ap = argparse.ArgumentParser(description="Convert a MIDI clip to a Forma motif block.")
    ap.add_argument("midi")
    ap.add_argument("--key", required=True, help="tonic of the section the motif is for, e.g. A, F#, Bb")
    ap.add_argument("--mode", default="ionian", choices=sorted(MODES))
    ap.add_argument("--name", default="M_new")
    ap.add_argument("--track", type=int, default=None, help="MIDI track number (default: first with notes)")
    ap.add_argument("--start-bar", type=int, default=None, help="first bar to keep (1-based)")
    ap.add_argument("--end-bar", type=int, default=None, help="last bar to keep (1-based, inclusive)")
    ap.add_argument("--beats-per-bar", type=float, default=4.0)
    ap.add_argument("--grid", type=float, default=0.25, help="quantize grid in beats (default 0.25)")
    ap.add_argument("--lowest", action="store_true", help="when notes overlap at one onset keep the lowest, not the highest")
    ap.add_argument("--pool", default="original,original,sequence", help="comma list for transform_pool")
    ap.add_argument("--pad-last", action="store_true",
                    help="stretch the last note to the end of its bar so the motif is a whole number of bars")
    ap.add_argument("--pattern", action="store_true",
                    help="always print the companion rhythm_pattern block (default: only when a trailing rest is left)")
    args = ap.parse_args()

    if args.key not in NOTE_PC:
        sys.exit(f"Unknown key {args.key!r}. Use e.g. C, C#, Db, F#, Bb.")
    tonic = NOTE_PC[args.key]
    scale = MODES[args.mode]
    bpb = args.beats_per_bar
    g = args.grid

    notes, _ = read_notes(args.midi, args.track)
    warnings = []

    lo = (args.start_bar - 1) * bpb if args.start_bar else None
    hi = args.end_bar * bpb if args.end_bar else None
    if lo is not None:
        notes = [n for n in notes if n[0] >= lo - 1e-6]
    if hi is not None:
        notes = [n for n in notes if n[0] < hi - 1e-6]
    if not notes:
        sys.exit("No notes left after clipping to those bars.")

    # quantize onsets and keep one note per onset
    by_onset = {}
    for st, en, p, v in notes:
        q = round(st / g) * g
        by_onset.setdefault(q, []).append((st, en, p, v))
    onsets = sorted(by_onset)
    mono = []
    for q in onsets:
        group = by_onset[q]
        if len(group) > 1:
            warnings.append(f"{len(group)} notes at beat {fmt_num(q)}: kept the {'lowest' if args.lowest else 'highest'}")
        pick = (min if args.lowest else max)(group, key=lambda n: n[2])
        mono.append((q, pick[1], pick[2], pick[3]))

    t0 = mono[0][0]
    base = lo if lo is not None else t0
    if t0 - base > 1e-6:
        warnings.append(f"clip starts with {fmt_num(t0 - base)} beat(s) of rest; motifs cannot start with a rest, so it is measured from the first note")

    # steps
    steps, snapped = [], []
    for q, en, p, v in mono:
        s, was_snapped = to_step(p, tonic, scale)
        steps.append(s)
        if was_snapped:
            snapped.append(f"{NAMES[p % 12]}{p // 12 - 1} (beat {fmt_num(q - t0)})")
    if snapped:
        warnings.append("not in " + f"{args.key} {args.mode}, snapped to nearest scale tone: " + ", ".join(snapped))
    intervals = [0] + [steps[i] - steps[i - 1] for i in range(1, len(steps))]

    # rhythm = time to next onset; the last note keeps its played length
    # (or runs to the bar line with --pad-last)
    rhythm = []
    for i in range(len(mono)):
        if i + 1 < len(mono):
            ioi = mono[i + 1][0] - mono[i][0]
            gap = ioi - (mono[i][1] - mono[i][0])
            if gap > g + 1e-6:
                warnings.append(f"rest of {fmt_num(gap)} beat(s) after note {i + 1} folded into that note's length")
            rhythm.append(ioi)
        else:
            last_on = mono[i][0] - t0
            played = max(round((mono[i][1] - mono[i][0]) / g) * g, g)
            if args.pad_last:
                end = last_on + played
                if hi is not None:
                    end = max(end, hi - t0)
                bar_end = math.ceil(end / bpb - 1e-9) * bpb
                rhythm.append(bar_end - last_on)
            else:
                rhythm.append(played)
    total = sum(rhythm)
    pat_len = math.ceil(total / bpb - 1e-9) * bpb
    trailing_rest = pat_len - total
    has_trailing_rest = trailing_rest > 1e-6
    if has_trailing_rest:
        warnings.append(
            f"motif totals {fmt_num(total)} beats, {fmt_num(trailing_rest)} beat(s) short of a whole bar (a trailing rest). "
            "The authoring guide says Forma may reject a motif that is not a whole number of bars: "
            "rerun with --pad-last to stretch the last note, or use the rhythm_pattern block above, which keeps the rest.")

    # companion rhythm_pattern: real onsets and note lengths, rests kept
    pat_on, pat_du = [], []
    for i, (q, en, p, v) in enumerate(mono):
        d = max(round((en - q) / g) * g, g)
        if i + 1 < len(mono):
            d = min(d, mono[i + 1][0] - q)
        pat_on.append(q - t0)
        pat_du.append(d)

    peak = max(v for _, _, _, v in mono)
    vels = [round(v / peak, 2) for _, _, _, v in mono]

    pool = [p.strip() for p in args.pool.split(",") if p.strip()]
    print(aligned_block(args.name, intervals, rhythm, vels, pool))
    print()
    first_deg = steps[0] % 7 + 1
    print(f"# {len(intervals)} notes, {fmt_num(total)} beats = {fmt_num(total / bpb)} bar(s), "
          f"range {max(steps) - min(steps)} scale steps, starts on scale degree {first_deg} of {args.key} {args.mode}")
    print("# Paste into the piece-level \"motifs\" list. Forma chooses the start pitch from the chord; only contour and rhythm travel.")
    if has_trailing_rest or args.pattern:
        print()
        print("# Companion rhythm_pattern (real note lengths, rests kept). Use with \"rhythm\": \"pattern\" in the section:")
        print('"rhythm_pattern": {')
        print(f'  "onsets":     [ {", ".join(fmt_num(x) for x in pat_on)} ],')
        print(f'  "durations":  [ {", ".join(fmt_num(x) for x in pat_du)} ],')
        print(f'  "velocities": [ {", ".join(f"{v:.2f}" for v in vels)} ],')
        print(f'  "length_beats": {fmt_num(pat_len)}')
        print("}")
        print()
    for w in warnings:
        print("# WARNING:", w)


if __name__ == "__main__":
    main()
