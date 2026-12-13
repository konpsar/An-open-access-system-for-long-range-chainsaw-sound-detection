"""Run one desktop analysis in an isolated Python process."""
import hashlib
import json
import multiprocessing
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

from classify_features_new import classify_features
from extract_pcen_feature import extract_pcen_feature


def analyze(job, cache):
    output = Path(job["output"])
    files = [Path(name) for name in job["files"]]
    metadata = []
    for path in files:
        info = sf.info(path)
        if info.samplerate != 8000 or info.channels != 1 or not info.frames:
            raise ValueError(f"{path.name} requires nonempty mono audio at 8 kHz.")
        metadata.append((str(path), path.stat().st_mtime_ns, path.stat().st_size))
    # Cached objects include the cumulative offset of preceding recordings.
    key = hashlib.sha256(json.dumps([metadata, job["vad"]]).encode()).hexdigest()
    work = cache / key
    (work / "features").mkdir(parents=True, exist_ok=True)
    (output / "extracted_segments").mkdir()
    durations = []
    for index, path in enumerate(files):
        print(f"@progress {index} {len(files)} {path.name}")
        duration = sf.info(path).duration
        durations.append(duration)
        borders = np.append(np.arange(0, duration, 400)[:-1], duration)
        if len(borders) == 1:
            borders = np.array([0, duration])
        tasks = [(str(path), str(work), durations, borders, i, job["vad"])
                 for i in range(len(borders) - 1)]
        if len(tasks) == 1 or job["workers"] == 1:
            for task in tasks:
                extract_pcen_feature(*task)
        else:
            with multiprocessing.Pool(min(job["workers"], len(tasks))) as pool:
                pool.starmap(extract_pcen_feature, tasks)
    print(f"@progress {len(files)} {len(files)} Classifying audio")
    clips = classify_features(str(output), job["model"], 2, job["probability"],
                              feature_dir=str(work / "features"))
    (output / "clips.json").write_text(json.dumps(clips), encoding="utf-8")


if __name__ == "__main__":
    job = json.loads(sys.stdin.buffer.readline())
    with tempfile.TemporaryDirectory() as temp:
        analyze(job, Path(job["cache"] or temp))
