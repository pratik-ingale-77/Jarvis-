
import tkinter as tk
import math
import random
import time


class JarvisArcReactor:

    def __init__(self, root):

        self.root = root
        self.root.title("JARVIS - ARC REACTOR")
        self.root.geometry("560x620")
        self.root.configure(bg="#020812")
        self.root.resizable(False, False)

        self.root.attributes("-topmost", True)
        self.root.overrideredirect(True)

        self.width = 560
        self.height = 620

        self.center_x = 280
        self.center_y = 280

        self.angle = 0
        self.pulse = 0
        self.running = True

        self.canvas = tk.Canvas(
            root,
            width=self.width,
            height=self.height,
            bg="#020812",
            highlightthickness=0
        )

        self.canvas.pack(fill="both", expand=True)

        self.draw_background()

        self.draw_interface()

        self.animate()

        self.root.bind("<Escape>", lambda e: self.close())

    # ----------------------------------
    # BACKGROUND
    # ----------------------------------

    def draw_background(self):

        self.canvas.create_rectangle(
            0, 0, 560, 620,
            fill="#020812",
            outline=""
        )

        # Background grid

        for x in range(0, 560, 40):

            self.canvas.create_line(
                x, 0, x, 620,
                fill="#071525"
            )

        for y in range(0, 620, 40):

            self.canvas.create_line(
                0, y, 560, y,
                fill="#071525"
            )

        # Decorative corner lines

        self.canvas.create_line(
            25, 30, 100, 30,
            fill="#087fa5",
            width=2
        )

        self.canvas.create_line(
            25, 30, 25, 100,
            fill="#087fa5",
            width=2
        )

        self.canvas.create_line(
            535, 30, 460, 30,
            fill="#087fa5",
            width=2
        )

        self.canvas.create_line(
            535, 30, 535, 100,
            fill="#087fa5",
            width=2
        )

    # ----------------------------------
    # TRIANGLE POINTS
    # ----------------------------------

    def triangle_points(self, radius, rotation=0):

        points = []

        for i in range(3):

            angle = math.radians(
                90 + i * 120 + rotation
            )

            x = self.center_x + radius * math.cos(angle)
            y = self.center_y + radius * math.sin(angle)

            points.extend([x, y])

        return points

    # ----------------------------------
    # DRAW REACTOR
    # ----------------------------------

    def draw_interface(self):

        c = self.canvas

        x = self.center_x
        y = self.center_y

        # Outer reactor glow

        for radius, color in [
            (185, "#061b2b"),
            (175, "#08283b"),
            (165, "#0a3449")
        ]:

            c.create_oval(
                x-radius, y-radius,
                x+radius, y+radius,
                outline=color,
                width=3
            )

        # Main circular rings

        for radius in [155, 145, 132, 115]:

            c.create_oval(
                x-radius, y-radius,
                x+radius, y+radius,
                outline="#087da8",
                width=2,
                tags="static"
            )

        # Reactor radial markings

        for i in range(36):

            angle = math.radians(i * 10)

            outer = 158
            inner = 145 if i % 3 == 0 else 151

            x1 = x + inner * math.cos(angle)
            y1 = y + inner * math.sin(angle)

            x2 = x + outer * math.cos(angle)
            y2 = y + outer * math.sin(angle)

            c.create_line(
                x1, y1, x2, y2,
                fill="#12a8d5" if i % 3 == 0 else "#07506d",
                width=2
            )

        # Inner energy circle

        c.create_oval(
            x-105, y-105,
            x+105, y+105,
            outline="#13b8ed",
            width=3
        )

        c.create_oval(
            x-95, y-95,
            x+95, y+95,
            outline="#075c85",
            width=2
        )

        # Inverted triangle outlines

        for radius in [90, 82, 72]:

            c.create_polygon(
                self.triangle_points(radius),
                outline="#11c9ff",
                fill="",
                width=3
            )

        # Inner triangle glow layers

        c.create_polygon(
            self.triangle_points(60),
            fill="#07334a",
            outline="#19cfff",
            width=3
        )

        c.create_polygon(
            self.triangle_points(43),
            fill="#08769b",
            outline="#8aeaff",
            width=2
        )

        # Bright central core

        c.create_oval(
            x-15, y-15,
            x+15, y+15,
            fill="#b8f6ff",
            outline="#ffffff",
            width=2
        )

        # Energy connection points

        for i in range(3):

            angle = math.radians(90 + i * 120)

            px = x + 115 * math.cos(angle)
            py = y + 115 * math.sin(angle)

            c.create_oval(
                px-7, py-7,
                px+7, py+7,
                fill="#18cfff",
                outline="#b6f6ff",
                width=2
            )

        # Top title

        c.create_text(
            280, 55,
            text="J.A.R.V.I.S",
            fill="#b5f3ff",
            font=("Arial", 25, "bold")
        )

        c.create_text(
            280, 85,
            text="ARC REACTOR SYSTEM",
            fill="#13b8ed",
            font=("Arial", 10, "bold")
        )

        # Bottom information

        c.create_text(
            280, 495,
            text="NEURAL CORE // ONLINE",
            fill="#38dfff",
            font=("Arial", 13, "bold"),
            tags="status"
        )

        c.create_text(
            280, 520,
            text="AGENT ROUTER  //  READY",
            fill="#087da8",
            font=("Arial", 9),
        )

        c.create_text(
            280, 550,
            text="ON-DEVICE SYSTEM  //  READY",
            fill="#13b8ed",
            font=("Arial", 9)
        )

        c.create_text(
            280, 585,
            text="PRESS ESC TO DISMISS",
            fill="#315d73",
            font=("Arial", 8)
        )

    # ----------------------------------
    # ANIMATION
    # ----------------------------------

    def animate(self):

        if not self.running:
            return

        c = self.canvas

        c.delete("animated")

        self.angle += 2
        self.pulse += 0.12

        x = self.center_x
        y = self.center_y

        # Rotating outer energy ring

        for i in range(3):

            angle = self.angle + i * 120

            rad = math.radians(angle)

            px = x + 155 * math.cos(rad)
            py = y + 155 * math.sin(rad)

            c.create_oval(
                px-5, py-5,
                px+5, py+5,
                fill="#a6f5ff",
                outline="#16cfff",
                width=2,
                tags="animated"
            )

        # Rotating triangle outline

        c.create_polygon(
            self.triangle_points(88, self.angle * 0.35),
            outline="#20d8ff",
            fill="",
            width=2,
            tags="animated"
        )

        # Pulsating core

        glow = 16 + 4 * math.sin(self.pulse)

        c.create_oval(
            x-glow, y-glow,
            x+glow, y+glow,
            fill="#75eaff",
            outline="#ffffff",
            width=2,
            tags="animated"
        )

        # Moving energy particles

        for i in range(12):

            angle = math.radians(
                self.angle * 1.5 + i * 30
            )

            radius = 125 + 8 * math.sin(
                self.pulse + i
            )

            px = x + radius * math.cos(angle)
            py = y + radius * math.sin(angle)

            c.create_oval(
                px-2, py-2,
                px+2, py+2,
                fill="#66eaff",
                outline="",
                tags="animated"
            )

        # Scanning HUD beam
        self.scan_y += 2.4
        if self.scan_y > 465:
            self.scan_y = 112

        c.create_line(
            62, self.scan_y, 498, self.scan_y,
            fill="#0b5270",
            width=2,
            tags="animated"
        )
        c.create_line(
            190, self.scan_y, 370, self.scan_y,
            fill="#4de5ff",
            width=2,
            tags="animated"
        )

        # Tiny live telemetry marks
        c.create_text(
            58, 465,
            text="SYS 01",
            fill="#087da8",
            font=("Consolas", 7),
            tags="animated"
        )
        c.create_text(
            502, 465,
            text="AI LINK",
            fill="#087da8",
            font=("Consolas", 7),
            tags="animated"
        )

        self.root.after(30, self.animate)

    # ----------------------------------
    # CLOSE
    # ----------------------------------

    def close(self):

        self.running = False
        self.root.destroy()


# ======================================
# START ARC REACTOR
# ======================================

if __name__ == "__main__":

    root = tk.Tk()

    app = JarvisArcReactor(root)

    root.mainloop()
