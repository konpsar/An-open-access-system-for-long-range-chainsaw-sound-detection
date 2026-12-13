# An open access system for long-range chainsaw sound detection
 **Nikolaos Stefanakis¹², Konstantinos Psaroulakis¹, Nikonas Simou¹, Christos Astaras³**
> **¹** FORTH-ICS, Heraklion, Crete, Greece, GR-70013
>
> **²** Hellenic Mediterranean University, Department of Music Technology and Acoustics, Rethymno, Greece, GR-74100
> 
> **³** Forest Research Institute, Hellenic Agricultural Organization ”Demeter”, 57006 Vasilika, Thessaloniki
-----
## Set up with uv

Install [uv](https://docs.astral.sh/uv/getting-started/installation/), then open a terminal in the repository root (the directory containing `pyproject.toml` and `models/`). Run all commands from there so the detector can find its model and GUI resources.

```sh
uv sync --locked
uv run --locked python detect_chainsaw.py --help
```

uv downloads Python 3.11 if needed and installs the locked dependencies in `.venv`. You can run both interfaces without activating the environment. The project uses TensorFlow 2.15 with Keras 2 for the bundled HDF5 model.

After pulling changes, repeat `uv sync --locked`. To change dependencies, use `uv add` or `uv remove` and commit both `pyproject.toml` and `uv.lock`. The two `tested_environment_*.txt` files document historical installations.

## Analyze recordings

Use a writable directory containing 8 kHz WAV files. The first run may take longer while the audio libraries compile and cache functions.

### Command line

Replace the example directory with your recordings folder. The CLI reads `.wav` files directly inside that folder.

```sh
uv run --locked python detect_chainsaw.py "D:/test_samples"
uv run --locked python detect_chainsaw.py "D:/test_samples" -u 4 -t 0.08 -p 0.5
```

| Option | Default | Meaning |
| --- | --- | --- |
| `-u` | 6 | Requested number of worker processes |
| `-t` | 0.078 | Activity detection threshold. Higher values reduce sensitivity. |
| `-p` | 0.75 | Minimum classifier probability for a detection |

### Graphical interface

```sh
uv run --locked python detect_chainsaw_gui.py
```

![Desktop analysis settings](doc/images/desktop.png)

1. Drop a folder onto **Recordings** or click to browse. The desktop app expects nonempty, mono 8 kHz files with a lowercase `.wav` extension. Enable **Include subfolders** to scan nested folders. Recording names must be unique within the batch.
2. Select the model and expand **Advanced settings** if needed. The GUI starts with the legacy defaults of 0.080 for VAD and 0.40 for probability. It remembers your thresholds, worker count and theme. CPU workers process segments of long recordings.
3. Click **Start analysis**. The log shows extraction and classification progress. Wait for the analysis to finish before closing the window.
4. Sort or filter detections by recording name. Select a row to inspect the first 30 seconds in the waveform and spectrogram. **Play clip** plays the full segment. **Export Excel** saves all detections.

### Output files

The desktop app creates a timestamped folder under `Chainsaw results/` in the input directory. Each run includes an `analysis_info_*.txt` report with start and finish times, settings and completion status. **Open folder** shows that run's extracted WAV clips, a clip index (`clips.json`) and, when there are detections, a Raven-compatible `results_chainsaw.txt`. The app skips its output folders during recursive scans.

**Delete intermediate files** is enabled by default to save disk space. The desktop app removes temporary features after each run and keeps the reports and audio clips. Uncheck it to store and reuse features in the application cache. Enabling it again leaves earlier cache entries untouched. The CLI continues to use `features/` and `extracted_segments/` directly in the recordings folder.

## License
MIT 

Copyright (c) 2021 **Nikolaos Stefanakis, Konstantinos Psaroulakis, Nikonas Simou, Christos Astaras**


-----

## How to reference
If you found this tool useful in your research, please cite the following paper.

N. Stefanakis, K. Psaroulakis, N. Simou and C. Astaras, "An open-access system for long-range chainsaw sound detection", in Proceedings of EUSIPCO (2022).

-----

## Disclaimer

Neither the name of FORTH-ICS, Department of Music Technology and Acoustics, Hellenic Mediterranean University, Forest Research Institute, Hellenic Agricultural Organization ”Demeter”, nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.
