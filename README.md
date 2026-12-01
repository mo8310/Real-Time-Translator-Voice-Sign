# Real-Time Translator (Voice & Sign)

## Overview and Problem Statement

Everyday communication between sign-language users and people who do not know sign language remains a significant barrier in classrooms, clinics, workplaces, and remote video meetings. When an interpreter is unavailable, simple conversations require written notes or external tools that interrupt the natural flow of interaction. **Real-Time Translator (Voice & Sign)** addresses this gap by combining computer vision, real-time speech transcription, user accounts, and virtual camera streaming in a single accessible platform. A sign-language user can perform gestures in front of a standard webcam to produce live on-screen text and video-call captions, while a hearing speaker can use the browser speech-to-text mode to reply in readable text on the same screen.

## How It Works 

Real-Time Translator (Voice & Sign) separates frame capture and landmark extraction, gesture inference, user account persistence, web delivery, and virtual camera output into distinct layers inside the `ishara/` package:

![Recognition Pipeline](ishara/static/graphics/pipeline.jpg)

*End-to-end recognition pipeline connecting dataset preprocessing, neural network training and evaluation, Flask UI interaction, and live gesture prediction.*

Live video enters through OpenCV (`cv2.VideoCapture`). Instead of feeding cluttered room backgrounds directly into the gesture detector, MediaPipe Holistic extracts left-hand, right-hand, and upper-body pose landmarks and renders them onto a plain black canvas. The YOLOv5 model then classifies the landmark geometry into supported sign phrases. In the web interface (`app.py`), Flask protects all translator and profile endpoints behind session-based authentication backed by a local SQLite database (`ishara.db`) with `bcrypt` password hashing, and seeds the administrator account (`Alfy`) from `.env` on startup. Each user's profile details and saved sign or voice transcripts are stored separately under their user ID. For video calls, `virtual_camera.py` runs the virtual-camera weight set and overlays the recognized caption bar onto `1280x720` frames pushed through `pyvirtualcam` to OBS Virtual Camera.

## Screenshots

![Login Page](assets/screenshots/login.png)

*The sign-in page, requiring user authentication before accessing the translator or saved history.*


<img width="1356" height="676" alt="Screenshot 2026-11-30 234931" src="https://github.com/user-attachments/assets/52c9fdd1-b7cd-4c61-ab04-f67d109f1b32" />
<img width="1338" height="607" alt="Screenshot 2026-11-30 235005" src="https://github.com/user-attachments/assets/9114078f-149a-4416-b835-ea17bd52ecde" />

*The live translation workspace showing the webcam feed with MediaPipe landmark overlays alongside the predicted gesture output and recent user history.*

![About and Team Page](assets/screenshots/team.png)

*The About and Our Team page presenting the project overview and all seven team members loaded dynamically from `team.json`.*

![Admin Profile View](assets/screenshots/admin.png)

*The administrator account profile view for `Alfy`, displaying isolated profile details and per-user saved translation history.*


## Design and Engineering Decisions

We structured **Real-Time Translator (Voice & Sign)** as a self-contained platform designed for clarity, responsiveness, and account privacy. The interface is built around a unified stylesheet (`ishara/static/ishara.css`) that scales comfortably across `1366x768` laptop displays, `1920x1080` monitors, and mobile screens, with custom SVG graphics and a single configurable path for the university background image (`assets/university-bg.jpg`) and team member portraits (`assets/team/<firstname>.jpg`). All account passwords are hashed with `bcrypt`, administrator credentials are loaded exclusively from `.env` rather than source code, and every user's translations are isolated in SQLite by user ID. On the vision side, we added camera warm-up guards, frame resizing to `1280x720` for virtual camera compatibility, and bounding-box clamping so live streaming stays resilient across different webcams.

## Current Limitations and Next Steps

Real-Time Translator (Voice & Sign) currently supports a fixed set of pre-trained English sign phrases (17 classes in the web detector and 23 in the virtual camera detector) rather than continuous sentence-level sign grammar, and formal benchmark evaluations of recognition accuracy or latency have not yet been conducted in this environment. Browser speech-to-text relies on the Web Speech API, which requires a Chromium-based browser with microphone permission. On Windows, streaming to external video-conferencing apps via `virtual_camera.py` requires OBS Studio to be installed with administrator privileges so the `OBS Virtual Camera` DirectShow device is registered. Next steps include uploading our university background and team portraits, expanding the sign vocabulary with region-specific signs, and smoothing temporal predictions across consecutive video frames.

## Our Team

Real-Time Translator (Voice & Sign) is developed by Mohamed Elalfy, Akram Ata, Mai Ahmed, Shahd Kharboush, Tasneem Tharwat, Yasmin Ashraf, and Rania Hassan.

## Run

Copy `.env.example` to `.env`, set `ADMIN_EMAIL` and `ADMIN_PASSWORD`, then launch the web app or virtual camera from `ishara/`:

```powershell
cd ishara
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe virtual_camera.py
```
