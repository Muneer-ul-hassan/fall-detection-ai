# AI Fall Detection and Alert

CPU-friendly fall detection for a room camera: YOLO pose keypoints feed a
torso-angle state machine, and a held lying posture raises an alert instead
of firing on every bend or sit-down.

**Status: working demo / pilot-ready core.** The detection logic, alert
channels, and dashboard stub are in place and unit-tested. It is not a
medical device and has not been clinically validated.

## How it works

```
camera / video -> YOLOv8n-pose keypoints -> torso angle + box shape
               -> state machine (NORMAL / WARNING / ALERT)
               -> alert dispatch (console / webhook / Telegram)
               -> dashboard status (HTML + /api/status JSON)
```

- Upright torso (angle < 30 deg): `NORMAL`
- Going down (angle >= 30 deg): `WARNING`
- Lying posture (angle >= 55 deg, box wider than tall) held for
  `lying_hold_seconds` (default 1s): `ALERT`
- Alert cooldown (default 60s) prevents alert spam while a person stays down
- Lying alone is not treated as a fall without the held-posture rule, which
  cuts false alarms from sitting, bending, and lying down on purpose

## Quick start (clone and run)

Requires Python 3.10-3.12. First install downloads PyTorch/Ultralytics
(large, one time) and the `yolov8n-pose.pt` weights (about 7 MB, automatic).

```bash
git clone https://github.com/Muneer-ul-hassan/fall-detection-ai.git
cd fall-detection-ai
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
pip install -e .
fall-detection demo
```

`demo` runs the bundled sample clip (`assets/sample.mp4`, GMDCSA-24,
MIT-licensed, see `assets/SAMPLE_SOURCE.md`) and prints one JSON line per
frame. Expected result: state moves `NORMAL` -> `WARNING` -> `ALERT`, then an
alert dispatch line. That is the same demo shown in the project video.

Your own video or webcam:

```bash
fall-detection run path/to/your-video.mp4 --config config/default.json
fall-detection run 0              # webcam
fall-detection dashboard          # http://127.0.0.1:8080
```

No install alternative: `PYTHONPATH=src python3 -m fall_detection.cli demo`
(Windows PowerShell: `$env:PYTHONPATH="src"; python -m fall_detection.cli demo`).

Troubleshooting: `Video not found` means the path is wrong, run from the repo
root or use `fall-detection demo`. `Missing dependencies` means the venv is not
active or `pip install -r requirements.txt` was skipped. CPU only is fine;
the sample takes well under a minute on a normal laptop.

## Configuration

All thresholds live in `config/default.json`: confidence, warning/alert
angles, lying hold time, alert cooldown, camera id, webhook URL, dashboard
host/port. Telegram credentials are read from environment variables
(`TELEGRAM_BOT_TOKEN`, `TELEGRAM_CHAT_ID`), never hard-coded. An empty
webhook URL is a safe dry run.

## Project structure

```
src/fall_detection/
  config.py     settings + validation
  detector.py   YOLO pose wrapper (lazy ML import)
  state.py      torso angle + fall state machine (pure logic)
  alerts.py     console / webhook / Telegram alert channels
  dashboard.py  stdlib HTTP dashboard + /api/status + /health
  cli.py        run video/camera, serve dashboard
config/default.json
tests/          unit tests for logic, config, alerts, dashboard store
demo/           vertical reel builder used for the social demo video
docs/           deployment notes for a client pilot
```

## Tests

```bash
python3 -m pytest tests -q
```

Logic tests run without the ML stack: the state machine, config loader,
alert dispatcher, and dashboard store have no heavy dependencies.

## Honest metrics

No accuracy number is claimed for this repo yet, on purpose:

- Verified qualitatively on 2 staged fall clips from the GMDCSA-24 dataset
  (MIT-licensed) plus 1 staged stock clip; the state machine moved
  NORMAL -> WARNING -> ALERT on each, with person confidence roughly
  82-92% in the demo renders. That is a demo check, not a benchmark.
- Not yet measured: precision/recall on a labelled test set, false alarms
  per day in a real room, night/low-light performance, multi-person rooms,
  occlusion (furniture, blankets), and camera-angle sensitivity.
- Known limits: single best person per frame, fixed camera assumed,
  pose quality drops in low light and when the body is partly hidden.

Next validation step before any client deployment: run the labelled
GMDCSA-24 fall/ADL clips through `cli run`, record true/false alerts, and
publish precision/recall from that run. Until then, treat this as a
pilot core, not a proven safety product.

## Demo

A vertical 1080x1920 demo reel (clean footage centre, code panel separate,
status NORMAL -> WARNING -> ALERT) is built by `demo/reel_builder.py`.
Footage sources and licences are noted in the demo folder; no third-party
creator footage is copied.

## Use case / pilot offer

Homes with elderly residents, care facilities, and hospitals that already
have room cameras: add fall alerting on top of existing footage, alerts to
a webhook (Zapier/Make/your server) or Telegram, status on a local
dashboard. Pilot scope: one camera, threshold tuning on your room,
false-alarm review. See `docs/DEPLOYMENT.md`.

## Licence

Code in this repo: MIT (see `LICENSE`). Model weights and datasets keep
their own licences (Ultralytics YOLO, GMDCSA-24 MIT).
