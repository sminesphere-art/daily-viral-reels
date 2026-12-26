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
from script_gen import generate_episode
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FPS = 24
OUT_MP4 = "out_reel.mp4"
VOICE_MP3 = "voice.mp3"
VOICE_WAV = "voice.wav"
SFX_WAV = "sfx.wav"

BRAND_HANDLE = "@engi.decoded"

# Warm cel-shaded workshop palette (cutting mat + wood + brass + steel + red)
MAT_BG = (28, 72, 58)
MAT_GRID = (64, 126, 102)
WOOD_TOP = (128, 70, 38)
WOOD_EDGE = (82, 42, 22)
BRASS = (228, 178, 62)
BRASS_DARK = (162, 118, 32)
STEEL = (196, 206, 214)
BLUE_STEEL = (74, 128, 176)
ACCENT_RED = (226, 62, 48)
HIGHLIGHT = (255, 198, 48)
INK = (16, 18, 22)

# Story-driven Problem -> Solution -> Twist episodes (Engi.decoded)
EPISODES = [
    {
        "visual": "escapement",
        "title": "Bina battery ghadi 100 saal kaise chalti hai? | Engi.decoded",
        "hashtags": "#mechanicalengineering #watchmaking #howitworks #engidecoded #reelsindia #engineering",
        "speech": (
            "एक स्टील की पतली पट्टी को कसकर लपेटो और छोड़ दो—दो सेकंड में सारी पावर खत्म। "
            "प्रॉब्लम पावर की कमी नहीं है, प्रॉब्लम है सारी पावर एक साथ निकलना। "
            "तो आप इसमें एक दाँत वाला व्हील और छोटा सा सी-सॉ जोड़ते हो—जिसे कहते हैं एस्केपमेंट। "
            "अब स्प्रिंग एक झटके में नहीं, धीरे-धीरे खुलती है—टिक, टॉक, टिक, टॉक। "
            "हाथ हिलता है, रोटर चाबी भरता है। सच ये है कि इसमें एक बैटरी है—आप। फॉलो करो ऐसे और सीक्रेट्स के लिए।"
        ),
        "beats": [
            ("Ek steel ki spring", "2 sec mein khul jaati hai", "PROBLEM"),
            ("Saari power ek saath", "nikal jaati hai", "WHY?"),
            ("Add daant wala wheel", "+ chhota see-saw", "ESCAPEMENT"),
            ("Tick... Tock...", "ab dheere khulti hai", "SOLUTION"),
            ("Asli battery kaun hai?", "Aap khud!", "ENGI.DECODED"),
        ],
    },
    {
        "visual": "gears",
        "title": "Chhota gear bhaari car ko kaise kheenchta hai? | Engi.decoded",
        "hashtags": "#mechanicalengineering #gearratio #torque #machines #engidecoded #reelsindia",
        "speech": (
            "एक छोटी सी मोटर भारी कार या क्रेन को कैसे उठा लेती है? "
            "प्रॉब्लम है कि मोटर बहुत तेज घूमती है, पर उसमें ताकत कम होती है। "
            "तो इंजीनियर लगाते हैं एक छोटा गियर और एक बड़ा गियर। "
            "छोटा गियर तेज घूमकर बड़े गियर को धीरे घुमाता है—स्पीड कम होती है, पर टॉर्क कई गुना बढ़ जाता है। "
            "इसीलिए कार पहले गियर में धीमी चलती है, पर चढ़ाई पर सबसे ज्यादा ताकत देती है।"
        ),
        "beats": [
            ("Chhoti motor heavy load", "kaise uthati hai?", "HOOK"),
            ("Speed zyada hoti hai", "par taqat kam", "PROBLEM"),
            ("Chhota gear lagao", "bade gear ke saath", "GEAR RATIO"),
            ("Speed kam hoti hai", "Torque 10x badhta hai!", "PHYSICS"),
            ("Car 1st gear ka raaz", "ab samajh aaya?", "ENGI.DECODED"),
        ],
    },
    {
        "visual": "turbine",
        "title": "Jet Engine itna bhaari plane hawa mein kaise udata hai? | Engi.decoded",
        "hashtags": "#aerospace #jetengine #engineering #howitworks #engidecoded #reelsindia",
        "speech": (
            "एक भारी प्लेन को हवा में उड़ाने के लिए सिर्फ पंख काफी नहीं होते। "
            "प्रॉब्लम है हजारों टन वजन को आगे धकेलना। "
            "तो जेट इंजन पहले ठंडी हवा अंदर खींचता है, और कंप्रेसर से उसे तीस गुना दबा देता है। "
            "फिर फ्यूल जलता है और भयानक प्रेशर के साथ हवा पीछे निकलती है। "
            "जितनी जोर से हवा पीछे, उतनी तेज प्लेन आगे—न्यूटन का तीसरा नियम। फॉलो करो।"
        ),
        "beats": [
            ("Hazaaron ton ka plane", "hawa mein kaise?", "HOOK"),
            ("Intake fan khichta hai", "bahar ki thandi hawa", "STAGE 1"),
            ("Compressor dabata hai", "30x zyada pressure!", "STAGE 2"),
            ("Fuel + high pressure", "= massive exhaust thrust", "STAGE 3"),
            ("Newton ka 3rd law", "Plane rocket ban jata hai", "ENGI.DECODED"),
        ],
    },
    {
        "visual": "ai_nodes",
        "title": "AI se bina coding paise kamane ka asli formula | Engi.decoded",
        "hashtags": "#aimoney #aitools #automation #sidehustle #engidecoded #reelsindia",
        "speech": (
            "हर कोई एआई से पैसे कमाना चाहता है, पर ज्यादातर लोग सिर्फ टूल देखते रह जाते हैं। "
            "प्रॉब्लम यह नहीं कि कोडिंग नहीं आती—प्रॉब्लम है सही सिस्टम न होना। "
            "तीन स्मार्ट तरीके: पहला, ऑटोमेटेड रील्स पेज। दूसरा, लोकल बिजनेस के लिए व्हाट्सएप चैटबॉट। "
            "और तीसरा, एआई से थंबनेल और प्रोमो वीडियो सर्विस। "
            "टूल सीखने वाला नहीं, टूल से काम निकालने वाला कमाता है। आज से शुरू करो।"
        ),
        "beats": [
            ("Sab AI dekh rahe hain", "par kama kaun raha hai?", "HOOK"),
            ("Coding ki zaroorat nahi", "bas ek system chahiye", "REALITY"),
            ("#1 Auto Reels Page", "#2 Local AI Chatbots", "2 IDEAS"),
            ("#3 AI Design & Ads", "clients ko service becho", "IDEA #3"),
            ("Tool se kaam nikalo", "yahi asli formula hai", "ENGI.DECODED"),
        ],
    },
]


async def make_voice(text, out_mp3):
    for attempt in range(1, 5):
        voice = "hi-IN-MadhurNeural" if attempt < 3 else "hi-IN-SwaraNeural"
        try:
            await edge_tts.Communicate(text=text, voice=voice, rate="+15%", pitch="+3Hz").save(out_mp3)
            return
        except Exception as e:
            print(f"Voice try {attempt} failed: {e}")
            if attempt == 4:
                raise
            await asyncio.sleep(10 * attempt)


def get_wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def make_workshop_sfx(path, duration, visual, sr=24000):
    """Crisp tick-tock / gentle mechanical pulse + warm ambient room bed."""
    n = int(sr * duration)
    t = np.linspace(0, duration, n, endpoint=False, dtype=np.float32)

    # Warm soft pad
    pad = 0.045 * (np.sin(2 * np.pi * 146.8 * t) + 0.55 * np.sin(2 * np.pi * 220.0 * t))

    # Mechanical tick-tock every 0.5s
    ticks = np.zeros(n, dtype=np.float32)
    step_s = 0.5 if visual == "escapement" else 0.75
    kt = 0.0
    i = 0
    while kt < duration - 0.08:
        idx = int(kt * sr)
        ln = int(0.035 * sr)
        lt = np.linspace(0, 0.035, ln, dtype=np.float32)
        f = 1850.0 if (i % 2 == 0) else 1420.0
        ticks[idx:idx + ln] += 0.14 * np.exp(-lt * 110.0) * np.sin(2 * np.pi * f * lt)
        kt += step_s
        i += 1

    mix = np.clip(pad + ticks, -0.85, 0.85)
    fi, fo = int(0.6 * sr), int(1.0 * sr)
    mix[:fi] *= np.linspace(0, 1, fi, dtype=np.float32)
    mix[-fo:] *= np.linspace(1, 0, fo, dtype=np.float32)

    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


def build_workshop_bg():
    """Pre-render warm green self-healing cutting mat + wooden table top."""
    img = Image.new("RGB", (W, H), MAT_BG)
    d = ImageDraw.Draw(img)

    # Wooden desk top shelf strip with bold outline
    d.rectangle([0, 0, W, 196], fill=WOOD_TOP)
    for y in range(24, 196, 38):
        d.line([(0, y), (W, y)], fill=(104, 54, 28), width=3)
    d.rectangle([0, 190, W, 212], fill=WOOD_EDGE)
    d.line([(0, 212), (W, 212)], fill=INK, width=5)

    # Cutting mat grid lines
    step = 60
    for x in range(0, W + step, step):
        d.line([(x, 214), (x, H)], fill=MAT_GRID, width=2)
    for y in range(214, H + step, step):
        d.line([(0, y), (W, y)], fill=MAT_GRID, width=2)
    # Center mat crosshair lines
    d.line([(W // 2, 214), (W // 2, H)], fill=(86, 152, 126), width=3)
    d.line([(0, int(H * 0.56)), (W, int(H * 0.56))], fill=(86, 152, 126), width=3)

    # Subtle outer vignette
    arr = np.asarray(img, dtype=np.float32)
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    nx = (xx - W * 0.5) / (W * 0.5)
    ny = (yy - H * 0.52) / (H * 0.52)
    vig = np.clip(1.0 - 0.30 * (nx * nx + ny * ny), 0.62, 1.0)[..., None]
    return Image.fromarray((arr * vig).astype(np.uint8), mode="RGB")


WORKSHOP_BG = build_workshop_bg()


def draw_cel_gear(d, cx, cy, r_out, teeth, angle, fill_col, outline=INK, width=4, spokes=4):
    r_in = r_out * 0.80
    pts = []
    for i in range(teeth * 2):
        a = angle + i * math.pi / teeth
        r = r_out if i % 2 == 0 else r_in
        pts.append((cx + math.cos(a) * r, cy + math.sin(a) * r))
    d.polygon(pts, fill=fill_col, outline=outline)
    # Bold outline strokes around teeth
    for i in range(len(pts)):
        d.line([pts[i], pts[(i + 1) % len(pts)]], fill=outline, width=width)

    # Inner cutout ring & spokes
    r_mid = r_out * 0.58
    d.ellipse([cx - r_mid, cy - r_mid, cx + r_mid, cy + r_mid], fill=(42, 48, 52), outline=outline, width=width)
    for k in range(spokes):
        a = angle + k * (2 * math.pi / spokes)
        d.line([(cx, cy), (cx + math.cos(a) * r_mid, cy + math.sin(a) * r_mid)], fill=fill_col, width=max(10, int(r_out * 0.16)))
        d.line([(cx, cy), (cx + math.cos(a) * r_mid, cy + math.sin(a) * r_mid)], fill=outline, width=max(2, width - 1))
    # Center hub rivet
    hub = r_out * 0.22
    d.ellipse([cx - hub, cy - hub, cx + hub, cy + hub], fill=STEEL, outline=outline, width=width)


def draw_visual(d, visual, sec, beat_idx):
    cx, cy = W // 2, int(H * 0.55)

    if visual == "escapement":
        # Brass pocket watch casing + coiled steel hairspring + rocking escapement + red hand
        d.ellipse([cx - 218, cy - 218, cx + 218, cy + 218], fill=BRASS_DARK, outline=INK, width=6)
        d.ellipse([cx - 196, cy - 196, cx + 196, cy + 196], fill=(214, 210, 198), outline=INK, width=5)
        # Dial tick marks
        for m in range(12):
            a = m * math.pi / 6
            x0, y0 = cx + math.cos(a) * 168, cy + math.sin(a) * 168
            x1, y1 = cx + math.cos(a) * 188, cy + math.sin(a) * 188
            d.line([(x0, y0), (x1, y1)], fill=INK, width=4)

        # Bottom-left blue escapement gear
        draw_cel_gear(d, cx - 76, cy + 48, 72, 12, sec * 1.4, BLUE_STEEL, spokes=4)
        # Top-right brass main gear
        draw_cel_gear(d, cx + 68, cy - 42, 92, 14, -sec * 1.1, BRASS, spokes=5)

        # Coiled steel hairspring pulsing gently
        spring_pts = []
        for k in range(85):
            a = k * 0.34 + 0.15 * math.sin(sec * 6.0)
            rr = 8 + k * 0.62
            spring_pts.append((cx - 76 + math.cos(a) * rr, cy + 48 + math.sin(a) * rr))
        if len(spring_pts) > 2:
            d.line(spring_pts, fill=STEEL, width=3)

        # Ticking red clock hand
        tick_step = math.floor(sec * 2.0) * (math.pi / 30.0)
        hx = cx + math.cos(tick_step - math.pi / 2) * 155
        hy = cy + math.sin(tick_step - math.pi / 2) * 155
        d.line([(cx, cy), (hx, hy)], fill=ACCENT_RED, width=9)
        d.ellipse([cx - 18, cy - 18, cx + 18, cy + 18], fill=ACCENT_RED, outline=INK, width=4)

    elif visual == "gears":
        # Big interlocking cel-shaded brass + steel + blue workshop gears
        draw_cel_gear(d, cx - 108, cy + 78, 86, 10, sec * 2.2, BLUE_STEEL, spokes=4)
        draw_cel_gear(d, cx + 62, cy - 30, 146, 18, -sec * 1.22 + 0.15, BRASS, spokes=6)
        draw_cel_gear(d, cx - 122, cy - 132, 62, 9, sec * 2.4, STEEL, spokes=3)

    elif visual == "turbine":
        # Warm brass jet engine casing + spinning steel blades + flame streak
        d.ellipse([cx - 204, cy - 204, cx + 204, cy + 204], fill=BRASS_DARK, outline=INK, width=6)
        d.ellipse([cx - 180, cy - 180, cx + 180, cy + 180], fill=(38, 48, 56), outline=INK, width=5)
        blades = 10
        speed = 3.0 + beat_idx * 0.8
        for i in range(blades):
            ang = sec * speed + i * (2 * math.pi / blades)
            p1 = (cx + math.cos(ang - 0.12) * 34, cy + math.sin(ang - 0.12) * 34)
            p2 = (cx + math.cos(ang + 0.12) * 34, cy + math.sin(ang + 0.12) * 34)
            p3 = (cx + math.cos(ang + 0.28) * 165, cy + math.sin(ang + 0.28) * 165)
            p4 = (cx + math.cos(ang + 0.04) * 165, cy + math.sin(ang + 0.04) * 165)
            d.polygon([p1, p2, p3, p4], fill=STEEL, outline=INK)
        d.ellipse([cx - 42, cy - 42, cx + 42, cy + 42], fill=ACCENT_RED, outline=INK, width=5)

    else:
        # AI circuit nodes on green cutting mat with crisp black outlines
        nodes = [
            (cx - 185, cy - 100), (cx - 185, cy + 20), (cx - 185, cy + 140),
            (cx, cy - 135), (cx, cy + 20), (cx, cy + 175),
            (cx + 185, cy - 55), (cx + 185, cy + 95),
        ]
        for i in range(3):
            for j in range(3, 6):
                on = math.sin(sec * 4.0 + i + j) > 0.2
                col = HIGHLIGHT if on else (90, 148, 126)
                d.line([nodes[i], nodes[j]], fill=col, width=5 if on else 3)
        for i in range(3, 6):
            for j in range(6, 8):
                on = math.sin(sec * 4.0 + i * 2 + j) > 0.2
                col = HIGHLIGHT if on else (90, 148, 126)
                d.line([nodes[i], nodes[j]], fill=col, width=5 if on else 3)
        for k, (nx, ny) in enumerate(nodes):
            fc = HIGHLIGHT if (k % 2 == 0) else BRASS
            d.ellipse([nx - 26, ny - 26, nx + 26, ny + 26], fill=fc, outline=INK, width=5)


def draw_top_caption(d, line1, line2, local_t, seg_len, font_cap):
    # Word-by-word yellow highlight like @shubhamrwt.ai!
    all_text = f"{line1} {line2}".strip()
    words = all_text.split()
    active_i = min(len(words) - 1, int((local_t / max(0.5, seg_len)) * len(words))) if words else 0

    def draw_row(row_words, start_idx, y):
        if not row_words:
            return
        full = " ".join(row_words)
        bbox = d.textbbox((0, 0), full, font=font_cap)
        total_w = bbox[2] - bbox[0]
        cur_x = (W - total_w) // 2
        for j, wd in enumerate(row_words):
            wi = start_idx + j
            col = HIGHLIGHT if wi == active_i else (255, 255, 255)
            d.text((cur_x, y), wd, font=font_cap, fill=col, anchor="lt", stroke_width=5, stroke_fill=INK)
            wb = d.textbbox((0, 0), wd + " ", font=font_cap)
            cur_x += wb[2] - wb[0]

    w1 = line1.split()
    w2 = line2.split()
    draw_row(w1, 0, 82)
    draw_row(w2, len(w1), 138)


def render_video(ep, dur):
    total_frames = int(dur * FPS)
    beats = ep["beats"]
    seg_len = dur / len(beats)

    font_cap = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 40)
    font_tag = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 22)
    font_handle = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", VOICE_WAV, "-i", SFX_WAV,
        "-filter_complex", "[1:a]volume=1.55,aresample=44100[va];[2:a]volume=0.50,aresample=44100[sa];[va][sa]amix=inputs=2:duration=longest[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "26", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", f"{dur:.2f}", OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for fi in range(total_frames):
        sec = fi / FPS
        idx = min(len(beats) - 1, int(sec / seg_len))
        local_t = sec - idx * seg_len
        line1, line2, label = beats[idx]

        img = WORKSHOP_BG.copy()
        d = ImageDraw.Draw(img, "RGBA")

        # Animated cel-shaded mechanical/AI diagram
        draw_visual(d, ep["visual"], sec, idx)

        # Handle watermark right under top wood rim (like reference)
        d.text((W // 2, 46), BRAND_HANDLE, font=font_handle, fill=(255, 255, 255, 210), anchor="mm", stroke_width=3, stroke_fill=INK)

        # Word-by-word yellow highlighted top captions
        draw_top_caption(d, line1, line2, local_t, seg_len, font_cap)

        # Bold bottom engineering label pill (e.g., ESCAPEMENT, GEAR RATIO)
        pop = max(0.0, 1.0 - min(1.0, local_t / 0.2))
        py = int(H * 0.84) + int(pop * 26)
        d.rounded_rectangle([W // 2 - 175, py - 30, W // 2 + 175, py + 30], radius=16, fill=HIGHLIGHT, outline=INK, width=5)
        d.text((W // 2, py), label, font=font_tag, fill=INK, anchor="mm")

        # Thin progress bar at very bottom
        pct = min(1.0, sec / dur)
        d.rectangle([0, H - 10, W, H], fill=(16, 18, 22, 180))
        d.rectangle([0, H - 10, int(W * pct), H], fill=HIGHLIGHT)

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
    now_utc = datetime.datetime.now(datetime.timezone.utc)
    slot = (now_utc.toordinal() * 2 + (1 if now_utc.hour >= 10 else 0)) % len(EPISODES)
    ep = generate_episode(EPISODES[slot])
    print(f"Generating workshop episode #{slot}: {ep['title']}")

    asyncio.run(make_voice(ep["speech"], VOICE_MP3))
    subprocess.run(["ffmpeg", "-y", "-i", VOICE_MP3, "-ar", "24000", "-ac", "1", VOICE_WAV], check=True)
    dur = get_wav_duration(VOICE_WAV) + 1.2
    make_workshop_sfx(SFX_WAV, dur, ep["visual"])
    render_video(ep, dur)
    print("Workshop Reel ready:", OUT_MP4)

    with open("latest_caption.txt", "w", encoding="utf-8") as f:
        f.write(f"{ep['title']}\n\n{ep['hashtags']}")
