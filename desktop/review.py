import csv
import json

import numpy as np
import pyqtgraph as pg
import soundfile as sf
from PySide6.QtCore import QRectF, Qt, QUrl
from PySide6.QtGui import QDesktopServices
from PySide6.QtMultimedia import QAudioOutput, QMediaPlayer
from PySide6.QtWidgets import (QAbstractItemView, QFileDialog, QHBoxLayout, QHeaderView,
                               QLineEdit, QMessageBox, QTableWidget, QTableWidgetItem,
                               QVBoxLayout, QWidget)

from .style import button, label


class Review(QWidget):
    def __init__(self, back):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        bar = QHBoxLayout()
        layout.addLayout(bar)
        self.title = label("", "section")
        bar.addWidget(self.title)
        bar.addStretch()
        bar.addWidget(button("Open folder", self.open_folder))
        self.export = button("Export Excel", self.save)
        bar.addWidget(self.export)
        bar.addWidget(button("New analysis", back, "primary"))
        self.search = QLineEdit(placeholderText="Filter by recording name")
        self.search.textChanged.connect(self.filter)
        layout.addWidget(self.search)
        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(["Recording", "Offset (s)", "Time", "Duration (s)", "Probability"])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self.preview)
        layout.addWidget(self.table, 1)
        controls = QHBoxLayout()
        layout.addLayout(controls)
        self.play = button("Play clip", self.toggle)
        controls.addWidget(self.play)
        self.note = label("", "muted")
        controls.addWidget(self.note, 1)
        self.audio = QAudioOutput(self)
        self.player = QMediaPlayer(self)
        self.player.setAudioOutput(self.audio)
        self.player.playbackStateChanged.connect(
            lambda state: self.play.setText("Pause" if self.player.isPlaying() else "Play clip"))
        self.player.errorOccurred.connect(lambda error, message: self.note.setText(message))
        self.graph = pg.GraphicsLayoutWidget()
        self.graph.setBackground("#102c29")
        self.wave = self.graph.addPlot(row=0, col=0)
        self.spec = self.graph.addPlot(row=1, col=0)
        self.wave.setXLink(self.spec)
        self.wave.setLabel("left", "Level")
        self.spec.setLabel("left", units="Hz")
        self.spec.setLabel("bottom", "Time", units="s")
        layout.addWidget(self.graph, 1)

    def load(self, folder):
        self.folder = folder
        self.clips = json.loads((folder / "clips.json").read_text())
        count = len(self.clips)
        self.title.setText("1 detection" if count == 1 else f"{count} detections")
        self.search.clear()
        self.table.setSortingEnabled(False)
        self.table.setRowCount(0)
        self.preview()
        for widget in (self.search, self.table, self.graph, self.play, self.export):
            widget.setVisible(bool(self.clips))
        if not self.clips:
            self.note.setText("No chainsaw sounds detected at these settings.")
            return
        with (folder / "results_chainsaw.txt").open(encoding="utf-8") as file:
            self.rows = list(csv.DictReader(file, delimiter="\t"))
        for index, row in enumerate(self.rows):
            self.table.insertRow(index)
            for column, key in enumerate(["Begin File", "File Offset (s)", "TOD", "dur", "Probability"]):
                item = QTableWidgetItem()
                item.setData(Qt.DisplayRole, float(row[key]) if column in (1, 3, 4) else row[key])
                item.setData(Qt.UserRole, index)
                self.table.setItem(index, column, item)
        self.table.setSortingEnabled(True)
        self.table.sortItems(0, Qt.AscendingOrder)
        self.table.selectRow(0)

    def filter(self, text):
        self.table.clearSelection()
        for row in range(self.table.rowCount()):
            self.table.setRowHidden(row, text.casefold() not in self.table.item(row, 0).text().casefold())

    def preview(self):
        self.player.stop()
        self.wave.clear()
        self.spec.clear()
        self.play.setEnabled(False)
        self.note.setText("Select a detection to preview its audio.")
        items = self.table.selectedItems()
        if not items:
            return
        index = items[0].data(Qt.UserRole)
        path = self.folder / "extracted_segments" / self.clips[index]
        try:
            samples, rate = sf.read(path, frames=8000*30)
        except (OSError, sf.LibsndfileError) as error:
            self.note.setText(str(error))
            return
        self.player.setSource(QUrl.fromLocalFile(str(path)))
        self.play.setEnabled(True)
        self.note.setText("Waveform and spectrogram  ·  Up to 30 seconds shown")
        self.wave.plot(np.arange(len(samples))/rate, samples, pen="#6de5af", autoDownsample=True)
        if len(samples) >= 256:
            frames = np.lib.stride_tricks.sliding_window_view(samples, 256)[::64]
            power = np.abs(np.fft.rfft(frames * np.hanning(256)))
            image = pg.ImageItem(20*np.log10(power + 1e-8), axisOrder="col-major")
            image.setColorMap(pg.colormap.get("viridis"))
            image.setLevels((-80, 20))
            self.spec.addItem(image)
            image.setRect(QRectF(0, 0, len(samples)/rate, rate/2))
        self.spec.autoRange()
        self.wave.autoRange()

    def toggle(self):
        if self.player.isPlaying():
            self.player.pause()
        else:
            self.player.play()

    def open_folder(self):
        QDesktopServices.openUrl(QUrl.fromLocalFile(str(self.folder)))

    def save(self):
        name, _ = QFileDialog.getSaveFileName(self, "Export all detections",
                                              str(self.folder / "results.xlsx"), "Excel (*.xlsx)")
        if name:
            from openpyxl import Workbook
            book = Workbook()
            sheet = book.active
            sheet.append(list(self.rows[0]))
            for row in self.rows:
                numeric = {"Selection", "Channel", "Probability", "dur"}
                sheet.append([float(value) if key in numeric or key.endswith(("(s)", "(Hz)"))
                              else value for key, value in row.items()])
                sheet.cell(sheet.max_row, list(row).index("Begin File") + 1).data_type = "s"
            try:
                book.save(name)
            except OSError as error:
                QMessageBox.warning(self, "Export failed", str(error))
