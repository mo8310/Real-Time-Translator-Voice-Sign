# Ishara — Real-Time Sign Language Translator & Virtual Camera

**Ishara** is an AI-powered sign language communication platform built with MediaPipe Holistic, YOLOv5, Flask, and OBS Virtual Camera (`SignCam.py`). Users sign up and log in with `bcrypt`-hashed credentials, translate sign gestures from a live webcam into text, transcribe speech in the browser, save their own translation history, or stream captioned video into video conferencing apps.

> **Credit:** Ishara is adapted and maintained by our team, based on the original project by **Deva0813** — [github.com/Deva0813/Real-time-Sign-Language-Translator-Virtual-Camera](https://github.com/Deva0813/Real-time-Sign-Language-Translator-Virtual-Camera).

---

## Our Team (Cactus)

- **Mohamed Elalfy** — Model & AI Lead
- **Akram El-Naqer** — Backend & Virtual Camera
- **Mai** — UI/UX Design & Frontend
- **Shahd Kharboush** — Dataset & Model Training
- **Tasneem** — Hardware & Camera Integration
- **Yasmin Ashraf** — Documentation & QA Testing

Team metadata is stored in [team.json](team.json) with photo slots at `assets/team/<firstname>.jpg`.

---

## Original Project Authors & License

This repository preserves the original [LICENSE](LICENSE) (GNU GPL v3.0) and credits the original authors (**Team ID: `PNT2022TMID22290`**):

- **Devanand M** — Team Leader
- **Dhinesh M** — Team Member
- **Komesh S** — Team Member
- **Veluru Balaji** — Team Member

Original Demo Video: [YouTube Demo](https://www.youtube.com/watch?v=O6DDeSUXrNs)

---

## How Ishara Works

1. **Camera Input (`OpenCV`)**: Captures live webcam frames (`cv2.VideoCapture(0, cv2.CAP_DSHOW)`).
2. **Landmark Extraction (`MediaPipe Holistic`)**: Extracts pose, left-hand, and right-hand landmarks onto a clean black canvas before classification.
3. **Gesture Model (`YOLOv5` / PyTorch)**:
   - Web translator ([Project (Programs)/body.py](Project%20(Programs)/body.py) → `signLang/weights/best.pt`): 17 sign classes.
   - Virtual camera ([Project (Programs)/SignCam.py](Project%20(Programs)/SignCam.py) → `modelS/weights/best.pt`): 23 sign classes.
4. **Accounts & Database ([Project (Programs)/backend/db.py](Project%20(Programs)/backend/db.py))**:
   - Local SQLite database (`Project (Programs)/ishara.db`) storing users, `bcrypt`-hashed passwords, profiles, and per-user translation logs.
   - On first startup, reads `ADMIN_EMAIL` and `ADMIN_PASSWORD` from `.env` to create the `Alfy` admin account if not already present.
5. **Web UI ([Project (Programs)/app.py](Project%20(Programs)/app.py), Flask)**:
   - `/login` & `/signup` & `/logout`: Required authentication before accessing the translator.
   - `/home`: Overview, workflow, and team section.
   - `/choice`, `/translate`, `/audio`: Live sign translation (`/video`, `/label`) and browser speech-to-text, with per-user saved translation history (`/history`).
   - `/about`: Team cards loaded dynamically from `team.json` plus the original project credit.
   - `/profile`: Per-user profile editing, password change, and personal translation log.
6. **Virtual Camera ([Project (Programs)/SignCam.py](Project%20(Programs)/SignCam.py))**: Streams `1280x720 @ 30fps` video with recognized gesture captions via `pyvirtualcam` and OBS Virtual Camera.

---

## Setup & Configuration

### 1. Environment Variables (`.env`)
Copy `.env.example` to `.env` and fill in your credentials (never commit `.env`):
```env
FLASK_SECRET_KEY=your-random-secret
ADMIN_EMAIL=your-admin-email
ADMIN_PASSWORD=your-admin-password
TEST_USER_NAME=
TEST_USER_EMAIL=
TEST_USER_PASSWORD=
```

### 2. Custom University Background & Team Photos
- University background image: `assets/university-bg.jpg` (referenced in `Project (Programs)/static/theme.css` with neutral fallback `#eef2f5`).
- Team member photos: `assets/team/<firstname>.jpg` (`mohamed.jpg`, `akram.jpg`, `mai.jpg`, `shahd.jpg`, `tasneem.jpg`, `yasmin.jpg`), configured in `team.json`.

### 3. Run the Web Application
```powershell
cd "Project (Programs)"
.\.venv\Scripts\python.exe app.py
```
Open **http://127.0.0.1:5000/** to sign up or log in.

### 4. Run the Virtual Camera
Close any browser tab streaming `/translate`, then run:
```powershell
cd "Project (Programs)"
.\.venv\Scripts\python.exe SignCam.py
```
In Zoom, Google Meet, or Microsoft Teams, open **Settings → Video → Camera** and choose **OBS Virtual Camera**.
