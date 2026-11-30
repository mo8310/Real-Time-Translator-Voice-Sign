import os
import cv2
import mediapipe as mp
import numpy as np
import torch
import pyvirtualcam as pvc

ISHARA_DIR = os.path.dirname(os.path.abspath(__file__))
VCAM_WEIGHTS_PATH = os.path.join(ISHARA_DIR, "weights", "sign_vcam", "best.pt")
CAMERA_TITLE = "Real-Time Translator (Voice & Sign) Virtual Camera"
FRAME_WIDTH = 1280
FRAME_HEIGHT = 720
FRAME_FPS = 30

mp_drawing = mp.solutions.drawing_utils
mp_drawing_styles = mp.solutions.drawing_styles
mp_holistic = mp.solutions.holistic

holistic = mp_holistic.Holistic(
    min_detection_confidence=0.3,
    min_tracking_confidence=0.3,
)

camera = cv2.VideoCapture(0, cv2.CAP_DSHOW)
camera.set(cv2.CAP_PROP_FPS, FRAME_FPS)
camera.set(cv2.CAP_PROP_FRAME_WIDTH, FRAME_WIDTH)
camera.set(cv2.CAP_PROP_FRAME_HEIGHT, FRAME_HEIGHT)

hub_cache_dir = os.path.join(torch.hub.get_dir(), "ultralytics_yolov5_master")
use_force_reload = not os.path.isdir(hub_cache_dir)
vcam_model = torch.hub.load(
    "ultralytics/yolov5",
    "custom",
    path=VCAM_WEIGHTS_PATH,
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


def annotate_vcam_frame(frame):
    if frame is None:
        frame = np.zeros((FRAME_HEIGHT, FRAME_WIDTH, 3), dtype=np.uint8)
    elif frame.shape[1] != FRAME_WIDTH or frame.shape[0] != FRAME_HEIGHT:
        frame = cv2.resize(frame, (FRAME_WIDTH, FRAME_HEIGHT))

    output_frame = frame.copy()
    skeleton_canvas = np.zeros(frame.shape, dtype=np.uint8)

    rgb_image = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
    rgb_image.flags.writeable = False
    mp_results = holistic.process(rgb_image)
    rgb_image.flags.writeable = True

    render_landmarks(skeleton_canvas, mp_results)
    yolo_results = vcam_model(skeleton_canvas)

    cv2.rectangle(
        output_frame,
        (0, FRAME_HEIGHT - 90),
        (FRAME_WIDTH, FRAME_HEIGHT),
        (20, 30, 38),
        -1,
    )

    caption = f"{CAMERA_TITLE} | Show a gesture"
    for row in yolo_results.pandas().xyxy[0].iterrows():
        if row[1]["confidence"] > 0.90:
            caption = str(row[1]["name"])
            print(caption)
            break

    font = cv2.FONT_HERSHEY_DUPLEX
    font_scale = 1.35
    thickness = 2
    (text_width, text_height), _ = cv2.getTextSize(caption, font, font_scale, thickness)
    while text_width > FRAME_WIDTH - 80 and font_scale > 0.65:
        font_scale -= 0.1
        (text_width, text_height), _ = cv2.getTextSize(caption, font, font_scale, thickness)
    x = max(20, int((FRAME_WIDTH - text_width) / 2))
    y = FRAME_HEIGHT - int((90 - text_height) / 2)
    cv2.putText(
        output_frame,
        caption,
        (x, y),
        font,
        font_scale,
        (255, 255, 255),
        thickness,
        cv2.LINE_AA,
    )
    return output_frame


def stream_virtual_camera():
    with pvc.Camera(width=FRAME_WIDTH, height=FRAME_HEIGHT, fps=FRAME_FPS) as cam:
        print(f"{CAMERA_TITLE} active on {cam.device} ({FRAME_WIDTH}x{FRAME_HEIGHT} @ {FRAME_FPS}fps)")
        while True:
            ret, frame = camera.read()
            annotated = annotate_vcam_frame(frame if ret else None)
            rgb_frame = cv2.cvtColor(annotated, cv2.COLOR_BGR2RGB)
            cam.send(rgb_frame)
            cam.sleep_until_next_frame()


if __name__ == "__main__":
    try:
        stream_virtual_camera()
    except KeyboardInterrupt:
        print(f"{CAMERA_TITLE} stopped.")
    finally:
        camera.release()
        cv2.destroyAllWindows()
