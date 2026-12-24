from __future__ import annotations
import math
from dataclasses import dataclass
from enum import Enum

class FallState(str, Enum):
    NORMAL = "NORMAL"
    WARNING = "WARNING"
    ALERT = "ALERT"
    NO_PERSON = "NO_PERSON"

def torso_angle(keypoints) -> float:
    """Angle of shoulder->hip axis from vertical, degrees. COCO 5,6,11,12."""
    if keypoints is None or len(keypoints) < 13:
        raise ValueError("need at least 13 COCO keypoints")
    sx = (keypoints[5][0] + keypoints[6][0]) / 2
    sy = (keypoints[5][1] + keypoints[6][1]) / 2
    hx = (keypoints[11][0] + keypoints[12][0]) / 2
    hy = (keypoints[11][1] + keypoints[12][1]) / 2
    if hy == sy:
        return 90.0
    return abs(math.degrees(math.atan2(sx - hx, hy - sy)))

@dataclass
class Observation:
    timestamp: float
    angle_deg: float | None
    box_width: float = 0.0
    box_height: float = 0.0
    confidence: float = 0.0

@dataclass
class Transition:
    state: FallState
    timestamp: float
    angle_deg: float | None
    alert_due: bool = False

class FallStateMachine:
    """Lying alone is not a fall: alert needs wide/lying posture held in time,
    then a cooldown prevents alert spam. Pure logic, unit-tested, no ML deps."""
    def __init__(self, warning_angle_deg=30.0, alert_angle_deg=55.0,
                 lying_hold_seconds=1.0, alert_cooldown_seconds=60.0):
        self.warning = warning_angle_deg
        self.alert_angle = alert_angle_deg
        self.hold = lying_hold_seconds
        self.cooldown = alert_cooldown_seconds
        self.state = FallState.NO_PERSON
        self._lying_since: float | None = None
        self._last_alert: float | None = None

    def update(self, obs: Observation) -> Transition:
        if obs.angle_deg is None:
            self._lying_since = None
            self.state = FallState.NO_PERSON
            return Transition(self.state, obs.timestamp, None)
        wide = obs.box_width > obs.box_height
        lying = obs.angle_deg >= self.alert_angle and wide
        if lying:
            if self._lying_since is None:
                self._lying_since = obs.timestamp
            held = obs.timestamp - self._lying_since
            if held >= self.hold:
                self.state = FallState.ALERT
                due = self._last_alert is None or obs.timestamp - self._last_alert >= self.cooldown
                if due:
                    self._last_alert = obs.timestamp
                return Transition(self.state, obs.timestamp, obs.angle_deg, due)
            self.state = FallState.WARNING
        elif obs.angle_deg >= self.warning:
            self._lying_since = None
            self.state = FallState.WARNING
        else:
            self._lying_since = None
            self.state = FallState.NORMAL
        return Transition(self.state, obs.timestamp, obs.angle_deg)
