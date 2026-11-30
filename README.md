# Ishara: Real-Time Sign Language Translator and Virtual Camera

## Overview and Problem Statement

Everyday communication between sign-language users and people who do not know sign language remains a significant barrier in classrooms, clinics, workplaces, and remote video meetings. When an interpreter is unavailable, simple conversations require written notes or external tools that break the natural flow of interaction. **Ishara** addresses this gap by combining computer vision, real-time speech transcription, user accounts, and virtual camera streaming in a single accessible platform. A sign-language user can perform gestures in front of a standard webcam to produce live on-screen text and video-call captions, while a hearing speaker can use the browser speech-to-text mode to reply in readable text on the same screen.

## Original Foundation and Attribution

Ishara is adapted and maintained by our team, based on the original open-source project *Real-Time Communication System Powered by AI for Specially Abled* by **Deva0813**, available on GitHub at [https://github.com/Deva0813/Real-time-Sign-Language-Translator-Virtual-Camera](https://github.com/Deva0813/Real-time-Sign-Language-Translator-Virtual-Camera). The original repository (Team ID `PNT2022TMID22290`, authored by Devanand M, Dhinesh M, Komesh S, and Veluru Balaji under the GNU GPL v3.0 `LICENSE`) contributed the core idea of pairing MediaPipe Holistic landmark extraction with YOLOv5 gesture weights, a Flask web prototype, and a `pyvirtualcam` virtual camera script.

## What Our Team Changed and Why

While the original codebase demonstrated the core recognition idea, it was tied to the original authors' personal profiles, legacy presentation assets, unconfigured external MongoDB/SMTP placeholders, fixed-width CSS layouts that left large empty margins on modern screens, and older dependency pins incompatible with current Python environments. Our team rebuilt the application into **Ishara** so it functions as a cohesive, maintainable product owned by our team.

We removed all original team photos, personal links, third-party scripts, legacy training clutter, and stock illustrations, replacing them with custom-crafted Ishara SVG graphics and clean placeholders (`assets/university-bg.jpg`, `assets/team/<firstname>.jpg`, and `team.json`) for our own media. We restructured the entire codebase out of `Project (Programs)/` into a unified `ishara/` package with consistent module names (`gesture_detector.py`, `virtual_camera.py`, `gesture_config.py`, `services/auth_db.py`, `services/mailer.py`), clean URL routes, and unified CSS tokens (`static/ishara.css`). We also redesigned the interface to use full-screen proportions comfortably at `1366x768`, `1920x1080`, and mobile widths, and introduced mandatory account authentication so every user's profile and translation history remain private and isolated.

## System Architecture

At a high level, Ishara separates frame capture and landmark extraction, gesture inference, user account persistence, web delivery, and virtual camera output into clear layers:

```text
[Webcam (OpenCV)]
       |
       v
[MediaPipe Holistic] ---> Draws hand & pose landmarks onto a black canvas
       |
       +---> [Web Model: weights/sign_web/best.pt (YOLOv5)] ---> [Flask Server (app.py)]
       |                                                                |
       |                                                                +---> Live MJPEG (/camera-feed) & Text (/current-gesture)
       |                                                                +---> Browser Speech-to-Text (/speech-to-text)
       |                                                                +---> SQLite + bcrypt Auth (services/auth_db.py -> ishara.db)
       |
       +---> [Virtual Cam Model: weights/sign_vcam/best.pt (YOLOv5)] ---> [virtual_camera.py (pyvirtualcam)] ---> [OBS Virtual Camera]
```

Live video enters through OpenCV (`cv2.VideoCapture`). Instead of feeding raw room backgrounds directly into the detector, MediaPipe Holistic extracts left-hand, right-hand, and upper-body pose landmarks and renders them onto a plain black canvas. The YOLOv5 model then classifies the landmark geometry into supported sign phrases. In the web interface (`app.py`), Flask gates all translator and profile endpoints behind session-based authentication backed by a local SQLite database (`ishara.db`) with `bcrypt` password hashing, and seeds the administrator account (`Alfy`) from `.env` on startup. Each user's profile details and saved sign or voice transcripts are stored separately under their user ID. For video calls, `virtual_camera.py` runs the virtual-camera weight set and overlays the recognized caption bar onto `1280x720` frames pushed through `pyvirtualcam` to OBS Virtual Camera.

## Development Path and Engineering Decisions

We approached the transformation step by step. First, we mapped the original repository's entry points, model weights, and dependencies, establishing a clean Python 3.10 virtual environment compatible with MediaPipe, PyTorch, and YOLOv5 Hub loading, and adding defensive checks for camera initialization and bounding-box bounds. Next, we stripped all legacy team content and third-party illustrations, built original vector visuals for Ishara, and introduced a single CSS theming file with a neutral fallback color ready for our university background image. We then replaced the non-functional external MongoDB/SMTP auth flow with a self-contained SQLite and `bcrypt` authentication layer driven by `.env` configuration so sign-up, login, logout, admin seeding, and per-user data separation work reliably out of the box. Finally, we restructured every folder, Python module, Flask route, and template under the Ishara naming scheme and verified the live login flow, database isolation, webcam streaming, and virtual-camera frame pipeline end to end.

## Current Limitations and Next Steps

Ishara currently supports a fixed set of pre-trained English sign phrases (17 classes in the web detector and 23 in the virtual camera detector) rather than continuous sentence-level sign grammar, and we have not conducted formal benchmark evaluations of accuracy or latency in this environment. Browser speech-to-text relies on the Web Speech API, which requires a Chromium-based browser with microphone permission. On Windows, streaming to external video-conferencing apps via `virtual_camera.py` requires OBS Studio to be installed with administrator privileges so the `OBS Virtual Camera` DirectShow device is registered. Next steps include uploading our university background and team photos, expanding the sign vocabulary with region-specific signs, and smoothing temporal predictions across consecutive video frames.

## Our Team

Ishara is developed and maintained by Mohamed Elalfy, Akram Ata, Mai Ahmed, Shahd Kharboush, Tasneem Tharwat, Yasmin Ashraf, and Rania Hassan.

## Run

Copy `.env.example` to `.env`, set `ADMIN_EMAIL` and `ADMIN_PASSWORD`, then launch the web app or virtual camera from `ishara/`:

```powershell
cd ishara
.\.venv\Scripts\python.exe app.py
.\.venv\Scripts\python.exe virtual_camera.py
```
