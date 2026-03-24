# Video Clipper

Video Clipper is a fast, Python-based desktop application built with PyQt6 and OpenCV. It is designed to streamline the process of cutting and exporting short video clips from longer source videos. This tool helps you cut fixed-duration clips from longer source videos and automatically save them to specified directories named after the clip length. This is especially useful if you have video templates with fixed duration segments and you just want to swap one clip to another. Video Clipper is a great tool to fasten the process of creating short-form videos for platforms like YouTube Shorts, TikTok, Instagram Reels.

## Features
- **Intuitive Interface:** A dark-themed PyQt6 UI featuring a custom interactive timeline and a dedicated file management sidebar.
- **Precision Timeline:** Timeline widget that allows you to move through the video and snap the clipping window to the playhead.
- **Fixed Duration Clipping:** Easily set a fixed duration for your clips (e.g., 8.0s) and drag the clipping window across the timeline.
- **Workspace Management:** Left panel made for source file tracking, option to remove processed sources from your disk, and double-click integration to open output directories directly in your native file explorer.
- **Fast Export:** Tool uses `ffmpeg` for lossless video clipping without the need for re-encoding.

## Screenshot
![ShortsClipper Interface](assets/screenshot.png)

## Requirements
- Python 3.8+
- `ffmpeg` installed and available in your system's PATH environment variable.

## Installation

### 1. Clone the repository
```bash
git clone https://github.com/kwitek04/Video-Clipper.git
cd Video-Clipper
```

### 2. Install `ffmpeg`
The application relies on `ffmpeg` for fast video processing. Choose your operating system:

- **Windows:** Open PowerShell
  ```bash
  winget install ffmpeg
  ```

- **macOS:**
  ```bash
  brew install ffmpeg
  ```

- **Linux:**
  ```bash
  sudo apt update && sudo apt install ffmpeg
  ```

### 3. Install Python dependencies
Clone this repository, then install the required Python packages (OpenCV and PyQt6):
```bash
pip install opencv-python PyQt6
```

### 4. Run the Application
```bash
python main.py
```

## Usage
1. Click **Add video files** on the left to load your source media.
2. Click **Choose directory** to set the workspace where your clipped videos will be saved.
3. Select a video from the to open its preview.
4. Set your desired **Fixed duration** and adjust the clipping window on the timeline.
5. Click **Export clip** to instantly save the segment.
6. Double-click the output folder in the tree view to open it.
7. Click the trash icon next to a source file to delete it from your disk.

## Credits
- [OpenCV](https://opencv.org/) - Computer vision and rapid frame extraction
- [FFmpeg](https://ffmpeg.org/) - High-speed, lossless video processing
- [PyQt6](https://riverbankcomputing.com/software/pyqt/) - GUI framework