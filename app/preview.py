import copy

from PyQt6.QtWidgets import QWidget, QSizePolicy
from PyQt6.QtCore import Qt, QSize
from PyQt6.QtGui import QFont, QPainter, QColor, QPen

from app.templates import SECTION_LABELS
from app.styles import PAGE_SIZES, DEFAULT_PAGE_SIZE


class ResumePreviewWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._resume_data = None
        self.setMinimumWidth(400)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self._scale = 1.0
        self.setToolTip("简历实时预览区域，所见即所得")

    def set_resume_data(self, data):
        self._resume_data = data
        self.update()

    def get_resume_data(self):
        return self._resume_data

    def paintEvent(self, event):
        if not self._resume_data:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        cs = self._resume_data.get("color_scheme", {})
        gs = self._resume_data.get("global_style", {})
        layout_cfg = self._resume_data.get("page_layout", {})
        margin = layout_cfg.get("margin", {"top": 20, "bottom": 20, "left": 25, "right": 25})

        page_w = self.width() - 40
        page_h = self.height() - 40
        if page_w < 100 or page_h < 100:
            painter.end()
            return

        page_x = 20
        page_y = 20

        painter.fillRect(page_x, page_y, page_w, page_h, QColor(cs.get("bg", "#FFFFFF")))

        pen = QPen(QColor(cs.get("divider", "#DEE2E6")))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawRect(page_x, page_y, page_w, page_h)

        mt = margin.get("top", 20) * 1.5
        mb = margin.get("bottom", 20) * 1.5
        ml = margin.get("left", 25) * 1.5
        mr = margin.get("right", 25) * 1.5

        content_x = page_x + ml
        content_w = page_w - ml - mr
        cur_y = page_y + mt

        font_family = gs.get("font_family", "Microsoft YaHei")
        font_size = gs.get("font_size", 10)
        font_color = QColor(gs.get("font_color", "#2C3E50"))
        line_spacing = gs.get("line_spacing", 1.5)
        para_spacing = gs.get("paragraph_spacing", 6)

        heading_font = QFont(font_family, font_size + 3, QFont.Weight.Bold)
        body_font = QFont(font_family, font_size)
        accent_color = QColor(cs.get("accent", "#3498DB"))
        divider_color = QColor(cs.get("divider", "#DEE2E6"))
        section_bg = QColor(cs.get("section_bg", "#F8F9FA"))

        sections_data = dict(self._resume_data.get("sections", {}))
        custom_sections = sections_data.pop("_custom", [])

        order = self._resume_data.get("section_order", list(sections_data.keys()))

        for key in order:
            if key not in sections_data:
                continue
            sec = sections_data[key]
            if not sec.get("visible", True):
                continue

            content = sec.get("content", "").strip()
            title = SECTION_LABELS.get(key, key)
            cur_y = self._draw_section(painter, title, content, cur_y, content_x, content_w,
                                       page_y, page_h, mb, heading_font, body_font, font_color,
                                       accent_color, divider_color, section_bg, font_size,
                                       line_spacing, para_spacing)
            if cur_y is None:
                painter.end()
                return

        for sec in custom_sections:
            if not sec.get("visible", True):
                continue
            content = sec.get("content", "").strip()
            title = sec.get("title", "自定义板块")
            cur_y = self._draw_section(painter, title, content, cur_y, content_x, content_w,
                                       page_y, page_h, mb, heading_font, body_font, font_color,
                                       accent_color, divider_color, section_bg, font_size,
                                       line_spacing, para_spacing)
            if cur_y is None:
                painter.end()
                return

        painter.end()

    def _draw_section(self, painter, title, content, cur_y, content_x, content_w,
                      page_y, page_h, mb, heading_font, body_font, font_color,
                      accent_color, divider_color, section_bg, font_size,
                      line_spacing, para_spacing):
        if cur_y + 40 > page_y + page_h - mb:
            return None

        painter.fillRect(int(content_x - 4), int(cur_y - 2), int(content_w + 8), 24, section_bg)

        painter.setPen(QPen(accent_color, 2))
        painter.drawLine(int(content_x - 4), int(cur_y - 2), int(content_x - 4), int(cur_y + 20))

        painter.setFont(heading_font)
        painter.setPen(accent_color)
        painter.drawText(int(content_x + 4), int(cur_y + 16), title)

        cur_y += 28

        painter.setPen(QPen(divider_color, 1))
        painter.drawLine(int(content_x), int(cur_y), int(content_x + content_w), int(cur_y))
        cur_y += 4

        if content:
            painter.setFont(body_font)
            painter.setPen(font_color)

            lines = content.split("\n")
            for line in lines:
                if cur_y + font_size + 4 > page_y + page_h - mb:
                    return None

                if not line.strip():
                    cur_y += para_spacing * 0.5
                    continue

                fm = painter.fontMetrics()
                text_width = fm.horizontalAdvance(line)

                if text_width <= content_w:
                    painter.drawText(int(content_x), int(cur_y + font_size + 2), line)
                    cur_y += int(font_size * line_spacing) + 2
                else:
                    char_width = fm.horizontalAdvance("汉")
                    chars_per_line = max(1, int(content_w / (char_width if char_width > 0 else font_size)))
                    for i in range(0, len(line), chars_per_line):
                        chunk = line[i:i + chars_per_line]
                        if cur_y + font_size + 4 > page_y + page_h - mb:
                            return None
                        painter.drawText(int(content_x), int(cur_y + font_size + 2), chunk)
                        cur_y += int(font_size * line_spacing) + 2

        cur_y += para_spacing
        return cur_y
