import os
import json

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QGroupBox, QLabel,
    QComboBox, QPushButton, QColorDialog, QTextEdit, QCheckBox,
    QSpinBox
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QColor

from app.i18n import I18nManager, tr
from app.avatar import AvatarEditorWidget
from app.optimizer import ResumeOptimizer
from app.style_presets import StylePresetWidget, ColorPickerHistory
from app.templates import SECTION_LABELS


class AdvancedPanel(QWidget):
    avatar_changed = pyqtSignal(dict)
    style_preset_applied = pyqtSignal(str)
    language_changed = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._i18n = I18nManager()
        self._optimizer = ResumeOptimizer()
        self._color_history = ColorPickerHistory()
        self._recent_colors = []
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        from PyQt6.QtWidgets import QTabWidget, QScrollArea
        tab_widget = QTabWidget()

        avatar_tab = self._create_avatar_tab()
        tab_widget.addTab(avatar_tab, "头像")

        opt_tab = self._create_optimize_tab()
        tab_widget.addTab(opt_tab, "优化")

        style_tab = self._create_style_tab()
        tab_widget.addTab(style_tab, "样式")

        settings_tab = self._create_settings_tab()
        tab_widget.addTab(settings_tab, "设置")

        layout.addWidget(tab_widget)

    def _create_avatar_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)

        self._avatar_editor = AvatarEditorWidget()
        self._avatar_editor.avatar_changed.connect(self._on_avatar_changed)
        layout.addWidget(self._avatar_editor)

        layout.addStretch()
        return widget

    def _create_optimize_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)

        analyze_btn = QPushButton(tr("analyze_resume"))
        analyze_btn.setToolTip("分析简历内容，给出排版和措辞优化建议")
        analyze_btn.clicked.connect(self._analyze_resume)
        layout.addWidget(analyze_btn)

        self._suggestions_text = QTextEdit()
        self._suggestions_text.setReadOnly(True)
        self._suggestions_text.setPlaceholderText("点击上方按钮分析简历...")
        self._suggestions_text.setToolTip("简历优化建议结果")
        layout.addWidget(self._suggestions_text)

        return widget

    def _create_style_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)

        self._style_preset = StylePresetWidget()
        self._style_preset.apply_preset_requested.connect(self._apply_style_preset)
        layout.addWidget(self._style_preset)

        layout.addStretch()
        return widget

    def _create_settings_tab(self):
        widget = QWidget()
        layout = QVBoxLayout(widget)
        layout.setContentsMargins(8, 8, 8, 8)

        lang_group = QGroupBox(tr("language"))
        lang_layout = QVBoxLayout(lang_group)
        lang_layout.setSpacing(4)

        self._lang_combo = QComboBox()
        for code, name in self._i18n.get_all_languages().items():
            self._lang_combo.addItem(name, code)
        self._lang_combo.setToolTip("选择界面语言")
        self._lang_combo.currentIndexChanged.connect(self._on_language_changed)
        lang_layout.addWidget(self._lang_combo)

        layout.addWidget(lang_group)

        view_group = QGroupBox("视图设置")
        view_layout = QVBoxLayout(view_group)
        view_layout.setSpacing(4)

        self._grid_check = QCheckBox(tr("show_grid"))
        self._grid_check.setToolTip("显示排版网格参考线")
        view_layout.addWidget(self._grid_check)

        self._ruler_check = QCheckBox(tr("show_ruler"))
        self._ruler_check.setChecked(True)
        self._ruler_check.setToolTip("显示顶部和左侧标尺")
        view_layout.addWidget(self._ruler_check)

        layout.addWidget(view_group)

        bg_group = QGroupBox(tr("background_settings"))
        bg_layout = QVBoxLayout(bg_group)
        bg_layout.setSpacing(4)

        bg_color_layout = QHBoxLayout()
        bg_color_layout.addWidget(QLabel(tr("bg_color")))
        self._bg_color_btn = QPushButton("  ")
        self._bg_color_btn.setFixedSize(60, 24)
        self._bg_color_btn.setToolTip("设置简历页面背景颜色")
        self._bg_color_btn.clicked.connect(self._pick_bg_color)
        bg_color_layout.addWidget(self._bg_color_btn)
        bg_layout.addLayout(bg_color_layout)

        texture_layout = QHBoxLayout()
        texture_layout.addWidget(QLabel(tr("bg_texture")))
        self._texture_combo = QComboBox()
        self._texture_combo.addItem(tr("bg_none"), "none")
        self._texture_combo.addItem(tr("bg_dots"), "dots")
        self._texture_combo.addItem(tr("bg_lines"), "lines")
        self._texture_combo.addItem(tr("bg_grid"), "grid")
        self._texture_combo.setToolTip("选择背景纹理样式")
        texture_layout.addWidget(self._texture_combo)
        bg_layout.addLayout(texture_layout)

        layout.addWidget(bg_group)

        layout.addStretch()
        return widget

    def _on_avatar_changed(self):
        if self._avatar_editor:
            data = self._avatar_editor.get_manager().to_dict()
            self.avatar_changed.emit(data)

    def _analyze_resume(self):
        from PyQt6.QtWidgets import QMessageBox
        try:
            main_window = self.window()
            if hasattr(main_window, "_resume_data") and main_window._resume_data:
                suggestions = self._optimizer.analyze(main_window._resume_data)
                self._show_suggestions(suggestions)
            else:
                QMessageBox.information(self, "提示", "请先创建或打开简历")
        except Exception as e:
            QMessageBox.warning(self, "分析失败", f"分析出错：{str(e)}")

    def _show_suggestions(self, suggestions):
        if not suggestions:
            self._suggestions_text.setText("未发现明显问题")
            return

        html = "<style>body{font-size:12px;} .warn{color:#E67E22;} .info{color:#3498DB;} .success{color:#27AE60;}</style>"
        for s in suggestions:
            stype = s.get("type", "info")
            css_class = stype
            title = s.get("title", "")
            msg = s.get("message", "")
            section = s.get("section", "")

            if stype == "warning":
                css_class = "warn"
                icon = "⚠️"
            elif stype == "success":
                icon = "✅"
            else:
                icon = "ℹ️"

            html += f"<p><b class='{css_class}'>{icon} {title}</b>"
            if section:
                html += f" <small>({section})</small>"
            html += f"<br><span style='color:#666;'>{msg}</span>"
            if "details" in s:
                html += f"<br><small>{s['details']}</small>"
            html += "</p>"

        self._suggestions_text.setHtml(html)

    def _apply_style_preset(self, preset_key):
        self.style_preset_applied.emit(preset_key)

    def _on_language_changed(self):
        lang_code = self._lang_combo.currentData()
        if lang_code and lang_code != self._i18n.get_language():
            self._i18n.set_language(lang_code)
            self.language_changed.emit(lang_code)

    def _pick_bg_color(self):
        color = QColorDialog.getColor(Qt.GlobalColor.white, self, "选择背景颜色")
        if color.isValid():
            self._bg_color = color.name()
            self._bg_color_btn.setStyleSheet(f"background-color: {self._bg_color}; border: 1px solid #999;")

    def get_avatar_data(self):
        return self._avatar_editor.get_manager().to_dict()

    def set_avatar_data(self, data):
        self._avatar_editor.from_dict(data)

    def show_grid(self):
        return self._grid_check.isChecked()

    def show_ruler(self):
        return self._ruler_check.isChecked()

    def get_bg_color(self):
        return getattr(self, '_bg_color', None)

    def get_bg_texture(self):
        return self._texture_combo.currentData()

    def load_avatar(self, avatar_data):
        if hasattr(self, '_avatar_editor') and self._avatar_editor:
            self._avatar_editor.from_dict(avatar_data)
