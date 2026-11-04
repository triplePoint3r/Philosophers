#!/usr/bin/env python3
"""
philo_table.py - desktop visualizer for the 42 Philosophers project.

It runs YOUR real ./philo executable and draws whatever it prints: a top-down
view of a round table, philosophers eating / sleeping / thinking, forks moving
between the table and their hands, and a hunger ring on every plate.
Nothing is simulated here. Every picture comes from a line of philo's output.

Usage:
    python3 philo_table.py ./philo 5 800 200 200
    python3 philo_table.py ./philo 5 800 200 200 7

Needs only the Python standard library (tkinter ships with Python; on Debian or
Ubuntu install it with:  sudo apt install python3-tk).

Keys:  Space = pause / resume    R = restart the program    Esc = quit
"""

import argparse
import colorsys
import math
import os
import queue
import re
import shlex
import subprocess
import sys
import threading
import time

EVENT_RE = re.compile(
    r"^\s*(\d+)\s+(\d+)\s+(has taken a fork|is eating|is sleeping|is thinking|died)\s*$"
)

NAMES = [
    "Socrates", "Plato", "Aristotle", "Kant", "Hume", "Nietzsche", "Descartes",
    "Spinoza", "Locke", "Hegel", "Sartre", "Camus", "Arendt", "Confucius",
    "Laozi", "Avicenna", "Averroes", "Epicurus", "Zeno", "Seneca", "Rousseau",
    "Voltaire", "Mill", "Russell", "Hobbes", "Leibniz", "Pascal", "Kierkegaard",
    "Marx", "Beauvoir", "Wittgenstein", "Heidegger",
]
SKIN = ["#f1c9a5", "#e0ac82", "#c68863", "#a66a45", "#7d4b30"]
HAIR = ["#2a1d17", "#4a3222", "#8a5a2b", "#c9a45c", "#d9d9de", "#1a1a22"]

BG, PANEL, INK, DIM, LINE = "#0e121a", "#161b27", "#e8ebf2", "#8e97ab", "#2a3244"
FLOOR, RUG, RUGLINE = "#0a0d14", "#111621", "#222a3a"
WOOD, WOODEDGE = "#8c5e3a", "#593922"
PLATE, PLATEIN, FOOD = "#e9e7dc", "#cac9be", "#f0a04b"
SILVER, GOLD, CHAIR = "#cfd5e0", "#e8b95b", "#293246"
STATE_COLOR = {
    "WAITING": "#7d879c", "THINKING": "#5aa9ff", "HUNGRY": "#f2b441",
    "EATING": "#3ed598", "SLEEPING": "#a78bfa", "DEAD": "#ff5468",
}
MSG_COLOR = {
    "has taken a fork": STATE_COLOR["HUNGRY"], "is eating": STATE_COLOR["EATING"],
    "is sleeping": STATE_COLOR["SLEEPING"], "is thinking": STATE_COLOR["THINKING"],
    "died": STATE_COLOR["DEAD"],
}


# --------------------------------------------------------------------------
# Small helpers
# --------------------------------------------------------------------------
def clamp(v, a, b):
    return max(a, min(b, v))


def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def mix(c1, c2, t):
    a, b = hex_rgb(c1), hex_rgb(c2)
    return "#%02x%02x%02x" % tuple(int(round(a[i] + (b[i] - a[i]) * t)) for i in range(3))


def hsl_hex(h, s, l):
    r, g, b = colorsys.hls_to_rgb((h % 360) / 360.0, l, s)
    return "#%02x%02x%02x" % (int(r * 255), int(g * 255), int(b * 255))


def parse_params(args):
    """Turn the philo arguments into numbers; None when they are unusable."""
    try:
        v = [int(a) for a in args]
    except ValueError:
        return None
    if len(v) not in (4, 5) or not 1 <= v[0] <= 32 or min(v) < 0:
        return None
    return {"n": v[0], "die": max(1, v[1]), "eat": max(1, v[2]),
            "sleep": max(1, v[3]), "meals": v[4] if len(v) == 5 else 0}


def fork_order(i, n):
    """Same order as routine.c: even ids take right first, odd ids take left first."""
    left, right = i, (i + 1) % n
    return (right, left) if (i + 1) % 2 == 0 else (left, right)


# --------------------------------------------------------------------------
# Process runner: starts ./philo and forwards every output line to a queue
# --------------------------------------------------------------------------
class Runner:
    def __init__(self, cmd, out_queue, gen):
        self.cmd, self.q, self.gen = cmd, out_queue, gen
        self.proc = None
        self.stopped = False

    def start(self):
        threading.Thread(target=self._run, daemon=True).start()

    def stop(self):
        self.stopped = True
        try:
            if self.proc and self.proc.poll() is None:
                self.proc.terminate()
        except OSError:
            pass

    def _put(self, kind, payload=None):
        self.q.put((self.gen, kind, payload))

    def _run(self):
        try:
            if os.name == "posix":
                # A pty makes philo's printf line-buffered, so lines arrive live.
                import pty
                master, slave = pty.openpty()
                self.proc = subprocess.Popen(
                    self.cmd, stdin=subprocess.DEVNULL, stdout=slave,
                    stderr=slave, close_fds=True)
                os.close(slave)
                buf = b""
                while True:
                    try:
                        data = os.read(master, 4096)
                    except OSError:
                        break
                    if not data:
                        break
                    buf += data
                    while b"\n" in buf:
                        line, buf = buf.split(b"\n", 1)
                        self._put("line", line.decode("utf-8", "replace").rstrip("\r"))
                if buf:
                    self._put("line", buf.decode("utf-8", "replace").rstrip("\r"))
                os.close(master)
            else:
                self.proc = subprocess.Popen(
                    self.cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                    text=True, bufsize=1, errors="replace")
                for line in self.proc.stdout:
                    self._put("line", line.rstrip("\r\n"))
            self._put("exit", self.proc.wait())
        except FileNotFoundError:
            self._put("fatal", "Cannot execute: " + self.cmd[0])
        except Exception as exc:  # noqa: BLE001
            self._put("fatal", str(exc))


# --------------------------------------------------------------------------
# Engine: turns philo's output lines into the state of every philosopher
# --------------------------------------------------------------------------
class Engine:
    def __init__(self, params):
        self.P = params
        self.reset()

    def reset(self):
        n = self.P["n"]
        self.ph = [{"i": i, "s": "WAITING", "since": 0, "last": 0, "meals": 0, "held": []}
                   for i in range(n)]
        self.dead = 0
        self.dead_at = 0
        self.events = 0
        self.log = []
        self.exited = None   # exit code once the program ends
        self.fatal = None
        self.anchor_ts = 0
        self.anchor_mono = time.monotonic()
        self.T = 0.0
        self.frozen = False

    def handle_line(self, line):
        """Returns (ts, id, msg) for an event line, otherwise None."""
        m = EVENT_RE.match(line)
        if not m:
            return None
        ts, pid, msg = int(m.group(1)), int(m.group(2)), m.group(3)
        if not 1 <= pid <= self.P["n"]:
            return None
        n = self.P["n"]
        p = self.ph[pid - 1]
        if msg == "has taken a fork":
            o = fork_order(p["i"], n)
            f = o[min(len(p["held"]), 1)]
            p["held"].append(f)
            p["held"] = p["held"][-2:]
            if p["s"] != "EATING":
                p["s"] = "HUNGRY"
            p["since"] = ts
        elif msg == "is eating":
            p["s"], p["last"], p["since"] = "EATING", ts, ts
            p["meals"] += 1
        elif msg == "is sleeping":
            p["s"], p["held"], p["since"] = "SLEEPING", [], ts
        elif msg == "is thinking":
            p["s"], p["held"], p["since"] = "THINKING", [], ts
        elif msg == "died":
            p["s"], p["since"] = "DEAD", ts
            self.dead, self.dead_at = pid, ts
            self.frozen = True
        self.events += 1
        self.anchor_ts, self.anchor_mono = ts, time.monotonic()
        return ts, pid, msg

    def tick_clock(self, now):
        """Smooth clock between events: last event time plus real time since."""
        if self.frozen or self.exited is not None:
            return self.T
        self.T = max(self.T, self.anchor_ts + (now - self.anchor_mono) * 1000.0)
        return self.T

    def verdict(self, paused):
        if self.fatal:
            return self.fatal, "DEAD"
        if self.dead:
            nm = NAMES[self.dead - 1]
            return "%s (P%d) died at %d ms" % (nm, self.dead, self.dead_at), "DEAD"
        if self.exited is not None:
            if self.P["meals"] and self.exited == 0 and self.events:
                return "Everyone ate %d times" % self.P["meals"], "EATING"
            return "Program exited (code %s)" % self.exited, "WAITING"
        return ("Paused" if paused else "Running"), "THINKING"


# --------------------------------------------------------------------------
# GUI
# --------------------------------------------------------------------------
class App:
    def __init__(self, tk, tkfont, root, cmd, params, auto_quit=None):
        self.tk, self.root, self.cmd = tk, root, cmd
        self.P = params
        self.n = params["n"]
        self.eng = Engine(params)
        self.q = queue.Queue()
        self.gen = 0
        self.runner = None
        self.paused = False
        self.held_lines = []
        self.anim = 0.0
        self.last_frame = time.monotonic()
        self.fork_viz = []
        self.fam = tkfont.nametofont("TkDefaultFont").actual()["family"]
        self.mono = tkfont.nametofont("TkFixedFont").actual()["family"]

        root.title("Philo Table  -  " + " ".join(shlex.quote(c) for c in cmd))
        root.configure(bg=BG)
        root.geometry("1180x760")
        root.minsize(900, 600)

        body = tk.Frame(root, bg=BG)
        body.pack(fill="both", expand=True, padx=14, pady=14)
        self.cv = tk.Canvas(body, bg=FLOOR, highlightthickness=1,
                            highlightbackground=LINE)
        self.cv.pack(side="left", fill="both", expand=True)
        rail = tk.Frame(body, bg=BG, width=360)
        rail.pack(side="right", fill="y", padx=(14, 0))
        rail.pack_propagate(False)
        self._build_rail(tk, rail)

        root.bind("<space>", lambda e: self.toggle_pause())
        root.bind("<r>", lambda e: self.restart())
        root.bind("<Escape>", lambda e: self.close())
        root.protocol("WM_DELETE_WINDOW", self.close)
        if auto_quit:
            root.after(int(auto_quit * 1000), self.close)

        self.start_run()
        self.frame()

    # ---- side panel -------------------------------------------------------
    def _build_rail(self, tk, rail):
        def head(text):
            tk.Label(rail, text=text, bg=BG, fg=DIM, anchor="w",
                     font=(self.fam, 9, "bold")).pack(fill="x", pady=(12, 4))

        tk.Label(rail, text="Philo Table", bg=BG, fg=INK, anchor="w",
                 font=(self.fam, 20, "bold")).pack(fill="x")
        tk.Label(rail, text="Everything on screen comes from the output of your philo.",
                 bg=BG, fg=DIM, anchor="w", justify="left", wraplength=340,
                 font=(self.fam, 10)).pack(fill="x")

        head("COMMAND")
        box = tk.Frame(rail, bg=PANEL, highlightthickness=1, highlightbackground=LINE)
        box.pack(fill="x")
        tk.Label(box, text=" ".join(shlex.quote(c) for c in self.cmd), bg=PANEL, fg=INK,
                 anchor="w", justify="left", wraplength=330, padx=8, pady=6,
                 font=(self.mono, 10)).pack(fill="x")

        row = tk.Frame(rail, bg=BG)
        row.pack(fill="x", pady=(10, 0))
        self.btn_pause = tk.Button(row, text="Pause", command=self.toggle_pause, width=9)
        self.btn_pause.pack(side="left")
        tk.Button(row, text="Restart", command=self.restart, width=9).pack(side="left", padx=6)
        tk.Button(row, text="Quit", command=self.close, width=7).pack(side="left")

        head("STATUS")
        vrow = tk.Frame(rail, bg=BG)
        vrow.pack(fill="x")
        self.v_dot = tk.Canvas(vrow, width=14, height=14, bg=BG, highlightthickness=0)
        self.v_dot.pack(side="left")
        self.v_oval = self.v_dot.create_oval(2, 2, 12, 12, fill=STATE_COLOR["THINKING"], outline="")
        self.v_text = tk.Label(vrow, text="Running", bg=BG, fg=INK, anchor="w",
                               font=(self.fam, 12, "bold"))
        self.v_text.pack(side="left", padx=8)

        stats = tk.Frame(rail, bg=BG)
        stats.pack(fill="x", pady=(8, 0))
        self.stat = {}
        for key, label in (("time", "seconds"), ("meals", "meals so far"),
                           ("eating", "eating now"), ("events", "log lines")):
            col = tk.Frame(stats, bg=BG)
            col.pack(side="left", padx=(0, 18))
            val = tk.Label(col, text="0", bg=BG, fg=INK, font=(self.mono, 15, "bold"), anchor="w")
            val.pack(fill="x")
            tk.Label(col, text=label, bg=BG, fg=DIM, font=(self.fam, 9), anchor="w").pack(fill="x")
            self.stat[key] = val

        head("OUTPUT")
        self.log = tk.Text(rail, bg=PANEL, fg=INK, relief="flat", height=10, wrap="none",
                           font=(self.mono, 9), highlightthickness=1,
                           highlightbackground=LINE, state="disabled", padx=8, pady=6)
        self.log.pack(fill="both", expand=True)
        for msg, col in MSG_COLOR.items():
            self.log.tag_configure(msg, foreground=col)
        self.log.tag_configure("raw", foreground=DIM)

        if os.name != "posix":
            tk.Label(rail, text="Windows note: philo's output may arrive in bursts "
                                "because the C program buffers it when piped.",
                     bg=BG, fg=DIM, wraplength=340, justify="left", anchor="w",
                     font=(self.fam, 9)).pack(fill="x", pady=(8, 0))

    # ---- run control ------------------------------------------------------
    def start_run(self):
        self.gen += 1
        self.eng.reset()
        self.held_lines = []
        self.paused = False
        self.btn_pause.config(text="Pause")
        self.log.config(state="normal")
        self.log.delete("1.0", "end")
        self.log.config(state="disabled")
        self.fork_viz = []
        for f in range(self.n):
            a = 2 * math.pi * f / self.n - math.pi / 2 - math.pi / self.n
            self.fork_viz.append([math.cos(a) * 0.84, math.sin(a) * 0.84, a])
        self.runner = Runner(self.cmd, self.q, self.gen)
        self.runner.start()

    def restart(self):
        if self.runner:
            self.runner.stop()
        self.start_run()

    def toggle_pause(self):
        self.paused = not self.paused
        self.btn_pause.config(text="Resume" if self.paused else "Pause")
        if not self.paused:
            held, self.held_lines = self.held_lines, []
            for item in held:
                self.consume(*item)

    def close(self):
        if self.runner:
            self.runner.stop()
        self.root.destroy()

    # ---- incoming data ----------------------------------------------------
    def consume(self, kind, payload):
        if kind == "line":
            ev = self.eng.handle_line(payload)
            self.append_log(payload, ev[2] if ev else None)
        elif kind == "exit":
            self.eng.exited = payload
        elif kind == "fatal":
            self.eng.fatal = payload

    def pump(self):
        while True:
            try:
                gen, kind, payload = self.q.get_nowait()
            except queue.Empty:
                break
            if gen != self.gen:
                continue
            if self.paused:
                self.held_lines.append((kind, payload))
            else:
                self.consume(kind, payload)

    def append_log(self, line, msg):
        self.log.config(state="normal")
        self.log.insert("end", line + "\n", msg or "raw")
        if int(self.log.index("end-1c").split(".")[0]) > 400:
            self.log.delete("1.0", "50.0")
        self.log.see("end")
        self.log.config(state="disabled")

    # ---- frame loop -------------------------------------------------------
    def frame(self):
        now = time.monotonic()
        dt = min(0.05, now - self.last_frame)
        self.last_frame = now
        self.anim += dt
        self.pump()
        if not self.paused:
            self.eng.tick_clock(now)
        else:
            self.eng.anchor_mono = now   # no jump when resuming
            self.eng.anchor_ts = self.eng.T
        try:
            self.draw(dt)
            self.update_hud()
        except self.tk.TclError:
            return   # window was closed
        self.root.after(16, self.frame)

    def update_hud(self):
        e = self.eng
        text, key = e.verdict(self.paused)
        self.v_text.config(text=text)
        self.v_dot.itemconfig(self.v_oval, fill=STATE_COLOR[key])
        self.stat["time"].config(text="%.2f" % (e.T / 1000.0))
        self.stat["meals"].config(text=str(sum(p["meals"] for p in e.ph)))
        self.stat["eating"].config(text=str(sum(1 for p in e.ph if p["s"] == "EATING")))
        self.stat["events"].config(text=str(e.events))

    # ---- drawing ----------------------------------------------------------
    def draw(self, dt):
        c, e, P, n = self.cv, self.eng, self.P, self.n
        c.delete("all")
        W, H = max(c.winfo_width(), 50), max(c.winfo_height(), 50)
        U = min(W, H) / 2 / 2.15
        cx, cy = W / 2, H / 2
        T = e.T

        def oval(x, y, r, **kw):
            return c.create_oval(cx + (x - r) * U, cy + (y - r) * U,
                                 cx + (x + r) * U, cy + (y + r) * U, **kw)

        def ellipse(x, y, rx, ry, ang, fill):
            pts = []
            for k in range(28):
                t = 2 * math.pi * k / 28
                ex, ey = rx * math.cos(t), ry * math.sin(t)
                pts += [cx + (x + ex * math.cos(ang) - ey * math.sin(ang)) * U,
                        cy + (y + ex * math.sin(ang) + ey * math.cos(ang)) * U]
            c.create_polygon(pts, fill=fill, outline="")

        def line(x1, y1, x2, y2, color, w):
            c.create_line(cx + x1 * U, cy + y1 * U, cx + x2 * U, cy + y2 * U,
                          fill=color, width=max(1, w * U), capstyle="round")

        sc = clamp((2 * math.pi * 1.2 / n) / 0.62, 0.3, 1.0)
        ps = clamp((2 * math.pi * 0.64 / n) / 0.5, 0.22, 1.0)
        rp = 1.08 + 0.26 * sc
        Lf = 0.3 * max(ps, 0.5)
        geo = []
        for i in range(n):
            a = 2 * math.pi * i / n - math.pi / 2
            geo.append({"a": a, "ux": math.cos(a), "uy": math.sin(a),
                        "tx": -math.sin(a), "ty": math.cos(a),
                        "px": math.cos(a) * rp, "py": math.sin(a) * rp})

        def at(g, x, y):
            return (g["px"] + g["ux"] * x + g["tx"] * y, g["py"] + g["uy"] * x + g["ty"] * y)

        # rug, chairs, table
        oval(0, 0, 2.08, fill=RUG, outline=RUGLINE, width=2)
        oval(0, 0, 1.9, outline=RUGLINE, width=1)
        for g in geo:
            x, y = at(g, 0.19 * sc, 0)
            oval(x, y, 0.27 * sc, fill=CHAIR, outline="")
        oval(0.03, 0.05, 1.09, fill=mix(FLOOR, "#000000", 0.35), outline="")
        oval(0, 0, 1.065, fill=WOODEDGE, outline="")
        oval(0, 0, 1.0, fill=WOOD, outline="")
        for r in (0.28, 0.48, 0.7, 0.9):
            oval(0, 0, r, outline=mix(WOOD, WOODEDGE, 0.45), width=1)
        oval(0, 0, 0.985, outline=mix(WOOD, GOLD, 0.5), width=1)
        oval(0, 0, 0.2, fill=WOODEDGE, outline="")

        # where each fork should be
        holder = [-1] * n
        for p in e.ph:
            for f in p["held"]:
                if 0 <= f < n and holder[f] < 0:
                    holder[f] = p["i"]
        k = 1 - math.exp(-dt * 16)
        for f in range(n):
            v = self.fork_viz[f]
            if holder[f] < 0:
                a = 2 * math.pi * f / n - math.pi / 2 - math.pi / n
                tx, ty, ta = math.cos(a) * 0.84, math.sin(a) * 0.84, a
            else:
                h = holder[f]
                g = geo[h]
                side = -1 if f == h else 1
                off = 0.25 * ps
                tx = g["ux"] * 0.64 + g["tx"] * side * off
                ty = g["uy"] * 0.64 + g["ty"] * side * off
                ta = g["a"]
                if e.ph[h]["s"] == "EATING" and side > 0:
                    b = 0.5 + 0.5 * math.sin(self.anim * 7 + h * 1.3)
                    mx, my = at(g, -0.25 * sc + Lf * 0.35, 0)
                    tx += (mx - tx) * 0.7 * b
                    ty += (my - ty) * 0.7 * b
            v[0] += (tx - v[0]) * k
            v[1] += (ty - v[1]) * k
            da = math.atan2(math.sin(ta - v[2]), math.cos(ta - v[2]))
            v[2] += da * k

        # plates, food, hunger rings
        for i in range(n):
            g, p = geo[i], e.ph[i]
            px, py, r = g["ux"] * 0.62, g["uy"] * 0.62, 0.17 * ps
            oval(px + 0.01, py + 0.015, r, fill=mix(WOOD, "#000000", 0.35), outline="")
            oval(px, py, r, fill=PLATE, outline="")
            oval(px, py, r * 0.72, fill=PLATEIN, outline="")
            fs = 1.0
            if p["s"] == "EATING":
                fs = 1 - 0.75 * clamp((T - p["since"]) / P["eat"], 0, 1)
            oval(px, py, r * 0.55 * fs, fill=FOOD, outline="")
            oval(px - r * 0.1 * fs, py - r * 0.1 * fs, r * 0.25 * fs, fill=PLATE, outline="")
            frac = 1.0 if p["s"] == "DEAD" else clamp((T - p["last"]) / P["die"], 0, 1)
            rr = r + 0.035 * ps
            wdt = max(2, 0.026 * max(ps, 0.5) * U)
            oval(px, py, rr, outline=mix(WOOD, "#000000", 0.2), width=wdt)
            if frac > 0.002:
                col = STATE_COLOR["DEAD"] if p["s"] == "DEAD" else hsl_hex(150 * (1 - frac), 0.78, 0.52)
                c.create_arc(cx + (px - rr) * U, cy + (py - rr) * U,
                             cx + (px + rr) * U, cy + (py + rr) * U,
                             start=90, extent=-min(359.9, frac * 360), style="arc",
                             outline=col, width=wdt)

        # forks
        for f in range(n):
            x, y, a = self.fork_viz[f]
            held = holder[f] >= 0
            col = GOLD if held else SILVER
            kk = max(ps, 0.55)
            ca, sa = math.cos(a), math.sin(a)
            hx, hy = x + ca * Lf / 2, y + sa * Lf / 2
            bx, by = x - ca * Lf * 0.12, y - sa * Lf * 0.12
            line(hx, hy, bx, by, col, 0.017 * kk)
            tw = 0.04 * kk
            line(bx - sa * tw, by + ca * tw, bx + sa * tw, by - ca * tw, col, 0.013 * kk)
            for d in (-tw, 0, tw):
                sx, sy = bx - sa * d, by + ca * d
                line(sx, sy, x - ca * Lf / 2 - sa * d, y - sa * Lf / 2 + ca * d, col, 0.013 * kk)

        # people
        overlays = []
        for i in range(n):
            g, p = geo[i], e.ph[i]
            dead = p["s"] == "DEAD"
            hue = (i * 137.5) % 360
            shirt = "#7f8493" if dead else hsl_hex(hue, 0.5, 0.52)
            shirt2 = "#6c7180" if dead else hsl_hex(hue, 0.5, 0.42)
            skin, hair = SKIN[(i * 3 + 1) % len(SKIN)], HAIR[(i * 5 + 2) % len(HAIR)]
            b = 0.5 + 0.5 * math.sin(self.anim * 7 + i * 1.3)
            ellipse(g["px"], g["py"], 0.15 * sc, 0.26 * sc, g["a"], shirt)
            for side in (-1, 1):
                shx, shy = at(g, 0, side * 0.22 * sc)
                f = i if side < 0 else (i + 1) % n
                if f in p["held"] and holder[f] == i and not dead:
                    v = self.fork_viz[f]
                    hand = (v[0] + math.cos(v[2]) * Lf / 2, v[1] + math.sin(v[2]) * Lf / 2)
                else:
                    rad = 0.93 if dead else 0.99 + 0.006 * math.sin(self.anim * 1.6 + i)
                    hand = (g["ux"] * rad + g["tx"] * side * 0.13 * sc,
                            g["uy"] * rad + g["ty"] * side * 0.13 * sc)
                line(shx, shy, hand[0], hand[1], shirt2, 0.075 * sc)
                oval(hand[0], hand[1], 0.042 * sc, fill=skin, outline="")
            hx, hy = -0.15 * sc, 0.0
            if p["s"] == "EATING":
                hx -= 0.03 * sc * b
            elif p["s"] == "SLEEPING":
                hy = 0.055 * sc
            elif dead:
                hx -= 0.1 * sc
            else:
                hy = 0.012 * math.sin(self.anim * 1.5 + i)
            hr = at(g, hx + 0.02 * sc, hy)
            fc = at(g, hx - 0.035 * sc, hy)
            oval(hr[0], hr[1], 0.15 * sc, fill=hair, outline="")
            oval(fc[0], fc[1], 0.125 * sc, fill=skin, outline="")
            ex = hx - 0.035 * sc - 0.055 * sc
            e1, e2 = at(g, ex, hy - 0.05 * sc), at(g, ex, hy + 0.05 * sc)
            if dead:
                d = 0.018 * sc
                for q in (e1, e2):
                    line(q[0] - d, q[1] - d, q[0] + d, q[1] + d, "#1d1a1a", 0.012 * sc)
                    line(q[0] + d, q[1] - d, q[0] - d, q[1] + d, "#1d1a1a", 0.012 * sc)
            elif p["s"] == "SLEEPING":
                d = 0.02 * sc
                for q in (e1, e2):
                    line(q[0] - g["ux"] * d, q[1] - g["uy"] * d,
                         q[0] + g["ux"] * d, q[1] + g["uy"] * d, "#1d1a1a", 0.012 * sc)
            else:
                for q in (e1, e2):
                    oval(q[0], q[1], 0.016 * sc, fill="#1d1a1a", outline="")
            if p["s"] == "EATING":
                mth = at(g, hx - 0.035 * sc - 0.095 * sc, hy)
                oval(mth[0], mth[1], 0.02 * sc * (0.6 + b * 0.9), fill="#6b1f1f", outline="")
            if p["s"] == "SLEEPING":
                overlays.append(("z", at(g, hx + 0.1 * sc, hy), g, i))
            elif p["s"] in ("THINKING", "WAITING"):
                overlays.append(("dots", at(g, hx + 0.2 * sc, hy), g, i))
            if dead:
                oval(g["px"], g["py"], 0.3 * sc, outline=STATE_COLOR["DEAD"], width=max(2, 0.02 * sc * U))

        for kind, (wx, wy), g, i in overlays:
            sx, sy = cx + wx * U, cy + wy * U
            if kind == "z":
                for q in range(3):
                    ph = (self.anim * 0.55 + q / 3 + i * 0.13) % 1
                    col = mix(FLOOR, STATE_COLOR["SLEEPING"], 1 - ph)
                    c.create_text(sx + ph * 12 + q * 2, sy - ph * 24, text="z", fill=col,
                                  font=(self.fam, int(9 + ph * 9), "bold"))
            else:
                for q in (-1, 0, 1):
                    a = 0.35 + 0.65 * max(0.0, math.sin(self.anim * 4 - (q + 1) * 0.9 + i))
                    col = mix(FLOOR, STATE_COLOR["THINKING"], a)
                    r = max(1.6, U * 0.02)
                    dx, dy = sx + g["tx"] * q * 6, sy + g["ty"] * q * 6
                    c.create_oval(dx - r, dy - r, dx + r, dy + r, fill=col, outline="")

        # name labels
        fsz = int(clamp(U * 0.075 * min(1, sc * 1.3 + 0.3), 8, 13))
        for i in range(n):
            g, p = geo[i], e.ph[i]
            lr = rp + 0.44 * sc + 0.12 + (0.05 if n <= 16 else 0)
            sx, sy = cx + g["ux"] * lr * U, cy + g["uy"] * lr * U
            col = STATE_COLOR[p["s"]]
            l1 = "%d %s" % (i + 1, NAMES[i]) if n <= 8 else str(i + 1)
            l2 = p["s"].lower() if n <= 16 else ""
            t1 = c.create_text(sx, sy - (fsz * 0.6 if l2 else 0), text=l1, fill=INK,
                               font=(self.fam, fsz, "bold"))
            ids = [t1]
            if l2:
                ids.append(c.create_text(sx, sy + fsz * 0.75, text=l2, fill=col,
                                         font=(self.mono, max(7, fsz - 2))))
            x1, y1, x2, y2 = c.bbox(*ids)
            box = c.create_rectangle(x1 - 6, y1 - 3, x2 + 6, y2 + 3, fill=PANEL,
                                     outline=col, width=2)
            c.tag_lower(box, t1)

        # clock in the middle of the table
        c.create_text(cx, cy - U * 0.015, text="%.2f" % (T / 1000.0), fill="#f4efe6",
                      font=(self.mono, int(clamp(U * 0.085, 9, 18)), "bold"))
        c.create_text(cx, cy + U * 0.06, text="seconds", fill=DIM,
                      font=(self.fam, int(clamp(U * 0.05, 7, 11))))


# --------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser(
        description="Desktop visualizer that draws the output of your real philo program.")
    ap.add_argument("executable", help="path to your philo executable, e.g. ./philo")
    ap.add_argument("args", nargs=argparse.REMAINDER,
                    help="arguments passed unchanged to philo (n_philo t_die t_eat t_sleep [must_eat])")
    ap.add_argument("--auto-quit", type=float, default=None, help=argparse.SUPPRESS)
    ns = ap.parse_args()

    if not os.path.isfile(ns.executable):
        ap.error("executable not found: " + ns.executable)
    if not os.access(ns.executable, os.X_OK):
        ap.error("file is not executable, run: chmod +x " + shlex.quote(ns.executable))
    params = parse_params(ns.args)
    if params is None:
        ap.error("need 4 or 5 numeric arguments: n_philo (1 to 32 in this view) "
                 "t_die t_eat t_sleep [must_eat]")

    try:
        import tkinter as tk
        from tkinter import font as tkfont
    except ImportError:
        print("tkinter is missing. On Debian or Ubuntu run: sudo apt install python3-tk")
        sys.exit(1)

    cmd = [os.path.abspath(ns.executable)] + ns.args
    root = tk.Tk()
    App(tk, tkfont, root, cmd, params, ns.auto_quit)
    root.mainloop()


if __name__ == "__main__":
    main()
