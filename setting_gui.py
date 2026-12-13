from tkinter import *
from tkinter import filedialog

from avatar import make_avatar, encode_photo
from firebase_auth import AuthError
from themes import (DEFAULT_THEME, CUSTOM_NAME, DEFAULT_CUSTOM, clean_custom,
                    get_theme, theme_names)
from custom_theme_gui import CustomThemeDialog

MAX_NAME = 30  # Limit the characters for the name


class SettingsWindow(Toplevel):
    def __init__(self, parent, auth, profile, on_save, on_theme, on_custom, on_preview, font):
        """
        on_save(profile_dict)   -> None or an error message
        on_theme(theme_name)    -> None or an error message (saves the choice)
        on_custom(colours)      -> None or an error message (saves + selects the custom theme)
        on_preview(palette)     -> shows a palette in the main window without saving it
        """
        super().__init__(parent)
        self.auth, self.on_save, self.font = auth, on_save, font
        self.on_theme, self.on_custom, self.on_preview = on_theme, on_custom, on_preview
        self.photo = profile.get("photo", "")
        self.theme_name = profile.get("theme", DEFAULT_THEME)
        self.custom = clean_custom(profile.get("custom"))
        self.t = get_theme(self.theme_name, self.custom)
        self._timer = None
        self._msg_key = "ERR"

        # widgets that apply_theme recolours
        self.frames, self.labels, self.entries = [], [], []
        self.buttons, self.dividers, self.swatches = [], [], {}

        self.title("Settings")
        self.resizable(False, False)
        self.transient(parent)

        w, h = 460, 860
        x = parent.winfo_rootx() + (parent.winfo_width() - w) // 2
        y = parent.winfo_rooty() + max(0, (parent.winfo_height() - h) // 2)
        self.geometry(f"{w}x{h}+{x}+{y}")

        # --- profile pic ---
        self.heading("Profile", 4).pack(pady=(18, 8))
        self.preview = Label(self)
        self.preview.pack()
        self.refresh_preview()

        row = self.frame(self)
        row.pack(pady=10)
        self.button(row, "Change photo", self.choose_photo)
        self.button(row, "Remove", self.remove_photo)

        # --- name ---
        self.name = self.field("Display name", value=profile.get("name", ""))
        self.button(self, "Save profile", self.save_profile, pack=False).pack(pady=(0, 6))

        self.divider()

        # --- theme ---
        self.heading("Theme", 2).pack(pady=(0, 6))
        theme_row = self.frame(self)
        theme_row.pack(pady=(0, 6))
        for name in theme_names():
            # each button previews its own theme's colours (styled in apply_theme)
            b = Button(
                theme_row, text=name, command=lambda n=name: self.choose_theme(n),
                font=self.font, relief="flat", bd=0, padx=8, pady=5, highlightthickness=2,
            )
            b.pack(side="left", padx=3)
            self.swatches[name] = b
        self.button(self, "Create / edit custom theme", self.open_editor, pack=False
                    ).pack(pady=(4, 0))

        self.divider()

        # --- password ---
        self.heading("Change password", 2).pack(pady=(0, 6))
        self.current = self.field("Current password", show="•")
        self.new = self.field("New password", show="•")
        self.confirm = self.field("Confirm new password", show="•")
        self.button(self, "Update password", self.change_password, pack=False).pack(pady=(0, 6))

        self.msg = Label(self, text="", font=font, wraplength=340)
        self.msg.pack(pady=6)

        self.name.bind("<Return>", lambda e: self.save_profile())
        self.confirm.bind("<Return>", lambda e: self.change_password())
        self.name.focus_set()

        self.apply_theme(self.t)
        self.wait_visibility()
        self.grab_set()  # block the main window while open

    # ---------- widget helpers ----------
    def frame(self, parent):
        f = Frame(parent)
        self.frames.append(f)
        return f

    def heading(self, text, extra):
        lbl = Label(self, text=text, font=(self.font[0], self.font[1] + extra, "bold"))
        self.labels.append(lbl)
        return lbl

    def divider(self):
        d = Frame(self, height=1)
        d.pack(fill="x", padx=40, pady=12)
        self.dividers.append(d)

    def field(self, label, show="", value=""):
        lbl = Label(self, text=label, font=self.font, anchor="w")
        lbl.pack(fill="x", padx=40)
        self.labels.append(lbl)
        e = Entry(self, relief="flat", bd=0, font=self.font, show=show)
        e.insert(0, value)
        e.pack(fill="x", padx=40, pady=(2, 8), ipady=5)
        self.entries.append(e)
        return e

    def button(self, parent, text, cmd, pack=True):
        b = Button(parent, text=text, command=cmd, font=self.font,
                   relief="flat", bd=0, padx=16, pady=5)
        if pack:
            b.pack(side="left", padx=6)
        self.buttons.append(b)
        return b

    def apply_theme(self, t):
        self.t = t
        self.configure(bg=t["BG"])
        for f in self.frames:
            f.configure(bg=t["BG"])
        for lbl in self.labels:
            lbl.configure(bg=t["BG"], fg=t["TEXT"])
        for d in self.dividers:
            d.configure(bg=t["MSG"])
        for e in self.entries:
            e.configure(bg=t["MSG"], fg=t["ENTRY_TEXT"], insertbackground=t["ENTRY_TEXT"])
        for b in self.buttons:
            b.configure(bg=t["BTN"], fg=t["BTN_TEXT"], activebackground=t["BTN_ACTIVE"],
                        activeforeground=t["BTN_TEXT"])
        self.preview.configure(bg=t["BG"])
        self.msg.configure(bg=t["BG"], fg=t[self._msg_key])
        for name, b in self.swatches.items():       # outline marks the selected theme
            th = get_theme(name, self.custom)
            edge = t["TEXT"] if name == self.theme_name else t["BG"]
            b.configure(bg=th["BG"], fg=th["TEXT"], activebackground=th["MSG"],
                        activeforeground=th["TEXT"], highlightbackground=edge,
                        highlightcolor=edge)

    def show(self, text, key="ERR", seconds=4):
        """key is a palette colour name: ERR, OK or TEXT."""
        if self._timer:
            self.after_cancel(self._timer)
            self._timer = None
        self._msg_key = key
        self.msg.configure(text=text, fg=self.t[key])
        if text and seconds:
            self._timer = self.after(seconds * 1000, lambda: self.msg.configure(text=""))

    # ---------- theme ----------
    def choose_theme(self, name):
        if name == CUSTOM_NAME and not self.custom:
            self.open_editor()                      # nothing to use yet, so make one
            return
        if name == self.theme_name:
            return
        self.theme_name = name
        self.apply_theme(get_theme(name, self.custom))
        self.report(self.on_theme(name), f"Theme changed to {name}.")

    def report(self, err, ok_text):
        if err:
            self.show(err, "ERR")
        else:
            self.show(ok_text, "OK")

    def open_editor(self):
        before = self.t
        dialog = CustomThemeDialog(
            self, self.custom or DEFAULT_CUSTOM, self.font,
            on_change=self.preview_custom, on_save=self.save_custom,
            on_cancel=lambda: self.show_palette(before),
        )
        self.wait_window(dialog)
        self.grab_set()                             # take the grab back from the dialog

    def show_palette(self, palette):
        """Preview a palette here and in the main window, without saving."""
        self.apply_theme(palette)
        self.on_preview(palette)

    def preview_custom(self, colours):
        self.show_palette(get_theme(CUSTOM_NAME, colours))

    def save_custom(self, colours):
        self.custom = clean_custom(colours)
        self.theme_name = CUSTOM_NAME
        self.apply_theme(get_theme(CUSTOM_NAME, self.custom))
        self.report(self.on_custom(self.custom), "Custom theme saved.")

    # ---------- profile ----------
    def refresh_preview(self):
        self.avatar = make_avatar(self.photo, 96)  # keep a reference
        self.preview.configure(image=self.avatar)

    def choose_photo(self):
        path = filedialog.askopenfilename(
            parent=self, title="Choose a profile picture",
            filetypes=[("Images", "*.png *.jpg *.jpeg *.gif *.bmp *.webp"), ("All files", "*.*")])
        if not path:
            return
        try:
            self.photo = encode_photo(path)
        except Exception:
            self.show("Couldn't open that image.")
            return
        self.refresh_preview()
        self.show("Photo selected. Click “Save profile” to keep it.", "TEXT")

    def remove_photo(self):
        self.photo = ""
        self.refresh_preview()
        self.show("Photo removed. Click “Save profile” to keep it.", "TEXT")

    def save_profile(self):
        name = self.name.get().strip()
        if len(name) > MAX_NAME:
            self.show(f"Name must be {MAX_NAME} characters or fewer.")
            return
        err = self.on_save({"name": name, "photo": self.photo})
        self.show(err, "ERR") if err else self.show("Profile saved.", "OK")

    # ---------- password ----------
    def change_password(self):
        cur, new, conf = self.current.get(), self.new.get(), self.confirm.get()
        if not cur or not new:
            self.show("Fill in your current and new password.")
            return
        if new != conf:
            self.show("New passwords don't match.")
            return
        if len(new) < 6:
            self.show("Password must be at least 6 characters.")
            return
        self.show("Please wait...", "TEXT", seconds=None)
        self.update_idletasks()
        try:
            self.auth.change_password(cur, new)
        except AuthError as e:
            self.show(str(e))
            return
        for e in (self.current, self.new, self.confirm):
            e.delete(0, END)
        self.show("Password updated.", "OK")