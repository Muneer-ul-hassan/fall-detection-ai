import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))
from fall_detection.state import FallState, FallStateMachine, Observation, torso_angle

def kpts(sx, sy, hx, hy):
    k = [[0, 0]] * 17
    k = [list(p) for p in k]
    k[5], k[6], k[11], k[12] = [sx-10, sy], [sx+10, sy], [hx-10, hy], [hx+10, hy]
    return k

def test_torso_angle_upright_and_lying():
    assert torso_angle(kpts(100, 100, 100, 200)) < 1
    assert torso_angle(kpts(200, 100, 100, 100)) == 90

def test_alert_needs_hold_and_cooldown():
    m = FallStateMachine(lying_hold_seconds=1.0, alert_cooldown_seconds=60)
    assert m.update(Observation(0, 10, 50, 100)).state == FallState.NORMAL
    assert m.update(Observation(1, 40, 80, 100)).state == FallState.WARNING
    assert m.update(Observation(2, 80, 120, 60)).state == FallState.WARNING
    tr = m.update(Observation(3.1, 85, 120, 60))
    assert tr.state == FallState.ALERT and tr.alert_due
    tr2 = m.update(Observation(4, 85, 120, 60))
    assert tr2.state == FallState.ALERT and not tr2.alert_due

def test_no_person_resets():
    m = FallStateMachine()
    m.update(Observation(0, 80, 120, 60))
    assert m.update(Observation(1, None)).state == FallState.NO_PERSON
