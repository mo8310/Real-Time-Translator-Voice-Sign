# Real-Time Sign Language Translator & Virtual Camera (Cactus Team Edition)

An AI-powered communication assistant that recognizes sign language gestures from a live webcam feed (MediaPipe Holistic + YOLOv5) and provides both a web interface (sign-to-text & browser speech-to-text) and an OBS-backed virtual camera feed (`SignCam.py`) for video conferencing apps.

> **Attribution:** Based on the original open-source project **Real-Time Communication System Powered by AI for Specially Abled** by **Deva0813** — [github.com/Deva0813/Real-time-Sign-Language-Translator-Virtual-Camera](https://github.com/Deva0813/Real-time-Sign-Language-Translator-Virtual-Camera).

---

## Our Team (Cactus Team)

- **Mohamed Elalfy**
- **Akram El-Naqer**
- **Mai**
- **Shahd Kharboush**
- **Tasneem**
- **Yasmin Ashraf**

---

## Original Project Authors & License

This repository preserves the original [LICENSE](LICENSE) (GNU GPL v3.0) and credits the original authors (**Team ID: `PNT2022TMID22290`**):

- **Devanand M** — Team Leader
- **Dhinesh M** — Team Member
- **Komesh S** — Team Member
- **Veluru Balaji** — Team Member

Original Demo Video: [YouTube Demo](https://www.youtube.com/watch?v=O6DDeSUXrNs)

---

## How the Project Works

1. **Camera Input (`OpenCV`)**: Captures live frames from the local webcam (`cv2.VideoCapture(0, cv2.CAP_DSHOW)`).
2. **Landmark Extraction (`MediaPipe Holistic`)**: Detects pose, left-hand, and right-hand landmarks and renders them onto a black canvas so gesture recognition focuses on skeletal motion rather than background clutter.
3. **Gesture Classification (`YOLOv5` / PyTorch)**:
   - The web translator (`Project (Programs)/body.py` -> `signLang/weights/best.pt`) recognizes 17 sign classes (`Hello`, `Thank you`, `I love you`, `Yes`, `Please`, `Sorry`, `Bye`, `No`, `How are you`, `I am fine`, `Help`, `Bathroom`, `What`, `Stop`, `Friend`, `Which`, `Who`).
   - The virtual camera (`Project (Programs)/SignCam.py` -> `modelS/weights/best.pt`) recognizes 23 sign classes (adding `I`, `You`, `Eat`, `Again`, `More`, `How`, `You're Welcome`).
4. **Web UI (`Project (Programs)/app.py`, Flask)**:
   - `/home`: Overview, architecture, and Cactus Team section.
   - `/choice`: Choose between **Sign-to-Text** (`/translate`) and **Voice-to-Text** (`/audio`).
   - `/translate`: Streams `/video` (MJPEG) and polls `/label` for live recognized sign text.
   - `/audio`: Uses the browser Web Speech API (`SpeechRecognition` / `webkitSpeechRecognition`) to transcribe spoken audio to text.
   - `/about`: Cactus Team and Original Project Credits.
   - `/`, `/signup`, `/profile`: Account routes backed by `backend/mongo.py` and `backend/fpwd.py` (optional; guest access to `/home` works without database credentials).
5. **Virtual Camera (`Project (Programs)/SignCam.py`)**: Uses `pyvirtualcam` + **OBS Virtual Camera** to output a `1280x720 @ 30fps` video stream with recognized sign captions overlaid at the bottom of the frame.

---

## Background Image Configuration

Place your university background image at:

```text
assets/university-bg.jpg
```

The CSS rule in `Project (Programs)/static/theme.css` (`--page-bg-image: url("/assets/university-bg.jpg");`) loads this file via the `/assets/<filename>` route in `app.py` and falls back to a neutral `#eef2f5` color when the file is absent.

---

## Setup & Running Locally (Windows)

### 1. Prerequisites
- Python 3.10 (virtual environment located at `Project (Programs)/.venv`)
- **OBS Studio** installed (for the OBS Virtual Camera backend used by `pyvirtualcam`)
- A working webcam

### 2. Run the Web Application
```powershell
cd "Project (Programs)"
.\.venv\Scripts\python.exe app.py
```
Then open **http://127.0.0.1:5000/home** (or `http://127.0.0.1:5000/` for the login screen).

### 3. Run the Virtual Camera
Close any browser tab currently streaming `/translate` first so the webcam is free, then run:
```powershell
cd "Project (Programs)"
.\.venv\Scripts\python.exe SignCam.py
```
In Zoom, Google Meet, or Microsoft Teams, open **Video Settings -> Camera** and select **OBS Virtual Camera**.
