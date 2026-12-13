from math import sin, exp

from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import QAbstractSpinBox, QHBoxLayout, QLabel, QFrame, QVBoxLayout, QPushButton, QWidget


def label(text, name=""):
    widget = QLabel(text)
    widget.setTextFormat(Qt.PlainText)
    widget.setObjectName(name)
    return widget


def button(text, callback, name=""):
    widget = QPushButton(text)
    widget.setCursor(Qt.PointingHandCursor)
    widget.setObjectName(name)
    widget.clicked.connect(callback)
    return widget


def stepper(name, field):
    field.setButtonSymbols(QAbstractSpinBox.NoButtons)
    field.setAlignment(Qt.AlignCenter)
    field.setAccessibleName(name)
    row = QHBoxLayout()
    row.setSpacing(6)
    minus = button("−", field.stepDown, "step")
    plus = button("+", field.stepUp, "step")
    for control, action in ((minus, "Decrease"), (plus, "Increase")):
        control.setFixedSize(36, 36)
        control.setAutoRepeat(True)
        control.setAccessibleName(f"{action} {name}")
    row.addWidget(minus)
    row.addWidget(field, 1)
    row.addWidget(plus)

    def update_limits(value):
        minus.setEnabled(value > field.minimum())
        plus.setEnabled(value < field.maximum())

    field.valueChanged.connect(update_limits)
    update_limits(field.value())
    return row


def card(title):
    frame = QFrame(objectName="card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(22, 20, 22, 20)
    layout.setSpacing(14)
    layout.addWidget(label(title, "section"))
    return frame, layout


class Banner(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(118)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 21, 28, 21)
        layout.addWidget(label("S P L    /    F O R T H – I C S", "brand"))
        layout.addWidget(label("Chainsaw Detector", "title"))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setBrush(QColor("#103e34"))
        painter.setPen(Qt.NoPen)
        painter.drawRoundedRect(self.rect(), 16, 16)
        start = int(self.width() * .46)
        for x in range(start, self.width(), 5):
            t = (x - start) / (self.width() - start)
            envelope = sum(a * exp(-((t - c) / w)**2) for c, a, w in
                           [(.21, 18, .07), (.49, 48, .112), (.78, 31, .09)])
            h = int(1 + envelope * (.62 + .24*sin(x) + .14*sin(.48*x)))
            painter.setPen(QPen(QColor.fromHsv(157, 125, int(102 + 145*sin(t*3.14))), 2))
            painter.drawLine(x, 59-h, x, 59+h)


def stylesheet(dark):
    bg, panel, text, dim, line, tint, accent = (
        ("#111b1b", "#192827", "#edf6f1", "#abc2bb", "#38504c", "#203e36", "#72deb1")
        if dark else
        ("#f2f6f4", "#ffffff", "#17352d", "#587069", "#d9e4df", "#ecf8f2", "#09674c"))
    return f"""
    QWidget {{color:{text};font-size:14px;}}
    QCheckBox::indicator {{width:15px;height:15px;}}
    QMainWindow, QStackedWidget {{background:{bg};}}
    QMessageBox, QMessageBox QLabel {{background:{panel};color:{text};}}
    QFrame#card {{background:{panel};border:1px solid {line};border-radius:14px;}}
    QLabel#title {{font-size:33px;font-weight:700;color:white;}}
    QLabel#brand {{font-size:12px;font-weight:700;color:#9be5be;}}
    QLabel#section {{font-size:19px;font-weight:650;}}
    QLabel#muted {{color:{dim};font-size:13px;}}
    QPushButton, QComboBox, QSpinBox, QDoubleSpinBox, QLineEdit {{
        background:{panel};border:1px solid {line};border-radius:7px;padding:8px 12px;}}
    QPushButton {{font-weight:600;}}
    QPushButton:hover, QLineEdit:focus {{border-color:{accent};color:{accent};}}
    QPushButton#step {{padding:0;font-size:21px;color:{accent};background:{tint};}}
    QPushButton#step:pressed {{background:{accent};color:{panel};}}
    QPushButton#step:disabled {{background:{line};color:{dim};}}
    QPushButton#drop {{background:{tint};border:1px dashed {accent};color:{accent};
        border-radius:12px;font-size:16px;min-height:82px;}}
    QPushButton#primary {{background:#087655;color:white;border:0;padding:13px;}}
    QPushButton#primary:hover {{background:#09583f;}}
    QPushButton:disabled, QPushButton#primary:disabled {{background:{line};color:{dim};}}
    QListWidget, QTableWidget, QPlainTextEdit, QComboBox QAbstractItemView {{
        background:{panel};border:1px solid {line};border-radius:8px;
        selection-background-color:#09674c;selection-color:white;}}
    QListWidget::item {{padding:7px;}}
    QHeaderView::section {{background:{tint};color:{accent};border:0;padding:6px;}}
    QProgressBar {{border:0;background:{line};border-radius:5px;max-height:10px;}}
    QProgressBar::chunk {{background:#24ae81;border-radius:5px;}}
    """
