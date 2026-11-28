import os
import re
import glob
import json
import time
import wave
import random
import hashlib
import asyncio
import datetime
import requests
import subprocess
import edge_tts
import numpy as np
from urllib.parse import quote
from difflib import SequenceMatcher
from playwright.async_api import async_playwright

# ==========================================
# ১. কনফিগারেশন, পেজ ও এআই ক্রেডেনশিয়াল
# ==========================================
FB_PAGE_ID = (os.getenv("FB_PAGE_ID") or "").strip() or "1016136271582008"
FB_ACCESS_TOKEN = (os.getenv("FB_ACCESS_TOKEN") or "").strip() or (
    "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"
)
GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()

RAW_GROUP_IDS = (os.getenv("FB_GROUP_IDS") or "").strip() or ""
FB_GROUP_IDS = [gid.strip() for gid in RAW_GROUP_IDS.split(",") if gid.strip()]

HISTORY_FILE = "posted_history.txt"
STATE_FILE = "state_tracker.json"
MUSIC_DIR = "music"
VIDEO_DIR = "videos"

BENGALI_DIGITS = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
BENGALI_MONTHS = {
    1: "জানুয়ারি", 2: "ফেব্রুয়ারি", 3: "মার্চ", 4: "এপ্রিল",
    5: "মে", 6: "জুন", 7: "জুলাই", 8: "আগস্ট",
    9: "সেপ্টেম্বর", 10: "অক্টোবর", 11: "নভেম্বর", 12: "ডিসেম্বর"
}

def get_bengali_date():
    now = datetime.datetime.utcnow() + datetime.timedelta(hours=6)
    day = str(now.day).translate(BENGALI_DIGITS)
    month = BENGALI_MONTHS[now.month]
    year = str(now.year).translate(BENGALI_DIGITS)
    return f"{day} {month}, {year}"

# ==========================================
# ২. ফন্ট, থিম, ভয়েস ও টপিক লিস্ট
# ==========================================
BENGALI_FONTS = [
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 58, "v_size": 64},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 56, "v_size": 60},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 58, "v_size": 62}
]

VIBRANT_THEMES = [
    {"name": "Gold & Midnight", "primary": "#ffea00", "secondary": "#ffffff", "accent": "#ff4d6d", "badge_bg": "#ffea00", "badge_txt": "#1e1b4b", "bar_col": "yellow"},
    {"name": "Amber & Ocean", "primary": "#ffbe0b", "secondary": "#ffffff", "accent": "#00f5d4", "badge_bg": "#ffbe0b", "badge_txt": "#00253b", "bar_col": "gold"},
    {"name": "Cyan & Royal", "primary": "#00f5d4", "secondary": "#ffffff", "accent": "#ffbe0b", "badge_bg": "#00f5d4", "badge_txt": "#10002b", "bar_col": "cyan"},
    {"name": "Crimson & Gold", "primary": "#fde047", "secondary": "#ffffff", "accent": "#38bdf8", "badge_bg": "#fde047", "badge_txt": "#450a0a", "bar_col": "yellow"}
]

BANGLA_VOICES = [
    "bn-BD-PradeepNeural",   # গম্ভীর ও শান্ত বাংলাদেশি পুরুষ কণ্ঠ
    "bn-BD-NabanitaNeural"   # কোমল ও স্পষ্ট বাংলাদেশি নারী কণ্ঠ
]

REEL_3POINT_TOPICS = [
    ("মধ্যবিত্তের বাস্তবতা", "মধ্যবিত্ত ঘরের বড় ছেলেদের যে ৩টি নীরব কষ্ট কেউ কখনো বুঝতে পারে না"),
    ("পারিবারিক বন্ধন", "সংসারে শান্তি ধরে রাখার ৩টি সহজ নিয়ম যা অনেকেই মানতে ভুলে যায়"),
    ("মানব চরিত্র", "কোন ৩টি লক্ষণ দেখলে বুঝবেন কাছের মানুষটি আসলেই আপনার ভালো চায়"),
    ("জীবনের উপলব্ধি", "বয়স ২৫ পার হওয়ার পর জীবনের যে ৩টি কঠিন সত্য মানুষ বুঝতে শুরু করে"),
    ("প্রবাস জীবন", "প্রবাসী মানুষদের যে ৩টি ত্যাগ দেশে থাকা অনেকেই কখনো জানতে পারে না"),
    ("ইসলামিক জীবনবোধ", "মানসিক অশান্তি দূর করার ৩টি কার্যকরী ইসলামিক অভ্যাস"),
    ("পারিবারিক বন্ধন", "বিয়ের পর একজন মেয়ের জীবনের যে ৩টি পরিবর্তন কেউ মুখে বলে না"),
    ("মানব চরিত্র", "যে ৩টি কথা কখনোই কাউকে বিশ্বাস করে বলা উচিত নয়"),
    ("কর্মজীবন ও স্বপ্ন", "নিজের পায়ে দাঁড়াতে চাইলে যে ৩টি অভ্যাস আজই বদলানো জরুরি"),
    ("সময় ও পরিবর্তন", "স্কুল-কলেজ ছাড়ার পর বন্ধুত্বের যে ৩টি পরিবর্তন আমাদের নীরবে কাঁদায়"),
    ("পারিবারিক বন্ধন", "বৃদ্ধ বয়সে মা-বাবার যে ৩টি ছোট চাহিদা সন্তানের পূরণ করা উচিত"),
    ("জীবনের উপলব্ধি", "জীবনে বারবার ঠকা থেকে বাঁচতে যে ৩টি শিক্ষা মনে রাখা দরকার"),
    ("মধ্যবিত্তের বাস্তবতা", "অভাবের দিনে মানুষের যে ৩টি আসল রূপ চোখের সামনে ভেসে ওঠে"),
    ("ইসলামিক জীবনবোধ", "রিজিকে বরকত বাড়ানোর ৩টি সহজ ও পরীক্ষিত আমল"),
    ("জীবনের উপলব্ধি", "রাগের মাথায় কখনো যে ৩টি কাজ করা উচিত নয়")
]

PHOTO_QUESTION_TOPICS = [
    ("পারিবারিক আলোচনা", "সংসারে শান্তি ধরে রাখার জন্য টাকা বেশি জরুরি, নাকি একে অপরের প্রতি সম্মান?"),
    ("জীবনের প্রশ্ন", "একজন মানুষের আসল চরিত্র কখন সবচেয়ে ভালো চেনা যায়—বিপদের দিনে, নাকি তার হাতে ক্ষমতা এলে?"),
    ("মধ্যবিত্তের গল্প", "মধ্যবিত্ত পরিবারের সবচেয়ে বড় চাপ কোনটি—সমাজের কথা, নাকি ভবিষ্যতের দুশ্চিন্তা?"),
    ("সম্পর্কের বাস্তবতা", "পুরনো কোনো সম্পর্ক নষ্ট হয়ে গেলে কি আবার সুযোগ দেওয়া উচিত, নাকি নীরবে সরে আসা ভালো?"),
    ("সময় ও পরিবর্তন", "বড় হয়ে যাওয়ার পর শৈশবের কোন জিনিসটি আপনার আজও সবচেয়ে বেশি মনে পড়ে?"),
    ("মানসিক শান্তি", "কেউ অকারণে অপমান করলে চুপ করে সরে আসা কি দুর্বলতা, নাকি বুদ্ধিমত্তা?"),
    ("প্রবাস ও পরিবার", "দেশের বাইরে গিয়ে বেশি টাকা উপার্জন, নাকি দেশে পরিবারের পাশে থেকে অল্প আয়ে থাকা—কোনটি ভালো?"),
    ("ইসলামিক ভাবনা", "মন খুব অস্থির হয়ে পড়লে কোন কাজটি আপনাকে সবচেয়ে বেশি মানসিক প্রশান্তি দেয়?")
]

CATEGORY_HASHTAGS = {
    "মধ্যবিত্তের বাস্তবতা": ["#মধ্যবিত্ত", "#মধ্যবিত্তের_গল্প", "#বাস্তব_জীবন", "#অনুভূতি", "#দৃষ্টিকোণ"],
    "পারিবারিক বন্ধন": ["#পরিবার", "#সুখী_সংসার", "#আপনজন", "#পারিবারিক_গল্প", "#দৃষ্টিকোণ"],
    "মানব চরিত্র": ["#মানব_চরিত্র", "#বাস্তবতা", "#জীবনের_শিক্ষা", "#আত্মসম্মান", "#দৃষ্টিকোণ"],
    "জীবনের উপলব্ধি": ["#জীবনের_উপলব্ধি", "#মানসিক_শান্তি", "#বাস্তব_সত্য", "#জীবনবোধ", "#দৃষ্টিকোণ"],
    "প্রবাস জীবন": ["#প্রবাসী", "#প্রবাস_জীবন", "#পরিশ্রম", "#পরিবার", "#দৃষ্টিকোণ"],
    "ইসলামিক জীবনবোধ": ["#ইসলামিক_জীবনবোধ", "#তাওয়াক্কুল", "#ধৈর্য", "#মানসিক_প্রশান্তি", "#দৃষ্টিকোণ"],
    "কর্মজীবন ও স্বপ্ন": ["#স্বপ্ন_ও_দায়িত্ব", "#সাফল্য", "#আত্মউন্নয়ন", "#পরিশ্রম", "#দৃষ্টিকোণ"],
    "সময় ও পরিবর্তন": ["#সময়ের_পরিবর্তন", "#স্মৃতি", "#বন্ধুত্ব", "#জীবনের_গল্প", "#দৃষ্টিকোণ"]
}

# ==========================================
# ৩. স্টেট, মিডিয়া রোটেশন ও ডুপ্লিকেট চেকার
# ==========================================
def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                st = json.load(f)
                if "used_hashes" not in st:
                    st["used_hashes"] = []
                return st
        except Exception:
            pass
    return {
        "post_type": "video",
        "theme_index": 0,
        "video_index": 0,
        "music_index": 0,
        "reel_topic_index": 0,
        "photo_topic_index": 0,
        "voice_index": 0,
        "used_hashes": []
    }

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def pick_next_local_media(folder, extensions, state, state_key):
    files = []
    if os.path.isdir(folder):
        for ext in extensions:
            files.extend(glob.glob(os.path.join(folder, f"*.{ext}")))
            files.extend(glob.glob(os.path.join(folder, f"*.{ext.upper()}")))
    files = sorted(list(set(files)))
    if not files:
        return None
    idx = state.get(state_key, 0) % len(files)
    chosen = files[idx]
    state[state_key] = (idx + 1) % len(files)
    print(f"Selected {state_key} [{idx + 1}/{len(files)}]: {chosen}")
    return os.path.abspath(chosen)

def fetch_live_fb_history():
    texts = []
    endpoints = [
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/posts?fields=message&limit=80&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos?fields=description&limit=80&access_token={FB_ACCESS_TOKEN}"
    ]
    for url in endpoints:
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200:
                for item in r.json().get("data", []):
                    msg = item.get("message") or item.get("description") or ""
                    if msg:
                        texts.append(re.sub(r'\s+', ' ', msg.split("\n")[0]).strip())
        except Exception:
            pass
    return texts

def load_all_used_records(state):
    records = list(state.get("used_hashes", []))
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            records.extend([line.strip() for line in f if line.strip()])
    records.extend(fetch_live_fb_history())
    return records

def record_used_text(main_text, state):
    clean_t = re.sub(r'\s+', ' ', main_text).strip()
    t_hash = hashlib.md5(clean_t.encode('utf-8')).hexdigest()
    entry = f"{t_hash}|||{clean_t}"
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    used_list = state.get("used_hashes", [])
    used_list.append(entry)
    state["used_hashes"] = used_list[-400:]

def build_hashtags(cat_name):
    tags = CATEGORY_HASHTAGS.get(cat_name, ["#জীবনের_উপলব্ধি", "#বাস্তব_কথা", "#অনুপ্রেরণা", "#দৃষ্টিকোণ"])
    return " ".join(tags)

# ==========================================
# ৪. Gemini AI (৩-পয়েন্ট রিলস স্ক্রিপ্ট ও আলোচনামূলক ফটোকার্ড)
# ==========================================
def call_gemini_json(prompt):
    if not GEMINI_API_KEY:
        return None
    models = ["gemini-3.5-flash-lite", "gemini-4-hydrogen", "gemini-2.5-flash-lite"]
    for attempt in range(3):
        model_name = models[attempt % len(models)]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {"temperature": 1.0, "responseMimeType": "application/json"}
        }
        try:
            r = requests.post(url, json=payload, timeout=30)
            if r.status_code == 200:
                raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw = re.sub(r'^```json\s*|\s*```$', '', raw).strip()
                print(f"Gemini AI response received via {model_name}")
                return json.loads(raw)
            else:
                print(f"Gemini error ({model_name}): {r.status_code}")
        except Exception as e:
            print(f"Gemini attempt {attempt+1} failed:", e)
        time.sleep(2)
    return None

def generate_3point_reel_script(state, used_records):
    idx = state.get("reel_topic_index", 0) % len(REEL_3POINT_TOPICS)
    cat_name, topic_idea = REEL_3POINT_TOPICS[idx]
    state["reel_topic_index"] = (idx + 1) % len(REEL_3POINT_TOPICS)

    recent_list = "\n".join([f"- {rec.split('|||')[-1][:70]}" for rec in used_records[-30:]]) or "কোনোটিই নয়"

    prompt = f"""আপনি বাংলাদেশের জনপ্রিয় ফেসবুক পেজ 'দৃষ্টিকোণ'-এর একজন দক্ষ রিলস স্ক্রিপ্ট লেখক।
ক্যাটাগরি: {cat_name}
বিষয়: {topic_idea}

একটি ২৫ থেকে ৩০ সেকেন্ডের ভয়েসওভার রিলসের জন্য নিচের নিয়মে একদম নতুন ও হৃদয়ছোঁয়া বাংলা স্ক্রিপ্ট লিখুন:
১. hook: প্রথম ৩ সেকেন্ডে দর্শককে আটকে রাখার মতো একটি আকর্ষণীয় শিরোনাম (সর্বোচ্চ ৯-১২ শব্দ)।
২. points: ঠিক ৩টি সংক্ষিপ্ত ও বাস্তবমুখী পয়েন্টের লিস্ট। প্রতিটি পয়েন্ট ১১ থেকে ১৬ শব্দের মধ্যে হবে এবং সহজ স্বাভাবিক বাংলায় লিখবেন যাতে ভয়েসওভারে শুনতে খুব সুন্দর লাগে। (কোনো স্ল্যাশ `/` ব্যবহার করবেন না, স্বাভাবিক শালীন শব্দ ব্যবহার করুন)।
৩. cta: শেষের প্রশ্ন যাতে মানুষ কমেন্ট করে (যেমন: "এর মধ্যে কোনটি আপনার সাথে মিলে গেছে? কমেন্টে ১, ২ না ৩ লিখে জানান।")।
৪. caption: ফেসবুকে দেওয়ার জন্য ২ লাইনের একটি সুন্দর ক্যাপশন।
৫. নিচের সম্প্রতি ব্যবহৃত শিরোনামগুলোর সাথে যেন হুবহু মিল না থাকে:
{recent_list}

শুধুমাত্র এই JSON ফরম্যাটে উত্তর দিন:
{{"hook": "...", "points": ["...", "...", "..."], "cta": "...", "caption": "..."}}"""

    obj = call_gemini_json(prompt)
    if obj and isinstance(obj.get("points"), list) and len(obj["points"]) >= 3:
        return {
            "category": cat_name,
            "hook": obj["hook"].strip(),
            "points": [p.strip() for p in obj["points"][:3]],
            "cta": obj.get("cta", "এর মধ্যে কোনটি আপনার সাথে মিলে গেছে? কমেন্টে ১, ২ না ৩ লিখুন।").strip(),
            "caption": obj.get("caption", obj["hook"]).strip(),
            "hashtags": build_hashtags(cat_name)
        }

    # ব্যাকআপ ৩-পয়েন্ট স্ক্রিপ্ট
    return {
        "category": cat_name,
        "hook": "জীবনে মানসিক শান্তি ধরে রাখার ৩টি সহজ উপায়",
        "points": [
            "অন্যের জীবনের সাথে নিজের জীবনের তুলনা করা আজই বন্ধ করে দিন।",
            "সব তর্কে জেতার চেষ্টা না করে কখনো কখনো নীরব থাকতে শিখুন।",
            "যা আছে তাতেই শুকরিয়া আদায় করে প্রতিদিন একটু একটু করে এগিয়ে যান।"
        ],
        "cta": "এর মধ্যে কোনটি আপনার কাছে সবচেয়ে জরুরি মনে হয়? কমেন্টে ১, ২ না ৩ লিখুন।",
        "caption": "মানসিক শান্তিই জীবনের সবচেয়ে বড় সম্পদ।",
        "hashtags": build_hashtags(cat_name)
    }

def generate_discussion_photocard_content(state, used_records):
    idx = state.get("photo_topic_index", 0) % len(PHOTO_QUESTION_TOPICS)
    cat_name, topic_idea = PHOTO_QUESTION_TOPICS[idx]
    state["photo_topic_index"] = (idx + 1) % len(PHOTO_QUESTION_TOPICS)

    prompt = f"""আপনি বাংলাদেশের জনপ্রিয় ফেসবুক পেজ 'দৃষ্টিকোণ'-এর কন্টেন্ট ক্রিয়েটর।
ক্যাটাগরি: {cat_name}
মূল ভাবনা: {topic_idea}

ফেসবুকে প্রচুর কমেন্ট ও আলোচনা তৈরি করার জন্য ১টি হৃদয়ছোঁয়া বাস্তবমুখী প্রশ্ন তৈরি করুন:
১. question: ১৬ থেকে ২৪ শব্দের মধ্যে একটি স্পষ্ট ও ভাবনা জাগানো বাংলা প্রশ্ন।
২. subtext: প্রশ্নটির নিচে ছোট করে দেওয়ার জন্য ১ লাইনের ছোট্ট অনুপ্রেরণা (৬-১০ শব্দ, যেমন: আপনার বাস্তব অভিজ্ঞতা কমেন্টে জানান)।
৩. caption: ফেসবুক পোস্টের জন্য ২ লাইনের আকর্ষণীয় ক্যাপশন।
৪. img_keyword: ব্যাকগ্রাউন্ড ছবির জন্য ২-৩ শব্দের ইংরেজি কিওয়ার্ড (যেমন: sunset city rain)।

শুধুমাত্র এই JSON ফরম্যাটে উত্তর দিন:
{{"question": "...", "subtext": "...", "caption": "...", "img_keyword": "..."}}"""

    obj = call_gemini_json(prompt)
    if obj and obj.get("question"):
        return {
            "category": cat_name,
            "question": obj["question"].strip(),
            "subtext": obj.get("subtext", "আপনার বাস্তব অভিজ্ঞতা কমেন্টে লিখে জানান 👇").strip(),
            "caption": obj.get("caption", obj["question"]).strip(),
            "img_keyword": obj.get("img_keyword", "moody sunset evening").strip(),
            "hashtags": build_hashtags(cat_name)
        }

    return {
        "category": cat_name,
        "question": topic_idea,
        "subtext": "আপনার বাস্তব অভিজ্ঞতা কমেন্টে লিখে জানান 👇",
        "caption": topic_idea,
        "img_keyword": "moody evening sky",
        "hashtags": build_hashtags(cat_name)
    }

# ==========================================
# ৫. বাংলা ভয়েসওভার জেনারেটর (edge-tts) ও অডিও মিক্সিং
# ==========================================
def get_media_duration(filepath):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", filepath
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)

async def synthesize_bangla_voice(text, voice_name, output_mp3):
    for attempt in range(3):
        try:
            communicate = edge_tts.Communicate(text, voice_name, rate="-5%", pitch="-2Hz")
            await communicate.save(output_mp3)
            if os.path.exists(output_mp3) and os.path.getsize(output_mp3) > 1000:
                return True
        except Exception as e:
            print(f"TTS attempt {attempt+1} failed:", e)
            await asyncio.sleep(2)
    return False

async def build_voiceover_segments(script, state):
    v_idx = state.get("voice_index", 0) % len(BANGLA_VOICES)
    voice_name = BANGLA_VOICES[v_idx]
    state["voice_index"] = (v_idx + 1) % len(BANGLA_VOICES)
    print("Using Bangla Voice:", voice_name)

    spoken_segments = [
        script["hook"],
        f"প্রথমত, {script['points'][0]}",
        f"দ্বিতীয়ত, {script['points'][1]}",
        f"তৃতীয়ত, {script['points'][2]}",
        script["cta"]
    ]

    seg_files = []
    timings = []
    current_t = 0.0

    for i, text in enumerate(spoken_segments):
        mp3_path = f"vo_seg_{i}.mp3"
        ok = await synthesize_bangla_voice(text, voice_name, mp3_path)
        if not ok:
            raise RuntimeError(f"Failed to synthesize Bangla TTS for segment {i}")
        dur = get_media_duration(mp3_path)
        timings.append((current_t, current_t + dur))
        current_t += dur
        seg_files.append(mp3_path)

    with open("vo_list.txt", "w", encoding="utf-8") as f:
        for sf in seg_files:
            f.write(f"file '{os.path.abspath(sf)}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "vo_list.txt", "-c:a", "aac", "-b:a", "128k", "full_voice.m4a"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return "full_voice.m4a", timings, current_t

def prepare_soft_bg_music(duration_sec, state, output_audio="soft_bgm.m4a"):
    chosen_track = pick_next_local_media(MUSIC_DIR, ["mp3", "wav", "m4a", "aac", "ogg"], state, "music_index")
    if not chosen_track:
        return None
    fade_out_start = max(0.5, duration_sec - 1.5)
    cmd = [
        "ffmpeg", "-y", "-stream_loop", "-1", "-i", chosen_track,
        "-t", f"{duration_sec:.2f}",
        "-af", f"afade=t=in:st=0:d=1.0,afade=t=out:st={fade_out_start:.2f}:d=1.5",
        "-c:a", "aac", "-b:a", "128k", output_audio
    ]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return output_audio

# ==========================================
# ৬. পর্দার ওভারলে (৫টি আলাদা স্লাইড) ও ফটোকার্ড রেন্ডারার
# ==========================================
DRISHTYKON_EYE_SVG = """
<div style="display:flex; flex-direction:column; align-items:center;">
  <svg width="58" height="34" viewBox="0 0 68 42" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M4 21C14 6 26 2 34 2C42 2 54 6 64 21C54 36 42 40 34 40C26 40 14 36 4 21Z" stroke="white" stroke-width="4"/>
    <circle cx="34" cy="21" r="11" stroke="white" stroke-width="3.5"/>
    <circle cx="34" cy="21" r="5" fill="white"/>
  </svg>
  <div style="font-size:22px; font-weight:700; color:#ffffff; margin-top:2px;">দৃষ্টিকোণ</div>
</div>
"""

FONT_IMPORT = "<link href='https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@600;700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

async def render_5_reel_slides(script, theme, font_obj):
    f_css = font_obj["css"]
    v_sz = font_obj["v_size"]
    bn_nums = ["১", "২", "৩"]

    slide_htmls = []

    # স্লাইড ০: আকর্ষণীয় হুক (প্রথম ৩-৪ সেকেন্ড)
    slide_htmls.append(f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ width:1080px; height:1920px; background:transparent; font-family:{f_css}; color:#fff; display:flex; flex-direction:column; justify-content:space-between; padding:120px 70px 230px 70px; }}
      .top {{ display:flex; justify-content:space-between; align-items:center; }}
      .cat {{ background:rgba(0,0,0,0.7); border:2px solid {theme['primary']}; color:{theme['primary']}; padding:10px 30px; border-radius:40px; font-size:30px; font-weight:700; }}
      .center {{ text-align:center; background:rgba(0,0,0,0.68); border:3px solid {theme['primary']}; border-radius:36px; padding:65px 45px; box-shadow:0 20px 60px rgba(0,0,0,0.8); }}
      .hook-tag {{ display:inline-block; background:#e63946; color:#fff; padding:8px 32px; border-radius:30px; font-size:30px; font-weight:700; margin-bottom:28px; }}
      .hook-txt {{ font-size:{v_sz+8}px; font-weight:700; line-height:1.38; color:{theme['primary']}; text-shadow:0 4px 18px rgba(0,0,0,0.95); }}
      .bot {{ text-align:center; font-size:30px; font-weight:700; color:#ffffff; text-shadow:0 3px 12px rgba(0,0,0,0.98); }}
    </style></head><body>
      <div class="top"><div class="cat">✦ {script['category']}</div>{DRISHTYKON_EYE_SVG}</div>
      <div class="center">
        <div class="hook-tag">অবশ্যই জানুন</div>
        <div class="hook-txt">{script['hook']}</div>
      </div>
      <div class="bot">শেষ পর্যন্ত শুনুন 🎧 • দৃষ্টিকোণ</div>
    </body></html>""")

    # স্লাইড ১, ২, ৩: একেকটি পয়েন্ট বড় ও স্পষ্টভাবে
    for i in range(3):
        slide_htmls.append(f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
        <style>
          * {{ margin:0; padding:0; box-sizing:border-box; }}
          body {{ width:1080px; height:1920px; background:transparent; font-family:{f_css}; color:#fff; display:flex; flex-direction:column; justify-content:space-between; padding:120px 70px 230px 70px; }}
          .top {{ display:flex; justify-content:space-between; align-items:center; }}
          .mini-hook {{ max-width:740px; background:rgba(0,0,0,0.68); border-left:6px solid {theme['primary']}; padding:14px 24px; border-radius:14px; font-size:28px; font-weight:700; color:{theme['primary']}; }}
          .center {{ text-align:center; background:rgba(0,0,0,0.66); border-radius:36px; padding:60px 48px; border:2px solid rgba(255,255,255,0.22); box-shadow:0 20px 55px rgba(0,0,0,0.75); }}
          .num-circle {{ width:110px; height:110px; line-height:110px; border-radius:50%; background:{theme['primary']}; color:#111; font-size:56px; font-weight:700; margin:0 auto 34px auto; box-shadow:0 8px 25px rgba(0,0,0,0.6); }}
          .pt-txt {{ font-size:{v_sz+2}px; font-weight:700; line-height:1.45; color:#ffffff; text-shadow:0 4px 16px rgba(0,0,0,0.95); }}
          .bot {{ text-align:center; font-size:28px; font-weight:700; color:rgba(255,255,255,0.92); text-shadow:0 3px 12px rgba(0,0,0,0.98); }}
        </style></head><body>
          <div class="top"><div class="mini-hook">{script['hook']}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="center">
            <div class="num-circle">{bn_nums[i]}</div>
            <div class="pt-txt">“{script['points'][i]}”</div>
          </div>
          <div class="bot">ফলো করুন: দৃষ্টিকোণ ❤️</div>
        </body></html>""")

    # স্লাইড ৪: কমেন্ট ট্রিগার (CTA)
    slide_htmls.append(f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ width:1080px; height:1920px; background:transparent; font-family:{f_css}; color:#fff; display:flex; flex-direction:column; justify-content:space-between; padding:120px 70px 230px 70px; }}
      .top {{ display:flex; justify-content:space-between; align-items:center; }}
      .cat {{ background:rgba(0,0,0,0.7); border:2px solid {theme['primary']}; color:{theme['primary']}; padding:10px 30px; border-radius:40px; font-size:30px; font-weight:700; }}
      .center {{ text-align:center; background:rgba(0,0,0,0.72); border:3px solid {theme['accent']}; border-radius:36px; padding:65px 45px; }}
      .cta-txt {{ font-size:{v_sz+2}px; font-weight:700; line-height:1.45; color:{theme['primary']}; margin-bottom:36px; }}
      .btn-pill {{ display:inline-block; background:{theme['primary']}; color:#111; padding:16px 46px; border-radius:50px; font-size:34px; font-weight:700; }}
      .bot {{ text-align:center; font-size:30px; font-weight:700; color:#ffffff; text-shadow:0 3px 12px rgba(0,0,0,0.98); }}
    </style></head><body>
      <div class="top"><div class="cat">✦ আপনার মতামত</div>{DRISHTYKON_EYE_SVG}</div>
      <div class="center">
        <div class="cta-txt">{script['cta']}</div>
        <div class="btn-pill">কমেন্টে জানান 👇</div>
      </div>
      <div class="bot">নতুন ভিডিও পেতে 'দৃষ্টিকোণ' ফলো করুন 🌿</div>
    </body></html>""")

    out_pngs = []
    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        for i, html in enumerate(slide_htmls):
            h_path = f"slide_{i}.html"
            p_path = f"ov_{i}.png"
            with open(h_path, "w", encoding="utf-8") as f:
                f.write(html)
            await page.goto(f"file://{os.path.abspath(h_path)}", wait_until="networkidle")
            await page.wait_for_timeout(500)
            await page.screenshot(path=p_path, omit_background=True)
            out_pngs.append(p_path)
        await browser.close()
    return out_pngs

async def build_voiced_3point_reel(script, theme, font_obj, state, output_mp4="reel_video.mp4"):
    voice_file, timings, total_dur = await build_voiceover_segments(script, state)
    ov_pngs = await render_5_reel_slides(script, theme, font_obj)
    bgm_file = prepare_soft_bg_music(total_dur, state)
    bg_video = pick_next_local_media(VIDEO_DIR, ["mp4", "mov", "webm", "mkv"], state, "video_index")

    if not bg_video or not os.path.exists(bg_video):
        raise RuntimeError("No local video found in 'videos/' folder!")

    (s0, e0), (s1, e1), (s2, e2), (s3, e3), (s4, e4) = timings

    video_filter = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"eq=brightness=-0.28:contrast=1.14,setsar=1,fps=25[bg];"
        f"[bg][1:v]overlay=0:0:enable='between(t,{s0:.2f},{e0:.2f})'[v1];"
        f"[v1][2:v]overlay=0:0:enable='between(t,{s1:.2f},{e1:.2f})'[v2];"
        f"[v2][3:v]overlay=0:0:enable='between(t,{s2:.2f},{e2:.2f})'[v3];"
        f"[v3][4:v]overlay=0:0:enable='between(t,{s3:.2f},{e3:.2f})'[v4];"
        f"[v4][5:v]overlay=0:0:enable='between(t,{s4:.2f},{e4:.2f})'[v5];"
        f"color=c={theme['bar_col']}:s=1080x12:d={total_dur:.2f}[bar];"
        f"[v5][bar]overlay=x='-W+(W*t/{total_dur:.2f})':y=1908:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-t", f"{total_dur:.2f}", "-i", bg_video,
        "-i", ov_pngs[0], "-i", ov_pngs[1], "-i", ov_pngs[2], "-i", ov_pngs[3], "-i", ov_pngs[4],
        "-i", voice_file
    ]

    if bgm_file and os.path.exists(bgm_file):
        cmd.extend(["-i", bgm_file])
        full_filter = (
            video_filter + ";"
            "[6:a]volume=1.35[vo];[7:a]volume=0.14[bgm];"
            "[vo][bgm]amix=inputs=2:duration=first:dropout_transition=2[a_final]"
        )
        audio_map = "[a_final]"
    else:
        full_filter = video_filter
        audio_map = "6:a"

    cmd.extend([
        "-filter_complex", full_filter,
        "-map", "[v_final]", "-map", audio_map,
        "-t", f"{total_dur:.2f}",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", output_mp4
    ])

    subprocess.run(cmd, check=True)
    return output_mp4

def extract_frame_from_local_video(state, output_path="thumb.jpg"):
    vid = pick_next_local_media(VIDEO_DIR, ["mp4", "mov", "webm", "mkv"], state, "video_index")
    if vid:
        try:
            subprocess.run(
                ["ffmpeg", "-y", "-ss", "00:00:01", "-i", vid, "-vframes", "1", "-q:v", "2", output_path],
                check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
            )
            if os.path.exists(output_path):
                return os.path.abspath(output_path)
        except Exception:
            pass
    return None

def download_relevant_image(keyword, state, output_path="thumb.jpg"):
    seed = random.randint(1000, 999999)
    safe_prompt = quote(f"{keyword}, moody aesthetic photography, dark cinematic lighting, no text")
    for u in [
        f"https://image.pollinations.ai/prompt/{safe_prompt}?width=1080&height=1080&seed={seed}&nologo=true",
        f"https://picsum.photos/seed/{seed}/1080/1080"
    ]:
        try:
            r = requests.get(u, timeout=20)
            if r.status_code == 200 and len(r.content) > 2048:
                with open(output_path, "wb") as f:
                    f.write(r.content)
                return os.path.abspath(output_path)
        except Exception:
            pass
    return extract_frame_from_local_video(state, output_path)

async def render_discussion_photocard(content, theme, font_obj, thumb_path, output_img="photocard.png"):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""
    bn_date = get_bengali_date()
    f_css = font_obj["css"]
    q_sz = font_obj["q_size"]

    html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
    <style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:1080px; height:1080px; background:#0b1120; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; }}
      .full-photo {{ position:absolute; inset:0; background:url('{thumb_url}') center/cover no-repeat; opacity:0.55; }}
      .grad-shadow {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.5) 0%, rgba(0,0,0,0.65) 45%, rgba(0,0,0,0.94) 100%); }}
      .top-bar {{ position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; padding:45px 55px; }}
      .date-pill {{ font-size:26px; font-weight:700; color:{theme['badge_txt']}; background:{theme['badge_bg']}; padding:8px 24px; border-radius:30px; }}
      .bottom-content {{ position:absolute; left:65px; right:65px; bottom:70px; z-index:3; }}
      .ask-badge {{ display:inline-block; background:#e63946; color:#ffffff; padding:10px 28px; border-radius:30px; font-size:28px; font-weight:700; margin-bottom:26px; }}
      .main-q {{ font-size:{q_sz+4}px; font-weight:700; color:{theme['primary']}; line-height:1.38; text-shadow:0 4px 20px rgba(0,0,0,0.95); margin-bottom:26px; }}
      .sub-q {{ font-size:32px; font-weight:700; color:#ffffff; margin-bottom:32px; }}
      .sub-footer {{ display:flex; justify-content:space-between; align-items:center; border-top:2px solid rgba(255,255,255,0.3); padding-top:20px; }}
      .brand {{ font-size:36px; font-weight:700; color:#ffffff; }}
      .share-txt {{ font-size:24px; color:#e5e7eb; }}
    </style></head><body>
      <div class="full-photo"></div><div class="grad-shadow"></div>
      <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
      <div class="bottom-content">
        <div class="ask-badge">আপনার মতামত কী?</div>
        <div class="main-q">“{content['question']}”</div>
        <div class="sub-q">{content['subtext']}</div>
        <div class="sub-footer"><div class="brand">- দৃষ্টিকোণ</div><div class="share-txt">কমেন্টে জানান • ফলো করুন</div></div>
      </div>
    </body></html>"""

    with open("temp_card.html", "w", encoding="utf-8") as f:
        f.write(html_code)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1080})
        await page.goto(f"file://{os.path.abspath('temp_card.html')}", wait_until="networkidle")
        await page.wait_for_timeout(800)
        await page.screenshot(path=output_img)
        await browser.close()
    return output_img

# ==========================================
# ৭. ফেসবুক পেজ ও গ্রুপ পাবলিশার
# ==========================================
def share_to_facebook_groups(media_path, caption_text, is_video=False, page_post_id=None):
    if not FB_GROUP_IDS:
        return
    for group_id in FB_GROUP_IDS:
        try:
            if not is_video:
                url = f"https://graph.facebook.com/v19.0/{group_id}/photos"
                with open(media_path, "rb") as f_in:
                    r = requests.post(url, data={"caption": caption_text, "published": "true", "access_token": FB_ACCESS_TOKEN}, files={"source": f_in}, timeout=120)
            else:
                url = f"https://graph-video.facebook.com/v19.0/{group_id}/videos"
                with open(media_path, "rb") as f_in:
                    r = requests.post(url, data={"description": caption_text, "published": "true", "access_token": FB_ACCESS_TOKEN}, files={"source": f_in}, timeout=240)
            if r.status_code == 200:
                continue
            if page_post_id:
                feed_url = f"https://graph.facebook.com/v19.0/{group_id}/feed"
                post_link = f"https://www.facebook.com/{page_post_id}"
                requests.post(feed_url, data={"message": caption_text, "link": post_link, "access_token": FB_ACCESS_TOKEN}, timeout=60)
        except Exception:
            pass

def post_photo_to_facebook(image_path, caption_text):
    time.sleep(random.randint(3, 6))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    for _ in range(3):
        try:
            with open(image_path, "rb") as img_f:
                resp = requests.post(url, data={"caption": caption_text, "published": "true", "access_token": FB_ACCESS_TOKEN}, files={"source": img_f}, timeout=120)
            if resp.status_code == 200:
                post_id = resp.json().get("post_id") or resp.json().get("id")
                share_to_facebook_groups(image_path, caption_text, is_video=False, page_post_id=post_id)
                return
        except Exception:
            pass
        time.sleep(5)
    raise RuntimeError("Failed to publish photo to Facebook.")

def post_video_to_facebook(video_path, description_text):
    time.sleep(random.randint(3, 6))
    endpoints = [
        f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos"
    ]
    for url in endpoints:
        for _ in range(2):
            try:
                with open(video_path, "rb") as vid_f:
                    resp = requests.post(url, data={"description": description_text, "published": "true", "access_token": FB_ACCESS_TOKEN}, files={"source": vid_f}, timeout=300)
                if resp.status_code == 200:
                    vid_id = resp.json().get("id")
                    share_to_facebook_groups(video_path, description_text, is_video=True, page_post_id=vid_id)
                    return
            except Exception:
                pass
            time.sleep(6)
    raise RuntimeError("Failed to publish video to Facebook.")

# ==========================================
# ৮. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    used_records = load_all_used_records(state)

    theme_idx = (state.get("theme_index", 0) + 1) % len(VIBRANT_THEMES)
    font_obj = random.choice(BENGALI_FONTS)
    post_type = state.get("post_type", "video")
    theme_obj = VIBRANT_THEMES[theme_idx]

    if post_type == "video":
        script = generate_3point_reel_script(state, used_records)
        record_used_text(script["hook"], state)
        full_caption = (
            f"{script['hook']} 🎧\n\n"
            f"{script['caption']}\n\n"
            f"👉 {script['cta']}\n\n"
            f"✍️ দৃষ্টিকোণ\n\n"
            f"{script['hashtags']}"
        )
        vid_out = await build_voiced_3point_reel(script, theme_obj, font_obj, state)
        post_video_to_facebook(vid_out, full_caption)
        next_type = "photo"
    else:
        content = generate_discussion_photocard_content(state, used_records)
        record_used_text(content["question"], state)
        full_caption = (
            f"{content['question']} 🤔\n\n"
            f"{content['caption']}\n\n"
            f"👇 আপনার মতামত কমেন্টে লিখে জানান।\n\n"
            f"✍️ দৃষ্টিকোণ\n\n"
            f"{content['hashtags']}"
        )
        thumb_path = download_relevant_image(content["img_keyword"], state, "thumb.jpg")
        img_out = await render_discussion_photocard(content, theme_obj, font_obj, thumb_path)
        post_photo_to_facebook(img_out, full_caption)
        next_type = "video"

    state.update({
        "post_type": next_type,
        "theme_index": theme_idx
    })
    save_state(state)

if __name__ == "__main__":
    asyncio.run(main())
