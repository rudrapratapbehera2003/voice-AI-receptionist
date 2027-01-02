import secrets
from threading import RLock


class FormMemory:
    """Ephemeral form memory. PII is kept in the session token vault, not this store."""

    def __init__(self):
        self._data = {}
        self._lock = RLock()

    def remember_booking(self, session_id, values, vault):
        safe = {}
        for key, value in values.items():
            if value is None: continue
            if key in ("patient_name", "patient_phone"):
                safe[key + "_ref"] = vault.put(session_id, "form", {"value": str(value)}, {
                    "value": str(value) if key == "patient_name" else "••••" + str(value)[-4:]})
            else:
                safe[key] = str(value)
        with self._lock:
            self._data[session_id] = safe

    def hydrate(self, session_id, fields, vault=None):
        with self._lock:
            values = dict(self._data.get(session_id, {}))
        if vault:
            for key in ("patient_name", "patient_phone"):
                ref = values.pop(key + "_ref", None)
                if ref:
                    try:
                        values[key] = vault.resolve(session_id, ref, "form")["value"]
                    except KeyError:
                        values[key] = None
        hydrated = {k: values.get(k) for k in fields}
        return {"form": "booking", "values": hydrated, "missing_fields": [k for k in fields if not hydrated.get(k)],
                "requires_confirmation": True, "session_ref": session_id}

    def update(self, session_id, values):
        with self._lock: self._data.setdefault(session_id, {}).update(
            {k: v for k, v in values.items() if v is not None})

    def purge(self, session_id):
        with self._lock: self._data.pop(session_id, None)
