# VEENA - Corrected Architecture (Virtual Mouse + Voice + Eye Screenshot)

# =========================
# VEENA - FINAL OPTIMIZED VERSION
# =========================
# Architecture:
# - Hand = Cursor + Gestures
# - Voice = Single click + Commands
# - Eye = Screenshot ONLY
#
# Gesture Mapping:
# - Index finger only        -> Cursor Move
# - Thumb + Index pinch      -> Scroll Down
# - Thumb + Middle pinch     -> Scroll Up
# - Thumb + Ring pinch       -> Right Click
# - Thumb + Pinky pinch      -> Double Click
# - Voice: click             -> Single Click
# - Double Blink             -> Screenshot
#
# Optimized For:
# - Low latency
# - High stability
# - Low false triggers
# - Smooth movement
# - Final year project demo
# =========================
import os
os.environ['TF_CPP_MIN_LOG_LEVEL'] = '3'
import cv2
import mediapipe as mp
import pyautogui
import numpy as np
import math
import threading
import time
import tkinter as tk
import speech_recognition as sr
import pyttsx3
import datetime
import os
import queue
import logging
from tkinter.scrolledtext import ScrolledText
import subprocess

# =========================
# PERFORMANCE SETTINGS
# =========================
pyautogui.FAILSAFE = False
pyautogui.PAUSE = 0

CAM_W = 640
CAM_H = 480
FRAME_REDUCTION = 200
SMOOTHING = 7
SCROLL_AMOUNT = 35
SCROLL_SMOOTHING = 0.03
GESTURE_COOLDOWN = 0.35
PINCH_RATIO = 0.18
last_scroll_time = 0

# =========================
# SMART SOFT-LOCK SETTINGS
# =========================
FAST_GAIN = 1.8
PRECISION_GAIN = 0.45

PRECISION_SPEED_THRESHOLD = 22

HOVER_STABILITY_RADIUS = 10
HOVER_SMOOTHING = 12

SCREEN_W, SCREEN_H = pyautogui.size()

# =========================
# LOGGING
# =========================
logging.basicConfig(level=logging.INFO)
log = logging.getLogger("VEENA")

# =========================
# MEDIAPIPE
# =========================
mp_hands = mp.solutions.hands
mp_face = mp.solutions.face_mesh
mp_draw = mp.solutions.drawing_utils
mp_styles = mp.solutions.drawing_styles

# =========================
# LANDMARK IDS
# =========================
WRIST = 0
THUMB_TIP = 4
INDEX_TIP = 8
MIDDLE_TIP = 12
RING_TIP = 16
PINKY_TIP = 20

INDEX_PIP = 6
MIDDLE_PIP = 10
RING_PIP = 14
PINKY_PIP = 18

# =========================
# GLOBAL STATES
# =========================
running = False
voice_running = False

prev_x, prev_y = SCREEN_W // 2, SCREEN_H // 2
last_action_time = 0

hover_x = None
hover_y = None

hover_start = 0

# =========================
# ANALYTICS
# =========================
total_commands = 0
total_gestures = 0

current_fps = 0

response_times = []

# Eye tracking
blink_start = None
blink_counter = 0
last_blink_time = 0
last_screenshot_time = 0
SCREENSHOT_COOLDOWN = 3

# =========================
# VOICE ENGINE
# =========================
speech_queue = queue.Queue()


def speech_worker():
    engine = pyttsx3.init()

    try:
        voices = engine.getProperty('voices')
        if len(voices) > 1:
            engine.setProperty('voice', voices[1].id)
    except:
        pass

    engine.setProperty('rate', 175)

    while True:
        text = speech_queue.get()

        if text is None:
            break

        try:
            engine.say(text)
            engine.runAndWait()
        except:
            pass


threading.Thread(target=speech_worker, daemon=True).start()



def speak(text):
    speech_queue.put(text)


# =========================
# VOICE COMMANDS
# =========================
recognizer = sr.Recognizer()

# =========================
# APPLICATION DATABASE
# =========================
APPS = {

    # AI
    "chatgpt": "https://chat.openai.com",
    "chat gpt": "https://chat.openai.com",
    "gemini": "https://gemini.google.com",
    "claude": "https://claude.ai",
    "perplexity": "https://www.perplexity.ai",

    # Trading
    "tradingview": "https://www.tradingview.com",
    "trading view": "https://www.tradingview.com",

    # Browsers
    "chrome": "start chrome",
    "edge": "start msedge",
    "firefox": "start firefox",

    # Developer
    "vs code": "code",
    "visual studio code": "code",
    "pycharm": "pycharm64",
    "github": "https://github.com",

    # Productivity
    "gmail": "https://mail.google.com",
    "google drive": "https://drive.google.com",
    "notion": "https://www.notion.so",

    # Entertainment
    "youtube": "https://youtube.com",
    "spotify": "start spotify",
    "netflix": "https://netflix.com",

    # Communication
    "whatsapp": "https://web.whatsapp.com",
    "telegram": "start telegram",
    "discord": "start discord",

    # System Apps
    "notepad": "notepad",
    "calculator": "calc",
    "paint": "mspaint",
    "task manager": "taskmgr",
    "file explorer": "explorer",
    "settings": "start ms-settings:"
}

# =========================
# PROCESS NAMES
# =========================
PROCESS_NAMES = {

    "chrome": "chrome.exe",
    "edge": "msedge.exe",
    "firefox": "firefox.exe",

    "spotify": "Spotify.exe",

    "telegram": "Telegram.exe",

    "discord": "Discord.exe",

    "pycharm": "pycharm64.exe",

    "vs code": "Code.exe",

    "notepad": "notepad.exe",

    "calculator": "CalculatorApp.exe"
}

# =========================
# SEARCH DATABASE
# =========================
SEARCH_ENGINES = {

    "email":
    "https://mail.google.com/mail/u/0/#search/{}",

    "youtube":
    "https://www.youtube.com/results?search_query={}",

    "google":
    "https://www.google.com/search?q={}",

    "gmail":
    "https://mail.google.com/mail/u/0/#search/{}",

    "github":
    "https://github.com/search?q={}",

    "amazon":
    "https://www.amazon.in/s?k={}",

    "spotify":
    "https://open.spotify.com/search/{}",

    "tradingview":
    "https://www.tradingview.com/chart/?symbol={}"
}


def execute_voice_command(command):

    global total_commands
    global response_times

    start_time = time.time()

    total_commands += 1

    command = command.lower().strip()

    # =========================
    # OPEN APPLICATIONS
    # =========================
    if command.startswith("open"):

        for app in APPS:

            if app in command:
                target = APPS[app]

                os.system(f"start {target}")

                console_log(f"🚀 Opening {app}")

                speak(f"Opening {app}")

                response_times.append(
                    round(time.time() - start_time, 2)
                )

                return

    # =========================
    # CLOSE APPLICATIONS
    # =========================
    elif "close" in command:

        app_found = False

        for app in PROCESS_NAMES:

            if app in command:

                process = PROCESS_NAMES[app]

                try:

                    os.system(
                        f'taskkill /f /im "{process}"'
                    )

                    console_log(
                        f"❌ Closing {app}"
                    )

                    speak(f"Closing {app}")

                    response_times.append(
                        round(time.time() - start_time, 2)
                    )

                    app_found = True

                    return

                except Exception as e:

                    console_log(
                        f"❌ Failed to close {app}"
                    )

                    print(e)

        if not app_found:
            console_log("⚠️ App not recognized")

            speak("Application not recognized")

    # =========================
    # MINIMIZE WINDOW
    # =========================
    elif command.startswith("minimize"):

        pyautogui.hotkey('win', 'down')

        console_log("🗕 Minimizing Window")

        speak("Minimizing window")

        response_times.append(
            round(time.time() - start_time, 2)
        )

        return

    # =========================
    # MAXIMIZE WINDOW
    # =========================
    elif command.startswith("maximize"):

        pyautogui.hotkey('win', 'up')

        console_log("🗖 Maximizing Window")

        speak("Maximizing window")

        response_times.append(
            round(time.time() - start_time, 2)
        )

        return

    # =========================
    # SEARCH IN APPS
    # =========================
    if "search" in command:

        for platform in SEARCH_ENGINES:

            if platform in command:

                query = ""

                # extract query after 'for'
                if "for" in command:
                    query = command.split("for", 1)[1].strip()

                if query:
                    url = SEARCH_ENGINES[platform].format(
                        query.replace(" ", "+")
                    )

                    os.system(f"start {url}")

                    console_log(
                        f"🔍 Searching {platform}: {query}"
                    )

                    speak(
                        f"Searching {platform} for {query}"
                    )
                    response_times.append(
                        round(time.time() - start_time, 2)
                    )

                    return

    if any(x in command for x in [
        "click",
        "click now",
        "single click"
    ]):
        pyautogui.click()
        speak("Click executed")
        response_times.append(
            round(time.time() - start_time, 2)
        )
        return

    elif "scroll down" in command:
        pyautogui.scroll(-SCROLL_AMOUNT)
        response_times.append(
            round(time.time() - start_time, 2)
        )
        return

    elif "scroll up" in command:
        pyautogui.scroll(SCROLL_AMOUNT)
        response_times.append(
            round(time.time() - start_time, 2)
        )
        return

    elif "open chrome" in command:
        os.system("start chrome")
        speak("Opening Chrome")
        console_log("🤖 Opening Chrome")
        response_times.append(
            round(time.time() - start_time, 2)
        )
        return

    elif "open youtube" in command:
        os.system("start https://youtube.com")
        speak("Opening YouTube")
        response_times.append(
            round(time.time() - start_time, 2)
        )
        return
    elif "close youtube" in command:
        pyautogui.hotkey('ctrl', 'w')
        speak("Closing YouTube")
        console_log("❌ Closing YouTube")
        return

    elif "open google" in command:
        os.system("start https://google.com")
        speak("Opening Google")
        response_times.append(
            round(time.time() - start_time, 2)
        )
        return

    elif "exit" in command:
        speak("Stopping voice control")
        global voice_running
        voice_running = False
        response_times.append(
            round(time.time() - start_time, 2)
        )
        return

# =========================
# CONSOLE LOGGER
# =========================
def console_log(message):

    console.configure(state='normal')

    timestamp = datetime.datetime.now().strftime("%H:%M:%S")

    console.insert(
        tk.END,
        f"[{timestamp}] {message}\\n"
    )

    console.see(tk.END)

    console.configure(state='disabled')

def voice_listener():
    global voice_running

    with sr.Microphone() as source:
        recognizer.adjust_for_ambient_noise(source, duration=0.5)

        while voice_running:
            try:
                audio = recognizer.listen(source, timeout=3, phrase_time_limit=4)
                command = recognizer.recognize_google(audio)

                console_log("🎤 Listening...")
                console_log(f"👤 You said: {command}")

                print("VOICE:", command)
                execute_voice_command(command)

            except sr.WaitTimeoutError:
                continue

            except sr.UnknownValueError:
                continue

            except Exception as e:
                print("Voice Error:", e)
                console_log(f"❌ Error: {e}")




def start_voice():
    global voice_running

    if voice_running:
        return

    voice_running = True

    threading.Thread(target=voice_listener, daemon=True).start()

    speak("Voice control started")


# =========================
# HELPER FUNCTIONS
# =========================
def get_points(hand_landmarks, w, h):
    return [
        (int(lm.x * w), int(lm.y * h))
        for lm in hand_landmarks.landmark
    ]



def distance(a, b):
    return math.hypot(b[0] - a[0], b[1] - a[1])



def hand_size(points):
    return distance(points[WRIST], points[MIDDLE_TIP])



def fingers_up(points):
    thumb = points[THUMB_TIP][0] < points[THUMB_TIP - 1][0]

    index = points[INDEX_TIP][1] < points[INDEX_PIP][1]
    middle = points[MIDDLE_TIP][1] < points[MIDDLE_PIP][1]
    ring = points[RING_TIP][1] < points[RING_PIP][1]
    pinky = points[PINKY_TIP][1] < points[PINKY_PIP][1]

    return [thumb, index, middle, ring, pinky]



def remap(value, in_min, in_max, out_min, out_max):
    value = max(in_min, min(in_max, value))

    return int(
        (value - in_min)
        / (in_max - in_min)
        * (out_max - out_min)
        + out_min
    )



def smooth_move(current, target, smooth):
    return current + (target - current) / smooth


# =========================
# EYE SCREENSHOT ONLY
# =========================
def handle_eye_tracking(face_landmarks, frame_w, frame_h):
    global blink_start
    global blink_counter
    global last_blink_time
    global last_screenshot_time

    landmarks = face_landmarks.landmark

    top = landmarks[159]
    bottom = landmarks[145]

    eye_dist = abs(top.y - bottom.y)
    print("Eye Distance:", eye_dist)

    current_time = time.time()

    if eye_dist < 0.012:

        if blink_start is None:
            blink_start = current_time

    else:

        if blink_start is not None:

            duration = current_time - blink_start

            if duration > 0.08:

                if current_time - last_blink_time < 1:
                    blink_counter += 1
                else:
                    blink_counter = 1

                last_blink_time = current_time

                print("Blink:", blink_counter)

                if blink_counter >= 2:

                    if current_time - last_screenshot_time > SCREENSHOT_COOLDOWN:
                        filename = (
                                "screenshot_"
                                + datetime.datetime.now().strftime("%H%M%S")
                                + ".png"
                        )
                        filepath = r"C:\Users\abc\OneDrive\Desktop\Screenshots\\" + filename

                        pyautogui.screenshot(filepath)

                        speak("Screenshot captured")

                        console_log("📸 Screenshot Captured")

                        last_screenshot_time = current_time

                    blink_counter = 0

            blink_start = None

    global current_fps
    global total_gestures

# =========================
# MAIN VIRTUAL MOUSE
# =========================
def run_virtual_mouse():
    global running
    global prev_x, prev_y
    global hover_x, hover_y
    global hover_start
    global last_action_time
    global last_scroll_time
    global total_gestures

    cap = cv2.VideoCapture(0)

    cap.set(cv2.CAP_PROP_FRAME_WIDTH, CAM_W)
    cap.set(cv2.CAP_PROP_FRAME_HEIGHT, CAM_H)
    cap.set(cv2.CAP_PROP_FPS, 30)

    if not cap.isOpened():
        speak("Camera not found")
        return

    with mp_hands.Hands(
        max_num_hands=1,
        model_complexity=0,
        min_detection_confidence=0.72,
        min_tracking_confidence=0.72
    ) as hands, mp_face.FaceMesh(
        refine_landmarks=True,
        min_detection_confidence=0.6,
        min_tracking_confidence=0.6
    ) as face_mesh:

        fps_time = time.time()

        while running:

            ret, frame = cap.read()

            if not ret:
                continue

            frame = cv2.flip(frame, 1)

            h, w = frame.shape[:2]

            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)

            hand_results = hands.process(rgb)
            face_results = face_mesh.process(rgb)

            gesture = "Idle"

            # =========================
            # HAND GESTURES
            # =========================
            if hand_results.multi_hand_landmarks:

                hand_landmarks = hand_results.multi_hand_landmarks[0]

                mp_draw.draw_landmarks(
                    frame,
                    hand_landmarks,
                    mp_hands.HAND_CONNECTIONS,
                    mp_styles.get_default_hand_landmarks_style(),
                    mp_styles.get_default_hand_connections_style()
                )

                points = get_points(hand_landmarks, w, h)

                fingers = fingers_up(points)

                ix, iy = points[INDEX_TIP]
                tx, ty = points[THUMB_TIP]
                mx, my = points[MIDDLE_TIP]
                rx, ry = points[RING_TIP]
                px, py = points[PINKY_TIP]

                current_time = time.time()

                hsize = hand_size(points)
                threshold = max(25, hsize * PINCH_RATIO)

                d_index = distance((tx, ty), (ix, iy))
                d_middle = distance((tx, ty), (mx, my))
                d_ring = distance((tx, ty), (rx, ry))
                d_pinky = distance((tx, ty), (px, py))

                # =========================
                # MOVE CURSOR
                # =========================
                if (
                    fingers[1]
                    and not fingers[2]
                    and not fingers[3]
                ):

                    gesture = "Move"

                    sx = remap(
                        ix,
                        FRAME_REDUCTION,
                        w - FRAME_REDUCTION,
                        0,
                        SCREEN_W
                    )

                    sy = remap(
                        iy,
                        FRAME_REDUCTION,
                        h - FRAME_REDUCTION,
                        0,
                        SCREEN_H
                    )

                    # =========================
                    # SMART SOFT-LOCK SYSTEM
                    # =========================

                    dx = sx - prev_x
                    dy = sy - prev_y

                    speed = math.hypot(dx, dy)

                    current_time = time.time()

                    # ---------------------------------
                    # DYNAMIC PRECISION MODE
                    # ---------------------------------
                    if speed < PRECISION_SPEED_THRESHOLD:

                        gain = PRECISION_GAIN
                        local_smoothing = HOVER_SMOOTHING

                    else:

                        gain = FAST_GAIN
                        local_smoothing = SMOOTHING

                    # apply gain
                    target_x = prev_x + dx * gain
                    target_y = prev_y + dy * gain

                    if abs(dx) < HOVER_STABILITY_RADIUS:
                        target_x = prev_x

                    if abs(dy) < HOVER_STABILITY_RADIUS:
                        target_y = prev_y

                    # ---------------------------------
                    # ULTRA SMOOTH MOVEMENT
                    # ---------------------------------
                    prev_x = smooth_move(
                        prev_x,
                        target_x,
                        local_smoothing
                    )

                    prev_y = smooth_move(
                        prev_y,
                        target_y,
                        local_smoothing
                    )

                    # screen safety
                    prev_x = max(0, min(SCREEN_W - 1, prev_x))
                    prev_y = max(0, min(SCREEN_H - 1, prev_y))

                    # move cursor
                    pyautogui.moveTo(prev_x, prev_y)


                    cv2.circle(frame, (ix, iy), 12, (255, 0, 255), -1)

                # =========================
                # SCROLL DOWN
                # =========================
                elif d_index < threshold:

                    gesture = "Smooth Scroll Down"

                    if current_time - last_scroll_time > SCROLL_SMOOTHING:
                        pyautogui.scroll(-SCROLL_AMOUNT)

                        last_scroll_time = current_time

                        total_gestures += 1


                # =========================
                # SCROLL UP
                # =========================
                elif d_middle < threshold:

                    gesture = "Smooth Scroll Up"

                    if current_time - last_scroll_time > SCROLL_SMOOTHING:
                        pyautogui.scroll(SCROLL_AMOUNT)

                        last_scroll_time = current_time

                        total_gestures += 1

                # =========================
                # RIGHT CLICK
                # =========================
                elif d_ring < threshold:

                    if current_time - last_action_time > GESTURE_COOLDOWN:

                        pyautogui.click(button='right')

                        last_action_time = current_time

                        gesture = "Right Click"

                # =========================
                # DOUBLE CLICK
                # =========================
                elif d_pinky < threshold:

                    if current_time - last_action_time > GESTURE_COOLDOWN:

                        pyautogui.doubleClick()

                        last_action_time = current_time

                        gesture = "Double Click"

            # =========================
            # EYE TRACKING
            # =========================
            if face_results.multi_face_landmarks:

                face_landmarks = face_results.multi_face_landmarks[0]

                handle_eye_tracking(face_landmarks, w, h)

            # =========================
            # UI OVERLAY
            # =========================
            now = time.time()
            fps = 1 / (now - fps_time)
            current_fps = int(fps)
            fps_time = now

            cv2.rectangle(frame, (0, 0), (640, 60), (20, 20, 20), -1)

            cv2.putText(
                frame,
                f"Gesture: {gesture}",
                (10, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (255, 255, 255),
                2
            )

            cv2.putText(
                frame,
                f"FPS: {int(fps)}",
                (530, 35),
                cv2.FONT_HERSHEY_SIMPLEX,
                0.7,
                (0, 255, 0),
                2
            )

            cv2.imshow("VEENA - Final Optimized System", frame)

            key = cv2.waitKey(1)

            if key == ord('q'):
                break

    cap.release()
    cv2.destroyAllWindows()


# =========================
# THREAD CONTROL
# =========================
def start_system():
    global running

    if running:
        return

    running = True

    threading.Thread(
        target=run_virtual_mouse,
        daemon=True
    ).start()

    speak("Gesture system started")



def stop_system():
    global running

    running = False

    speak("Gesture system stopped")


# =========================
# TKINTER UI
# =========================
root = tk.Tk()

root.title("VEENA AI Assistant")
root.geometry("420x420")
root.configure(bg="#E3F2FD")

status_var = tk.StringVar(value="Ready")


# TITLE
label = tk.Label(
    root,
    text="VEENA AI Assistant",
    font=("Segoe UI", 20, "bold"),
    bg="#E3F2FD",
    fg="#0D47A1"
)
label.pack(pady=20)


# STATUS
status = tk.Label(
    root,
    textvariable=status_var,
    font=("Segoe UI", 13, "bold"),
    bg="#E3F2FD",
    fg="#004D40"
)
status.pack(pady=10)

# =========================
# LIVE ASSISTANT CONSOLE
# =========================
console = ScrolledText(
    root,
    width=48,
    height=12,
    font=("Consolas", 10),
    bg="#111111",
    fg="#00FFAA",
    insertbackground="white"
)

console.pack(pady=10)

# =========================
# ANALYTICS PANEL
# =========================
analytics_label = tk.Label(
    root,
    text="Analytics Loading...",
    font=("Consolas", 10),
    bg="#E3F2FD",
    fg="#0D47A1",
    justify="left"
)

analytics_label.pack(pady=8)

console.insert(tk.END, "VEENA Console Started...\\n")
console.configure(state='disabled')


btn_style = {
    "font": ("Segoe UI", 12),
    "width": 22,
    "height": 2
}


# BUTTONS
start_gesture_btn = tk.Button(
    root,
    text="🖐 Start Gesture",
    command=start_system,
    bg="#1E88E5",
    fg="white",
    **btn_style
)
start_gesture_btn.pack(pady=8)


stop_gesture_btn = tk.Button(
    root,
    text="✋ Stop Gesture",
    command=stop_system,
    bg="#FB8C00",
    fg="white",
    **btn_style
)
stop_gesture_btn.pack(pady=8)


start_voice_btn = tk.Button(
    root,
    text="🎤 Start Voice",
    command=start_voice,
    bg="#43A047",
    fg="white",
    **btn_style
)
start_voice_btn.pack(pady=8)


# EXIT
exit_btn = tk.Button(
    root,
    text="❌ Exit",
    command=root.destroy,
    bg="#37474F",
    fg="white",
    **btn_style
)
exit_btn.pack(pady=20)


# AUTO START
start_voice()
start_system()

# =========================
# LIVE ANALYTICS UPDATE
# =========================
def update_analytics():

    avg_response = 0

    if response_times:
        avg_response = (
            sum(response_times)
            / len(response_times)
        )

    analytics_text = f'''
FPS: {current_fps}

Commands Used: {total_commands}

Gestures Used: {total_gestures}

Avg Response:
{avg_response:.2f}s
'''

    analytics_label.config(
        text=analytics_text
    )

    root.after(1000, update_analytics)


update_analytics()

root.mainloop()

