from tkinter import *
from tkinter import colorchooser

from themes import CUSTOM_KEYS, DEFAULT_CUSTOM, build_theme, norm_hex


class CustomThemeDialog(Toplevel):
    """Pick the six theme colours. Changes preview live; Save keeps them, Cancel undoes them.

    on_change(colours) - called on every edit so the app can preview it
    on_save(colours)   - called when Save is pressed
    on_cancel()        - called when Cancel is pressed (or the window is closed)
    """

    def __init__(self, parent, colours, font, on_change, on_save, on_cancel):
        super().__init__(parent)
        self.font = font
        self.colours = dict(colours)
        self.on_change, self.on_save, self.on_cancel = on_change, on_save, on_cancel

        self.frames, self.labels, self.buttons = [], [], []
        self.chips, self.entries = {}, {}

        self.title("Custom theme")
        self.resizable(False, False)
        self.transient(parent)
        w, h = 400, 500
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        head = Label(self, text="Custom theme", font=(font[0], font[1] + 4, "bold"))
        head.pack(pady=(18, 4))
        self.labels.append(head)

        hint = Label(self, text="Click a colour box, or type a hex code like #1a2b3c.\n"
                                "Changes preview live.", font=font, justify="center")
        hint.pack(pady=(0, 12))
        self.labels.append(hint)

        for key, label in CUSTOM_KEYS:
            row = Frame(self)
            row.pack(fill="x", padx=40, pady=6)
            self.frames.append(row)

            lbl = Label(row, text=label, font=font, anchor="w", width=12)
            lbl.pack(side="left")
            self.labels.append(lbl)

            chip = Button(row, width=4, relief="flat", bd=0, highlightthickness=2,
                          command=lambda k=key: self.pick(k))
            chip.pack(side="left", padx=(0, 10), ipady=2)
            self.chips[key] = chip

            entry = Entry(row, width=10, font=font, relief="flat", bd=0)
            entry.pack(side="left", ipady=4)
            entry.bind("<KeyRelease>", lambda e, k=key: self.typed(k))
            self.entries[key] = entry

        self.error = Label(self, text="", font=font)
        self.error.pack(pady=(10, 0))

        btns = Frame(self)
        btns.pack(pady=18)
        self.frames.append(btns)
        for text, cmd in (("Reset", self.reset), ("Cancel", self.cancel), ("Save", self.save)):
            b = Button(btns, text=text, command=cmd, font=font,
                       relief="flat", bd=0, padx=16, pady=5)
            b.pack(side="left", padx=6)
            self.buttons.append(b)

        self.protocol("WM_DELETE_WINDOW", self.cancel)
        self.refresh_fields()
        self.apply_theme(build_theme(self.colours))
        self.wait_visibility()
        self.grab_set()

    # ---------- colours ----------
    def refresh_fields(self):
        for key, _ in CUSTOM_KEYS:
            c = self.colours[key]
            self.chips[key].configure(bg=c, activebackground=c)
            self.entries[key].delete(0, END)
            self.entries[key].insert(0, c)

    def pick(self, key):
        _, hex_colour = colorchooser.askcolor(color=self.colours[key], parent=self,
                                              title="Choose a colour")
        if hex_colour:
            self.colours[key] = norm_hex(hex_colour) or self.colours[key]
            self.refresh_fields()
            self.changed()

    def typed(self, key):
        value = norm_hex(self.entries[key].get())
        if value is None:
            self.error.configure(text="Not a valid hex colour yet.", fg=self.t["ERR"])
            return
        self.error.configure(text="")
        self.colours[key] = value
        self.chips[key].configure(bg=value, activebackground=value)
        self.changed()

    def changed(self):
        self.on_change(dict(self.colours))
        self.apply_theme(build_theme(self.colours))

    def reset(self):
        self.colours = dict(DEFAULT_CUSTOM)
        self.error.configure(text="")
        self.refresh_fields()
        self.changed()

    def save(self):
        self.on_save(dict(self.colours))
        self.destroy()

    def cancel(self):
        self.on_cancel()
        self.destroy()

    def apply_theme(self, t):
        self.t = t
        self.configure(bg=t["BG"])
        for f in self.frames:
            f.configure(bg=t["BG"])
        for lbl in self.labels:
            lbl.configure(bg=t["BG"], fg=t["TEXT"])
        self.error.configure(bg=t["BG"], fg=t["ERR"])
        for e in self.entries.values():
            e.configure(bg=t["MSG"], fg=t["ENTRY_TEXT"], insertbackground=t["ENTRY_TEXT"])
        for b in self.buttons:
            b.configure(bg=t["BTN"], fg=t["BTN_TEXT"], activebackground=t["BTN_ACTIVE"],
                        activeforeground=t["BTN_TEXT"])
        for chip in self.chips.values():
            chip.configure(highlightbackground=t["TEXT"], highlightcolor=t["TEXT"])