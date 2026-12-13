import re
from tkinter import *
from tkinter.scrolledtext import ScrolledText
from tkextrafont import Font
from pathlib import Path

from avatar import load_icon
from themes import get_theme

BASE = Path(__file__).parent

EMOJI_RE = re.compile(
    "[\U0001F000-\U0001FAFF\u2300-\u23FF\u2600-\u27BF\u2B00-\u2BFF]"
    "[\ufe0f\u200d\U0001F3FB-\U0001F3FF]*"
)

# Markdown patterns
HR_RE = re.compile(r"^\s*([*\-_])(\s*\1){2,}\s*$")
HEAD_RE = re.compile(r"^(#{1,6})\s+(.*)$")
BULLET_RE = re.compile(r"^(\s*)[*\-+]\s+(.*)$")
NUM_RE = re.compile(r"^(\s*)(\d+)[.)]\s+(.*)$")
INLINE_RE = re.compile(
    r"\*\*\*(.+?)\*\*\*"
    r"|\*\*(.+?)\*\*"
    r"|\*(?!\s)(.+?)(?<!\s)\*"
    r"|`(.+?)`"
)


class Window(Tk):
    def __init__(self, on_send, on_new, on_search, on_settings, theme=None):
        super().__init__()
        self.on_send, self.on_new, self.on_search = on_send, on_new, on_search
        self.on_settings = on_settings
        self.t = theme or get_theme(None)
        self.avatar_img = None
        self.busy = False
        self._think_job = None
        self._think_dots = 0
        self.buttons = []                     # recoloured by apply_theme

        self.geometry("1200x800")
        self.title("Health Support AI")

        icon = PhotoImage(file=BASE / "Images" / "icon.png")
        self.iconphoto(True, icon)
        self.logo = icon.subsample(max(1, icon.width() // 40))

        self.get_fonts()
        self.build_header()
        self.body = Frame(self)
        self.body.pack(fill="both", expand=True)
        self.build_sidebar(self.body)
        self.build_chat(self.body)
        self.apply_theme(self.t)

    def get_fonts(self):
        Font(self, file=str(BASE / "Fonts" / "Montserrat-ExtraBold.ttf"))
        Font(self, file=str(BASE / "Fonts" / "Lora-VariableFont_wght.ttf"))
        self.T_FONT = ("Montserrat ExtraBold", 20)
        self.B_FONT = ("Lora", 12)

        emoji_file = BASE / "Fonts" / "NotoEmoji-VariableFont_wght.ttf"
        if emoji_file.exists():
            Font(self, file=str(emoji_file))
            self.E_FONT = ("Noto Emoji", 12)
        else:
            self.E_FONT = None

    def build_header(self):
        self.header = Frame(self, height=60)
        self.header.pack(fill="x")
        self.header.pack_propagate(False)
        self.title_label = Label(
            self.header, image=self.logo, text="  Health AI", compound="left",
            font=self.T_FONT,
        )
        self.title_label.pack(side="left", padx=10)

        # profile picture + name, top right (click to open settings)
        self.avatar_label = Label(self.header, cursor="hand2")
        self.avatar_label.pack(side="right", padx=(8, 15))
        self.name_label = Label(self.header, text="", font=self.B_FONT, cursor="hand2")
        self.name_label.pack(side="right")
        for w in (self.avatar_label, self.name_label):
            w.bind("<Button-1>", lambda e: self.on_settings())

    def set_profile(self, name, avatar):
        self.avatar_img = avatar              # keep a reference or Tk drops the image
        self.avatar_label.configure(image=avatar)
        self.name_label.configure(text=name)

    def build_sidebar(self, parent):
        self.side = Frame(parent, width=200)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)

        # settings button, bottom left
        self.gear = load_icon(BASE / "Images" / "settings.png", 18)
        self.buttons.append(Button(
            self.side, text="  Settings", image=self.gear, compound="left",
            command=self.on_settings, font=self.B_FONT,
            relief="flat", bd=0, anchor="w", padx=10, pady=8,
        ))
        self.buttons[-1].pack(side="bottom", fill="x", padx=10, pady=10)

        for label, cmd in (("+  New", self.on_new), ("⌕ Search", self.on_search)):
            b = Button(
                self.side, text=label, command=cmd, font=self.B_FONT,
                relief="flat", bd=0, anchor="w", padx=10, pady=8,
            )
            b.pack(fill="x", padx=10, pady=(10, 0))
            self.buttons.append(b)

    def build_chat(self, parent):
        self.main = Frame(parent)
        self.main.pack(side="left", fill="both", expand=True)

        self.bar = Canvas(self.main, height=46, highlightthickness=0)
        self.bar.pack(side="bottom", fill="x", padx=20, pady=20)

        self.entry = Entry(self.bar, relief="flat", bd=0, font=self.B_FONT)
        self.entry_win = self.bar.create_window(0, 23, window=self.entry, anchor="w")
        self.bar.bind("<Configure>", self.draw_bar)
        self.entry.bind("<Return>", self.submit)
        self.entry.focus_set()

        self.history = ScrolledText(
            self.main, font=self.B_FONT, wrap="word", relief="flat",
            highlightthickness=0, padx=6, pady=6, state="disabled",
        )
        self.setup_tags()
        self.history.pack(fill="both", expand=True, padx=20, pady=(20, 0))

    def setup_tags(self):
        """Fonts and spacing only; colours are set in apply_theme."""
        h, (name, size) = self.history, self.B_FONT
        h.tag_configure("thinking", font=(name, size, "italic"))
        h.tag_configure("sender", font=(name, size, "bold"))
        h.tag_configure("bold", font=(name, size, "bold"))
        h.tag_configure("italic", font=(name, size, "italic"))
        h.tag_configure("bolditalic", font=(name, size, "bold italic"))
        h.tag_configure("code", font=("Courier New", size - 1))
        h.tag_configure("codeblock", font=("Courier New", size - 1), lmargin1=15, lmargin2=15)
        for level, pts in ((1, size + 8), (2, size + 4), (3, size + 2)):
            h.tag_configure(f"h{level}", font=(name, pts, "bold"), spacing1=10, spacing3=4)
        if self.E_FONT:
            h.tag_configure("emoji", font=self.E_FONT)

    def apply_theme(self, t):
        """Recolour every widget. Safe to call at any time, chat history is kept."""
        self.t = t
        self.configure(bg=t["BG"])

        self.header.configure(bg=t["HEADER"])
        self.title_label.configure(bg=t["HEADER"], fg=t["TEXT"])
        self.name_label.configure(bg=t["HEADER"], fg=t["TEXT"])
        self.avatar_label.configure(bg=t["HEADER"])

        self.side.configure(bg=t["SIDE"])
        for b in self.buttons:
            b.configure(bg=t["BTN"], fg=t["BTN_TEXT"], activebackground=t["BTN_ACTIVE"],
                        activeforeground=t["BTN_TEXT"])

        for w in (self.body, self.main, self.bar):
            w.configure(bg=t["BG"])
        self.entry.configure(
            bg=t["MSG"], fg=t["ENTRY_TEXT"], insertbackground=t["ENTRY_TEXT"],
            disabledbackground=t["MSG"], disabledforeground=t["DISABLED"],
        )

        self.history.configure(bg=t["BG"], fg=t["TEXT"])
        self.history.frame.configure(bg=t["BG"])
        h = self.history
        h.tag_configure("thinking", foreground=t["MUTED"])
        h.tag_configure("hr", foreground=t["MUTED"])
        h.tag_configure("code", background=t["CODE"])
        h.tag_configure("codeblock", background=t["CODE"])

        self.draw_bar()

    def draw_bar(self, event=None):
        w, h = self.bar.winfo_width(), self.bar.winfo_height()
        if w <= 1 or h <= 1:                  # not laid out yet; <Configure> will call again
            return
        c = self.t["MSG"]
        self.bar.delete("pill")
        r = h / 2
        self.bar.create_arc(0, 0, h, h, start=90, extent=180, fill=c, outline=c, tags="pill")
        self.bar.create_arc(w - h, 0, w, h, start=270, extent=180, fill=c, outline=c, tags="pill")
        self.bar.create_rectangle(r, 0, w - r, h, fill=c, outline=c, tags="pill")
        self.bar.tag_lower("pill")
        self.bar.coords(self.entry_win, r, h / 2)
        self.bar.itemconfigure(self.entry_win, width=w - h)

    def submit(self, event=None):
        text = self.entry.get().strip()
        if not text or self.busy:
            return
        self.entry.delete(0, END)
        self.add_message("You", text)
        self.set_busy(True)
        self.on_send(text)

    def add_message(self, sender, text):
        self.stop_thinking()
        self.history.configure(state="normal")
        self.history.insert(END, f"{sender}: ", "sender")
        if sender == "You":
            self.insert_text(text + "\n")
        else:
            self.render_markdown(text)
        self.history.insert(END, "\n")
        self.history.configure(state="disabled")
        self.history.see(END)

    def clear_history(self):
        self.history.configure(state="normal")
        self.history.delete("1.0", END)
        self.history.configure(state="disabled")

    def set_busy(self, busy):
        self.busy = busy
        self.entry.configure(state="disabled" if busy else "normal")
        if busy:
            self.start_thinking()
        else:
            self.stop_thinking()
            self.entry.focus_set()

    def render_markdown(self, text):
        in_code = False
        for line in text.split("\n"):
            if line.strip().startswith("```"):
                in_code = not in_code
                continue
            if in_code:
                self.insert_text(line + "\n", ("codeblock",))
                continue

            if HR_RE.match(line):
                self.insert_text("─" * 40 + "\n", ("hr",))
                continue

            m = HEAD_RE.match(line)
            if m:
                self.insert_inline(m.group(2), (f"h{min(len(m.group(1)), 3)}",))
                self.insert_text("\n")
                continue

            m = BULLET_RE.match(line)
            if m:
                tag = self.list_tag(len(m.group(1).replace("\t", "    ")) // 2)
                self.insert_text("•\t", (tag,))
                self.insert_inline(m.group(2), (tag,))
                self.insert_text("\n", (tag,))
                continue

            m = NUM_RE.match(line)
            if m:
                tag = self.list_tag(len(m.group(1).replace("\t", "    ")) // 2)
                self.insert_text(f"{m.group(2)}.\t", (tag,))
                self.insert_inline(m.group(3), (tag,))
                self.insert_text("\n", (tag,))
                continue

            self.insert_inline(line, ())
            self.insert_text("\n")

    def list_tag(self, level):
        level = min(level, 4)
        tag, left = f"list{level}", 15 + level * 20
        self.history.tag_configure(tag, lmargin1=left, lmargin2=left + 20, tabs=(left + 20,))
        return tag

    def insert_inline(self, text, tags=()):
        pos = 0
        for m in INLINE_RE.finditer(text):
            self.insert_text(text[pos:m.start()], tags)
            bi, b, i, c = m.groups()
            if bi:
                self.insert_text(bi, tags + ("bolditalic",))
            elif b:
                self.insert_text(b, tags + ("bold",))
            elif i:
                self.insert_text(i, tags + ("italic",))
            else:
                self.insert_text(c, tags + ("code",))
            pos = m.end()
        self.insert_text(text[pos:], tags)

    def insert_text(self, text, tags=()):
        pos = 0
        for m in EMOJI_RE.finditer(text):
            self.history.insert(END, text[pos:m.start()], tags)
            clean = m.group().replace("\ufe0f", "").replace("\u200d", "")
            self.history.insert(END, clean, tags + ("emoji",))
            pos = m.end()
        self.history.insert(END, text[pos:], tags)

    def start_thinking(self):
        self.stop_thinking()
        self._think_dots = 0
        self._think_tick()

    def _think_tick(self):
        h = self.history
        h.configure(state="normal")
        ranges = h.tag_ranges("thinking")
        if ranges:
            h.delete(ranges[0], ranges[1])
        dots = "." * (self._think_dots % 3 + 1)
        h.insert(END, f"Health AI is thinking{dots}", "thinking")
        h.configure(state="disabled")
        h.see(END)
        self._think_dots += 1
        self._think_job = self.after(400, self._think_tick)

    def stop_thinking(self):
        if self._think_job:
            self.after_cancel(self._think_job)
            self._think_job = None
        ranges = self.history.tag_ranges("thinking")
        if ranges:
            self.history.configure(state="normal")
            self.history.delete(ranges[0], ranges[1])
            self.history.configure(state="disabled")
