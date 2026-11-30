import os
import cv2
import mediapipe as mp
import numpy as np
import torch
import pyvirtualcam as pvc

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
WEIGHTS_PATH = os.path.join(BASE_DIR, "modelS", "weights", "best.pt")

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
cap.set(cv2.CAP_PROP_FPS, 30)
cap.set(cv2.CAP_PROP_FRAME_WIDTH, 1280)
cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 720)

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
CAM_WIDTH = 1280
CAM_HEIGHT = 720


def collectData():
    preview_path = os.environ.get("SIGNCAM_PREVIEW_PATH")
    saved_preview = False

    with pvc.Camera(width=CAM_WIDTH, height=CAM_HEIGHT, fps=30) as cam:
        print(f"Virtual camera started: {cam.device} ({CAM_WIDTH}x{CAM_HEIGHT} @ 30fps)")
        while True:
            ret, frame = cap.read()
            if not ret or frame is None:
                frame = np.zeros((CAM_HEIGHT, CAM_WIDTH, 3), dtype=np.uint8)
            elif frame.shape[1] != CAM_WIDTH or frame.shape[0] != CAM_HEIGHT:
                frame = cv2.resize(frame, (CAM_WIDTH, CAM_HEIGHT))

            original = frame.copy()
            black = np.zeros(frame.shape, dtype=np.uint8)

            image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            image.flags.writeable = False
            mp_results = holistic.process(image)
            image.flags.writeable = True
            image = cv2.cvtColor(image, cv2.COLOR_RGB2BGR)

            draw_landmarks(image, mp_results)
            draw_landmarks(black, mp_results)

            yolo_results = model(black)

            # Bottom caption bar
            image = original
            cv2.rectangle(image, (0, CAM_HEIGHT - 90), (CAM_WIDTH, CAM_HEIGHT), (20, 30, 38), -1)

            detected_text = "Ishara Virtual Camera | Show a gesture"
            for result in yolo_results.pandas().xyxy[0].iterrows():
                if result[1]["confidence"] > 0.90:
                    detected_text = str(result[1]["name"])
                    print(detected_text)
                    break

            font = cv2.FONT_HERSHEY_DUPLEX
            font_scale = 1.35
            thickness = 2
            (text_width, text_height), _ = cv2.getTextSize(
                detected_text, font, font_scale, thickness
            )
            x = max(20, int((CAM_WIDTH - text_width) / 2))
            y = CAM_HEIGHT - int((90 - text_height) / 2)
            cv2.putText(
                image,
                detected_text,
                (x, y),
                font,
                font_scale,
                (255, 255, 255),
                thickness,
                cv2.LINE_AA,
            )

            if preview_path and not saved_preview:
                cv2.imwrite(preview_path, image)
                saved_preview = True

            rgb_frame = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            cam.send(rgb_frame)
            cam.sleep_until_next_frame()


if __name__ == "__main__":
    try:
        collectData()
    except KeyboardInterrupt:
        print("Virtual camera stopped.")
    finally:
        cap.release()
        cv2.destroyAllWindows()
