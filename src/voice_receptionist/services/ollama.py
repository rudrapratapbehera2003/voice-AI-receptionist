"""Ollama chat adapter using the standard library."""
import json
from urllib.request import Request,urlopen
from urllib.error import URLError,HTTPError
from voice_receptionist.core.config import get_settings
class OllamaUnavailable(RuntimeError): pass
def generate_reply(messages: list[dict[str,str]]) -> str:
    settings=get_settings()
    payload=json.dumps({"model":settings.ollama_model,"messages":messages,"stream":False,"options":{"temperature":0.2}}).encode()
    req=Request(settings.ollama_base_url.rstrip("/")+"/api/chat",data=payload,headers={"Content-Type":"application/json"},method="POST")
    try:
        with urlopen(req,timeout=90) as response: data=json.loads(response.read().decode())
        return data["message"]["content"].strip()
    except (URLError,HTTPError,TimeoutError,KeyError,ValueError) as exc:
        raise OllamaUnavailable("Ollama is unavailable. Start Ollama and pull the configured model.") from exc
