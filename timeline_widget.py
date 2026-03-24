from PyQt6.QtWidgets import QWidget
from PyQt6.QtGui import QPainter, QColor, QPen
from PyQt6.QtCore import pyqtSignal, QRectF, Qt, QPointF

class TimelineWidget(QWidget):
    selection_changed = pyqtSignal(float, float) 
    seek_requested = pyqtSignal(float) 

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumHeight(60)
        self.video_duration = 10.0
        self.start_t = 0.0
        self.end_t = 8.0
        self.playhead_t = 0.0

        self.handle_width = 15
        self.drag_mode = None 
        self.drag_offset = 0.0 

        self.setMouseTracking(True)

    def set_duration(self, duration):
        self.video_duration = max(0.1, duration)
        if self.end_t > self.video_duration:
            self.end_t = self.video_duration
        self.playhead_t = 0.0
        self.update()

    def set_locked_duration(self, duration_sec):
        old_start = self.start_t
        self.end_t = min(old_start + duration_sec, self.video_duration)
        self.start_t = max(0.0, self.end_t - duration_sec)
        self.update()
        self.selection_changed.emit(self.start_t, self.end_t)

    def time_to_x(self, t):
        if self.video_duration == 0:
            return 0
        return (t / self.video_duration) * self.width()

    def x_to_time(self, x):
        if self.width() == 0:
            return 0
        return max(0.0, min((x / self.width()) * self.video_duration, self.video_duration))

    def get_rects(self):
        x_start = self.time_to_x(self.start_t)
        x_end = self.time_to_x(self.end_t)
        y_offset = 15
        height = max(0, self.height() - y_offset)

        left_rect = QRectF(x_start, y_offset, self.handle_width, height)
        right_rect = QRectF(x_end - self.handle_width, y_offset, self.handle_width, height)
        center_rect = QRectF(x_start + self.handle_width, y_offset, max(0, x_end - x_start - 2*self.handle_width), height)

        return left_rect, right_rect, center_rect, x_start, x_end

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        painter.fillRect(self.rect(), QColor(25, 25, 25))

        left_rect, right_rect, center_rect, x_s, x_e = self.get_rects()
        y_offset = 15
        height = max(0, self.height() - y_offset)

        painter.fillRect(QRectF(x_s, y_offset, x_e - x_s, height), QColor(0, 150, 255, 60))

        painter.fillRect(left_rect, QColor(0, 120, 215))
        painter.fillRect(right_rect, QColor(0, 120, 215))
        
        painter.setPen(QPen(QColor(255, 255, 255), 2))
        painter.drawLine(int(left_rect.center().x()), int(y_offset + height/4), int(left_rect.center().x()), int(self.height() - height/4))
        painter.drawLine(int(right_rect.center().x()), int(y_offset + height/4), int(right_rect.center().x()), int(self.height() - height/4))

        pen = QPen(QColor(0, 120, 215))
        pen.setWidth(2)
        painter.setPen(pen)
        painter.drawRect(QRectF(x_s, y_offset, x_e - x_s, height))

        p_x = self.time_to_x(self.playhead_t)
        painter.setPen(QPen(QColor(255, 50, 50), 2))
        painter.drawLine(int(p_x), 0, int(p_x), self.height())
        
        painter.setBrush(QColor(255, 50, 50))
        painter.drawPolygon([QPointF(int(p_x)-8, 0), QPointF(int(p_x)+8, 0), QPointF(int(p_x), 15)])

    def mousePressEvent(self, event):
        left_r, right_r, center_r, _, _ = self.get_rects()
        pos = event.position()
        if left_r.contains(pos):
            self.drag_mode = 'left'
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif right_r.contains(pos):
            self.drag_mode = 'right'
            self.setCursor(Qt.CursorShape.SizeHorCursor)
        elif center_r.contains(pos):
            self.drag_mode = 'center'
            self.setCursor(Qt.CursorShape.ClosedHandCursor)
            self.drag_offset = self.x_to_time(pos.x()) - self.start_t
        else:
            self.drag_mode = 'playhead'
            self.playhead_t = self.x_to_time(pos.x())
            self.update()
            self.seek_requested.emit(self.playhead_t)

    def mouseMoveEvent(self, event):
        if not self.drag_mode:
            left_r, right_r, center_r, _, _ = self.get_rects()
            pos = event.position()
            if left_r.contains(pos) or right_r.contains(pos):
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            elif center_r.contains(pos):
                self.setCursor(Qt.CursorShape.OpenHandCursor)
            else:
                self.setCursor(Qt.CursorShape.ArrowCursor)
            return

        t = self.x_to_time(event.position().x())
        snap_thresh = (self.video_duration / max(1, self.width())) * 12 

        if self.drag_mode == 'left':
            if abs(t - self.playhead_t) < snap_thresh:
                t = self.playhead_t
            self.start_t = min(t, self.end_t - 0.1)
        elif self.drag_mode == 'right':
            if abs(t - self.playhead_t) < snap_thresh:
                t = self.playhead_t
            self.end_t = max(t, self.start_t + 0.1)
        elif self.drag_mode == 'center':
            dur = self.end_t - self.start_t
            new_start = t - self.drag_offset
            
            if abs(new_start - self.playhead_t) < snap_thresh:
                new_start = self.playhead_t
            elif abs((new_start + dur) - self.playhead_t) < snap_thresh:
                new_start = self.playhead_t - dur
                
            new_start = max(0.0, min(new_start, self.video_duration - dur))
            self.start_t = new_start
            self.end_t = new_start + dur
        elif self.drag_mode == 'playhead':
            self.playhead_t = t
            self.seek_requested.emit(self.playhead_t)

        self.update()

    def mouseReleaseEvent(self, event):
        if self.drag_mode in ['left', 'right', 'center']:
            self.selection_changed.emit(self.start_t, self.end_t)
        self.drag_mode = None
        self.setCursor(Qt.CursorShape.ArrowCursor)
