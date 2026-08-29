"""
Виджет кровавых подтёков по бокам окна.
Рисует случайные капли крови, стекающие сверху вниз.
"""
import random
from PyQt6.QtWidgets import QWidget
from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QPainter, QColor, QPainterPath, QLinearGradient


class BloodDrop:
    """Одна капля крови."""
    def __init__(self, x: float, width: float, max_height: float):
        self.x = x
        self.w = width
        self.max_h = max_height
        self.current_h = random.uniform(20, max_height * 0.6)
        self.drip_y = 0.0          # кончик капли
        self.drip_speed = 0.0
        self.drip_r = 0.0          # радиус шарика на конце
        self.dripping = False
        self.alpha = random.randint(160, 220)
        self._reset()

    def _reset(self):
        self.current_h = random.uniform(30, self.max_h * 0.65)
        self.drip_y = self.current_h
        self.drip_speed = random.uniform(0.4, 1.8)
        self.drip_r = random.uniform(3, 7)
        self.dripping = True
        self.alpha = random.randint(140, 220)

    def update(self, total_height: float):
        if self.dripping:
            self.drip_y += self.drip_speed
            if self.drip_y > total_height + 20:
                self._reset()


class BloodSideWidget(QWidget):
    """Полоса с кровавыми подтёками — ставится по левому или правому краю."""

    DROP_COUNT = 7
    WIDTH = 28

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedWidth(self.WIDTH)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.drops: list[BloodDrop] = []
        self._init_drops()

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(30)   # ~33 fps

    def _init_drops(self):
        w = self.WIDTH
        for i in range(self.DROP_COUNT):
            x = random.uniform(2, w - 8)
            dw = random.uniform(4, 10)
            h = max(self.height(), 200)
            self.drops.append(BloodDrop(x, dw, h * random.uniform(0.2, 0.7)))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        # Пересоздаём капли при изменении размера
        self.drops.clear()
        self._init_drops()

    def _tick(self):
        for d in self.drops:
            d.update(self.height())
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        # Фоновая полоса — тёмно-красный градиент
        grad = QLinearGradient(0, 0, self.WIDTH, 0)
        grad.setColorAt(0, QColor(20, 0, 0, 180))
        grad.setColorAt(1, QColor(8,  0, 0, 80))
        painter.fillRect(self.rect(), grad)

        for drop in self.drops:
            self._draw_drop(painter, drop)

        painter.end()

    def _draw_drop(self, painter: QPainter, drop: BloodDrop):
        x    = drop.x
        w    = drop.w
        h    = drop.current_h
        dy   = drop.drip_y
        r    = drop.drip_r
        alpha = drop.alpha

        base_color = QColor(160, 0, 0, alpha)
        tip_color  = QColor(200, 10, 10, min(255, alpha + 30))

        # Основная полоска (прямоугольник с закруглёнными краями)
        painter.setPen(Qt.PenStyle.NoPen)
        grad = QLinearGradient(x, 0, x + w, 0)
        grad.setColorAt(0,   QColor(80,  0, 0, 60))
        grad.setColorAt(0.3, base_color)
        grad.setColorAt(0.7, base_color)
        grad.setColorAt(1,   QColor(80,  0, 0, 60))
        painter.setBrush(grad)
        painter.drawRoundedRect(QRectF(x, 0, w, h), w / 2, 2)

        # Шарик на конце капли
        if drop.dripping:
            painter.setBrush(tip_color)
            painter.drawEllipse(
                QRectF(x + w / 2 - r, dy - r, r * 2, r * 2)
            )
            # Тонкая нитка соединяющая полоску и шарик
            if dy > h:
                painter.setPen(QColor(140, 0, 0, alpha // 2))
                from PyQt6.QtGui import QPen
                pen = QPen(QColor(140, 0, 0, alpha // 2))
                pen.setWidthF(w * 0.4)
                painter.setPen(pen)
                painter.drawLine(
                    int(x + w / 2), int(h),
                    int(x + w / 2), int(dy - r)
                )
