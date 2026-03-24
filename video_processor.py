import cv2
import subprocess

class VideoProcessor:
    def __init__(self, filepath):
        self.filepath = filepath
        self.cap = cv2.VideoCapture(filepath)
        self.fps = self.cap.get(cv2.CAP_PROP_FPS)
        self.frame_count = int(self.cap.get(cv2.CAP_PROP_FRAME_COUNT))
        if self.fps > 0:
            self.duration = self.frame_count / self.fps
        else:
            self.duration = 0.0

    def get_frame_at(self, time_sec):
        if not self.cap.isOpened() or self.duration <= 0:
            return None

        time_sec = max(0.0, min(time_sec, self.duration))
        self.cap.set(cv2.CAP_PROP_POS_MSEC, time_sec * 1000.0)
        ret, frame = self.cap.read()
        
        if ret:
            return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        return None

    def get_next_frame(self):
        if not self.cap.isOpened() or self.duration <= 0:
            return None, 0.0
        
        current_time = self.cap.get(cv2.CAP_PROP_POS_MSEC) / 1000.0
        ret, frame = self.cap.read()
        
        if ret:
            return cv2.cvtColor(frame, cv2.COLOR_BGR2RGB), current_time
        return None, current_time

    def release(self):
        if self.cap:
            self.cap.release()

    def export_clip(self, start_time, duration, output_path):
        """
        Instantly exports a trimmed video fragment using the ffmpeg command.
        Uses the -c copy flag to avoid re-encoding the video.
        """
        cmd = [
            "ffmpeg", "-y",  
            "-ss", str(start_time),  
            "-i", self.filepath,
            "-t", str(duration),
            "-c", "copy",
            output_path
        ]
        
        try:
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            return True
        except subprocess.CalledProcessError as e:
            print(f"ffmpeg error: {e}")
            return False
