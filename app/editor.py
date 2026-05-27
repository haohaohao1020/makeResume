from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QTextEdit,
    QPushButton, QMenu, QSizePolicy, QFrame, QApplication
)
from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QTextCursor, QPalette, QColor

from app.templates import SECTION_LABELS, DEFAULT_SECTION_CONTENT


class SectionWidget(QFrame):
    content_changed = pyqtSignal(str, str)
    visibility_changed = pyqtSignal(str, bool)
    move_up_requested = pyqtSignal(str)
    move_down_requested = pyqtSignal(str)
    delete_requested = pyqtSignal(str)

    def __init__(self, section_key, title, content="", visible=True, is_custom=False, parent=None):
        super().__init__(parent)
        self.section_key = section_key
        self.is_custom = is_custom
        self._visible = visible
        self._setup_ui(title, content)
        self.setFrameShape(QFrame.Shape.StyledPanel)

    def _setup_ui(self, title, content):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        layout.setSpacing(4)

        header_layout = QHBoxLayout()
        header_layout.setSpacing(6)

        self.toggle_btn = QPushButton("▼" if self._visible else "▶")
        self.toggle_btn.setFixedSize(20, 20)
        self.toggle_btn.setFlat(True)
        self.toggle_btn.setToolTip("展开/折叠板块")
        self.toggle_btn.clicked.connect(self._toggle_visibility)
        header_layout.addWidget(self.toggle_btn)

        self.title_label = QLabel(title)
        self.title_label.setStyleSheet("font-weight: bold; font-size: 12px;")
        header_layout.addWidget(self.title_label)

        header_layout.addStretch()

        self.menu_btn = QPushButton("⋮")
        self.menu_btn.setFixedSize(20, 20)
        self.menu_btn.setFlat(True)
        self.menu_btn.setToolTip("板块操作菜单")
        self.menu_btn.clicked.connect(self._show_menu)
        header_layout.addWidget(self.menu_btn)

        layout.addLayout(header_layout)

        self.editor = QTextEdit()
        self.editor.setPlaceholderText(f"请输入{title}内容...")
        self.editor.setPlainText(content)
        self.editor.setMaximumHeight(150)
        self.editor.setMinimumHeight(60)
        self.editor.setToolTip(f"编辑{title}内容，支持复制/剪切/粘贴")
        self.editor.setVisible(self._visible)
        self.editor.textChanged.connect(self._on_text_changed)
        layout.addWidget(self.editor)

        self.char_count_label = QLabel(f"字数：{len(content)}")
        self.char_count_label.setStyleSheet("color: #999; font-size: 9px;")
        self.char_count_label.setVisible(self._visible)
        layout.addWidget(self.char_count_label)

    def _toggle_visibility(self):
        self._visible = not self._visible
        self.editor.setVisible(self._visible)
        self.char_count_label.setVisible(self._visible)
        self.toggle_btn.setText("▼" if self._visible else "▶")
        self.visibility_changed.emit(self.section_key, self._visible)

    def _show_menu(self):
        menu = QMenu(self)
        menu.setToolTip("板块操作菜单")

        act_up = menu.addAction("上移")
        act_up.setToolTip("将此板块上移一位")
        act_up.triggered.connect(lambda: self.move_up_requested.emit(self.section_key))

        act_down = menu.addAction("下移")
        act_down.setToolTip("将此板块下移一位")
        act_down.triggered.connect(lambda: self.move_down_requested.emit(self.section_key))

        menu.addSeparator()

        act_clear = menu.addAction("清空内容")
        act_clear.setToolTip("清空此板块文字，不改变版式布局")
        act_clear.triggered.connect(self._clear_content)

        act_reset = menu.addAction("重置样式")
        act_reset.setToolTip("恢复此板块为模板默认样式")
        act_reset.triggered.connect(lambda: self.content_changed.emit(self.section_key, self.editor.toPlainText()))

        if self.is_custom:
            menu.addSeparator()
            act_del = menu.addAction("删除板块")
            act_del.setToolTip("删除此自定义板块")
            act_del.triggered.connect(lambda: self.delete_requested.emit(self.section_key))

        menu.exec(self.menu_btn.mapToGlobal(self.menu_btn.rect().bottomLeft()))

    def _clear_content(self):
        self.editor.clear()

    def _on_text_changed(self):
        text = self.editor.toPlainText()
        self.char_count_label.setText(f"字数：{len(text)}")
        self.content_changed.emit(self.section_key, text)

    def get_content(self):
        return self.editor.toPlainText()

    def set_content(self, content):
        self.editor.setPlainText(content)

    def get_char_count(self):
        return len(self.editor.toPlainText())

    def set_title(self, title):
        self.title_label.setText(title)

    def apply_font(self, font):
        self.editor.setFont(font)

    def apply_alignment(self, alignment):
        cursor = self.editor.textCursor()
        cursor.select(QTextCursor.SelectionType.Document)
        fmt = cursor.blockFormat()
        fmt.setAlignment(alignment)
        cursor.setBlockFormat(fmt)
        self.editor.setTextCursor(cursor)


class SectionEditorPanel(QWidget):
    content_changed = pyqtSignal()
    section_order_changed = pyqtSignal()
    custom_section_added = pyqtSignal(str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._sections = {}
        self._section_order = []
        self._custom_counter = 0
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        from PyQt6.QtWidgets import QScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        scroll.setToolTip("简历各板块编辑区域")

        self._container = QWidget()
        self._container_layout = QVBoxLayout(self._container)
        self._container_layout.setContentsMargins(4, 4, 4, 4)
        self._container_layout.setSpacing(2)
        self._container_layout.addStretch()

        scroll.setWidget(self._container)
        layout.addWidget(scroll)

        btn_layout = QHBoxLayout()
        self.add_section_btn = QPushButton("+ 添加自定义板块")
        self.add_section_btn.setToolTip("添加新的自定义板块")
        self.add_section_btn.clicked.connect(self._add_custom_section)
        btn_layout.addWidget(self.add_section_btn)
        layout.addLayout(btn_layout)

    def load_sections(self, sections_data, section_order):
        self._clear_all()

        for key in section_order:
            if key in sections_data:
                sec = sections_data[key]
                title = SECTION_LABELS.get(key, key)
                widget = SectionWidget(
                    section_key=key,
                    title=title,
                    content=sec.get("content", ""),
                    visible=sec.get("visible", True),
                    is_custom=False,
                )
                self._register_section(widget, key)

        for sec in sections_data.get("_custom", []):
            key = sec.get("key", f"custom_{self._custom_counter}")
            self._custom_counter += 1
            widget = SectionWidget(
                section_key=key,
                title=sec.get("title", "自定义板块"),
                content=sec.get("content", ""),
                visible=sec.get("visible", True),
                is_custom=True,
            )
            self._register_section(widget, key)

    def _register_section(self, widget, key):
        widget.content_changed.connect(self._on_content_changed)
        widget.visibility_changed.connect(self._on_visibility_changed)
        widget.move_up_requested.connect(self._move_section_up)
        widget.move_down_requested.connect(self._move_section_down)
        widget.delete_requested.connect(self._delete_custom_section)
        self._sections[key] = widget
        self._section_order.append(key)
        idx = self._container_layout.count() - 1
        self._container_layout.insertWidget(idx, widget)

    def _clear_all(self):
        for key in list(self._sections.keys()):
            w = self._sections.pop(key)
            w.deleteLater()
        self._section_order.clear()

    def _on_content_changed(self, key, text):
        self.content_changed.emit()

    def _on_visibility_changed(self, key, visible):
        self.content_changed.emit()

    def _move_section_up(self, key):
        idx = self._section_order.index(key)
        if idx > 0:
            self._swap_sections(idx, idx - 1)
            self.section_order_changed.emit()

    def _move_section_down(self, key):
        idx = self._section_order.index(key)
        if idx < len(self._section_order) - 1:
            self._swap_sections(idx, idx + 1)
            self.section_order_changed.emit()

    def _swap_sections(self, i, j):
        self._section_order[i], self._section_order[j] = self._section_order[j], self._section_order[i]
        self._rebuild_layout()

    def _rebuild_layout(self):
        stretch = self._container_layout.takeAt(self._container_layout.count() - 1)
        while self._container_layout.count():
            self._container_layout.takeAt(0)
        for key in self._section_order:
            self._container_layout.addWidget(self._sections[key])
        self._container_layout.addStretch()

    def _delete_custom_section(self, key):
        if key in self._sections:
            w = self._sections.pop(key)
            self._section_order.remove(key)
            self._container_layout.removeWidget(w)
            w.deleteLater()
            self.content_changed.emit()

    def _add_custom_section(self):
        from PyQt6.QtWidgets import QInputDialog
        title, ok = QInputDialog.getText(self, "添加自定义板块", "板块标题：")
        if ok and title.strip():
            key = f"custom_{self._custom_counter}"
            self._custom_counter += 1
            widget = SectionWidget(
                section_key=key,
                title=title.strip(),
                content="",
                visible=True,
                is_custom=True,
            )
            self._register_section(widget, key)
            self.custom_section_added.emit(title.strip())
            self.content_changed.emit()

    def get_sections_data(self):
        sections = {}
        custom = []
        for key in self._section_order:
            w = self._sections[key]
            data = {
                "content": w.get_content(),
                "visible": w._visible,
            }
            if w.is_custom:
                data["key"] = key
                data["title"] = w.title_label.text()
                custom.append(data)
            else:
                sections[key] = data
        sections["_custom"] = custom
        return sections, list(self._section_order)

    def get_total_char_count(self):
        return sum(w.get_char_count() for w in self._sections.values())

    def apply_font_to_all(self, font):
        for w in self._sections.values():
            w.apply_font(font)

    def clear_all_content(self):
        for w in self._sections.values():
            w._clear_content()

    def reset_all_style(self):
        self.content_changed.emit()
