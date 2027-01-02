import base64, hashlib, hmac, json, secrets, time
from threading import Lock
from dataclasses import dataclass
from voice_receptionist.core.config import get_settings

_USED = {}
_LOCK = Lock()


@dataclass(frozen=True)
class Principal:
    user_id: int
    role: str


def _secret():
    value = get_settings().ws_ticket_secret
    if not value: raise RuntimeError("WS_TICKET_SECRET must be configured.")
    return value.encode()


def issue_ws_ticket(user_id: int, role: str, ttl=60):
    payload = {"uid": int(user_id), "role": role, "exp": int(time.time()) + ttl, "nonce": secrets.token_urlsafe(12)}
    body = base64.urlsafe_b64encode(json.dumps(payload, separators=(",", ":")).encode()).decode().rstrip("=")
    return body + "." + hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()


def verify_ws_ticket(ticket: str):
    try:
        body, sig = ticket.split(".", 1)
        expected = hmac.new(_secret(), body.encode(), hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected): return None
        payload = json.loads(base64.urlsafe_b64decode(body + "=" * (-len(body) % 4)))
        now = time.time()
        if payload["exp"] < now: return None
        with _LOCK:
            for nonce, expiry in list(_USED.items()):
                if expiry < now: _USED.pop(nonce, None)
            if payload["nonce"] in _USED: return None
            _USED[payload["nonce"]] = payload["exp"]
        return Principal(user_id=int(payload["uid"]), role=str(payload["role"]))
    except Exception:
        return None
