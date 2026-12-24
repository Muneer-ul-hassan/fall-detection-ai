# Client pilot deployment notes

## Pilot scope (one camera)
1. Fixed room camera, wide view, person fully visible standing and on floor.
2. Run on a small CPU box / existing PC: `cli run <rtsp-or-camera>`.
3. Tune `warning_angle_deg`, `alert_angle_deg`, `lying_hold_seconds` on
   staged falls + normal activities (sit, bend, lie on bed, pick up object).
4. Wire one alert channel first: webhook to client system, or Telegram.
5. One week false-alarm log review before calling it live.

## Before production claims
- Labelled evaluation (precision/recall, false alarms/day) on client-like footage.
- Night/low-light check, occlusion check, multi-person behaviour.
- Alert delivery retry + heartbeat monitoring (camera offline = alert).
- Privacy: process locally, store events not video unless client asks.
- This is an assistive alert tool, not a medical/safety-certified device.

## Pricing shape (internal note, not in README)
Demo is free to show. Pilot = fixed fee per camera setup + tuning.
Product = per-camera monthly for monitoring/alerts/dashboard hosting.
