```python
import asyncio
import datetime
import json
import math
import os
import subprocess
import time
import urllib.parse
import urllib.request
import wave

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FPS = 24
OUT_MP4 = "out_reel.mp4"
VOICE_MP3 = "voice.mp3"
VOICE_WAV = "voice.wav"
SFX_WAV = "sfx.wav"

BRAND_HANDLE = "ENGI.DECODED"

# Rotating viral animated story-explainer episodes:
# Alternates between Engineering Machines & AI Se Paise Kaise Kamaye!
EPISODES = [
    {
        "category": "ENGINEERING DECODED",
        "visual": "turbine",
        "accent": (0, 235, 255),
        "bg": (6, 12, 22),
        "title": "Jet Engine bina petrol aag ke bina itni speed kaise deta hai? | Engi.decoded",
        "hashtags": "#engineering #jetengine #machines #howitworks #engidecoded #reelsindia #sciencefacts",
        "speech": (
            "क्या आपने सोचा है कि एक जेट इंजन इतना भारी प्लेन हवा में कैसे उड़ाता है? "
            "इसके अंदर चार स्टेज काम करते हैं। "
            "पहले स्टेज में बड़ा फैन बाहर की ठंडी हवा अंदर खींचता है। "
            "दूसरा: कंप्रेसर उस हवा को तीस गुना दबाव से दबा देता है। "
            "तीसरा: फ्यूल जलने से यह हवा भयानक गर्मी के साथ फैलती है। "
            "और चौथा: नोजल से तेज़ झटके के साथ बाहर निकलती है—जो प्लेन को आगे धकेलता है। "
            "ऐसे ही इंजीनियरिंग रहस्यों के लिए Engi decoded को फॉलो करो।"
        ),
        "scenes": [
            ("HOOK", "JET ENGINE\nKAISE CHALTA HAI?", "4 Steps. Zero Magic."),
            ("STAGE 1", "INTAKE FAN", "Thandi hawa andar kheenchta hai"),
            ("STAGE 2", "COMPRESSOR", "Hawa ko 30x dabaa deta hai"),
            ("STAGE 3", "COMBUSTION", "Fuel + pressure = massive energy"),
            ("STAGE 4", "EXHAUST THRUST", "Newton's 3rd law -> Full speed!"),
            ("FOLLOW", "ENGI.DECODED", "Roz aise engineering visuals!"),
        ],
    },
    {
        "category": "AI MONEY GUIDE",
        "visual": "ai_nodes",
        "accent": (80, 255, 165),
        "bg": (6, 16, 14),
        "title": "AI se bina coding paise kamane ke 3 real tarike | Engi.decoded",
        "hashtags": "#aimoney #aitools #sidehustle #automation #engidecoded #reelsindia #onlineearning",
        "speech": (
            "दो हजार छब्बीस में एआई से पैसे कमाने के लिए कोडिंग आना जरूरी नहीं है। "
            "पहला तरीका: ऑटोमेटेड कंटेंट पेज बनाओ—एआई स्क्रिप्ट, वॉइस और वीडियो बनाकर रोज पोस्ट करेगा। "
            "दूसरा तरीका: लोकल बिजनेस के लिए एआई चैटबॉट और व्हाट्सएप ऑटोमेशन सेटअप करो। "
            "और तीसरा: एआई से थंबनेल, पोस्टर और प्रोमो वीडियो बनाकर फ्रीलांसिंग शुरू करो। "
            "सिर्फ एक स्किल पकड़ो और रोज तीस मिनट काम करो। ऐसी स्मार्ट गाइड्स के लिए फॉलो करो।"
        ),
        "scenes": [
            ("HOOK", "AI SE PAISE\nKAISE KAMAYE?", "No Coding Needed!"),
            ("IDEA #1", "AUTOMATED REELS PAGE", "Script + Voice + Video autopilot"),
            ("IDEA #2", "AI BUSINESS BOTS", "Local shops ko automation becho"),
            ("IDEA #3", "AI DESIGN SERVICE", "Thumbnails, posters & promo ads"),
            ("FORMULA", "1 SKILL x 30 MIN/DAY", "Consistency = Real income"),
            ("FOLLOW", "ENGI.DECODED", "Save & Share with a friend!"),
        ],
    },
    {
        "category": "ENGINEERING DECODED",
        "visual": "gears",
        "accent": (255, 185, 45),
        "bg": (16, 12, 8),
        "title": "Chhota gear bade gear ko ghuma kar 10x taqat kaise deta hai? | Engi.decoded",
        "hashtags": "#mechanicalengineering #gears #physics #torque #engidecoded #machines #reelsindia",
        "speech": (
            "एक छोटी सी मोटर भारी कार या क्रेन को कैसे उठा लेती है? "
            "इसका असली जादू है गियर रेशियो। "
            "जब एक छोटा गियर एक बड़े गियर को घुमाता है, तो स्पीड कम हो जाती है... "
            "लेकिन टॉर्क यानी घूमने की ताकत कई गुना बढ़ जाती है। "
            "इसीलिए कार पहले गियर में धीमी चलती है, पर चढ़ाई पर सबसे ज्यादा ताकत देती है। "
            "मशीनों को आसान भाषा में समझने के लिए अभी फॉलो करो।"
        ),
        "scenes": [
            ("HOOK", "CHHOTI MOTOR\nBHARI LOAD KAISE?", "Secret: Gear Ratio!"),
            ("CONCEPT", "SMALL -> BIG GEAR", "Chhota gear fast ghoomta hai"),
            ("RESULT", "SPEED DOWN\nTORQUE UP!", "Taqat kai guna badh jaati hai"),
            ("REAL LIFE", "CAR 1ST GEAR", "Slow speed, maximum pulling power"),
            ("FOLLOW", "ENGI.DECODED", "Engineering made simple!"),
        ],
    },
    {
        "category": "AI MONEY GUIDE",
        "visual": "bars",
        "accent": (165, 120, 255),
        "bg": (11, 8, 22),
        "title": "Ek akele insaan ki AI Workflow se daily time aur paisa kaise bachaye | Engi.decoded",
        "hashtags": "#aiworkflow #productivity #freelancing #aitools2026 #engidecoded #reelsindia",
        "speech": (
            "जो काम करने में पहले पाँच लोग और पूरा दिन लगता था, आज एक अकेला इंसान एआई से एक घंटे में कर लेता है। "
            "स्टेप एक: रिसर्च और आइडिया के लिए एआई चैट यूज करो। "
            "स्टेप दो: स्क्रिप्ट, डिज़ाइन और वीडियो ऑटोमेट करो। "
            "स्टेप तीन: क्लाइंट को सर्विस दो और महीने का रिटेनर चार्ज करो। "
            "टूल सीखने वाला आगे नहीं बढ़ता, टूल से काम निकालने वाला बढ़ता है। अभी सेव और फॉलो करो।"
        ),
        "scenes": [
            ("HOOK", "5 LOGON KA KAAM\nAB 1 INSAAN SE!", "The AI Workflow Secret"),
            ("STEP 1", "AI RESEARCH", "Ideas & trends in 2 minutes"),
            ("STEP 2", "AUTO CREATION", "Script + Voice + Design fast"),
            ("STEP 3", "MONTHLY RETAINER", "Clients ko result becho"),
            ("MINDSET", "USE AI, DON'T JUST\nWATCH AI", "Start building today!"),
            ("FOLLOW", "ENGI.DECODED", "Daily AI + Engineering Reels"),
        ],
    },
]


async def make_voice(text, out_mp3):
    communicate = edge_tts.Communicate(text=text, voice="hi-IN-MadhurNeural", rate="+4%", pitch="-3Hz")
    await communicate.save(out_mp3)


def get_wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def make_tech_bg(path, duration, sr=24000):
    """Sleek subtle tech pulse + atmospheric pad for animated explainer Reels."""
    n = int(sr * duration)
    t = np.linspace(0, duration, n, endpoint=False, dtype=np.float32)

    beat = (t * 1.8) % 1.0
    sub_pulse = 0.14 * np.exp(-beat * 12.0) * np.sin(2 * np.pi * (82 - 38 * beat) * beat)
    pad = (
        0.07 * np.sin(2 * np.pi * 110 * t)
        + 0.05 * np.sin(2 * np.pi * 164.8 * t)
        + 0.03 * np.sin(2 * np.pi * 220 * t)
    ) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.25 * t))

    mix = np.clip(sub_pulse + pad, -0.85, 0.85)
    fi = int(0.8 * sr)
    fo = int(1.2 * sr)
    mix[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    mix[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)

    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


def draw_grid(d, sec, accent, bg):
    # Subtle animated blueprint grid (like Claude explainer animations)
    step = 48
    offset = int((sec * 18) % step)
    gc = (accent[0], accent[1], accent[2], 24)
    for x in range(0, W + step, step):
        d.line([(x, 0), (x, H)], fill=gc, width=1)
    for y in range(-step + offset, H + step, step):
        d.line([(0, y), (W, y)], fill=gc, width=1)


def draw_gear(d, cx, cy, r_out, teeth, angle, color, width=3):
    r_in = r_out * 0.80
    pts = []
    for i in range(teeth * 2):
        a = angle + i * math.pi / teeth
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(pts, fill=(color[0], color[1], color[2], 32), outline=(color[0], color[1], color[2], 220))
    hole = r_out * 0.34
    d.ellipse([cx - hole, cy - hole, cx + hole, cy + hole], fill=(8, 12, 18, 255), outline=(color[0], color[1], color[2], 200), width=width)


def draw_visual(d, visual, sec, scene_idx, accent):
    cx, cy = W // 2, int(H * 0.43)

    if visual == "turbine":
        # Glowing jet engine cross-section + spinning rotor + airflow particles
        d.ellipse([cx - 165, cy - 165, cx + 165, cy + 165], fill=(accent[0], accent[1], accent[2], 22), outline=(accent[0], accent[1], accent[2], 210), width=4)
        d.ellipse([cx - 120, cy - 120, cx + 120, cy + 120], outline=(accent[0], accent[1], accent[2], 120), width=2)
        blades = 10
        speed = 2.2 + scene_idx * 0.7
        for i in range(blades):
            ang = sec * speed + i * (2 * math.pi / blades)
            x1 = cx + math.cos(ang) * 32
            y1 = cy + math.sin(ang) * 32
            x2 = cx + math.cos(ang + 0.25) * 145
            y2 = cy + math.sin(ang + 0.25) * 145
            d.line([(x1, y1), (x2, y2)], fill=(accent[0], accent[1], accent[2], 235), width=8)
        d.ellipse([cx - 34, cy - 34, cx + 34, cy + 34], fill=(accent[0], accent[1], accent[2], 245))
        # Animated airflow streaks
        for k in range(6):
            py = cy - 110 + k * 44
            px = int((sec * 240 + k * 110) % W)
            d.line([(px - 50, py), (px, py)], fill=(accent[0], accent[1], accent[2], 120), width=3)

    elif visual == "gears":
        # Interlocking small driver gear + large driven gear (torque demo)
        draw_gear(d, cx - 98, cy + 28, 72, 10, sec * 2.4, accent)
        draw_gear(d, cx + 78, cy - 22, 128, 18, -sec * 1.33 + 0.16, (255, 235, 160))
        # Torque arrow pulse
        d.arc([cx - 190, cy - 190, cx + 190, cy + 190], start=200, end=200 + int((sec * 80) % 140), fill=(accent[0], accent[1], accent[2], 180), width=4)

    elif visual == "ai_nodes":
        # Animated glowing AI neural network nodes & pulses
        nodes = [
            (cx - 170, cy - 90), (cx - 170, cy + 10), (cx - 170, cy + 110),
            (cx, cy - 120), (cx, cy), (cx, cy + 120),
            (cx + 170, cy - 60), (cx + 170, cy + 60),
        ]
        for i in range(3):
            for j in range(3, 6):
                pulse = 70 + int(110 * (0.5 + 0.5 * math.sin(sec * 3.5 + i + j)))
                d.line([nodes[i], nodes[j]], fill=(accent[0], accent[1], accent[2], pulse), width=3)
        for i in range(3, 6):
            for j in range(6, 8):
                pulse = 70 + int(110 * (0.5 + 0.5 * math.sin(sec * 3.5 + i * 2 + j)))
                d.line([nodes[i], nodes[j]], fill=(accent[0], accent[1], accent[2], pulse), width=3)
        for k, (nx, ny) in enumerate(nodes):
            nr = 18 + int(6 * math.sin(sec * 4 + k))
            d.ellipse([nx - nr - 8, ny - nr - 8, nx + nr + 8, ny + nr + 8], fill=(accent[0], accent[1], accent[2], 45))
            d.ellipse([nx - nr, ny - nr, nx + nr, ny + nr], fill=(accent[0], accent[1], accent[2], 235))

    else:
        # Animated rising productivity / income growth bars
        vals = [0.28, 0.44, 0.62, 0.80, 0.96]
        bar_w = 54
        gap = 28
        start_x = cx - ((len(vals) * bar_w + (len(vals) - 1) * gap) // 2)
        base_y = cy + 150
        grow = min(1.0, (sec % 7.0) / 2.2) if scene_idx == 0 else 1.0
        for i, v in enumerate(vals):
            bh = int(280 * v * (0.35 + 0.65 * grow) * (0.94 + 0.06 * math.sin(sec * 3 + i)))
            x0 = start_x + i * (bar_w + gap)
            d.rounded_rectangle([x0, base_y - bh, x0 + bar_w, base_y], radius=12,
                                fill=(accent[0], accent[1], accent[2], 140 + i * 22),
                                outline=(255, 255, 255, 190), width=2)
        d.line([(start_x - 20, base_y), (start_x + len(vals) * (bar_w + gap), base_y)], fill=(255, 255, 255, 180), width=3)


def render_video(ep, dur):
    total_frames = int(dur * FPS)
    scenes = ep["scenes"]
    seg_len = dur / len(scenes)
    accent = ep["accent"]
    bg = ep["bg"]

    font_tag = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 20)
    font_title = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 46)
    font_sub = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 26)
    font_step = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 24)

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", VOICE_WAV, "-i", SFX_WAV,
        "-filter_complex", "[1:a]volume=1.5,aresample=44100[va];[2:a]volume=0.45,aresample=44100[sa];[va][sa]amix=inputs=2:duration=longest[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "26", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", f"{dur:.2f}", OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for fi in range(total_frames):
        sec = fi / FPS
        idx = min(len(scenes) - 1, int(sec / seg_len))
        local_t = sec - idx * seg_len
        label, headline, subtitle = scenes[idx]

        img = Image.new("RGB", (W, H), bg)
        d = ImageDraw.Draw(img, "RGBA")

        # 1. Animated blueprint grid
        draw_grid(d, sec, accent, bg)

        # 2. Top progress bar
        pct = min(1.0, sec / dur)
        d.rectangle([0, 0, W, 9], fill=(255, 255, 255, 35))
        d.rectangle([0, 0, int(W * pct), 9], fill=(accent[0], accent[1], accent[2], 245))

        # 3. Category pill header
        d.rounded_rectangle([W // 2 - 185, 62, W // 2 + 185, 108], radius=23, fill=(accent[0], accent[1], accent[2], 235))
        d.text((W // 2, 85), f"● {ep['category']}", font=font_tag, fill=(6, 10, 16, 255), anchor="mm")

        # 4. Animated procedural diagram in the center
        draw_visual(d, ep["visual"], sec, idx, accent)

        # 5. Story beat pop-in card below diagram
        pop = max(0.0, 1.0 - min(1.0, local_t / 0.24))
        y_off = int(pop * 32)
        card_y0, card_y1 = int(H * 0.63) + y_off, int(H * 0.87) + y_off
        d.rounded_rectangle([42, card_y0, W - 42, card_y1], radius=28, fill=(8, 12, 22, 205), outline=(accent[0], accent[1], accent[2], 185), width=3)

        d.text((W // 2, card_y0 + 40), label, font=font_step, fill=(accent[0], accent[1], accent[2], 255), anchor="mm")
        d.multiline_text((W // 2, card_y0 + 125), headline, font=font_title, fill=(255, 255, 255, 255),
                         anchor="mm", align="center", spacing=12)
        d.text((W // 2, card_y1 - 44), subtitle, font=font_sub, fill=(215, 228, 240, 220), anchor="mm")

        # 6. Scene dots + handle watermark
        gap = 24
        sx = W // 2 - ((len(scenes) - 1) * gap) // 2
        for k in range(len(scenes)):
            col = (accent[0], accent[1], accent[2], 255) if k == idx else (255, 255, 255, 75)
            d.ellipse([sx + k * gap - 6, H - 95 - 6, sx + k * gap + 6, H - 95 + 6], fill=col)

        d.text((W // 2, H - 52), f"@{BRAND_HANDLE}", font=font_tag, fill=(255, 255, 255, 165), anchor="mm")

        proc.stdin.write(np.asarray(img, dtype=np.uint8).tobytes())

    proc.stdin.close()
    proc.wait()


def publish_instagram_reel(video_url, caption):
    ig_user_id = os.environ["IG_USER_ID"]
    access_token = os.environ["IG_ACCESS_TOKEN"]

    data = urllib.parse.urlencode({
        "media_type": "REELS",
        "video_url": video_url,
        "caption": caption,
        "share_to_feed": "true",
        "access_token": access_token,
    }).encode()
    req = urllib.request.Request(f"https://graph.facebook.com/v20.0/{ig_user_id}/media", data=data, method="POST")
    with urllib.request.urlopen(req) as resp:
        container_id = json.loads(resp.read().decode())["id"]

    for _ in range(20):
        status_url = f"https://graph.facebook.com/v20.0/{container_id}?fields=status_code&access_token={access_token}"
        with urllib.request.urlopen(status_url) as resp:
            status = json.loads(resp.read().decode()).get("status_code")
        if status == "FINISHED":
            break
        if status == "ERROR":
            raise RuntimeError("Instagram rejected the video container.")
        time.sleep(8)

    pub_data = urllib.parse.urlencode({"creation_id": container_id, "access_token": access_token}).encode()
    pub_req = urllib.request.Request(f"https://graph.facebook.com/v20.0/{ig_user_id}/media_publish", data=pub_data, method="POST")
    with urllib.request.urlopen(pub_req) as resp:
        print("PUBLISHED REEL ID:", json.loads(resp.read().decode()).get("id"))


if __name__ == "__main__":
    # Automatically alternate: morning run = Engineering, night run = AI Money!
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    slot = (now_utc.toordinal() * 2 + (1 if now_utc.hour >= 10 else 0)) % len(EPISODES)
    ep = EPISODES[slot]
    print(f"Generating episode #{slot}: {ep['title']}")

    asyncio.run(make_voice(ep["speech"], VOICE_MP3))
    subprocess.run(["ffmpeg", "-y", "-i", VOICE_MP3, "-ar", "24000", "-ac", "1", VOICE_WAV], check=True)
    dur = get_wav_duration(VOICE_WAV) + 1.2
    make_tech_bg(SFX_WAV, dur)
    render_video(ep, dur)
    print("Animated explainer Reel ready:", OUT_MP4)

    with open("latest_caption.txt", "w", encoding="utf-8") as f:
        f.write(f"{ep['title']}\n\n{ep['hashtags']}")
```
