import os
import cv2
import mediapipe as mp
import numpy as np
import torch

ISHARA_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_WEIGHTS_PATH = os.path.join(ISHARA_DIR, "weights", "sign_web", "best.pt")

mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_holistic = mp.solutions.holistic

holistic = mp_holistic.Holistic(
    min_detection_confidence=0.3,
    min_tracking_confidence=0.3,
)

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)

hub_cache_dir = os.path.join(torch.hub.get_dir(), "ultralytics_yolov5_master")
use_force_reload = not os.path.isdir(hub_cache_dir)
gesture_model = torch.hub.load(
    "ultralytics/yolov5",
    "custom",
    path=WEB_WEIGHTS_PATH,
    force_reload=use_force_reload,
    trust_repo=True,
)


def render_landmarks(image, results):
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


last_gesture = ""
BBOX_OFFSET = 1


def process_frame():
    ret, frame = camera.read()
    global last_gesture

    if not ret or frame is None:
        placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
        cv2.putText(
            placeholder,
            "Ishara: Waiting for webcam...",
            (110, 240),
            cv2.FONT_HERSHEY_SIMPLEX,
            0.95,
            (255, 255, 255),
            2,
            cv2.LINE_AA,
        )
        return placeholder, placeholder, placeholder, placeholder, last_gesture

    original = frame.copy()
    crop_bg = np.zeros(frame.shape, dtype=np.uint8)
    skeleton_canvas = np.zeros(frame.shape, dtype=np.uint8)

    rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    rgb_image.flags.writeable = False
    mp_results = holistic.process(rgb_image)
    rgb_image.flags.writeable = True
    annotated = cv2.cvtColor(rgb_image, cv2.COLOR_RGB2BGR)

    render_landmarks(annotated, mp_results)
    render_landmarks(skeleton_canvas, mp_results)

    yolo_results = gesture_model(skeleton_canvas)
    rendered_pred = np.squeeze(yolo_results.render())
    height, width = rendered_pred.shape[:2]

    for row in yolo_results.pandas().xyxy[0].iterrows():
        if row[1]["confidence"] > 0.8:
            x1 = max(0, int(row[1]["xmin"]) - BBOX_OFFSET)
            y1 = max(0, int(row[1]["ymin"]) - BBOX_OFFSET)
            x2 = min(width, int(row[1]["xmax"]) + BBOX_OFFSET)
            y2 = min(height, int(row[1]["ymax"]) + BBOX_OFFSET)

            crop_img = rendered_pred[y1:y2, x1:x2]
            crop_bg[y1:y2, x1:x2] = crop_img

            detected_name = row[1]["name"]
            return annotated, rendered_pred, original, crop_bg, detected_name

    return annotated, rendered_pred, original, crop_bg, last_gesture
