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

<img src="doc/images/1.JPG" width="400"> 
	

* Click «Select directory» to choose the directory which contains the input files for the algorithm. A file dialog will open and you can navigate through your drives to find desired folder. You can include subfolders by checking "Include Subfolders" box.

* After choosing the desired directory, .wav files that are going to be processed will appear in the text box  «Files to be processed» and button "Run" will be activated. In case you have selected wrong directory, you can change by clicking «Change directory». You can also choose the number of threads to be used for the execution.

* Before clicking "Run", you can check the box "Delete intermediate files" to delete features extracted during the analysis. However if you keep these intermediate files, you can repeat analysis without changing vad threshold (changing only probability threshold) much faster, since features of audio files would be already extracted. 

   <img src="doc/images/2.JPG" width="400">

- Click on "Advanced Parameters" to expand the tab for the configuration of the algorithm.

  <img src="doc/images/4.JPG" width="400">

  

* After clicking "Run", GUI will disappear and execution continues on command prompt.

	<img src="doc/images/gui-img-between.JPG" width="800">

* When execution finishes, GUI will appear again presenting the results. 

  <img src="doc/images/gui-img05.JPG" width="400">

  

* If you click "Save as .txt", "Save as .xlsx", current showing results will be saved in the corresponding filetype and a message with the directory and the filename of the saved file will pop up.

   <img src="doc/images/gui-img-res-save.JPG" width="400">

* An example of an excel file exported through the tool:

  <img src="doc/images/gui-img-res-save-xl.JPG" width="1000">

  

* In case the following screen appeared after execution of the tool, no chainsaw segments were detected through the analysis.

	<img src="doc/images/5.JPG" width="400">



-----
## OUTPUT (what kind of files are created at the end of the analysis)
In both command line and GUI version of the tool, the output files are the same.
Throughout analysis, two folders are created inside the primary folder; 1) A "features" folder, which consists of the acoustic features that are necessary
for classification. 2) An "extracted_segments" folder, which consists of the acoustic segments that are classified as chainsaw by the algorithm. The naming convention reflects the temporal location of each segment and the corresponding `chainsaw` class probability

In the case of the GUI version a txt file is created, containing the begin/end date and time of the analysis and the settings/parameters chosen for the current analysis. Also, depending on user choices in the last step, extra output files can be created (e.g. one .xlsx or one (raven compatible) .txt file presenting the results).

--------

## License
MIT 

Copyright (c) 2021 **Nikolaos Stefanakis, Konstantinos Psaroulakis, Nikonas Simou, Christos Astaras**


-----

## How to reference
If you find any of this library useful for your research please cite as:

N. Stefanakis, K. Psaroulakis, N. Simou and C. Astaras, "An open-access system for long-range chainsaw sound detection", in Proceedings of EUSIPCO (2022).

-----

## Disclaimer

Neither the name of FORTH-ICS, Department of Music Technology and Acoustics, Hellenic Mediterranean University, Forest Research Institute, Hellenic Agricultural Organization ”Demeter”, nor the names of its contributors may be used to endorse or promote products derived from this software without specific prior written permission.
