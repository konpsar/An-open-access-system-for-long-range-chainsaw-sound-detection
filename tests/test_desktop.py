"""Run with uv run --locked python -m unittest discover -s tests."""
import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import numpy as np
import soundfile as sf
from openpyxl import load_workbook
from PySide6.QtCore import QEventLoop, QSettings, QTimer
from PySide6.QtWidgets import QApplication, QFileDialog

from detect_chainsaw_gui import Window


class DesktopTest(unittest.TestCase):
    def test_analysis_and_review(self):
        app = QApplication.instance() or QApplication([])
        with tempfile.TemporaryDirectory() as temp:
            folder = Path(temp)
            settings = QSettings(str(folder / "test.ini"), QSettings.IniFormat)
            with patch("detect_chainsaw_gui.QSettings", return_value=settings):
                window = Window()
            t = np.arange(128000) / 8000
            signal = sum(.08 * np.sin(2*np.pi*100*i*t) for i in range(1, 10))
            signal += .0001 * np.random.default_rng(42).normal(size=len(t))
            sf.write(folder / "example.wav", signal, 8000)
            window.folder = folder
            window.recursive.setChecked(True)
            self.assertTrue(window.delete_intermediate.isChecked())
            review = window.review
            loop = QEventLoop()
            window.process.finished.connect(loop.quit)
            for probability in (0, 1):
                self.assertEqual(len(window.files), 1)
                window.probability.setValue(probability)
                window.run()
                timer = QTimer(singleShot=True)
                timer.timeout.connect(loop.quit)
                timer.start(120000)
                loop.exec()
                timer.stop()
                app.processEvents()
                self.assertIs(window.stack.currentWidget(), review, window.logs.toPlainText())
                report, = window.output.glob("analysis_info_*.txt")
                info = report.read_text(encoding="utf-8")
                self.assertIn("Delete intermediate files: True", info)
                self.assertIn("Status: Completed", info)
                self.assertIn("Subfolders: Included", info)
                self.assertIn(f"Probability threshold: {probability}", info)
                self.assertIn("Finished:", info)
                if probability == 0:
                    self.assertGreater(review.table.rowCount(), 0)
                    self.assertTrue(review.play.isEnabled())
                    self.assertTrue(review.wave.listDataItems())
                    filename = folder / "test.xlsx"
                    with patch.object(QFileDialog, "getSaveFileName", return_value=(str(filename), "")):
                        review.save()
                    self.assertEqual(load_workbook(filename).active["H2"].value, "example")
                    review.search.setText("missing")
                    self.assertTrue(review.table.isRowHidden(0))
                else:
                    self.assertEqual(review.table.rowCount(), 0)
                window.reset()
            window.close()
