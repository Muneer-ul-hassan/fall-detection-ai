from __future__ import annotations
import json
from dataclasses import dataclass, field
from pathlib import Path

@dataclass
class Settings:
    model_path: str = "yolov8n-pose.pt"
    confidence: float = 0.35
    warning_angle_deg: float = 30.0
    alert_angle_deg: float = 55.0
    lying_hold_seconds: float = 1.0
    alert_cooldown_seconds: float = 60.0
    camera_id: str = "room-1"
    webhook_url: str = ""
    telegram_bot_token_env: str = "TELEGRAM_BOT_TOKEN"
    telegram_chat_id_env: str = "TELEGRAM_CHAT_ID"
    dashboard_host: str = "127.0.0.1"
    dashboard_port: int = 8080
    extra: dict = field(default_factory=dict)

    def validate(self) -> "Settings":
        if not 0 < self.confidence <= 1:
            raise ValueError("confidence must be in (0, 1]")
        if not 0 <= self.warning_angle_deg < self.alert_angle_deg <= 90:
            raise ValueError("angles must satisfy 0 <= warning < alert <= 90")
        if self.lying_hold_seconds < 0 or self.alert_cooldown_seconds < 0:
            raise ValueError("timings must be non-negative")
        return self

def load_settings(path: str | Path | None = None) -> Settings:
    if path is None:
        return Settings().validate()
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    known = {f for f in Settings.__dataclass_fields__ if f != "extra"}
    values = {k: v for k, v in data.items() if k in known}
    values["extra"] = {k: v for k, v in data.items() if k not in known}
    return Settings(**values).validate()
