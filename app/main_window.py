import os
import json
import copy

from PyQt6.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QSplitter,
    QMenuBar, QMenu, QToolBar, QStatusBar, QLabel,
    QComboBox, QSpinBox, QPushButton, QFileDialog,
    QMessageBox, QGroupBox, QFormLayout,
    QColorDialog, QScrollArea, QLineEdit, QApplication,
    QSizePolicy, QTabWidget, QListWidget, QListWidgetItem,
    QInputDialog
)
from PyQt6.QtCore import Qt, QSize, QTimer
from PyQt6.QtGui import (
    QFont, QColor, QAction, QActionGroup, QIcon, QKeySequence,
    QUndoStack, QUndoCommand
)

from app.templates import TemplateManager, SECTION_LABELS, DEFAULT_SECTION_CONTENT
from app.styles import (
    COLOR_SCHEMES, FONT_FAMILIES, FONT_SIZES, FONT_WEIGHTS,
    ALIGNMENTS, PAGE_SIZES, apply_color_scheme
)
from app.editor import SectionEditorPanel
from app.preview import ResumePreviewWidget
from app.fileio import save_project, load_project, PROJECT_FILE_EXT, PROJECT_FILE_FILTER, add_recent_file, get_recent_files
from app.exporter import export_pdf, export_image, print_resume, print_preview, validate_resume_content


CONFIG_DIR = os.path.join(os.path.expanduser("~"), ".resume_editor")
RECENT_FILE = os.path.join(CONFIG_DIR, "recent.json")


class ResumeEditCommand(QUndoCommand):
    def __init__(self, window, old_state, new_state, description="编辑"):
        super().__init__(description)
        self._window = window
        self._old_state = old_state
        self._new_state = new_state
        self._first_redo = True

    def redo(self):
        if self._first_redo:
            self._first_redo = False
            return
        self._restore_state(self._new_state)

    def undo(self):
        self._restore_state(self._old_state)

    def _restore_state(self, state):
        if not state:
            return
        self._window._is_undo_redo = True
        try:
            self._window._resume_data = copy.deepcopy(state)
            self._window._sync_ui_from_data()
            self._window._preview_widget.set_resume_data(copy.deepcopy(state))
            total = self._window._section_editor.get_total_char_count()
            self._window._status_chars.setText(f"字数：{total}")
            self._window._prev_state = copy.deepcopy(state)
        finally:
            self._window._is_undo_redo = False


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self._template_mgr = TemplateManager()
        self._resume_data = None
        self._current_file = None
        self._undo_stack = QUndoStack(self)
        self._undo_stack.setUndoLimit(100)
        self._prev_state = None
        self._undo_timer = QTimer(self)
        self._undo_timer.setSingleShot(True)
        self._undo_timer.setInterval(500)
        self._undo_timer.timeout.connect(self._commit_undo_state)
        self._is_undo_redo = False

        self._init_ui()
        self._create_menus()
        self._create_toolbar()
        self._create_statusbar()
        self._connect_signals()
        self._new_resume()

    def _init_ui(self):
        self.setWindowTitle("简历编辑器 - Resume Builder")
        self.setMinimumSize(1100, 700)
        self.resize(1400, 850)

        central = QWidget()
        self.setCentralWidget(central)
        main_layout = QHBoxLayout(central)
        main_layout.setContentsMargins(4, 4, 4, 4)
        main_layout.setSpacing(4)

        splitter = QSplitter(Qt.Orientation.Horizontal)
        splitter.setToolTip("拖拽分隔线调整各栏宽度")

        left_panel = self._create_left_panel()
        splitter.addWidget(left_panel)

        center_panel = self._create_center_panel()
        splitter.addWidget(center_panel)

        right_panel = self._create_right_panel()
        splitter.addWidget(right_panel)

        splitter.setStretchFactor(0, 1)
        splitter.setStretchFactor(1, 3)
        splitter.setStretchFactor(2, 1)
        splitter.setSizes([220, 700, 280])

        main_layout.addWidget(splitter)

    def _create_left_panel(self):
        from PyQt6.QtWidgets import QTabWidget
        from app.advanced_panel import AdvancedPanel

        tab_widget = QTabWidget()
        tab_widget.setTabPosition(QTabWidget.TabPosition.North)

        tmpl_panel = QWidget()
        layout = QVBoxLayout(tmpl_panel)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        tmpl_label = QLabel("简历模板")
        tmpl_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        tmpl_label.setToolTip("选择简历模板")
        layout.addWidget(tmpl_label)

        self._category_combo = QComboBox()
        self._category_combo.setToolTip("模板分类筛选")
        self._category_combo.addItem("全部")
        for cat in self._template_mgr.get_categories():
            self._category_combo.addItem(cat)
        layout.addWidget(self._category_combo)

        self._template_list = QListWidget()
        self._template_list.setToolTip("点击模板即可一键加载，切换时保留已编辑内容")
        self._template_list.setIconSize(QSize(60, 80))
        layout.addWidget(self._template_list)

        self._load_template_list()

        apply_btn = QPushButton("应用模板")
        apply_btn.setToolTip("将选中模板应用到当前简历")
        apply_btn.clicked.connect(self._apply_selected_template)
        layout.addWidget(apply_btn)

        layout.addStretch()

        tab_widget.addTab(tmpl_panel, "模板")

        self._advanced_panel = AdvancedPanel()
        self._advanced_panel.avatar_changed.connect(self._on_avatar_changed)
        self._advanced_panel.style_preset_applied.connect(self._on_style_preset_applied)
        tab_widget.addTab(self._advanced_panel, "增强")

        return tab_widget

    def _create_center_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(4)

        tab = QTabWidget()
        tab.setToolTip("切换编辑模式和预览模式")

        self._section_editor = SectionEditorPanel()
        edit_scroll = QScrollArea()
        edit_scroll.setWidgetResizable(True)
        edit_scroll.setWidget(self._section_editor)
        tab.addTab(edit_scroll, "编辑")

        self._preview_widget = ResumePreviewWidget()
        preview_scroll = QScrollArea()
        preview_scroll.setWidgetResizable(True)
        preview_scroll.setWidget(self._preview_widget)
        tab.addTab(preview_scroll, "预览")

        tab.currentChanged.connect(self._on_tab_changed)
        layout.addWidget(tab)
        return panel

    def _create_right_panel(self):
        panel = QWidget()
        layout = QVBoxLayout(panel)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setToolTip("样式属性设置面板")

        inner = QWidget()
        inner_layout = QVBoxLayout(inner)
        inner_layout.setContentsMargins(4, 4, 4, 4)
        inner_layout.setSpacing(8)

        font_group = QGroupBox("字体设置")
        font_group.setToolTip("设置全局字体样式")
        font_form = QFormLayout()
        font_form.setSpacing(4)

        self._font_family_combo = QComboBox()
        self._font_family_combo.addItems(FONT_FAMILIES)
        self._font_family_combo.setToolTip("选择字体类型")
        font_form.addRow("字体：", self._font_family_combo)

        self._font_size_spin = QSpinBox()
        self._font_size_spin.setRange(6, 48)
        self._font_size_spin.setValue(10)
        self._font_size_spin.setToolTip("设置字号大小")
        font_form.addRow("字号：", self._font_size_spin)

        self._font_weight_combo = QComboBox()
        self._font_weight_combo.addItems(FONT_WEIGHTS.keys())
        self._font_weight_combo.setToolTip("设置字重")
        font_form.addRow("字重：", self._font_weight_combo)

        self._font_color_btn = QPushButton("  ")
        self._font_color_btn.setFixedSize(60, 24)
        self._font_color_btn.setToolTip("选择字体颜色")
        self._font_color_btn.clicked.connect(self._pick_font_color)
        self._font_color = "#2C3E50"
        self._update_color_btn()
        font_form.addRow("字体颜色：", self._font_color_btn)

        self._alignment_combo = QComboBox()
        self._alignment_combo.addItems(ALIGNMENTS.keys())
        self._alignment_combo.setToolTip("设置文字对齐方式")
        font_form.addRow("对齐：", self._alignment_combo)

        apply_font_btn = QPushButton("统一应用字体")
        apply_font_btn.setToolTip("一键统一整篇简历字体格式")
        apply_font_btn.clicked.connect(self._apply_global_font)
        font_form.addRow(apply_font_btn)

        font_group.setLayout(font_form)
        inner_layout.addWidget(font_group)

        spacing_group = QGroupBox("段落设置")
        spacing_group.setToolTip("设置段落间距")
        spacing_form = QFormLayout()
        spacing_form.setSpacing(4)

        self._line_spacing_spin = QSpinBox()
        self._line_spacing_spin.setRange(10, 30)
        self._line_spacing_spin.setValue(15)
        self._line_spacing_spin.setToolTip("设置行距（1.0-3.0）")
        spacing_form.addRow("行距(x10)：", self._line_spacing_spin)

        self._para_spacing_spin = QSpinBox()
        self._para_spacing_spin.setRange(0, 30)
        self._para_spacing_spin.setValue(6)
        self._para_spacing_spin.setToolTip("设置段后间距")
        spacing_form.addRow("段后间距：", self._para_spacing_spin)

        spacing_group.setLayout(spacing_form)
        inner_layout.addWidget(spacing_group)

        color_group = QGroupBox("配色方案")
        color_group.setToolTip("一键切换整体配色方案")
        color_layout = QVBoxLayout()
        color_layout.setSpacing(4)

        self._color_scheme_combo = QComboBox()
        self._color_scheme_combo.addItems(COLOR_SCHEMES.keys())
        self._color_scheme_combo.setToolTip("选择配色方案")
        color_layout.addWidget(self._color_scheme_combo)

        apply_color_btn = QPushButton("应用配色")
        apply_color_btn.setToolTip("一键切换简历配色方案")
        apply_color_btn.clicked.connect(self._apply_color_scheme)
        color_layout.addWidget(apply_color_btn)

        color_group.setLayout(color_layout)
        inner_layout.addWidget(color_group)

        page_group = QGroupBox("页面设置")
        page_group.setToolTip("设置页面边距和尺寸")
        page_form = QFormLayout()
        page_form.setSpacing(4)

        self._margin_top_spin = QSpinBox()
        self._margin_top_spin.setRange(5, 60)
        self._margin_top_spin.setValue(20)
        self._margin_top_spin.setToolTip("上边距(mm)")
        page_form.addRow("上边距：", self._margin_top_spin)

        self._margin_bottom_spin = QSpinBox()
        self._margin_bottom_spin.setRange(5, 60)
        self._margin_bottom_spin.setValue(20)
        self._margin_bottom_spin.setToolTip("下边距(mm)")
        page_form.addRow("下边距：", self._margin_bottom_spin)

        self._margin_left_spin = QSpinBox()
        self._margin_left_spin.setRange(5, 60)
        self._margin_left_spin.setValue(25)
        self._margin_left_spin.setToolTip("左边距(mm)")
        page_form.addRow("左边距：", self._margin_left_spin)

        self._margin_right_spin = QSpinBox()
        self._margin_right_spin.setRange(5, 60)
        self._margin_right_spin.setValue(25)
        self._margin_right_spin.setToolTip("右边距(mm)")
        page_form.addRow("右边距：", self._margin_right_spin)

        page_group.setLayout(page_form)
        inner_layout.addWidget(page_group)

        action_group = QGroupBox("快捷操作")
        action_group.setToolTip("格式重置与内容清空")
        action_layout = QVBoxLayout()
        action_layout.setSpacing(4)

        reset_style_btn = QPushButton("重置整篇样式")
        reset_style_btn.setToolTip("恢复整篇简历为模板默认样式")
        reset_style_btn.clicked.connect(self._reset_all_style)
        action_layout.addWidget(reset_style_btn)

        clear_content_btn = QPushButton("清空所有内容")
        clear_content_btn.setToolTip("清空所有板块文字，不改变版式布局")
        clear_content_btn.clicked.connect(self._clear_all_content)
        action_layout.addWidget(clear_content_btn)

        action_group.setLayout(action_layout)
        inner_layout.addWidget(action_group)

        inner_layout.addStretch()

        scroll.setWidget(inner)
        layout.addWidget(scroll)
        return panel

    def _create_menus(self):
        menubar = self.menuBar()

        file_menu = menubar.addMenu("文件(&F)")
        file_menu.setToolTip("文件操作菜单")

        new_act = QAction("新建(&N)", self)
        new_act.setShortcut(QKeySequence.StandardKey.New)
        new_act.setToolTip("新建空白简历")
        new_act.triggered.connect(self._new_resume)
        file_menu.addAction(new_act)

        open_act = QAction("打开(&O)", self)
        open_act.setShortcut(QKeySequence.StandardKey.Open)
        open_act.setToolTip("打开本地已保存简历工程文件")
        open_act.triggered.connect(self._open_file)
        file_menu.addAction(open_act)

        save_act = QAction("保存(&S)", self)
        save_act.setShortcut(QKeySequence.StandardKey.Save)
        save_act.setToolTip("保存当前简历工程文件")
        save_act.triggered.connect(self._save_file)
        file_menu.addAction(save_act)

        saveas_act = QAction("另存为(&A)", self)
        saveas_act.setShortcut(QKeySequence("Ctrl+Shift+S"))
        saveas_act.setToolTip("另存为新文件")
        saveas_act.triggered.connect(self._save_as)
        file_menu.addAction(saveas_act)

        file_menu.addSeparator()

        self._recent_menu = file_menu.addMenu("最近文件(&R)")
        self._recent_menu.setToolTip("最近打开的文件")
        self._refresh_recent_menu()

        file_menu.addSeparator()

        exit_act = QAction("退出(&Q)", self)
        exit_act.setShortcut(QKeySequence("Alt+F4"))
        exit_act.setToolTip("退出程序")
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        edit_menu = menubar.addMenu("编辑(&E)")
        edit_menu.setToolTip("编辑操作菜单")

        undo_act = QAction("撤销(&U)", self)
        undo_act.setShortcut(QKeySequence.StandardKey.Undo)
        undo_act.setToolTip("撤销上一步操作")
        undo_act.triggered.connect(self._undo_stack.undo)
        edit_menu.addAction(undo_act)

        redo_act = QAction("重做(&R)", self)
        redo_act.setShortcut(QKeySequence.StandardKey.Redo)
        redo_act.setToolTip("重做已撤销的操作")
        redo_act.triggered.connect(self._undo_stack.redo)
        edit_menu.addAction(redo_act)

        export_menu = menubar.addMenu("导出(&X)")
        export_menu.setToolTip("导出与打印菜单")

        pdf_act = QAction("导出PDF(&P)", self)
        pdf_act.setShortcut(QKeySequence("Ctrl+P"))
        pdf_act.setToolTip("导出为PDF文件")
        pdf_act.triggered.connect(self._export_pdf)
        export_menu.addAction(pdf_act)

        png_act = QAction("导出PNG(&G)", self)
        png_act.setToolTip("导出为PNG图片")
        png_act.triggered.connect(self._export_png)
        export_menu.addAction(png_act)

        jpg_act = QAction("导出JPG(&J)", self)
        jpg_act.setToolTip("导出为JPG图片")
        jpg_act.triggered.connect(self._export_jpg)
        export_menu.addAction(jpg_act)

        export_menu.addSeparator()

        print_act = QAction("打印(&T)", self)
        print_act.setShortcut(QKeySequence("Ctrl+Shift+P"))
        print_act.setToolTip("连接打印机纸质输出")
        print_act.triggered.connect(self._print)
        export_menu.addAction(print_act)

        preview_act = QAction("打印预览(&V)", self)
        preview_act.setToolTip("打印预览")
        preview_act.triggered.connect(self._print_preview)
        export_menu.addAction(preview_act)

        help_menu = menubar.addMenu("帮助(&H)")
        help_menu.setToolTip("帮助菜单")

        about_act = QAction("关于(&A)", self)
        about_act.setToolTip("关于简历编辑器")
        about_act.triggered.connect(self._show_about)
        help_menu.addAction(about_act)

    def _create_toolbar(self):
        toolbar = QToolBar("快捷工具栏")
        toolbar.setMovable(False)
        toolbar.setToolTip("常用操作快捷工具栏")
        self.addToolBar(toolbar)

        new_btn = QAction("新建", self)
        new_btn.setToolTip("新建空白简历")
        new_btn.triggered.connect(self._new_resume)
        toolbar.addAction(new_btn)

        open_btn = QAction("打开", self)
        open_btn.setToolTip("打开简历工程文件")
        open_btn.triggered.connect(self._open_file)
        toolbar.addAction(open_btn)

        save_btn = QAction("保存", self)
        save_btn.setToolTip("保存简历工程文件")
        save_btn.triggered.connect(self._save_file)
        toolbar.addAction(save_btn)

        toolbar.addSeparator()

        undo_btn = QAction("撤销", self)
        undo_btn.setToolTip("撤销操作")
        undo_btn.triggered.connect(self._undo_stack.undo)
        toolbar.addAction(undo_btn)

        redo_btn = QAction("重做", self)
        redo_btn.setToolTip("重做操作")
        redo_btn.triggered.connect(self._undo_stack.redo)
        toolbar.addAction(redo_btn)

        toolbar.addSeparator()

        pdf_btn = QAction("导出PDF", self)
        pdf_btn.setToolTip("一键导出PDF文件")
        pdf_btn.triggered.connect(self._export_pdf)
        toolbar.addAction(pdf_btn)

        png_btn = QAction("导出PNG", self)
        png_btn.setToolTip("一键导出PNG图片")
        png_btn.triggered.connect(self._export_png)
        toolbar.addAction(png_btn)

        toolbar.addSeparator()

        print_btn = QAction("打印", self)
        print_btn.setToolTip("打印简历")
        print_btn.triggered.connect(self._print)
        toolbar.addAction(print_btn)

    def _create_statusbar(self):
        self._statusbar = QStatusBar()
        self.setStatusBar(self._statusbar)

        self._status_file = QLabel("未保存")
        self._status_file.setToolTip("当前文件状态")
        self._statusbar.addWidget(self._status_file)

        self._status_template = QLabel("模板：无")
        self._status_template.setToolTip("当前使用的模板")
        self._statusbar.addWidget(self._status_template)

        self._status_chars = QLabel("字数：0")
        self._status_chars.setToolTip("全文文字数量")
        self._statusbar.addPermanentWidget(self._status_chars)

    def _connect_signals(self):
        self._section_editor.content_changed.connect(self._on_content_changed)
        self._section_editor.section_order_changed.connect(self._on_section_order_changed)
        self._template_list.itemDoubleClicked.connect(self._apply_selected_template)
        self._category_combo.currentTextChanged.connect(self._filter_templates)

        self._font_family_combo.currentTextChanged.connect(self._on_style_changed)
        self._font_size_spin.valueChanged.connect(self._on_style_changed)
        self._font_weight_combo.currentTextChanged.connect(self._on_style_changed)
        self._alignment_combo.currentTextChanged.connect(self._on_style_changed)
        self._line_spacing_spin.valueChanged.connect(self._on_style_changed)
        self._para_spacing_spin.valueChanged.connect(self._on_style_changed)
        self._margin_top_spin.valueChanged.connect(self._on_style_changed)
        self._margin_bottom_spin.valueChanged.connect(self._on_style_changed)
        self._margin_left_spin.valueChanged.connect(self._on_style_changed)
        self._margin_right_spin.valueChanged.connect(self._on_style_changed)

    def _load_template_list(self, category=None):
        self._template_list.clear()
        if category and category != "全部":
            templates = self._template_mgr.get_templates_by_category(category)
        else:
            templates = self._template_mgr.get_all_templates()

        for t in templates:
            item = QListWidgetItem(f"{t['name']} ({t['category']})")
            item.setData(Qt.ItemDataRole.UserRole, t["id"])
            item.setToolTip(f"{t['name']}\n分类：{t['category']}\n{t['description']}")
            self._template_list.addItem(item)

    def _filter_templates(self, category):
        self._load_template_list(category)

    def _apply_selected_template(self):
        items = self._template_list.selectedItems()
        if not items:
            QMessageBox.information(self, "提示", "请先选择一个模板")
            return
        tid = items[0].data(Qt.ItemDataRole.UserRole)
        self._apply_template(tid, record_undo=True)

    def _apply_template(self, template_id, record_undo=False):
        template = self._template_mgr.get_template(template_id)
        if not template:
            return

        old_state = None
        if record_undo and not self._is_undo_redo and self._resume_data:
            old_state = copy.deepcopy(self._resume_data)

        if self._resume_data:
            existing_sections = self._resume_data.get("sections", {})
            updated_sections = self._template_mgr.apply_template_to_content(template_id, existing_sections)
            self._resume_data["sections"] = updated_sections
            self._resume_data["section_order"] = template["section_order"]
            self._resume_data["template_id"] = template_id
            self._resume_data["color_scheme"] = template["color_scheme"]
            self._resume_data["global_style"].update({
                "font_family": template["font_config"]["body_family"],
                "font_size": template["font_config"]["body_size"],
                "font_weight": template["font_config"]["body_weight"],
                "font_color": template["color_scheme"]["text"],
                "line_spacing": template["font_config"]["line_spacing"],
                "paragraph_spacing": template["font_config"]["paragraph_spacing"],
            })
            self._resume_data["page_layout"]["margin"] = template["page_margin"]
        else:
            self._resume_data = self._template_mgr.create_resume_data(template_id)

        self._sync_ui_from_data()
        self._update_preview()
        self._status_template.setText(f"模板：{template['name']}")

        if old_state and not self._is_undo_redo:
            new_state = copy.deepcopy(self._resume_data)
            cmd = ResumeEditCommand(self, old_state, new_state, f"应用模板：{template['name']}")
            self._undo_stack.push(cmd)
            self._prev_state = new_state

        self._statusbar.showMessage(f"已应用模板：{template['name']}", 3000)

    def _sync_ui_from_data(self):
        if not self._resume_data:
            return
        gs = self._resume_data.get("global_style", {})
        margin = self._resume_data.get("page_layout", {}).get("margin", {})

        self._font_family_combo.setCurrentText(gs.get("font_family", "Microsoft YaHei"))
        self._font_size_spin.setValue(gs.get("font_size", 10))

        weight_val = gs.get("font_weight", "normal")
        weight_key = "正常" if weight_val == "normal" else "粗体"
        self._font_weight_combo.setCurrentText(weight_key)

        self._font_color = gs.get("font_color", "#2C3E50")
        self._update_color_btn()

        align_val = gs.get("alignment", "left")
        for k, v in ALIGNMENTS.items():
            if v == align_val:
                self._alignment_combo.setCurrentText(k)
                break

        self._line_spacing_spin.setValue(int(gs.get("line_spacing", 1.5) * 10))
        self._para_spacing_spin.setValue(gs.get("paragraph_spacing", 6))

        self._margin_top_spin.setValue(margin.get("top", 20))
        self._margin_bottom_spin.setValue(margin.get("bottom", 20))
        self._margin_left_spin.setValue(margin.get("left", 25))
        self._margin_right_spin.setValue(margin.get("right", 25))

        sections_data = self._resume_data.get("sections", {})
        section_order = self._resume_data.get("section_order", list(sections_data.keys()))
        self._section_editor.load_sections(sections_data, section_order)

        cs = self._resume_data.get("color_scheme", {})
        for name, scheme in COLOR_SCHEMES.items():
            if scheme.get("primary") == cs.get("primary") and scheme.get("accent") == cs.get("accent"):
                self._color_scheme_combo.setCurrentText(name)
                break

        if hasattr(self, '_advanced_panel'):
            avatar_data = self._resume_data.get("avatar")
            if avatar_data:
                self._advanced_panel.load_avatar(avatar_data)

    def _sync_data_from_ui(self):
        if not self._resume_data:
            return

        sections_data, section_order = self._section_editor.get_sections_data()
        self._resume_data["sections"] = sections_data
        self._resume_data["section_order"] = section_order

        weight_key = self._font_weight_combo.currentText()
        align_key = self._alignment_combo.currentText()

        self._resume_data["global_style"] = {
            "font_family": self._font_family_combo.currentText(),
            "font_size": self._font_size_spin.value(),
            "font_weight": FONT_WEIGHTS.get(weight_key, "normal"),
            "font_color": self._font_color,
            "line_spacing": self._line_spacing_spin.value() / 10.0,
            "paragraph_spacing": self._para_spacing_spin.value(),
            "alignment": ALIGNMENTS.get(align_key, "left"),
        }

        self._resume_data["page_layout"] = {
            "margin": {
                "top": self._margin_top_spin.value(),
                "bottom": self._margin_bottom_spin.value(),
                "left": self._margin_left_spin.value(),
                "right": self._margin_right_spin.value(),
            },
            "page_size": "A4",
        }

    def _update_preview(self):
        self._sync_data_from_ui()
        self._preview_widget.set_resume_data(copy.deepcopy(self._resume_data))
        self._apply_view_settings()
        total = self._section_editor.get_total_char_count()
        self._status_chars.setText(f"字数：{total}")

    def _apply_view_settings(self):
        if hasattr(self, '_advanced_panel'):
            self._preview_widget.set_show_grid(self._advanced_panel.show_grid())
            self._preview_widget.set_show_ruler(self._advanced_panel.show_ruler())
            self._preview_widget.set_background_color(self._advanced_panel.get_bg_color())
            self._preview_widget.set_background_texture(self._advanced_panel.get_bg_texture())

    def _on_avatar_changed(self, avatar_data):
        if not self._resume_data:
            return
        has_avatar = avatar_data.get("avatar_data") is not None
        self._resume_data["avatar"] = {
            "has_avatar": has_avatar,
            "data": avatar_data.get("avatar_data"),
            "size": avatar_data.get("avatar_size", 80),
            "shape": avatar_data.get("avatar_shape", "circle"),
        }
        self._update_preview()

    def _on_style_preset_applied(self, preset_key):
        from app.style_presets import STYLE_PRESETS
        preset = STYLE_PRESETS.get(preset_key)
        if preset and self._resume_data:
            self._resume_data["global_style"].update({
                "font_family": preset.get("font_family", "Microsoft YaHei"),
                "font_size": preset.get("font_size", 10),
                "font_weight": preset.get("font_weight", "normal"),
                "font_color": preset.get("font_color", "#2C3E50"),
                "alignment": preset.get("alignment", "left"),
                "line_spacing": preset.get("line_spacing", 1.5),
            })
            self._sync_ui_from_data()
            self._update_preview()
            self._statusbar.showMessage(f"已应用样式预设", 2000)

    def _commit_undo_state(self):
        if self._is_undo_redo or not self._prev_state or not self._resume_data:
            return
        self._sync_data_from_ui()
        current_state = copy.deepcopy(self._resume_data)
        if current_state != self._prev_state:
            cmd = ResumeEditCommand(self, self._prev_state, current_state, "编辑内容")
            self._undo_stack.push(cmd)
            self._prev_state = copy.deepcopy(current_state)

    def _on_content_changed(self):
        self._update_preview()
        if not self._is_undo_redo and self._prev_state is None:
            self._prev_state = copy.deepcopy(self._resume_data)
        if not self._is_undo_redo:
            self._undo_timer.start()

    def _on_section_order_changed(self):
        self._sync_data_from_ui()
        if not self._is_undo_redo:
            if self._prev_state is None:
                self._prev_state = copy.deepcopy(self._resume_data)
            current_state = copy.deepcopy(self._resume_data)
            cmd = ResumeEditCommand(self, self._prev_state, current_state, "调整板块顺序")
            self._undo_stack.push(cmd)
            self._prev_state = current_state
        self._update_preview()

    def _on_style_changed(self):
        self._update_preview()
        if not self._is_undo_redo and self._prev_state is None:
            self._prev_state = copy.deepcopy(self._resume_data)
        if not self._is_undo_redo:
            self._undo_timer.start()

    def _on_tab_changed(self, index):
        if index == 1:
            self._update_preview()

    def _pick_font_color(self):
        color = QColorDialog.getColor(QColor(self._font_color), self, "选择字体颜色")
        if color.isValid():
            old_state = copy.deepcopy(self._resume_data) if not self._is_undo_redo else None
            self._font_color = color.name()
            self._update_color_btn()
            self._on_style_changed()
            if old_state and not self._is_undo_redo:
                self._sync_data_from_ui()
                new_state = copy.deepcopy(self._resume_data)
                cmd = ResumeEditCommand(self, old_state, new_state, "修改字体颜色")
                self._undo_stack.push(cmd)
                self._prev_state = new_state

    def _update_color_btn(self):
        self._font_color_btn.setStyleSheet(f"background-color: {self._font_color}; border: 1px solid #999;")

    def _apply_global_font(self):
        old_state = copy.deepcopy(self._resume_data) if not self._is_undo_redo else None
        font = QFont(
            self._font_family_combo.currentText(),
            self._font_size_spin.value(),
        )
        weight_key = self._font_weight_combo.currentText()
        if FONT_WEIGHTS.get(weight_key) == "bold":
            font.setBold(True)
        self._section_editor.apply_font_to_all(font)
        self._on_style_changed()
        if old_state and not self._is_undo_redo:
            self._sync_data_from_ui()
            new_state = copy.deepcopy(self._resume_data)
            cmd = ResumeEditCommand(self, old_state, new_state, "统一应用字体")
            self._undo_stack.push(cmd)
            self._prev_state = new_state
        self._statusbar.showMessage("已统一应用字体到所有板块", 2000)

    def _apply_color_scheme(self):
        scheme_name = self._color_scheme_combo.currentText()
        if scheme_name in COLOR_SCHEMES and self._resume_data:
            old_state = copy.deepcopy(self._resume_data) if not self._is_undo_redo else None
            self._resume_data["color_scheme"] = dict(COLOR_SCHEMES[scheme_name])
            self._font_color = COLOR_SCHEMES[scheme_name]["text"]
            self._update_color_btn()
            self._update_preview()
            if old_state and not self._is_undo_redo:
                new_state = copy.deepcopy(self._resume_data)
                cmd = ResumeEditCommand(self, old_state, new_state, f"应用配色：{scheme_name}")
                self._undo_stack.push(cmd)
                self._prev_state = new_state
            self._statusbar.showMessage(f"已应用配色方案：{scheme_name}", 2000)

    def _reset_all_style(self):
        tid = self._resume_data.get("template_id") if self._resume_data else None
        if tid:
            old_state = copy.deepcopy(self._resume_data) if not self._is_undo_redo else None
            self._apply_template(tid)
            if old_state and not self._is_undo_redo:
                new_state = copy.deepcopy(self._resume_data)
                cmd = ResumeEditCommand(self, old_state, new_state, "重置样式")
                self._undo_stack.push(cmd)
                self._prev_state = new_state
            self._statusbar.showMessage("已重置为模板默认样式", 2000)
        else:
            QMessageBox.information(self, "提示", "请先选择一个模板")

    def _clear_all_content(self):
        reply = QMessageBox.question(
            self, "确认清空",
            "确定要清空所有板块内容吗？此操作可撤销。",
            QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
            QMessageBox.StandardButton.No
        )
        if reply == QMessageBox.StandardButton.Yes:
            old_state = copy.deepcopy(self._resume_data) if not self._is_undo_redo else None
            self._section_editor.clear_all_content()
            self._on_content_changed()
            if old_state and not self._is_undo_redo:
                self._sync_data_from_ui()
                new_state = copy.deepcopy(self._resume_data)
                cmd = ResumeEditCommand(self, old_state, new_state, "清空所有内容")
                self._undo_stack.push(cmd)
                self._prev_state = new_state
            self._statusbar.showMessage("已清空所有内容", 2000)

    def _new_resume(self):
        self._resume_data = self._template_mgr.create_resume_data("simple_business")
        self._current_file = None
        self._sync_ui_from_data()
        self._update_preview()
        self._status_file.setText("未保存")
        self._status_template.setText("模板：简约商务")
        self._undo_stack.clear()
        self._prev_state = copy.deepcopy(self._resume_data)
        self._statusbar.showMessage("已新建简历", 2000)

    def _open_file(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, "打开简历工程文件", "", PROJECT_FILE_FILTER
        )
        if file_path:
            ok, data, msg = load_project(file_path)
            if ok:
                self._resume_data = data
                self._current_file = file_path
                self._sync_ui_from_data()
                self._update_preview()
                self._status_file.setText(file_path)
                add_recent_file(RECENT_FILE, file_path)
                self._refresh_recent_menu()
                self._undo_stack.clear()
                self._prev_state = copy.deepcopy(self._resume_data)
                self._statusbar.showMessage(f"已加载：{file_path}", 3000)
            else:
                QMessageBox.warning(self, "打开失败", msg)

    def _save_file(self):
        if self._current_file:
            self._sync_data_from_ui()
            ok, msg = save_project(self._current_file, self._resume_data)
            if ok:
                self._status_file.setText(self._current_file)
                self._statusbar.showMessage("保存成功", 2000)
            else:
                QMessageBox.warning(self, "保存失败", msg)
        else:
            self._save_as()

    def _save_as(self):
        file_path, _ = QFileDialog.getSaveFileName(
            self, "保存简历工程文件", "", PROJECT_FILE_FILTER
        )
        if file_path:
            if not file_path.endswith(PROJECT_FILE_EXT):
                file_path += PROJECT_FILE_EXT
            self._sync_data_from_ui()
            ok, msg = save_project(file_path, self._resume_data)
            if ok:
                self._current_file = file_path
                self._status_file.setText(file_path)
                add_recent_file(RECENT_FILE, file_path)
                self._refresh_recent_menu()
                self._statusbar.showMessage("保存成功", 2000)
            else:
                QMessageBox.warning(self, "保存失败", msg)

    def _refresh_recent_menu(self):
        self._recent_menu.clear()
        recent = get_recent_files(RECENT_FILE)
        if not recent:
            act = self._recent_menu.addAction("无最近文件")
            act.setEnabled(False)
            return
        for f in recent:
            act = self._recent_menu.addAction(os.path.basename(f))
            act.setToolTip(f)
            act.triggered.connect(lambda checked, path=f: self._open_recent(path))

    def _open_recent(self, file_path):
        ok, data, msg = load_project(file_path)
        if ok:
            self._resume_data = data
            self._current_file = file_path
            self._sync_ui_from_data()
            self._update_preview()
            self._status_file.setText(file_path)
            self._undo_stack.clear()
            self._prev_state = copy.deepcopy(self._resume_data)
            self._statusbar.showMessage(f"已加载：{file_path}", 3000)
        else:
            QMessageBox.warning(self, "打开失败", msg)

    def _export_pdf(self):
        self._sync_data_from_ui()
        valid, msg, empty = validate_resume_content(self._resume_data)
        if not valid:
            QMessageBox.warning(self, "导出校验", msg)
            return
        if empty:
            reply = QMessageBox.question(
                self, "导出校验", msg,
                QMessageBox.StandardButton.Yes | QMessageBox.StandardButton.No,
                QMessageBox.StandardButton.No
            )
            if reply == QMessageBox.StandardButton.No:
                return

        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出PDF", "", "PDF文件 (*.pdf)"
        )
        if file_path:
            if not file_path.lower().endswith(".pdf"):
                file_path += ".pdf"
            self._update_preview()
            ok, msg = export_pdf(self._preview_widget, file_path)
            if ok:
                self._statusbar.showMessage(f"PDF导出成功：{file_path}", 3000)
                QMessageBox.information(self, "导出成功", f"PDF已保存至：\n{file_path}")
            else:
                QMessageBox.warning(self, "导出失败", msg)

    def _export_png(self):
        self._sync_data_from_ui()
        valid, msg, empty = validate_resume_content(self._resume_data)
        if not valid:
            QMessageBox.warning(self, "导出校验", msg)
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出PNG", "", "PNG图片 (*.png)"
        )
        if file_path:
            if not file_path.lower().endswith(".png"):
                file_path += ".png"
            self._update_preview()
            ok, msg = export_image(self._preview_widget, file_path, fmt="PNG")
            if ok:
                self._statusbar.showMessage(f"PNG导出成功：{file_path}", 3000)
                QMessageBox.information(self, "导出成功", f"PNG已保存至：\n{file_path}")
            else:
                QMessageBox.warning(self, "导出失败", msg)

    def _export_jpg(self):
        self._sync_data_from_ui()
        valid, msg, empty = validate_resume_content(self._resume_data)
        if not valid:
            QMessageBox.warning(self, "导出校验", msg)
            return
        file_path, _ = QFileDialog.getSaveFileName(
            self, "导出JPG", "", "JPG图片 (*.jpg)"
        )
        if file_path:
            if not file_path.lower().endswith(".jpg"):
                file_path += ".jpg"
            self._update_preview()
            ok, msg = export_image(self._preview_widget, file_path, fmt="JPG")
            if ok:
                self._statusbar.showMessage(f"JPG导出成功：{file_path}", 3000)
                QMessageBox.information(self, "导出成功", f"JPG已保存至：\n{file_path}")
            else:
                QMessageBox.warning(self, "导出失败", msg)

    def _print(self):
        self._update_preview()
        print_resume(self._preview_widget, self)

    def _print_preview(self):
        self._update_preview()
        print_preview(self._preview_widget, self)

    def _show_about(self):
        QMessageBox.about(
            self,
            "关于简历编辑器",
            "简历编辑器 v1.0.0\n\n"
            "轻量化桌面简历编辑工具\n"
            "基于 Python + PyQt6 开发\n\n"
            "功能特色：\n"
            "• 内置多款通用简历模板\n"
            "• 模块化编辑、可视化排版\n"
            "• 多格式导出（PDF/PNG/JPG）\n"
            "• 支持打印预览与打印\n\n"
            "面向求职用户，操作简单易上手"
        )

    def closeEvent(self, event):
        if self._resume_data:
            reply = QMessageBox.question(
                self, "确认退出",
                "是否保存当前简历？",
                QMessageBox.StandardButton.Save |
                QMessageBox.StandardButton.Discard |
                QMessageBox.StandardButton.Cancel,
                QMessageBox.StandardButton.Save
            )
            if reply == QMessageBox.StandardButton.Save:
                self._save_file()
                event.accept()
            elif reply == QMessageBox.StandardButton.Discard:
                event.accept()
            else:
                event.ignore()
        else:
            event.accept()
