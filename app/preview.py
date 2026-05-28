import copy

from PyQt6.QtWidgets import QWidget, QSizePolicy
from PyQt6.QtCore import Qt, QSize, QRect, QRectF, QByteArray
from PyQt6.QtGui import QFont, QPainter, QColor, QPen, QBrush, QPixmap, QPainterPath

from app.templates import SECTION_LABELS
from app.styles import PAGE_SIZES, DEFAULT_PAGE_SIZE


class ResumePreviewWidget(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._resume_data = None
        self._content_height = 1200
        self.setMinimumWidth(400)
        self.setMinimumHeight(1200)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.MinimumExpanding)
        self._scale = 1.0
        self.setToolTip("简历实时预览区域，所见即所得")

        self._show_grid = False
        self._show_ruler = True
        self._ruler_width = 20
        self._grid_size = 20

        self._bg_color = None
        self._bg_texture = "none"

        self._page_breaks = []

    def set_resume_data(self, data):
        self._resume_data = data
        self._calculate_content_height()
        self.updateGeometry()
        self.update()

    def get_resume_data(self):
        return self._resume_data

    def set_show_grid(self, show):
        self._show_grid = show
        self.update()

    def set_show_ruler(self, show):
        self._show_ruler = show
        self.update()

    def set_background_color(self, color):
        self._bg_color = color
        self.update()

    def set_background_texture(self, texture):
        self._bg_texture = texture
        self.update()

    def set_page_breaks(self, breaks):
        self._page_breaks = breaks or []
        self.update()

    def sizeHint(self):
        return QSize(self.width(), max(self._content_height, 1200))

    def _calculate_content_height(self):
        if not self._resume_data:
            self._content_height = 1200
            return

        gs = self._resume_data.get("global_style", {})
        layout_cfg = self._resume_data.get("page_layout", {})
        margin = layout_cfg.get("margin", {"top": 20, "bottom": 20, "left": 25, "right": 25})

        page_w = self.width() - 40 if self.width() > 100 else 750
        page_h = 1200

        mt = margin.get("top", 20) * 1.5
        mb = margin.get("bottom", 20) * 1.5
        ml = margin.get("left", 25) * 1.5
        mr = margin.get("right", 25) * 1.5

        content_x = 20 + ml
        content_w = page_w - ml - mr
        cur_y = 20 + mt

        avatar_size = 0
        avatar_config = self._resume_data.get("avatar", {})
        if avatar_config.get("has_avatar", False):
            avatar_size = avatar_config.get("size", 80)
            cur_y += avatar_size + 20

        font_size = gs.get("font_size", 10)
        line_spacing = gs.get("line_spacing", 1.5)
        para_spacing = gs.get("paragraph_spacing", 6)

        all_sections = self._get_all_sections_in_order()

        for sec in all_sections:
            if not sec.get("visible", True):
                continue
            content = sec.get("content", "").strip()
            cur_y += 40
            if content:
                lines = content.split("\n")
                for line in lines:
                    if not line.strip():
                        cur_y += para_spacing * 0.5
                        continue
                    char_width = font_size * 0.6
                    chars_per_line = max(1, int(content_w / char_width)) if char_width > 0 else 1
                    line_count = max(1, (len(line) + chars_per_line - 1) // chars_per_line)
                    cur_y += int(font_size * line_spacing + 2) * line_count
            cur_y += para_spacing

        self._content_height = int(cur_y + mb + 40)

    def _get_all_sections_in_order(self):
        if not self._resume_data:
            return []

        sections_data = dict(self._resume_data.get("sections", {}))
        custom_sections = sections_data.pop("_custom", [])
        order = self._resume_data.get("section_order", list(sections_data.keys()))

        custom_map = {}
        for sec in custom_sections:
            if "key" in sec:
                custom_map[sec["key"]] = sec

        result = []
        for key in order:
            if key in sections_data:
                sec_data = sections_data[key]
                result.append({
                    "key": key,
                    "title": SECTION_LABELS.get(key, key),
                    "content": sec_data.get("content", ""),
                    "visible": sec_data.get("visible", True),
                    "is_custom": False,
                })
            elif key in custom_map:
                sec_data = custom_map[key]
                result.append({
                    "key": key,
                    "title": sec_data.get("title", "自定义板块"),
                    "content": sec_data.get("content", ""),
                    "visible": sec_data.get("visible", True),
                    "is_custom": True,
                })

        return result

    def paintEvent(self, event):
        if not self._resume_data:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)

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

        bg_color = QColor(self._bg_color) if self._bg_color else QColor(cs.get("bg", "#FFFFFF"))
        painter.fillRect(page_x, page_y, page_w, page_h, bg_color)
        self._draw_texture(painter, page_x, page_y, page_w, page_h, bg_color)

        pen = QPen(QColor(cs.get("divider", "#DEE2E6")))
        pen.setWidth(1)
        painter.setPen(pen)
        painter.drawRect(page_x, page_y, page_w, page_h)

        if self._show_ruler:
            self._draw_ruler(painter, page_x, page_y, page_w, page_h)

        if self._show_grid:
            self._draw_grid(painter, page_x, page_y, page_w, page_h)

        mt = margin.get("top", 20) * 1.5
        mb = margin.get("bottom", 20) * 1.5
        ml = margin.get("left", 25) * 1.5
        mr = margin.get("right", 25) * 1.5

        content_x = page_x + ml
        content_w = page_w - ml - mr
        cur_y = page_y + mt

        avatar_config = self._resume_data.get("avatar", {})
        if avatar_config.get("has_avatar", False):
            avatar_data = avatar_config.get("data")
            avatar_size = avatar_config.get("size", 80)
            avatar_shape = avatar_config.get("shape", "circle")
            cur_y = self._draw_avatar(painter, avatar_data, avatar_size, avatar_shape, content_x, cur_y, content_w)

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

        all_sections = self._get_all_sections_in_order()

        for sec in all_sections:
            if not sec.get("visible", True):
                continue
            title = sec.get("title", "")
            content = sec.get("content", "").strip()

            cur_y = self._draw_section(painter, title, content, cur_y, content_x, content_w,
                                       page_y, page_h, mb, heading_font, body_font, font_color,
                                       accent_color, divider_color, section_bg, font_size,
                                       line_spacing, para_spacing)

        self._draw_page_break_lines(painter, page_x, page_w, page_y, page_h)

        painter.end()

    def _draw_texture(self, painter, x, y, w, h, bg_color):
        if self._bg_texture == "none":
            return
        painter.save()
        pen = QPen()
        pen.setWidth(1)
        pen.setColor(bg_color.darker(105))
        painter.setPen(pen)

        if self._bg_texture == "dots":
            for i in range(x, x + w, 10):
                for j in range(y, y + h, 10):
                    painter.drawPoint(i, j)
        elif self._bg_texture == "lines":
            for i in range(y, y + h, 15):
                painter.drawLine(x, i, x + w, i)
        elif self._bg_texture == "grid":
            for i in range(x, x + w, 20):
                painter.drawLine(i, y, i, y + h)
            for j in range(y, y + h, 20):
                painter.drawLine(x, j, x + w, j)
        painter.restore()

    def _draw_ruler(self, painter, px, py, pw, ph):
        ruler_color = QColor("#E0E0E0")
        text_color = QColor("#666666")

        painter.fillRect(px, py - self._ruler_width, pw, self._ruler_width, ruler_color)
        painter.fillRect(px - self._ruler_width, py, self._ruler_width, ph, ruler_color)

        painter.setPen(QPen(text_color))
        font = QFont()
        font.setPointSize(7)
        painter.setFont(font)

        for i in range(0, int(pw), 50):
            x_pos = px + i
            painter.drawLine(x_pos, py + self._ruler_width - 10, x_pos, py + self._ruler_width)
            if i % 100 == 0:
                painter.drawText(x_pos + 2, py + self._ruler_width - 3, str(i))

        for j in range(0, int(ph), 50):
            y_pos = py + j
            painter.drawLine(px + self._ruler_width - 10, y_pos, px + self._ruler_width, y_pos)
            if j % 100 == 0:
                painter.drawText(px + 2, y_pos + 3, str(j))

    def _draw_grid(self, painter, px, py, pw, ph):
        pen = QPen(QColor("#E8E8E8"))
        pen.setWidth(1)
        pen.setStyle(Qt.PenStyle.DotLine)
        painter.setPen(pen)
        for i in range(px, px + pw, self._grid_size):
            painter.drawLine(i, py, i, py + ph)
        for j in range(py, py + ph, self._grid_size):
            painter.drawLine(px, j, px + pw, j)

    def _draw_avatar(self, painter, avatar_data, size, shape, x, y, w):
        if not avatar_data:
            return y

        avatar_img = self._base64_to_image(avatar_data)
        if avatar_img.isNull():
            return y

        painter.save()

        avatar_x = x + w - size
        avatar_y = y

        scaled = avatar_img.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        pixmap = QPixmap.fromImage(scaled)

        if shape == "circle":
            path = QPainterPath()
            path.addEllipse(avatar_x, avatar_y, size, size)
            painter.setClipPath(path)
            painter.drawPixmap(avatar_x, avatar_y, pixmap)
        else:
            painter.drawPixmap(avatar_x, avatar_y, pixmap)

        painter.restore()
        return y + size + 10

    def _base64_to_image(self, data):
        import base64
        from PyQt6.QtGui import QImage
        try:
            ba = base64.b64decode(data.encode("ascii"))
            qba = QByteArray(ba)
            return QImage.fromData(qba, "PNG")
        except Exception:
            return QImage()

    def _draw_section(self, painter, title, content, cur_y, content_x, content_w,
                      page_y, page_h, mb, heading_font, body_font, font_color,
                      accent_color, divider_color, section_bg, font_size,
                      line_spacing, para_spacing):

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
                        painter.drawText(int(content_x), int(cur_y + font_size + 2), chunk)
                        cur_y += int(font_size * line_spacing) + 2

        cur_y += para_spacing
        return cur_y

    def _draw_page_break_lines(self, painter, page_x, page_w, page_y, page_h):
        a4_h = 1123
        for i in range(1, 10):
            break_y = page_y + a4_h * i
            if break_y > page_y + page_h - 40:
                break
            pen = QPen(QColor("#FF6B6B"))
            pen.setWidth(2)
            pen.setStyle(Qt.PenStyle.DashLine)
            painter.setPen(pen)
            painter.drawLine(page_x, break_y, page_x + page_w, break_y)
            painter.drawText(page_x + 4, break_y - 4, "--- 分页 ---")
