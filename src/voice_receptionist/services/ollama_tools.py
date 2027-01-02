"""Ollama function-calling adapter for the receptionist orchestrator."""
import json
from urllib.request import Request, urlopen
from voice_receptionist.core.config import get_settings


def call_tools(messages, tools):
    cfg = get_settings()
    body = json.dumps({"model": cfg.ollama_model, "messages": messages, "tools": tools, "stream": False,
                       "options": {"temperature": 0, "num_ctx": 2048, "num_predict": 256}}).encode()
    req = Request(cfg.ollama_base_url.rstrip("/") + "/api/chat", data=body,
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=90) as response:
            return json.loads(response.read().decode())
    except Exception as exc:
        raise RuntimeError("Ollama tool-calling request failed.") from exc
