import json
import os
import queue
import threading
import time
import uuid
import requests
from pathlib import Path
from firebase_auth import AuthError
from firebase_db import load_chats, save_chats

from dotenv import load_dotenv
import google.generativeai as genai

load_dotenv()
API_KEY = os.getenv("GOOGLE_API_KEY")
if not API_KEY:
    raise ValueError("No KEY in .env")

genai.configure(api_key=API_KEY)

SYSTEM = (
    "You are a health information assistant. Only answer questions about health, medicine, "
    "fitness, nutrition, sleep and mental wellbeing; politely decline anything else. "
    "Give general information, not diagnoses. For serious or persistent symptoms, recommend "
    "seeing a doctor, and for emergencies tell the user to contact local emergency services."
)
def _model(name=""):
    system = SYSTEM
    if name:
        system += (f" The user's display name is {name}. Address them by it "
                   "occasionally and naturally, not in every message.")
    return genai.GenerativeModel("models/gemini-3.5-flash", system_instruction=system)

class ChatSession:
    def __init__(self, data=None):
        data = data or {}
        self.id = data.get("id", uuid.uuid4().hex)
        self.created = data.get("created", time.strftime("%Y-%m-%d %H:%M"))
        self.updated = data.get("updated", self.created)
        self.messages = data.get("messages", [])
        self.replies = queue.Queue()
        self._name = ""
        self.chat = _model().start_chat(history=self._gemini_history())

    def _gemini_history(self):
        return [
            {"role": "user" if m["sender"] == "You" else "model", "parts": [m["text"]]}
            for m in self.messages if m["in_history"]
        ]

    @property
    def has_history(self):
        return any(m["in_history"] for m in self.messages)

    @property
    def title(self):
        for m in self.messages:
            if m["sender"] == "You":
                return m["text"][:40] + ("..." if len(m["text"]) > 40 else "")
        return "(empty chat)"

    def touch(self):
        self.updated = time.strftime("%Y-%m-%d %H:%M:%S")

    def to_dict(self):
        return {"id": self.id, "created": self.created, "updated": self.updated,
                "messages": self.messages}

    def add_local(self, user_text, reply):
        self.messages.append({"sender": "You", "text": user_text, "in_history": False})
        self.messages.append({"sender": "Health AI", "text": reply, "in_history": False})
        self.touch()

    def ask(self, prompt, name=""):
        if name != self._name:
            self._name = name
            self.chat = _model(name).start_chat(history=self._gemini_history())
        user_msg = {"sender": "You", "text": prompt, "in_history": False}
        self.messages.append(user_msg)
        self.touch()
        threading.Thread(target=self._worker, args=(prompt, user_msg), daemon=True).start()

    def _worker(self, prompt, user_msg):
        try:
            text = self.chat.send_message(prompt).text
            user_msg["in_history"] = True
            self.messages.append({"sender": "Health AI", "text": text, "in_history": True})
            self.touch()
            self.replies.put(("Health AI", text))
        except Exception as e:
            self.replies.put(("Error", str(e)))


def load_sessions(auth):
    try:
        data = load_chats(auth)
    except (requests.RequestException, AuthError):
        return []

    sessions = []
    for d in data:
        if not isinstance(d, dict) or not isinstance(d.get("messages"), list):
            continue
        if not all(
            isinstance(m, dict) and {"sender", "text", "in_history"} <= m.keys()
            for m in d["messages"]
        ):
            continue
        sessions.append(ChatSession(d))
    return sessions



def save_sessions(auth, sessions):
    try:
        save_chats(auth, [s.to_dict() for s in sessions if s.messages])
    except (requests.RequestException, AuthError) as e:
        print("Could not save chats:", e)