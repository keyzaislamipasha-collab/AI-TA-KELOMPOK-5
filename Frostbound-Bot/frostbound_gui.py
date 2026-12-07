
import tkinter as tk
from tkinter import ttk, filedialog, messagebox
import threading
import time
import queue

import cv2
import numpy as np
import pyautogui
import mss


MONSTERS = [
    "Frostbound 2/2 HP",
    "Frostbound 4/4 HP",
    "Special Frostbound 4/12 HP"
]


class FrostboundBot:

    def __init__(self, app):
        self.app = app

        self.templates = {}
        self.running = False
        self.stop_event = threading.Event()

        self.attack_delay = 1.1
        self.sensitivity = 0.20
        self.threshold = 0.60
        self.close_ratio = 0.20

        self.last_attack = 0
        self.last_message = 0

    def load_template(self, name, path):
        image = cv2.imread(path, cv2.IMREAD_GRAYSCALE)

        if image is None:
            raise ValueError("Gambar tidak dapat dibaca.")

        self.templates[name] = image

    def detect(self, frame):
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)

        best = None
        best_score = 0

        scales = [
            0.50, 0.60, 0.70, 0.80,
            0.90, 1.00, 1.10, 1.20
        ]

        for name, template in self.templates.items():

            for scale in scales:
                width = int(template.shape[1] * scale)
                height = int(template.shape[0] * scale)

                if width < 10 or height < 10:
                    continue

                if width > gray.shape[1] or height > gray.shape[0]:
                    continue

                resized = cv2.resize(template, (width, height))

                result = cv2.matchTemplate(
                    gray,
                    resized,
                    cv2.TM_CCOEFF_NORMED
                )

                _, score, _, location = cv2.minMaxLoc(result)

                if np.isfinite(score) and score > best_score:
                    best_score = score

                    best = {
                        "name": name,
                        "score": float(score),
                        "x": location[0],
                        "y": location[1],
                        "w": width,
                        "h": height
                    }

        if best and best["score"] >= self.threshold:
            return best

        return None

    def release_keys(self):
        for key in ["w", "a", "d"]:
            try:
                pyautogui.keyUp(key)
            except Exception:
                pass

    def chase(self, target, screen_width):
        center_x = target["x"] + target["w"] // 2
        screen_center = screen_width // 2

        difference = center_x - screen_center

        # Arahkan kamera ke monster
        if abs(difference) > 25:
            movement = int(difference * self.sensitivity)
            movement = max(-30, min(30, movement))

            pyautogui.moveRel(
                movement,
                0,
                duration=0
            )

        # Berjalan menuju monster
        pyautogui.keyDown("w")

    def attack(self, target):
        now = time.time()

        if now - self.last_attack >= self.attack_delay:
            pyautogui.keyUp("w")
            pyautogui.click(button="left")

            self.last_attack = now

            self.app.log(
                "Menyerang " + target["name"]
            )

    def run(self):
        self.app.set_status("Bot berjalan")
        self.app.log("Bot mulai mencari monster.")

        try:
            with mss.mss() as screen:
                monitor = screen.monitors[1]

                while not self.stop_event.is_set():

                    screenshot = np.array(screen.grab(monitor))

                    frame = cv2.cvtColor(
                        screenshot,
                        cv2.COLOR_BGRA2BGR
                    )

                    target = self.detect(frame)

                    if target:
                        now = time.time()

                        if now - self.last_message >= 2:
                            self.app.log(
                                "Monster terdeteksi: "
                                + target["name"]
                                + " | Akurasi: "
                                + str(round(target["score"] * 100))
                                + "%"
                            )

                            self.last_message = now

                        screen_height = monitor["height"]
                        screen_width = monitor["width"]

                        monster_size = target["h"] / screen_height

                        center_x = target["x"] + target["w"] // 2
                        center_difference = abs(
                            center_x - screen_width // 2
                        )

                        if (
                            monster_size >= self.close_ratio
                            and center_difference <= 70
                        ):
                            self.release_keys()
                            self.attack(target)

                        else:
                            self.chase(target, screen_width)

                    else:
                        self.release_keys()

                        if time.time() - self.last_message >= 3:
                            self.app.log(
                                "Monster belum terdeteksi. "
                                "Periksa gambar template dan tampilan game."
                            )
                            self.last_message = time.time()

                    time.sleep(0.08)

        except Exception as error:
            self.app.log("ERROR: " + str(error))

        finally:
            self.release_keys()
            self.running = False

            self.app.set_status("Bot berhenti")
            self.app.set_buttons(False)
            self.app.log("Bot dihentikan.")

    def start(self):
        if self.running:
            return

        if len(self.templates) != 3:
            messagebox.showwarning(
                "Gambar belum lengkap",
                "Pilih ketiga gambar monster terlebih dahulu."
            )
            return

        self.stop_event.clear()
        self.last_attack = 0
        self.last_message = 0
        self.running = True

        self.app.set_buttons(True)

        threading.Thread(
            target=self.run,
            daemon=True
        ).start()

    def stop(self):
        if self.running:
            self.stop_event.set()
            self.release_keys()
            self.app.set_status("Menghentikan bot...")


class Application:

    def __init__(self, root):
        self.root = root

        self.root.title("Frostbound Auto Hunter")
        self.root.geometry("580x680")
        self.root.minsize(500, 550)

        self.bot = FrostboundBot(self)
        self.log_queue = queue.Queue()

        self.paths = {
            name: tk.StringVar()
            for name in MONSTERS
        }

        self.create_interface()

        self.root.after(150, self.process_logs)
        self.root.protocol("WM_DELETE_WINDOW", self.close)

    def create_interface(self):

        # Grid utama: area isi dan area tombol
        self.root.grid_rowconfigure(0, weight=1)
        self.root.grid_rowconfigure(1, weight=0)
        self.root.grid_columnconfigure(0, weight=1)

        # Area isi yang dapat digulir
        content = ttk.Frame(self.root)
        content.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=8,
            pady=(8, 3)
        )

        content.grid_rowconfigure(0, weight=1)
        content.grid_columnconfigure(0, weight=1)

        canvas = tk.Canvas(
            content,
            highlightthickness=0
        )

        scrollbar = ttk.Scrollbar(
            content,
            orient="vertical",
            command=canvas.yview
        )

        canvas.configure(yscrollcommand=scrollbar.set)

        canvas.grid(row=0, column=0, sticky="nsew")
        scrollbar.grid(row=0, column=1, sticky="ns")

        inner = ttk.Frame(canvas, padding=10)

        window_id = canvas.create_window(
            (0, 0),
            window=inner,
            anchor="nw"
        )

        inner.bind(
            "<Configure>",
            lambda event: canvas.configure(
                scrollregion=canvas.bbox("all")
            )
        )

        canvas.bind(
            "<Configure>",
            lambda event: canvas.itemconfigure(
                window_id,
                width=event.width
            )
        )

        # Judul
        ttk.Label(
            inner,
            text="FROSTBOUND AUTO HUNTER",
            font=("Arial", 17, "bold")
        ).pack(pady=8)

        ttk.Label(
            inner,
            text="Pengaturan gambar monster"
        ).pack(pady=4)

        # Pilihan gambar monster
        for name in MONSTERS:
            frame = ttk.LabelFrame(
                inner,
                text=name,
                padding=7
            )

            frame.pack(fill="x", pady=5)

            ttk.Entry(
                frame,
                textvariable=self.paths[name],
                state="readonly"
            ).pack(
                side="left",
                fill="x",
                expand=True,
                padx=4
            )

            ttk.Button(
                frame,
                text="Pilih",
                command=lambda n=name: self.browse(n)
            ).pack(side="right")

        # Pengaturan bot
        settings = ttk.LabelFrame(
            inner,
            text="Pengaturan Bot",
            padding=8
        )

        settings.pack(fill="x", pady=8)

        self.add_slider(
            settings,
            "Jeda serangan",
            0.2, 3.0, 1.1,
            "attack_delay"
        )

        self.add_slider(
            settings,
            "Sensitivitas kamera",
            0.05, 0.40, 0.20,
            "sensitivity"
        )

        self.add_slider(
            settings,
            "Kepekaan deteksi",
            0.40, 0.95, 0.60,
            "threshold"
        )

        self.add_slider(
            settings,
            "Jarak mulai menyerang",
            0.10, 0.40, 0.20,
            "close_ratio"
        )

        # Status
        self.status_label = ttk.Label(
            inner,
            text="Status: Siap",
            font=("Arial", 11, "bold")
        )

        self.status_label.pack(pady=8)

        # Log
        log_frame = ttk.LabelFrame(
            inner,
            text="Log Aktivitas",
            padding=5
        )

        log_frame.pack(fill="both", expand=True, pady=5)

        self.log_box = tk.Text(
            log_frame,
            height=8,
            font=("Consolas", 9),
            state="disabled"
        )

        self.log_box.pack(fill="both", expand=True)

        # =================================
        # TOMBOL TETAP DI BAGIAN BAWAH
        # =================================

        button_frame = tk.Frame(
            self.root,
            bg="#eeeeee",
            height=75
        )

        button_frame.grid(
            row=1,
            column=0,
            sticky="ew",
            padx=8,
            pady=(3, 8)
        )

        button_frame.grid_propagate(False)

        button_frame.grid_columnconfigure(0, weight=1)
        button_frame.grid_columnconfigure(1, weight=1)

        self.start_button = tk.Button(
            button_frame,
            text="▶ START",
            bg="#198754",
            fg="white",
            font=("Arial", 13, "bold"),
            command=self.start
        )

        self.start_button.grid(
            row=0,
            column=0,
            sticky="nsew",
            padx=5,
            pady=7
        )

        self.stop_button = tk.Button(
            button_frame,
            text="■ STOP",
            bg="#dc3545",
            fg="white",
            font=("Arial", 13, "bold"),
            state="disabled",
            command=self.stop
        )

        self.stop_button.grid(
            row=0,
            column=1,
            sticky="nsew",
            padx=5,
            pady=7
        )

    def add_slider(
        self,
        parent,
        label,
        minimum,
        maximum,
        initial,
        setting
    ):

        ttk.Label(
            parent,
            text=label
        ).pack(anchor="w")

        scale = tk.Scale(
            parent,
            from_=minimum,
            to=maximum,
            resolution=0.01,
            orient="horizontal",
            command=lambda value: setattr(
                self.bot,
                setting,
                float(value)
            )
        )

        scale.set(initial)
        scale.pack(fill="x")

        setattr(self.bot, setting, initial)

    def browse(self, name):
        path = filedialog.askopenfilename(
            title="Pilih gambar " + name,
            filetypes=[
                ("File gambar", "*.png *.jpg *.jpeg")
            ]
        )

        if path:
            try:
                self.bot.load_template(name, path)
                self.paths[name].set(path)
                self.log("Gambar berhasil dimuat: " + name)

            except Exception as error:
                messagebox.showerror("Error", str(error))

    def start(self):
        self.bot.start()

    def stop(self):
        self.bot.stop()

    def set_buttons(self, running):
        def update():
            if running:
                self.start_button.config(
                    state="disabled",
                    text="BOT BERJALAN"
                )

                self.stop_button.config(
                    state="normal"
                )

            else:
                self.start_button.config(
                    state="normal",
                    text="▶ START"
                )

                self.stop_button.config(
                    state="disabled"
                )

        self.root.after(0, update)

    def set_status(self, status):
        self.root.after(
            0,
            lambda: self.status_label.config(
                text="Status: " + status
            )
        )

    def log(self, message):
        self.log_queue.put(message)

    def process_logs(self):
        try:
            while True:
                message = self.log_queue.get_nowait()

                self.log_box.config(state="normal")
                self.log_box.insert("end", message + "\n")
                self.log_box.see("end")
                self.log_box.config(state="disabled")

        except queue.Empty:
            pass

        if self.root.winfo_exists():
            self.root.after(150, self.process_logs)

    def close(self):
        self.bot.stop_event.set()
        self.bot.release_keys()
        self.root.destroy()


if __name__ == "__main__":

    pyautogui.FAILSAFE = True

    root = tk.Tk()
    app = Application(root)

    root.mainloop()
