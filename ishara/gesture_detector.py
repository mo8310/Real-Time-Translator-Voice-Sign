import os
import threading
import time
import cv2
import mediapipe as mp
import numpy as np
import torch

ISHARA_DIR = os.path.dirname(os.path.abspath(__file__))
WEB_WEIGHTS_PATH = os.path.join(ISHARA_DIR, "weights", "sign_web", "best.pt")

mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_holistic = mp.solutions.holistic

_detector_lock = threading.Lock()


def _create_holistic():
    return mp_holistic.Holistic(
        min_detection_confidence=0.3,
        min_tracking_confidence=0.3,
    )


holistic = _create_holistic()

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


def release_camera():
    """Safely release the active webcam handle under the detector lock."""
    global camera
    with _detector_lock:
        if camera is not None:
            camera.release()
            camera = None


def open_camera():
    """Open the default webcam cleanly and read warm-up frames under the lock."""
    global camera
    with _detector_lock:
        if camera is not None:
            camera.release()
        camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        time.sleep(0.35)
        for _ in range(8):
            camera.read()
        return camera


def _run_holistic(rgb_image):
    """Run MediaPipe Holistic and recreate the graph once if timestamp state breaks."""
    global holistic
    try:
        return holistic.process(rgb_image)
    except ValueError:
        try:
            holistic.close()
        except Exception:
            pass
        holistic = _create_holistic()
        return holistic.process(rgb_image)


def process_frame():
    global last_gesture

    with _detector_lock:
        if camera is None or not camera.isOpened():
            ret, frame = False, None
        else:
            ret, frame = camera.read()

        if not ret or frame is None:
            placeholder = np.zeros((480, 640, 3), dtype=np.uint8)
            cv2.putText(
                placeholder,
                "Waiting for webcam...",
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
        mp_results = _run_holistic(rgb_image)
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
