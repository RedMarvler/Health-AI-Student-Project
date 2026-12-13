import requests

from firebase_auth import DB_URL


def _url(auth):
    return f"{DB_URL}/users/{auth.uid}/chats.json"


def load_chats(auth):
    """Return this user's chats as a list of dicts (empty list if none)."""
    r = requests.get(_url(auth), params={"auth": auth.token}, timeout=10)
    r.raise_for_status()
    data = r.json() or {}
    return list(data.values())


def save_chats(auth, chats):
    payload = {c["id"]: c for c in chats}
    r = requests.put(_url(auth), params={"auth": auth.token}, json=payload, timeout=10)
    r.raise_for_status()


def _profile_url(auth):
    return f"{DB_URL}/users/{auth.uid}/profile.json"


def load_profile(auth):
    """Return {'name': str, 'photo': base64 str} (empty dict if nothing saved yet)."""
    r = requests.get(_profile_url(auth), params={"auth": auth.token}, timeout=10)
    r.raise_for_status()
    data = r.json()
    return data if isinstance(data, dict) else {}


def save_profile(auth, profile):
    r = requests.put(_profile_url(auth), params={"auth": auth.token}, json=profile, timeout=10)
    r.raise_for_status()