#!/usr/bin/env python3
"""AI Fall Detection and Alert - YOLOv8n-pose, torso-angle state machine.
Vertical 1080x1920 laskenta-format reel, Instagram safe zones:
title/status/code top, footage centre, pipeline middle, bottom clean."""
import math, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont
from ultralytics import YOLO

W,H=1080,1920
BOLD="/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"
MONO="/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"
MONOB="/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"
def F(p,s): return ImageFont.truetype(p,s)

CODE_TOP=["from ultralytics import YOLO","import cv2, math","model = YOLO('yolov8n-pose.pt')","cap = cv2.VideoCapture('room_cam.mp4')","","while cap.isOpened():","    ok, frame = cap.read()","    if not ok: break","    result = model(frame, verbose=False)[0]","    for box, kpts in zip(result.boxes,","                         result.keypoints):","        person = track(box, kpts)","        state = fall_state(person)"]
CODE_BOT=["def fall_state(p):","    angle = torso_angle(p.shoulders, p.hips)","    wide  = p.box_w > p.box_h","    if angle > 55 and wide:","        return 'ALERT'      # lying posture","    if angle > 30:","        return 'WARNING'    # going down","    return 'NORMAL'","# alert only after 1s lying = fewer","# false alarms from sitting / bending"]

def torso_angle(k):
    # COCO: 5,6 shoulders 11,12 hips
    sx,sy=(k[5][0]+k[6][0])/2,(k[5][1]+k[6][1])/2
    hx,hy=(k[11][0]+k[12][0])/2,(k[11][1]+k[12][1])/2
    return abs(math.degrees(math.atan2(sx-hx, hy-sy))) if hy!=sy else 90

def code_panel(d,y0,y1,lines,scroll,title):
    d.rounded_rectangle([36,y0,900,y1],18,fill=(13,20,28),outline=(38,52,66),width=2)
    d.text((60,y0+14),title,font=F(MONOB,26),fill=(0,220,120))
    lh=36; top=y0+56; visible=int((y1-top-12)//lh)
    off=int(scroll)%len(lines)
    for i in range(visible):
        line=lines[(off+i)%len(lines)]
        col=(150,200,255) if line.strip().startswith(("def ","return","if ","while","for ")) else (205,215,225)
        if line.strip().startswith("#"): col=(110,130,145)
        d.text((60,top+i*lh),line,font=F(MONO,27),fill=col)

def main(src="assets/fall11.mp4",out="output/fall_detection_reel.mp4"):
    model=YOLO("yolov8n-pose.pt")
    cap=cv2.VideoCapture(src); fps_src=cap.get(cv2.CAP_PROP_FPS) or 30
    frames=[]
    while True:
        ok,fr=cap.read()
        if not ok: break
        frames.append(fr)
    cap.release()
    # sample to 30fps timeline, 12s: play 0-6.1s, slow replay fall, CTA hold
    print(f"source {len(frames)} frames @ {fps_src}")
    # detect on every 3rd source frame, interpolate by nearest
    dets={}
    for i in range(0,len(frames),3):
        r=model(frames[i],verbose=False,conf=0.35)[0]
        best=None
        if r.boxes is not None and len(r.boxes):
            for b,k in zip(r.boxes,r.keypoints):
                if int(b.cls[0])!=0: continue
                conf=float(b.conf[0]); xy=b.xyxy[0].tolist(); kp=k.xy[0].tolist()
                if best is None or conf>best[0]: best=(conf,xy,kp)
        dets[i]=best
        if i%60==0: print(i,best[0] if best else None)
    def det_at(i):
        j=min(dets.keys(),key=lambda x:abs(x-i)); return dets[j]
    FPS=30; DUR=12; total=FPS*DUR
    proc=subprocess.Popen(["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24",
        "-s",f"{W}x{H}","-r",str(FPS),"-i","-","-an","-c:v","libx264","-crf","18",
        "-pix_fmt","yuv420p","-movflags","+faststart",out],stdin=subprocess.PIPE)
    alert_since=None
    for n in range(total):
        t=n/FPS
        # timeline mapping to source seconds
        if t<6.1: st=t
        elif t<10: st=1.2+(t-6.1)*(4.9/3.9)   # slow replay of fall
        else: st=6.0
        si=min(int(st*fps_src),len(frames)-1)
        det=det_at(si)
        img=Image.new("RGB",(W,H),(8,12,17)); d=ImageDraw.Draw(img)
        # title top
        d.text((48,152),"AI FALL DETECTION",font=F(BOLD,74),fill=(255,255,255))
        d.text((48,238),"AND ALERT EXPLAINED",font=F(BOLD,58),fill=(0,220,120))
        # status + count top/middle, right side clear
        angle=torso_angle(det[2]) if det else 0
        wide=det and (det[1][2]-det[1][0])>(det[1][3]-det[1][1])
        if det and angle>55 and wide:
            if alert_since is None: alert_since=t
            status="ALERT" if t-alert_since>0.7 else "WARNING"
        elif det and angle>30:
            status="WARNING"; alert_since=None
        else:
            status="NORMAL"; alert_since=None
        scol={"NORMAL":(0,210,110),"WARNING":(255,190,0),"ALERT":(255,60,60)}[status]
        stxt=f"STATUS: {status}"; sw=d.textlength(stxt,font=F(BOLD,38))
        d.rounded_rectangle([48,322,48+sw+56,392],35,fill=scol)
        d.text((76,338),stxt,font=F(BOLD,38),fill=(5,10,8))
        d.text((76+sw+40,338),f"PERSON: {1 if det else 0}",font=F(BOLD,36),fill=(230,238,245))
        # code scroll top
        code_panel(d,416,716,CODE_TOP,t*1.4,"fall_detection.py")
        # footage centre 590..1190 -> use 632..1232 (1080x600)
        fy0=742; fh=600
        fr=cv2.cvtColor(frames[si],cv2.COLOR_BGR2RGB)
        # crop centre to 1080:600 = 1.8 aspect (src 16:9=1.78) near full
        pil=Image.fromarray(fr).resize((1080,608))
        pil=pil.crop((0,4,1080,604))
        img.paste(pil,(0,fy0)); d=ImageDraw.Draw(img)
        if det:
            conf,(x1,y1,x2,y2),kp=det
            sx=1080/1280; sy=600/720
            bx1,by1,bx2,by2=x1*sx,fy0+y1*sy,x2*sx,fy0+y2*sy
            d.rectangle([bx1,by1,bx2,by2],outline=scol,width=6)
            # skeleton
            pairs=[(5,6),(5,7),(7,9),(6,8),(8,10),(5,11),(6,12),(11,12),(11,13),(13,15),(12,14),(14,16)]
            for a,b in pairs:
                if kp[a][0]>0 and kp[b][0]>0:
                    d.line([kp[a][0]*sx,fy0+kp[a][1]*sy,kp[b][0]*sx,fy0+kp[b][1]*sy],fill=(255,255,255),width=4)
            for x,y in kp:
                if x>0: d.ellipse([x*sx-6,fy0+y*sy-6,x*sx+6,fy0+y*sy+6],fill=scol)
            label=f"person {int(conf*100)}%  torso {int(angle)}°"
            tw=d.textlength(label,font=F(BOLD,36))
            lx=min(max(bx1,8),900-tw-24); ly=max(by1-56,fy0+8)
            d.rounded_rectangle([lx,ly,lx+tw+24,ly+50],10,fill=scol)
            d.text((lx+12,ly+6),label,font=F(BOLD,36),fill=(5,10,8))
        # pipeline code middle, ends 1492, bottom clean
        code_panel(d,1366,1602,CODE_BOT,t*0.9,"pipeline: pose -> angle -> alert")
        if t>=10:
            d.rounded_rectangle([36,416,900,716],18,fill=(10,16,22),outline=(0,220,120),width=4)
            d.text((90,460),"Follow for daily",font=F(BOLD,66),fill=(255,255,255))
            d.text((90,540),"AI demos",font=F(BOLD,66),fill=(0,220,120))
            d.text((90,632),"Comment CODE for GitHub",font=F(BOLD,42),fill=(230,238,245))
        proc.stdin.write(np.asarray(img).tobytes())
    proc.stdin.close(); proc.wait()
    print("wrote",out)

if __name__=="__main__":
    main(*(sys.argv[1:3] or []))
