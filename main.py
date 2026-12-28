import random
import threading
import time
import urllib.request
import wave
import os

import cv2
import mediapipe as mp
import pyaudio
from mediapipe.tasks import python
from mediapipe.tasks.python import vision

from make_sounds import make_sounds

MODEL_URL = (
    "https://storage.googleapis.com/mediapipe-models/gesture_recognizer/"
    "gesture_recognizer/float16/latest/gesture_recognizer.task"
)
MODEL_PATH = "gesture_recognizer.task"

HANDS = {
    "Closed_Fist": "グー",
    "Victory": "チョキ",
    "Open_Palm": "パー",
}
HAND_EN = {"グー": "ROCK", "チョキ": "SCISSORS", "パー": "PAPER"}
BEATS = {"グー": "チョキ", "チョキ": "パー", "パー": "グー"}


def play_wav(filename):
    wf = wave.open(filename, "rb")
    p = pyaudio.PyAudio()
    stream = p.open(
        format=p.get_format_from_width(wf.getsampwidth()),
        channels=wf.getnchannels(),
        rate=wf.getframerate(),
        output=True,
    )
    data = wf.readframes(1024)
    while data:
        stream.write(data)
        data = wf.readframes(1024)
    stream.stop_stream()
    stream.close()
    p.terminate()
    wf.close()


def wav_duration(filename):
    wf = wave.open(filename, "rb")
    duration = wf.getnframes() / wf.getframerate()
    wf.close()
    return duration


def judge(user_hand, pc_hand):
    if user_hand == pc_hand:
        return "draw"
    if BEATS[user_hand] == pc_hand:
        return "win"
    return "lose"


def capture_hand(cap, recognizer, start_time, pon_time):
    same_hand = None
    same_count = 0
    pon_passed = False
    deadline = time.time() + 10

    while time.time() < deadline:
        ret, frame = cap.read()
        if not ret:
            break

        frame = cv2.flip(frame, 1)
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        mp_image = mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb)
        timestamp = int((time.time() - start_time) * 1000)
        result = recognizer.recognize_for_video(mp_image, timestamp)

        hand = None
        score = 0
        if result.gestures and result.gestures[0]:
            top = result.gestures[0][0]
            if top.category_name in HANDS and top.score > 0.6:
                hand = HANDS[top.category_name]
                score = top.score

        if hand is not None and hand == same_hand:
            same_count += 1
        else:
            same_hand = hand
            same_count = 1 if hand is not None else 0

        now = time.time()
        if now < pon_time:
            # 「ぽん」の前に手が確定したらフライング
            if same_count >= 5:
                return "flying"
            text = "WAIT..."
        else:
            if not pon_passed:
                # ぽんの前から出していた手は数え直す
                pon_passed = True
                same_count = 0
            text = HAND_EN[hand] if hand else "PON! SHOW YOUR HAND"
        cv2.putText(
            frame, text, (20, 50), cv2.FONT_HERSHEY_SIMPLEX, 1.2, (0, 255, 0), 3
        )
        if hand:
            cv2.putText(
                frame,
                f"{score:.2f}",
                (20, 100),
                cv2.FONT_HERSHEY_SIMPLEX,
                1,
                (0, 255, 0),
                2,
            )
            cv2.rectangle(frame, (20, 120), (20 + same_count * 30, 145), (0, 255, 0), -1)

        cv2.imshow("Janken", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            return "quit"

        if same_count >= 8:
            return same_hand

    return None


def show_result(cap, user_hand, pc_hand, result, draw_count):
    ret, frame = cap.read()
    if not ret:
        return

    frame = cv2.flip(frame, 1)
    colors = {"win": (0, 255, 255), "lose": (255, 0, 0), "draw": (0, 165, 255)}
    labels = {"win": "YOU WIN!", "lose": "YOU LOSE!", "draw": "DRAW!"}

    cv2.putText(
        frame,
        f"YOU: {HAND_EN[user_hand]}",
        (20, 60),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.2,
        (255, 255, 255),
        3,
    )
    cv2.putText(
        frame,
        f"PC: {HAND_EN[pc_hand]}",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.2,
        (255, 255, 255),
        3,
    )
    cv2.putText(
        frame,
        labels[result],
        (20, 220),
        cv2.FONT_HERSHEY_SIMPLEX,
        2,
        colors[result],
        5,
    )
    cv2.putText(
        frame,
        f"DRAW COUNT: {draw_count}",
        (20, 280),
        cv2.FONT_HERSHEY_SIMPLEX,
        1,
        (255, 255, 255),
        2,
    )
    cv2.imshow("Janken", frame)
    cv2.waitKey(2000)


def show_foul(cap):
    ret, frame = cap.read()
    if not ret:
        return

    frame = cv2.flip(frame, 1)
    cv2.putText(
        frame,
        "FLYING! YOU LOSE!",
        (20, 120),
        cv2.FONT_HERSHEY_SIMPLEX,
        1.6,
        (0, 0, 255),
        5,
    )
    cv2.imshow("Janken", frame)
    cv2.waitKey(2000)


def main():
    make_sounds()

    if not os.path.exists(MODEL_PATH):
        print("モデルをダウンロード中...")
        urllib.request.urlretrieve(MODEL_URL, MODEL_PATH)

    base_options = python.BaseOptions(model_asset_path=MODEL_PATH)
    options = vision.GestureRecognizerOptions(
        base_options=base_options,
        running_mode=vision.RunningMode.VIDEO,
        num_hands=1,
    )

    cap = cv2.VideoCapture(0)
    if not cap.isOpened():
        print("カメラをひらけませんでした")
        return

    draw_count = 0
    start_time = time.time()

    with vision.GestureRecognizer.create_from_options(options) as recognizer:
        while True:
            if draw_count == 0:
                sound = "sounds/janken.wav"
            else:
                sound = "sounds/aiko.wav"

            # 音声を流しながらカメラを見る。「ぽん」は音声の後半で鳴る
            pon_time = time.time() + wav_duration(sound) * 0.65
            threading.Thread(target=play_wav, args=(sound,), daemon=True).start()

            user_hand = capture_hand(cap, recognizer, start_time, pon_time)
            if user_hand == "quit":
                break
            if user_hand == "flying":
                print("フライング！あなたの負け")
                show_foul(cap)
                play_wav("sounds/lose.wav")
                break
            if user_hand is None:
                print("手が認識できませんでした。もう一度出してください")
                continue

            pc_hand = random.choice(["グー", "チョキ", "パー"])
            result = judge(user_hand, pc_hand)
            print(f"あなた: {user_hand} / PC: {pc_hand}")

            if result == "draw":
                draw_count += 1
                show_result(cap, user_hand, pc_hand, result, draw_count)
                continue

            show_result(cap, user_hand, pc_hand, result, draw_count)
            if result == "win":
                play_wav("sounds/win.wav")
            else:
                play_wav("sounds/lose.wav")
            break

    cap.release()
    cv2.destroyAllWindows()
    print(f"あいこ {draw_count} 回で勝負が決まりました")


if __name__ == "__main__":
    main()
