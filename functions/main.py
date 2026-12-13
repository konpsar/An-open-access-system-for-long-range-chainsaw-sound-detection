"""Run one desktop analysis in an isolated Python process."""
import hashlib
import json
import multiprocessing
import sys
import tempfile
from datetime import datetime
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


def run(job):
    started = datetime.now()
    report = Path(job["output"]) / f"analysis_info_{started:%Y%m%d_%H%M%S}.txt"
    settings = (
        "Analysis info\n---------------\n"
        f"Started: {started:%Y-%m-%d %H:%M:%S}\n"
        f"Directory Analyzed: {job['folder']}\n"
        f"Subfolders: {'Included' if job['recursive'] else 'Not Included'}\n"
        f"Recordings: {len(job['files'])}\n"
        f"Model used: {Path(job['model']).name}\n"
        f"VAD threshold: {job['vad']}\n"
        f"Probability threshold: {job['probability']}\n"
        f"CPU workers: {job['workers']}\n"
        f"Delete intermediate files: {not job['cache']}\n"
    )
    report.write_text(settings + "(Analysis not finished)\n", encoding="utf-8")
    status = "Failed"
    try:
        with tempfile.TemporaryDirectory() as temp:
            analyze(job, Path(job["cache"] or temp))
        status = "Completed"
    finally:
        report.write_text(settings + f"Finished: {datetime.now():%Y-%m-%d %H:%M:%S}\n"
                          f"Status: {status}\n", encoding="utf-8")


if __name__ == "__main__":
    run(json.loads(sys.stdin.buffer.readline()))
