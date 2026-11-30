import os
import cv2
import mediapipe as mp
import numpy as np
import torch

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEIGHTS_PATH = os.path.join(BASE_DIR, "signLang", "weights", "best.pt")

# Create MediaPipe instance
mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_holistic = mp.solutions.holistic

# Initialize MediaPipe Holistic
holistic = mp_holistic.Holistic(
    min_detection_confidence=0.3,
    min_tracking_confidence=0.3,
)

# Initialize webcam
cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)

# Load YOLOv5 model (avoid force_reload network dependency if already cached)
hub_cache_dir = os.path.join(torch.hub.get_dir(), "ultralytics_yolov5_master")
use_force_reload = not os.path.isdir(hub_cache_dir)
model = torch.hub.load(
    "ultralytics/yolov5",
    "custom",
    path=WEIGHTS_PATH,
    force_reload=use_force_reload,
    trust_repo=True,
)


def draw_landmarks(image, results):
    mp_drawing.draw_landmarks(
        image,
        results.left_hand_landmarks,
        mp_holistic.HAND_CONNECTIONS,
        mp_drawing_styles.get_default_hand_landmarks_style(),
    )
    mp_drawing.draw_landmarks(
        image,
        results.right_hand_landmarks,
        mp_holistic.HAND_CONNECTIONS,
        mp_drawing_styles.get_default_hand_landmarks_style(),
    )
    mp_drawing.draw_landmarks(
        image,
        results.pose_landmarks,
        mp_holistic.POSE_CONNECTIONS,
        mp_drawing_styles.get_default_pose_landmarks_style(),
    )
    return image


letter = ""
offset = 1


def collectData():
    ret, frame = cap.read()
    global letter

    if not ret or frame is None:
        placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(
            placeholder,
            "Waiting for webcam...",
            (150, 240),
            cv2.FONT_HERSHEY_SIMPLEX,
            1.0,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        return placeholder, placeholder, placeholder, placeholder, letter

    original = frame.copy()
    crop_bg = np.zeros(frame.shape, dtype=np.uint8)
    black = np.zeros(frame.shape, dtype=np.uint8)

    image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    image.flags.writeable = False
    results = holistic.process(image)
    image.flags.writeable = True
    image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

    draw_landmarks(image, results)
    draw_landmarks(black, results)

    yolo_results = model(black)
    pred_img = np.squeeze(yolo_results.render())
    h, w = pred_img.shape[:2]

    for result in yolo_results.pandas().xyxy[0].iterrows():
        if result[1]["confidence"] > 0.8:
            x1 = max(0, int(result[1]["xmin"]) - offset)
            y1 = max(0, int(result[1]["ymin"]) - offset)
            x2 = min(w, int(result[1]["xmax"]) + offset)
            y2 = min(h, int(result[1]["ymax"]) + offset)

            crop_img = pred_img[y1:y2, x1:x2]
            crop_bg[y1:y2, x1:x2] = crop_img

            name = result[1]["name"]
            return image, pred_img, original, crop_bg, name

    return image, pred_img, original, crop_bg, letter
