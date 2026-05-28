import os
import tempfile

from PyQt6.QtCore import QSize, QRectF, Qt, QMarginsF
from PyQt6.QtGui import QPainter, QImage, QPageSize, QPageLayout
from PyQt6.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog
from PyQt6.QtWidgets import QMessageBox

from app.styles import PAGE_SIZES, DEFAULT_PAGE_SIZE


def _get_a4_page_size():
    return QPageSize(QPageSize.PageSizeId.A4)


def export_pdf(widget, file_path, page_size_name=None, resolution=300):
    try:
        from PyQt6.QtCore import QMarginsF, QPoint
        page_size_name = page_size_name or DEFAULT_PAGE_SIZE
        pw, ph = PAGE_SIZES.get(page_size_name, PAGE_SIZES[DEFAULT_PAGE_SIZE])

        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
        printer.setOutputFileName(file_path)
        printer.setResolution(resolution)
        page_layout = QPageLayout(_get_a4_page_size(), QPageLayout.Orientation.Portrait,
                                  QMarginsF(pw * 0.08, ph * 0.05, pw * 0.08, ph * 0.05))
        printer.setPageLayout(page_layout)

        orig_size = widget.size()
        a4_w = 794
        a4_h = 1123
        widget.resize(a4_w, max(widget.height(), a4_h))
        widget.layout()

        painter = QPainter()
        if not painter.begin(printer):
            widget.resize(orig_size)
            return False, "无法初始化PDF渲染器"

        try:
            page_rect = printer.pageRect(QPrinter.Unit.DevicePixel)
            content_w = page_rect.width()
            content_h = page_rect.height()

            total_h = widget.height()
            scale = content_w / widget.width()
            scaled_h = total_h * scale

            pages_needed = max(1, int((scaled_h + content_h - 1) // content_h))

            for page in range(pages_needed):
                if page > 0:
                    printer.newPage()

                y_offset = page * content_h / scale

                painter.save()
                painter.scale(scale, scale)
                painter.translate(0, -y_offset)
                widget.render(painter, QPoint(0, 0))
                painter.restore()
        finally:
            painter.end()
            widget.resize(orig_size)

        return True, "PDF导出成功"
    except Exception as e:
        import traceback
        traceback.print_exc()
        return False, f"PDF导出失败：{str(e)}"


def export_image(widget, file_path, fmt="PNG", resolution=300, page_size_name=None):
    try:
        page_size_name = page_size_name or DEFAULT_PAGE_SIZE
        pw, ph = PAGE_SIZES.get(page_size_name, PAGE_SIZES[DEFAULT_PAGE_SIZE])

        scale_factor = resolution / 96.0
        img_w = int(pw / 25.4 * resolution)
        img_h = int(ph / 25.4 * resolution)

        image = QImage(img_w, img_h, QImage.Format.Format_ARGB32)
        image.fill(Qt.GlobalColor.white)

        painter = QPainter(image)
        sx = img_w / widget.width()
        sy = img_h / widget.height()
        s = min(sx, sy)

        dx = (img_w - widget.width() * s) / 2
        dy = (img_h - widget.height() * s) / 2

        painter.translate(dx, dy)
        painter.scale(s, s)
        widget.render(painter)
        painter.end()

        if image.save(file_path, fmt, quality=95):
            return True, f"图片导出成功"
        else:
            return False, "图片保存失败"
    except Exception as e:
        return False, f"图片导出失败：{str(e)}"


def print_resume(widget, parent=None):
    try:
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        page_layout = QPageLayout(_get_a4_page_size(), QPageLayout.Orientation.Portrait, QMarginsF(20, 20, 20, 20))
        printer.setPageLayout(page_layout)

        dialog = QPrintDialog(printer, parent)
        if dialog.exec() == QPrintDialog.DialogCode.Accepted:
            painter = QPainter()
            if not painter.begin(printer):
                QMessageBox.warning(parent, "打印失败", "无法初始化打印渲染器")
                return False

            scale_x = printer.pageRect(QPrinter.Unit.DevicePixel).width() / widget.width()
            scale_y = printer.pageRect(QPrinter.Unit.DevicePixel).height() / widget.height()
            scale = min(scale_x, scale_y)
            painter.scale(scale, scale)
            widget.render(painter)
            painter.end()
            return True
        return False
    except Exception as e:
        QMessageBox.warning(parent, "打印失败", f"打印出错：{str(e)}")
        return False


def print_preview(widget, parent=None):
    try:
        printer = QPrinter(QPrinter.PrinterMode.HighResolution)
        page_layout = QPageLayout(_get_a4_page_size(), QPageLayout.Orientation.Portrait, QMarginsF(20, 20, 20, 20))
        printer.setPageLayout(page_layout)

        preview = QPrintPreviewDialog(printer, parent)

        def render_page(p):
            painter = QPainter()
            if not painter.begin(p):
                return
            scale_x = p.pageRect(QPrinter.Unit.DevicePixel).width() / widget.width()
            scale_y = p.pageRect(QPrinter.Unit.DevicePixel).height() / widget.height()
            scale = min(scale_x, scale_y)
            painter.scale(scale, scale)
            widget.render(painter)
            painter.end()

        preview.paintRequested.connect(render_page)
        preview.exec()
    except Exception as e:
        QMessageBox.warning(parent, "打印预览失败", f"预览出错：{str(e)}")


def validate_resume_content(resume_data):
    total_chars = 0
    empty_sections = []
    for key, sec in resume_data.get("sections", {}).items():
        if key == "_custom":
            continue
        if not isinstance(sec, dict):
            continue
        content = sec.get("content", "").strip()
        if not content:
            from app.templates import SECTION_LABELS
            empty_sections.append(SECTION_LABELS.get(key, key))
        total_chars += len(content)

    custom_sections = resume_data.get("sections", {}).get("_custom", [])
    for sec in custom_sections:
        if not isinstance(sec, dict):
            continue
        content = sec.get("content", "").strip()
        if not content:
            empty_sections.append(sec.get("title", "自定义板块"))
        total_chars += len(content)

    if total_chars == 0:
        return False, "简历内容为空，请填写后再导出。", empty_sections

    if len(empty_sections) > 0:
        return True, f"以下板块内容为空：{'、'.join(empty_sections)}，是否仍要导出？", empty_sections

    return True, "简历内容完整，可以导出。", []
