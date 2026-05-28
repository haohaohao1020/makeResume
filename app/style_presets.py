from PyQt6.QtCore import pyqtSignal, Qt
from PyQt6.QtGui import QFont, QColor, QTextCharFormat
from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QGroupBox, QComboBox
)

from app.i18n import tr


STYLE_PRESETS = {
    "body": {
        "name": "preset_body",
        "font_family": "Microsoft YaHei",
        "font_size": 10,
        "font_weight": "normal",
        "font_color": "#2C3E50",
        "alignment": "left",
        "line_spacing": 1.5,
        "description": "正文样式：标准字号、常规字重"
    },
    "heading": {
        "name": "preset_heading",
        "font_family": "Microsoft YaHei",
        "font_size": 16,
        "font_weight": "bold",
        "font_color": "#1A1A2E",
        "alignment": "left",
        "line_spacing": 1.3,
        "description": "标题样式：大号字号、加粗"
    },
    "subheading": {
        "name": "preset_subheading",
        "font_family": "Microsoft YaHei",
        "font_size": 12,
        "font_weight": "bold",
        "font_color": "#34495E",
        "alignment": "left",
        "line_spacing": 1.4,
        "description": "小标题样式：中号字号、加粗"
    },
    "note": {
        "name": "preset_note",
        "font_family": "Microsoft YaHei",
        "font_size": 9,
        "font_weight": "normal",
        "font_color": "#7F8C8D",
        "alignment": "left",
        "line_spacing": 1.6,
        "description": "备注样式：小号字号、灰色"
    }
}


class StylePainter:
    def __init__(self):
        self._picked_style = None
        self._is_active = False

    def pick_style(self, style_dict):
        if style_dict:
            self._picked_style = dict(style_dict)
            self._is_active = True
            return True
        return False

    def get_picked_style(self):
        return self._picked_style

    def is_active(self):
        return self._is_active

    def clear(self):
        self._picked_style = None
        self._is_active = False

    def apply_to_style(self, target_style):
        if not self._picked_style or not target_style:
            return target_style
        result = dict(target_style)
        for key in ["font_family", "font_size", "font_weight", "font_color", "alignment"]:
            if key in self._picked_style:
                result[key] = self._picked_style[key]
        return result


class StylePresetWidget(QWidget):
    style_selected = pyqtSignal(dict)
    apply_preset_requested = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._style_painter = StylePainter()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(4)

        painter_group = QGroupBox(tr("style_painter"))
        painter_group.setToolTip("样式刷：复制已有文本样式，一键应用")
        painter_layout = QVBoxLayout(painter_group)
        painter_layout.setSpacing(4)

        btn_layout = QHBoxLayout()
        self._pick_btn = QPushButton(tr("pick_style"))
        self._pick_btn.setToolTip("拾取当前全局样式")
        self._pick_btn.clicked.connect(self._pick_style)
        btn_layout.addWidget(self._pick_btn)

        self._apply_btn = QPushButton(tr("apply_style"))
        self._apply_btn.setToolTip("应用拾取的样式到所有板块")
        self._apply_btn.setEnabled(False)
        self._apply_btn.clicked.connect(self._apply_style)
        btn_layout.addWidget(self._apply_btn)
        painter_layout.addLayout(btn_layout)

        self._status_label = QLabel("未拾取样式")
        self._status_label.setStyleSheet("color: #999; font-size: 10px;")
        painter_layout.addWidget(self._status_label)

        layout.addWidget(painter_group)

        preset_group = QGroupBox(tr("style_presets"))
        preset_group.setToolTip("简历专用文本预设样式，一键套用")
        preset_layout = QVBoxLayout(preset_group)
        preset_layout.setSpacing(4)

        self._preset_combo = QComboBox()
        for key, preset in STYLE_PRESETS.items():
            self._preset_combo.addItem(tr(preset["name"]), key)
        self._preset_combo.setToolTip("选择预设样式")
        preset_layout.addWidget(self._preset_combo)

        self._apply_preset_btn = QPushButton(tr("apply_preset"))
        self._apply_preset_btn.setToolTip("应用选中的预设样式")
        self._apply_preset_btn.clicked.connect(self._apply_preset)
        preset_layout.addWidget(self._apply_preset_btn)

        self._preset_desc = QLabel()
        self._preset_desc.setWordWrap(True)
        self._preset_desc.setStyleSheet("color: #666; font-size: 10px;")
        preset_layout.addWidget(self._preset_desc)

        layout.addWidget(preset_group)
        layout.addStretch()

        self._preset_combo.currentIndexChanged.connect(self._update_preset_desc)
        self._update_preset_desc()

    def _pick_style(self):
        style = {
            "font_family": "Microsoft YaHei",
            "font_size": 10,
            "font_weight": "normal",
            "font_color": "#2C3E50",
            "alignment": "left",
            "line_spacing": 1.5,
        }
        self._style_painter.pick_style(style)
        self._apply_btn.setEnabled(True)
        self._status_label.setText("已拾取样式，可应用")
        self._status_label.setStyleSheet("color: #2E86AB; font-size: 10px;")
        self.style_selected.emit(style)

    def _apply_style(self):
        if self._style_painter.is_active():
            self.apply_preset_requested.emit("painter")

    def _apply_preset(self):
        preset_key = self._preset_combo.currentData()
        if preset_key in STYLE_PRESETS:
            self.apply_preset_requested.emit(preset_key)

    def _update_preset_desc(self):
        preset_key = self._preset_combo.currentData()
        if preset_key in STYLE_PRESETS:
            preset = STYLE_PRESETS[preset_key]
            desc = preset.get("description", "")
            self._preset_desc.setText(desc)

    def get_painter(self):
        return self._style_painter

    def get_preset_style(self, key):
        return STYLE_PRESETS.get(key)


class ColorPickerHistory:
    MAX_HISTORY = 10

    def __init__(self):
        self._history = []
        self._config_path = None

    def set_config_path(self, path):
        self._config_path = path

    def add_color(self, color_hex):
        if color_hex in self._history:
            self._history.remove(color_hex)
        self._history.insert(0, color_hex)
        self._history = self._history[:self.MAX_HISTORY]

    def get_history(self):
        return list(self._history)

    def clear(self):
        self._history.clear()
