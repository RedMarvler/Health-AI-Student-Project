import re

from pathlib import Path
from tkinter import *

from tkextrafont import Font

from firebase_auth import AuthError

BG, HEADER, MSG = "#2c2c2c", "#3c3c3c", "#616161"
BTN, TEXT, ERR = "#9a9a9a", "#e6e6e6", "#ff7b7b"
BASE = Path(__file__).parent

COMMON = {"password", "12345678", "123456789", "qwerty", "abc123", "letmein", "iloveyou", "admin", "welcome", "11111111"}

LEVELS = {
    1: ("Weak",   "#ff7b7b", 0.25),
    2: ("Fair",   "#ffb347", 0.50),
    3: ("Good",   "#e6d15a", 0.75),
    4: ("Strong", "#6fcf97", 1.00),
}

def password_strength(pw):
    """Return 0 for empty, otherwise a level from 1 (weak) to 4 (strong)."""
    if not pw:
        return 0
    if pw.lower() in COMMON or len(pw) < 6:
        return 1
    score = 0
    score += len(pw) >= 8
    score += len(pw) >= 12
    score += bool(re.search(r"[a-z]", pw) and re.search(r"[A-Z]", pw))
    score += bool(re.search(r"\d", pw))
    score += bool(re.search(r"[^\w\s]", pw))
    if len(set(pw)) < len(pw) / 2:
        score -= 1
    score = max(0, min(score, 5))
    return 1 if score <= 1 else 2 if score == 2 else 3 if score == 3 else 4

class LoginWindow(Tk):
    """Shows a login/sign-up form. When it closes, check auth.signed_in."""

    def __init__(self, auth):
        super().__init__()
        self.auth = auth
        self.mode = "login"
        self._timer = None
        self.geometry("420x560")
        self.title("Health Support AI - Log in")
        self.configure(bg=BG)
        self.resizable(False, False)

        icon = PhotoImage(file=BASE / "Images" / "icon.png")
        self.iconphoto(True, icon)
        self.logo = icon.subsample(max(1, icon.width() // 60))

        Font(self, file=str(BASE / "Fonts" / "Montserrat-ExtraBold.ttf"))
        Font(self, file=str(BASE / "Fonts" / "Lora-VariableFont_wght.ttf"))
        self.T_FONT = ("Montserrat ExtraBold", 20)
        self.B_FONT = ("Lora", 12)

        Label(self, image=self.logo, bg=BG).pack(pady=(30, 5))
        Label(self, text="Health AI", bg=BG, fg=TEXT, font=self.T_FONT).pack(pady=(0, 20))

        self.email = self.field(self, "Email")
        self.password = self.field(self, "Password", show="•")

        # Confirm password: only shown in sign-up mode
        self.confirm_row = Frame(self, bg=BG)
        self.confirm = self.field(self.confirm_row, "Confirm password", show="•")

        self.meter_row = Frame(self, bg=BG)
        self.meter = Canvas(self.meter_row, height=6, bg=MSG, highlightthickness=0)
        self.meter.pack(fill="x", padx=40)
        self.meter_label = Label(self.meter_row, text="", bg=BG, fg=TEXT, font=("Lora", 10), anchor="w")
        self.meter_label.pack(fill="x", padx=40)
        self.meter_bar = self.meter.create_rectangle(0, 0, 0, 6, width=0)

        self.password.bind("<KeyRelease>", self.update_meter)

        self.msg = Label(self, text="", bg=BG, fg=ERR, font=self.B_FONT, wraplength=340, justify="center")
        self.msg.pack(pady=(10, 0))

        row = Frame(self, bg=BG)
        row.pack(pady=15)
        self.primary = self.button(row, self.submit)
        self.toggle_btn = self.button(row, self.toggle)
        self.update_mode()

        for e in (self.email, self.password, self.confirm):
            e.bind("<Return>", self.submit)
        self.email.focus_set()

    def show(self, text, color=ERR, seconds=3):
        if self._timer:
            self.after_cancel(self._timer)
            self._timer = None
        self.msg.configure(text=text, fg=color)
        if text and seconds:
            self._timer = self.after(int(seconds * 1000), lambda: self.msg.configure(text=""))

    def field(self, parent, label, show=""):
        Label(parent, text=label, bg=BG, fg=TEXT, font=self.B_FONT, anchor="w").pack(
            fill="x", padx=40)
        e = Entry(parent, bg=MSG, fg="white", insertbackground="white", relief="flat",
                  bd=0, font=self.B_FONT, show=show)
        e.pack(fill="x", padx=40, pady=(2, 10), ipady=6)
        return e

    def button(self, parent, cmd):
        b = Button(parent, font=self.B_FONT, bg=BTN, fg="black", activebackground="#b5b5b5",
                   relief="flat", bd=0, padx=20, pady=6, command=cmd)
        b.pack(side="left", padx=8)
        return b

    def update_mode(self):
        self.show("")
        if self.mode == "signup":
            self.confirm_row.pack(fill="x", before=self.msg)
            self.primary.configure(text="Create account")
            self.toggle_btn.configure(text="Back to log in")
            self.meter_row.pack(fill="x", before=self.confirm_row)
            self.update_meter()
        else:
            self.meter_row.pack_forget()
            self.confirm_row.pack_forget()
            self.confirm.delete(0, END)
            self.primary.configure(text="Log in")
            self.toggle_btn.configure(text="Sign up")

    def update_meter(self, event=None):
        level = password_strength(self.password.get())
        self.meter.update_idletasks()
        width = self.meter.winfo_width()
        if level == 0:
            self.meter.coords(self.meter_bar, 0, 0, 0, 6)
            self.meter_label.configure(text="")
            return
        label, color, frac = LEVELS[level]
        self.meter.coords(self.meter_bar, 0, 0, width * frac, 6)
        self.meter.itemconfigure(self.meter_bar, fill=color)
        self.meter_label.configure(text=f"Strength: {label}", fg=color)

    def toggle(self):
        self.mode = "signup" if self.mode == "login" else "login"
        self.update_mode()

    def submit(self, event=None):
        self.show("")                       
        email, password = self.email.get().strip(), self.password.get()
        if not email or not password:
            self.show("Enter your email and password.")
            return
        if self.mode == "signup" and password != self.confirm.get():
            self.show("Passwords don't match.")
            return
        if self.mode == "signup" and password_strength(password) < 2:
            self.show("Password is too weak. Use 8+ characters with a mix of letters, numbers and symbols.")
            return

        self.show("Please wait...", TEXT, seconds=None)   
        self.update_idletasks()
        action = self.auth.sign_up if self.mode == "signup" else self.auth.sign_in
        try:
            action(email, password)
        except AuthError as e:
            self.show(str(e))              
            return
        self.destroy()