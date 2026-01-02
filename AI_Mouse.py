import customtkinter as ctk
import cv2
import mediapipe as mp
import pyautogui
import numpy as np
from PIL import Image
import time
from collections import deque

# MediaPipe හි අභ්‍යන්තර කොටස් කෙලින්ම Import කිරීම (EXE වලදී එන Error එක වැළැක්වීමට)
from mediapipe.python.solutions import hands as mp_hands
from mediapipe.python.solutions import drawing_utils as mp_draw

# --- CONFIGURATION ---
pyautogui.PAUSE = 0
pyautogui.FAILSAFE = False
SCREEN_W, SCREEN_H = pyautogui.size()

class BatMotionMouse(ctk.CTk):
    def __init__(self):
        super().__init__()

        # --- WINDOW CONFIG ---
        self.title("BAT_MOTION_Mouse 🦇 - Ultimate Fixed Edition")
        self.geometry("1100x750")
        ctk.set_appearance_mode("Dark")
        
        # Stability & Motion Parameters
        self.p_loc_x, self.p_loc_y = 0, 0
        self.smoothening = 8  # මවුස් එක වඩාත් සිනිඳු කිරීමට අගය වැඩි කරන ලදී
        self.sensitivity = 2.8 
        self.running = False
        
        # Anti-Vibrate Buffer
        self.smooth_buffer_x = deque(maxlen=10) 
        self.smooth_buffer_y = deque(maxlen=10)
        
        self.last_click_time = 0

        # --- AI ENGINE SETUP (FIXED FOR EXE) ---
        self.mp_hands = mp_hands
        self.hands = self.mp_hands.Hands(
            static_image_mode=False,
            max_num_hands=1,
            model_complexity=0, 
            min_detection_confidence=0.7,
            min_tracking_confidence=0.7
        )
        self.mp_draw = mp_draw

        self.setup_ui()

    def setup_ui(self):
        self.grid_columnconfigure(0, weight=2)
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # 1. Camera Frame
        self.cam_frame = ctk.CTkFrame(self, corner_radius=20, border_width=2, border_color="#00d1ff")
        self.cam_frame.grid(row=0, column=0, padx=20, pady=20, sticky="nsew")

        self.video_lbl = ctk.CTkLabel(self.cam_frame, text="BAT_MOTION READY", font=("Impact", 30))
        self.video_lbl.pack(expand=True, fill="both", padx=10, pady=10)

        # 2. Control Panel
        self.side_panel = ctk.CTkFrame(self, corner_radius=20, fg_color="#121212")
        self.side_panel.grid(row=0, column=1, padx=20, pady=20, sticky="nsew")

        ctk.CTkLabel(self.side_panel, text="BAT_MOTION PRO", font=("Impact", 28), text_color="#00ff88").pack(pady=20)

        info = (
            "SYSTEM STATUS: OPTIMIZED\n"
            "--------------------------\n"
            "• ERROR FIX: MediaPipe Solutions Fixed\n"
            "• STABILITY: Ultra-Smooth Active\n"
            "• CLICK: Thumb-Index Pinch\n"
            "• DOUBLE CLICK: Fast Double Pinch"
        )
        ctk.CTkLabel(self.side_panel, text=info, justify="left", font=("Segoe UI", 13), text_color="#bbbbbb").pack(pady=10, padx=20)

        self.btn_toggle = ctk.CTkButton(self.side_panel, text="START ENGINE", height=55, width=220,
                                       fg_color="#00d1ff", hover_color="#0099ff", text_color="black",
                                       font=("Impact", 18), command=self.toggle_engine)
        self.btn_toggle.pack(pady=30)

        self.btn_exit = ctk.CTkButton(self.side_panel, text="CLOSE APP", height=40, width=150,
                                     fg_color="#333333", command=self.destroy)
        self.btn_exit.pack(pady=10)

        self.status_bar = ctk.CTkLabel(self.side_panel, text="ENGINE STATUS: STANDBY", text_color="yellow")
        self.status_bar.pack(side="bottom", pady=20)

    def universal_magnetic_snap(self, mx, my):
        snap_range = 85
        for widget in [self.btn_toggle, self.btn_exit]:
            try:
                wx = widget.winfo_rootx() + (widget.winfo_width() // 2)
                wy = widget.winfo_rooty() + (widget.winfo_height() // 2)
                if np.hypot(mx - wx, my - wy) < snap_range:
                    return wx, wy
            except: continue
        return mx, my

    def toggle_engine(self):
        if not self.running:
            self.cap = cv2.VideoCapture(0)
            if not self.cap.isOpened():
                self.status_bar.configure(text="ERROR: NO CAMERA", text_color="red")
                return
            self.running = True
            self.btn_toggle.configure(text="STOP ENGINE", fg_color="#ff1744")
            self.status_bar.configure(text="ENGINE STATUS: ACTIVE", text_color="#00ff88")
            self.process_loop()
        else:
            self.running = False
            if hasattr(self, 'cap'): self.cap.release()
            self.btn_toggle.configure(text="START ENGINE", fg_color="#00d1ff")
            self.status_bar.configure(text="ENGINE STATUS: STANDBY", text_color="yellow")

    def process_loop(self):
        if not self.running: return
        ret, frame = self.cap.read()
        if not ret: return

        frame = cv2.flip(frame, 1)
        h, w, _ = frame.shape
        rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
        results = self.hands.process(rgb)

        if results.multi_hand_landmarks:
            for hand_lms in results.multi_hand_landmarks:
                idx = hand_lms.landmark[8]
                thumb = hand_lms.landmark[4]
                
                # 1. Sensitivity Interpolation
                raw_x = np.interp(idx.x, (0.5 - (0.4/self.sensitivity), 0.5 + (0.4/self.sensitivity)), (0, SCREEN_W))
                raw_y = np.interp(idx.y, (0.5 - (0.4/self.sensitivity), 0.5 + (0.4/self.sensitivity)), (0, SCREEN_H))

                # 2. Moving Average Filtering (Smoothing)
                self.smooth_buffer_x.append(raw_x)
                self.smooth_buffer_y.append(raw_y)
                avg_x = sum(self.smooth_buffer_x) / len(self.smooth_buffer_x)
                avg_y = sum(self.smooth_buffer_y) / len(self.smooth_buffer_y)

                # 3. Smoothening calculation
                c_loc_x = self.p_loc_x + (avg_x - self.p_loc_x) / self.smoothening
                c_loc_y = self.p_loc_y + (avg_y - self.p_loc_y) / self.smoothening

                # 4. Final Position with Magnetic Snap
                fx, fy = self.universal_magnetic_snap(c_loc_x, c_loc_y)
                
                # Deadzone Logic to prevent micro-jitter
                if np.hypot(fx - self.p_loc_x, fy - self.p_loc_y) > 2.0:
                    pyautogui.moveTo(fx, fy)
                
                self.p_loc_x, self.p_loc_y = c_loc_x, c_loc_y

                # --- CLICK LOGIC ---
                dist = np.hypot(idx.x - thumb.x, idx.y - thumb.y)
                if dist < 0.035:
                    curr = time.time()
                    if curr - self.last_click_time < 0.35:
                        pyautogui.doubleClick()
                        time.sleep(0.2)
                    else:
                        pyautogui.click()
                    self.last_click_time = curr
                    time.sleep(0.1)

                self.mp_draw.draw_landmarks(frame, hand_lms, self.mp_hands.HAND_CONNECTIONS)

        img = Image.fromarray(cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
        ctk_img = ctk.CTkImage(light_image=img, dark_image=img, size=(640, 480))
        self.video_lbl.configure(image=ctk_img, text="")
        self.after(1, self.process_loop)

if __name__ == "__main__":
    app = BatMotionMouse()
    app.mainloop() 
    