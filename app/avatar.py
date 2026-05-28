import os
import base64

from PyQt6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton, QLabel,
    QFileDialog, QSpinBox, QComboBox, QSizePolicy, QMessageBox
)
from PyQt6.QtCore import Qt, QSize, QByteArray, QBuffer, pyqtSignal
from PyQt6.QtGui import QPixmap, QImage, QPainter, QColor, QPen, QPainterPath

from app.i18n import tr


class AvatarManager:
    def __init__(self):
        self._avatar_data = None
        self._avatar_size = 80
        self._avatar_shape = "circle"

    def set_avatar_from_file(self, file_path):
        try:
            if not os.path.exists(file_path):
                return False, "文件不存在"
            image = QImage(file_path)
            if image.isNull():
                return False, "无法加载图片，请检查文件格式"
            if image.width() > 512 or image.height() > 512:
                image = image.scaled(512, 512, Qt.AspectRatioMode.KeepAspectRatio,
                                     Qt.TransformationMode.SmoothTransformation)
            self._avatar_data = self._image_to_base64(image)
            return True, "头像设置成功"
        except Exception as e:
            return False, f"加载头像失败：{str(e)}"

    def set_avatar_from_image(self, image):
        if image.isNull():
            return False
        self._avatar_data = self._image_to_base64(image)
        return True

    def _image_to_base64(self, image):
        if image.isNull():
            return None
        try:
            ba = QByteArray()
            buffer = QBuffer(ba)
            buffer.open(QBuffer.OpenModeFlag.WriteOnly)
            image.save(buffer, "PNG")
            buffer.close()
            return base64.b64encode(ba.data()).decode("ascii")
        except Exception:
            return None

    def _base64_to_image(self, data):
        if not data:
            return QImage()
        try:
            ba = base64.b64decode(data.encode("ascii"))
            qba = QByteArray(ba)
            image = QImage.fromData(qba, "PNG")
            return image
        except Exception:
            return QImage()

    def get_avatar_image(self):
        return self._base64_to_image(self._avatar_data)

    def get_avatar_pixmap(self, size=None, shape=None):
        image = self._base64_to_image(self._avatar_data)
        if image.isNull():
            return QPixmap()
        size = size if size and size > 0 else self._avatar_size
        shape = shape or self._avatar_shape
        scaled = image.scaled(size, size, Qt.AspectRatioMode.KeepAspectRatio,
                              Qt.TransformationMode.SmoothTransformation)
        if shape == "circle":
            return self._create_circular_pixmap(QPixmap.fromImage(scaled), size)
        return QPixmap.fromImage(scaled)

    def _create_circular_pixmap(self, pixmap, size):
        result = QPixmap(size, size)
        result.fill(Qt.GlobalColor.transparent)
        painter = QPainter(result)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        path = QPainterPath()
        path.addEllipse(0, 0, size, size)
        painter.setClipPath(path)
        painter.drawPixmap(0, 0, pixmap)
        painter.end()
        return result

    def has_avatar(self):
        return self._avatar_data is not None

    def clear_avatar(self):
        self._avatar_data = None

    def set_avatar_size(self, size):
        self._avatar_size = max(30, min(200, size))

    def get_avatar_size(self):
        return self._avatar_size

    def set_avatar_shape(self, shape):
        self._avatar_shape = shape if shape in ["circle", "square"] else "circle"

    def get_avatar_shape(self):
        return self._avatar_shape

    def to_dict(self):
        return {
            "has_avatar": self.has_avatar(),
            "data": self._avatar_data,
            "size": self._avatar_size,
            "shape": self._avatar_shape,
        }

    def from_dict(self, data):
        if not data:
            return
        self._avatar_data = data.get("data")
        self._avatar_size = data.get("size", 80)
        self._avatar_shape = data.get("shape", "circle")


class AvatarEditorWidget(QWidget):
    avatar_changed = pyqtSignal(dict)

    def __init__(self, parent=None):
        super().__init__(parent)
        self._manager = AvatarManager()
        self._setup_ui()

    def _setup_ui(self):
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)
        layout.setSpacing(6)

        self._preview_label = QLabel()
        self._preview_label.setFixedSize(100, 100)
        self._preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self._preview_label.setStyleSheet("border: 1px dashed #999; background: #f5f5f5;")
        self._preview_label.setToolTip("头像预览")
        layout.addWidget(self._preview_label, alignment=Qt.AlignmentFlag.AlignCenter)

        btn_layout = QHBoxLayout()
        self._upload_btn = QPushButton(tr("upload_avatar"))
        self._upload_btn.setToolTip("上传本地图片作为头像")
        self._upload_btn.clicked.connect(self._upload_avatar)
        btn_layout.addWidget(self._upload_btn)

        self._clear_btn = QPushButton(tr("clear_avatar"))
        self._clear_btn.setToolTip("清除当前头像")
        self._clear_btn.clicked.connect(self._clear_avatar)
        btn_layout.addWidget(self._clear_btn)
        layout.addLayout(btn_layout)

        size_layout = QHBoxLayout()
        size_layout.addWidget(QLabel(tr("avatar_size")))
        self._size_spin = QSpinBox()
        self._size_spin.setRange(30, 200)
        self._size_spin.setValue(80)
        self._size_spin.setToolTip("调整头像大小（30-200像素）")
        self._size_spin.valueChanged.connect(self._on_size_changed)
        size_layout.addWidget(self._size_spin)
        layout.addLayout(size_layout)

        shape_layout = QHBoxLayout()
        shape_layout.addWidget(QLabel(tr("avatar_shape")))
        self._shape_combo = QComboBox()
        self._shape_combo.addItem(tr("avatar_circle"), "circle")
        self._shape_combo.addItem(tr("avatar_square"), "square")
        self._shape_combo.setToolTip("选择头像显示形状")
        self._shape_combo.currentIndexChanged.connect(self._on_shape_changed)
        shape_layout.addWidget(self._shape_combo)
        layout.addLayout(shape_layout)

        layout.addStretch()
        self._update_preview()

    def _upload_avatar(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self, tr("upload_avatar"), "",
            "图片文件 (*.png *.jpg *.jpeg *.bmp *.gif)"
        )
        if file_path:
            ok, msg = self._manager.set_avatar_from_file(file_path)
            if ok:
                self._update_preview()
                self.avatar_changed.emit(self._manager.to_dict())
                QMessageBox.information(self, "成功", msg)
            else:
                QMessageBox.warning(self, "失败", msg)

    def _clear_avatar(self):
        self._manager.clear_avatar()
        self._update_preview()
        self.avatar_changed.emit(self._manager.to_dict())

    def _on_size_changed(self, value):
        self._manager.set_avatar_size(value)
        self._update_preview()
        self.avatar_changed.emit(self._manager.to_dict())

    def _on_shape_changed(self):
        shape = self._shape_combo.currentData()
        self._manager.set_avatar_shape(shape)
        self._update_preview()
        self.avatar_changed.emit(self._manager.to_dict())

    def _update_preview(self):
        if self._manager.has_avatar():
            pixmap = self._manager.get_avatar_pixmap(90)
            if not pixmap.isNull():
                self._preview_label.setPixmap(pixmap)
                self._preview_label.setStyleSheet("border: 1px solid #ccc; background: #fff;")
                return
        self._preview_label.clear()
        self._preview_label.setText("点击上方按钮\n上传头像")
        self._preview_label.setStyleSheet("border: 1px dashed #999; background: #f5f5f5;")

    def get_manager(self):
        return self._manager

    def to_dict(self):
        return self._manager.to_dict()

    def from_dict(self, data):
        self._manager.from_dict(data)
        self._size_spin.setValue(self._manager.get_avatar_size())
        idx = self._shape_combo.findData(self._manager.get_avatar_shape())
        if idx >= 0:
            self._shape_combo.setCurrentIndex(idx)
        self._update_preview()
