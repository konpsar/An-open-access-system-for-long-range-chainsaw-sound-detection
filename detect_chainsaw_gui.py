"""Desktop entry point for the FORTH-ICS chainsaw detector."""
import json
import os
import sys
from datetime import datetime
from pathlib import Path

from PySide6.QtCore import QProcess, QSettings, QStandardPaths, Qt
from PySide6.QtWidgets import (QApplication, QCheckBox, QComboBox, QDoubleSpinBox,
                               QFileDialog, QFormLayout, QHBoxLayout, QListWidget,
                               QMainWindow, QMessageBox, QPlainTextEdit, QProgressBar,
                               QSpinBox, QStackedWidget, QVBoxLayout, QWidget)

from desktop.review import Review
from desktop.style import Banner, button, card, label, stepper, stylesheet

ROOT = Path(__file__).resolve().parent
CITATION = (
    'N. Stefanakis, K. Psaroulakis, N. Simou and C. Astaras, '
    '"An open-access system for long-range chainsaw sound detection", '
    'in Proceedings of EUSIPCO (2022).'
)


class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Chainsaw Detector · FORTH-ICS")
        self.resize(990, 740)
        self.settings = QSettings("FORTH-ICS", "Chainsaw Detector")
        self.folder = None
        self.files = []
        self.process = QProcess(self)
        self.process.setProcessChannelMode(QProcess.MergedChannels)
        self.process.readyReadStandardOutput.connect(self.read_log)
        self.process.finished.connect(self.finished)
        self.process.errorOccurred.connect(self.process_error)
        root = QWidget()
        self.setCentralWidget(root)
        layout = QVBoxLayout(root)
        layout.setContentsMargins(26, 22, 26, 18)
        layout.setSpacing(18)
        layout.addWidget(Banner())
        self.stack = QStackedWidget()
        layout.addWidget(self.stack, 1)
        self.setup = QWidget()
        self.stack.addWidget(self.setup)
        columns = QHBoxLayout(self.setup)
        columns.setContentsMargins(0, 0, 0, 0)
        columns.setSpacing(16)
        source, left = card("Recordings")
        columns.addWidget(source, 5)
        left.addWidget(button("Drop a folder here  or  browse…", self.browse, "drop"))
        self.path = label("Choose a folder of mono .wav files at 8 kHz.", "muted")
        self.path.setWordWrap(True)
        left.addWidget(self.path)
        self.recursive = QCheckBox("Include subfolders")
        self.recursive.toggled.connect(self.scan)
        left.addWidget(self.recursive)
        self.listing = QListWidget()
        self.listing.setSelectionMode(QListWidget.NoSelection)
        left.addWidget(self.listing, 1)
        self.summary = label("No recordings selected", "muted")
        self.summary.setWordWrap(True)
        left.addWidget(self.summary)
        options, right = card("Analysis settings")
        columns.addWidget(options, 4)
        self.model = QComboBox()
        self.model.setSizeAdjustPolicy(QComboBox.AdjustToMinimumContentsLengthWithIcon)
        for file in sorted((ROOT / "models").glob("*.hdf5")):
            self.model.addItem(file.name, str(file))
            if file.name == "pcen_rnn4_cl2_RMED_allARUs_run0.hdf5":
                self.model.setCurrentIndex(self.model.count() - 1)
        right.addWidget(label("Detection model", "muted"))
        right.addWidget(self.model)
        self.advanced = button("▸   Advanced settings", self.expand)
        right.addWidget(self.advanced)
        self.fields = QWidget()
        form = QFormLayout(self.fields)
        form.setContentsMargins(0, 0, 0, 0)
        form.setVerticalSpacing(10)
        self.vad = QDoubleSpinBox(decimals=3, minimum=.078, maximum=.15, singleStep=.001)
        self.probability = QDoubleSpinBox(minimum=0, maximum=1, singleStep=.01)
        self.workers = QSpinBox(minimum=1, maximum=os.cpu_count() or 1)
        for name, field, default in [("VAD threshold", self.vad, .08),
                                     ("Probability", self.probability, .4),
                                     ("CPU workers", self.workers, 1)]:
            form.addRow(name, stepper(name, field))
            field.setValue(self.settings.value(name, default, type=type(default)))
            field.valueChanged.connect(lambda value, key=name: self.settings.setValue(key, value))
        self.delete_intermediate = QCheckBox("Delete intermediate files")
        self.delete_intermediate.setToolTip(
            "Remove temporary features after this run to save disk space. "
            "Uncheck to keep and reuse features in future analyses."
        )
        self.delete_intermediate.setChecked(True)
        form.addRow(self.delete_intermediate)
        self.fields.hide()
        right.addWidget(self.fields)
        right.addStretch()
        hint = label("Each run saves clips and results in a new folder under Chainsaw results.", "muted")
        hint.setWordWrap(True)
        right.addWidget(hint)
        self.start = button("Start analysis   →", self.run, "primary")
        self.start.setEnabled(False)
        right.addWidget(self.start)
        progress, pane = card("Analysis")
        self.stack.addWidget(progress)
        self.stage = label("Preparing recordings")
        pane.addWidget(self.stage)
        self.bar = QProgressBar(textVisible=False)
        pane.addWidget(self.bar)
        self.logs = QPlainTextEdit(readOnly=True, maximumBlockCount=500)
        pane.addWidget(self.logs)
        self.back = button("Back to setup", self.reset)
        pane.addWidget(self.back)
        self.review = Review(self.reset)
        self.stack.addWidget(self.review)
        footer = QHBoxLayout()
        layout.addLayout(footer)
        footer.addWidget(label("Signal Processing Laboratory   /   EUSIPCO 2022", "muted"))
        footer.addWidget(button("Cite this work", self.show_citation))
        footer.addStretch()
        self.theme = QCheckBox("Dark mode")
        self.theme.setChecked(self.settings.value("dark", False, type=bool))
        self.theme.toggled.connect(self.apply_theme)
        footer.addWidget(self.theme)
        self.apply_theme()
        self.setAcceptDrops(True)

    def show_citation(self):
        dialog = QMessageBox(self)
        dialog.setOption(QMessageBox.Option.DontUseNativeDialog, True)
        dialog.setWindowTitle("Cite this work")
        dialog.setText("If you found this tool useful in your research, please cite the following paper.")
        dialog.setInformativeText(CITATION)
        dialog.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        copy = dialog.addButton("Copy citation", QMessageBox.ActionRole)
        dialog.addButton(QMessageBox.Close)
        dialog.exec()
        if dialog.clickedButton() == copy:
            QApplication.clipboard().setText(CITATION)

    def apply_theme(self):
        dark = self.theme.isChecked()
        self.settings.setValue("dark", dark)
        self.setStyleSheet(stylesheet(dark))

    def expand(self):
        show = self.fields.isHidden()
        self.fields.setVisible(show)
        self.advanced.setText(("▾" if show else "▸") + "   Advanced settings")

    def browse(self):
        folder = QFileDialog.getExistingDirectory(self, "Recordings", str(self.folder or Path.home()))
        if folder:
            self.folder = Path(folder)
            self.scan()

    def dragEnterEvent(self, event):
        urls = event.mimeData().urls()
        if (self.stack.currentIndex() == 0 and len(urls) == 1 and urls[0].isLocalFile()
                and Path(urls[0].toLocalFile()).is_dir()):
            event.acceptProposedAction()

    def dropEvent(self, event):
        self.folder = Path(event.mimeData().urls()[0].toLocalFile())
        self.scan()
        event.acceptProposedAction()

    def scan(self):
        if not self.folder:
            return
        self.path.setText(str(self.folder))
        self.listing.clear()
        paths = self.folder.rglob("*.wav") if self.recursive.isChecked() else self.folder.iterdir()
        try:
            self.files = sorted(p for p in paths if p.suffix == ".wav"
                                and not {"extracted_segments", "Chainsaw results"}.intersection(
                                    p.relative_to(self.folder).parts[:-1]) and p.is_file())
        except OSError as error:
            self.start.setEnabled(False)
            self.summary.setText(str(error))
            return
        self.listing.addItems([str(p.relative_to(self.folder)) for p in self.files])
        valid = bool(self.files)
        message = f"{len(self.files)} WAV files"
        if len({p.stem.casefold() for p in self.files}) != len(self.files):
            valid = False
            message = "Duplicate recording names. Select one subfolder at a time."
        if not self.model.count():
            valid = False
            message = "No HDF5 models found in models/."
        self.summary.setText(message)
        self.start.setEnabled(valid)

    def run(self):
        self.output = self.folder / "Chainsaw results" / datetime.now().strftime("%Y-%m-%d_%H-%M-%S-%f")
        try:
            self.output.mkdir(parents=True)
        except OSError as error:
            QMessageBox.warning(self, "Cannot create results folder", str(error))
            return
        job = dict(folder=str(self.folder), recursive=self.recursive.isChecked(),
                   files=list(map(str, self.files)), output=str(self.output),
                   workers=self.workers.value(), vad=self.vad.value(), model=self.model.currentData(),
                   probability=self.probability.value(), cache=None if self.delete_intermediate.isChecked() else
                   QStandardPaths.writableLocation(QStandardPaths.CacheLocation))
        self.stack.setCurrentIndex(1)
        self.stage.setText("Preparing recordings…")
        self.bar.setRange(0, 0)
        self.logs.clear()
        self.back.hide()
        self.process.start(sys.executable, ["-u", str(ROOT / "functions/main.py")])
        self.process.write(json.dumps(job).encode() + b"\n")
        self.process.closeWriteChannel()

    def read_log(self):
        while self.process.canReadLine():
            line = bytes(self.process.readLine()).decode(errors="replace").strip()
            if line.startswith("@progress "):
                _, index, total, name = line.split(" ", 3)
                self.bar.setRange(0, int(total)+1)
                self.bar.setValue(int(index))
                self.stage.setText(name)
            self.logs.appendPlainText(line)

    def process_error(self, error):
        if error == QProcess.FailedToStart:
            self.failed(self.process.errorString())

    def failed(self, reason):
        self.bar.setRange(0, 1)
        self.bar.setValue(0)
        self.stage.setText("Analysis failed")
        self.logs.appendPlainText(reason)
        self.back.show()

    def finished(self, code, status):
        self.read_log()
        if code or status != QProcess.NormalExit:
            self.failed(f"Worker exited with code {code}.")
            return
        try:
            self.review.load(self.output)
        except (OSError, ValueError, IndexError, KeyError) as error:
            self.failed(str(error))
            return
        self.stack.setCurrentWidget(self.review)

    def reset(self):
        self.review.player.stop()
        self.stack.setCurrentWidget(self.setup)
        self.scan()

    def closeEvent(self, event):
        if self.process.state() != QProcess.NotRunning:
            event.ignore()
            QMessageBox.information(self, "Analysis running", "Wait for analysis to finish before closing.")
        else:
            super().closeEvent(event)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("Chainsaw Detector")
    app.setStyle("Fusion")
    window = Window()
    window.show()
    sys.exit(app.exec())
