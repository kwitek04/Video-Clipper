import sys
import os
from PyQt6.QtWidgets import (QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                             QPushButton, QListWidget, QLabel, QLineEdit, QFileDialog, QMessageBox, 
                             QListWidgetItem, QTreeView, QCheckBox, QSizePolicy, QStyle)
from PyQt6.QtGui import QImage, QPixmap, QFont, QPainter, QFontMetrics, QDesktopServices
try:
    from PyQt6.QtGui import QFileSystemModel
except ImportError:
    from PyQt6.QtCore import QFileSystemModel
from PyQt6.QtCore import Qt, QTimer, QSize, QUrl

from timeline_widget import TimelineWidget
from video_processor import VideoProcessor

class ElidedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)

    def minimumSizeHint(self):
        return QSize(30, super().minimumSizeHint().height())

    def paintEvent(self, event):
        painter = QPainter(self)
        metrics = QFontMetrics(self.font())
        elided = metrics.elidedText(self.text(), Qt.TextElideMode.ElideRight, self.width())
        painter.drawText(self.rect(), self.alignment() | Qt.AlignmentFlag.AlignVCenter, elided)

class TrashButton(QPushButton):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(28, 28)
        self.setStyleSheet("QPushButton { border: none; background: transparent; } QPushButton:hover { background-color: rgba(255, 68, 68, 0.2); border-radius: 4px; }")
        
        from PyQt6.QtGui import QIcon
        
        current_dir = os.path.dirname(os.path.abspath(__file__))
        svg_path = os.path.join(current_dir, "assets", "trash.svg")
        
        if os.path.exists(svg_path):
            self.setIcon(QIcon(svg_path))
            self.setIconSize(QSize(22, 22))
        else:
            style = QApplication.style()
            if style:
                self.setIcon(style.standardIcon(QStyle.StandardPixmap.SP_TrashIcon))
                self.setIconSize(QSize(20, 20))

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Video Clipper")
        self.resize(1100, 700)
        self.video_processor = None
        
        self.is_playing = False
        self.play_timer = QTimer(self)
        self.play_timer.timeout.connect(self.play_next_frame)
        self.output_directory = ""

        self.init_ui()
        self.apply_dark_theme()

    def init_ui(self):
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        main_layout = QHBoxLayout(central_widget)

        # Left panel for files and output directory
        self.left_panel = QWidget()
        left_layout = QVBoxLayout(self.left_panel)
        self.left_panel.setFixedWidth(300)
        left_layout.setContentsMargins(0, 0, 0, 0)
        
        btn_add_files = QPushButton("Add video files")
        btn_add_files.setMinimumHeight(35)
        btn_add_files.clicked.connect(self.add_files)
        
        self.file_list = QListWidget()
        self.file_list.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.file_list.itemSelectionChanged.connect(self.on_file_selected)

        lbl_output = QLabel("Save location:")
        lbl_output.setStyleSheet("color: #aaa; margin-top: 10px;")
        
        btn_choose_output = QPushButton("Choose directory")
        btn_choose_output.setMinimumHeight(30)
        btn_choose_output.clicked.connect(self.choose_output_directory)
        
        self.output_model = QFileSystemModel()
        self.output_tree = QTreeView()
        self.output_tree.setModel(self.output_model)
        self.output_tree.setColumnHidden(1, True)
        self.output_tree.setColumnHidden(2, True)
        self.output_tree.setColumnHidden(3, True)
        self.output_tree.setHeaderHidden(True)
        self.output_tree.doubleClicked.connect(self.open_output_directory)

        left_layout.addWidget(btn_add_files)
        left_layout.addWidget(self.file_list, stretch=2)
        left_layout.addWidget(lbl_output)
        left_layout.addWidget(btn_choose_output)
        left_layout.addWidget(self.output_tree, stretch=1)

        # Main panel
        right_panel = QWidget()
        right_layout = QVBoxLayout(right_panel)
        right_layout.setContentsMargins(0, 0, 0, 0)

        top_bar = QHBoxLayout()
        top_bar.setContentsMargins(5, 5, 5, 5)
        self.btn_toggle_panel = QPushButton("☰ Menu")
        self.btn_toggle_panel.setFixedSize(80, 32)
        self.btn_toggle_panel.setStyleSheet("QPushButton { font-weight: bold; border: none; background: transparent; text-align: left; } QPushButton:hover { color: #0078D7; }")
        self.btn_toggle_panel.clicked.connect(self.toggle_left_panel)
        top_bar.addWidget(self.btn_toggle_panel)
        top_bar.addStretch()
        right_layout.addLayout(top_bar)

        # Video preview
        self.video_label = QLabel("Select video to start")
        self.video_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.video_label.setStyleSheet("background-color: #000; color: #666;")
        self.video_label.setMinimumSize(640, 360)

        # Playback controls
        playback_layout = QHBoxLayout()
        self.btn_play = QPushButton("▶")
        self.btn_play.setFont(QFont("Arial", 16))
        self.btn_play.setFixedWidth(60)
        self.btn_play.clicked.connect(self.toggle_playback)
        playback_layout.addStretch()
        playback_layout.addWidget(self.btn_play)
        playback_layout.addStretch()

        # Timeline tools
        tools_layout = QHBoxLayout()
        tools_layout.addWidget(QLabel("Fixed duration (s):"))
        self.duration_input = QLineEdit("8.0")
        self.duration_input.setFixedWidth(60)
        btn_apply_duration = QPushButton("Apply")
        btn_apply_duration.clicked.connect(self.apply_locked_duration)
        
        self.time_info_label = QLabel("Selected: 0.0s - 8.0s (Duration: 8.0s)")
        
        btn_export = QPushButton("Export clip")
        btn_export.setMinimumHeight(40)
        btn_export.setStyleSheet("background-color: #0078D7; color: white; font-weight: bold;")
        btn_export.clicked.connect(self.export_clip)

        tools_layout.addWidget(self.duration_input)
        tools_layout.addWidget(btn_apply_duration)
        tools_layout.addStretch()
        tools_layout.addWidget(self.time_info_label)

        # Timeline
        self.timeline = TimelineWidget()
        self.timeline.seek_requested.connect(self.seek_video)
        self.timeline.selection_changed.connect(self.update_time_info)

        right_layout.addWidget(self.video_label, stretch=1)
        right_layout.addLayout(playback_layout)
        right_layout.addLayout(tools_layout)
        right_layout.addWidget(self.timeline)
        right_layout.addWidget(btn_export)

        main_layout.addWidget(self.left_panel)
        main_layout.addWidget(right_panel, stretch=1)

    def toggle_left_panel(self):
        self.left_panel.setVisible(not self.left_panel.isVisible())

    def apply_dark_theme(self):
        dark_stylesheet = """
        QMainWindow { background-color: #1e1e1e; }
        QWidget { color: #ffffff; font-family: 'Segoe UI', Arial; font-size: 14px; }
        QPushButton { background-color: #333333; border: 1px solid #555; border-radius: 4px; padding: 6px; }
        QPushButton:hover { background-color: #444444; }
        QListWidget, QTreeView { background-color: #252526; border: 1px solid #3e3e42; }
        QListWidget::item { padding: 4px; border-bottom: 1px solid #3e3e42; }
        QListWidget::item:selected { background-color: #0078D7; }
        QLineEdit { background-color: #252526; border: 1px solid #3e3e42; padding: 4px; }
        QMessageBox { background-color: #1e1e1e; }
        QMessageBox QLabel { color: #ffffff; }
        QMessageBox QPushButton { background-color: #333333; border: 1px solid #555; border-radius: 4px; padding: 6px; min-width: 60px; }
        QMessageBox QPushButton:hover { background-color: #444444; }
        QMessageBox QDialogButtonBox { qproperty-centerButtons: true; }
        """
        self.setStyleSheet(dark_stylesheet)

    def add_files(self):
        files, _ = QFileDialog.getOpenFileNames(self, "Select video files", "", "Video Files (*.mp4 *.mkv *.avi *.mov)")
        if files:
            for f in files:
                item = QListWidgetItem()
                item.setData(Qt.ItemDataRole.UserRole, f)
                self.file_list.addItem(item)
                
                widget = QWidget()
                widget.setStyleSheet("background: transparent;")
                layout = QHBoxLayout(widget)
                layout.setContentsMargins(5, 4, 5, 4)
                layout.setSpacing(6)
                
                cb = QCheckBox()
                cb.setChecked(False)
                cb.stateChanged.connect(lambda state, i=item: i.setData(Qt.ItemDataRole.UserRole + 1, state))
                item.setData(Qt.ItemDataRole.UserRole + 1, Qt.CheckState.Unchecked.value)
                
                lbl = ElidedLabel(os.path.basename(f))
                lbl.setStyleSheet("color: white;")
                lbl.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Preferred)
                
                btn_delete = TrashButton()
                btn_delete.clicked.connect(lambda checked, f_path=f, list_item=item: self.delete_video_file(f_path, list_item))
                
                layout.addWidget(cb)
                layout.addWidget(lbl)
                layout.addWidget(btn_delete)
                
                item.setSizeHint(QSize(250, widget.sizeHint().height()))
                self.file_list.setItemWidget(item, widget)

    def delete_video_file(self, filepath, list_item):
        msg = QMessageBox(self)
        msg.setWindowTitle("Delete file")
        msg.setText(f"Are you sure you want to delete this file from disk:\n{os.path.basename(filepath)}?")
        btn_yes = msg.addButton("Yes", QMessageBox.ButtonRole.YesRole)
        msg.addButton("No", QMessageBox.ButtonRole.NoRole)
        msg.exec()
        
        if msg.clickedButton() == btn_yes:
            try:
                os.remove(filepath)
                row = self.file_list.row(list_item)
                self.file_list.takeItem(row)
                if self.video_processor and self.video_processor.filepath == filepath:
                    self.video_processor.release()
                    self.video_processor = None
                    self.video_label.setPixmap(QPixmap())
                    self.video_label.setText("Select video to start")
                    self.timeline.set_duration(10.0)
            except Exception as e:
                QMessageBox.warning(self, "Error", f"Cannot delete file:\n{e}")

    def choose_output_directory(self):
        directory = QFileDialog.getExistingDirectory(self, "Select save directory")
        if directory:
            self.output_directory = directory
            self.output_tree.setRootIndex(self.output_model.setRootPath(directory))

    def on_file_selected(self):
        if self.is_playing:
            self.toggle_playback()

        items = self.file_list.selectedItems()
        if not items: return
        item = items[0]

        filepath = item.data(Qt.ItemDataRole.UserRole)
        if self.video_processor:
            self.video_processor.release()

        self.video_processor = VideoProcessor(filepath)
        self.timeline.set_duration(self.video_processor.duration)
        
        if self.video_processor.fps > 0:
            self.play_timer.setInterval(int(1000 / self.video_processor.fps))
        else:
            self.play_timer.setInterval(33)

        self.apply_locked_duration()
        self.seek_video(0.0)

    def apply_locked_duration(self):
        try:
            dur = float(self.duration_input.text())
            self.timeline.set_locked_duration(dur)
        except ValueError:
            pass

    def toggle_playback(self):
        if not self.video_processor: return
        
        self.is_playing = not self.is_playing
        if self.is_playing:
            self.btn_play.setText("⏸")
            self.video_processor.get_frame_at(self.timeline.playhead_t)
            self.play_timer.start()
        else:
            self.btn_play.setText("▶")
            self.play_timer.stop()

    def play_next_frame(self):
        if not self.video_processor: return
        
        frame, current_time = self.video_processor.get_next_frame()
        if frame is not None:
            self.timeline.playhead_t = current_time
            self.timeline.update()
            self.display_frame(frame)
        else:
            self.toggle_playback()

    def seek_video(self, time_sec):
        if not self.video_processor: return
        
        if self.is_playing:
            self.toggle_playback()

        frame = self.video_processor.get_frame_at(time_sec)
        if frame is not None:
            self.display_frame(frame)

    def display_frame(self, frame):
        h, w, ch = frame.shape
        bytes_per_line = ch * w
        qimg = QImage(frame.data, w, h, bytes_per_line, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(qimg)
        scaled_pixmap = pixmap.scaled(self.video_label.size(), Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation)
        self.video_label.setPixmap(scaled_pixmap)

    def update_time_info(self, start_t, end_t):
        self.time_info_label.setText(f"Selected: {start_t:.1f}s - {end_t:.1f}s (Duration: {end_t - start_t:.1f}s)")

    def resizeEvent(self, event):
        super().resizeEvent(event)
        if self.video_processor:
            self.seek_video(self.timeline.playhead_t)

    def export_clip(self):
        if not self.video_processor:
            QMessageBox.warning(self, "Error", "Select a video file first!")
            return
            
        if not self.output_directory:
            QMessageBox.warning(self, "Error", "Before exporting, choose the save directory!")
            return

        items = self.file_list.selectedItems()
        if not items: return
        item = items[0]
        
        original_path = item.data(Qt.ItemDataRole.UserRole)
        base_name = os.path.basename(original_path)
        name, ext = os.path.splitext(base_name)
        
        start_t = self.timeline.start_t
        duration = self.timeline.end_t - self.timeline.start_t
        duration_str = f"{duration:.1f}"
        
        target_dir = os.path.join(self.output_directory, duration_str)
        if not os.path.exists(target_dir):
            os.makedirs(target_dir)

        out_name = f"{duration_str}s_{name}_clip_{start_t:.1f}s-{self.timeline.end_t:.1f}s{ext}"
        out_path = os.path.join(target_dir, out_name)

        success = self.video_processor.export_clip(start_t, duration, out_path)
        if success:
            QMessageBox.information(self, "Success", f"Saved file:\n{out_name}\nin directory: {duration_str}")
            widget = self.file_list.itemWidget(item)
            if widget:
                cb = widget.findChild(QCheckBox)
                if cb:
                    cb.setChecked(True)
        else:
            QMessageBox.critical(self, "Export Error", "Export failed.")

    def open_output_directory(self, index):
        path = self.output_model.filePath(index)
        if os.path.exists(path):
            QDesktopServices.openUrl(QUrl.fromLocalFile(path))

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    sys.exit(app.exec())
