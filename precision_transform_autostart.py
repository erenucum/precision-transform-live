# ME_TEXEL_DENSITY_CM_V1
# ME_TEXEL_DENSITY_V2
# ME_PRO_CHECKER_V41
# ME_RESPONSIVE_UI_V3
# ME_UV_DISPLAY_DENSITY_FIX

# Written by the publish tool. Keep the format.
__version__ = "1.1.1"
UPDATE_REPO = "erenucum/precision-transform-live"

import maya.cmds as cmds
import maya.mel as mel
import maya.OpenMayaUI as omui
from maya import utils

try:
    from PySide6 import QtCore, QtWidgets, QtGui
    from shiboken6 import delete, isValid, wrapInstance
except ImportError:
    from PySide2 import QtCore, QtWidgets, QtGui
    from shiboken2 import delete, isValid, wrapInstance


def _face_groups(path, count):
    """Shading group name of every face (None = no material), from the
    members of the materials' sets. Not MFnMesh.getConnectedShaders: it
    freed memory twice and crashed Maya."""
    import re

    full = path.fullPathName()
    mine = (full, full.rsplit("|", 1)[0])           # members are named by shape or by object
    tails = tuple(x.rsplit("|", 1)[1] for x in mine)
    result = [None] * count
    whole = None
    engines = cmds.listConnections(
        full, source=False, destination=True, type="shadingEngine"
    ) or []

    for group in sorted(set(engines)):
        for item in cmds.sets(group, query=True) or []:
            name, _, comp = item.partition(".")

            if name.rsplit("|", 1)[-1] not in tails:
                continue                            # quick look first: a set can hold a whole scene

            if (cmds.ls(name, long=True) or [""])[0] not in mine:
                continue

            if not comp:
                whole = group
                continue

            hit = re.match(r"f\[(\d+|\*)(?::(\d+))?\]$", comp)

            if not hit:
                continue

            first, last = hit.groups()

            if first == "*":
                first, last = 0, count - 1

            for face in range(int(first), min(int(last or first), count - 1) + 1):
                result[face] = group

    return [x or whole for x in result]


# ---- shared look (from ORTAK/me_ui.py) ----
# Shared look of Eren's Maya tools (Precision Transform LIVE, ME Edge Damage).
# Pasted into both release files by their build scripts: edit it here only.
# Everything arranges itself by the width of the dock: Ui*Box.arrange(width) -> height.

# The first one is the blue Maya itself uses for what is selected.
UI_ACCENTS = (("Maya", "#5285a6"), ("Bronze", "#a5815c"), ("Sage", "#6f9278"),
              ("Violet", "#8479a8"), ("Rose", "#a8666f"), ("Grey", "#8c8c8c"))
UI_OPTION = "METoolsAccent"                 # optionVar shared by the tools
UI_ROOT = "METools"                         # object name of every panel with this look
UI_TONES = {"topology": "#6c8ea3", "creation": "#7b9a88", "inspect": "#908ba3", "uv": "#7d8cab"}
UI_AXES = ("#d8685f", "#7fb35f", "#5b93d6")


def ui_accent():
    name = cmds.optionVar(query=UI_OPTION) if cmds.optionVar(exists=UI_OPTION) else ""
    return dict(UI_ACCENTS).get(name, UI_ACCENTS[0][1])


def ui_greys():
    """The greys of the panel, made from Maya's own window colour so both look like one program."""
    app = QtWidgets.QApplication.instance()
    v = app.palette().color(QtGui.QPalette.Window).lightness() if app else 68
    if not 40 <= v <= 100:                  # not inside Maya
        v = 68
    return dict((k, "#" + "%02x" % max(0, min(255, v + d)) * 3) for k, d in (
        ("BG", 0), ("CARD", 7), ("LINE", -14), ("FIELD", -25), ("BTN", 25), ("OVER", 36), ("DOWN", -8),
        ("OFF", 10), ("SOFT", 16), ("MAIN", 46), ("MAINOVER", 58), ("BAR", 40)))


def ui_style():
    c = QtGui.QColor(ui_accent())
    style = """
#METools, #METoolsPage { background:@BG; }
#METools QLabel { color:#cccccc; background:transparent; }
#METools QLabel#uiTitle { color:#e6e6e6; font-weight:bold; }
#METools QLabel#uiDim { color:#a0a0a0; }
#METools QLabel#uiStatus { background:@FIELD; border-radius:2px; padding:5px; }
#METools QLabel#uiEditing { color:#ffffff; background:@DIM; border-radius:2px; padding:5px; }
#METools QWidget#uiHead { background:@BG; border-bottom:1px solid @LINE; }
#METools QWidget#uiCard { background:@CARD; border:none; border-radius:3px; }
#METools QPushButton { color:#eeeeee; background:@BTN; border:1px solid @BTN; border-radius:2px;
    padding:4px 8px; min-height:16px; }
#METools QPushButton:hover { background:@OVER; border-color:@OVER; }
#METools QPushButton:pressed { background:@DOWN; border-color:@DOWN; }
#METools QPushButton:disabled { color:#808080; background:@OFF; border-color:@OFF; }
#METools QPushButton:focus { border-color:@ACC; }
#METools QPushButton[tone="topology"] { border-left:2px solid #6c8ea3; }
#METools QPushButton[tone="creation"] { border-left:2px solid #7b9a88; }
#METools QPushButton[tone="inspect"] { border-left:2px solid #908ba3; }
#METools QPushButton[tone="uv"] { border-left:2px solid #7d8cab; }
#METools QPushButton[tone="main"] { background:@MAIN; color:#ffffff; border:1px solid @MAIN; font-weight:bold;
    padding:6px; }
#METools QPushButton[tone="main"]:hover { background:@MAINOVER; border-color:@MAINOVER; }
#METools QPushButton[tone="main"]:pressed { background:@DOWN; border-color:@DOWN; }
#METools QPushButton[tone="main"]:disabled { background:@OFF; color:#808080; border-color:@OFF; }
#METools QPushButton[tone="quiet"] { background:@SOFT; border:1px solid @SOFT; color:#d0d0d0; }
#METools QPushButton[tone="quiet"]:hover { background:@OVER; border-color:@OVER; color:#ffffff; }
#METools QPushButton[tone="quiet"]:pressed { background:@DOWN; border-color:@DOWN; }
#METools QPushButton[tone="quiet"]:disabled { background:@OFF; border-color:@OFF; color:#7a7a7a; }
#METools QPushButton[tone="switch"] { background:@SOFT; border:1px solid @SOFT; color:#d0d0d0; }
#METools QPushButton[tone="switch"]:hover { background:@OVER; border-color:@OVER; }
#METools QPushButton[tone="switch"]:checked { background:@SEL; border-color:@SEL; color:#ffffff; }
#METools QPushButton#uiFold { background:transparent; border:none; color:#dddddd; font-weight:bold;
    text-align:left; padding:2px 0px; }
#METools QPushButton#uiFold:hover { color:#ffffff; }
#METools QToolButton { color:#b4b4b4; background:transparent; border:none; border-radius:2px; font-size:13px;
    padding:2px; }
#METools QToolButton:hover { color:#ffffff; background:@BTN; }
#METools QToolButton::menu-indicator { image:none; width:0px; }
#METools QAbstractSpinBox, #METools QComboBox, #METools QLineEdit { color:#eeeeee; background:@FIELD;
    border:1px solid @FIELD; border-radius:2px; padding:3px 5px; min-height:16px;
    selection-background-color:@ACC; selection-color:#ffffff; }
#METools QAbstractSpinBox:hover, #METools QComboBox:hover, #METools QLineEdit:hover { border-color:@BTN; }
#METools QAbstractSpinBox:focus, #METools QComboBox:focus, #METools QLineEdit:focus { border-color:@ACC; }
#METools QComboBox { background:@BTN; border-color:@BTN; }
#METools QComboBox:hover { background:@OVER; }
#METools QComboBox::drop-down { border:none; width:16px; }
#METools QComboBox::down-arrow { image:none; }
#METools QComboBox QAbstractItemView { color:#eeeeee; background:@FIELD; border:1px solid @LINE;
    selection-background-color:@SEL; selection-color:#ffffff; }
#METools QSlider { min-height:18px; background:transparent; }
#METools QSlider::groove:horizontal { height:4px; background:@FIELD; border-radius:2px; }
#METools QSlider::sub-page:horizontal { background:@ACC; border-radius:2px; }
#METools QSlider::handle:horizontal { width:8px; height:14px; margin:-5px 0px; border-radius:2px; background:#bdbdbd; }
#METools QSlider::handle:horizontal:hover { background:#e0e0e0; }
#METools QCheckBox { color:#cccccc; background:transparent; }
#METools QListWidget, #METools QTreeWidget { background:@FIELD; alternate-background-color:@LINE; color:#dddddd;
    border:none; border-radius:2px; outline:none; }
#METools QListWidget::item { padding:4px 5px; }
#METools QListWidget::item:selected, #METools QTreeWidget::item:selected { background:@SEL; color:#ffffff; }
#METools QHeaderView::section { background:@CARD; color:#bbbbbb; border:none; padding:4px; }
#METools QScrollArea { background:transparent; border:none; }
#METools QScrollBar:vertical { background:transparent; width:8px; margin:0px; }
#METools QScrollBar::handle:vertical { background:@BAR; border-radius:2px; min-height:24px; margin:0px 1px; }
#METools QScrollBar::handle:vertical:hover { background:@MAINOVER; }
#METools QScrollBar::add-line, #METools QScrollBar::sub-line { height:0px; }
#METools QScrollBar::add-page, #METools QScrollBar::sub-page { background:transparent; }
"""
    greys = ui_greys()
    greys.update(ACC=c.name(), SEL=c.darker(112).name(), DIM=c.darker(150).name())
    for k in sorted(greys, key=len, reverse=True):          # MAINOVER before MAIN
        style = style.replace("@" + k, greys[k])
    return style


def ui_set_accent(name):
    """Choose the accent colour. Every open tool with this look follows at once."""
    cmds.optionVar(stringValue=(UI_OPTION, name))
    style = ui_style()
    for w in QtWidgets.QApplication.allWidgets():
        if w.objectName() == UI_ROOT:
            w.setStyleSheet(style)
            for child in w.findChildren(QtWidgets.QWidget):
                QtWidgets.QWidget.update(child)     # lists have an update() of their own


def ui_height(widget, width):
    if isinstance(widget, UiBox):
        return widget.arrange(width, False)
    widget.ensurePolished()
    h = widget.heightForWidth(width) if widget.hasHeightForWidth() else widget.sizeHint().height()
    return max(widget.minimumHeight(), min(h, widget.maximumHeight()))


class UiBox(QtWidgets.QWidget):
    """Base: places its children itself, top to bottom, for any width."""

    def __init__(self, items=(), gap=5):
        super().__init__()
        self.items, self.gap = [], gap
        for w in items:
            self.add(w)

    def add(self, w):
        w.setParent(self)
        self.items.append(w)
        return w

    def shown(self):
        return [w for w in self.items if not w.isHidden()]

    def event(self, e):
        if e.type() == QtCore.QEvent.LayoutRequest:         # a child was shown, hidden or has new text
            top = self.parent()
            while top is not None and not isinstance(top, UiScroll):
                top = top.parent()
            if top is not None:
                top.later.start()
        return super().event(e)

    def sizeHint(self):
        w = self.width() if self.width() > 60 else 240
        return QtCore.QSize(w, self.arrange(w, False))

    def minimumSizeHint(self):
        return QtCore.QSize(40, 10)

    @staticmethod
    def put(w, x, y, width, height):
        w.setGeometry(int(x), int(y), int(max(1, width)), int(height))
        if isinstance(w, UiBox):
            w.arrange(int(max(1, width)), True)


class UiStack(UiBox):
    """One under the other."""
    pad = 0

    def arrange(self, width, put=True):
        y, first = self.pad, True
        inner = max(1, width - 2 * self.pad)
        for w in self.shown():
            y += 0 if first else self.gap
            first = False
            h = ui_height(w, inner)
            if put:
                self.put(w, self.pad, y, inner, h)
            y += h
        return y + self.pad


class UiGrid(UiBox):
    """As many equal columns as fit. cell: the narrowest column, else from the longest text.
    The rows are filled evenly: 4 things become 4, 2 + 2 or 1 + 1 + 1 + 1."""

    def __init__(self, items=(), cell=0, gap=5, most=99):
        super().__init__(items, gap)
        self.cell, self.most = cell, most

    def arrange(self, width, put=True):
        items = self.shown()
        if not items:
            return 0
        cell = self.cell
        if not cell:
            for w in items:
                w.ensurePolished()
            cell = max(w.sizeHint().width() for w in items)
        cols = max(1, min(self.most, len(items), int((width + self.gap) // (cell + self.gap))))
        rows = -(-len(items) // cols)
        y = at = 0
        for r in range(rows):
            n = len(items) // rows + (1 if r < len(items) % rows else 0)
            line, at = items[at:at + n], at + n
            wide = (width - self.gap * (n - 1)) / float(n)
            h = max(ui_height(w, int(wide)) for w in line)
            if put:
                for k, w in enumerate(line):
                    x0, x1 = round(k * (wide + self.gap)), round(k * (wide + self.gap) + wide)
                    self.put(w, x0, y, x1 - x0, h)
            y += h + self.gap
        return y - self.gap


class UiRow(UiBox):
    """Side by side: (widget, share). Share 0 = as wide as it needs. Too narrow: under each other."""

    def __init__(self, parts, gap=5, wrap=0):
        super().__init__([w for w, _ in parts], gap)
        self.share, self.wrap = [s for _, s in parts], wrap

    def arrange(self, width, put=True):
        items = [(w, s) for w, s in zip(self.items, self.share) if not w.isHidden()]
        if not items:
            return 0
        if width < self.wrap:
            y = 0
            for w, _ in items:
                h = ui_height(w, width)
                if put:
                    self.put(w, 0, y, width, h)
                y += h + self.gap
            return y - self.gap
        for w, _ in items:
            w.ensurePolished()
        fixed = [0 if s else max(w.minimumWidth(), min(w.sizeHint().width(), w.maximumWidth())) for w, s in items]
        free = max(0, width - sum(fixed) - self.gap * (len(items) - 1))
        total = float(sum(s for _, s in items)) or 1.0
        wide = [f or free * s / total for f, (_, s) in zip(fixed, items)]
        high = [ui_height(w, int(v)) for (w, _), v in zip(items, wide)]
        x = 0.0
        for (w, _), v, h in zip(items, wide, high):
            if put:
                self.put(w, round(x), (max(high) - h) // 2, round(x + v) - round(x), h)
            x += v + self.gap
        return max(high)


class UiFold(QtWidgets.QPushButton):
    """Title of a card. Click: open or close it."""

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setPen(QtGui.QPen(QtGui.QColor("#a8a8a8"), 1.6))
        x, y = self.width() - 9, self.height() / 2.0
        pts = [(-4, -2), (0, 2), (4, -2)] if self.isChecked() else [(-2, -4), (2, 0), (-2, 4)]
        p.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(x + a, y + b) for a, b in pts]))
        p.end()


class UiCard(UiStack):
    """A titled block. key: remembers if it is open."""
    pad = 8

    def __init__(self, title, items=(), key="", is_open=True, gap=6):
        super().__init__((), gap)
        self.setObjectName("uiCard")
        self.setAttribute(QtCore.Qt.WA_StyledBackground, True)
        self.key = "METoolsCard_" + key if key else ""
        self.head = UiFold(title)
        self.head.setObjectName("uiFold")
        self.head.setCheckable(True)
        self.head.setFocusPolicy(QtCore.Qt.NoFocus)
        self.head.setCursor(QtCore.Qt.PointingHandCursor)
        self.add(self.head)
        self.page = self.add(UiStack(items, gap))
        if self.key and cmds.optionVar(exists=self.key):
            is_open = bool(cmds.optionVar(query=self.key))
        self.head.setChecked(is_open)
        self.page.setVisible(is_open)
        self.head.toggled.connect(self.toggle)

    def toggle(self, on):
        self.page.setVisible(on)
        if self.key:
            cmds.optionVar(intValue=(self.key, int(on)))


class UiCards(UiBox):
    """The cards of a panel: one column, or two and three in a wide dock."""
    pad = 6

    def arrange(self, width, put=True):
        inner = max(1, width - 2 * self.pad)
        items = self.shown()
        cols = max(1, min(3, len(items), (inner + self.gap) // (330 + self.gap)))
        wide = (inner - self.gap * (cols - 1)) // cols
        ends = [self.pad] * cols
        for w in items:
            c = ends.index(min(ends))
            h = ui_height(w, wide)
            if put:
                self.put(w, self.pad + c * (wide + self.gap), ends[c], wide, h)
            ends[c] += h + self.gap
        return max(ends) - self.gap + self.pad


class UiScroll(QtWidgets.QScrollArea):
    """Scrolls the cards. The place of the scroll bar is always kept free, so nothing jumps."""

    def __init__(self, cards):
        super().__init__()
        self.setHorizontalScrollBarPolicy(QtCore.Qt.ScrollBarAlwaysOff)
        self.setFrameShape(QtWidgets.QFrame.NoFrame)
        self.setFocusPolicy(QtCore.Qt.NoFocus)
        self.viewport().setAutoFillBackground(False)
        self.later = QtCore.QTimer(self)
        self.later.setSingleShot(True)
        self.later.setInterval(0)
        self.later.timeout.connect(self.relayout)
        self.cards = cards
        cards.setObjectName("METoolsPage")
        self.setWidget(cards)
        cards.setAutoFillBackground(False)

    def relayout(self):
        w = max(60, self.width() - 6)
        self.cards.resize(w, self.cards.arrange(w, False))
        self.cards.arrange(w, True)

    def resizeEvent(self, e):
        super().resizeEvent(e)
        self.relayout()

    def showEvent(self, e):
        super().showEvent(e)
        self.relayout()
        self.later.start()

    def minimumSizeHint(self):
        return QtCore.QSize(120, 40)


class UiCombo(QtWidgets.QComboBox):
    """Drop-down that does not change when you scroll over it."""

    def __init__(self, values=(), tip=""):
        super().__init__()
        self.addItems([str(v) for v in values])
        self.setToolTip(tip)

    def wheelEvent(self, e):
        e.ignore()

    def paintEvent(self, e):
        super().paintEvent(e)
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        p.setPen(QtGui.QPen(QtGui.QColor("#a8a8a8"), 1.5))
        x, y = self.width() - 11, self.height() / 2.0
        p.drawPolyline(QtGui.QPolygonF([QtCore.QPointF(x + a, y + b) for a, b in ((-3.5, -2), (0, 1.5), (3.5, -2))]))
        p.end()


class UiSwitch(QtWidgets.QCheckBox):
    """On / off switch."""

    def sizeHint(self):
        m = self.fontMetrics()
        return QtCore.QSize(38 + m.horizontalAdvance(self.text()), max(20, m.height() + 4))

    def minimumSizeHint(self):
        return QtCore.QSize(38, 20)

    def hitButton(self, pos):
        return self.rect().contains(pos)

    def paintEvent(self, e):
        p = QtGui.QPainter(self)
        p.setRenderHint(QtGui.QPainter.Antialiasing)
        y = self.height() / 2.0
        p.setPen(QtCore.Qt.NoPen)
        p.setBrush(QtGui.QColor(ui_accent() if self.isChecked() else ui_greys()["FIELD"]))
        p.drawRoundedRect(QtCore.QRectF(0, y - 7, 28, 14), 7, 7)
        p.setBrush(QtGui.QColor("#eeeeee" if self.isChecked() else "#a8a8a8"))
        p.drawEllipse(QtCore.QPointF(21 if self.isChecked() else 7, y), 5, 5)
        p.setPen(QtGui.QColor("#cccccc" if self.isEnabled() else "#808080"))
        room = max(0, self.width() - 36)
        text = self.fontMetrics().elidedText(self.text(), QtCore.Qt.ElideRight, room)
        p.drawText(QtCore.QRectF(36, 0, room, self.height()), int(QtCore.Qt.AlignVCenter | QtCore.Qt.AlignLeft), text)
        p.end()


class UiNumber(QtWidgets.QDoubleSpinBox):
    """Number field: Enter applies, a comma works like a point, the wheel does nothing."""
    typed = QtCore.Signal(float)

    def __init__(self, shown=3, low=-1e9, high=1e9, value=0.0, tip=""):
        super().__init__()
        self.shown_digits = shown
        self.dirty = False
        self.setLocale(QtCore.QLocale.c())
        self.setDecimals(6)
        self.setRange(low, high)
        self.setValue(value)
        self.setToolTip(tip)
        self.setButtonSymbols(QtWidgets.QAbstractSpinBox.NoButtons)
        self.setKeyboardTracking(False)
        self.setMinimumWidth(30)
        self.lineEdit().textEdited.connect(self._edited)
        self.editingFinished.connect(self._done)

    def _edited(self, _):
        self.dirty = True

    def _done(self):
        if self.dirty:                      # leaving the field without typing changes nothing
            self.dirty = False
            self.typed.emit(self.value())

    def show_value(self, value):
        if abs(value - self.value()) > 5e-7 or self.dirty:
            self.dirty = False
            self.setValue(value)

    def textFromValue(self, v):
        return "{:.{}f}".format(v, self.shown_digits)

    def valueFromText(self, text):
        try:
            return float(text.replace(",", "."))
        except ValueError:
            return self.value()

    def validate(self, text, pos):
        t = text.strip().replace(",", ".")
        if t in ("", "-", "+", ".", "-.", "+."):
            return QtGui.QValidator.Intermediate, text, pos
        try:
            v = float(t)
        except ValueError:
            return QtGui.QValidator.Invalid, text, pos
        ok = self.minimum() <= v <= self.maximum()
        return (QtGui.QValidator.Acceptable if ok else QtGui.QValidator.Intermediate), text, pos

    def stepBy(self, n):
        pass                                # arrow keys would move the model by surprise

    def wheelEvent(self, e):
        e.ignore()

    def sizeHint(self):
        return QtCore.QSize(64, super().sizeHint().height())


class UiHead(QtWidgets.QWidget):
    """Title bar. In a narrow dock the version makes room for the title."""

    def resizeEvent(self, e):
        super().resizeEvent(e)
        need = sum(w.sizeHint().width() + 3 for w in self.findChildren(QtWidgets.QToolButton))
        need += self.name.sizeHint().width() + self.version.sizeHint().width() + 16
        self.version.setVisible(self.width() >= need)


def ui_button(text, call=None, tone="", tip=""):
    b = QtWidgets.QPushButton(text)
    if tone:
        b.setProperty("tone", tone)
    b.setToolTip(tip)
    b.setMinimumWidth(1)
    if call:
        def click(*_):
            b.clearFocus()                  # or the space bar would press it again
            call()
        b.clicked.connect(click)
    return b


def ui_label(text, name="", wrap=False):
    w = QtWidgets.QLabel(text)
    if name:
        w.setObjectName(name)
    w.setWordWrap(wrap)
    w.setMinimumWidth(1)
    return w


def ui_small(text, tip, call=None):
    b = QtWidgets.QToolButton()
    b.setText(text)
    b.setToolTip(tip)
    b.setFocusPolicy(QtCore.Qt.NoFocus)
    b.setFixedSize(22, 22)
    if call:
        b.clicked.connect(lambda *_: call())
    return b


def ui_dot(color, size=12):
    pix = QtGui.QPixmap(size, size)
    pix.fill(QtCore.Qt.transparent)
    p = QtGui.QPainter(pix)
    p.setRenderHint(QtGui.QPainter.Antialiasing)
    p.setPen(QtCore.Qt.NoPen)
    p.setBrush(QtGui.QColor(color))
    p.drawEllipse(1, 1, size - 2, size - 2)
    p.end()
    return QtGui.QIcon(pix)


def ui_head(title, version, buttons=()):
    """Title bar with the colour menu. buttons: more small buttons on the right."""
    head = UiHead()
    head.setObjectName("uiHead")
    head.setAttribute(QtCore.Qt.WA_StyledBackground, True)
    row = QtWidgets.QHBoxLayout(head)
    row.setContentsMargins(9, 5, 5, 5)
    row.setSpacing(3)
    name = ui_label(title, "uiTitle")
    name.setSizePolicy(QtWidgets.QSizePolicy.Ignored, QtWidgets.QSizePolicy.Preferred)
    row.addWidget(name, 1)
    head.name, head.version = name, ui_label("v" + version, "uiDim")
    head.setToolTip("Version " + version)
    row.addWidget(head.version)
    colors = ui_small("\u25cf", "Colour of the tools")
    menu = QtWidgets.QMenu(colors)
    for label, value in UI_ACCENTS:
        menu.addAction(ui_dot(value), label).triggered.connect(lambda *_, n=label: ui_set_accent(n))
    colors.setMenu(menu)
    colors.setPopupMode(QtWidgets.QToolButton.InstantPopup)
    for b in (colors,) + tuple(buttons):
        row.addWidget(b)
    return head


def ui_foot(update):
    foot = QtWidgets.QWidget()
    row = QtWidgets.QHBoxLayout(foot)
    row.setContentsMargins(9, 2, 6, 6)
    row.addWidget(ui_label("by Muhammed Eren", "uiDim"), 1)
    # deferred: the update replaces this panel, never while its own button is still clicking
    row.addWidget(ui_button("UPDATE", lambda: utils.executeDeferred(update), "quiet", "Look for a newer version."))
    return foot

# ---- end of look ----


class PrecisionTransformLive:

    NAME = "PrecisionTransformLiveWorkspace"
    ROOT = "PrecisionTransformV2Root"

    def __init__(self):
        self.fields = []
        self.panel = None
        self.quit_job = None
        self.updating = False
        self.last_state = None

        self.timer = QtCore.QTimer()
        self.timer.setInterval(250)
        self.timer.timeout.connect(self.refresh)

        self.build()
        self.timer.start()
        self.refresh()

    def stop(self):
        """Take the panel down while Maya and Python are both alive."""
        self.timer.stop()
        job, self.quit_job = self.quit_job, None
        if job and cmds.scriptJob(exists=job):
            cmds.evalDeferred(lambda: cmds.scriptJob(exists=job) and cmds.scriptJob(kill=job, force=True))
        panel, self.panel = self.panel, None
        if panel is not None and isValid(panel):
            panel.hide()
            delete(panel)

    # ----------------------------
    # SELECTION
    # ----------------------------

    def selection(self):
        return cmds.ls(
            selection=True,
            long=True,
            flatten=True
        ) or []

    def selected_edges(self):
        return [
            item for item in self.selection()
            if ".e[" in item
        ]

    def raw_selection(self):
        # Ranges like vtx[0:9000] stay packed: much faster.
        return cmds.ls(selection=True, long=True) or []

    def top_objects(self, items):
        """Skip objects whose parent is selected too.

        They already move together with the parent.
        """
        chosen = set(items)
        result = []

        for item in items:
            parts = item.split("|")

            if not any(
                "|".join(parts[:i]) in chosen
                for i in range(2, len(parts))
            ):
                result.append(item)

        return result

    def component_count(self, items):
        total = 0

        for item in items:
            size = 1

            for part in item.split("[")[1:]:
                part = part.split("]")[0]

                if ":" in part:
                    first, last = part.split(":")[:2]

                    if first.isdigit() and last.isdigit():
                        size *= int(last) - int(first) + 1

            total += size

        return total

    def get_position(self, items=None):
        if items is None:
            items = self.raw_selection()

        if not items:
            return None

        components = [
            item for item in items if "." in item
        ]

        if components and len(components) != len(items):
            return None

        if components:
            verts = cmds.polyListComponentConversion(
                components,
                toVertex=True
            )

            if not verts:
                return None

            values = cmds.xform(
                verts,
                query=True,
                worldSpace=True,
                translation=True
            )

        else:
            values = []

            for obj in self.top_objects(items):
                values.extend(cmds.xform(
                    obj,
                    query=True,
                    worldSpace=True,
                    rotatePivot=True
                ))

        if not values:
            return None

        count = len(values) / 3.0

        return [
            sum(values[i::3]) / count
            for i in range(3)
        ]

    # ----------------------------
    # LIVE XYZ
    # ----------------------------

    def mode(self):
        """1 = absolute, 2 = offset"""
        return 1 if self.absolute.isChecked() else 2

    def is_editing(self):
        focus = QtWidgets.QApplication.focusWidget()

        if focus is None:
            return False

        for field in self.fields:
            if focus == field or field.isAncestorOf(focus):
                return True

        return False

    def set_values(self, values):
        self.updating = True

        try:
            for field, value in zip(
                self.fields, values
            ):
                field.show_value(value)
        finally:
            self.updating = False

    def refresh(self, *args):
        if self.updating:
            return

        if self.panel is None or not isValid(self.panel) or not (
            cmds.workspaceControl(self.NAME, exists=True)
        ):
            self.stop()
            return

        if self.is_editing():
            return

        try:
            selection = tuple(self.raw_selection())

            if self.mode() == 2:
                state = (selection, "offset")
                if state != self.last_state:
                    self.set_values([0, 0, 0])
                self.last_state = state
                return

            # Huge selections: read once, not four times a second.
            large = self.component_count(
                x for x in selection if "." in x
            ) > 2500

            if large and self.last_state and (
                self.last_state[0] == selection
            ):
                return

            position = self.get_position(list(selection))

            state = (
                selection,
                tuple(position) if position else None
            )

            if state != self.last_state:
                self.set_values(
                    position if position else [0, 0, 0]
                )
                self.last_state = state

        except Exception:
            pass

    def change_mode(self, *args):
        self.last_state = None
        self.set_values([0, 0, 0])
        self.refresh()

    def apply(self, axis, *args):
        if self.updating:
            return

        items = self.raw_selection()
        if not items:
            return

        opened = False

        try:
            current = self.get_position(items)
            if current is None:
                self.warning(
                    "Select only objects, or only polygon components."
                )
                return

            if "." not in items[0]:
                items = self.top_objects(items)

            value = self.fields[axis].value()

            if self.mode() == 1:
                delta = value - current[axis]
            else:
                delta = value

            if abs(delta) > 0.00000001:
                movement = [0.0, 0.0, 0.0]
                movement[axis] = delta

                cmds.undoInfo(openChunk=True)
                opened = True

                cmds.move(
                    movement[0],
                    movement[1],
                    movement[2],
                    *items,
                    relative=True,
                    worldSpace=True
                )

            self.last_state = None

        except Exception as exc:
            self.warning(str(exc))

        finally:
            if opened:
                cmds.undoInfo(closeChunk=True)

            if self.mode() == 2:
                self.set_values([0, 0, 0])
            else:
                self.refresh()

    # ----------------------------
    # UTILITY
    # ----------------------------

    def warning(self, message):
        cmds.warning(
            "Precision Transform: " + str(message)
        )

    def info(self, message):
        cmds.inViewMessage(
            amg=message,
            pos="topCenter",
            fade=True
        )

    def edge_mesh(self, edges):
        meshes = {
            item.split(".e[")[0]
            for item in edges
        }

        if len(meshes) != 1:
            raise ValueError(
                "Select edges from one mesh."
            )

        return list(meshes)[0]

    # ----------------------------
    # CONNECT
    # ----------------------------

    def connect_edges(self, *args):

        import maya.cmds as cmds

        edges = self.selected_edges()

        if len(edges) < 2:
            self.warning(
                "Connect: Select 2 or more parallel edges."
            )
            return

        try:
            mesh = self.edge_mesh(edges)
        except Exception as exc:
            self.warning(str(exc))
            return

        result = cmds.promptDialog(
            title="Precision Connect",
            message="Number of new edge loops:",
            button=["Connect", "Cancel"],
            defaultButton="Connect",
            cancelButton="Cancel",
            dismissString="Cancel",
            text="1"
        )

        if result != "Connect":
            return

        try:
            count = int(
                cmds.promptDialog(
                    query=True,
                    text=True
                ).strip()
            )

            if count < 1 or count > 100:
                raise ValueError(
                    "Enter a number between 1 and 100."
                )

        except Exception:
            self.warning(
                "Connect: Enter a valid number (1-100)."
            )
            return

        undo_open = False
        operation_error = None

        try:
            cmds.undoInfo(
                openChunk=True,
                chunkName="ME Connect"
            )
            undo_open = True

            cmds.select(edges, replace=True)

            # MULTI-LOOP CONNECT
            # Insert evenly spaced loops through
            # a compatible quad edge ring.

            try:
                cmds.polySplitRing(
                    splitType=2,
                    divisions=count,
                    insertWithEdgeFlow=False,
                    constructionHistory=True
                )

            except Exception:

                # Fallback:
                # Maya Connect Components supports
                # adjacent edge selections.
                # It creates a single connecting cut.

                if count != 1:
                    raise RuntimeError(
                        "Multiple loops require a "
                        "continuous quad edge ring."
                    )

                cmds.select(edges, replace=True)

                cmds.polyConnectComponents(
                    constructionHistory=True,
                    insertWithEdgeFlow=False
                )

        except Exception as exc:
            operation_error = exc

        finally:
            if undo_open:
                cmds.undoInfo(closeChunk=True)

        if operation_error is not None:

            # Roll back the unsuccessful operation.
            try:
                self._rollback_chunk("ME Connect")
            except Exception:
                pass

            self.warning(
                "Connect failed: " + str(operation_error)
            )
            return

        self.info(
            "Connect completed - {} division(s)".format(
                count
            )
        )

    # ----------------------------
    # SLICE / MULTI-CUT
    # ----------------------------

    def slice_tool(self, *args):

        import maya.mel as mel

        try:
            mel.eval("dR_multiCutTool;")

            self.info(
                "Multi-Cut active"
            )

        except Exception as exc:
            self.warning(
                "Multi-Cut: " + str(exc)
            )

    # ----------------------------
    # BRIDGE
    # ----------------------------


    # ----------------------------
    # MESH HELPERS (v1.0.1)
    # ----------------------------

    def _mesh_fn(self, node):
        """MFnMesh for one exact path (transform or shape)."""
        import maya.api.OpenMaya as om

        if cmds.nodeType(node) != "mesh":
            shapes = cmds.listRelatives(
                node,
                shapes=True,
                noIntermediate=True,
                fullPath=True,
                type="mesh"
            ) or []

            if len(shapes) != 1:
                raise RuntimeError("Expected one mesh shape.")

            node = shapes[0]

        sel = om.MSelectionList()
        sel.add(node)
        return om.MFnMesh(sel.getDagPath(0))

    def _mesh_transform(self, node):
        node = cmds.ls(node, long=True)[0]

        if cmds.nodeType(node) == "mesh":
            return cmds.listRelatives(
                node, parent=True, fullPath=True
            )[0]

        return node

    def _is_shared(self, node):
        """True if the DAG node itself has several parents."""
        import maya.api.OpenMaya as om

        sel = om.MSelectionList()
        sel.add(node)
        return om.MFnDagNode(sel.getDagPath(0)).parentCount() > 1

    def _shared_levels(self, node):
        """Instanced nodes on the path, from the top down."""
        parts = node.split("|")[1:]

        return [
            path for path in (
                "|" + "|".join(parts[:i + 1])
                for i in range(len(parts))
            )
            if self._is_shared(path)
        ]

    def _is_instanced(self, node):
        shapes = cmds.listRelatives(
            node, shapes=True, fullPath=True
        ) or []

        return bool(self._shared_levels(node)) or any(
            self._is_shared(s) for s in shapes
        )

    def _split_transform(self, path):
        """Give this path its own copy of a shared transform."""
        name = path.rsplit("|", 1)[1]
        copy = cmds.duplicate(path, returnRootsOnly=True)[0]
        copy = cmds.ls(copy, long=True)[0]
        cmds.parent(path, removeObject=True)
        cmds.rename(copy, name)

    def _split_shapes(self, node):
        """Give this transform its own shapes.

        The transform itself stays, so its name, animation,
        layers and children are kept.
        """
        shapes = cmds.listRelatives(
            node, shapes=True, fullPath=True
        ) or []

        shared = [
            i for i, s in enumerate(shapes) if self._is_shared(s)
        ]

        if not shared:
            return False

        copy = cmds.duplicate(node, returnRootsOnly=True)[0]
        copy = cmds.ls(copy, long=True)[0]

        new_shapes = cmds.listRelatives(
            copy, shapes=True, fullPath=True
        ) or []

        # Unused history shapes may be dropped by duplicate.
        visible = [
            i for i in shared
            if not cmds.getAttr(shapes[i] + ".intermediateObject")
        ]

        new_visible = [
            s for s in new_shapes
            if not cmds.getAttr(s + ".intermediateObject")
        ]

        all_visible = [
            i for i, s in enumerate(shapes)
            if not cmds.getAttr(s + ".intermediateObject")
        ]

        if len(new_visible) != len(all_visible):
            raise RuntimeError("Instance shape copy failed.")

        pairs = [
            (shapes[i], new_visible[all_visible.index(i)])
            for i in visible
        ]

        for old, new in pairs:
            name = old.rsplit("|", 1)[1]
            cmds.parent(old, shape=True, removeObject=True)
            moved = cmds.parent(
                new, node, shape=True, relative=True
            )[0]
            cmds.rename(
                cmds.ls(node + "|" + moved.rsplit("|", 1)[-1],
                        long=True)[0],
                name
            )

        # Shared history shapes are not needed by the copy.
        for i in shared:
            if i not in visible and cmds.objExists(shapes[i]):
                cmds.parent(
                    shapes[i], shape=True, removeObject=True
                )

        cmds.delete(copy)
        return True

    def _make_unique(self, node):
        """Turn one instance (and everything below) into objects."""
        changed = False

        while True:
            levels = self._shared_levels(node)

            if not levels:
                break

            self._split_transform(levels[0])
            changed = True

        if self._split_shapes(node):
            changed = True

        for child in cmds.listRelatives(
            node, children=True, fullPath=True, type="transform"
        ) or []:
            if self._make_unique(child):
                changed = True

        return changed

    def _rollback_chunk(self, chunk):
        # Only undo our own step, never the user's work.
        if cmds.undoInfo(query=True, undoName=True) == chunk:
            cmds.undo()

    def instance_to_object(self, *args):
        nodes = cmds.ls(
            selection=True, objectsOnly=True, long=True
        ) or []

        nodes = list(dict.fromkeys(
            self._mesh_transform(n) for n in nodes
            if cmds.objectType(n, isAType="dagNode")
        ))

        nodes = [
            n for n in nodes
            if not any(
                n.startswith(o + "|") for o in nodes if o != n
            )
        ]

        if not nodes:
            self.warning("Select instanced objects first.")
            return

        import uuid

        chunk = "ME Instance " + uuid.uuid4().hex[:8]
        error = None
        count = 0

        cmds.undoInfo(openChunk=True, chunkName=chunk)

        try:
            for node in nodes:
                if self._make_unique(node):
                    count += 1

            cmds.select(nodes, replace=True)

        except Exception as exc:
            error = exc

        finally:
            cmds.undoInfo(closeChunk=True)

        if error is not None:
            self._rollback_chunk(chunk)
            self.warning("Instance to Object: " + str(error))
        elif count:
            self.info(
                "{} instance(s) converted to objects".format(count)
            )
        else:
            self.warning("Selection has no instances.")

    # ----------------------------
    # BRIDGE (v1.0.1)
    # ----------------------------

    def bridge_edges(self, *args):
        import uuid

        sel = cmds.ls(
            selection=True, flatten=True, long=True
        ) or []

        kind = ".f[" if sel and ".f[" in sel[0] else ".e["

        if not sel or any(kind not in x for x in sel):
            self.warning(
                "Bridge: Select two face groups, "
                "or two sets of border edges."
            )
            return

        if not cmds.undoInfo(query=True, state=True):
            self.warning("Enable Undo first.")
            return

        groups = {}

        for item in sel:
            obj, index = item.rsplit(kind, 1)
            groups.setdefault(
                obj, []
            ).append(int(index[:-1]))

        groups = {
            self._mesh_transform(obj): ids
            for obj, ids in groups.items()
        }

        if len(groups) > 2:
            self.warning("Bridge: Select parts of two objects at most.")
            return

        combine = len(groups) == 2
        unique = combine

        if combine:
            if cmds.confirmDialog(
                title="Precision Bridge",
                message=(
                    "The selection is on two objects.\n"
                    "Combine them into one object and bridge?"
                ),
                button=["Combine", "Cancel"],
                defaultButton="Combine",
                cancelButton="Cancel",
                dismissString="Cancel"
            ) != "Combine":
                return

        elif self._is_instanced(next(iter(groups))):
            answer = cmds.confirmDialog(
                title="Precision Bridge",
                message=(
                    "This object is an instance.\n"
                    "Bridge will change ALL copies."
                ),
                button=["Make Unique", "Change All", "Cancel"],
                defaultButton="Make Unique",
                cancelButton="Cancel",
                dismissString="Cancel"
            )

            if answer not in ("Make Unique", "Change All"):
                return

            unique = answer == "Make Unique"

        if kind == ".f[":
            # Exact hole method first, then the general one.
            methods = [self._bridge_hole, self._bridge_loops]
        else:
            methods = [self._bridge_loops]

        error = None

        for method in methods:
            error = None
            chunk = "ME Bridge " + uuid.uuid4().hex[:8]
            cmds.undoInfo(openChunk=True, chunkName=chunk)

            try:
                if unique:
                    for obj in groups:
                        self._make_unique(obj)

                if combine:
                    mesh, ids = self._combine_for_bridge(
                        groups, kind
                    )
                else:
                    mesh, ids = next(iter(groups.items()))

                material = self._face_material(
                    mesh, ids[0] if kind == ".f[" else 0
                )

                count = method(mesh, ids, kind)
                self._fill_material(mesh, material)
                cmds.select(mesh, replace=True)

            except Exception as exc:
                error = exc

            finally:
                cmds.undoInfo(closeChunk=True)

            if error is None:
                self.info(
                    "Bridge: {} pair(s) completed".format(count)
                )
                return

            self._rollback_chunk(chunk)

            # Undo restores the mesh; restore the selection too.
            try:
                cmds.select(sel, replace=True)
            except Exception:
                pass

        self.warning("Bridge: " + str(error))

    def _combine_for_bridge(self, groups, kind):
        offset = 0
        ids = []

        for obj, indices in groups.items():
            if cmds.listRelatives(
                obj, children=True, type="transform"
            ):
                raise RuntimeError(
                    "Unparent child objects before combining."
                )

            ids.extend(i + offset for i in indices)

            fn = self._mesh_fn(obj)
            offset += (
                fn.numPolygons if kind == ".f[" else fn.numEdges
            )

        first = next(iter(groups))
        parent, name = first.rsplit("|", 1)

        # Maya deletes a group that becomes empty: hold it open.
        holder = None

        if parent:
            holder = cmds.ls(cmds.createNode(
                "transform", parent=parent, skipSelect=True
            ), long=True)[0]

        mesh = cmds.polyUnite(
            *groups, constructionHistory=False
        )[0]

        if holder:
            mesh = cmds.parent(mesh, parent)[0]
            cmds.delete(holder)

        if not cmds.objExists(first):
            mesh = cmds.rename(mesh, name)

        return cmds.ls(mesh, long=True)[0], ids

    def _face_material(self, mesh, face):
        fn = self._mesh_fn(mesh)
        groups = _face_groups(fn.dagPath(), fn.numPolygons)
        return groups[face] if face < len(groups) else None

    def _fill_material(self, mesh, material):
        """Faces made by Bridge must not stay without material."""
        if not material:
            return

        fn = self._mesh_fn(mesh)
        groups = _face_groups(fn.dagPath(), fn.numPolygons)

        missing = [
            "{}.f[{}]".format(fn.fullPathName(), i)
            for i, group in enumerate(groups) if group is None
        ]

        if missing:
            cmds.sets(missing, edit=True, forceElement=material)

    def _bridge_loops(self, mesh, ids, kind):
        """Connect openings of any size, shape or direction."""
        import math
        import maya.api.OpenMaya as om

        def read():
            fn = self._mesh_fn(mesh)
            counts, flat = fn.getVertices()
            polys = []
            at = 0

            for n in counts:
                polys.append(list(flat[at:at + n]))
                at += n

            return fn, fn.getPoints(om.MSpace.kWorld), polys

        def sides(loop):
            return [
                (v, loop[(i + 1) % len(loop)])
                for i, v in enumerate(loop)
            ]

        def problems(polys):
            """Edges used twice in one direction (bad topology)."""
            seen = {}

            for loop in polys:
                for side in sides(loop):
                    seen[side] = seen.get(side, 0) + 1

            return sum(n - 1 for n in seen.values() if n > 1)

        def chain(directed):
            """Directed edges -> [(vertices, closed)]."""
            after = dict(directed)

            if len(after) != len(directed) or len(
                set(after.values())
            ) != len(directed):
                raise RuntimeError(
                    "The selection touches itself at a corner."
                )

            result = []

            while after:
                ends = set(after.values())
                start = next(
                    (v for v in after if v not in ends),
                    next(iter(after))
                )
                line = [start]
                v = after.pop(start)

                while v != start:
                    line.append(v)
                    if v not in after:
                        break
                    v = after.pop(v)

                result.append((line, v == start))

            return result

        fn, pts, polys = read()
        loops = []
        remove = set()

        if kind == ".f[":
            remove = set(ids)
            by_edge = {}

            for fid in remove:
                for a, b in sides(polys[fid]):
                    by_edge.setdefault(
                        (min(a, b), max(a, b)), []
                    ).append(fid)

            left = set(remove)

            while left:
                stack = [left.pop()]
                island = []

                while stack:
                    fid = stack.pop()
                    island.append(fid)

                    for a, b in sides(polys[fid]):
                        for other in by_edge[(min(a, b), max(a, b))]:
                            if other in left:
                                left.remove(other)
                                stack.append(other)

                directed = {
                    s for f in island for s in sides(polys[f])
                }

                outline = chain([
                    s for s in directed
                    if (s[1], s[0]) not in directed
                ])

                if len(outline) != 1 or not outline[0][1]:
                    raise RuntimeError(
                        "Each face group must have one outline "
                        "(no hole inside it)."
                    )

                loops.append(outline[0][0])

            used = {
                v for i, p in enumerate(polys)
                if i not in remove for v in p
            }

            if not all(v in used for l in loops for v in l):
                raise RuntimeError(
                    "Selected faces are at an open end of the mesh. "
                    "Select the border edges instead."
                )

        else:
            directed = {s for p in polys for s in sides(p)}
            wanted = []

            for eid in ids:
                a, b = fn.getEdgeVertices(eid)

                if (a, b) in directed and (b, a) not in directed:
                    wanted.append((b, a))
                elif (b, a) in directed and (a, b) not in directed:
                    wanted.append((a, b))
                else:
                    raise RuntimeError(
                        "Edge bridge needs open border edges. "
                        "Select faces to bridge closed surfaces."
                    )

            chains = chain(wanted)

            if len(chains) == 2:
                counts = [
                    len(l) if closed else len(l) - 1
                    for l, closed in chains
                ]

                if counts[0] != counts[1]:
                    raise RuntimeError(
                        "Edge counts differ: {} and {}. "
                        "Make both sides equal.".format(*counts)
                    )

            if not all(closed for _, closed in chains):
                before = fn.numPolygons

                try:
                    cmds.polyBridgeEdge(
                        *["{}.e[{}]".format(mesh, i) for i in ids],
                        divisions=0,
                        constructionHistory=True
                    )
                except Exception:
                    raise RuntimeError(
                        "Maya cannot bridge these edges. Select "
                        "two border rows with equal edge counts."
                    )

                if self._mesh_fn(mesh).numPolygons <= before:
                    raise RuntimeError("No faces were created.")

                return 1

            loops = [l for l, _ in chains]

        if len(loops) < 2 or len(loops) % 2:
            raise RuntimeError(
                "Found {} separate opening(s). Select them in "
                "pairs that do not touch.".format(len(loops))
            )

        # ---------------------------------
        # PAIR OPENINGS
        # ---------------------------------

        def center(loop):
            total = om.MVector()
            for v in loop:
                total += om.MVector(pts[v])
            return total / len(loop)

        def normal(loop):
            total = om.MVector()
            c = center(loop)
            for a, b in sides(loop):
                total += (
                    (om.MVector(pts[a]) - c)
                    ^ (om.MVector(pts[b]) - c)
                )
            if total.length() < 1e-12:
                raise RuntimeError("An opening has no area.")
            return total.normal()

        centers = [center(l) for l in loops]
        normals = [normal(l) for l in loops]

        def score(i, j):
            # Near openings that look in opposite directions.
            return (centers[i] - centers[j]).length() * (
                2.0 + normals[i] * normals[j]
            )

        best = [
            min(
                (j for j in range(len(loops)) if j != i),
                key=lambda j: score(i, j)
            )
            for i in range(len(loops))
        ]

        if any(best[best[i]] != i for i in range(len(loops))):
            raise RuntimeError(
                "Cannot tell which openings belong together. "
                "Bridge two at a time."
            )

        quads = []
        pairs = [(i, j) for i, j in enumerate(best) if i < j]

        for i, j in pairs:
            a, b = loops[i], loops[j]
            n = len(a)

            if len(b) != n:
                raise RuntimeError(
                    "Edge counts differ: {} and {}. "
                    "Make both openings equal.".format(n, len(b))
                )

            # Turn A to face B, so the bridge does not twist.
            target = normals[j] * -1.0
            dot = max(-1.0, min(1.0, normals[i] * target))
            axis = normals[i] ^ target

            if axis.length() < 1e-4:
                axis = normals[i] ^ (centers[j] - centers[i])

                if axis.length() < 1e-6:
                    axis = normals[i] ^ (
                        om.MVector(pts[a[0]]) - centers[i]
                    )

            turn = om.MQuaternion(math.acos(dot), axis.normal())

            pa = [
                (om.MVector(pts[v]) - centers[i]).rotateBy(turn)
                for v in a
            ]
            pb = [om.MVector(pts[v]) - centers[j] for v in b]

            def cost(shift):
                return sum(
                    (pa[k] - pb[(shift - k) % n]) *
                    (pa[k] - pb[(shift - k) % n])
                    for k in range(n)
                )

            shift = min(range(n), key=cost)

            for k in range(n):
                quads.append([
                    a[k],
                    a[(k + 1) % n],
                    b[(shift - k - 1) % n],
                    b[(shift - k) % n]
                ])

        # ---------------------------------
        # APPLY
        # ---------------------------------

        bad_before = problems(polys)
        kept = len(polys) - len(remove)

        if remove:
            used_before = {v for p in polys for v in p}
            gone = sorted(used_before - used)

            cmds.polyDelFacet(
                *["{}.f[{}]".format(mesh, i) for i in sorted(remove)],
                constructionHistory=True
            )

            import bisect

            _, new_pts, _ = read()
            renumber = {}

            for v in {v for q in quads for v in q}:
                w = v - bisect.bisect_left(gone, v)

                if w >= len(new_pts) or (
                    om.MVector(new_pts[w]) - om.MVector(pts[v])
                ).length() > 1e-4:
                    raise RuntimeError("Vertex tracking failed.")

                renumber[v] = w

            quads = [[renumber[v] for v in q] for q in quads]

        for quad in quads:
            cmds.select(mesh, replace=True)
            cmds.polyAppendVertex(
                append=quad,
                texture=1,
                constructionHistory=True
            )

        _, _, final = read()

        if len(final) != kept + len(quads):
            raise RuntimeError("Some faces could not be created.")

        if problems(final) > bad_before:
            raise RuntimeError(
                "These faces would overlap existing geometry."
            )

        return len(pairs)

    def _bridge_hole(self, mesh, ids, kind):
        """Exact method: cut holes through a closed solid."""
        import maya.api.OpenMaya as om
        from collections import Counter, defaultdict

        def read_mesh():
            shapes = cmds.listRelatives(
                mesh,
                shapes=True,
                noIntermediate=True,
                fullPath=True,
                type="mesh"
            ) or []

            if len(shapes) != 1:
                raise RuntimeError(
                    "Expected one mesh shape."
                )

            s = om.MSelectionList()
            s.add(shapes[0])
            fn = om.MFnMesh(s.getDagPath(0))

            pts = fn.getPoints(om.MSpace.kWorld)

            polys = [
                list(fn.getPolygonVertices(i))
                for i in range(fn.numPolygons)
            ]

            return fn, pts, polys

        def key(p):
            return (
                round(p.x, 6),
                round(p.y, 6),
                round(p.z, 6)
            )

        def signature(loop):
            return tuple(sorted(loop))

        def canonical(loop):
            return min(
                tuple(loop[i:] + loop[:i])
                for i in range(len(loop))
            )

        def opposite(a, b):
            return canonical(a) == canonical(
                list(reversed(b))
            )

        def validate(loops):

            usage = defaultdict(list)
            signatures = set()

            for loop in loops:

                if len(set(loop)) != len(loop):
                    raise RuntimeError(
                        "Degenerate polygon."
                    )

                sig = signature(loop)

                if sig in signatures:
                    raise RuntimeError(
                        "Overlapping polygon detected."
                    )

                signatures.add(sig)

                for i, v in enumerate(loop):
                    w = loop[(i + 1) % len(loop)]
                    e = tuple(sorted((v, w)))
                    usage[e].append((v, w))

            for entries in usage.values():

                if len(entries) != 2:
                    raise RuntimeError(
                        "Result would contain open or "
                        "non-manifold edges."
                    )

                a, b = entries

                if a != (b[1], b[0]):
                    raise RuntimeError(
                        "Inconsistent polygon winding."
                    )

        fn, pts, polys = read_mesh()

        point_keys = [key(p) for p in pts]

        # Avoid ambiguous vertex tracking.
        if len(set(point_keys)) != len(point_keys):
            raise RuntimeError(
                "Coincident vertices found. "
                "Run Mesh Check first."
            )

        # Face mode expects a closed solid.
        validate(polys)

        data = {}

        for fid in ids:

            loop = polys[fid]

            if len(loop) != 4:
                raise RuntimeError(
                    "Bridge V6 expects quad faces."
                )

            center = om.MVector(
                sum(pts[v].x for v in loop) / 4,
                sum(pts[v].y for v in loop) / 4,
                sum(pts[v].z for v in loop) / 4
            )

            normal = fn.getPolygonNormal(
                fid, om.MSpace.kWorld
            ).normal()

            data[fid] = (loop, center, normal)

        # -------------------------------------
        # MATCH OPPOSITE FACE LOOPS
        # -------------------------------------

        candidates = defaultdict(list)

        for i, fa in enumerate(ids):

            a, ca, na = data[fa]

            for fb in ids[i + 1:]:

                b, cb, nb = data[fb]

                if na * nb > -0.95:
                    continue

                if set(a) & set(b):
                    continue

                delta = cb - ca

                # Both surfaces must face outward.
                if delta * na >= -0.000001:
                    continue

                lateral = (
                    delta - na * (delta * na)
                ).length()

                shortest = min(
                    (pts[a[k]] -
                     pts[a[(k+1) % 4]]).length()
                    for k in range(4)
                )

                tolerance = max(
                    0.00001, shortest * 0.02
                )

                if lateral > tolerance:
                    continue

                reverse_b = list(reversed(b))
                options = []

                for shift in range(4):

                    aligned = (
                        reverse_b[shift:] +
                        reverse_b[:shift]
                    )

                    error = max(
                        (pts[vb] - pts[va] - delta)
                        .length()
                        for va, vb in zip(a, aligned)
                    )

                    options.append((error, aligned))

                error, aligned = min(
                    options, key=lambda x: x[0]
                )

                if error > tolerance:
                    continue

                candidates[fa].append(
                    (fb, a, aligned)
                )

                candidates[fb].append(
                    (fa, aligned, a)
                )

        pairs = []
        used = set()

        for fid in ids:

            if fid in used:
                continue

            matches = candidates[fid]

            if len(matches) != 1:
                raise RuntimeError(
                    "Missing or ambiguous face pair."
                )

            other, a, b = matches[0]

            if len(candidates[other]) != 1:
                raise RuntimeError(
                    "Ambiguous opposite face."
                )

            pairs.append((a, b))
            used.update((fid, other))

        # -------------------------------------
        # PLAN NEW TOPOLOGY BEFORE EDITING
        # -------------------------------------

        remove = set(ids)
        pending = {}

        for a, b in pairs:

            for i in range(4):

                j = (i + 1) % 4

                quad = [
                    a[i], a[j], b[j], b[i]
                ]

                sig = signature(quad)

                # Adjacent selected holes share
                # an internal wall. Cancel it.

                if sig in pending:

                    if not opposite(
                        pending[sig], quad
                    ):
                        raise RuntimeError(
                            "Conflicting bridge faces."
                        )

                    del pending[sig]

                else:
                    pending[sig] = quad

        # Remove matching existing inner walls
        # instead of creating duplicate surfaces.

        existing = {
            signature(loop): fid
            for fid, loop in enumerate(polys)
            if fid not in remove
        }

        for sig, quad in list(pending.items()):

            if sig not in existing:
                continue

            fid = existing[sig]

            if not opposite(polys[fid], quad):
                raise RuntimeError(
                    "Existing wall orientation conflict."
                )

            remove.add(fid)
            del pending[sig]

        retained = [
            loop for fid, loop in enumerate(polys)
            if fid not in remove
        ]

        planned = retained + list(pending.values())

        # Validate all planned connections
        # before modifying the actual mesh.

        validate(planned)

        retained_vertices = {
            v for loop in retained for v in loop
        }

        required_vertices = {
            v for loop in pending.values()
            for v in loop
        }

        if not required_vertices.issubset(
            retained_vertices
        ):
            raise RuntimeError(
                "Required vertices would disappear."
            )

        expected = Counter(
            canonical([point_keys[v] for v in loop])
            for loop in planned
        )

        new_quads = [
            [point_keys[v] for v in loop]
            for loop in pending.values()
        ]

        remove_faces = [
            "{}.f[{}]".format(mesh, fid)
            for fid in sorted(remove)
        ]

        cmds.polyDelFacet(
            *remove_faces,
            constructionHistory=True
        )

        for quad in new_quads:

            fn, pts, current_polys = read_mesh()

            lookup = {}

            for vid, p in enumerate(pts):

                k = key(p)

                if k in lookup:
                    raise RuntimeError(
                        "Ambiguous vertex position."
                    )

                lookup[k] = vid

            vertex_ids = [
                lookup[k] for k in quad
            ]

            cmds.select(mesh, replace=True)

            cmds.polyAppendVertex(
                append=vertex_ids,
                texture=1,
                constructionHistory=True
            )

        fn, pts, final_polys = read_mesh()

        validate(final_polys)

        actual = Counter(
            canonical([key(pts[v]) for v in loop])
            for loop in final_polys
        )

        if actual != expected:
            raise RuntimeError(
                "Result differs from planned topology."
            )

        cmds.select(mesh, replace=True)

        return len(pairs)


    # ----------------------------
    # EDGES TO CURVE
    # ----------------------------


    def edges_to_curve(self, *args):

        edges = self.selected_edges()

        if not edges:
            self.warning(
                "Select connected polygon edges."
            )
            return

        cmds.undoInfo(
            openChunk=True,
            chunkName="ME Edge to Curve"
        )

        try:

            self.edge_mesh(edges)

            cmds.select(
                edges,
                replace=True
            )

            # Maya reads the active edge selection.
            # Do not pass the edge list as an argument.

            result = cmds.polyToCurve(
                form=0,
                degree=1,
                constructionHistory=False
            )

            if not result:
                raise RuntimeError(
                    "Curve creation failed."
                )

            curve = result[0]

            # Clean construction history.

            cmds.delete(
                curve,
                constructionHistory=True
            )

            # Center pivot without changing curve shape.

            cmds.xform(
                curve,
                centerPivots=True
            )

            # Rename for organized scene hierarchy.

            curve = cmds.rename(
                curve,
                "ME_Path_CRV#"
            )

            cmds.select(
                curve,
                replace=True
            )

            self.info(
                "Clean NURBS curve created"
            )

        except Exception as exc:

            self.warning(
                "Edge to Curve failed: " + str(exc)
            )

        finally:
            cmds.undoInfo(closeChunk=True)

    # ----------------------------
    # UI
    # ----------------------------

    def duplicate_faces(self, *args):
        import re

        selection = cmds.ls(
            selection=True,
            flatten=True,
            long=True
        ) or []

        faces = [
            x for x in selection if ".f[" in x
        ]

        if not faces:
            self.warning(
                "Duplicate Face: Select polygon faces."
            )
            return

        meshes = {
            x.split(".f[")[0] for x in faces
        }

        if len(meshes) != 1:
            self.warning(
                "Select faces from one mesh."
            )
            return

        mesh = next(iter(meshes))

        try:
            selected_ids = set()

            for face in faces:
                match = re.search(
                    r"\.f\[(\d+)\]$",
                    face
                )

                if not match:
                    raise ValueError(
                        "Invalid face selection."
                    )

                selected_ids.add(
                    int(match.group(1))
                )

            face_count = cmds.polyEvaluate(
                mesh, face=True
            )

            if not selected_ids:
                return

            if max(selected_ids) >= face_count:
                raise ValueError(
                    "Face index is out of range."
                )

        except Exception as exc:
            self.warning(str(exc))
            return

        opened = False
        error = None
        new_mesh = None

        try:
            cmds.undoInfo(
                openChunk=True,
                chunkName="ME Duplicate Face"
            )
            opened = True

            # Duplicate the complete source mesh.
            # The original remains untouched.
            new_mesh = cmds.duplicate(
                mesh,
                returnRootsOnly=True
            )[0]

            # Copy only this mesh, not the objects under it.
            children = cmds.listRelatives(
                new_mesh,
                children=True,
                fullPath=True,
                type="transform"
            )

            if children:
                cmds.delete(children)

            # Remove every face not selected.
            unwanted = sorted(
                set(range(face_count)) - selected_ids
            )

            # Group consecutive indices for speed.
            ranges = []

            if unwanted:
                start = previous = unwanted[0]

                for index in unwanted[1:]:
                    if index == previous + 1:
                        previous = index
                    else:
                        ranges.append(
                            (start, previous)
                        )
                        start = previous = index

                ranges.append(
                    (start, previous)
                )

            components = []

            for start, end in ranges:
                if start == end:
                    suffix = ".f[{}]".format(start)
                else:
                    suffix = ".f[{}:{}]".format(
                        start, end
                    )

                components.append(
                    new_mesh + suffix
                )

            if components:
                cmds.polyDelFacet(
                    components,
                    constructionHistory=False
                )

            # Clean history on the new mesh.
            cmds.delete(
                new_mesh,
                constructionHistory=True
            )

            # Center pivot without moving geometry.
            cmds.xform(
                new_mesh,
                centerPivots=True
            )

            new_mesh = cmds.rename(
                new_mesh,
                "ME_DuplicateFace#"
            )

            cmds.select(
                new_mesh,
                replace=True
            )

        except Exception as exc:
            error = exc

        finally:
            if opened:
                cmds.undoInfo(closeChunk=True)

        if error is not None:
            try:
                self._rollback_chunk("ME Duplicate Face")
            except Exception:
                pass

            self.warning(
                "Duplicate Face: " + str(error)
            )
        else:
            self.info(
                "Duplicate Face created"
            )

    def smart_extrude(self, *args):
        import maya.cmds as cmds
        import maya.mel as mel

        faces = cmds.filterExpand(
            selectionMask=34,
            expand=True
        ) or []

        if not faces:
            self.warning("Select polygon faces first.")
            return

        try:

            # Find Maya's native interactive
            # Smart Extrude runtime command.

            names = [
                "SmartExtrude",
                "PolySmartExtrude",
                "SmartExtrudeTool"
            ]

            defaults = cmds.runTimeCommand(
                query=True,
                defaultCommandArray=True
            ) or []

            for name in defaults:

                label = cmds.runTimeCommand(
                    name, q=True, label=True
                ) or ""

                if label.strip().lower() == "smart extrude":
                    names.append(name)

            for name in dict.fromkeys(names):

                if cmds.runTimeCommand(
                    name, exists=True
                ):
                    mel.eval(name + ";")
                    self.info("Smart Extrude active")
                    return

            self.warning(
                "Native command not found. "
                "Use Edit Mesh > Smart Extrude."
            )

        except Exception as exc:
            self.warning(
                "Smart Extrude: " + str(exc)
            )

    def mesh_check(self, *args):
        import maya.cmds as cmds
        import maya.api.OpenMaya as om
        from collections import Counter

        objects = cmds.ls(
            sl=True,
            objectsOnly=True,
            long=True
        ) or []

        if not objects:
            self.warning("Select mesh objects first.")
            return

        shapes = []

        for obj in objects:

            if cmds.nodeType(obj) == "mesh":
                shapes.append(obj)
            else:
                shapes.extend(
                    cmds.listRelatives(
                        obj,
                        shapes=True,
                        noIntermediate=True,
                        fullPath=True,
                        type="mesh"
                    ) or []
                )

        shapes = list(dict.fromkeys(shapes))

        if not shapes:
            self.warning("No polygon mesh selected.")
            return

        report = []

        for shape in shapes:

            sl = om.MSelectionList()
            sl.add(shape)
            dag = sl.getDagPath(0)

            fn = om.MFnMesh(dag)
            pts = fn.getPoints(om.MSpace.kWorld)

            border = 0
            nonmanifold = 0
            zero_edges = 0

            it = om.MItMeshEdge(dag)

            while not it.isDone():

                if it.onBoundary():
                    border += 1

                if len(it.getConnectedFaces()) > 2:
                    nonmanifold += 1

                if (
                    pts[it.vertexId(0)] -
                    pts[it.vertexId(1)]
                ).length() < 0.000001:
                    zero_edges += 1

                it.next()

            zero_faces = 0
            ngons = []
            triangles = 0
            signatures = Counter()

            it = om.MItMeshPolygon(dag)

            while not it.isDone():

                if it.getArea(
                    om.MSpace.kWorld
                ) < 0.00000001:
                    zero_faces += 1

                keys = []
                face_verts = it.getVertices()

                if len(face_verts) > 4:
                    ngons.append(it.index())
                elif len(face_verts) == 3:
                    triangles += 1

                for vid in face_verts:

                    p = pts[vid]

                    keys.append((
                        round(p.x, 6),
                        round(p.y, 6),
                        round(p.z, 6)
                    ))

                signatures[tuple(sorted(keys))] += 1

                it.next()

            overlap = sum(
                count - 1
                for count in signatures.values()
                if count > 1
            )

            lamina = cmds.polyInfo(
                shape, laminaFaces=True
            ) or []

            nm_vertices = cmds.polyInfo(
                shape, nonManifoldVertices=True
            ) or []

            if ngons:
                print("{} n-gon faces: {}".format(
                    shape.split("|")[-1],
                    ", ".join("f[{}]".format(i) for i in ngons)
                ))

            report.extend([
                shape.split("|")[-1],
                "Faces: {}".format(fn.numPolygons),
                "N-gons (5+ sides): {}".format(len(ngons)),
                "Triangles: {}".format(triangles),
                "Open borders: {}".format(border),
                "Non-manifold edges: {}".format(
                    nonmanifold
                ),
                "Non-manifold vertex reports: {}".format(
                    len(nm_vertices)
                ),
                "Lamina reports: {}".format(len(lamina)),
                "Coincident faces: {}".format(overlap),
                "Zero area faces: {}".format(zero_faces),
                "Zero length edges: {}".format(zero_edges),
                ""
            ])

        message = chr(10).join(report)

        print(message)

        cmds.confirmDialog(
            title="ME Mesh Check",
            message=message,
            button=["OK"]
        )

    def uv_editor(self, *args):
        import maya.mel as mel
        try:
            mel.eval("TextureViewWindow;")
        except Exception as exc:
            self.warning("UV Editor: " + str(exc))




    def _me_uv_action_original(self, action, *args):
        import maya.mel as mel

        selection = cmds.ls(
            sl=True, long=True
        ) or []

        if not selection:
            self.warning("Select UVs or mesh components.")
            return

        try:

            # CUT AND SEW

            if action in ("cut", "sew"):

                edges = cmds.filterExpand(
                    selectionMask=32,
                    expand=True
                ) or []

                if not edges:
                    self.warning("Select polygon edges.")
                    return

                if action == "cut":
                    cmds.polyMapCut(
                        edges,
                        constructionHistory=True
                    )
                else:
                    cmds.polyMapSewMove(
                        edges,
                        constructionHistory=True
                    )

                return

            # TEXEL DENSITY

            if action in ("density_get", "density_set"):

                mel.eval("TextureViewWindow;")

                commands = {
                    "density_get":
                        "uvTkDoGetTexelDensity;",
                    "density_set":
                        "uvTkDoSetTexelDensity;"
                }

                mel.eval(commands[action])
                return

            # OPERATIONS THAT CHANGE UV PLACEMENT

            if action in ("layout", "stack"):

                message = (
                    "Pack selected shells into 0-1 space?"
                    if action == "layout"
                    else "Create intentional UV overlap?"
                )

                answer = cmds.confirmDialog(
                    title="Precision UV Tools",
                    message=message,
                    button=["Continue", "Cancel"],
                    defaultButton="Continue",
                    cancelButton="Cancel",
                    dismissString="Cancel"
                )

                if answer != "Continue":
                    return

            uvs = cmds.polyListComponentConversion(
                selection, toUV=True
            ) or []

            if not uvs:
                self.warning("No UVs found.")
                return

            cmds.select(uvs, replace=True)

            if action == "unfold":

                cmds.u3dUnfold(
                    ite=1,
                    p=0,
                    bi=1,
                    tf=1,
                    ms=128,
                    rs=0
                )

            elif action == "straighten":

                mel.eval(
                    'texStraightenUVs "UV" 30;'
                )

            elif action == "orient":

                mel.eval("texOrientShells;")

            elif action == "stack":

                mel.eval("texStackShells {};")

            elif action == "layout":

                cmds.u3dLayout(
                    res=1024,
                    spc=0.004,
                    mar=0.004,
                    scl=0,
                    rst=90
                )

            self.info(
                "UV " + action.upper() + " completed"
            )

        except Exception as exc:
            self.warning(
                "UV " + action + ": " + str(exc)
            )

    def me_uv_panel(self):
        import maya.cmds as cmds

        for panel in cmds.getPanel(
            scriptType="polyTexturePlacementPanel"
        ) or []:

            if cmds.textureWindow(panel, exists=True):
                return panel

        raise RuntimeError(
            "Open UV Editor once to initialize Maya UV tools."
        )


    def me_checker_grid_size(self):

        import maya.cmds as cmds

        key = "ME_CheckerGridSize"

        value = (
            cmds.optionVar(q=key)
            if cmds.optionVar(exists=key)
            else 64
        )

        return value if value in (
            8, 16, 32, 64, 128
        ) else 64

    def me_checker_image(self, cells=None):

        import os
        import maya.cmds as cmds

        if cells is None:
            cells = self.me_checker_grid_size()

        cells = int(cells)

        if cells not in (8, 16, 32, 64, 128):
            raise RuntimeError("Invalid checker size.")

        show_labels = cells <= 16

        size = 2048
        cell_size = size // cells

        folder = os.path.join(
            cmds.internalVar(userPrefDir=True),
            "ME_UV_Textures"
        )

        os.makedirs(folder, exist_ok=True)

        filename = os.path.join(
            folder,
            "ME_A1_Checker_V6_{}.png".format(cells)
        )

        if os.path.isfile(filename):
            return filename.replace(chr(92), "/")

        image = QtGui.QImage(
            size,
            size,
            QtGui.QImage.Format.Format_RGB32
        )

        image.fill(QtGui.QColor("#568B7D"))

        painter = QtGui.QPainter(image)

        try:

            palette = [
                "#568B7D",
                "#F0E294",
                "#F2AA70",
                "#D76456"
            ]

            font = QtGui.QFont("Arial")
            font.setPixelSize(
                int(cell_size * 0.43)
            )

            painter.setFont(font)

            painter.setRenderHint(
                QtGui.QPainter.RenderHint.TextAntialiasing,
                True
            )

            for row in range(cells):

                for col in range(cells):

                    x = col * cell_size
                    y = row * cell_size

                    color = QtGui.QColor(
                        palette[(col-row) % 4]
                    )

                    painter.fillRect(
                        x,
                        y,
                        cell_size,
                        cell_size,
                        color
                    )

                    if show_labels:

                        label = "{}{}".format(
                            chr(65 + row),
                            col + 1
                        )

                        painter.setPen(
                            QtGui.QColor("#202524")
                        )

                        painter.drawText(
                            QtCore.QRect(
                                x,
                                y,
                                cell_size,
                                cell_size
                            ),
                            QtCore.Qt.AlignmentFlag.AlignCenter,
                            label
                        )

        finally:
            painter.end()

        if not image.save(filename, "PNG"):
            raise RuntimeError("Checker image save failed.")

        return filename.replace(chr(92), "/")

    def me_change_checker_grid(self, value, *args):

        import json
        import maya.cmds as cmds

        try:

            cells = int(value)

            if cells not in (8, 16, 32, 64, 128):
                raise RuntimeError("Invalid grid size.")

            groups = [
                sg for sg in cmds.ls(
                    type="shadingEngine"
                ) or []
                if cmds.attributeQuery(
                    "meCheckerSnapshotV3",
                    node=sg,
                    exists=True
                )
            ]

            if len(groups) > 1:
                raise RuntimeError(
                    "Multiple checker previews found."
                )

            if groups:

                snapshot = json.loads(
                    cmds.getAttr(
                        groups[0]
                        + ".meCheckerSnapshotV3"
                    )
                )

                textures = []

                for uid in snapshot["nodes"]:

                    for node in cmds.ls(uid) or []:

                        if cmds.nodeType(node) == "file":
                            textures.append(node)

                if len(textures) != 1:
                    raise RuntimeError(
                        "Checker texture not found."
                    )

                cmds.setAttr(
                    textures[0] + ".fileTextureName",
                    self.me_checker_image(cells),
                    type="string"
                )

            cmds.optionVar(
                intValue=(
                    "ME_CheckerGridSize",
                    cells
                )
            )

            cmds.refresh()

            print(
                "[ME Checker] {} x {}".format(
                    cells, cells
                )
            )

        except Exception as exc:
            cmds.warning(
                "Checker Settings: " + str(exc)
            )

    def me_checker(self, *args):

        import json
        import hashlib
        import maya.cmds as cmds
        import maya.api.OpenMaya as om
        from collections import defaultdict

        # Checker density: adjustable in source.
        REPEAT = 1

        resolution = int(
            getattr(self, "_me_td_resolution", 2048)
        )

        PIXELS_PER_CELL = 128

        def generate_checker():
            return self.me_checker_image()

        TAG = "meCheckerSnapshotV3"

        def mesh_api(shape):

            sl = om.MSelectionList()
            sl.add(shape)
            dag = sl.getDagPath(0)

            return dag, om.MFnMesh(dag)

        def uuid(node):
            return cmds.ls(node, uuid=True)[0]

        def resolve(uid):
            return (cmds.ls(uid, long=True) or [None])[0]

        def record_shape(record):
            """Exact path, also when the shape is instanced."""
            shape = resolve(record["uuid"])

            if not shape:
                return None

            sl = om.MSelectionList()
            sl.add(shape)

            paths = om.MDagPath.getAllPathsTo(
                sl.getDependNode(0)
            )

            index = record.get("instance", 0)

            if index >= len(paths):
                return None

            return paths[index].fullPathName()

        def main_material(assignments):
            """Most used original material that still exists."""
            for uid in sorted(
                assignments,
                key=lambda k: -len(assignments[k])
            ):
                group = resolve(uid)

                if group:
                    return group

            return "initialShadingGroup"

        def topology(fn):

            counts, vertices = fn.getVertices()

            data = repr((
                list(counts),
                list(vertices)
            )).encode("utf-8")

            return hashlib.sha256(data).hexdigest()

        def get_assignments(dag, fn):

            groups = _face_groups(dag, fn.numPolygons)

            if None in groups:
                raise RuntimeError(
                    "Mesh contains unassigned faces."
                )

            ids = {name: uuid(name) for name in set(groups)}
            result = defaultdict(list)

            for fid, name in enumerate(groups):
                result[ids[name]].append(fid)

            return dict(result)

        def face_ranges(shape, ids):

            ids = sorted(ids)

            if not ids:
                return []

            result = []
            start = last = ids[0]

            for fid in ids[1:]:

                if fid == last + 1:
                    last = fid
                    continue

                result.append(
                    "{}.f[{}:{}]".format(
                        shape, start, last
                    )
                )

                start = last = fid

            result.append(
                "{}.f[{}:{}]".format(
                    shape, start, last
                )
            )

            return result

        def transaction(name, callback):

            if not cmds.undoInfo(q=True, state=True):
                raise RuntimeError("Enable Maya Undo first.")

            cmds.undoInfo(
                openChunk=True,
                chunkName=name
            )

            try:
                callback()

            except Exception:

                cmds.undoInfo(closeChunk=True)

                if cmds.undoInfo(
                    q=True, undoName=True
                ) == name:
                    cmds.undo()

                raise

            else:
                cmds.undoInfo(closeChunk=True)

        try:

            existing = [
                sg
                for sg in cmds.ls(
                    type="shadingEngine"
                ) or []
                if cmds.attributeQuery(
                    TAG, node=sg, exists=True
                )
            ]

            if len(existing) > 1:
                raise RuntimeError(
                    "Multiple checker previews found."
                )

            # =====================================
            # CHECKER OFF - RESTORE MATERIALS
            # =====================================

            if existing:

                sg = existing[0]

                snapshot = json.loads(
                    cmds.getAttr(sg + "." + TAG)
                )

                restore = []
                exact = []
                approximate = 0
                totals = defaultdict(list)

                # Validate before changing anything.

                for record in snapshot["meshes"]:

                    for uid, ids in record["assignments"].items():
                        totals[uid].extend(ids)

                    shape = record_shape(record)

                    if not shape:
                        continue

                    dag, fn = mesh_api(shape)

                    groups = {
                        uid: resolve(uid)
                        for uid in record["assignments"]
                    }

                    if (
                        topology(fn) != record["topology"]
                        or not all(groups.values())
                    ):
                        # Faces changed while the checker was on:
                        # their old numbers mean nothing now.
                        approximate += 1

                        restore.append((
                            shape,
                            main_material(record["assignments"]),
                            range(fn.numPolygons),
                            fn.numPolygons
                        ))
                        continue

                    exact.append(record)

                    for group_id, ids in (
                        record["assignments"].items()
                    ):
                        restore.append((
                            shape,
                            groups[group_id],
                            ids,
                            fn.numPolygons
                        ))

                def disable():

                    nonlocal approximate

                    for shape, group, ids, count in restore:

                        if len(ids) == count:

                            cmds.sets(
                                shape,
                                edit=True,
                                forceElement=group
                            )

                        else:

                            cmds.sets(
                                face_ranges(shape, ids),
                                edit=True,
                                forceElement=group
                            )

                    # Verify original face assignments.

                    for record in exact:

                        shape = record_shape(record)
                        dag, fn = mesh_api(shape)

                        if get_assignments(
                            dag, fn
                        ) != record["assignments"]:

                            raise RuntimeError(
                                "Material restoration mismatch."
                            )

                    # Do not delete a checker that is
                    # still assigned to another object.

                    # Combined or copied meshes are new objects.
                    others = cmds.sets(sg, q=True)

                    if others:
                        approximate += 1

                        cmds.sets(
                            others,
                            edit=True,
                            forceElement=main_material(totals)
                        )

                    if cmds.sets(sg, q=True):
                        raise RuntimeError(
                            "Checker still assigned to "
                            "another mesh."
                        )

                    nodes = [
                        resolve(uid)
                        for uid in snapshot["nodes"]
                    ]

                    nodes = [
                        n for n in nodes if n
                    ]

                    if nodes:
                        cmds.delete(nodes)

                transaction(
                    "ME Checker OFF",
                    disable
                )

                cmds.refresh()

                print(
                    "[ME Checker] OFF - Materials restored"
                )

                if approximate:
                    self.warning(
                        "Checker OFF: some meshes were edited while "
                        "the checker was on. They got their most "
                        "used original material. Check them."
                    )

                return

            # =====================================
            # CHECKER ON - FIND SELECTED MESHES
            # =====================================

            selection = cmds.ls(
                sl=True,
                objectsOnly=True,
                long=True
            ) or []

            shapes = []

            for obj in selection:

                if cmds.nodeType(obj) == "mesh":
                    shapes.append(obj)

                else:

                    shapes.extend(
                        cmds.listRelatives(
                            obj,
                            shapes=True,
                            noIntermediate=True,
                            fullPath=True,
                            type="mesh"
                        ) or []
                    )

            shapes = list(dict.fromkeys(shapes))

            if not shapes:
                raise RuntimeError(
                    "Select polygon mesh objects first."
                )

            records = []

            for shape in shapes:

                if cmds.referenceQuery(
                    shape, isNodeReferenced=True
                ):
                    raise RuntimeError(
                        "Referenced meshes are not supported."
                    )

                dag, fn = mesh_api(shape)

                if fn.numPolygons == 0:
                    continue

                records.append({
                    "uuid": uuid(shape),
                    "instance": dag.instanceNumber(),
                    "topology": topology(fn),
                    "assignments": get_assignments(
                        dag, fn
                    )
                })

            if not records:
                raise RuntimeError(
                    "No valid polygon meshes."
                )

            # =====================================
            # CREATE TEMPORARY CHECKER SHADER
            # =====================================

            def enable():

                shader = cmds.shadingNode(
                    "lambert",
                    asShader=True,
                    name="ME_UV_Checker_MAT"
                )

                texture = cmds.shadingNode(
                    "file",
                    asTexture=True,
                    name="ME_UV_Checker_TEX"
                )

                cmds.setAttr(
                    texture + ".fileTextureName",
                    generate_checker(),
                    type="string"
                )

                place = cmds.shadingNode(
                    "place2dTexture",
                    asUtility=True,
                    name="ME_UV_Checker_UV"
                )

                sg = cmds.sets(
                    renderable=True,
                    noSurfaceShader=True,
                    empty=True,
                    name="ME_UV_Checker_SG"
                )

                cmds.connectAttr(
                    place + ".outUV",
                    texture + ".uvCoord",
                    force=True
                )

                cmds.connectAttr(
                    place + ".outUvFilterSize",
                    texture + ".uvFilterSize",
                    force=True
                )

                cmds.connectAttr(
                    texture + ".outColor",
                    shader + ".color",
                    force=True
                )

                cmds.connectAttr(
                    shader + ".outColor",
                    sg + ".surfaceShader",
                    force=True
                )



                cmds.setAttr(
                    place + ".repeatU",
                    REPEAT
                )

                cmds.setAttr(
                    place + ".repeatV",
                    REPEAT
                )

                # Store restoration data inside
                # the scene rather than RAM only.

                snapshot = {
                    "meshes": records,
                    "nodes": [
                        uuid(n) for n in [
                            shader, texture, place, sg
                        ]
                    ]
                }

                cmds.addAttr(
                    sg,
                    longName=TAG,
                    dataType="string"
                )

                cmds.setAttr(
                    sg + "." + TAG,
                    json.dumps(snapshot),
                    type="string"
                )

                for record in records:

                    shape = record_shape(record)

                    cmds.sets(
                        shape,
                        edit=True,
                        forceElement=sg
                    )

                    dag, fn = mesh_api(shape)

                    expected = {
                        uuid(sg): list(
                            range(fn.numPolygons)
                        )
                    }

                    if get_assignments(
                        dag, fn
                    ) != expected:

                        raise RuntimeError(
                            "Checker assignment failed."
                        )

            transaction(
                "ME Checker ON",
                enable
            )

            # Enable textured viewport display.

            for panel in cmds.getPanel(
                type="modelPanel"
            ) or []:

                try:

                    cmds.modelEditor(
                        panel,
                        edit=True,
                        displayTextures=True,
                        useDefaultMaterial=False
                    )

                except Exception:
                    pass

            cmds.refresh()

            print(
                "[ME Checker] ON - Press again to restore"
            )

        except Exception as exc:

            self.warning(
                "Checker Map: " + str(exc)
            )



    def me_uv_distortion(self, *args):
        import maya.cmds as cmds

        try:
            panel = self.me_uv_panel()

            state = not cmds.textureWindow(
                panel, q=True, displayDistortion=True
            )

            if state:
                cmds.textureWindow(
                    panel, e=True,
                    displayCheckered=False
                )

            cmds.textureWindow(
                panel, e=True,
                displayDistortion=state,
                viewPortImage=True
            )

            cmds.refresh()

            print(
                "[UV Distortion]",
                "ON" if state else "OFF"
            )

        except Exception as exc:
            self.warning(str(exc))


    def me_density(self, action):

        import math
        import uuid
        import maya.cmds as cmds
        import maya.api.OpenMaya as om
        from collections import defaultdict

        try:

            resolution = int(self._me_td_res_ui.currentText())

            target = self._me_td_value_ui.value()

            if resolution <= 0:
                raise RuntimeError(
                    "Invalid texture resolution."
                )

            if action == "density_set":

                if not math.isfinite(target) or target <= 0:
                    raise RuntimeError(
                        "Density must be greater than zero."
                    )

            def report(message):

                self._me_td_status_ui.setText(message)

                print("[ME Texel Density]", message)

            # -------------------------------------
            # COLLECT SELECTED UV COMPONENTS
            # -------------------------------------

            selection = cmds.ls(
                sl=True, long=True
            ) or []

            if not selection:
                raise RuntimeError(
                    "Select polygon objects or UVs."
                )

            converted = cmds.polyListComponentConversion(
                selection,
                toUV=True
            ) or []

            expanded = cmds.ls(
                converted,
                flatten=True,
                long=True
            ) or []

            grouped = defaultdict(set)

            for item in expanded:

                if ".map[" not in item:
                    continue

                obj, index = item.rsplit(".map[", 1)

                sl = om.MSelectionList()
                sl.add(obj)

                dag = sl.getDagPath(0)

                if dag.node().hasFn(om.MFn.kTransform):

                    shapes = cmds.listRelatives(
                        obj,
                        shapes=True,
                        noIntermediate=True,
                        fullPath=True,
                        type="mesh"
                    ) or []

                    if len(shapes) != 1:
                        raise RuntimeError(
                            "Expected one mesh shape."
                        )

                    shape = shapes[0]

                else:
                    shape = dag.fullPathName()

                grouped[shape].add(
                    int(index[:-1])
                )

            if not grouped:
                raise RuntimeError(
                    "No valid UVs selected."
                )

            # -------------------------------------
            # MESH HELPERS
            # -------------------------------------

            def mesh_api(shape):

                sl = om.MSelectionList()
                sl.add(shape)

                dag = sl.getDagPath(0)

                if dag.isInstanced():
                    raise RuntimeError(
                        "Instanced meshes are not supported."
                    )

                return dag, om.MFnMesh(dag)

            def calculate_density(world_area, uv_area):

                if world_area <= 1e-12:
                    raise RuntimeError(
                        "Zero world area."
                    )

                if uv_area <= 1e-12:
                    raise RuntimeError(
                        "Zero UV area."
                    )

                # Maya API uses internal centimeters.
                # Density is calculated in px/cm.

                return (
                    1.0
                    * resolution
                    * math.sqrt(uv_area / world_area)
                )

            def uv_components(shape, ids):

                ids = sorted(set(ids))

                result = []
                start = last = ids[0]

                for index in ids[1:]:

                    if index == last + 1:
                        last = index
                        continue

                    result.append(
                        "{}.map[{}:{}]".format(
                            shape, start, last
                        )
                    )

                    start = last = index

                result.append(
                    "{}.map[{}:{}]".format(
                        shape, start, last
                    )
                )

                return result

            # -------------------------------------
            # MEASURE COMPLETE UV SHELLS
            # -------------------------------------

            records = []

            for shape, selected_ids in grouped.items():

                dag, fn = mesh_api(shape)

                uv_set = fn.currentUVSetName()

                if not uv_set:
                    raise RuntimeError("No active UV set.")

                u, v = fn.getUVs(uv_set)

                shell_count, shell_ids = (
                    fn.getUvShellsIds(uv_set)
                )

                selected_shells = {
                    shell_ids[i]
                    for i in selected_ids
                    if 0 <= i < len(shell_ids)
                    and shell_ids[i] >= 0
                }

                members = defaultdict(list)

                for index, sid in enumerate(shell_ids):

                    if sid in selected_shells:
                        members[sid].append(index)

                counts, indices = fn.getAssignedUVs(
                    uv_set
                )

                world_areas = defaultdict(float)
                uv_areas = defaultdict(float)
                face_ids = defaultdict(list)

                it = om.MItMeshPolygon(dag)
                offset = 0

                while not it.isDone():

                    fid = it.index()
                    count = counts[fid]

                    ids = list(
                        indices[offset:offset + count]
                    )

                    offset += count

                    if len(ids) >= 3:

                        if any(
                            i < 0 or i >= len(shell_ids)
                            for i in ids
                        ):
                            raise RuntimeError(
                                "Invalid UV index. Run UV Check."
                            )

                        sids = {
                            shell_ids[i] for i in ids
                        }

                        if sids & selected_shells:

                            if (
                                len(sids) != 1
                                or count
                                != it.polygonVertexCount()
                            ):
                                raise RuntimeError(
                                    "Invalid UV shell."
                                )

                            sid = next(iter(sids))

                            aw = it.getArea(
                                om.MSpace.kWorld
                            )

                            au = abs(
                                it.getUVArea(uv_set)
                            )

                            if (
                                not math.isfinite(aw)
                                or not math.isfinite(au)
                                or aw <= 1e-12
                                or au <= 1e-12
                            ):
                                raise RuntimeError(
                                    "Degenerate face detected. "
                                    "Run UV Check first."
                                )

                            world_areas[sid] += aw
                            uv_areas[sid] += au
                            face_ids[sid].append(fid)

                    it.next()

                for sid, ids in members.items():

                    aw = world_areas[sid]
                    au = uv_areas[sid]

                    current = calculate_density(aw, au)

                    # Preserve shell center.

                    pivot_u = sum(
                        u[i] for i in ids
                    ) / len(ids)

                    pivot_v = sum(
                        v[i] for i in ids
                    ) / len(ids)

                    records.append({
                        "shape": shape,
                        "uv_set": uv_set,
                        "faces": face_ids[sid],
                        "components": uv_components(
                            shape, ids
                        ),
                        "world_area": aw,
                        "uv_area": au,
                        "current": current,
                        "pivot_u": pivot_u,
                        "pivot_v": pivot_v
                    })

            if not records:
                raise RuntimeError(
                    "No measurable UV shells."
                )

            # -------------------------------------
            # GET TEXEL DENSITY
            # -------------------------------------

            if action == "density_get":

                world_area = sum(
                    r["world_area"] for r in records
                )

                uv_area = sum(
                    r["uv_area"] for r in records
                )

                measured = calculate_density(
                    world_area,
                    uv_area
                )

                self._me_td_value_ui.show_value(measured)

                report(
                    'GET: {:.2f} px/cm'.format(measured)
                )

                print(
                    "Shells:", len(records)
                )

                print(
                    'Min: {:.2f} | Max: {:.2f} px/cm'.format(
                        min(r["current"] for r in records),
                        max(r["current"] for r in records)
                    )
                )

                return

            if action != "density_set":
                raise RuntimeError("Unknown density action.")

            # -------------------------------------
            # PLAN UV SCALE FACTORS
            # -------------------------------------

            for record in records:

                factor = (
                    target / record["current"]
                )

                if not math.isfinite(factor) or factor <= 0:
                    raise RuntimeError(
                        "Invalid UV scale factor."
                    )

                record["factor"] = factor

            if not cmds.undoInfo(q=True, state=True):
                raise RuntimeError(
                    "Enable Maya Undo first."
                )

            # -------------------------------------
            # SET TEXEL DENSITY
            # -------------------------------------

            chunk = (
                "ME Texel Density "
                + uuid.uuid4().hex[:8]
            )

            cmds.undoInfo(
                openChunk=True,
                chunkName=chunk
            )

            error = None
            measured_values = []

            try:

                for record in records:

                    factor = record["factor"]

                    if math.isclose(
                        factor, 1.0,
                        rel_tol=0.000001
                    ):
                        continue

                    result = cmds.polyEditUV(
                        record["components"],
                        uvSetName=record["uv_set"],
                        relative=True,
                        scale=True,
                        scaleU=factor,
                        scaleV=factor,
                        pivotU=record["pivot_u"],
                        pivotV=record["pivot_v"]
                    )

                    if result is False:
                        raise RuntimeError(
                            "Maya UV scaling failed."
                        )

                # ---------------------------------
                # VERIFY ACTUAL UV DENSITY
                # ---------------------------------

                for record in records:

                    dag, fn = mesh_api(
                        record["shape"]
                    )

                    it = om.MItMeshPolygon(dag)

                    new_world_area = 0.0
                    new_uv_area = 0.0

                    for fid in record["faces"]:

                        it.setIndex(fid)

                        new_world_area += it.getArea(
                            om.MSpace.kWorld
                        )

                        new_uv_area += abs(
                            it.getUVArea(
                                record["uv_set"]
                            )
                        )

                    actual = calculate_density(
                        new_world_area,
                        new_uv_area
                    )

                    measured_values.append(actual)

                    # 0.5 percent tolerance.

                    if not math.isclose(
                        actual,
                        target,
                        rel_tol=0.005,
                        abs_tol=0.01
                    ):

                        raise RuntimeError(
                            "Verification failed. "
                            "Target: {:.3f}, Actual: {:.3f}"
                            .format(target, actual)
                        )

            except Exception as exc:
                error = exc

            finally:
                cmds.undoInfo(closeChunk=True)

            if error is not None:

                if cmds.undoInfo(
                    q=True, undoName=True
                ) == chunk:

                    cmds.undo()

                else:

                    cmds.warning(
                        "Automatic rollback not confirmed. "
                        "Check current UVs before continuing."
                    )

                raise error

            report(
                'SET: {:.2f} px/cm - Verified'.format(
                    target
                )
            )

            print(
                "[ME Texel Density] Verified shells:",
                len(measured_values)
            )

            print(
                "[ME Texel Density] Actual min/max:",
                min(measured_values),
                max(measured_values)
            )

            cmds.refresh()

        except Exception as exc:

            cmds.warning(
                "Texel Density: " + str(exc)
            )



    def me_uv_action(self, action, *args):

        if action in ("density_get", "density_set"):
            return self.me_density(action)

        # one undo step for the whole button
        cmds.undoInfo(openChunk=True, chunkName="ME UV " + action)
        try:
            return self._me_uv_action_original(action, *args)
        finally:
            cmds.undoInfo(closeChunk=True)


    def uv_check(self, *args):

        import math
        import maya.api.OpenMaya as om

        objects = cmds.ls(
            sl=True,
            objectsOnly=True,
            long=True
        ) or []

        shapes = []

        for obj in objects:

            if cmds.nodeType(obj) == "mesh":
                shapes.append(obj)
            else:
                shapes.extend(
                    cmds.listRelatives(
                        obj,
                        shapes=True,
                        noIntermediate=True,
                        fullPath=True,
                        type="mesh"
                    ) or []
                )

        shapes = list(dict.fromkeys(shapes))

        if not shapes:
            self.warning("Select polygon meshes first.")
            return

        mode = cmds.confirmDialog(
            title="Precision UV Check",
            message="Choose UV workflow:",
            button=[
                "0-1",
                "UDIM",
                "Tileable",
                "Cancel"
            ],
            defaultButton="0-1",
            cancelButton="Cancel",
            dismissString="Cancel"
        )

        if mode == "Cancel":
            return

        issues = {
            "Missing UVs": [],
            "Overlapping UVs": [],
            "Flipped UVs": [],
            "Zero Area UVs": [],
            "Outside Tile": [],
            "Invalid UVs": []
        }

        total_shells = 0
        total_faces = 0
        errors = []

        eps = 0.000001

        for shape in shapes:

            try:

                sl = om.MSelectionList()
                sl.add(shape)
                dag = sl.getDagPath(0)
                fn = om.MFnMesh(dag)

                uv_set = fn.currentUVSetName()
                face_count = fn.numPolygons

                total_faces += face_count

                if not uv_set:

                    issues["Missing UVs"].extend(
                        "{}.f[{}]".format(shape, i)
                        for i in range(face_count)
                    )
                    continue

                u, v = fn.getUVs(uv_set)

                counts, ids = fn.getAssignedUVs(
                    uv_set
                )

                vertex_counts, _ = fn.getVertices()

                if len(u):

                    shell_count, _ = (
                        fn.getUvShellsIds(uv_set)
                    )

                    total_shells += shell_count

                offset = 0
                valid_faces = []

                for fid in range(face_count):

                    face = "{}.f[{}]".format(
                        shape, fid
                    )

                    count = counts[fid]

                    indices = ids[
                        offset:offset + count
                    ]

                    offset += count

                    if (
                        count < 3
                        or count != vertex_counts[fid]
                    ):
                        issues["Missing UVs"].append(face)
                        continue

                    if any(
                        index < 0
                        or index >= len(u)
                        for index in indices
                    ):
                        issues["Invalid UVs"].append(face)
                        continue

                    coords = [
                        (float(u[i]), float(v[i]))
                        for i in indices
                    ]

                    if not all(
                        math.isfinite(x)
                        and math.isfinite(y)
                        for x, y in coords
                    ):
                        issues["Invalid UVs"].append(face)
                        continue

                    valid_faces.append(face)

                    area = 0.0

                    for i in range(count):

                        x1, y1 = coords[i]
                        x2, y2 = coords[(i+1) % count]

                        area += x1*y2 - x2*y1

                    area *= 0.5

                    if abs(area) < 1e-12:

                        issues["Zero Area UVs"].append(
                            face
                        )

                    elif area < 0:

                        issues["Flipped UVs"].append(
                            face
                        )

                    if mode == "0-1":

                        if any(
                            x < -eps or x > 1+eps
                            or y < -eps or y > 1+eps
                            for x, y in coords
                        ):
                            issues["Outside Tile"].append(
                                face
                            )

                    elif mode == "UDIM":

                        min_u = min(x for x,y in coords)
                        max_u = max(x for x,y in coords)
                        min_v = min(y for x,y in coords)
                        max_v = max(y for x,y in coords)

                        outside = (
                            min_u < -eps
                            or max_u > 10+eps
                            or min_v < -eps
                        )

                        cross_u = (
                            max_u-min_u > 2*eps
                            and math.floor(min_u+eps)
                            != math.floor(max_u-eps)
                        )

                        cross_v = (
                            max_v-min_v > 2*eps
                            and math.floor(min_v+eps)
                            != math.floor(max_v-eps)
                        )

                        if outside or cross_u or cross_v:

                            issues["Outside Tile"].append(
                                face
                            )

                # Native Maya UV overlap analysis.

                if valid_faces:

                    try:

                        faces = cmds.polyUVOverlap(
                            valid_faces,
                            overlappingComponents=True
                        ) or []

                        if faces:

                            expanded = cmds.ls(
                                faces,
                                flatten=True,
                                long=True
                            ) or []

                            issues[
                                "Overlapping UVs"
                            ].extend(expanded)

                    except Exception as exc:

                        errors.append(
                            "Overlap: " + str(exc)
                        )

            except Exception as exc:

                errors.append(
                    shape + ": " + str(exc)
                )

        for name in issues:
            issues[name] = list(dict.fromkeys(
                issues[name]
            ))

        window = "MEPrecisionUVReport"

        if cmds.window(window, exists=True):
            cmds.deleteUI(window, window=True)

        ui = cmds.window(
            window,
            title="Precision UV Check",
            widthHeight=(345, 390),
            sizeable=True
        )

        root = cmds.columnLayout(
            adjustableColumn=True,
            rowSpacing=7
        )

        cmds.text(
            label="UV ANALYSIS REPORT",
            font="boldLabelFont",
            height=30,
            backgroundColor=(0.34, 0.35, 0.45)
        )

        cmds.text(
            label="Workflow: " + mode
        )

        cmds.text(
            label="Faces: {} | Shells: {}".format(
                total_faces, total_shells
            ),
            height=25
        )

        cmds.separator(height=7, style="in")

        def select_items(items):

            if items:
                try:
                    cmds.select(
                        items, replace=True
                    )
                except Exception:
                    self.warning("Run UV Check again.")

        flagged = []

        for name, items in issues.items():

            flagged.extend(items)

            print(
                "[UV Check] {}: {}".format(
                    name, len(items)
                )
            )

            cmds.rowLayout(
                numberOfColumns=3,
                adjustableColumn=1,
                columnWidth3=(190, 50, 75),
                parent=root
            )

            cmds.text(label=name, align="left")

            color = (
                (0.30, 0.49, 0.38)
                if not items
                else (0.62, 0.40, 0.30)
            )

            cmds.text(
                label=str(len(items)),
                backgroundColor=color,
                height=24
            )

            cmds.button(
                label="Select",
                enable=bool(items),
                command=lambda *a, c=items:
                    select_items(c)
            )

            cmds.setParent(root)

        flagged = list(dict.fromkeys(flagged))

        cmds.separator(height=8, style="in")

        status = (
            "CHECK INCOMPLETE - See Script Editor"
            if errors
            else "{} flagged components".format(
                len(flagged)
            )
        )

        cmds.text(
            label=status,
            height=28
        )

        for error in errors:
            print("[UV Check] INCOMPLETE:", error)

        cmds.button(
            label="SELECT ALL FLAGGED",
            height=30,
            enable=bool(flagged),
            command=lambda *a:
                select_items(flagged)
        )

        cmds.button(
            label="OPEN UV EDITOR",
            height=30,
            command=self.uv_editor
        )

        cmds.text(
            label="Overlap / mirrored UVs may be intentional.",
            height=24
        )

        cmds.text(
            label="by Muhammed Eren",
            align="right",
            height=26
        )

        cmds.showWindow(ui)

    def make_panel(self):
        """The whole panel as one Qt widget."""
        b = ui_button

        # -- live position
        self.absolute = b("Absolute", None, "switch", "The fields show and set the world position.")
        offset = b("Offset", None, "switch", "The fields move the selection by this much.")
        group = QtWidgets.QButtonGroup(self.absolute)
        for w in (self.absolute, offset):
            w.setCheckable(True)
            group.addButton(w)
        offset.setChecked(True)
        self.absolute.toggled.connect(self.change_mode)
        self.fields, cells = [], []
        for i, axis in enumerate("XYZ"):
            letter = ui_label(axis)
            letter.setStyleSheet("color:%s; font-weight:bold;" % UI_AXES[i])
            field = UiNumber(3, tip="Type a value and press Enter.")
            field.typed.connect(lambda _, k=i: self.apply(k))
            self.fields.append(field)
            cells.append((UiRow([(letter, 0), (field, 1)]), 1))
        move = UiCard("Position", [UiGrid([self.absolute, offset], cell=60), UiRow(cells, wrap=240)], "pt_move")

        model = UiCard("Modeling", [UiGrid([
            b("Connect", self.connect_edges, "topology"),
            b("Slice", self.slice_tool, "topology"),
            b("Bridge", self.bridge_edges, "topology"),
            b("Smart extrude", self.smart_extrude, "topology"),
            b("Duplicate face", self.duplicate_faces, "creation"),
            b("Edge to curve", self.edges_to_curve, "creation"),
            b("Instance to object", self.instance_to_object, "creation")], cell=104)], "pt_model")

        more = b("\u2261", self.scene_check_list, "inspect", "List of models with problems")
        more.setFixedWidth(34)
        check = UiCard("Check", [
            UiRow([(b("Scene check", self.scene_check, "inspect"), 1), (more, 0)]),
            UiGrid([b("Mesh check", self.mesh_check, "inspect"),
                    b("Auto fix", self.auto_fix, "creation")])], "pt_check")

        def uv(text, action, tip=""):
            return b(text, lambda: self.me_uv_action(action), "uv", tip)

        grid = UiCombo((8, 16, 32, 64, 128), "Squares on the checker map")
        grid.setCurrentText(str(self.me_checker_grid_size()))
        grid.currentTextChanged.connect(self.me_change_checker_grid)
        uvs = UiCard("UV", [
            UiGrid([b("UV editor", self.uv_editor, "inspect"),
                    b("Checker map", self.me_checker, "inspect"),
                    b("Distortion", self.me_uv_distortion, "inspect"),
                    b("UV check", self.uv_check, "inspect")]),
            UiRow([(ui_label("Checker squares"), 1), (grid, 0)]),
            b("Select 90\u00b0 edges", self.select_corner_edges, "topology",
              "Selects only the real corner edges (60-120 degrees) of the selected models. "
              "Lines on flat surfaces are skipped, hard or soft."),
            UiGrid([uv("Cut", "cut"), uv("Sew", "sew")], cell=60),
            UiGrid([uv("Unfold", "unfold"), uv("Straighten", "straighten"), uv("Orient shells", "orient"),
                    uv("Stack similar", "stack"), uv("Layout / pack", "layout")])], "pt_uv", False)

        self._me_td_res_ui = UiCombo((512, 1024, 2048, 4096, 8192), "Texture size in pixels")
        self._me_td_res_ui.setCurrentText("2048")
        self._me_td_value_ui = UiNumber(4, 0.001, 1e6, 10.24, "Texture pixels on one centimetre")
        self._me_td_value_ui.setMaximumWidth(84)
        self._me_td_status_ui = ui_label("Ready - px/cm", "uiDim", True)
        density = UiCard("Texel density", [
            UiGrid([UiRow([(ui_label("Texture"), 1), (self._me_td_res_ui, 0)]),
                    UiRow([(ui_label("Pixels per cm"), 1), (self._me_td_value_ui, 0)])], cell=170),
            UiGrid([b(str(v), lambda v=v: self._me_td_value_ui.show_value(v), "quiet")
                    for v in (2.56, 5.12, 10.24, 20.48)]),
            UiGrid([uv("Get", "density_get", "Read the density of the selection."),
                    uv("Set", "density_set", "Give the selection this density.")], cell=60),
            self._me_td_status_ui], "pt_density", False)

        unreal = UiCard("Unreal", [UiGrid([
            b("Mesh pivot", self.unreal_mesh_pivot, "creation",
              "Origin = Maya pivot, for Unreal. Selected meshes and all their instances; "
              "nothing selected = whole scene. Deletes construction history."),
            b("Group pivot", self.unreal_group_pivot, "creation",
              "Origin = Maya pivot for the selected assembly groups. The parts inside do not move."),
            b("Unlock", self.unreal_unlock, "creation",
              "Unlock the selected objects and remove keys that stop the pivot tools."),
            b("Export check", self.unreal_export_check, "inspect",
              "Finds what makes the FBX arrive wrong in Unreal (hidden old shapes, history, pivot, "
              "empty mesh, sizes). Selection, or whole scene if nothing selected.")])], "pt_unreal")

        panel = QtWidgets.QWidget()
        panel.setObjectName(UI_ROOT)
        panel.setAttribute(QtCore.Qt.WA_StyledBackground, True)
        panel.setStyleSheet(ui_style())
        page = QtWidgets.QVBoxLayout(panel)
        page.setContentsMargins(0, 0, 0, 0)
        page.setSpacing(0)
        page.addWidget(ui_head("PRECISION TRANSFORM", __version__))
        page.addWidget(UiScroll(UiCards([move, model, check, uvs, density, unreal], 6)), 1)
        page.addWidget(ui_foot(check_for_update))
        return panel

    def build(self):
        name = self.NAME
        panel = self.make_panel()           # first: if this fails the old panel stays

        if cmds.workspaceControl(name, exists=True):
            cmds.workspaceControl(name, edit=True, retain=True, visible=True)
        else:
            cmds.workspaceControl(
                name, label="Precision Transform LIVE", retain=True, floating=False,
                initialWidth=260, initialHeight=650
            )
        try:
            cmds.workspaceControl(name, edit=True, minimumWidth=180)
        except (RuntimeError, TypeError):
            pass

        # Remove old panel content, not the dock. Up to v1.0.9 it was made of Maya layouts.
        try:
            for child in cmds.layout(name, q=True, childArray=True) or []:
                if cmds.layout(child, exists=True):
                    cmds.deleteUI(child, layout=True)
        except Exception:
            pass

        holder = wrapInstance(int(omui.MQtUtil.findControl(name)), QtWidgets.QWidget)
        for old in holder.findChildren(QtWidgets.QWidget, UI_ROOT):
            if isValid(old):
                old.hide()
                delete(old)

        layout = holder.layout() or QtWidgets.QVBoxLayout(holder)
        layout.addWidget(panel)
        self.panel = panel
        # a Python panel that outlives Python crashes Maya on exit
        self.quit_job = cmds.scriptJob(event=("quitApplication", self.stop))


# ME_SCENE_CHECK_V1
# ME_SCENE_CHECK_V2
# ME_SCENE_CHECK_V3
# SCENE CHECK, problem list window and AUTO FIX.
# AUTO FIX first runs on a hidden copy of each model and keeps
# the change only if the shape did not move.
# v1.0.4: the list keeps its place on Recheck, one row per model,
# filter + search, F frame, I isolate, right click menu, ignore.

import maya.api.OpenMaya as _sc_om

# key, label, what AUTO FIX does ("fix" / "manual" / "info"), component
SC_ISSUES = [
    ("ngons", "N-gons (5+ sides)", "fix", "f"),
    ("zero_edges", "Zero length edges", "fix", "e"),
    ("zero_faces", "Zero area faces", "fix", "f"),
    ("duplicate", "Duplicate / lamina faces", "fix", "f"),
    ("nm_vertices", "Non-manifold vertices", "fix", "vtx"),
    ("flipped", "Flipped normals", "fix", "e"),
    ("no_material", "Faces without material", "fix", "f"),
    ("nm_edges", "Non-manifold edges", "manual", "e"),
    ("overlap", "Overlapping faces", "manual", "f"),
    ("no_uv", "Faces without UVs", "manual", "f"),
    ("neg_scale", "Negative scale", "manual", None),
    ("borders", "Open edges", "info", "e"),
    ("unmerged", "Unmerged vertices", "info", "vtx"),
]

SC_KIND = {key: kind for key, _, kind, _ in SC_ISSUES}
SC_LABEL = {key: label for key, label, _, _ in SC_ISSUES}
SC_SHORT = {
    "ngons": "n-gon", "zero_edges": "zero edge", "zero_faces": "zero face",
    "duplicate": "lamina", "nm_vertices": "bow-tie vtx",
    "flipped": "flipped", "no_material": "no material",
    "nm_edges": "non-manifold edge", "overlap": "overlap",
    "no_uv": "no UV", "neg_scale": "negative scale",
    "borders": "open edge", "unmerged": "unmerged vtx",
}
# How to fix it by hand (tooltip on orange problems).
SC_HELP = {
    "nm_edges": "More than two faces share these edges.\n"
                "Delete the extra face(s), or split the shell:\n"
                "Mesh > Cleanup (Nonmanifold geometry) shows them too.",
    "overlap": "Two faces lie on top of each other.\n"
               "Delete one of them, or Mesh > Cleanup (Lamina faces).",
    "no_uv": "These faces have no UVs.\n"
             "UV > Automatic or UV > Planar, then lay them out.",
    "neg_scale": "The model is mirrored (negative scale).\n"
                 "Modify > Freeze Transformations,\n"
                 "then Mesh Display > Reverse if it looks inside out.",
    "borders": "Open edges (holes). Mesh > Fill Hole if it should be closed.",
    "unmerged": "Vertices on the same spot. Edit Mesh > Merge.",
}
SC_TOL = 1e-5
SC_IGNORE_KEY = "ME_SceneCheckIgnore"
_SC_REPORT = []
_SC_WINDOW = None


def _sc_ignore_load():
    """{transform uuid: set of keys, "*" = whole model}. Saved in the scene."""
    out = {}
    try:
        value = cmds.fileInfo(SC_IGNORE_KEY, query=True)
    except Exception:
        value = None
    for part in ((value or [""])[0] or "").split(";"):
        if ":" in part:
            uid, keys = part.split(":", 1)
            out[uid] = set(k for k in keys.split(",") if k)
    return {k: v for k, v in out.items() if v}


def _sc_ignore_save(data):
    text = ";".join("{}:{}".format(uid, ",".join(sorted(keys)))
                    for uid, keys in sorted(data.items()) if keys)
    if text:
        cmds.fileInfo(SC_IGNORE_KEY, text)
    else:
        cmds.fileInfo(remove=SC_IGNORE_KEY)


def _sc_ignore_set(uid, key, on):
    data = _sc_ignore_load()
    keys = data.setdefault(uid, set())
    (keys.add if on else keys.discard)(key or "*")
    if key is None and not on:
        keys.clear()
    _sc_ignore_save(data)


def _sc_dag(path):
    sel = _sc_om.MSelectionList()
    sel.add(path)
    return sel.getDagPath(0)


def _sc_ranges(prefix, ids):
    ids = sorted(set(ids))
    out = []
    i = 0

    while i < len(ids):
        j = i
        while j + 1 < len(ids) and ids[j + 1] == ids[j] + 1:
            j += 1
        out.append("{}[{}:{}]".format(prefix, ids[i], ids[j]))
        i = j + 1

    return out


def _sc_scan(shape):
    """All problems of one mesh shape: {key: [ids]}."""
    dag = _sc_dag(shape)
    fn = _sc_om.MFnMesh(dag)
    pts = fn.getPoints(_sc_om.MSpace.kWorld)
    counts, flat = fn.getVertices()
    r = {key: [] for key, _, _, _ in SC_ISSUES}

    polys = []
    at = 0
    directed = {}

    for n in counts:
        p = tuple(flat[at:at + n])
        at += n
        polys.append(p)

        for i in range(n):
            side = (p[i], p[(i + 1) % n])
            directed[side] = directed.get(side, 0) + 1

    r["ngons"] = [i for i, n in enumerate(counts) if n > 4]

    nm_vertices_on_edges = set()
    border_vertices = set()
    it = _sc_om.MItMeshEdge(dag)

    while not it.isDone():
        eid = it.index()
        a, b = it.vertexId(0), it.vertexId(1)
        faces = it.numConnectedFaces()

        if faces > 2:
            r["nm_edges"].append(eid)
            nm_vertices_on_edges.update((a, b))
        elif faces == 1:
            r["borders"].append(eid)
            border_vertices.update((a, b))
        elif faces == 2 and (
            directed.get((a, b), 0) != 1
            or directed.get((b, a), 0) != 1
        ):
            r["flipped"].append(eid)

        if (_sc_om.MVector(pts[a]) - _sc_om.MVector(pts[b])).length() < SC_TOL:
            r["zero_edges"].append(eid)

        it.next()

    it = _sc_om.MItMeshPolygon(dag)
    by_ids = {}
    by_place = {}

    def place(v):
        p = pts[v]
        return (round(p.x, 4), round(p.y, 4), round(p.z, 4))

    while not it.isDone():
        fid = it.index()

        if it.getArea(_sc_om.MSpace.kWorld) < SC_TOL * SC_TOL:
            r["zero_faces"].append(fid)

        ids = tuple(sorted(polys[fid]))

        if ids in by_ids:
            r["duplicate"].append(fid)
        else:
            by_ids[ids] = fid
            spot = tuple(sorted(place(v) for v in ids))

            if spot in by_place:
                r["overlap"].append(fid)
            else:
                by_place[spot] = fid

        it.next()

    try:
        found = cmds.polyInfo(shape, nonManifoldVertices=True) or []
    except Exception:
        found = []

    for item in cmds.ls(found, flatten=True) or []:
        vid = int(item.rsplit("[", 1)[1][:-1])
        if vid not in nm_vertices_on_edges:
            r["nm_vertices"].append(vid)

    r["no_material"] = [
        i for i, s in enumerate(_face_groups(dag, len(counts))) if s is None
    ]

    if fn.numUVs() == 0:
        r["no_uv"] = list(range(len(counts)))
    else:
        uv_counts, _ = fn.getAssignedUVs()
        r["no_uv"] = [i for i, n in enumerate(uv_counts) if n == 0]

    if dag.inclusiveMatrix().det3x3() < 0:
        r["neg_scale"] = [0]

    seen = {}
    for v in border_vertices:
        seen.setdefault(place(v), []).append(v)
    r["unmerged"] = sorted(
        v for group in seen.values() if len(group) > 1 for v in group
    )

    return r


def _sc_blocked(shape):
    """Why AUTO FIX must not touch this mesh, or None."""
    if cmds.referenceQuery(shape, isNodeReferenced=True):
        return "referenced file"

    history = cmds.listHistory(shape, pruneDagObjects=True) or []

    if cmds.ls(history, type="geometryFilter"):
        return "has deformers (skin / blend shape)"

    return None


def _sc_entry(shape, ignore, with_ignored=False):
    """One report entry for a mesh shape, or None if nothing to show.
    entry["issues"] holds only the problems that are not ignored."""
    transform = cmds.listRelatives(shape, parent=True, fullPath=True)[0]

    try:
        found = _sc_scan(shape)
    except Exception as exc:
        print("[Scene Check] skipped", shape, exc)
        return None

    found = {k: v for k, v in found.items() if v}
    uid = cmds.ls(transform, uuid=True)[0]
    skip = ignore.get(uid, set())
    whole = "*" in skip
    issues = {k: v for k, v in found.items() if k not in skip}
    ignored = {k: v for k, v in found.items()
               if k in skip and SC_KIND[k] != "info"}

    active = not whole and any(SC_KIND[k] != "info" for k in issues)
    if not active and not (with_ignored and (whole or ignored)
                           and any(SC_KIND[k] != "info" for k in found)):
        return None

    return {
        "uid": uid,
        "transform": transform,
        "shape": shape,
        "issues": issues,
        "ignored": ignored,
        "ignored_all": whole,
        "skip": sorted(skip),
        "blocked": _sc_blocked(shape),
    }


def _sc_scan_scene(with_ignored=False):
    report = []
    seen = set()
    ignore = _sc_ignore_load()

    for shape in cmds.ls(type="mesh", noIntermediate=True, long=True) or []:
        uid = cmds.ls(shape, uuid=True)[0]

        if uid in seen:
            continue

        seen.add(uid)
        entry = _sc_entry(shape, ignore, with_ignored)
        if entry is not None:
            report.append(entry)

    return report


def _sc_scan_one(transform, with_ignored=False):
    shape = _sc_shape_of(transform) if cmds.objExists(transform) else None
    if not shape:
        return None
    return _sc_entry(shape, _sc_ignore_load(), with_ignored)


def _sc_status(entry):
    """auto / manual / locked / ignored: what the list shows for a model."""
    if entry.get("ignored_all"):
        return "ignored"
    if entry["blocked"]:
        return "locked"
    if _sc_fixable(entry):
        return "auto"
    if any(SC_KIND[k] == "manual" for k in entry["issues"]):
        return "manual"
    return "ignored"


def _sc_components(entry, key):
    comp = dict((k, c) for k, _, _, c in SC_ISSUES)[key]
    ids = entry["issues"].get(key) or entry.get("ignored", {}).get(key) or []

    if not comp or not ids:
        return [entry["transform"]]

    return _sc_ranges("{}.{}".format(entry["transform"], comp), ids)


def _sc_fixable(entry):
    return (not entry["blocked"] and not entry.get("ignored_all")
            and any(SC_KIND[k] == "fix" for k in entry["issues"]))


def _sc_shape_of(transform):
    return (cmds.listRelatives(
        transform, shapes=True, noIntermediate=True,
        fullPath=True, type="mesh"
    ) or [None])[0]


def _sc_apply_fixes(transform, skip=(), ngon_mode="quads", clean_history=False):
    """Fixes in a fixed order. Same result on a copy and the original.
    Problems in skip (ignored by the user) are left alone."""
    def scan():
        found = _sc_scan(_sc_shape_of(transform))
        for key in skip:
            if key in found:
                found[key] = []
        return found

    r = scan()

    if r["no_material"]:
        cmds.sets(
            _sc_ranges(transform + ".f", r["no_material"]),
            edit=True, forceElement="initialShadingGroup"
        )

    if r["zero_edges"]:
        verts = cmds.polyListComponentConversion(
            _sc_ranges(transform + ".e", r["zero_edges"]), toVertex=True
        )
        cmds.polyMergeVertex(verts, distance=SC_TOL * 10,
                             constructionHistory=True)
        r = scan()

    if r["zero_faces"]:
        # Faces whose corners all sit on one spot.
        verts = cmds.polyListComponentConversion(
            _sc_ranges(transform + ".f", r["zero_faces"]), toVertex=True
        )
        cmds.polyMergeVertex(verts, distance=SC_TOL * 10,
                             constructionHistory=True)
        r = scan()

    if r["duplicate"]:
        cmds.polyDelFacet(_sc_ranges(transform + ".f", r["duplicate"]),
                          constructionHistory=True)
        r = scan()

    if r["flipped"]:
        cmds.polyNormal(transform, normalMode=2, userNormalMode=0,
                        constructionHistory=True)
        r = scan()

    for vid in sorted(r["nm_vertices"], reverse=True):
        # Split the bow-tie, then sew each fan back together.
        # Only edges at this one spot are sewn.
        spot = cmds.pointPosition("{}.vtx[{}]".format(transform, vid))
        cmds.polySplitVertex("{}.vtx[{}]".format(transform, vid),
                             constructionHistory=True)
        pts = _sc_om.MFnMesh(
            _sc_dag(_sc_shape_of(transform))
        ).getPoints(_sc_om.MSpace.kWorld)
        here = [
            i for i, p in enumerate(pts)
            if (_sc_om.MVector(p) - _sc_om.MVector(*spot)).length() < SC_TOL
        ]
        edges = cmds.polyListComponentConversion(
            _sc_ranges(transform + ".vtx", here), toEdge=True
        ) or []
        border = cmds.polyListComponentConversion(
            edges, toEdge=True, border=True
        ) or []
        if border:
            cmds.polySewEdge(border, tolerance=SC_TOL,
                             texture=True, constructionHistory=True)
    if r["nm_vertices"]:
        r = scan()

    if r["ngons"]:
        if ngon_mode == "tri":
            # Last resort: Maya's own triangles = exactly the drawn shape.
            cmds.polyTriangulate(_sc_ranges(transform + ".f", r["ngons"]),
                                 constructionHistory=True)
        else:
            left = _sc_split_ngons(transform, r["ngons"], ngon_mode)
            if left:
                cmds.polyTriangulate(_sc_ranges(transform + ".f", left),
                                     constructionHistory=True)

    if clean_history:
        # The model had no history before: keep it that way.
        cmds.delete(transform, constructionHistory=True)


# ------------------------------------------------------------ n-gon -> quads
# Each n-gon is cut along its own corners only (no new points), into the
# best quads: corners close to 90 degrees, flat, no thin slivers. A
# triangle is used only where a quad cannot be made (odd corner count,
# or a bent face).

SC_NGON_MAX = 64      # bigger n-gons are cut into Maya's own triangles
SC_TRI_COST = 8.0     # one triangle costs more than any usable quad
SC_MODES = (
    ("quads", 0.02),          # quads may bend up to 2 % of their size
    ("flat quads", 0.0005),   # only flat quads
    ("tri", None),            # Maya's own triangles
)


def _sc_angle(a, b, c):
    """Corner angle at b, in degrees."""
    import math
    u = a - b
    v = c - b
    lu, lv = u.length(), v.length()
    if lu < 1e-12 or lv < 1e-12:
        return 0.0
    d = max(-1.0, min(1.0, (u * v) / (lu * lv)))
    return math.degrees(math.acos(d))


def _sc_quad_plan(points, bend, forbid=()):
    """Cuts [(i, j)] that split one face into quads, or None.
    points: corner positions in face order. forbid: (i, j) pairs that
    must not be cut (they already share another face)."""
    om = _sc_om
    n = len(points)
    if n < 5 or n > SC_NGON_MAX:
        return None

    P = [om.MVector(p) for p in points]

    # Face normal (Newell) and a flat 2D frame for the inside tests.
    N = om.MVector()
    for i in range(n):
        a, b = P[i], P[(i + 1) % n]
        N += om.MVector((a.y - b.y) * (a.z + b.z),
                        (a.z - b.z) * (a.x + b.x),
                        (a.x - b.x) * (a.y + b.y))
    if N.length() < 1e-12:
        return None
    N.normalize()

    U = None
    for i in range(1, n):
        d = P[i] - P[0]
        d = d - N * (d * N)
        if d.length() > 1e-9:
            U = d.normal()
            break
    if U is None:
        return None
    V = N ^ U
    Q = [((p - P[0]) * U, (p - P[0]) * V) for p in P]

    size = max(max(abs(x), abs(y)) for x, y in Q) or 1.0
    eps = size * size * 1e-9

    def cross(o, a, b):
        return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

    def on_seg(p, q, r):
        return (abs(cross(p, q, r)) <= eps
                and min(p[0], q[0]) - 1e-9 <= r[0] <= max(p[0], q[0]) + 1e-9
                and min(p[1], q[1]) - 1e-9 <= r[1] <= max(p[1], q[1]) + 1e-9)

    def hit(a, b, c, d):
        d1, d2 = cross(c, d, a), cross(c, d, b)
        d3, d4 = cross(a, b, c), cross(a, b, d)
        if (((d1 > eps and d2 < -eps) or (d1 < -eps and d2 > eps))
                and ((d3 > eps and d4 < -eps) or (d3 < -eps and d4 > eps))):
            return True
        return on_seg(c, d, a) or on_seg(c, d, b) or on_seg(a, b, c) or on_seg(a, b, d)

    # The flat outline must not cross itself.
    for i in range(n):
        for k in range(i + 2, n):
            if i == 0 and k == n - 1:
                continue
            if hit(Q[i], Q[(i + 1) % n], Q[k], Q[(k + 1) % n]):
                return None

    def left(a, b, c):
        return cross(a, b, c) > eps

    def left_on(a, b, c):
        return cross(a, b, c) >= -eps

    def in_cone(i, j):
        a0, a1, a2, b = Q[i - 1], Q[i], Q[(i + 1) % n], Q[j]
        if left_on(a1, a2, a0):
            return left(a1, b, a0) and left(b, a1, a2)
        return not (left_on(a1, b, a2) and left_on(b, a1, a0))

    forbid = set(tuple(sorted(x)) for x in forbid)
    ok = [[False] * n for _ in range(n)]
    for i in range(n):
        ok[i][(i + 1) % n] = ok[(i + 1) % n][i] = True
    for i in range(n):
        for j in range(i + 2, n):
            if i == 0 and j == n - 1:
                continue
            if (i, j) in forbid or not (in_cone(i, j) and in_cone(j, i)):
                continue
            good = True
            for k in range(n):
                k2 = (k + 1) % n
                if k in (i, j) or k2 in (i, j):
                    continue
                if hit(Q[i], Q[j], Q[k], Q[k2]):
                    good = False
                    break
            if good:
                ok[i][j] = ok[j][i] = True

    import math
    F = [(p.x, p.y, p.z) for p in P]

    def sub(a, b):
        return (a[0] - b[0], a[1] - b[1], a[2] - b[2])

    def length(a):
        return math.sqrt(a[0] * a[0] + a[1] * a[1] + a[2] * a[2])

    def corner(a, b, c):
        u, v = sub(F[a], F[b]), sub(F[c], F[b])
        lu, lv = length(u), length(v)
        if lu < 1e-12 or lv < 1e-12:
            return 0.0
        d = (u[0] * v[0] + u[1] * v[1] + u[2] * v[2]) / (lu * lv)
        return math.degrees(math.acos(max(-1.0, min(1.0, d))))

    def tri_cost(i, k, j):
        if cross(Q[i], Q[k], Q[j]) <= eps:
            return None
        small = min(corner(j, i, k), corner(i, k, j), corner(k, j, i))
        return SC_TRI_COST + max(0.0, 20.0 - small) / 20.0

    def quad_cost(i, k, l, j):
        c = (i, k, l, j)
        for m in range(4):
            if cross(Q[c[m]], Q[c[(m + 1) % 4]], Q[c[(m + 2) % 4]]) <= eps:
                return None
        d1, d2 = sub(F[k], F[i]), sub(F[l], F[i])
        nrm = (d1[1] * d2[2] - d1[2] * d2[1],
               d1[2] * d2[0] - d1[0] * d2[2],
               d1[0] * d2[1] - d1[1] * d2[0])
        ln = length(nrm)
        diag = max(length(sub(F[i], F[l])), length(sub(F[k], F[j])), 1e-12)
        dev = 0.0
        if ln > 1e-12:
            w = sub(F[j], F[i])
            dev = abs(w[0] * nrm[0] + w[1] * nrm[1] + w[2] * nrm[2]) / ln / diag
        if dev > bend:
            return None
        angles = [corner(c[m - 1], c[m], c[(m + 1) % 4]) for m in range(4)]
        if min(angles) <= 5.0:
            return None
        sides = [length(sub(F[c[m]], F[c[(m + 1) % 4]])) for m in range(4)]
        stretch = max(sides) / max(min(sides), 1e-12)
        return (sum(abs(a - 90.0) for a in angles) / 90.0
                + 0.05 * min(stretch, 20.0) + 20.0 * dev)

    INF = float("inf")
    best = [[INF] * n for _ in range(n)]
    pick = [[None] * n for _ in range(n)]
    for i in range(n - 1):
        best[i][i + 1] = 0.0

    for span in range(2, n):
        for i in range(0, n - span):
            j = i + span
            if not ok[i][j] and not (i == 0 and j == n - 1):
                continue
            bi, top, choice = best[i], INF, None
            for k in range(i + 1, j):
                bik = bi[k]
                if bik == INF:
                    continue
                bk = best[k]
                if bk[j] < INF and bik + bk[j] + SC_TRI_COST < top:
                    t = tri_cost(i, k, j)
                    if t is not None and bik + bk[j] + t < top:
                        top, choice = bik + bk[j] + t, (k,)
                for l in range(k + 1, j):
                    base = bik + bk[l] + best[l][j]
                    # quads cost >= 0: skip what cannot win.
                    if base >= top:
                        continue
                    q = quad_cost(i, k, l, j)
                    if q is not None and base + q < top:
                        top, choice = base + q, (k, l)
            best[i][j] = top
            pick[i][j] = choice

    if best[0][n - 1] == INF:
        return None

    cuts = []
    todo = [(0, n - 1)]
    while todo:
        i, j = todo.pop()
        choice = pick[i][j]
        if not choice:
            continue
        corners = (i,) + choice + (j,)
        for a, b in zip(corners, corners[1:]):
            if b - a > 1:
                cuts.append((a, b))
                todo.append((a, b))
    return cuts


def _sc_split_ngons(transform, faces, mode):
    """Cut n-gons into quads. Returns the faces that could not be cut."""
    bend = dict(SC_MODES)[mode]
    shape = _sc_shape_of(transform)
    dag = _sc_dag(shape)
    fn = _sc_om.MFnMesh(dag)
    pts = fn.getPoints(_sc_om.MSpace.kWorld)
    counts, flat = fn.getVertices()

    polys = []
    faces_of = {}
    at = 0
    for f, n in enumerate(counts):
        vs = list(flat[at:at + n])
        at += n
        polys.append(vs)
        for v in vs:
            faces_of.setdefault(v, set()).add(f)

    it = _sc_om.MItMeshPolygon(dag)
    plan = []
    used = set()
    left = []

    for f in faces:
        it.setIndex(f)
        vs = polys[f]
        n = len(vs)
        if it.isHoled() or len(set(vs)) != n:
            left.append(f)
            continue

        forbid = [(a, b) for a in range(n) for b in range(a + 2, n)
                  if (faces_of[vs[a]] & faces_of[vs[b]]) - {f}]
        cuts = _sc_quad_plan([pts[v] for v in vs], bend, forbid)
        pairs = [frozenset((vs[a], vs[b])) for a, b in cuts or []]

        if cuts is None or any(p in used for p in pairs):
            left.append(f)
            continue

        used.update(pairs)
        plan += [(vs[a], vs[b]) for a, b in cuts]

    for a, b in plan:
        cmds.polyConnectComponents(
            ["{}.vtx[{}]".format(transform, a),
             "{}.vtx[{}]".format(transform, b)],
            constructionHistory=True)

    if not left:
        return []

    # Whatever is still an n-gon now could not be cut into quads.
    counts = _sc_om.MFnMesh(_sc_dag(_sc_shape_of(transform))).getVertices()[0]
    return [f for f, k in enumerate(counts) if k > 4]


# ------------------------------------------------------------ safety check
def _sc_fingerprint(transform):
    """What must not change: points, drawn surface, open edges."""
    shape = _sc_shape_of(transform)
    dag = _sc_dag(shape)
    fn = _sc_om.MFnMesh(dag)
    pts = fn.getPoints(_sc_om.MSpace.kWorld)
    spots = {(round(p.x, 3), round(p.y, 3), round(p.z, 3)) for p in pts}
    counts, flat = fn.getVertices()
    tri_counts, tri_flat = fn.getTriangles()

    # Surface as Maya draws it (its own triangles), each face once,
    # so lamina copies do not count twice.
    area = 0.0
    seen = set()
    at = 0
    t_at = 0
    V = _sc_om.MVector
    for f, n in enumerate(counts):
        key = tuple(sorted(
            (round(pts[v].x, 4), round(pts[v].y, 4), round(pts[v].z, 4))
            for v in flat[at:at + n]))
        at += n
        tris = tri_counts[f]
        if key not in seen:
            seen.add(key)
            for t in range(tris):
                a, b, c = tri_flat[t_at + 3 * t:t_at + 3 * t + 3]
                pa = V(pts[a])
                area += ((V(pts[b]) - pa) ^ (V(pts[c]) - pa)).length() * 0.5
        t_at += 3 * tris

    r = _sc_scan(shape)
    return spots, area, len(r["borders"]), len(r["nm_edges"])


def _sc_shape_change(before, after):
    """None if the shape is the same, else why not (for the list)."""
    spots_b, area_b, border_b, nm_b = before
    spots_a, area_a, border_a, nm_a = after
    if not spots_a <= spots_b:
        return "a point would move"
    if abs(area_a - area_b) > max(1e-6, area_b * 0.005):
        return "surface would change {:.2f}%".format(
            100.0 * abs(area_a - area_b) / max(area_b, 1e-12))
    if border_a > border_b:
        return "it would get new open edges"
    if nm_a > nm_b:
        return "it would get new non-manifold edges"
    return None


def _sc_same_shape(before, after):
    return _sc_shape_change(before, after) is None


_SC_NOTES = {}


def _sc_fix_entry(entry):
    """True if fixed. Tries each way on a hidden copy first, best first.
    The result (how, or why not) goes to _SC_NOTES[uid]."""
    transform = entry["transform"]
    skip = entry.get("skip", ())
    clean = not cmds.listHistory(_sc_shape_of(transform), pruneDagObjects=True)
    before = _sc_fingerprint(transform)
    has_ngons = "ngons" in entry["issues"]
    why = None

    for mode, _ in (SC_MODES if has_ngons else SC_MODES[:1]):
        copy = cmds.duplicate(transform, returnRootsOnly=True)[0]
        copy = cmds.ls(copy, long=True)[0]
        try:
            for child in cmds.listRelatives(
                copy, children=True, fullPath=True, type="transform"
            ) or []:
                cmds.delete(child)
            _sc_apply_fixes(copy, skip, mode, False)
            why = _sc_shape_change(before, _sc_fingerprint(copy))
        except Exception as exc:
            why = "error: {}".format(exc)
        finally:
            cmds.delete(copy)

        if why is None:
            break
        print("[Auto Fix]", transform, mode, "->", why)

    if why is not None:
        _SC_NOTES[entry.get("uid")] = "Not fixed: " + why
        return False

    def sides():
        counts = _sc_om.MFnMesh(
            _sc_dag(_sc_shape_of(transform))).getVertices()[0]
        return list(counts).count(3), list(counts).count(4)

    tri0, quad0 = sides()
    _sc_apply_fixes(transform, skip, mode, clean)
    why = _sc_shape_change(before, _sc_fingerprint(transform))
    if why is not None:
        raise RuntimeError("{} changed shape ({}).".format(transform, why))

    note = "Fixed"
    if has_ngons:
        tri1, quad1 = sides()
        note = "Fixed, n-gons cut into {} quads, {} triangles".format(
            max(0, quad1 - quad0), max(0, tri1 - tri0))
        if mode != "quads":
            note += " (the faces are bent)"
    _SC_NOTES[entry.get("uid")] = note
    return True


def _sc_fix(entries):
    """Fix many models as ONE undo step. Returns (fixed, skipped)."""
    import uuid

    chunk = "ME Auto Fix " + uuid.uuid4().hex[:8]
    fixed, skipped = [], []
    error = None
    selection = cmds.ls(selection=True, long=True) or []

    cmds.undoInfo(openChunk=True, chunkName=chunk)

    try:
        for entry in entries:
            if not _sc_fixable(entry) or not cmds.objExists(entry["transform"]):
                skipped.append(entry)
            elif _sc_fix_entry(entry):
                fixed.append(entry)
            else:
                skipped.append(entry)

        cmds.select([x for x in selection if cmds.objExists(x)],
                    replace=True)

    except Exception as exc:
        error = exc

    finally:
        cmds.undoInfo(closeChunk=True)

    if error is not None:
        if cmds.undoInfo(query=True, undoName=True) == chunk:
            cmds.undo()
        raise error

    return fixed, skipped


def _sc_fix_message(fixed, skipped, tried):
    import re
    quads = tris = 0
    for e in fixed:
        m = re.search(r"into (\d+) quads, (\d+) triangles",
                      _SC_NOTES.get(e.get("uid"), ""))
        if m:
            quads += int(m.group(1))
            tris += int(m.group(2))
    text = "Fixed {} model(s)".format(len(fixed))
    if quads or tris:
        text += " (n-gons cut into {} quads, {} triangles)".format(quads, tris)
    left = [e for e in skipped if e in tried and _sc_fixable(e)]
    if left:
        text += ". {} not fixed, the shape would change: hover \"Not fixed\" in the list".format(
            len(left))
    return text + ". Undo: Ctrl+Z."


def _sc_summary(report):
    fix = sum(1 for e in report if _sc_fixable(e))
    return "{} model(s) with problems, {} can be fixed with AUTO FIX".format(
        len(report), fix)


_SC_COLOR = {
    "auto": "#7ccf8a",
    "manual": "#e0a05a",
    "locked": "#d9776f",
    "ignored": "#7d7d7d",
}
_SC_STATUS_TEXT = {
    "auto": "Auto fix",
    "manual": "By hand",
    "locked": "Locked",
    "ignored": "Ignored",
}
_SC_ORDER = {"auto": 0, "manual": 1, "locked": 2, "ignored": 3}
_SC_ROLE = QtCore.Qt.ItemDataRole.UserRole
_SC_GEOMETRY = "ME_SceneCheckGeometry"


def _sc_view_panel():
    """The 3D view to frame / isolate in: the focused one, else the first."""
    try:
        panel = cmds.getPanel(withFocus=True)
        if panel and cmds.getPanel(typeOf=panel) == "modelPanel":
            return panel
        for panel in cmds.getPanel(visiblePanels=True) or []:
            if cmds.getPanel(typeOf=panel) == "modelPanel":
                return panel
    except Exception:
        pass
    return None


def _sc_frame():
    """Like F in the viewport: fit the selection."""
    panel = _sc_view_panel()
    if panel:
        camera = cmds.modelPanel(panel, query=True, camera=True)
        cmds.viewFit(camera, animate=True)
    else:
        cmds.viewFit("persp")


def _sc_isolate(transforms):
    """Isolate these models in the 3D view, or turn isolate off.
    Returns True (on), False (off) or None (no 3D view)."""
    panel = _sc_view_panel()
    if not panel:
        return None

    if cmds.isolateSelect(panel, query=True, state=True):
        mel.eval('enableIsolateSelect "{}" 0;'.format(panel))
        return False

    keep = cmds.ls(selection=True, long=True) or []
    cmds.select(transforms, replace=True)
    mel.eval('enableIsolateSelect "{}" 1;'.format(panel))
    cmds.select([x for x in keep if cmds.objExists(x.split(".")[0])],
                replace=True)
    return True


def _sc_exec_menu(menu, where):
    run = getattr(menu, "exec", None) or getattr(menu, "exec_")
    return run(where)


class _SceneCheckTree(QtWidgets.QTreeWidget):
    """F = frame, I = isolate. Other keys work as usual (arrows)."""

    KEYS = (QtCore.Qt.Key.Key_F, QtCore.Qt.Key.Key_I)

    def __init__(self, owner):
        super(_SceneCheckTree, self).__init__()
        self.owner = owner

    def _ours(self, event):
        return (event.key() in self.KEYS
                and not (event.modifiers()
                         & ~QtCore.Qt.KeyboardModifier.KeypadModifier))

    def event(self, event):
        # Take F and I before Maya's hotkeys see them.
        if (event.type() == QtCore.QEvent.Type.ShortcutOverride
                and self._ours(event)):
            event.accept()
            return True
        return super(_SceneCheckTree, self).event(event)

    def keyPressEvent(self, event):
        if self._ours(event):
            if event.key() == QtCore.Qt.Key.Key_F:
                self.owner.frame()
            else:
                self.owner.isolate()
            event.accept()
            return
        super(_SceneCheckTree, self).keyPressEvent(event)


class _SceneCheckWindow(QtWidgets.QDialog):

    def __init__(self):
        parent = None
        try:
            parent = wrapInstance(
                int(omui.MQtUtil.mainWindow()), QtWidgets.QWidget)
        except Exception:
            pass

        super(_SceneCheckWindow, self).__init__(parent)
        self.setObjectName(UI_ROOT)
        self.setStyleSheet(ui_style())
        self.setWindowTitle("Scene Check")
        self.setWindowFlags(self.windowFlags() | QtCore.Qt.WindowType.Tool)
        self.resize(560, 560)
        self.entries = {}
        self._busy = False

        layout = QtWidgets.QVBoxLayout(self)
        self.status = QtWidgets.QLabel()
        self.status.setWordWrap(True)
        layout.addWidget(self.status)

        # Search + filter
        bar = QtWidgets.QHBoxLayout()
        self.search = QtWidgets.QLineEdit()
        self.search.setPlaceholderText("Search model name...")
        self.search.setClearButtonEnabled(True)
        self.search.textChanged.connect(self.apply_filter)
        bar.addWidget(self.search, 1)

        self.filter = UiCombo()
        for key in ("all", "auto", "manual", "locked"):
            self.filter.addItem(key, key)
        self.filter.currentIndexChanged.connect(self.apply_filter)
        bar.addWidget(self.filter)

        self.show_ignored = UiSwitch("Show ignored")
        self.show_ignored.toggled.connect(self.recheck)
        bar.addWidget(self.show_ignored)
        layout.addLayout(bar)

        self.tree = _SceneCheckTree(self)
        self.tree.setHeaderLabels(["Model", "Problems", "Status"])
        self.tree.setRootIsDecorated(True)
        self.tree.setUniformRowHeights(True)
        self.tree.setAlternatingRowColors(True)
        self.tree.setSelectionMode(
            QtWidgets.QAbstractItemView.SelectionMode.ExtendedSelection)
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(
            0, QtWidgets.QHeaderView.ResizeMode.Interactive)
        header.setSectionResizeMode(
            1, QtWidgets.QHeaderView.ResizeMode.Stretch)
        header.setSectionResizeMode(
            2, QtWidgets.QHeaderView.ResizeMode.ResizeToContents)
        self.tree.setColumnWidth(0, 170)
        self.tree.itemSelectionChanged.connect(self.select_in_maya)
        self.tree.itemDoubleClicked.connect(self.frame)
        self.tree.setContextMenuPolicy(
            QtCore.Qt.ContextMenuPolicy.CustomContextMenu)
        self.tree.customContextMenuRequested.connect(self.show_menu)
        layout.addWidget(self.tree)

        hint = QtWidgets.QLabel(
            "Up / Down: next model    F: frame    I: isolate on / off    "
            "Right click: more\n"
            "Open a model (arrow) to see its problems; click a problem "
            "to select its faces / edges.")
        hint.setWordWrap(True)
        hint.setObjectName("uiDim")
        layout.addWidget(hint)

        row = QtWidgets.QHBoxLayout()
        for label, slot in (("Recheck", self.recheck),
                            ("Fix Selected", self.fix_selected),
                            ("Fix All", self.fix_all)):
            button = QtWidgets.QPushButton(label)
            button.clicked.connect(slot)
            row.addWidget(button)
        layout.addLayout(row)

        self.restore_geometry()

    # ---------------------------------------------------------- place
    def restore_geometry(self):
        try:
            if not cmds.optionVar(exists=_SC_GEOMETRY):
                return
            x, y, w, h = [int(v) for v in
                          cmds.optionVar(query=_SC_GEOMETRY).split(",")]
            center = QtCore.QPoint(x + w // 2, y + h // 2)
            if QtGui.QGuiApplication.screenAt(center) is None:
                self.resize(w, h)
                return
            self.setGeometry(x, y, w, h)
        except Exception:
            pass

    def save_geometry(self):
        try:
            g = self.geometry()
            cmds.optionVar(stringValue=(
                _SC_GEOMETRY,
                "{},{},{},{}".format(g.x(), g.y(), g.width(), g.height())))
        except Exception:
            pass

    def hideEvent(self, event):
        self.save_geometry()
        super(_SceneCheckWindow, self).hideEvent(event)

    # ---------------------------------------------------------- list
    @staticmethod
    def key_of(item):
        return item.data(0, _SC_ROLE) if item is not None else None

    def save_state(self):
        tree = self.tree
        current = tree.currentItem()
        top = current
        while top is not None and top.parent() is not None:
            top = top.parent()
        return {
            "selected": [self.key_of(i) for i in tree.selectedItems()],
            "current": self.key_of(current),
            "row": tree.indexOfTopLevelItem(top) if top is not None else -1,
            "open": set(
                self.key_of(tree.topLevelItem(i))[0]
                for i in range(tree.topLevelItemCount())
                if tree.topLevelItem(i).isExpanded()),
            "scroll": tree.verticalScrollBar().value(),
        }

    def restore_state(self, state):
        tree = self.tree
        items = {}
        for i in range(tree.topLevelItemCount()):
            top = tree.topLevelItem(i)
            items[self.key_of(top)] = top
            for j in range(top.childCount()):
                items[self.key_of(top.child(j))] = top.child(j)
            if self.key_of(top)[0] in state["open"]:
                top.setExpanded(True)

        current = items.get(state["current"])
        if current is None and state["row"] >= 0 and tree.topLevelItemCount():
            # The model was fixed: stay at the same row.
            current = tree.topLevelItem(
                min(state["row"], tree.topLevelItemCount() - 1))
        if current is not None:
            tree.setCurrentItem(current, 0,
                                QtCore.QItemSelectionModel.SelectionFlag.NoUpdate)
        for key in state["selected"]:
            if key in items:
                items[key].setSelected(True)

        bar = tree.verticalScrollBar()
        tree.updateGeometries()
        bar.setValue(state["scroll"])
        QtCore.QTimer.singleShot(0, lambda: bar.setValue(state["scroll"]))

    def fill(self, report):
        state = self.save_state()
        self._busy = True
        self.tree.setUpdatesEnabled(False)

        try:
            self.tree.clear()
            self.entries = dict((e["uid"], e) for e in report)
            counts = {"auto": 0, "manual": 0, "locked": 0, "ignored": 0}

            def order(entry):
                return (_SC_ORDER[_sc_status(entry)],
                        entry["transform"].rsplit("|", 1)[-1].lower())

            for entry in sorted(report, key=order):
                self.tree.addTopLevelItem(self.make_item(entry))
                counts[_sc_status(entry)] += 1

            shown = len(report) - counts["ignored"]
            for i, (key, text) in enumerate((
                    ("all", "All"), ("auto", "Auto fix"),
                    ("manual", "By hand"), ("locked", "Locked"))):
                n = len(report) if key == "all" else counts[key]
                self.filter.setItemText(i, "{} ({})".format(text, n))

            active = [e for e in report if not e.get("ignored_all")]
            text = (_sc_summary(active) if shown
                    else "No problems found in the scene.")
            ignored = len(cmds.ls(list(_sc_ignore_load())) or [])
            if ignored:
                text += "  |  {} model(s) with ignored problems".format(ignored)
            self.status.setText(text)

            self.apply_filter()
            self.restore_state(state)
        finally:
            self.tree.setUpdatesEnabled(True)
            self._busy = False

    def make_item(self, entry):
        status = _sc_status(entry)
        name = entry["transform"].rsplit("|", 1)[-1]
        problems = []
        for key, _, kind, _ in SC_ISSUES:
            if key in entry["issues"] and kind != "info":
                n = len(entry["issues"][key])
                problems.append(SC_SHORT[key] if key == "neg_scale"
                                else "{} {}".format(SC_SHORT[key], n))

        top = QtWidgets.QTreeWidgetItem(
            [name, ", ".join(problems) or "-", _SC_STATUS_TEXT[status]])
        top.setData(0, _SC_ROLE, (entry["uid"], None))
        top.setToolTip(0, entry["transform"])
        top.setToolTip(1, ", ".join(problems))
        color = QtGui.QBrush(QtGui.QColor(_SC_COLOR[status]))
        top.setForeground(2, color)
        if status == "ignored":
            for col in range(3):
                top.setForeground(col, color)
        if entry["blocked"]:
            top.setToolTip(2, "AUTO FIX skips it: " + entry["blocked"])
        note = _SC_NOTES.get(entry["uid"], "")
        if note.startswith("Not fixed") and status == "auto":
            # AUTO FIX tried and kept the model as it was: say why.
            top.setText(2, "Not fixed")
            top.setForeground(2, QtGui.QBrush(QtGui.QColor(_SC_COLOR["manual"])))
            for col in range(3):
                top.setToolTip(col, note)

        rows = [(k, entry["issues"][k], False) for k, _, _, _ in SC_ISSUES
                if k in entry["issues"]]
        rows += [(k, entry["ignored"][k], True) for k, _, _, _ in SC_ISSUES
                 if k in entry.get("ignored", {})]

        for key, ids, ignored in rows:
            kind = SC_KIND[key]
            if ignored:
                state = "ignored"
            elif kind == "fix" and not entry["blocked"]:
                state = "auto"
            elif kind == "info":
                state = None
            else:
                state = "manual"

            count = "" if key == "neg_scale" else str(len(ids))
            child = QtWidgets.QTreeWidgetItem([
                SC_LABEL[key], count,
                _SC_STATUS_TEXT[state] if state else "info"])
            child.setData(0, _SC_ROLE, (entry["uid"], key))
            brush = QtGui.QBrush(QtGui.QColor(_SC_COLOR.get(state, "#9a9a9a")))
            child.setForeground(0, brush)
            child.setForeground(2, brush)
            if key in SC_HELP:
                for col in range(3):
                    child.setToolTip(col, SC_HELP[key])
            top.addChild(child)

        return top

    def apply_filter(self, *args):
        word = self.search.text().strip().lower()
        want = self.filter.currentData() or "all"
        for i in range(self.tree.topLevelItemCount()):
            item = self.tree.topLevelItem(i)
            entry = self.entries.get(self.key_of(item)[0])
            status = _sc_status(entry) if entry else "ignored"
            hide = (word and word not in item.text(0).lower()) or (
                want != "all" and status != want)
            item.setHidden(bool(hide))

    # ---------------------------------------------------------- Maya
    def picked(self):
        out = []
        for item in self.tree.selectedItems():
            if item.isHidden():
                continue
            uid, key = self.key_of(item)
            if uid in self.entries:
                out.append((self.entries[uid], key))
        return out

    def picked_entries(self):
        out = []
        for entry, _ in self.picked():
            if entry not in out:
                out.append(entry)
        return out

    def select_in_maya(self):
        if self._busy:
            return
        items = []
        for entry, key in self.picked():
            if not cmds.objExists(entry["transform"]):
                continue
            items += ([entry["transform"]] if key is None
                      else _sc_components(entry, key))
        try:
            cmds.select(items, replace=True)
            if any("." in x for x in items):
                cmds.hilite([x.split(".")[0] for x in items])
        except Exception:
            self.status.setText("The scene changed. Press Recheck.")

    def frame(self, *args):
        if not self.picked():
            self.status.setText("Select a model in the list, then press F.")
            return
        self.select_in_maya()
        try:
            _sc_frame()
        except Exception as exc:
            self.status.setText("Could not frame: {}".format(exc))

    def isolate(self, *args):
        models = [e["transform"] for e in self.picked_entries()
                  if cmds.objExists(e["transform"])]
        try:
            on = _sc_isolate(models)
        except Exception as exc:
            self.status.setText("Could not isolate: {}".format(exc))
            return
        if on is None:
            self.status.setText("No 3D view found for isolate.")
        elif on and not models:
            self.status.setText("Select a model in the list, then press I.")
        else:
            self.status.setText("Isolate on (press I again to show all)."
                                if on else "Isolate off.")

    # ---------------------------------------------------------- actions
    def recheck(self, *args):
        global _SC_REPORT
        _SC_REPORT = _sc_scan_scene(with_ignored=self.show_ignored.isChecked())
        self.fill(_SC_REPORT)

    def recheck_one(self, uid):
        global _SC_REPORT
        old = self.entries.get(uid)
        if old is None:
            return
        new = _sc_scan_one(old["transform"], self.show_ignored.isChecked())
        report = []
        for entry in _SC_REPORT:
            if entry["uid"] != uid:
                report.append(entry)
            elif new is not None:
                report.append(new)
        _SC_REPORT = report
        self.fill(_SC_REPORT)

    def ignore(self, uid, key, on):
        _sc_ignore_set(uid, key, on)
        self.recheck_one(uid)

    def build_menu(self, item):
        uid, key = self.key_of(item)
        entry = self.entries.get(uid)
        if entry is None:
            return None
        if not item.isSelected():
            self.tree.clearSelection()
            item.setSelected(True)

        menu = QtWidgets.QMenu(self)
        menu.addAction("Frame   (F)", self.frame)
        menu.addAction("Isolate on / off   (I)", self.isolate)
        menu.addSeparator()
        menu.addAction("Recheck this model", lambda: self.recheck_one(uid))
        fix = menu.addAction("Fix this model", lambda: self.run_fix([entry]))
        fix.setEnabled(_sc_fixable(entry))
        menu.addSeparator()

        if key is None:
            if entry.get("ignored_all"):
                menu.addAction("Stop ignoring this model",
                               lambda: self.ignore(uid, None, False))
            else:
                menu.addAction("Ignore this model",
                               lambda: self.ignore(uid, None, True))
        elif key in entry.get("ignored", {}):
            menu.addAction("Stop ignoring this problem",
                           lambda: self.ignore(uid, key, False))
        else:
            menu.addAction("Ignore this problem on this model",
                           lambda: self.ignore(uid, key, True))

        menu.addSeparator()
        name = entry["transform"].rsplit("|", 1)[-1]
        menu.addAction(
            "Copy name",
            lambda: QtWidgets.QApplication.clipboard().setText(name))
        return menu

    def show_menu(self, pos):
        item = self.tree.itemAt(pos)
        if item is None:
            return
        menu = self.build_menu(item)
        if menu is not None:
            _sc_exec_menu(menu, self.tree.viewport().mapToGlobal(pos))

    def run_fix(self, entries):
        try:
            fixed, skipped = _sc_fix(entries)
        except Exception as exc:
            self.status.setText("AUTO FIX stopped, nothing changed: {}".format(exc))
            return
        self.recheck()
        self.status.setText(_sc_fix_message(fixed, skipped, entries) + "  " +
                            _sc_summary([e for e in _SC_REPORT
                                         if not e.get("ignored_all")]))

    def fix_selected(self):
        entries = self.picked_entries()
        if not entries:
            self.status.setText("Select models in the list first.")
            return
        self.run_fix(entries)

    def fix_all(self):
        self.run_fix([e for e in _SC_REPORT if _sc_fixable(e)])


def _sc_open_window(report):
    global _SC_WINDOW

    if _SC_WINDOW is None:
        _SC_WINDOW = _SceneCheckWindow()

    if _SC_WINDOW.show_ignored.isChecked():
        _SC_WINDOW.recheck()
    else:
        _SC_WINDOW.fill(report)
    _SC_WINDOW.show()
    _SC_WINDOW.raise_()
    return _SC_WINDOW


def _sc_refresh_window():
    if _SC_WINDOW is not None and _SC_WINDOW.isVisible():
        if _SC_WINDOW.show_ignored.isChecked():
            _SC_WINDOW.recheck()
        else:
            _SC_WINDOW.fill(_SC_REPORT)


def _sc_button_check(self, *args):
    global _SC_REPORT

    cmds.waitCursor(state=True)
    try:
        _SC_REPORT = _sc_scan_scene()
    finally:
        cmds.waitCursor(state=False)

    for entry in _SC_REPORT:
        print("[Scene Check]", entry["transform"], ", ".join(
            "{} {}".format(label, len(entry["issues"][key]))
            for key, label, _, _ in SC_ISSUES if key in entry["issues"]))

    _sc_refresh_window()

    if _SC_REPORT:
        self.warning(_sc_summary(_SC_REPORT) + ". Press the list button.")
    else:
        self.info("Scene Check: no problems found")


def _sc_button_list(self, *args):
    global _SC_REPORT
    # Always fresh: the scene may have changed since the last check.
    cmds.waitCursor(state=True)
    try:
        _SC_REPORT = _sc_scan_scene()
    finally:
        cmds.waitCursor(state=False)
    _sc_open_window(_SC_REPORT)


def _sc_button_fix(self, *args):
    global _SC_REPORT

    _SC_REPORT = _sc_scan_scene()
    fixable = [e for e in _SC_REPORT if _sc_fixable(e)]

    if not fixable:
        self.info("AUTO FIX: nothing to fix automatically")
        return

    if cmds.confirmDialog(
        title="AUTO FIX",
        message=(
            "Repair {} model(s)?\n\n"
            "Each model is tested on a hidden copy first. If its "
            "shape would change, it is left as it is.\n"
            "Undo: Ctrl+Z."
        ).format(len(fixable)),
        button=["Fix", "Cancel"],
        defaultButton="Fix",
        cancelButton="Cancel",
        dismissString="Cancel"
    ) != "Fix":
        return

    cmds.waitCursor(state=True)
    try:
        fixed, skipped = _sc_fix(fixable)
    except Exception as exc:
        self.warning("AUTO FIX stopped, nothing changed: " + str(exc))
        return
    finally:
        cmds.waitCursor(state=False)

    _SC_REPORT = _sc_scan_scene()

    _sc_refresh_window()

    message = "AUTO FIX: " + _sc_fix_message(fixed, skipped, fixable).rstrip(".")
    if _SC_REPORT:
        message += ". Still to check by hand: {}. See the list.".format(
            len(_SC_REPORT))
    self.info(message)
    print("[Auto Fix]", message)


PrecisionTransformLive.scene_check = _sc_button_check
PrecisionTransformLive.scene_check_list = _sc_button_list
PrecisionTransformLive.auto_fix = _sc_button_fix


# ME_UNREAL_OPTIMIZE_V1
# UNREAL OPTIMIZE: Unreal uses a mesh's (or group's) own origin as
# its pivot, not the pivot shown in Maya. These tools move the origin
# to the Maya pivot. Nothing moves in the scene, instances stay
# instances. The result is measured, and undone if anything moved.

UE_TOL = 0.01  # cm
UE_PIVOTS = (
    "rotatePivot", "scalePivot",
    "rotatePivotTranslate", "scalePivotTranslate"
)
UE_CHANNELS = (
    "translate", "rotate", "scale", "rotatePivot", "scalePivot"
)
UE_KEEP = ("MWAY_OWNED_GRP",)


def _ue_uuid(node):
    return cmds.ls(node, uuid=True)[0]


def _ue_parent(path):
    return path.rsplit("|", 1)[0]


def _ue_unique(paths):
    """One path per node (an instanced node has several)."""
    found = {}
    for path in paths:
        found.setdefault(_ue_uuid(path), path)
    return list(found.values())


def _ue_protected(path):
    """True for locked nodes, e.g. another artist's MWAY preview."""
    parts = path.split("|")[1:]
    return any(
        cmds.lockNode(
            "|" + "|".join(parts[:i + 1]), query=True, lock=True
        )[0]
        for i in range(len(parts))
    )


def _ue_plugs(node, channels=UE_CHANNELS):
    for channel in channels:
        for axis in ("", "X", "Y", "Z"):
            yield "{}.{}{}".format(node, channel, axis)


def _ue_blocked(node, channels=UE_CHANNELS):
    if cmds.referenceQuery(node, isNodeReferenced=True):
        return "comes from a reference"

    for plug in _ue_plugs(node, channels):
        if cmds.getAttr(plug, lock=True):
            return plug.rsplit(".", 1)[1] + " is locked (use UNLOCK)"
        if cmds.connectionInfo(plug, isDestination=True):
            return plug.rsplit(".", 1)[1] + " is keyed or connected (use UNLOCK)"

    return None


def _ue_samples(shape):
    """World position of a few vertices, to prove nothing moved."""
    count = cmds.polyEvaluate(shape, vertex=True)
    ids = sorted({0, count // 4, count // 2, 3 * count // 4, count - 1})
    return [
        (i, cmds.xform(
            "{}.vtx[{}]".format(shape, i), query=True,
            worldSpace=True, translation=True
        ))
        for i in ids
    ]


def _ue_moved(before):
    moved = []
    for shape, samples in before.items():
        for i, old in samples:
            new = cmds.xform(
                "{}.vtx[{}]".format(shape, i), query=True,
                worldSpace=True, translation=True
            )
            if max(abs(a - b) for a, b in zip(old, new)) > UE_TOL:
                moved.append(_ue_parent(shape))
                break
    return moved


def _ue_local_pivot(node):
    """The Maya pivot of this path, in the node's own space."""
    world = _sc_om.MMatrix(cmds.xform(
        node, query=True, worldSpace=True, matrix=True
    ))
    return _sc_om.MPoint(cmds.xform(
        node, query=True, worldSpace=True, rotatePivot=True
    )) * world.inverse()


def _ue_set_origin(nodes, pivot):
    """Move the origin of these transforms to pivot (own space)."""
    shift = _sc_om.MMatrix([
        1, 0, 0, 0, 0, 1, 0, 0, 0, 0, 1, 0,
        pivot.x, pivot.y, pivot.z, 1
    ])
    old = [
        (n, _sc_om.MMatrix(cmds.xform(
            n, query=True, objectSpace=True, matrix=True
        )))
        for n in nodes
    ]
    for node, matrix in old:
        for attr in UE_PIVOTS:
            cmds.setAttr(node + "." + attr, 0, 0, 0, type="double3")
        cmds.xform(node, objectSpace=True, matrix=list(shift * matrix))


def _ue_mesh_job(shape):
    """(job, reason). job: shape path, all paths, all transforms."""
    paths = cmds.ls(shape, allPaths=True, long=True)
    nodes = _ue_unique([_ue_parent(p) for p in paths])

    for node in nodes:
        if cmds.listRelatives(
            node, children=True, type="transform", fullPath=True
        ):
            return None, "has objects parented under it"
        if len(cmds.listRelatives(
            node, shapes=True, noIntermediate=True, fullPath=True
        ) or []) != 1:
            return None, "has more than one shape"
        reason = _ue_blocked(node)
        if reason:
            return None, reason

    return (shape, paths, nodes), None


def _ue_group_job(group):
    """(job, reason). job: group path, group copies, children."""
    if group.rsplit("|", 1)[1] in UE_KEEP:
        return None, "is the MWAY root group"
    if cmds.listRelatives(group, shapes=True, fullPath=True):
        return None, "is an object, not a group"

    children = cmds.listRelatives(
        group, children=True, type="transform", fullPath=True
    ) or []
    if not children:
        return None, "is empty"

    parents = [
        cmds.listRelatives(c, allParents=True, fullPath=True)
        for c in children
    ]
    families = [{_ue_uuid(p) for p in found} for found in parents]
    if any(f != families[0] for f in families):
        return None, "shares only some of its parts with other groups"

    groups = _ue_unique(parents[0])
    children = _ue_unique(children)

    for node in groups:
        reason = _ue_blocked(node)
        if reason:
            return None, reason
    for node in children:
        reason = _ue_blocked(node, ("translate",))
        if reason:
            return None, "{}: {}".format(node.rsplit("|", 1)[1], reason)

    return (group, groups, children), None


def _ue_run(self, title, jobs, before, work):
    """Run work(job) for every job in one undo step, then verify."""
    import uuid

    chunk = "ME Unreal " + uuid.uuid4().hex[:8]
    selection = cmds.ls(selection=True, long=True) or []
    error = None

    cmds.undoInfo(openChunk=True, chunkName=chunk)
    cmds.waitCursor(state=True)
    try:
        for job in jobs:
            work(job)
        moved = _ue_moved(before)
        if moved:
            error = "these parts would move: " + ", ".join(moved[:5])
        if selection:
            cmds.select(selection, replace=True)
    except Exception as exc:
        error = str(exc)
    finally:
        cmds.waitCursor(state=False)
        cmds.undoInfo(closeChunk=True)

    if error:
        self._rollback_chunk(chunk)
        self.warning("{}: nothing changed, {}".format(title, error))
        return False
    return True


def _ue_ready(self):
    if cmds.currentUnit(query=True, linear=True) != "cm":
        self.warning("Set the working unit to centimeter first.")
        return False
    if not cmds.undoInfo(query=True, state=True):
        self.warning("Turn Undo on first.")
        return False
    return True


def _ue_report(self, title, message, skipped):
    for node, reason in skipped:
        print("[{}] skipped {}: {}".format(title, node, reason))
    if skipped:
        message += " | {} skipped, see Script Editor".format(len(skipped))
    print("[{}] {}".format(title, message))
    self.info("{}: {}".format(title, message))


def _ue_mesh_pivot(self, *args):
    title = "MESH PIVOT"
    if not _ue_ready(self):
        return

    selection = cmds.ls(selection=True, long=True, objectsOnly=True) or []
    if selection:
        shapes = cmds.ls(
            selection, dag=True, type="mesh",
            noIntermediate=True, long=True
        ) or []
    else:
        shapes = cmds.ls(
            type="mesh", noIntermediate=True, long=True
        ) or []

    shapes = [s for s in _ue_unique(shapes) if not _ue_protected(s)]
    jobs, skipped = [], []
    for shape in shapes:
        job, reason = _ue_mesh_job(shape)
        if job:
            jobs.append(job)
        else:
            skipped.append((_ue_parent(shape), reason))

    if not jobs:
        _ue_report(self, title, "nothing to do", skipped)
        return

    if not selection and cmds.confirmDialog(
        title=title,
        message=(
            "Nothing is selected.\n"
            "Fix the origin of all {} meshes in the scene?\n\n"
            "Their construction history is deleted. Undo: Ctrl+Z."
        ).format(len(jobs)),
        button=["Fix", "Cancel"],
        defaultButton="Fix",
        cancelButton="Cancel",
        dismissString="Cancel"
    ) != "Fix":
        return

    before = {p: _ue_samples(p) for job in jobs for p in job[1]}

    def work(job):
        shape, _paths, nodes = job
        pivot = _ue_local_pivot(_ue_parent(shape))
        cmds.delete(shape, constructionHistory=True)
        cmds.move(
            -pivot.x, -pivot.y, -pivot.z, shape + ".vtx[*]",
            relative=True, objectSpace=True
        )
        _ue_set_origin(nodes, pivot)

    if _ue_run(self, title, jobs, before, work):
        _ue_report(self, title, "{} mesh(es), {} copies in place".format(
            len(jobs), len(before)), skipped)


def _ue_group_pivot(self, *args):
    title = "GROUP PIVOT"
    if not _ue_ready(self):
        return

    selection = cmds.ls(
        selection=True, long=True, type="transform"
    ) or []
    if not selection:
        self.warning("Select the assembly groups first.")
        return

    jobs, skipped, done = [], [], set()
    for group in selection:
        if _ue_uuid(group) in done or _ue_protected(group):
            continue
        job, reason = _ue_group_job(group)
        if job:
            jobs.append(job)
            done.update(_ue_uuid(g) for g in job[1])
        else:
            skipped.append((group, reason))

    if not jobs:
        _ue_report(self, title, "nothing to do", skipped)
        return

    before = {
        shape: _ue_samples(shape)
        for job in jobs for group in job[1]
        for shape in cmds.ls(
            group, dag=True, type="mesh",
            noIntermediate=True, long=True
        ) or []
    }

    def work(job):
        group, groups, children = job
        pivot = _ue_local_pivot(group)
        for child in children:
            x, y, z = cmds.getAttr(child + ".translate")[0]
            cmds.setAttr(
                child + ".translate",
                x - pivot.x, y - pivot.y, z - pivot.z, type="double3"
            )
        _ue_set_origin(groups, pivot)

    if _ue_run(self, title, jobs, before, work):
        _ue_report(self, title, "{} group(s), {} parts in place".format(
            sum(len(job[1]) for job in jobs), len(before)), skipped)


def _ue_unlock(self, *args):
    """Unlock transforms and drop keys that block the pivot tools."""
    title = "UNLOCK"
    selection = cmds.ls(
        selection=True, long=True, type="transform"
    ) or []
    if not selection:
        self.warning("Select the skipped objects first.")
        return

    nodes = []
    for node in selection:
        nodes.append(node)
        for shape in cmds.listRelatives(
            node, shapes=True, noIntermediate=True, fullPath=True
        ) or []:
            nodes += [
                _ue_parent(p)
                for p in cmds.ls(shape, allPaths=True, long=True)
            ]

    count, left = 0, []
    cmds.undoInfo(openChunk=True, chunkName="ME Unreal Unlock")
    try:
        for node in _ue_unique(nodes):
            if _ue_protected(node) or cmds.referenceQuery(
                node, isNodeReferenced=True
            ):
                left.append((node, "is protected"))
                continue
            for plug in _ue_plugs(node):
                if cmds.getAttr(plug, lock=True):
                    cmds.setAttr(plug, lock=False)
                    count += 1
                for source in cmds.listConnections(
                    plug, source=True, destination=False, plugs=True
                ) or []:
                    kind = cmds.nodeType(source.split(".")[0])
                    if kind.startswith("animCurve"):
                        cmds.disconnectAttr(source, plug)
                        count += 1
                    else:
                        left.append((plug, "driven by " + source))
    finally:
        cmds.undoInfo(closeChunk=True)

    _ue_report(self, title, "{} channel(s) freed".format(count), left)


# ---------------------------------------------------------------
# EXPORT CHECK (v1.0.7): finds what makes an FBX arrive wrong in
# Unreal. Read-only, except the "Remove hidden old shapes" button.
# ---------------------------------------------------------------

UE_CHECK_WIN = "meUnrealExportCheck"
UE_GRID_WORDS = ("wall", "floor", "trim", "roof", "corner", "stair", "sweep")
UE_LEVELS = {"ERROR": 0, "WARN": 1, "INFO": 2}


def _ue_check_targets():
    """Transforms that own a mesh: selection, or the whole scene."""
    sel = cmds.ls(selection=True, long=True, objectsOnly=True) or []
    if sel:
        shapes = cmds.ls(sel, dag=True, type="mesh", long=True) or []
    else:
        shapes = cmds.ls(type="mesh", long=True) or []
    found = []
    for shape in shapes:
        for parent in cmds.listRelatives(
            shape, parent=True, fullPath=True
        ) or []:
            if parent not in found:
                found.append(parent)
    return _ue_unique(found)


def _ue_object_bounds(shape):
    sel = _sc_om.MSelectionList()
    sel.add(shape)
    points = _sc_om.MFnMesh(sel.getDagPath(0)).getPoints(
        _sc_om.MSpace.kObject
    )
    if not len(points):
        return None
    low = [min(p[i] for p in points) for i in range(3)]
    high = [max(p[i] for p in points) for i in range(3)]
    return low, high


def _ue_check_one(node):
    """[(level, text)], [hidden shapes that can be removed]"""
    issues, hidden = [], []
    if cmds.referenceQuery(node, isNodeReferenced=True):
        return issues, hidden

    shapes = cmds.listRelatives(
        node, shapes=True, fullPath=True, type="mesh"
    ) or []
    live = [s for s in shapes if not cmds.getAttr(s + ".intermediateObject")]
    dead = [s for s in shapes if cmds.getAttr(s + ".intermediateObject")]

    if not live:
        issues.append(("WARN", "only a hidden history shape (left by Separate / Duplicate Face) - do not export it"))
        return issues, hidden
    if len(live) > 1:
        issues.append(("WARN", "{} visible shapes in one object".format(len(live))))

    shape = live[0]
    history = cmds.listConnections(
        shape + ".inMesh", source=True, destination=False
    )
    if dead and not history:
        issues.append(("ERROR", "hidden old shape - FBX may export it instead"))
        hidden += dead
    elif history:
        issues.append(("WARN", "construction history - Delete History before export"))

    faces = cmds.polyEvaluate(shape, face=True)
    if not isinstance(faces, int) or faces == 0:
        issues.append(("ERROR", "empty mesh - Unreal import error"))
        return issues, hidden

    pivot = cmds.xform(node, query=True, objectSpace=True, rotatePivot=True)
    if max(abs(v) for v in pivot) > UE_TOL:
        issues.append(("WARN", "pivot is not the origin - use Mesh Pivot"))

    if any(v < 0 for v in cmds.getAttr(node + ".scale")[0]):
        issues.append(("WARN", "negative scale (mirrored)"))

    name = node.rsplit("|", 1)[1].lower()
    if any(word in name for word in UE_GRID_WORDS):
        bounds = _ue_object_bounds(shape)
        if bounds:
            low, high = bounds
            off = [v for v in low + high if abs(v - round(v)) > 0.05]
            if off:
                size = " x ".join("{:g}".format(round(h - l, 2)) for l, h in zip(low, high))
                issues.append(("WARN", "not on whole cm, size " + size))
            up = 1 if cmds.upAxis(query=True, axis=True) == "y" else 2
            if low[up] < -0.05:
                issues.append(("WARN", "starts {:g} cm below its origin".format(round(-low[up], 2))))

    reason = _ue_blocked(node)
    if reason:
        issues.append(("INFO", reason))
    return issues, hidden


def _ue_export_check(self, *args):
    _ue_check_run(self, _ue_check_targets())


def _ue_check_run(self, targets):
    targets = [t for t in targets if cmds.objExists(t)]
    rows, hidden = [], []
    for node in targets:
        issues, dead = _ue_check_one(node)
        hidden += dead
        for level, text in issues:
            rows.append((level, node, text))
    rows.sort(key=lambda r: (UE_LEVELS[r[0]], r[1]))
    _ue_check_window(self, targets, rows, hidden)


def _ue_remove_hidden(self, targets, hidden):
    hidden = [s for s in hidden if cmds.objExists(s)]
    if not hidden:
        return
    cmds.undoInfo(openChunk=True, chunkName="ME remove hidden shapes")
    try:
        cmds.delete(hidden)
    finally:
        cmds.undoInfo(closeChunk=True)
    self.info("EXPORT CHECK: {} hidden old shape(s) removed. Save the scene.".format(len(hidden)))
    _ue_check_run(self, targets)


def _ue_check_window(self, targets, rows, hidden):
    if cmds.window(UE_CHECK_WIN, exists=True):
        cmds.deleteUI(UE_CHECK_WIN)

    errors = sum(1 for r in rows if r[0] == "ERROR")
    warns = sum(1 for r in rows if r[0] == "WARN")
    notes = len(rows) - errors - warns
    if errors or warns:
        head = "{} error, {} warning, {} note  ({} objects checked)".format(
            errors, warns, notes, len(targets))
        color = (0.55, 0.25, 0.22) if errors else (0.55, 0.45, 0.2)
    else:
        head = "READY FOR EXPORT  ({} objects checked{})".format(
            len(targets), ", {} note".format(notes) if notes else "")
        color = (0.25, 0.45, 0.3)

    win = cmds.window(UE_CHECK_WIN, title="Unreal Export Check",
                      widthHeight=(560, 380), sizeable=True)
    form = cmds.formLayout(numberOfDivisions=100)
    title = cmds.text(label="  " + head, align="left", height=26,
                      font="boldLabelFont", backgroundColor=color)
    nodes = [r[1] for r in rows]
    lines = ["{:<6}{}  -  {}".format(r[0], r[1].rsplit("|", 1)[1], r[2]) for r in rows]

    def pick(*args):
        picked = cmds.textScrollList(box, query=True, selectIndexedItem=True) or []
        found = [nodes[i - 1] for i in picked if cmds.objExists(nodes[i - 1])]
        if found:
            cmds.select(found, replace=True)

    box = cmds.textScrollList(allowMultiSelection=True, append=lines or ["Nothing to fix."],
                              selectCommand=pick, font="fixedWidthFont")
    fix = cmds.button(label="Remove hidden old shapes ({})".format(len(hidden)),
                      enable=bool(hidden), height=26,
                      command=lambda *a: _ue_remove_hidden(self, targets, hidden))
    again = cmds.button(label="Check again", height=26,
                        command=lambda *a: _ue_check_run(self, targets))
    close = cmds.button(label="Close", height=26,
                        command=lambda *a: cmds.deleteUI(UE_CHECK_WIN))
    cmds.formLayout(
        form, edit=True,
        attachForm=[(title, "top", 4), (title, "left", 4), (title, "right", 4),
                    (box, "left", 4), (box, "right", 4),
                    (fix, "left", 4), (fix, "bottom", 4),
                    (again, "bottom", 4), (close, "bottom", 4), (close, "right", 4)],
        attachControl=[(box, "top", 4, title), (box, "bottom", 4, fix)],
        attachPosition=[(fix, "right", 2, 50), (again, "left", 2, 50),
                        (again, "right", 2, 75), (close, "left", 2, 75)])
    cmds.showWindow(win)
    print("[EXPORT CHECK] " + head)
    for line in lines:
        print("[EXPORT CHECK] " + line)


PrecisionTransformLive.unreal_mesh_pivot = _ue_mesh_pivot
PrecisionTransformLive.unreal_group_pivot = _ue_group_pivot
PrecisionTransformLive.unreal_unlock = _ue_unlock
PrecisionTransformLive.unreal_export_check = _ue_export_check


# ---------------------------------------------------------------
# SELECT 90 EDGES (v1.0.8): corner edges by the real angle between
# the two faces, so hard edges on a flat wall are not picked.
# ---------------------------------------------------------------

CE_MIN_ANGLE = 60.0
CE_MAX_ANGLE = 120.0


def _ce_corner_ids(shape):
    sel = _sc_om.MSelectionList()
    sel.add(shape)
    path = sel.getDagPath(0)
    mesh = _sc_om.MFnMesh(path)
    world = _sc_om.MSpace.kWorld
    normals = {}

    def normal(face):
        if face not in normals:
            normals[face] = mesh.getPolygonNormal(face, world)
        return normals[face]

    ids = []
    edge = _sc_om.MItMeshEdge(path)
    while not edge.isDone():
        faces = edge.getConnectedFaces()
        if len(faces) == 2:
            a, b = normal(faces[0]), normal(faces[1])
            # Zero area faces have no direction.
            if a.length() > 1e-6 and b.length() > 1e-6:
                angle = _sc_om.MAngle(a.angle(b)).asDegrees()
                if CE_MIN_ANGLE <= angle <= CE_MAX_ANGLE:
                    ids.append(edge.index())
        edge.next()
    return ids


def _ce_select(self, *args):
    picked = (
        cmds.ls(selection=True, long=True, objectsOnly=True)
        or cmds.ls(hilite=True, long=True)
        or []
    )
    shapes = cmds.ls(
        picked, dag=True, type="mesh", long=True, noIntermediate=True
    ) if picked else []
    shapes = list(dict.fromkeys(shapes or []))

    if not shapes:
        self.warning("Select one or more polygon models.")
        return

    edges, owners, total = [], [], 0
    for shape in shapes:
        ids = _ce_corner_ids(shape)
        if ids:
            total += len(ids)
            edges += _sc_ranges(shape + ".e", ids)
            owners += cmds.listRelatives(
                shape, parent=True, fullPath=True
            ) or []

    if not edges:
        self.warning("No 90 degree edges found.")
        return

    cmds.undoInfo(openChunk=True, chunkName="ME Select 90 Edges")
    try:
        # Edge mode, so CUT / SEW and Shift-click work right away.
        cmds.selectMode(component=True)
        cmds.selectType(allComponents=False)
        cmds.selectType(polymeshEdge=True)
        cmds.hilite(owners, replace=True)
        cmds.select(edges, replace=True)
    finally:
        cmds.undoInfo(closeChunk=True)

    self.info("{} corner edge(s) selected".format(total))


PrecisionTransformLive.select_corner_edges = _ce_select


_INSTANCE = None


def show():
    global _INSTANCE

    if _INSTANCE is not None:
        try:
            _INSTANCE.stop()
        except Exception:
            pass

    _INSTANCE = PrecisionTransformLive()
    return _INSTANCE



# ME_WORKSPACE_RESTORE_FIX_V1
# Persistent Maya Workspace integration

import maya.cmds as _me_cmds

_ME_UI_SCRIPT = (
    "import precision_transform_autostart as _pt; "
    "_pt._me_workspace_ui()"
)


def _me_workspace_ui():
    global _INSTANCE

    name = PrecisionTransformLive.NAME

    # Reuse the existing live panel.
    if _INSTANCE is not None:
        if _me_cmds.workspaceControl(
            name, exists=True
        ):
            return _INSTANCE

        try:
            _INSTANCE.stop()
        except Exception:
            pass

    # Build UI inside the restored control.
    _INSTANCE = PrecisionTransformLive()

    return _INSTANCE


def show():
    name = PrecisionTransformLive.NAME

    instance = _me_workspace_ui()

    if _me_cmds.workspaceControl(
        name, exists=True
    ):
        # Tell Maya how to rebuild this UI
        # when a saved workspace is restored.
        _me_cmds.workspaceControl(
            name,
            edit=True,
            uiScript=_ME_UI_SCRIPT
        )

        _me_cmds.workspaceControl(
            name,
            edit=True,
            restore=True
        )

    return instance


# ME_GITHUB_UPDATER_V1
# UPDATE button: installs a newer version from GitHub.
# Network is used only when the button is pressed.

_UPDATE_API = "https://api.github.com/repos/{repo}/commits/HEAD"
_UPDATE_RAW = "https://raw.githubusercontent.com/{repo}/{ref}/{name}"
_UPDATE_FILE = "precision_transform_autostart.py"


def _me_version_tuple(text):
    return tuple(int(x) for x in str(text).strip().split("."))


def _me_http_get(url, accept=None):
    import urllib.request

    headers = {
        "User-Agent": "PrecisionTransformLive",
        "Cache-Control": "no-cache"
    }

    if accept:
        headers["Accept"] = accept

    request = urllib.request.Request(url, headers=headers)

    with urllib.request.urlopen(request, timeout=15) as response:
        return response.read()


def _me_update_ref():
    # Read all files from one exact commit, so a
    # half-refreshed GitHub cache cannot mix versions.
    try:
        ref = _me_http_get(
            _UPDATE_API.format(repo=UPDATE_REPO),
            "application/vnd.github.sha"
        ).decode("ascii").strip()

        if len(ref) == 40:
            return ref

    except Exception:
        pass

    return "HEAD"


def _me_update_info():
    import json

    ref = _me_update_ref()

    info = json.loads(
        _me_http_get(
            _UPDATE_RAW.format(
                repo=UPDATE_REPO, ref=ref, name="version.json"
            )
        ).decode("utf-8-sig")
    )

    _me_version_tuple(info["version"])
    info["ref"] = ref
    return info


def _me_update_download(info):
    import hashlib
    import re

    data = _me_http_get(
        _UPDATE_RAW.format(
            repo=UPDATE_REPO, ref=info["ref"], name=_UPDATE_FILE
        )
    )

    if hashlib.sha256(data).hexdigest() != info["sha256"]:
        raise RuntimeError(
            "Downloaded file does not match version.json. "
            "Try again in a few minutes."
        )

    text = data.decode("utf-8")
    compile(text, _UPDATE_FILE, "exec")

    match = re.search(
        r'^__version__ = "([^"]+)"', text, re.MULTILINE
    )

    if not match or match.group(1) != info["version"]:
        raise RuntimeError("Version number mismatch.")

    return data


def _me_write_module(path, data):
    import importlib.util
    import os

    temp = path + ".download"

    with open(temp, "wb") as handle:
        handle.write(data)

    os.replace(temp, path)

    # Never let Maya reuse stale compiled code.
    try:
        os.remove(importlib.util.cache_from_source(path))
    except OSError:
        pass


def _me_reload_tool():
    import importlib
    import sys

    if _INSTANCE is not None:
        _INSTANCE.stop()

    module = importlib.reload(sys.modules[__name__])
    module.show()
    return module


def _me_install_update(data):
    import os

    path = os.path.splitext(os.path.abspath(__file__))[0] + ".py"

    with open(path, "rb") as handle:
        previous = handle.read()

    folder = os.path.join(
        os.path.dirname(path), "precision_transform_backups"
    )

    os.makedirs(folder, exist_ok=True)

    backup = os.path.join(
        folder,
        "precision_transform_v{}.py.bak".format(__version__)
    )

    with open(backup, "wb") as handle:
        handle.write(previous)

    # Keep these: reload replaces this module's globals.
    write_module = _me_write_module
    reload_tool = _me_reload_tool

    try:
        write_module(path, data)
        return reload_tool()

    except Exception as exc:
        write_module(path, previous)
        reload_tool()
        raise RuntimeError(
            "New version could not start, the previous "
            "version was restored. ({})".format(exc)
        )


def _me_update_message(message):
    _me_cmds.confirmDialog(
        title="Precision Transform Update",
        message=message,
        button=["OK"]
    )


def check_for_update(*args):
    message = _me_update_message

    if not UPDATE_REPO:
        message("The GitHub address is not set yet.")
        return

    try:
        _me_cmds.waitCursor(state=True)

        try:
            info = _me_update_info()
        finally:
            _me_cmds.waitCursor(state=False)

        latest = info["version"]

        if _me_version_tuple(latest) <= _me_version_tuple(
            __version__
        ):
            message(
                "You have the latest version (v{}).".format(
                    __version__
                )
            )
            return

        answer = _me_cmds.confirmDialog(
            title="Precision Transform Update",
            message=(
                "New version: v{}\nInstalled: v{}\n\n"
                "What's new:\n{}"
            ).format(
                latest, __version__, info.get("notes") or "-"
            ),
            button=["Update", "Cancel"],
            defaultButton="Update",
            cancelButton="Cancel",
            dismissString="Cancel"
        )

        if answer != "Update":
            return

        _me_cmds.waitCursor(state=True)

        try:
            data = _me_update_download(info)
        finally:
            _me_cmds.waitCursor(state=False)

        _me_install_update(data)
        message("Updated to v{}.".format(latest))

    except Exception as exc:
        message("Update failed:\n{}".format(exc))
