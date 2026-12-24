from __future__ import annotations
import argparse, json, time
from pathlib import Path
from .alerts import AlertDispatcher, AlertEvent, ConsoleAlert, TelegramAlert, WebhookAlert
from .config import load_settings
from .dashboard import StatusStore, serve
from .detector import PoseDetector
from .state import FallStateMachine, Observation, torso_angle

def process(source, settings, max_frames=None):
    try:
        import cv2
    except ImportError:
        raise SystemExit("Missing dependencies. Run: pip install -r requirements.txt")
    if not str(source).isdigit() and not Path(source).exists():
        raise SystemExit(f"Video not found: {source}\nTry the bundled sample: fall-detection demo")
    cap = cv2.VideoCapture(int(source) if str(source).isdigit() else source)
    if not cap.isOpened():
        raise SystemExit(f"cannot open source: {source}")
    detector = PoseDetector(settings.model_path, settings.confidence)
    machine = FallStateMachine(settings.warning_angle_deg, settings.alert_angle_deg,
                               settings.lying_hold_seconds, settings.alert_cooldown_seconds)
    dispatcher = AlertDispatcher([ConsoleAlert(), WebhookAlert(settings.webhook_url),
                                  TelegramAlert(settings.telegram_bot_token_env,
                                                settings.telegram_chat_id_env)])
    store = StatusStore(); frames = 0; started = time.time()
    while True:
        ok, frame = cap.read()
        if not ok or (max_frames and frames >= max_frames):
            break
        frames += 1
        det = detector.detect(frame)
        now = time.time() - started
        if det is None:
            obs = Observation(now, None)
        else:
            x1, y1, x2, y2 = det.box_xyxy
            obs = Observation(now, torso_angle(det.keypoints), x2 - x1, y2 - y1, det.confidence)
        tr = machine.update(obs)
        store.update(state=tr.state.value, camera_id=settings.camera_id, angle_deg=tr.angle_deg)
        print(json.dumps({"t": round(now, 2), "state": tr.state.value, "angle": tr.angle_deg}))
        if tr.alert_due:
            event = AlertEvent(settings.camera_id, tr.state.value, tr.angle_deg, obs.confidence)
            store.add_alert(json.loads(event.to_json()))
            print("dispatch", dispatcher.dispatch(event))
    cap.release()
    return frames

def main(argv=None):
    p = argparse.ArgumentParser(prog="fall-detection")
    sub = p.add_subparsers(dest="cmd", required=True)
    run = sub.add_parser("run"); run.add_argument("source", help="video path or camera index")
    run.add_argument("--config"); run.add_argument("--max-frames", type=int)
    demo = sub.add_parser("demo", help="run bundled assets/sample.mp4")
    demo.add_argument("--config"); demo.add_argument("--max-frames", type=int)
    dash = sub.add_parser("dashboard"); dash.add_argument("--config")
    args = p.parse_args(argv)
    settings = load_settings(args.config)
    if args.cmd == "demo":
        sample = Path(__file__).resolve().parents[2] / "assets" / "sample.mp4"
        if not sample.exists():
            sample = Path.cwd() / "assets" / "sample.mp4"
        process(str(sample), settings, args.max_frames)
    elif args.cmd == "run":
        process(args.source, settings, args.max_frames)
    else:
        serve(host=settings.dashboard_host, port=settings.dashboard_port)

if __name__ == "__main__":
    main()
