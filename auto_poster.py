import os
import re
import json
import time
import math
import wave
import shutil
import struct
import random
import hashlib
import asyncio
import requests
import subprocess
from urllib.parse import quote
from difflib import SequenceMatcher
from playwright.async_api import async_playwright
import edge_tts

# ==========================================
# ১. কনফিগারেশন ও ক্রেডেনশিয়াল
# ==========================================
FB_PAGE_ID = (os.getenv("FB_PAGE_ID") or "").strip() or "1016136271582008"
FB_ACCESS_TOKEN = (os.getenv("FB_ACCESS_TOKEN") or "").strip() or (
    "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"
)

MY_VOICE_SAMPLE = "my_voice.wav"
HISTORY_FILE = "posted_history.txt"
STATE_FILE = "state_tracker.json"

# ==========================================
# ২. বাংলা ক্যাটাগরি ও টপিক ব্যাংক
# ==========================================
CATEGORIES = [
    {
        "name": "পবিত্র কুরআনের বাণী",
        "prompt_hint": "পবিত্র কুরআনের একটি হৃদয়ছোঁয়া আয়াতের সরল বাংলা অনুবাদ",
        "sub_topics": ["রিজিক ও ভরসা", "ক্ষমা ও দয়া", "কষ্টের পর স্বস্তি", "সৎকর্ম", "পিতামাতার সেবা", "মানসিক প্রশান্তি"],
        "img_keywords": ["islamic mosque architecture sunset", "open quran glowing light", "peaceful desert night stars", "golden lantern islamic art"]
    },
    {
        "name": "সহীহ হাদিসের শিক্ষা",
        "prompt_hint": "রাসূলুল্লাহ (সা.)-এর একটি সহীহ হাদিসের সরল বাংলা মূলভাব",
        "sub_topics": ["উত্তম চরিত্র", "রাগ নিয়ন্ত্রণ", "পরিবারের হক", "প্রতিবেশীর হক", "সাদাকাহ ও মুচকি হাসি"],
        "img_keywords": ["madinah green dome aesthetic", "dates and arabic coffee", "peaceful olive tree sunlight"]
    },
    {
        "name": "মনীষীদের অমূল্য বাণী",
        "prompt_hint": "ইসলামিক বা বিশ্ববিখ্যাত মনীষীদের জীবনমুখী একটি গভীর উক্তি",
        "sub_topics": ["আত্মার পরিশুদ্ধি", "সততা ও নৈতিকতা", "সময়ের সঠিক ব্যবহার", "ধৈর্য ও সাফল্য"],
        "img_keywords": ["old vintage book and candle", "mountain peak climber sunrise", "vintage library books warm light"]
    },
    {
        "name": "পারিবারিক বন্ধন ও সম্পর্ক",
        "prompt_hint": "স্বামী-স্ত্রীর ভালোবাসা, বাবা-মায়ের প্রতি কর্তব্য নিয়ে হৃদয়স্পর্শী কথা",
        "sub_topics": ["মায়ের দোয়া", "বাবার ছায়া", "সংসারের সুখ ও সমঝোতা", "পরস্পরের সম্মান"],
        "img_keywords": ["cozy home window sunset", "two cups of coffee warm light", "flowers in glass vase sunlight"]
    }
]

COLOR_THEMES = [
    {"name": "Royal Sapphire", "bg": "linear-gradient(135deg, #0f2027, #203a43, #2c5364)", "card": "rgba(12, 28, 38, 0.85)", "accent": "#00d2ff", "badge_bg": "#00d2ff", "badge_txt": "#001f2b", "text": "#ffffff"},
    {"name": "Crimson Sunset", "bg": "linear-gradient(135deg, #4b1248, #f0c27b)", "card": "rgba(35, 10, 35, 0.85)", "accent": "#ffbe55", "badge_bg": "#ffbe55", "badge_txt": "#2b0929", "text": "#ffffff"},
    {"name": "Emerald Majesty", "bg": "linear-gradient(135deg, #093028, #237a57)", "card": "rgba(10, 38, 30, 0.85)", "accent": "#5efce8", "badge_bg": "#5efce8", "badge_txt": "#05261e", "text": "#ffffff"},
    {"name": "Vibrant Purple", "bg": "linear-gradient(135deg, #240b36, #c31432)", "card": "rgba(28, 8, 42, 0.85)", "accent": "#ff758c", "badge_bg": "#ff758c", "badge_txt": "#240b36", "text": "#ffffff"}
]

FALLBACK_QUOTES = [
    {"cat": "পবিত্র কুরআনের বাণী", "quote": "নিশ্চয়ই প্রতিটি কষ্টের সাথেই রয়েছে স্বস্তি। তাই হতাশ না হয়ে রবের ওপর ভরসা রাখুন।", "author": "সূরা ইনশিরাহ: ৫-৬", "caption": "কষ্ট কখনো চিরস্থায়ী হয় না। আল্লাহ যখন পরীক্ষার পর প্রশান্তি দেন, তখন সব দুঃখ ভুলিয়ে দেন। ✨"},
    {"cat": "সহীহ হাদিসের শিক্ষা", "quote": "তোমাদের মধ্যে সেই ব্যক্তিই সর্বোত্তম, যে তার পরিবারের কাছে উত্তম এবং যার চরিত্র সুন্দর।", "author": "সুনানে তিরমিযী", "caption": "ঘরের মানুষের সাথে আপনার সুন্দর আচরণই বলে দেয় মানুষ হিসেবে আপনি কেমন। 🤍"},
    {"cat": "মনীষীদের অমূল্য বাণী", "quote": "অন্যের দোষ খুঁজে সময় নষ্ট না করে নিজেকে সুন্দর করতে শিখুন, পুরো পৃথিবীটাই সুন্দর লাগবে।", "author": "মওলানা রুমি", "caption": "পরিবর্তন নিজের ভেতর থেকেই শুরু করতে হয়। নিজেকে গড়ুন। 🌟"}
]

# ==========================================
# ৩. হিস্টোরি ও ডুপ্লিকেট চেকার
# ==========================================
def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"post_type": "photo", "cat_index": 0, "theme_index": 0, "layout_index": 0}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def is_duplicate(text, history_lines):
    h = hashlib.md5(text.encode('utf-8')).hexdigest()
    for item in history_lines:
        if h in item or SequenceMatcher(None, text, item).ratio() > 0.65:
            return True
    return False

def save_to_history(text):
    h = hashlib.md5(text.encode('utf-8')).hexdigest()
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"{h}|||{text}\n")

# ==========================================
# ৪. এআই কনটেন্ট জেনারেটর (শতভাগ বাংলা)
# ==========================================
def generate_unique_content(category_obj, history_lines):
    for _ in range(5):
        sub_topic = random.choice(category_obj["sub_topics"])
        seed = random.randint(10000, 99999)
        prompt = f"""দৃষ্টিকোণ পেজের জন্য '{sub_topic}' বিষয়ে সম্পূর্ণ বিশুদ্ধ ও সহজ বাংলায় একটি হৃদয়ছোঁয়া বাণী তৈরি করো।
শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দাও:
{{
  "quote": "২৫ থেকে ৩৫ শব্দের একটি হৃদয়ছোঁয়া বাংলা উক্তি বা বাণী",
  "author": "বক্তার নাম বা ধর্মীয় সূত্র (বাংলায়)",
  "caption": "ফেসবুক পোস্টের জন্য সহজ ও আকর্ষণীয় ২-৩ লাইনের বাংলা ক্যাপশন ইমোজিসহ"
}}"""
        try:
            url = f"https://text.pollinations.ai/{quote(prompt)}?model=openai&seed={seed}&json=true"
            resp = requests.get(url, timeout=25)
            if resp.status_code == 200:
                data = json.loads(re.search(r'\{.*\}', resp.text, re.DOTALL).group(0))
                q = data.get("quote", "")
                if len(q) > 10 and not is_duplicate(q, history_lines):
                    return {
                        "category": category_obj["name"],
                        "quote": q,
                        "author": data.get("author", "দৃষ্টিকোণ"),
                        "caption": data.get("caption", "জীবনবোধ ও মানসিক প্রশান্তি 🤍")
                    }
        except Exception:
            time.sleep(1)

    fb = random.choice(FALLBACK_QUOTES)
    return {"category": fb["cat"], "quote": fb["quote"], "author": fb["author"], "caption": fb["caption"]}

# ==========================================
# ৫. প্রাসঙ্গিক ছবি ডাউনলোডার
# ==========================================
def download_image(keyword, output_path="thumb.jpg", w=800, h=800):
    seed = random.randint(100, 99999)
    url = f"https://image.pollinations.ai/prompt/{quote(keyword + ', cinematic lighting, aesthetic, peaceful')}?width={w}&height={h}&seed={seed}&nologo=true"
    try:
        r = requests.get(url, timeout=20)
        if r.status_code == 200 and len(r.content) > 2000:
            with open(output_path, "wb") as f: f.write(r.content)
            return os.path.abspath(output_path)
    except Exception:
        pass
    return None

# ==========================================
# ৬. বাংলা ফটোকার্ড রেন্ডারার (1080x1080)
# ==========================================
async def render_photocard(content, theme, thumb_path):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""
    html = f"""<!DOCTYPE html>
<html lang="bn">
<head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; margin:0; padding:0; }}
  body {{
    width: 1080px; height: 1080px; background: {theme['bg']};
    font-family: 'Hind Siliguri', sans-serif;
    display: flex; flex-direction: column; justify-content: space-between; padding: 60px; color: #fff; position: relative;
  }}
  .card {{
    background: {theme['card']}; border: 2.5px solid {theme['accent']};
    border-radius: 36px; padding: 60px; text-align: center; box-shadow: 0 20px 50px rgba(0,0,0,0.5);
    backdrop-filter: blur(15px); margin: auto 0;
  }}
  .quote-text {{ font-size: 42px; font-weight: 600; line-height: 1.5; color: #ffffff; margin-bottom: 35px; }}
  .author {{ font-size: 30px; font-weight: 700; color: {theme['accent']}; border-top: 2px dashed rgba(255,255,255,0.3); padding-top: 20px; }}
  .badge {{ background: {theme['badge_bg']}; color: {theme['badge_txt']}; padding: 12px 32px; border-radius: 40px; font-size: 26px; font-weight: 700; align-self: flex-start; }}
  .footer {{ font-size: 24px; color: #ddd; display: flex; justify-content: space-between; align-items: center; }}
</style>
</head>
<body>
  <div class="badge">✦ {content['category']}</div>
  <div class="card">
    <div class="quote-text">“{content['quote']}”</div>
    <div class="author">— {content['author']}</div>
  </div>
  <div class="footer"><div>দৃষ্টিকোণ • Drishtykon</div><div>সংরক্ষিত ➔</div></div>
</body>
</html>"""
    with open("card.html", "w", encoding="utf-8") as f: f.write(html)
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1080})
        await page.goto(f"file://{os.path.abspath('card.html')}", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path="photocard.png")
        await browser.close()
    return "photocard.png"

# ==========================================
# ৭. বাংলা রিলস ভিডিও ও ন্যাচারাল ভয়েস রেন্ডারার (1080x1920)
# ==========================================
async def build_bengali_reel(content, theme, bg_path, output_mp4="reel_video.mp4"):
    bg_url = f"file://{bg_path}" if bg_path and os.path.exists(bg_path) else ""
    
    # ভিডিওর জন্য ব্যাকগ্রাউন্ড ও টেক্সট লেআউট
    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
  body {{ width: 1080px; height: 1920px; background: {theme['bg']}; position: relative; overflow: hidden; margin:0; }}
  .photo {{ width: 100%; height: 100%; background: url('{bg_url}') center/cover no-repeat; opacity: 0.55; }}
  .grad {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0.6) 0%, rgba(0,0,0,0.3) 50%, rgba(0,0,0,0.85) 100%); }}
</style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""

    ov_html = f"""<!DOCTYPE html><html lang="bn">
<head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@600;700&display=swap" rel="stylesheet">
<style>
  body {{ width: 1080px; height: 1920px; background: transparent; font-family: 'Hind Siliguri', sans-serif; color: #fff; display: flex; flex-direction: column; justify-content: space-between; padding: 130px 75px 160px 75px; margin:0; }}
  .badge {{ align-self: center; background: {theme['badge_bg']}; color: {theme['badge_txt']}; padding: 16px 42px; border-radius: 50px; font-size: 34px; font-weight: 700; box-shadow: 0 10px 30px rgba(0,0,0,0.4); }}
  .box {{ text-align: center; background: rgba(10, 14, 26, 0.7); border: 3px solid {theme['accent']}; border-radius: 40px; padding: 65px 50px; box-shadow: 0 25px 60px rgba(0,0,0,0.7); backdrop-filter: blur(10px); }}
  .quote {{ font-size: 50px; font-weight: 700; line-height: 1.5; color: #ffffff; margin-bottom: 40px; }}
  .author {{ font-size: 36px; font-weight: 700; color: {theme['accent']}; }}
  .brand {{ text-align: center; font-size: 34px; font-weight: 700; color: {theme['accent']}; }}
</style>
</head>
<body>
  <div class="badge">✦ {content['category']}</div>
  <div class="box">
    <div class="quote">“{content['quote']}”</div>
    <div class="author">— {content['author']}</div>
  </div>
  <div class="brand">দৃষ্টিকোণ • Drishtykon 🎧</div>
</body>
</html>"""

    with open("v_bg.html", "w", encoding="utf-8") as f: f.write(bg_html)
    with open("v_ov.html", "w", encoding="utf-8") as f: f.write(ov_html)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath('v_bg.html')}", wait_until="networkidle")
        await page.screenshot(path="v_bg.png")
        await page.goto(f"file://{os.path.abspath('v_ov.html')}", wait_until="networkidle")
        await page.screenshot(path="v_ov.png", omit_background=True)
        await browser.close()

    # প্রাকৃতিক বাংলা ভয়েস তৈরি (edge-tts + Studio Audio Filter)
    comm = edge_tts.Communicate(content['quote'], "bn-BD-PradeepNeural", rate="-6%", pitch="-2Hz")
    await comm.save("raw_voice.mp3")

    studio_filter = "equalizer=f=120:width_type=o:width=2:g=4,equalizer=f=3500:width_type=o:width=2:g=-3.5,acompressor=threshold=-18dB:ratio=3:attack=10:release=100"
    try:
        subprocess.run(["ffmpeg", "-y", "-i", "raw_voice.mp3", "-af", studio_filter, "-ar", "44100", "voice.mp3"], check=True)
    except Exception:
        shutil.copy("raw_voice.mp3", "voice.mp3")

    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"], capture_output=True, text=True)
    duration = max(8.0, float(probe.stdout.strip()) + 2.0) if probe.stdout.strip() else 12.0

    # ব্যাকগ্রাউন্ড মিউজিক তৈরি
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    with wave.open("ambient.wav", 'w') as wav:
        wav.setparams((1, 2, sample_rate, n_samples, 'NONE', 'not compressed'))
        for i in range(n_samples):
            t = i / sample_rate
            val = math.sin(2 * math.pi * 150.0 * t) * 0.3
            envelope = min(1.0, t / 1.5, (duration - t) / 1.5)
            sample = int(val * envelope * 2500)
            wav.writeframes(struct.pack('<h', max(-32767, min(32767, sample))))

    filter_complex = (
        f"[0:v]scale=1350:2400,zoompan=z='min(zoom+0.0005,1.2)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25[bg];"
        f"[bg][1:v]overlay=0:0[vid];"
        f"[2:a]adelay=400|400,volume=1.7[v_aud];[3:a]volume=0.18[m_aud];"
        f"[v_aud][m_aud]amix=inputs=2:duration=longest,asplit=2[a_wave][a_out];"
        f"[a_wave]showwaves=s=640x80:mode=cline:rate=25:colors=cyan|gold,format=yuva420p[waves];"
        f"[vid][waves]overlay=(W-w)/2:1560[v_wave];"
        f"color=c=gold:s=1080x14:d={duration:.2f}[bar];"
        f"[v_wave][bar]overlay=x='-W+(W*t/{duration:.2f})':y=1906:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_bg.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
        "-i", "voice.mp3", "-i", "ambient.wav",
        "-filter_complex", filter_complex, "-map", "[v_final]", "-map", "[a_out]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "128k", "-shortest", output_mp4
    ]
    subprocess.run(cmd, check=True)
    return output_mp4

# ==========================================
# ৮. ফেসবুক পাবলিশার (স্প্যাম প্রটেকশনসহ)
# ==========================================
def post_to_facebook(media_path, caption, is_video=False):
    jitter = random.randint(15, 40)
    print(f"Anti-Spam Jitter: Waiting {jitter} seconds...")
    time.sleep(jitter)

    if not is_video:
        url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
        payload = {"caption": caption, "access_token": FB_ACCESS_TOKEN}
        files = {"source": open(media_path, "rb")}
    else:
        url = f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos"
        payload = {"description": caption, "access_token": FB_ACCESS_TOKEN}
        files = {"source": open(media_path, "rb")}

    resp = requests.post(url, data=payload, files=files, timeout=180)
    print("Facebook Publish Response:", resp.status_code, resp.text)
    resp.raise_for_status()

# ==========================================
# ৯. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    cat_idx = random.randint(0, len(CATEGORIES) - 1)
    theme_idx = (state.get("theme_index", 0) + random.randint(1, 3)) % len(COLOR_THEMES)
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    theme_obj = COLOR_THEMES[theme_idx % len(COLOR_THEMES)]

    content = generate_unique_content(category_obj, history)
    full_caption = f"{content['caption']}\n\n❝ {content['quote']} ❞\n— {content['author']}\n\n#দৃষ্টিকোণ #Drishtykon #ইসলামিক_বাণী #অনুপ্রেরণা #শান্তি"

    if post_type == "photo":
        thumb = download_image(content['quote'], "thumb.jpg", 700, 700)
        img_out = await render_photocard(content, theme_obj, thumb)
        post_to_facebook(img_out, full_caption, is_video=False)
        next_type = "video"
    else:
        bg = download_image(content['quote'], "v_bg.jpg", 1080, 1920)
        vid_out = await build_bengali_reel(content, theme_obj, bg)
        post_to_facebook(vid_out, full_caption, is_video=True)
        next_type = "photo"

    save_to_history(content["quote"])
    save_state({"post_type": next_type, "cat_index": cat_idx, "theme_index": theme_idx, "layout_index": 0})
    print("Workflow completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
