"""
vad.py — Aiwansoba Eric (speech recognition, part 1 of 2).

Cut audio at natural pauses with Silero VAD, then merge the speech pieces into
chunks of roughly 5-20 s and split anything too long for the ASR model.

get_chunks() returns a list of {"start": float, "end": float} in seconds that
asr.py feeds to the model one at a time.
"""

from .config import (
    SAMPLE_RATE,
    VAD_HARD_MAX_S,
    VAD_MERGE_GAP_S,
    VAD_MIN_CHUNK_S,
    VAD_PAD_S,
    VAD_TARGET_CHUNK_S,
)

# Silero model is loaded once and reused (loading it is slow).
_vad_model = None


def _load_vad():
    global _vad_model
    if _vad_model is None:
        from silero_vad import load_silero_vad
        _vad_model = load_silero_vad()
    return _vad_model


def get_speech_regions(wav_path):
    """Return raw Silero speech regions as [{"start", "end"}] in seconds."""
    from silero_vad import get_speech_timestamps, read_audio

    vad = _load_vad()
    wav = read_audio(str(wav_path), sampling_rate=SAMPLE_RATE)
    regions = get_speech_timestamps(
        wav,
        vad,
        sampling_rate=SAMPLE_RATE,
        return_seconds=True,
    )
    # Normalise the key names (Silero returns {"start", "end"}).
    return [{"start": float(r["start"]), "end": float(r["end"])} for r in regions]


def _merge_and_split(regions,
                     merge_gap=VAD_MERGE_GAP_S,
                     min_len=VAD_MIN_CHUNK_S,
                     target_len=VAD_TARGET_CHUNK_S,
                     hard_max=VAD_HARD_MAX_S):
    """Turn fine-grained speech regions into model-sized chunks.

    1. Merge neighbouring regions when the silent gap between them is small and
       the combined length stays under `target_len`.
    2. Keep growing a chunk until it reaches at least `min_len`.
    3. Split any chunk longer than `hard_max` into even sub-chunks on the gap
       nearest each cut (falling back to a hard time cut when a region itself
       is longer than hard_max).
    """
    if not regions:
        return []

    # --- 1 & 2: greedy merge --------------------------------------------
    merged = []
    cur = dict(regions[0])
    for nxt in regions[1:]:
        gap = nxt["start"] - cur["end"]
        combined = nxt["end"] - cur["start"]
        below_min = (cur["end"] - cur["start"]) < min_len
        if (gap <= merge_gap and combined <= target_len) or below_min:
            if combined <= hard_max:
                cur["end"] = nxt["end"]
                continue
        merged.append(cur)
        cur = dict(nxt)
    merged.append(cur)

    # --- 3: hard split anything over the ceiling ------------------------
    chunks = []
    for c in merged:
        length = c["end"] - c["start"]
        if length <= hard_max:
            chunks.append(c)
            continue
        n = int(length // hard_max) + 1
        step = length / n
        for i in range(n):
            s = c["start"] + i * step
            e = c["start"] + (i + 1) * step if i < n - 1 else c["end"]
            chunks.append({"start": s, "end": e})
    return chunks


def get_chunks(wav_path):
    """Full pipeline: wav path -> list of {"start", "end"} chunks in seconds.

    Light padding is added around each chunk so the first/last word is not
    clipped, while staying under the model's hard maximum.
    """
    regions = get_speech_regions(wav_path)
    chunks = _merge_and_split(regions)

    padded = []
    for c in chunks:
        s = max(0.0, c["start"] - VAD_PAD_S)
        e = c["end"] + VAD_PAD_S
        if (e - s) > VAD_HARD_MAX_S:          # padding must not break the limit
            e = s + VAD_HARD_MAX_S
        padded.append({"start": round(s, 3), "end": round(e, 3)})
    return padded


if __name__ == "__main__":
    import sys

    if len(sys.argv) < 2:
        print("usage: python vad.py <wav_path>")
        raise SystemExit(1)

    for i, ch in enumerate(get_chunks(sys.argv[1]), start=1):
        print(f"{i:>3}  {ch['start']:7.2f} -> {ch['end']:7.2f}  "
              f"({ch['end'] - ch['start']:5.2f}s)")
