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
ELEVENLABS_API_KEY = (os.getenv("ELEVENLABS_API_KEY") or "").strip()
ELEVENLABS_VOICE_ID = (os.getenv("ELEVENLABS_VOICE_ID") or "").strip()

HISTORY_FILE = "posted_history.txt"
STATE_FILE = "state_tracker.json"

# ==========================================
# ২. টপিক ও ক্যাটাগরি ব্যাংক (ইংরেজি ও বাংলা মিক্সড)
# ==========================================
CATEGORIES = [
    {
        "name": "Quranic Wisdom & Peace",
        "prompt_hint": "A profound, peaceful Quranic verse or Islamic spiritual truth with English translation and deep Bengali reflection",
        "sub_topics": ["Divine Trust (Tawakkul)", "Patience in Hardship (Sabr)", "Inner Peace", "Gratitude (Shukr)", "Forgiveness & Mercy"],
        "img_keywords": ["islamic mosque architecture sunset", "open quran glowing light", "peaceful desert night stars", "golden lantern islamic art"]
    },
    {
        "name": "Islamic & Prophetic Teachings",
        "prompt_hint": "An authentic Hadith or saying of Prophet Muhammad (PBUH) focusing on character, love, and kindness",
        "sub_topics": ["Good Character", "Controlling Anger", "Family Bond", "Kindness to Parents", "Spreading Smiles"],
        "img_keywords": ["madinah green dome aesthetic", "dates and arabic coffee", "peaceful olive tree sunlight", "islamic geometric art colorful"]
    },
    {
        "name": "Global Wisdom & Quotes",
        "prompt_hint": "A timeless motivational or philosophical quote by a world-renowned thinker or leader",
        "sub_topics": ["Success & Resilience", "Self-Discipline", "Power of Silence", "Time Management", "Humanity"],
        "img_keywords": ["mountain peak climber sunrise", "vintage library books warm light", "glowing lightbulb creative art", "stack of colorful books"]
    }
]

COLOR_THEMES = [
    {"name": "Royal Sapphire", "bg": "linear-gradient(135deg, #0f2027, #203a43, #2c5364)", "card": "rgba(12, 28, 38, 0.85)", "accent": "#00d2ff", "badge_bg": "#00d2ff", "badge_txt": "#001f2b", "text": "#ffffff"},
    {"name": "Crimson Sunset", "bg": "linear-gradient(135deg, #4b1248, #f0c27b)", "card": "rgba(35, 10, 35, 0.85)", "accent": "#ffbe55", "badge_bg": "#ffbe55", "badge_txt": "#2b0929", "text": "#ffffff"},
    {"name": "Emerald Majesty", "bg": "linear-gradient(135deg, #093028, #237a57)", "card": "rgba(10, 38, 30, 0.85)", "accent": "#5efce8", "badge_bg": "#5efce8", "badge_txt": "#05261e", "text": "#ffffff"},
    {"name": "Vibrant Purple", "bg": "linear-gradient(135deg, #240b36, #c31432)", "card": "rgba(28, 8, 42, 0.85)", "accent": "#ff758c", "badge_bg": "#ff758c", "badge_txt": "#240b36", "text": "#ffffff"}
]

FALLBACK_QUOTES = [
    {"cat": "Quranic Wisdom & Peace", "eng": "Verily, with hardship comes ease. Trust in your Creator and never lose hope.", "bng": "নিশ্চয়ই প্রতিটি কষ্টের সাথেই রয়েছে স্বস্তি। আল্লাহর ওপর ভরসা রাখুন এবং কখনো নিরাশ হবেন না।", "author": "Quran 94:5-6", "caption": "কষ্ট কখনো চিরস্থায়ী হয় না। বিশ্বাস রাখুন, সুদিন খুব কাছেই। ✨"},
    {"cat": "Islamic Teachings", "eng": "The best among you are those who have the best manners and character.", "bng": "তোমাদের মধ্যে তারাই সর্বোত্তম, যাদের চরিত্র এবং আচরণ সবচেয়ে সুন্দর।", "author": "Sahih Al-Bukhari", "caption": "সুন্দর আচরণ ও ভালো চরিত্রই মুমিনের আসল সৌন্দর্য। 🤍"},
    {"cat": "Global Wisdom", "eng": "Your time is limited, so don't waste it living someone else's life.", "bng": "আপনার সময় সীমিত, তাই অন্যের জীবন যাপন করে তা নষ্ট করবেন না।", "author": "Steve Jobs", "caption": "নিজের লক্ষ্য ও স্বপ্নকে প্রতিদিন একটু একটু করে এগিয়ে নিন। 🌟"}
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
# ৪. এআই কনটেন্ট জেনারেটর (ইংরেজি কোট + বাংলা ব্যাখ্যা)
# ==========================================
def generate_unique_content(category_obj, history_lines):
    for _ in range(5):
        sub_topic = random.choice(category_obj["sub_topics"])
        seed = random.randint(10000, 99999)
        prompt = f"""Create an inspiring quote about '{sub_topic}' for an Islamic & motivational page.
Return ONLY a JSON object with these exact keys:
{{
  "eng": "A powerful 15-25 word English quote or verse translation",
  "bng": "A touching 20-30 word Bengali explanation or translation of the quote",
  "author": "Author or Source name in English",
  "caption": "Short engaging Bengali caption with 2 relevant emojis"
}}"""
        try:
            url = f"https://text.pollinations.ai/{quote(prompt)}?model=openai&seed={seed}&json=true"
            resp = requests.get(url, timeout=25)
            if resp.status_code == 200:
                data = json.loads(re.search(r'\{.*\}', resp.text, réponses=re.DOTALL).group(0))
                eng = data.get("eng", "")
                if len(eng) > 10 and not is_duplicate(eng, history_lines):
                    return {
                        "category": category_obj["name"],
                        "eng": eng,
                        "bng": data.get("bng", ""),
                        "author": data.get("author", "Drishtykon"),
                        "caption": data.get("caption", "জীবনবোধ ও প্রশান্তি 🤍")
                    }
        except Exception:
            time.sleep(1)

    fb = random.choice(FALLBACK_QUOTES)
    return {"category": fb["cat"], "eng": fb["eng"], "bng": fb["bng"], "author": fb["author"], "caption": fb["caption"]}

# ==========================================
# ৫. ছবি ডাউনলোডার ও ফটোকার্ড রেন্ডারার
# ==========================================
def download_relevant_image(keyword, output_path="thumb.jpg", w=800, h=800):
    seed = random.randint(100, 99999)
    url = f"https://image.pollinations.ai/prompt/{quote(keyword + ', cinematic lighting, 8k, aesthetic')}?width={w}&height={h}&seed={seed}&nologo=true"
    try:
        r = requests.get(url, timeout=20)
        if r.status_code == 200 and len(r.content) > 2000:
            with open(output_path, "wb") as f:
                f.write(r.content)
            return os.path.abspath(output_path)
    except Exception:
        pass
    return None

async def render_photocard(content, theme, thumb_path):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""
    html = f"""<!DOCTYPE html>
<html lang="en">
<head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@500;600;700&family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; margin:0; padding:0; }}
  body {{
    width: 1080px; height: 1080px; background: {theme['bg']};
    font-family: 'Poppins', 'Hind Siliguri', sans-serif;
    display: flex; flex-direction: column; justify-content: space-between; padding: 60px; color: #fff; position: relative;
  }}
  .card {{
    background: {theme['card']}; border: 2.5px solid {theme['accent']};
    border-radius: 36px; padding: 50px; text-align: center; box-shadow: 0 20px 50px rgba(0,0,0,0.5);
    backdrop-filter: blur(15px); margin: auto 0;
  }}
  .eng-text {{ font-size: 38px; font-weight: 600; line-height: 1.45; color: #ffffff; margin-bottom: 30px; }}
  .bng-text {{ font-size: 34px; font-weight: 500; line-height: 1.5; color: {theme['accent']}; border-top: 2px dashed rgba(255,255,255,0.25); padding-top: 25px; }}
  .author {{ font-size: 26px; font-weight: 700; color: #ffd166; margin-top: 20px; }}
  .badge {{ background: {theme['badge_bg']}; color: {theme['badge_txt']}; padding: 10px 30px; border-radius: 40px; font-size: 24px; font-weight: 700; align-self: flex-start; }}
  .footer {{ font-size: 24px; color: #ccc; display: flex; justify-content: space-between; align-items: center; }}
</style>
</head>
<body>
  <div class="badge">✦ {content['category']}</div>
  <div class="card">
    <div class="eng-text">“{content['eng']}”</div>
    <div class="bng-text">{content['bng']}</div>
    <div class="author">— {content['author']}</div>
  </div>
  <div class="footer"><div>Drishtykon • দৃষ্টিকোণ</div><div>Swipe to read ➔</div></div>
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
# ৬. প্রাকৃতিক ভয়েস ও রিলস ভিডিও রেন্ডারার
# ==========================================
async def generate_natural_voice(content, raw_audio="raw_voice.mp3", final_audio="voice.mp3"):
    cloned_success = False
    
    # প্রথমে ElevenLabs ট্রাই করবে (যদি কি থাকে)
    if ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID:
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
            headers = {"Accept": "audio/mpeg", "Content-Type": "application/json", "xi-api-key": ELEVENLABS_API_KEY}
            payload = {"text": f"{content['eng']}. {content['bng']}", "model_id": "eleven_multilingual_v2"}
            resp = requests.post(url, json=payload, headers=headers, timeout=30)
            if resp.status_code == 200 and len(resp.content) > 4000:
                with open(raw_audio, "wb") as f: f.write(resp.content)
                cloned_success = True
        except Exception:
            pass

    # ক্লাউড ক্লোনিং বা প্রাকৃতিক এজ-টিটিএস (ইংরেজি ও বাংলা আলাদা ভয়েস প্রনোনসিয়েশন)
    if not cloned_success:
        if os.path.exists(MY_VOICE_SAMPLE):
            try:
                from gradio_client import Client, handle_file
                client = Client("myshell-ai/OpenVoiceV2")
                res = client.predict(text=f"{content['eng']}. {content['bng']}", style="default", reference_speaker=handle_file(MY_VOICE_SAMPLE), api_name="/predict")
                if res and os.path.exists(str(res)):
                    shutil.copy(str(res), raw_audio)
                    cloned_success = True
            except Exception:
                pass

        if not cloned_success:
            # চমৎকার প্রাকৃতিক প্রনোনসিয়েশনের জন্য প্রিমিয়াম এজ-টিটিএস
            comm_eng = edge_tts.Communicate(content['eng'], "en-US-AriaNeural", rate="+0%", pitch="+0Hz")
            await comm_eng.save("eng_part.mp3")
            comm_bng = edge_tts.Communicate(content['bng'], "bn-BD-PradeepNeural", rate="-6%", pitch="-2Hz")
            await comm_bng.save("bng_part.mp3")
            
            # দুটি অডিও একসাথে মার্জ করা
            with open(raw_audio, "wb") as outfile:
                for p in ["eng_part.mp3", "bng_part.mp3"]:
                    with open(p, "rb") as readfile:
                        outfile.write(readfile.read())

    # স্টুডিও ফিল্টার দিয়ে রোবটিক তীক্ষ্ণতা কমানো এবং উষ্ণতা (Warmth) বাড়ানো
    studio_filter = "equalizer=f=120:width_type=o:width=2:g=4,equalizer=f=3500:width_type=o:width=2:g=-3.5,acompressor=threshold=-18dB:ratio=3:attack=10:release=100"
    try:
        subprocess.run(["ffmpeg", "-y", "-i", raw_audio, "-af", studio_filter, "-ar", "44100", final_audio], check=True)
    except Exception:
        shutil.copy(raw_audio, final_audio)
    return final_audio

async def render_reel_assets(content, theme, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""
    
    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
  body {{ width: 1080px; height: 1920px; background: {theme['bg']}; position: relative; overflow: hidden; margin:0; }}
  .photo {{ width: 100%; height: 100%; background: url('{bg_url}') center/cover no-repeat; opacity: 0.6; }}
  .grad {{ position: absolute; inset: 0; background: linear-gradient(180deg, rgba(0,0,0,0.6) 0%, rgba(0,0,0,0.3) 50%, rgba(0,0,0,0.85) 100%); }}
</style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""

    ov_html = f"""<!DOCTYPE html><html lang="en">
<head><meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Poppins:wght@600;700&family=Hind+Siliguri:wght@600;700&display=swap" rel="stylesheet">
<style>
  body {{ width: 1080px; height: 1920px; background: transparent; font-family: 'Poppins', 'Hind Siliguri', sans-serif; color: #fff; display: flex; flex-direction: column; justify-content: space-between; padding: 120px 75px 150px 75px; margin:0; }}
  .badge {{ align-self: center; background: {theme['badge_bg']}; color: {theme['badge_txt']}; padding: 14px 40px; border-radius: 50px; font-size: 32px; font-weight: 700; box-shadow: 0 10px 30px rgba(0,0,0,0.4); }}
  .box {{ text-align: center; background: rgba(10, 14, 26, 0.65); border: 3px solid {theme['accent']}; border-radius: 40px; padding: 60px 45px; box-shadow: 0 25px 60px rgba(0,0,0,0.7); backdrop-filter: blur(10px); }}
  .eng {{ font-size: 48px; font-weight: 700; line-height: 1.4; color: #ffffff; margin-bottom: 35px; }}
  .bng {{ font-size: 40px; font-weight: 600; line-height: 1.45; color: {theme['accent']}; border-top: 2px solid rgba(255,255,255,0.2); padding-top: 30px; }}
  .author {{ font-size: 32px; font-weight: 700; color: #ffd166; margin-top: 25px; }}
  .brand {{ text-align: center; font-size: 32px; font-weight: 700; color: {theme['accent']}; letter-spacing: 1px; }}
</style>
</head>
<body>
  <div class="badge">✦ {content['category']}</div>
  <div class="box">
    <div class="eng">“{content['eng']}”</div>
    <div class="bng">{content['bng']}</div>
    <div class="author">— {content['author']}</div>
  </div>
  <div class="brand">Drishtykon • দৃষ্টিকোণ 🎧</div>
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

def generate_ambient_music(filename, duration_sec):
    sample_rate = 44100
    n_samples = int(sample_rate * duration_sec)
    with wave.open(filename, 'w') as wav:
        wav.setparams((1, 2, sample_rate, n_samples, 'NONE', 'not compressed'))
        for i in range(n_samples):
            t = i / sample_rate
            val = math.sin(2 * math.pi * 150.0 * t) * 0.3 + math.sin(2 * math.pi * 225.0 * t) * 0.2
            envelope = min(1.0, t / 2.0, (duration_sec - t) / 2.0)
            sample = int(val * envelope * 3000)
            wav.writeframes(struct.pack('<h', max(-32767, min(32767, sample))))

async def build_engaging_reel(content, theme, bg_img_path, output_mp4="reel_video.mp4"):
    await render_reel_assets(content, theme, bg_img_path)
    await generate_natural_voice(content, "raw_voice.mp3", "voice.mp3")

    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"], capture_output=True, text=True)
    duration = max(10.0, float(probe.stdout.strip()) + 2.5) if probe.stdout.strip() else 14.0
    generate_ambient_music("ambient.wav", duration)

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
# ৭. ফেসবুক পাবলিশার (স্প্যাম প্রটেকশনসহ)
# ==========================================
def post_to_facebook(media_path, caption, is_video=False):
    # ফেসবুক যেন স্প্যাম না ভাবে, সেজন্য পোস্টের আগে র‍্যান্ডম ডিলে (১৫-৪৫০ সেকেন্ড)
    jitter = random.randint(15, 45)
    print(f"Anti-Spam Jitter: Waiting {jitter} seconds before publishing...")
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
# ৮. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    cat_idx = random.randint(0, len(CATEGORIES) - 1)
    theme_idx = (state.get("theme_index", 0) + random.randint(1, 3)) % len(COLOR_THEMES)
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    theme_obj = COLOR_THEMES[theme_obj := theme_idx % len(COLOR_THEMES)]

    content = generate_unique_content(category_obj, history)
    full_caption = f"{content['caption']}\n\n❝ {content['eng']} ❞\n({content['bng']})\n— {content['author']}\n\n#Drishtykon #দৃষ্টিকোণ #Inspiration #Peace"

    if post_type == "photo":
        thumb = download_relevant_image(content['eng'], "thumb.jpg", 700, 700)
        img_out = await render_photocard(content, theme_obj, thumb)
        post_to_facebook(img_out, full_caption, is_video=False)
        next_type = "video"
    else:
        bg = download_relevant_image(content['eng'], "v_bg.jpg", 1080, 1920)
        vid_out = await build_engaging_reel(content, theme_obj, bg)
        post_to_facebook(vid_out, full_caption, is_video=True)
        next_type = "photo"

    save_to_history(content["eng"])
    save_state({"post_type": next_type, "cat_index": cat_idx, "theme_index": theme_idx, "layout_index": 0})
    print("Workflow completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
