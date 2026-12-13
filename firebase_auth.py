import os
import time

import requests
from dotenv import load_dotenv

load_dotenv()
API_KEY = os.getenv("FIREBASE_API_KEY")
DB_URL = (os.getenv("FIREBASE_DB_URL") or "").rstrip("/")
if not API_KEY or not DB_URL:
    raise ValueError("FIREBASE_API_KEY / FIREBASE_DB_URL missing in .env")

AUTH_URL = "https://identitytoolkit.googleapis.com/v1/accounts"
REFRESH_URL = "https://securetoken.googleapis.com/v1/token"

FRIENDLY = {
    "EMAIL_EXISTS": "An account with this email already exists.",
    "INVALID_EMAIL": "That email address isn't valid.",
    "MISSING_PASSWORD": "Please enter a password.",
    "INVALID_LOGIN_CREDENTIALS": "Wrong email or password.",
    "INVALID_PASSWORD": "Wrong email or password.",
    "EMAIL_NOT_FOUND": "Wrong email or password.",
    "USER_DISABLED": "This account has been disabled.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": "Too many attempts. Try again later.",
    "CREDENTIAL_TOO_OLD_LOGIN_REQUIRED": "Please log in again to change your password.",
}


class AuthError(Exception):
    pass


class FirebaseAuth:
    def __init__(self):
        self.uid = self.email = self.id_token = self.refresh_token = None
        self.expires_at = 0

    @property
    def signed_in(self):
        return self.uid is not None

    def sign_up(self, email, password):
        self._store(self._post("signUp", email, password))

    def sign_in(self, email, password):
        self._store(self._post("signInWithPassword", email, password))

    def sign_out(self):
        self.uid = self.email = self.id_token = self.refresh_token = None
        self.expires_at = 0

    @property
    def token(self):
        """A valid ID token, refreshed automatically (they expire after ~1 hour)."""
        if self.refresh_token and time.time() > self.expires_at - 60:
            try:
                r = requests.post(
                    REFRESH_URL, params={"key": API_KEY}, timeout=10,
                    data={"grant_type": "refresh_token", "refresh_token": self.refresh_token},
                )
                r.raise_for_status()
                d = r.json()
                self.id_token = d["id_token"]
                self.refresh_token = d["refresh_token"]
                self.expires_at = time.time() + int(d["expires_in"])
            except (requests.RequestException, KeyError, ValueError):
                raise AuthError("Session expired. Please log in again.")
        return self.id_token

    def _call(self, action, payload):
        try:
            r = requests.post(
                f"{AUTH_URL}:{action}", params={"key": API_KEY}, timeout=10, json=payload,
            )
        except requests.RequestException:
            raise AuthError("Can't reach the server. Check your internet connection.")
        data = r.json()
        if r.status_code != 200:
            code = data.get("error", {}).get("message", "UNKNOWN")
            key = code.split(" ")[0]          # e.g. "WEAK_PASSWORD : Password should be..."
            if key == "WEAK_PASSWORD":
                raise AuthError("Password must be at least 6 characters.")
            raise AuthError(FRIENDLY.get(key, f"Error: {code}"))
        return data

    def _post(self, action, email, password):
        return self._call(action, {"email": email, "password": password,
                                   "returnSecureToken": True})

    def change_password(self, current, new):
        """Re-verify the current password, then set the new one."""
        if not self.signed_in:
            raise AuthError("Not signed in.")
        try:
            self._store(self._post("signInWithPassword", self.email, current))
        except AuthError as e:
            if str(e) == FRIENDLY["INVALID_LOGIN_CREDENTIALS"]:
                raise AuthError("Current password is incorrect.")
            raise
        self._store(self._call("update", {"idToken": self.id_token, "password": new,
                                          "returnSecureToken": True}))

    def _store(self, d):
        self.uid = d["localId"]
        self.email = d["email"]
        self.id_token = d["idToken"]
        self.refresh_token = d["refreshToken"]
        self.expires_at = time.time() + int(d["expiresIn"])