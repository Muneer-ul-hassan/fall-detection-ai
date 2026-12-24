# AI Fall Detection and Alert

YOLOv8n-pose keypoints + torso-angle state machine. Standing = NORMAL,
going down = WARNING, lying posture held ~1s = ALERT. Runs on CPU.

Vertical 1080x1920 reel layout (Instagram safe zones): title and status
top, scrolling code panel top, clean footage centre with only detection
box/skeleton/label, pipeline code middle, bottom strip left clean for
platform UI, follow CTA at the end over the centre.

Footage: GMDCSA-24 fall sample (MIT-licensed dataset sample via
karemdm/fall-detection-alert). Reference format studied from
@laskentatechltd and safe-zone advice reel Dg6x99WzwX5; no footage copied.

Run: `python3 fall_detection.py assets/fall11.mp4 output/fall_detection_reel.mp4`
