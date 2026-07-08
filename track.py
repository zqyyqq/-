import json
import socket
import numpy as np
import cv2
from mediapipe.tasks.python.core import base_options as base_options_lib
from mediapipe.tasks.python.vision import holistic_landmarker
from mediapipe.tasks.python.vision.core import image as image_lib
from mediapipe.tasks.python.vision.core import vision_task_running_mode as running_mode_lib

BaseOptions = base_options_lib.BaseOptions
HolisticLandmarker = holistic_landmarker.HolisticLandmarker
HolisticLandmarkerOptions = holistic_landmarker.HolisticLandmarkerOptions
VisionTaskRunningMode = running_mode_lib.VisionTaskRunningMode
Image = image_lib.Image
ImageFormat = image_lib.ImageFormat

UDP_IP = "127.0.0.1"
UDP_PORT = 5055
udp_socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)

model_path = "C:/Users/34549/holistic_landmarker.task"

hand_trace_buffer = []
max_trace_length = 30

action_signal = {
    "gen_beast": False,
    "switch_scene": False,
    "show_text": False
}

POSE_CONNECTIONS = [
    (11, 12), (11, 23), (12, 24), (23, 24), (23, 25), (24, 26),
    (25, 27), (26, 28), (27, 29), (28, 30), (29, 31), (30, 32),
    (11, 13), (13, 15), (15, 17), (17, 19), (19, 21), (12, 14),
    (14, 16), (16, 18), (18, 20), (20, 22), (0, 1), (1, 2),
    (2, 3), (3, 4), (0, 5), (5, 6), (6, 7), (7, 8), (0, 9),
    (9, 10), (10, 11), (10, 12)
]

HAND_CONNECTIONS = [
    (0, 1), (1, 2), (2, 3), (3, 4),
    (0, 5), (5, 6), (6, 7), (7, 8),
    (0, 9), (9, 10), (10, 11), (11, 12),
    (0, 13), (13, 14), (14, 15), (15, 16),
    (0, 17), (17, 18), (18, 19), (19, 20),
    (5, 9), (9, 13), (13, 17)
]

def get_point_distance(p1, p2):
    return np.sqrt((p1.x - p2.x) ** 2 + (p1.y - p2.y) ** 2)

def draw_landmarks(img, landmarks, connections, color):
    if not landmarks:
        return
    h, w = img.shape[:2]
    points = [(int(lm.x * w), int(lm.y * h)) for lm in landmarks]
    for (i, j) in connections:
        if i < len(points) and j < len(points):
            cv2.line(img, points[i], points[j], color, 2)
    for pt in points:
        cv2.circle(img, pt, 2, color, -1)

def main():
    print("正在初始化人体追踪...")
    
    options = HolisticLandmarkerOptions(
        base_options=BaseOptions(model_asset_path=model_path),
        running_mode=VisionTaskRunningMode.VIDEO,
        min_pose_detection_confidence=0.5,
        min_pose_landmarks_confidence=0.5,
        min_hand_landmarks_confidence=0.5
    )
    
    cap = cv2.VideoCapture(0, cv2.CAP_DSHOW)
    if not cap.isOpened():
        print("无法打开摄像头，请检查设备连接或权限")
        return

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, 640)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, 480)

    print("追踪程序启动，按q关闭窗口")
    
    timestamp = 0
    
    with HolisticLandmarker.create_from_options(options) as landmarker:
        while cap.isOpened():
            ret, frame = cap.read()
            if not ret:
                break
            frame = cv2.flip(frame, 1)
            rgb_img = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            mp_image = Image(image_format=ImageFormat.SRGB, data=rgb_img)
            result = landmarker.detect_for_video(mp_image, timestamp)
            timestamp += 1
            
            render_img = frame.copy()

            action_signal["gen_beast"] = False
            action_signal["switch_scene"] = False
            action_signal["show_text"] = False

            if result.pose_landmarks:
                draw_landmarks(render_img, result.pose_landmarks, POSE_CONNECTIONS, (0, 210, 0))
            if result.left_hand_landmarks:
                draw_landmarks(render_img, result.left_hand_landmarks, HAND_CONNECTIONS, (220, 0, 0))
            if result.right_hand_landmarks:
                draw_landmarks(render_img, result.right_hand_landmarks, HAND_CONNECTIONS, (220, 0, 0))

            if result.pose_landmarks and len(result.pose_landmarks) >= 13:
                nose = result.pose_landmarks[0]
                left_shoulder = result.pose_landmarks[11]
                right_shoulder = result.pose_landmarks[12]
                shoulder_mid_y = (left_shoulder.y + right_shoulder.y) / 2
                if nose.y > shoulder_mid_y + 0.09:
                    action_signal["show_text"] = True

            left_hand_center = result.left_hand_landmarks[9] if result.left_hand_landmarks and len(result.left_hand_landmarks) > 9 else None
            right_hand_center = result.right_hand_landmarks[9] if result.right_hand_landmarks and len(result.right_hand_landmarks) > 9 else None

            if left_hand_center and right_hand_center:
                hand_gap = get_point_distance(left_hand_center, right_hand_center)
                if hand_gap < 0.38:
                    hand_trace_buffer.append(left_hand_center)
                    if len(hand_trace_buffer) > max_trace_length:
                        hand_trace_buffer.pop(0)

                    trace_x = [p.x for p in hand_trace_buffer]
                    trace_y = [p.y for p in hand_trace_buffer]
                    x_range = max(trace_x) - min(trace_x)
                    y_range = max(trace_y) - min(trace_y)

                    if 0.08 < x_range < 0.32 and 0.08 < y_range < 0.32:
                        action_signal["gen_beast"] = True
                        hand_trace_buffer.clear()
                    if y_range > 0.13 and x_range < 0.12 and not action_signal["gen_beast"]:
                        action_signal["switch_scene"] = True
                        hand_trace_buffer.clear()
                else:
                    hand_trace_buffer.clear()

            send_data = json.dumps(action_signal)
            udp_socket.sendto(send_data.encode("utf-8"), (UDP_IP, UDP_PORT))

            cv2.imshow("人体动作捕捉窗口", render_img)
            if cv2.waitKey(5) & 0xFF == ord("q"):
                break

        cap.release()
        cv2.destroyAllWindows()

    udp_socket.close()


if __name__ == "__main__":
    main()
