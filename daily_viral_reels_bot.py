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
import xml.etree.ElementTree as ET

import edge_tts
import numpy as np
from PIL import Image, ImageDraw, ImageFont

W, H = 720, 1280
FPS = 24
OUT_MP4 = "out_reel.mp4"
VOICE_MP3 = "voice.mp3"
VOICE_WAV = "voice.wav"
SFX_WAV = "sfx.wav"

THEMES = [
    {"bg1": (16, 12, 42), "bg2": (58, 18, 96), "accent": (0, 240, 255), "tag": "VIRAL UPDATE"},
    {"bg1": (28, 10, 18), "bg2": (110, 22, 48), "accent": (255, 210, 50), "tag": "TRENDING NOW"},
    {"bg1": (8, 26, 30), "bg2": (16, 82, 86), "accent": (110, 255, 160), "tag": "DAILY MIX"},
    {"bg1": (26, 16, 6), "bg2": (110, 58, 12), "accent": (255, 120, 70), "tag": "HOT TOPIC"},
]


def fetch_daily_india_trends(limit=5):
    """Fetch free live trending topics from Google Trends India RSS (no API key)."""
    url = "https://trends.google.com/trending/rss?geo=IN"
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=12) as resp:
            xml_data = resp.read()
        root = ET.fromstring(xml_data)
        topics = []
        for item in root.findall(".//item"):
            title = item.findtext("title", "").strip()
            traffic = ""
            for child in item:
                if child.tag.endswith("approx_traffic") and child.text:
                    traffic = child.text.strip()
            if title:
                topics.append((title, traffic))
            if len(topics) >= limit:
                break
        if topics:
            return topics
    except Exception as e:
        print("Trends RSS fallback:", e)

    return [
        ("Cricket Match Highlight", "500K+"),
        ("New Tech Launch", "200K+"),
        ("Viral Bollywood Reel", "150K+"),
    ]


def build_script(topics):
    """Build a punchy 25-35s viral Hinglish script (uses free Gemini API if key is set)."""
    gemini_key = os.environ.get("GEMINI_API_KEY", "").strip()
    top_names = ", ".join([t[0] for t in topics[:3]])

    if gemini_key:
        prompt = (
            f"Write a crisp 25-second viral Instagram Reel narration in natural Hindi (Devanagari script only, no emojis/markdown) "
            f"covering today's top 3 trending topics in India: {top_names}. "
            f"Start with a strong 1-line hook and end with 'Comment mein batao kaunsa sabse best laga aur follow karo!'"
        )
        try:
            body = json.dumps({"contents": [{"parts": [{"text": prompt}]}]}).encode()
            req = urllib.request.Request(
                f"https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent?key={gemini_key}",
                data=body,
                headers={"Content-Type": "application/json"},
                method="POST",
            )
            with urllib.request.urlopen(req, timeout=15) as resp:
                data = json.loads(resp.read().decode())
            speech = data["candidates"][0]["content"]["parts"][0]["text"].strip()
            caps = [
                "AAJ INDIA MEIN\nKYA VIRAL HAI?",
                f"#1  {topics[0][0].upper()}",
                f"#2  {topics[1][0].upper()}" if len(topics) > 1 else "TRENDING MIX",
                f"#3  {topics[2][0].upper()}" if len(topics) > 2 else "DAILY VIRAL",
                "COMMENT & FOLLOW\nFOR DAILY UPDATES!",
            ]
            return speech, caps, f"Aaj India mein trending: {top_names}"
        except Exception as e:
            print("Gemini API fallback:", e)

    t1 = topics[0][0]
    t2 = topics[1][0] if len(topics) > 1 else "Naya Viral Trend"
    t3 = topics[2][0] if len(topics) > 2 else "Daily Viral News"
    speech = (
        f"आज इंडिया में ये तीन चीजें सबसे ज्यादा वायरल हो रही हैं। "
        f"नंबर एक: {t1}। हर जगह इसी की चर्चा चल रही है। "
        f"नंबर दो: {t2}। लोग इसे जमकर शेयर कर रहे हैं। "
        f"और नंबर तीन: {t3}। "
        f"कमेंट में बताओ, आज आपने कौन सा देखा? और रोज ऐसे वायरल अपडेट्स के लिए अभी फॉलो करो।"
    )
    caps = [
        "AAJ INDIA MEIN\n3 VIRAL TRENDS!",
        f"#1 TRENDING\n{t1.upper()}",
        f"#2 TRENDING\n{t2.upper()}",
        f"#3 TRENDING\n{t3.upper()}",
        "COMMENT MEIN BATAO!\nFOLLOW FOR DAILY MIX",
    ]
    title = f"Aaj India ke Top 3 Viral Trends: {t1} | {t2} | {t3}"
    return speech, caps, title


async def make_voice(text, out_mp3):
    communicate = edge_tts.Communicate(text=text, voice="hi-IN-MadhurNeural", rate="+6%", pitch="+2Hz")
    await communicate.save(out_mp3)


def get_wav_duration(path):
    with wave.open(path, "rb") as w:
        return w.getnframes() / float(w.getframerate())


def make_upbeat_bg(path, duration, sr=24000):
    """Simple modern low-volume rhythmic pulse bed for viral reels."""
    n = int(sr * duration)
    t = np.linspace(0, duration, n, endpoint=False, dtype=np.float32)

    beat_hz = 2.0  # 120 BPM
    beat = (t * beat_hz) % 1.0
    kick = 0.24 * np.exp(-beat * 16.0) * np.sin(2 * np.pi * (95 - 50 * beat) * beat)
    pad = 0.08 * (np.sin(2 * np.pi * 110 * t) + 0.6 * np.sin(2 * np.pi * 164.81 * t)) * (0.65 + 0.35 * np.sin(2 * np.pi * 0.5 * t))

    mix = np.clip(kick + pad, -0.9, 0.9)
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(sr)
        w.writeframes((mix * 32767).astype(np.int16).tobytes())


def make_gradient(w, h, c1, c2):
    arr = np.zeros((h, w, 3), dtype=np.uint8)
    y = np.linspace(0, 1, h, dtype=np.float32)[:, None]
    for ch in range(3):
        arr[..., ch] = (c1[ch] * (1 - y) + c2[ch] * y).astype(np.uint8)
    return arr


def wrap_text(text, max_chars=20):
    lines = []
    for raw in text.split("\n"):
        words = raw.split()
        cur = ""
        for wd in words:
            if len(cur) + len(wd) + 1 <= max_chars:
                cur = (cur + " " + wd).strip()
            else:
                if cur:
                    lines.append(cur)
                cur = wd
        if cur:
            lines.append(cur)
    return "\n".join(lines)


def render_video(caps, theme, dur):
    total_frames = int(dur * FPS)
    seg_len = dur / len(caps)
    base_grad = make_gradient(W, H, theme["bg1"], theme["bg2"])
    accent = theme["accent"]

    font_big = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 48)
    font_badge = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 22)
    font_small = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf", 19)
    today_str = datetime.date.today().strftime("%d %b %Y").upper()

    cmd = [
        "ffmpeg", "-y",
        "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-",
        "-i", VOICE_WAV, "-i", SFX_WAV,
        "-filter_complex", "[1:a]volume=1.55,aresample=44100[va];[2:a]volume=0.35,aresample=44100[sa];[va][sa]amix=inputs=2:duration=longest[a]",
        "-map", "0:v", "-map", "[a]",
        "-c:v", "libx264", "-preset", "fast", "-crf", "26", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart", "-t", f"{dur:.2f}", OUT_MP4,
    ]
    proc = subprocess.Popen(cmd, stdin=subprocess.PIPE)

    for fi in range(total_frames):
        sec = fi / FPS
        idx = min(len(caps) - 1, int(sec / seg_len))
        local_t = sec - idx * seg_len

        img = Image.fromarray(base_grad.copy(), mode="RGB")
        d = ImageDraw.Draw(img, "RGBA")

        # Animated subtle glowing circle backdrop
        cx = W // 2 + int(math.sin(sec * 0.9) * 55)
        cy = int(H * 0.44) + int(math.cos(sec * 0.7) * 35)
        r = int(210 + 35 * math.sin(sec * 2.5))
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(accent[0], accent[1], accent[2], 32))

        # Top progress bar
        pct = min(1.0, sec / dur)
        d.rectangle([0, 0, W, 10], fill=(255, 255, 255, 45))
        d.rectangle([0, 0, int(W * pct), 10], fill=(accent[0], accent[1], accent[2], 245))

        # Top pill badge
        d.rounded_rectangle([W // 2 - 170, 82, W // 2 + 170, 134], radius=26, fill=(accent[0], accent[1], accent[2], 235))
        d.text((W // 2, 108), f"● {theme['tag']}", font=font_badge, fill=(10, 12, 20, 255), anchor="mm")
        d.text((W // 2, 168), f"INDIA • {today_str}", font=font_small, fill=(235, 240, 255, 200), anchor="mm")

        # Dynamic center card with pop-in slide
        pop = max(0.0, 1.0 - min(1.0, local_t / 0.22))
        y_off = int(pop * 38)
        d.rounded_rectangle([46, int(H * 0.30) + y_off, W - 46, int(H * 0.68) + y_off], radius=34, fill=(10, 12, 24, 155), outline=(accent[0], accent[1], accent[2], 140), width=3)

        display_txt = wrap_text(caps[idx], max_chars=18)
        d.multiline_text(
            (W // 2, int(H * 0.49) + y_off),
            display_txt,
            font=font_big,
            fill=(255, 255, 255, 255),
            anchor="mm",
            align="center",
            spacing=18,
            stroke_width=3,
            stroke_fill=(0, 0, 0, 220),
        )

        # Slide indicator dots
        dot_gap = 28
        start_x = W // 2 - ((len(caps) - 1) * dot_gap) // 2
        for k in range(len(caps)):
            dx = start_x + k * dot_gap
            col = (accent[0], accent[1], accent[2], 255) if k == idx else (255, 255, 255, 85)
            d.ellipse([dx - 7, int(H * 0.78) - 7, dx + 7, int(H * 0.78) + 7], fill=col)

        # Subtle bottom CTA
        d.text((W // 2, H - 90), "@YOUR_PAGE • DAILY VIRAL REELS", font=font_small, fill=(255, 255, 255, 165), anchor="mm")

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
    topics = fetch_daily_india_trends(limit=5)
    print("Today's viral topics:", topics)
    speech, caps, title = build_script(topics)
    theme = THEMES[datetime.date.today().toordinal() % len(THEMES)]

    asyncio.run(make_voice(speech, VOICE_MP3))
    subprocess.run(["ffmpeg", "-y", "-i", VOICE_MP3, "-ar", "24000", "-ac", "1", VOICE_WAV], check=True)
    dur = get_wav_duration(VOICE_WAV) + 1.2
    make_upbeat_bg(SFX_WAV, dur)
    render_video(caps, theme, dur)
    print("Viral Reel ready:", OUT_MP4)

    with open("latest_caption.txt", "w", encoding="utf-8") as f:
        f.write(f"{title}\n\n#viralreels #trendingindia #dailyviral #reelsindia #explorepage #hindireels")
