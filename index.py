import queue
from pathlib import Path
import requests
from firebase_auth import FirebaseAuth, AuthError
from firebase_db import load_profile as db_load_profile, save_profile as db_save_profile
from avatar import make_avatar
from setting_gui import SettingsWindow
from login_gui import LoginWindow
from ai_gui import Window
from create_chat import ChatSession, load_sessions, save_sessions
from intents import IntentFilter
from search_chats import SearchWindow
from themes import DEFAULT_THEME, CUSTOM_NAME, clean_custom, get_theme

BASE = Path(__file__).parent
GREETING = "Hello ! How can I support you today?"


class App:
    def __init__(self, auth):
        self.auth = auth
        self.filter = IntentFilter(BASE / "json" / "intents.json")
        self.sessions = load_sessions(self.auth)
        self.profile = self.load_profile()
        self.current = ChatSession()
        self.sessions.append(self.current)
        self.win = Window(on_send=self.send, on_new=self.new_chat, on_search=self.search,
                          on_settings=self.settings, theme=self.palette())
        self.win.protocol("WM_DELETE_WINDOW", self.close)
        self.refresh_profile()
        self.show(self.current)
        self.poll()

    def save(self):
        save_sessions(self.auth, self.sessions)

    def greeting(self):
        name = self.profile["name"]

        return f"Hello, {name}! How can I support you today?" if name else GREETING

    def load_profile(self):
        try:
            p = db_load_profile(self.auth)

        except (requests.RequestException, AuthError):
            p = {}

        return {"name": p.get("name", ""), "photo": p.get("photo", ""),
                "theme": p.get("theme", DEFAULT_THEME),
                "custom": clean_custom(p.get("custom"))}

    def palette(self):
        return get_theme(self.profile["theme"], self.profile["custom"])

    def refresh_profile(self):
        name = self.profile["name"] or self.auth.email.split("@")[0]
        self.win.set_profile(name, make_avatar(self.profile["photo"], 40))

    def settings(self):
        SettingsWindow(self.win, self.auth, self.profile, self.save_profile,
                       self.set_theme, self.save_custom, self.preview_theme,
                       self.win.B_FONT)

    def save_profile(self, profile):
        """Returns None on success, or an error message for the settings window."""
        # the settings form only edits name + photo, so keep the theme settings
        self.profile = {**self.profile, **profile}
        self.refresh_profile()

        if not self.current.messages:
            self.show(self.current)

        return self.sync_profile()

    def set_theme(self, name):
        """Apply a theme right away and store it. Returns None or an error message."""
        self.profile["theme"] = name
        self.win.apply_theme(self.palette())

        return self.sync_profile()

    def save_custom(self, colours):
        """Store the user's custom colours and switch to the Custom theme."""
        self.profile["custom"] = colours
        self.profile["theme"] = CUSTOM_NAME
        self.win.apply_theme(self.palette())

        return self.sync_profile()

    def preview_theme(self, palette):
        """Show a palette without saving it (used while editing a custom theme)."""
        self.win.apply_theme(palette)

    def sync_profile(self):
        try:
            db_save_profile(self.auth, self.profile)

        except (requests.RequestException, AuthError):
            return "Saved here, but couldn't sync to the server."

        return None

    def show(self, session):
        self.win.clear_history()

        if not session.messages:
            self.win.add_message("Health AI", self.greeting())

        for m in session.messages:
            self.win.add_message(m["sender"], m["text"])

    def send(self, text):
        reply = self.filter.check(text, self.current.has_history)

        if reply:
            self.current.add_local(text, reply)
            self.win.add_message("Health AI", reply)
            self.win.set_busy(False)
            self.save()

        else:
            self.current.ask(text, self.profile["name"])

    def new_chat(self):
        if self.win.busy:
            return

        if self.current.messages:
            self.current = ChatSession()
            self.sessions.append(self.current)

        self.show(self.current)

    def search(self):
        SearchWindow(self.win, self.sessions, self.open_chat, self.delete_chat,
                     self.win.B_FONT, self.palette())

    def delete_chat(self, session):
        if self.win.busy and session is self.current:
            self.win.bell()
            return

        self.sessions.remove(session)

        if session is self.current:
            self.current = ChatSession()
            self.sessions.append(self.current)
            self.show(self.current)

        self.save()

    def open_chat(self, session):
        if self.win.busy or session is self.current:
            return

        if not self.current.messages:
            self.sessions.remove(self.current)

        self.current = session
        self.show(session)

    def poll(self):
        try:
            sender, text = self.current.replies.get_nowait()
            self.win.add_message(sender, text)
            self.win.set_busy(False)
            self.save()

        except queue.Empty:
            pass

        self.win.after(100, self.poll)

    def close(self):
        try:
            self.save()

        finally:
            self.win.destroy()

    def run(self):
        self.win.mainloop()


if __name__ == "__main__":
    auth = FirebaseAuth()
    login = LoginWindow(auth)
    login.mainloop()

    if auth.signed_in:
        App(auth).run()