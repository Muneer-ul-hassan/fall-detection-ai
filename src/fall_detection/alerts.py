from __future__ import annotations
import json, os, urllib.request
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone

@dataclass
class AlertEvent:
    camera_id: str
    state: str
    angle_deg: float | None
    confidence: float = 0.0
    message: str = "Possible fall detected"
    created_at: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())
    def to_json(self) -> str:
        return json.dumps(asdict(self))

class ConsoleAlert:
    def send(self, event: AlertEvent) -> bool:
        print("[ALERT]", event.to_json()); return True

class WebhookAlert:
    """POST JSON to a client endpoint (Zapier/Make/own server). Stub-safe:
    empty URL = dry run, returns False without network."""
    def __init__(self, url: str = "", timeout: float = 5.0):
        self.url, self.timeout = url, timeout
    def send(self, event: AlertEvent) -> bool:
        if not self.url:
            return False
        req = urllib.request.Request(self.url, data=event.to_json().encode(),
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=self.timeout) as r:
            return 200 <= r.status < 300

class TelegramAlert:
    """Credentials from environment only, never hard-coded."""
    def __init__(self, token_env="TELEGRAM_BOT_TOKEN", chat_env="TELEGRAM_CHAT_ID"):
        self.token, self.chat = os.getenv(token_env, ""), os.getenv(chat_env, "")
    def send(self, event: AlertEvent) -> bool:
        if not self.token or not self.chat:
            return False
        url = f"https://api.telegram.org/bot{self.token}/sendMessage"
        data = json.dumps({"chat_id": self.chat,
            "text": f"{event.message} | camera={event.camera_id} angle={event.angle_deg}"}).encode()
        req = urllib.request.Request(url, data=data,
            headers={"Content-Type": "application/json"}, method="POST")
        with urllib.request.urlopen(req, timeout=5) as r:
            return 200 <= r.status < 300

class AlertDispatcher:
    def __init__(self, channels=None):
        self.channels = channels or [ConsoleAlert()]
    def dispatch(self, event: AlertEvent) -> dict[str, bool]:
        results = {}
        for ch in self.channels:
            try:
                results[type(ch).__name__] = bool(ch.send(event))
            except Exception:
                results[type(ch).__name__] = False
        return results
