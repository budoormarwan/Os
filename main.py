"""
main.py - OS Simulator (GUI)
============================
Principles of Operating Systems Project - Fall 2026 (2710)

Menu:
    1. CPU Scheduling Algorithms        (FCFS, SJF non-preemptive, SJF preemptive, RR)
    2. Contiguous Memory Allocation     (First Fit, Best Fit, Worst Fit)
    3. Page Replacement Algorithms      (FIFO, Optimal, LRU)
    4. Exit

Run:   python main.py            (Python 3.8+ with Tkinter, no other packages)
"""

import re
import sys
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk, messagebox

import cpu_scheduling as cs
import memory_allocation as ma
import page_replacement as pr

# ----------------------------------------------------------------------------- look & feel
BG = "#f4f6fa"
PANEL = "#ffffff"
HEADER = "#1f3a5f"
ACCENT = "#2e6fd8"
TEXT = "#1d2430"
MUTED = "#5b6676"
GRID = "#c9d1dd"
HIT = "#2f9e5b"
FAULT = "#d64545"
FREE = "#e9edf3"
PALETTE = ["#4e79a7", "#f28e2b", "#59a14f", "#e15759", "#76b7b2", "#edc948",
           "#b07aa1", "#ff9da7", "#9c755f", "#86bcb6", "#8cd17d", "#a0cbe8"]

FONT = ("Helvetica", 10)
FONT_B = ("Helvetica", 10, "bold")
FONT_H = ("Helvetica", 13, "bold")
FONT_TITLE = ("Helvetica", 24, "bold")



def color_for(label):
    """Stable colour per process name: P1 -> palette[0], P2 -> palette[1], ..."""
    m = re.match(r"P(\d+)$", label)
    return PALETTE[(int(m.group(1)) - 1) % len(PALETTE)] if m else "#bfc5cf"



def fmt(x):
    """Show 7.0 as 7 and 5.6667 as 5.67."""
    if x is None:
        return "-"
    if isinstance(x, float):
        return str(int(x)) if x.is_integer() else "%.2f" % x
    return str(x)



def parse_ints(text, field, allow_empty=False, positive=False):
    """Read numbers separated by spaces and/or commas."""
    parts = [t for t in re.split(r"[,\s]+", text.strip()) if t]
    if not parts:




        if allow_empty:
            return []
        raise ValueError("%s: please enter at least one value." % field)
    values = []
    for t in parts:
        if not re.fullmatch(r"\d+", t):
            raise ValueError("%s: '%s' is not a valid non-negative whole number." % (field, t))
        v = int(t)
        if positive and v <= 0:
            raise ValueError("%s: values must be greater than 0." % field)
        values.append(v)
    return values



# ----------------------------------------------------------------------------- shared widgets
def make_table(parent, columns, widths=None, height=8):
    """A ttk.Treeview used as a table, with a vertical scrollbar."""
    frame = ttk.Frame(parent, style="Panel.TFrame")
    tree = ttk.Treeview(frame, columns=columns, show="headings", height=height)
    for i, c in enumerate(columns):
        tree.heading(c, text=c)
        w = widths[i] if widths else 100
        tree.column(c, width=w, anchor="center", stretch=True)
    sb = ttk.Scrollbar(frame, orient="vertical", command=tree.yview)
    tree.configure(yscrollcommand=sb.set)
    tree.pack(side="left", fill="both", expand=True)
    sb.pack(side="right", fill="y")
    tree.tag_configure("odd", background="#f3f6fb")
    tree.tag_configure("avg", background="#e3ecfa", font=FONT_B)
    tree.tag_configure("bad", foreground=FAULT)
    return frame, tree



def fill_table(tree, rows, avg_row=None):
    tree.delete(*tree.get_children())
    for i, r in enumerate(rows):
        tags = ["odd"] if i % 2 else []
        if isinstance(r, tuple) and r and r[-1] == "__bad__":
            r = r[:-1]
            tags.append("bad")
        tree.insert("", "end", values=r, tags=tags)
    if avg_row:
        tree.insert("", "end", values=avg_row, tags=("avg",))



def scroll_canvas(parent, height):
    """Canvas with a horizontal scrollbar (for long Gantt charts / page grids)."""
    frame = ttk.Frame(parent, style="Panel.TFrame")
    canvas = tk.Canvas(frame, height=height, bg=PANEL, highlightthickness=0)
    hs = ttk.Scrollbar(frame, orient="horizontal", command=canvas.xview)
    canvas.configure(xscrollcommand=hs.set)
    canvas.pack(side="top", fill="x", expand=False)
    hs.pack(side="bottom", fill="x")
    return frame, canvas



def bar_chart(canvas, labels, series, title, width=520, height=230, fmt_val=fmt):
    """Small grouped bar chart. series = [(name, [values], colour), ...]"""
    canvas.delete("all")
    canvas.config(width=width, height=height)
    left, right, top, bottom = 50, 20, 34, 44
    canvas.create_text(left, 14, text=title, anchor="w", font=FONT_B, fill=TEXT)
    raw = max([v for _, vals, _ in series for v in vals] + [1])
    step = nice_step(raw / 4.0)
    vmax = step * 4
    plot_h = height - top - bottom
    plot_w = width - left - right



    for k in range(5):                                    # grid lines
        y = top + plot_h - plot_h * k / 4
        canvas.create_line(left, y, width - right, y, fill="#e6e9ef")
        canvas.create_text(left - 6, y, text=fmt(vmax * k / 4), anchor="e",
                           font=("Helvetica", 8), fill=MUTED)
    group_w = plot_w / len(labels)
    bar_w = min(34, (group_w - 18) / len(series))
    for gi, lab in enumerate(labels):
        gx = left + gi * group_w + (group_w - bar_w * len(series)) / 2
        for si, (_, vals, col) in enumerate(series):
            v = vals[gi]
            h = plot_h * v / vmax
            x0 = gx + si * bar_w
            canvas.create_rectangle(x0 + 2, top + plot_h - h, x0 + bar_w - 2, top + plot_h,
                                    fill=col, outline="")
            canvas.create_text(x0 + bar_w / 2, top + plot_h - h - 8, text=fmt_val(v),
                               font=("Helvetica", 8, "bold"), fill=TEXT)
        canvas.create_text(left + gi * group_w + group_w / 2, top + plot_h + 14, text=lab,
                           font=("Helvetica", 9), fill=TEXT)
    if len(series) > 1:                                    # legend
        x = width - right
        for name, _, col in reversed(series):
            tw = 8 * len(name) + 22
            x -= tw
            canvas.create_rectangle(x, 9, x + 11, 20, fill=col, outline="")
            canvas.create_text(x + 15, 14, text=name, anchor="w", font=("Helvetica", 9), fill=TEXT)



def nice_step(x):
    """Round an axis step up to 1, 2, 2.5 or 5 times a power of ten."""
    import math
    if x <= 0:
        return 1
    p = 10 ** math.floor(math.log10(x))
    for m in (1, 2, 2.5, 5, 10):
        if x <= m * p:
            return m * p
    return 10 * p



class ScrollPage(tk.Frame):
    """One vertically scrolling page. Every result (charts, tables, summaries)
    is stacked on it as a section, so nothing is hidden behind tabs."""

    def __init__(self, parent, bg=BG, fit_width=False, pad=0):
        super().__init__(parent, bg=bg)
        self.fit_width = fit_width
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0)
        sb = ttk.Scrollbar(self, orient="vertical", command=self.canvas.yview)
        self.canvas.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.canvas.pack(side="left", fill="both", expand=True)
        self.inner = tk.Frame(self.canvas, bg=bg, padx=pad, pady=pad)
        self._win = self.canvas.create_window(0, 0, window=self.inner, anchor="nw")
        self.inner.bind("<Configure>", self._on_inner)
        self.canvas.bind("<Configure>", self._on_canvas)
        self.bind_all("<MouseWheel>", self._wheel, add="+")
        self.bind_all("<Button-4>", lambda e: self._wheel(e, -1), add="+")   # Linux wheel up
        self.bind_all("<Button-5>", lambda e: self._wheel(e, 1), add="+")    # Linux wheel down

    def _on_inner(self, _e):
        self.canvas.configure(scrollregion=self.canvas.bbox("all"))
        if self.fit_width:                          # input panel: as wide as its contents
            self.canvas.configure(width=self.inner.winfo_reqwidth())

    def _on_canvas(self, e):
        if not self.fit_width:



            self.canvas.itemconfigure(self._win, width=e.width)

    def _under_pointer(self):
        """True when the mouse is over this page (so only that page scrolls)."""
        try:
             w = self.winfo_containing(*self.winfo_pointerxy())
        except (KeyError, tk.TclError):
             return False
        while w is not None:
             if w is self:
                 return True
             w = w.master
        return False

    def _wheel(self, event, step=None):
        if not self.winfo_ismapped() or not self._under_pointer():
             return
        if self.inner.winfo_reqheight() <= self.canvas.winfo_height():
             return                                  # nothing to scroll
        if step is None:
             d = event.delta
             step = -(d // 120) if abs(d) >= 120 else (-1 if d > 0 else 1)        # Windows: 120 a notch; macOS:
        self.canvas.yview_scroll(step, "units")

    def clear(self):
        for child in self.inner.winfo_children():
            child.destroy()
        self.canvas.yview_moveto(0)

    def position(self):
        return self.canvas.yview()[0]

    def restore(self, fraction):
        self.after_idle(lambda: self.canvas.yview_moveto(fraction))



class Screen(ttk.Frame):
    """Base class for the three simulator screens: header + input panel + results.

    Results update LIVE: whenever the user types in an input box (or changes the
    algorithm), the simulation re-runs automatically after a short pause, so the
    Gantt chart / tables appear as soon as the input is entered."""

    title = ""
    subtitle = ""

    def __init__(self, app):
        super().__init__(app.body, style="Body.TFrame")
        self.app = app
        self._pending = None
        head = tk.Frame(self, bg=BG)
        head.pack(fill="x", padx=18, pady=(14, 6))
        tk.Label(head, text=self.title, font=FONT_H, bg=BG, fg=TEXT).pack(anchor="w")
        tk.Label(head, text=self.subtitle, font=FONT, bg=BG, fg=MUTED).pack(anchor="w")

        main = ttk.Frame(self, style="Body.TFrame")
        main.pack(fill="both", expand=True, padx=18, pady=(4, 14))
        box = ttk.LabelFrame(main, text=" Input ", style="Card.TLabelframe", padding=2)
        box.pack(side="left", fill="y")
        panel = ScrollPage(box, bg=PANEL, fit_width=True, pad=10)
        panel.pack(fill="both", expand=True)
        self.inputs = panel.inner
        self.results = ScrollPage(main)
        self.results.pack(side="left", fill="both", expand=True, padx=(14, 0))
        self.status = tk.Label(self.inputs, text="", font=("Helvetica", 9), fg=FAULT,
                               bg=PANEL, wraplength=230, justify="left")



    # helpers for the input panel
    def field(self, label, hint="", width=30):
        tk.Label(self.inputs, text=label, font=FONT_B, bg=PANEL, fg=TEXT).pack(anchor="w", pady=(6, 0))
        e = ttk.Entry(self.inputs, width=width, font=FONT)
        e.pack(anchor="w", fill="x", pady=(2, 0))
        e.bind("<KeyRelease>", lambda ev: self.schedule_live())
        if hint:
            tk.Label(self.inputs, text=hint, font=("Helvetica", 8), bg=PANEL, fg=MUTED,
                       wraplength=240, justify="left").pack(anchor="w")
        return e

    def buttons(self, specs):
        tk.Frame(self.inputs, height=10, bg=PANEL).pack()
        for text, cmd, style in specs[:2]:
            ttk.Button(self.inputs, text=text, command=cmd, style=style).pack(fill="x", pady=3)
        row = tk.Frame(self.inputs, bg=PANEL)             # "Clear" and "Back" side by side
        row.pack(fill="x", pady=3)
        for k, (text, cmd, style) in enumerate(specs[2:]):
            ttk.Button(row, text=text.replace("Back to Main Menu", "Main Menu"), command=cmd,
                         style=style).pack(side="left", fill="x", expand=True, padx=(0, 3) if k == 0 else (3,
0))
        tk.Label(self.inputs, text="Results update automatically while you type.",
                   font=("Helvetica", 8, "italic"), bg=PANEL, fg=MUTED).pack(anchor="w", pady=(6, 0))
        self.status.pack(anchor="w", pady=(6, 0))

    def schedule_live(self):
        """Re-run the simulation 400 ms after the user stops typing."""
        if self._pending:
            self.after_cancel(self._pending)
        self._pending = self.after(400, lambda: self.run(live=True))

    def set_entry(self, entry, value):
        entry.delete(0, "end")
        entry.insert(0, value)

    def error(self, msg, live=False):
        # While typing, the input is often incomplete: show the message quietly.
        self.status.config(text=msg)
        if not live and not self.app.headless:
            messagebox.showerror("Invalid input", msg)

    def clear_results(self):
        self.results.clear()
        self.status.config(text="")

    def current_tab(self):
        return self.results.position()                 # scroll position, kept while typing

    def restore_tab(self, position):
        self.results.restore(position)

    def new_tab(self, title):
        """Start a new section on the results page and return the frame to fill."""
        sec = tk.Frame(self.results.inner, bg=PANEL, padx=14, pady=10,
                         highlightthickness=1, highlightbackground="#d5dce8")
        sec.pack(fill="x", pady=(0, 14))
        tk.Label(sec, text=title, font=FONT_H, bg=PANEL, fg=HEADER).pack(anchor="w", pady=(0, 6))
        return sec



# ============================================================================= 1. CPU scheduling
def draw_gantt(canvas, gantt, height=112, avail=None):
    """Draw a Gantt chart: one box per run of a process, times written under the
    box edges (like the textbook). The chart stretches to the window width and is
    redrawn whenever the window is resized."""
    if avail is None:



        w = canvas.winfo_width()
        avail = w - 50 if w > 100 else 820
        canvas.bind("<Configure>", lambda e: draw_gantt(canvas, gantt, height, max(200, e.width - 50)))
    canvas.delete("all")
    end = gantt[-1][2] if gantt else 1
    unit = max(14, min(60, avail / max(end, 1)))
    x0, y0 = 20, 22
    h = height - 62 if height > 90 else height - 40
    for label, s, e in gantt:
        xa, xb = x0 + s * unit, x0 + e * unit
        if label == "Idle":
            canvas.create_rectangle(xa, y0, xb, y0 + h, fill=FREE, outline="#8a94a6", stipple="gray25")
            canvas.create_text((xa + xb) / 2, y0 + h / 2, text="Idle", font=("Helvetica", 9), fill=MUTED)
        else:
            canvas.create_rectangle(xa, y0, xb, y0 + h, fill=color_for(label), outline="white", width=2)
            canvas.create_text((xa + xb) / 2, y0 + h / 2, text=label, font=FONT_B, fill="white")
    # time labels under the box edges; skip a label that would overlap its neighbour
    gap = tkfont.Font(font=("Helvetica", 9)).measure("000") + 2
    ticks = [(x0 + s * unit, s) for _, s, _ in gantt] + ([(x0 + end * unit, end)] if gantt else [])
    last_x = {0: -999, 1: -999}            # two label rows: a crowded label moves down a row
    for x, t in ticks:
        row = 0 if x - last_x[0] >= gap else 1
        if row == 1 and x - last_x[1] < gap:
            row = 0
        last_x[row] = x
        canvas.create_text(x, y0 + h + 11 + 12 * row, text=str(t), font=("Helvetica", 9), fill=TEXT)
    canvas.create_text(x0, 9, text="time ->", anchor="w", font=("Helvetica", 8), fill=MUTED)
    canvas.configure(scrollregion=(0, 0, x0 + end * unit + 30, height))



class CPUScreen(Screen):
    title = "1. CPU Scheduling Algorithms"
    subtitle = "FCFS | SJF (Non-Preemptive) | SJF (Preemptive / SRTF) | Round Robin"
    ALL = "All 4 Algorithms (4 Gantt charts)"
    CHOICES = [ALL, "FCFS", "SJF (Non-Preemptive)", "SJF (Preemptive / SRTF)", "Round Robin"]
    ALGOS = CHOICES[1:]

    def __init__(self, app):
        super().__init__(app)
        self.e_n = self.field("Number of processes", width=10)
        self.e_names = self.field("Process names (optional)", "Empty = P1, P2, P3 ...")
        self.e_at = self.field("Arrival times", "Not given = 0")
        self.e_bt = self.field("Burst times")
        self.e_q = self.field("Time quantum (Round Robin)", width=10)
        tk.Label(self.inputs, text="Algorithm", font=FONT_B, bg=PANEL, fg=TEXT).pack(anchor="w", pady=(8,
0))
        self.algo = ttk.Combobox(self.inputs, values=self.CHOICES, state="readonly", font=FONT)
        self.algo.current(0)
        self.algo.pack(fill="x", pady=(2, 0))
        self.algo.bind("<<ComboboxSelected>>", lambda ev: self.run(live=True))
        self.buttons([("Run Simulation", self.run, "Accent.TButton"),
                        ("Load Sample Data", self.sample, "TButton"),
                        ("Clear", self.clear, "TButton"),
                        ("Back to Main Menu", app.show_menu, "TButton")])
        self.sample()

    def sample(self):
        # Example from the lecture slides (Silberschatz 6.37), RR with q = 5
        self.set_entry(self.e_n, "5")
        self.set_entry(self.e_names, "P2 P3 P4 P1 P5")
        self.set_entry(self.e_at, "0 3 5 10 12")
        self.set_entry(self.e_bt, "12 8 4 10 6")
        self.set_entry(self.e_q, "5")
        self.run(live=True)

    def clear(self):
        for e in (self.e_n, self.e_names, self.e_at, self.e_bt, self.e_q):



            e.delete(0, "end")
        self.clear_results()

    def read_input(self):
        n_txt = self.e_n.get().strip()
        if not re.fullmatch(r"\d+", n_txt) or int(n_txt) <= 0:
            raise ValueError("Number of processes must be a whole number greater than 0.")
        n = int(n_txt)
        names = [t for t in re.split(r"[,\s]+", self.e_names.get().strip()) if t]
        if names and len(names) != n:
            raise ValueError("You entered %d process(es) but %d name(s)." % (n, len(names)))
        if len(set(names)) != len(names):
            raise ValueError("Process names must be different from each other.")
        bursts = parse_ints(self.e_bt.get(), "Burst times", positive=True)
        if len(bursts) != n:
            raise ValueError("You entered %d process(es) but %d burst time(s)." % (n, len(bursts)))
        arrivals = parse_ints(self.e_at.get(), "Arrival times", allow_empty=True)
        if len(arrivals) > n:
            raise ValueError("More arrival times (%d) than processes (%d)." % (len(arrivals), n))
        arrivals += [0] * (n - len(arrivals))              # not given -> 0
        return names, arrivals, bursts

    def run(self, live=False):
        try:
             names, arrivals, bursts = self.read_input()
             choice = self.algo.get()
             q = None
             if choice in ("Round Robin", self.ALL):
                 q = parse_ints(self.e_q.get(), "Time quantum", positive=True)[0]
        except ValueError as exc:
             self.error(str(exc), live)
             return
        keep = self.current_tab()
        procs = cs.make_processes(arrivals, bursts, names)
        self.clear_results()
        if choice == self.ALL:
             results = [cs.ALGORITHMS[k](procs, q) for k in self.ALGOS]
             self.show_all_gantt(results)
             for r in results:
                 self.show_result(r)
             self.show_comparison(results)
             self.restore_tab(keep if live else 0)
        else:
             self.show_result(cs.ALGORITHMS[choice](procs, q))

    def show_all_gantt(self, results):
        """The four Gantt charts together on one page."""
        tab = self.new_tab("All 4 Gantt Charts")
        for r in results:
            row = tk.Frame(tab, bg=PANEL)
            row.pack(fill="x", pady=(2, 0))
            tk.Label(row, text=r["name"], font=FONT_H, bg=PANEL, fg=TEXT).pack(side="left")
            tk.Label(row, text="Avg WT = %s      Avg TAT = %s" % (fmt(r["avg_wt"]), fmt(r["avg_tat"])),
                     font=FONT_B, bg=PANEL, fg=ACCENT).pack(side="right", padx=10)
            c = tk.Canvas(tab, height=98, bg=PANEL, highlightthickness=0)
            c.pack(fill="x", pady=(0, 6))
            draw_gantt(c, r["gantt"], height=98)
    
    def show_result(self, res):
        short = res["name"].replace("SJF (Preemptive / SRTF)", "SJF Preemptive") \
                           .replace("SJF (Non-Preemptive)", "SJF Non-Preemptive")
        tab = self.new_tab(short)
        tk.Label(tab, text="%s - Gantt Chart" % res["name"], font=FONT_H, bg=PANEL,
                 fg=TEXT).pack(anchor="w")
        frame, canvas = scroll_canvas(tab, 112)
        frame.pack(fill="x", pady=(4, 10))
        draw_gantt(canvas, res["gantt"])



        tk.Label(tab, text="Process Table", font=FONT_H, bg=PANEL, fg=TEXT).pack(anchor="w")
        cols = ("Process", "Arrival Time", "Burst Time", "Finish Time",
                "Turnaround Time", "Waiting Time")
        tframe, tree = make_table(tab, cols, [90, 110, 100, 130, 130, 110],
                                height=min(len(res["rows"]) + 1, 12))
        tframe.pack(fill="x")
        rows = [(r["pid"], r["arrival"], r["burst"], r["completion"], r["turnaround"],
                 r["waiting"]) for r in res["rows"]]
        n = len(rows)
        tat_sum = sum(r["turnaround"] for r in res["rows"])
        wt_sum = sum(r["waiting"] for r in res["rows"])
        fill_table(tree, rows, ("Average", "", "", "", "%s / %d = %s" % (fmt(tat_sum), n,
fmt(res["avg_tat"])),
                                "%s / %d = %s" % (fmt(wt_sum), n, fmt(res["avg_wt"]))))

        box = tk.Frame(tab, bg="#eef3fb", padx=14, pady=10)
        box.pack(fill="x", pady=(12, 0))
        tk.Label(box, text="Average Waiting Time = %s" % fmt(res["avg_wt"]), font=("Helvetica", 12,
"bold"),
                   bg="#eef3fb", fg=HEADER).pack(anchor="w")
        tk.Label(box, text="Average Turnaround Time = %s" % fmt(res["avg_tat"]),
                   font=("Helvetica", 12, "bold"), bg="#eef3fb", fg=HEADER).pack(anchor="w")
        tk.Label(box, text="Turnaround Time = Finish Time - Arrival Time        "
                             "Waiting Time = Turnaround Time - Burst Time",
                   font=("Helvetica", 9), bg="#eef3fb", fg=MUTED).pack(anchor="w", pady=(4, 0))

    def show_comparison(self, results):
        tab = self.new_tab("Comparison")
        tk.Label(tab, text="Comparison of all CPU scheduling algorithms", font=FONT_H, bg=PANEL,
                   fg=TEXT).pack(anchor="w")
        cols = ("Algorithm", "Average Waiting Time", "Average Turnaround Time")
        tframe, tree = make_table(tab, cols, [240, 180, 200], height=4)
        tframe.pack(fill="x", pady=(6, 12))
        fill_table(tree, [(r["name"], fmt(r["avg_wt"]), fmt(r["avg_tat"])) for r in results])
        best = min(results, key=lambda r: r["avg_wt"])
        tk.Label(tab, text="Lowest average waiting time: %s (%s)" % (best["name"], fmt(best["avg_wt"])),
                   font=FONT_B, bg=PANEL, fg=HIT).pack(anchor="w")
        c = tk.Canvas(tab, bg=PANEL, highlightthickness=0)
        c.pack(anchor="w", pady=8)
        labels = ["FCFS", "SJF NP", "SJF P", "RR"]
        bar_chart(c, labels, [("Avg WT", [r["avg_wt"] for r in results], "#4e79a7"),
                                ("Avg TAT", [r["avg_tat"] for r in results], "#f28e2b")],
                    "Average times (lower is better)", width=640, height=250)



# ============================================================================= 2. Memory allocation
class MemoryScreen(Screen):
    title = "2. Contiguous Memory Allocation"
    subtitle = "First Fit | Best Fit | Worst Fit       -   each process gets one contiguous segment of a free hole"
    CHOICES = ma.STRATEGIES + ["All Three (compare)"]

    def __init__(self, app):
        super().__init__(app)
        self.e_blocks = self.field("Memory block (hole) sizes", "e.g. 100 500 200 300 600 (KB)")
        self.e_procs = self.field("Process sizes", "In the order the processes request memory.")
        tk.Label(self.inputs, text="Technique", font=FONT_B, bg=PANEL, fg=TEXT).pack(anchor="w", pady=(8,
0))
        self.algo = ttk.Combobox(self.inputs, values=self.CHOICES, state="readonly", font=FONT)
        self.algo.current(len(self.CHOICES) - 1)     # "All Three (compare)": everything on one page
        self.algo.pack(fill="x", pady=(2, 0))
        self.algo.bind("<<ComboboxSelected>>", lambda ev: self.run(live=True))
        self.buttons([("Run Simulation", self.run, "Accent.TButton"),
                        ("Load Sample Data", self.sample, "TButton"),
                        ("Clear", self.clear, "TButton"),
                        ("Back to Main Menu", app.show_menu, "TButton")])



        self.sample()

    def sample(self):
        self.set_entry(self.e_blocks, "100 500 200 300 600")
        self.set_entry(self.e_procs, "212 417 112 426")
        self.run(live=True)

    def clear(self):
        self.e_blocks.delete(0, "end")
        self.e_procs.delete(0, "end")
        self.clear_results()

    def run(self, live=False):
        try:
             blocks = parse_ints(self.e_blocks.get(), "Block sizes", positive=True)
             procs = parse_ints(self.e_procs.get(), "Process sizes", positive=True)
        except ValueError as exc:
             self.error(str(exc), live)
             return
        self.clear_results()
        choice = self.algo.get()
        names = ma.STRATEGIES if choice.startswith("All") else [choice]
        results = [ma.allocate(blocks, procs, s) for s in names]
        for r in results:
             self.show_result(r)
        if len(results) > 1:
             self.show_comparison(results)

    def show_result(self, res):
        tab = self.new_tab(res["name"])
        tk.Label(tab, text="%s - Memory Map" % res["name"], font=FONT_H, bg=PANEL,
fg=TEXT).pack(anchor="w")
        c = tk.Canvas(tab, height=150, bg=PANEL, highlightthickness=0)
        c.pack(fill="x", pady=(4, 8))
        self.draw_map(c, res)

        tk.Label(tab, text="Allocation Table", font=FONT_H, bg=PANEL, fg=TEXT).pack(anchor="w")
        cols = ("Process", "Process Size", "Block No.", "Block Size", "Hole Before",
                "Address Range", "Hole Left")
        tframe, tree = make_table(tab, cols, [80, 100, 90, 90, 100, 140, 90],
                                   height=min(len(res["rows"]), 10))
        tframe.pack(fill="x")
        rows = []
        for r in res["rows"]:
            if r["block"] is None:
                rows.append((r["process"], r["size"], "Not Allocated", "-", "-", "must wait", "-",
"__bad__"))
            else:
                rows.append((r["process"], r["size"], r["block"], r["block_size"], r["hole_before"],
                            "%d - %d" % r["address"], r["hole_after"]))
        fill_table(tree, rows)

        tk.Label(tab, text="Free holes after allocation", font=FONT_B, bg=PANEL, fg=TEXT).pack(anchor="w",
pady=(10, 2))
        holes = "   ".join("Block %d: %d" % (b.number, b.hole) for b in res["blocks"])
        tk.Label(tab, text=holes, font=FONT, bg=PANEL, fg=TEXT).pack(anchor="w")
        box = tk.Frame(tab, bg="#eef3fb", padx=14, pady=8)
        box.pack(fill="x", pady=(10, 0))
        txt = ("Allocated: %d of %d processes     Memory used: %d / %d (%.1f%%)      "
               "Total free: %d     Largest hole: %d" % (
                   res["allocated_count"], len(res["rows"]), res["used"], res["total"],
                   res["utilization"], res["free"], res["largest_hole"]))
        tk.Label(box, text=txt, font=FONT_B, bg="#eef3fb", fg=HEADER).pack(anchor="w")
        if res["waiting_count"]:
            waiting = ", ".join("%s (%d)" % (r["process"], r["size"]) for r in res["rows"] if r["block"] is
None)
            msg = "Must wait (no hole big enough): %s" % waiting



            if res["external_fragmentation"]:
                msg += ("   -> External fragmentation: %d units are free in total but not "
                        "contiguous." % res["free"])
            tk.Label(box, text=msg, font=FONT, bg="#eef3fb", fg=FAULT, wraplength=820,
                     justify="left").pack(anchor="w", pady=(3, 0))

    def draw_map(self, c, res, width=None):
        if width is None:
            w = c.winfo_width()
            width = w if w > 100 else 880
            c.bind("<Configure>", lambda e: self.draw_map(c, res, max(400, e.width)))
        c.delete("all")
        x0, y0, h = 34, 26, 58
        total = res["total"]
        scale = (width - 2 * x0) / total
        for b in res["blocks"]:
            bx = x0 + b.start * scale
            bw = b.size * scale
            c.create_rectangle(bx, y0, bx + bw, y0 + h, fill=FREE, outline="#7c8798", stipple="gray12")
            for name, addr, size in b.allocations:
                 ax = x0 + addr * scale
                 c.create_rectangle(ax, y0, ax + size * scale, y0 + h, fill=color_for(name),
                                    outline="white", width=1)
                 if size * scale > 26:
                     c.create_text(ax + size * scale / 2, y0 + h / 2 - 7, text=name, font=FONT_B,
fill="white")
                     c.create_text(ax + size * scale / 2, y0 + h / 2 + 9, text=str(size),
                                   font=("Helvetica", 8), fill="white")
            if b.hole * scale > 26:
                 hx = x0 + (b.start + b.used) * scale
                 c.create_text(hx + b.hole * scale / 2, y0 + h / 2, text="free\n%d" % b.hole,
                               font=("Helvetica", 8), fill=MUTED, justify="center")
            c.create_rectangle(bx, y0, bx + bw, y0 + h, outline=TEXT, width=2)
            c.create_text(bx + bw / 2, y0 - 10, text="Block %d (%d)" % (b.number, b.size),
                           font=("Helvetica", 9, "bold"), fill=TEXT)
            c.create_text(bx + 2, y0 + h + 10, text=str(b.start), anchor="w", font=("Helvetica", 8),
fill=MUTED)
        c.create_text(width - x0, y0 + h + 10, text=str(total), anchor="e", font=("Helvetica", 8),
fill=MUTED)
        # legend
        ly = y0 + h + 32
        c.create_rectangle(x0, ly - 6, x0 + 14, ly + 6, fill=FREE, outline="#7c8798")
        c.create_text(x0 + 20, ly, text="free hole", anchor="w", font=("Helvetica", 9), fill=TEXT)
        c.create_rectangle(x0 + 100, ly - 6, x0 + 114, ly + 6, fill=PALETTE[0], outline="")
        c.create_text(x0 + 120, ly, text="allocated to a process", anchor="w", font=("Helvetica", 9),
fill=TEXT)
        c.create_text(x0 + 290, ly, text="(numbers under the bar are start addresses)", anchor="w",
                       font=("Helvetica", 8), fill=MUTED)

    def show_comparison(self, results):
        tab = self.new_tab("Comparison")
        tk.Label(tab, text="Comparison of First Fit, Best Fit and Worst Fit", font=FONT_H,
                bg=PANEL, fg=TEXT).pack(anchor="w")
        cols = ("Technique", "Allocated", "Waiting", "Memory Used",
                "Free Memory", "Utilization", "Largest Hole")
        tframe, tree = make_table(tab, cols, [110, 130, 130, 110, 100, 100, 100], height=3)
        tframe.pack(fill="x", pady=(6, 10))
        fill_table(tree, [(r["name"], r["allocated_count"], r["waiting_count"], r["used"], r["free"],
                            "%.1f%%" % r["utilization"], r["largest_hole"]) for r in results])
        cols2 = ["Process"] + [r["name"] for r in results]
        tk.Label(tab, text="Block chosen for each process", font=FONT_B, bg=PANEL,
fg=TEXT).pack(anchor="w")
        tframe2, tree2 = make_table(tab, cols2, [100] + [150] * len(results),
                                     height=min(len(results[0]["rows"]), 8))
        tframe2.pack(fill="x", pady=(4, 10))
        rows = []
        for i, r0 in enumerate(results[0]["rows"]):



            line = ["%s (%d)" % (r0["process"], r0["size"])]
            for r in results:
                b = r["rows"][i]["block"]
                line.append("Block %d" % b if b else "Not allocated")
            rows.append(tuple(line))
        fill_table(tree2, rows)
        best = max(results, key=lambda r: (r["allocated_count"], r["utilization"]))
        tk.Label(tab, text="Best result for this input: %s (%d of %d processes allocated, %.1f%% memory used)" % (
            best["name"], best["allocated_count"], len(best["rows"]), best["utilization"]),
            font=FONT_B, bg=PANEL, fg=HIT).pack(anchor="w")
        c = tk.Canvas(tab, bg=PANEL, highlightthickness=0)
        c.pack(anchor="w", pady=8)
        bar_chart(c, [r["name"] for r in results],
                [("Utilization %", [r["utilization"] for r in results], "#4e79a7")],
                "Memory utilization (%) - higher is better", width=520, height=210,
                fmt_val=lambda v: "%.1f" % v)



# ============================================================================= 3. Page replacement
class PageScreen(Screen):
    title = "3. Page Replacement Algorithms"
    subtitle = "FIFO | Optimal | LRU        -  all three run on the same input and are shown at once"
    REASON = {"FIFO": "it has been in memory the longest (first in, first out)",
            "Optimal": None, "LRU": None}

    def __init__(self, app):
        super().__init__(app)
        self.e_frames = self.field("Number of frames", width=10)
        self.e_refs = self.field("Reference string", "Page numbers separated by spaces or commas.")
        self.buttons([("Run All Three Algorithms", self.run, "Accent.TButton"),
                    ("Load Sample Data", self.sample, "TButton"),
                    ("Clear", self.clear, "TButton"),
                    ("Back to Main Menu", app.show_menu, "TButton")])
        self.views = []
        self.sample()

    def sample(self):
        self.set_entry(self.e_frames, "3")
        self.set_entry(self.e_refs, "7 0 1 2 0 3 0 4 2 3 0 3 2 1 2 0 1 7 0 1")
        self.run(live=True)

    def clear(self):
        self.e_frames.delete(0, "end")
        self.e_refs.delete(0, "end")
        self.clear_results()

    def run(self, live=False):
        try:
             fr = parse_ints(self.e_frames.get(), "Number of frames", positive=True)
             if len(fr) != 1:
                 raise ValueError("Number of frames: enter a single number.")
             refs = parse_ints(self.e_refs.get(), "Reference string")
        except ValueError as exc:
             self.error(str(exc), live)
             return
        keep = self.current_tab()
        self.clear_results()
        self.refs = refs
        results = pr.run_all(refs, fr[0])
        self.show_summary(results, fr[0], len(refs))
        self.views = [self.show_steps(r) for r in results]
        self.restore_tab(keep if live else 0)

    # ------------------------------------------------------------------ summary
    def show_summary(self, results, frames, n):
        tab = self.new_tab("Summary: Hit / Miss Ratios")



        tk.Label(tab, text="Results for %d frames and %d page references" % (frames, n), font=FONT_H,
                   bg=PANEL, fg=TEXT).pack(anchor="w")
        cols = ("Algorithm", "Page Faults (Misses)", "Hits", "Hit Ratio", "Miss Ratio")
        tframe, tree = make_table(tab, cols, [130, 160, 90, 170, 170], height=3)
        tframe.pack(fill="x", pady=(6, 8))
        fill_table(tree, [(r["name"], r["faults"], r["hits"],
                             "%d/%d = %.2f%%" % (r["hits"], n, 100 * r["hit_ratio"]),
                             "%d/%d = %.2f%%" % (r["faults"], n, 100 * r["miss_ratio"]))
                            for r in results])
        # big ratio cards - the hit and miss ratios are the key result
        cards = tk.Frame(tab, bg=PANEL)
        cards.pack(fill="x", pady=(2, 6))
        best = min(results, key=lambda r: r["faults"])
        for r in results:
            edge = HIT if r is best else GRID
            card = tk.Frame(cards, bg="#f7f9fc", highlightbackground=edge, highlightthickness=2, padx=12,
pady=6)
            card.pack(side="left", expand=True, fill="x", padx=4)
            tk.Label(card, text=r["name"] + ("   (fewest faults)" if r is best else ""), font=FONT_B,
                       bg="#f7f9fc", fg=HIT if r is best else TEXT).pack(anchor="w")
            tk.Label(card, text="Hit ratio   %.2f%%" % (100 * r["hit_ratio"]), font=("Helvetica", 14,
"bold"),
                       bg="#f7f9fc", fg=HIT).pack(anchor="w")
            tk.Label(card, text="Miss ratio %.2f%%" % (100 * r["miss_ratio"]), font=("Helvetica", 14,
"bold"),
                       bg="#f7f9fc", fg=FAULT).pack(anchor="w")
            tk.Label(card, text="%d hits, %d misses (page faults)" % (r["hits"], r["faults"]),
                       font=("Helvetica", 9), bg="#f7f9fc", fg=MUTED).pack(anchor="w")
        tk.Label(tab, text="Hit ratio = hits / references        Miss ratio = page faults / references\n"
                             "Hit ratio + Miss ratio = 100%",
                   font=("Helvetica", 9), bg=PANEL, fg=MUTED).pack(anchor="w", pady=(0, 4))
        row = tk.Frame(tab, bg=PANEL)
        row.pack(anchor="w")
        c1 = tk.Canvas(row, bg=PANEL, highlightthickness=0)
        c1.pack(side="left")
        bar_chart(c1, [r["name"] for r in results],
                    [("Faults", [r["faults"] for r in results], FAULT),
                     ("Hits", [r["hits"] for r in results], HIT)],
                    "Page faults vs hits", width=430, height=215)
        c2 = tk.Canvas(row, bg=PANEL, highlightthickness=0)
        c2.pack(side="left", padx=12)
        bar_chart(c2, [r["name"] for r in results],
                    [("Hit %", [100 * r["hit_ratio"] for r in results], HIT),
                     ("Miss %", [100 * r["miss_ratio"] for r in results], FAULT)],
                    "Hit / miss ratio (%)", width=430, height=215,
                    fmt_val=lambda v: "%.0f" % v)

    # ------------------------------------------------------------------ step-by-step view
    def show_steps(self, res):
        tab = self.new_tab(res["name"])
        n = len(res["steps"])
        top = tk.Frame(tab, bg=PANEL)
        top.pack(fill="x")
        tk.Label(top, text="%s - step by step (swap in / swap out)" % res["name"], font=FONT_H,
                 bg=PANEL, fg=TEXT).pack(side="left")
        box = tk.Frame(tab, bg="#eef3fb", padx=12, pady=6)
        box.pack(fill="x", pady=(6, 6))
        tk.Label(box, text="Page faults (misses) = %d      Hits = %d" % (res["faults"], res["hits"]),
                 font=("Helvetica", 11, "bold"), bg="#eef3fb", fg=HEADER).pack(anchor="w")
        line = tk.Frame(box, bg="#eef3fb")
        line.pack(anchor="w")
        tk.Label(line, text="Hit ratio = %d/%d = %.2f%%" % (res["hits"], n, 100 * res["hit_ratio"]),
                 font=("Helvetica", 12, "bold"), bg="#eef3fb", fg=HIT).pack(side="left")
        tk.Label(line, text="Miss ratio = %d/%d = %.2f%%" % (res["faults"], n, 100 * res["miss_ratio"]),
                 font=("Helvetica", 12, "bold"), bg="#eef3fb", fg=FAULT).pack(side="left", padx=(24, 0))




        n_frames = len(res["steps"][0]["frames"]) if n else 0
        # cell size grows with the font size (Windows display scaling)
        cell = max(36, tkfont.Font(font=("Helvetica", 9, "bold")).measure("Miss") + 10,
                     tkfont.Font(font=("Helvetica", 11, "bold")).measure("00") + 14)
        head_w = max(104, tkfont.Font(font=FONT_B).measure("Hit / Miss") + 20)
        height = 12 + cell * (n_frames + 3)
        frame, canvas = scroll_canvas(tab, height)
        frame.pack(fill="x", pady=(2, 6))

        view = {"res": res, "canvas": canvas, "cur": n - 1, "all": True, "job": None,
                "cell": cell, "head_w": head_w, "height": height}

        ctl = tk.Frame(tab, bg=PANEL)
        ctl.pack(fill="x")
        for text, cmd in (("|< First", lambda: self.goto(view, 0)),
                             ("< Previous", lambda: self.goto(view, view["cur"] - 1 if not view["all"] else n
- 2)),
                            ("Next >", lambda: self.goto(view, view["cur"] + 1 if not view["all"] else 0)),
                            ("Play", lambda: self.play(view)),
                            ("Show All", lambda: self.goto(view, n - 1, show_all=True))):
            ttk.Button(ctl, text=text, command=cmd).pack(side="left", padx=(0, 6))
        view["pos"] = tk.Label(ctl, text="", font=FONT_B, bg=PANEL, fg=TEXT)
        view["pos"].pack(side="left", padx=10)
        view["msg"] = tk.Label(tab, text="", font=("Helvetica", 11), bg="#fffaf0", fg=TEXT, justify="left",
                                 anchor="w", wraplength=880, padx=12, pady=8,
                                 highlightbackground="#f0d9a8", highlightthickness=1)
        view["msg"].pack(fill="x", pady=(8, 4))
        tk.Label(tab, text="Red cell = page swapped IN at that step (miss). Green column = hit. "
                             "'Swap out' row = page removed from memory. Use Next / Play to watch every swap.",
                   font=("Helvetica", 9), bg=PANEL, fg=MUTED).pack(anchor="w")
        self.draw_steps(view)
        return view

    def goto(self, view, idx, show_all=False):
        n = len(view["res"]["steps"])
        if view["job"]:
            self.after_cancel(view["job"])
            view["job"] = None
        view["cur"] = max(0, min(idx, n - 1))
        view["all"] = show_all
        self.draw_steps(view)

    def play(self, view):
        n = len(view["res"]["steps"])
        start = 0 if view["all"] or view["cur"] >= n - 1 else view["cur"] + 1
        self.goto(view, start)

        def tick():
            if not view["canvas"].winfo_exists():
                return
            if view["cur"] < n - 1:
                view["cur"] += 1
                self.draw_steps(view)
                view["job"] = self.after(900, tick)
            else:
                view["job"] = None
        view["job"] = self.after(900, tick)

    def explain(self, res, i):
        """Plain-language description of what happened at step i."""
        s = res["steps"][i]
        page = s["page"]
        hits = sum(1 for t in res["steps"][:i + 1] if not t["fault"])
        miss = i + 1 - hits
        head = "Step %d: page %s is referenced -> " % (i + 1, page)
        if not s["fault"]:



            text = head + "HIT. Page %s is already in Frame %d, so nothing is swapped." % (
                page, s["frames"].index(page) + 1)
        elif s["victim"] is None:
            text = head + "MISS (page fault). Frame %d is empty, so page %s is swapped IN to Frame %d. " \
                        "Nothing is swapped out." % (s["slot"] + 1, page, s["slot"] + 1)
        else:
            v = s["victim"]
            if res["name"] == "FIFO":
                why = self.REASON["FIFO"]
            elif res["name"] == "LRU":
                last = max(k for k in range(i) if self.refs[k] == v)
                why = "it is the least recently used page (last used at step %d)" % (last + 1)
            else:
                future = self.refs[i + 1:]
                why = ("it is never used again" if v not in future else
                       "it is not needed again until step %d, later than the other pages" % (i + 2 +
future.index(v)))
            text = head + "MISS (page fault). All frames are full, so page %s is swapped OUT of Frame %d\n" \
                        "because %s, and page %s is swapped IN." % (v, s["slot"] + 1, why, page)
        text += "\nSo far: %d hit(s), %d miss(es) -> hit ratio = %d/%d = %.2f%%, miss ratio = %d/%d = %.2f%%" % (
            hits, miss, hits, i + 1, 100.0 * hits / (i + 1), miss, i + 1, 100.0 * miss / (i + 1))
        return text

    def draw_steps(self, view):
        res, c = view["res"], view["canvas"]
        steps = res["steps"]
        n = len(steps)
        cell, head_w = view["cell"], view["head_w"]
        cur, show_all = view["cur"], view["all"]
        n_frames = len(steps[0]["frames"]) if n else 0
        c.delete("all")
        y = 6
        labels = ["Reference"] + ["Frame %d" % (f + 1) for f in range(n_frames)] + ["Hit / Miss", "Swap out"]
        for r, lab in enumerate(labels):
            c.create_text(head_w - 10, y + cell * r + cell / 2, text=lab, anchor="e",
                           font=FONT_B if r in (0, n_frames + 1, n_frames + 2) else FONT, fill=TEXT)
        for j, s in enumerate(steps):
            x = head_w + j * cell
            shown = show_all or j <= cur
            c.create_text(x + cell / 2, y + cell / 2, text=str(s["page"]), font=("Helvetica", 11, "bold"),
                           fill=HEADER if shown else "#b8c0cc")
            for f in range(n_frames):
                yy = y + cell * (f + 1)
                val = s["frames"][f] if shown else None
                new = shown and s["fault"] and s["slot"] == f
                if new:
                    fill = "#fde3e3"
                elif shown and not s["fault"]:
                    fill = "#e6f5ec"
                else:
                    fill = PANEL if val is None else "#f3f6fb"
                c.create_rectangle(x, yy, x + cell, yy + cell, fill=fill, outline=GRID)
                if val is not None:
                    c.create_text(x + cell / 2, yy + cell / 2, text=str(val),
                                   font=("Helvetica", 11, "bold" if new else "normal"),
                                   fill=FAULT if new else TEXT)
            if shown:
                yy = y + cell * (n_frames + 1)
                c.create_text(x + cell / 2, yy + cell / 2, text="Miss" if s["fault"] else "Hit",
                               font=("Helvetica", 9, "bold"), fill=FAULT if s["fault"] else HIT)
                yy += cell
                c.create_text(x + cell / 2, yy + cell / 2,
                               text=("" if s["victim"] is None else str(s["victim"])),
                               font=("Helvetica", 11, "bold"), fill="#8a5a00")



        if not show_all and n:
            x = head_w + cur * cell
            c.create_rectangle(x, y, x + cell, y + cell * (n_frames + 3), outline=ACCENT, width=3)
            c.xview_moveto(max(0.0, (x - 300) / float(head_w + n * cell + 20)))
        c.configure(scrollregion=(0, 0, head_w + n * cell + 20, view["height"]))
        if show_all:
            view["pos"].config(text="Showing all %d steps" % n)
            view["msg"].config(text="Press Next or Play to go through the reference string one step at a time "
                                    "and see every hit, miss and swap.\nTotal: %d hits, %d misses     ->   hit ratio = "
                                    "%.2f%%,   miss ratio = %.2f%%" % (res["hits"], res["faults"],
                                                                    100 * res["hit_ratio"], 100 *
res["miss_ratio"]))
        else:
            view["pos"].config(text="Step %d of %d" % (cur + 1, n))
            view["msg"].config(text=self.explain(res, cur))



# ============================================================================= main window / menu
class OSSimulatorApp(tk.Tk):
    def __init__(self, headless=False):
        super().__init__()
        self.headless = headless          # True only when driven by the screenshot script
        self.title("OS Simulator - Principles of Operating Systems Project")
        # fit the window to the screen (works with Windows display scaling)
        sw, sh = self.winfo_screenwidth(), self.winfo_screenheight()
        w, h = min(1260, sw - 20), min(820, sh - 80)
        self.geometry("%dx%d+%d+%d" % (w, h, max(0, (sw - w) // 2), max(0, (sh - h) // 3)))
        self.minsize(min(900, w), min(560, h))
        if sw < 1300 or sh < 900:
            try:
                 self.state("zoomed")          # maximise on small / scaled screens (Windows)
            except tk.TclError:
                 pass
        self.configure(bg=BG)
        self._style()
        self._menubar()

        top = tk.Frame(self, bg=HEADER, height=54)
        top.pack(fill="x")
        tk.Label(top, text=" OS Simulator", font=("Helvetica", 16, "bold"), bg=HEADER,
fg="white").pack(side="left", pady=12)
        tk.Label(top, text="CPU Scheduling | Contiguous Memory Allocation | Page Replacement          ",
                 font=FONT, bg=HEADER, fg="#c8d6ea").pack(side="right")
        self.body = ttk.Frame(self, style="Body.TFrame")
        self.body.pack(fill="both", expand=True)
        self.screens = {}
        self.current = None
        self.menu_frame = self._main_menu()
        self.show_menu()

    def _style(self):
        s = ttk.Style(self)
        s.theme_use("clam")
        s.configure(".", font=FONT, background=BG, foreground=TEXT)
        s.configure("Body.TFrame", background=BG)
        s.configure("Panel.TFrame", background=PANEL)
        s.configure("Card.TLabelframe", background=PANEL, bordercolor=GRID)
        s.configure("Card.TLabelframe.Label", background=PANEL, font=FONT_B, foreground=HEADER)
        s.configure("TButton", padding=(10, 6), background="#e8ecf3")
        s.configure("Accent.TButton", padding=(10, 7), background=ACCENT, foreground="white", font=FONT_B)
        s.map("Accent.TButton", background=[("active", "#1f57b3")])
        s.configure("Menu.TButton", padding=(18, 14), font=("Helvetica", 13), anchor="w", background=PANEL)
        s.map("Menu.TButton", background=[("active", "#e4ecfa")])
        s.configure("Exit.TButton", padding=(18, 14), font=("Helvetica", 13), anchor="w",
background="#fbeaea")



        s.configure("TNotebook", background=BG, borderwidth=0)
        s.configure("TNotebook.Tab", padding=(8, 5), font=FONT_B)
        s.map("TNotebook.Tab", background=[("selected", PANEL)])
        s.configure("Treeview", rowheight=25, font=FONT, fieldbackground=PANEL, background=PANEL)
        s.configure("Treeview.Heading", font=FONT_B, background="#dde5f1", foreground=HEADER)

    def _menubar(self):
        bar = tk.Menu(self)
        m = tk.Menu(bar, tearoff=0)
        m.add_command(label="Main Menu", command=self.show_menu)
        m.add_separator()
        m.add_command(label="1. CPU Scheduling Algorithms", command=lambda: self.show("cpu"))
        m.add_command(label="2. Contiguous Memory Allocation", command=lambda: self.show("mem"))
        m.add_command(label="3. Page Replacement Algorithms", command=lambda: self.show("page"))
        m.add_separator()
        m.add_command(label="4. Exit", command=self.exit_app)
        bar.add_cascade(label="Simulator", menu=m)
        self.config(menu=bar)

    def _main_menu(self):
        f = ttk.Frame(self.body, style="Body.TFrame")
        inner = tk.Frame(f, bg=BG)
        inner.place(relx=0.5, rely=0.45, anchor="center")
        tk.Label(inner, text="OS Simulator", font=FONT_TITLE, bg=BG, fg=HEADER).pack()
        tk.Label(inner, text="Principles of Operating Systems Project - Fall 2026 (2710)",
                 font=("Helvetica", 11), bg=BG, fg=MUTED).pack(pady=(2, 22))
        tk.Label(inner, text="Select an option from the menu:", font=FONT_B, bg=BG,
fg=TEXT).pack(anchor="w", pady=(0, 6))
        items = [("1.   CPU Scheduling Algorithms", "FCFS, SJF (non-preemptive & preemptive), Round Robin",
                lambda: self.show("cpu"), "Menu.TButton"),
                 ("2.   Contiguous Memory Allocation", "First Fit, Best Fit, Worst Fit",
                lambda: self.show("mem"), "Menu.TButton"),
                 ("3.   Page Replacement Algorithms", "FIFO, Optimal, LRU",
                lambda: self.show("page"), "Menu.TButton"),
                 ("4.   Exit", "Close the simulator", self.exit_app, "Exit.TButton")]
        for text, desc, cmd, style in items:
            ttk.Button(inner, text="%s\n       %s" % (text, desc), command=cmd, style=style,
                       width=52).pack(fill="x", pady=5)
        return f

    def _swap(self, frame):
        if self.current is not None:
            self.current.pack_forget()
        frame.pack(fill="both", expand=True)
        self.current = frame

    def show_menu(self):
        self._swap(self.menu_frame)

    def show(self, key):
        if key not in self.screens:
            cls = {"cpu": CPUScreen, "mem": MemoryScreen, "page": PageScreen}[key]
            self.screens[key] = cls(self)
        self._swap(self.screens[key])
        return self.screens[key]

    def exit_app(self):
        if self.headless or messagebox.askyesno("Exit", "Do you want to exit?"):
            self.destroy()



if __name__ == "__main__":
    OSSimulatorApp().mainloop()
