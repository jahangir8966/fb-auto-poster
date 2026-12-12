import os
import re
import glob
import json
import time
import wave
import base64
import random
import hashlib
import asyncio
import datetime
import requests
import subprocess
import edge_tts
from urllib.parse import quote
from playwright.async_api import async_playwright

# ==========================================
# ১. কনফিগারেশন (GitHub Secrets থেকে নিরাপদে নেবে)
# ==========================================
FB_PAGE_ID = (os.getenv("FB_PAGE_ID") or "").strip()
FB_ACCESS_TOKEN = (os.getenv("FB_ACCESS_TOKEN") or "").strip()
GEMINI_API_KEY = (os.getenv("GEMINI_API_KEY") or "").strip()

RAW_GROUP_IDS = (os.getenv("FB_GROUP_IDS") or "").strip()
FB_GROUP_IDS = [gid.strip() for gid in RAW_GROUP_IDS.split(",") if gid.strip()]

if not FB_PAGE_ID or not FB_ACCESS_TOKEN:
    raise RuntimeError("FB_PAGE_ID or FB_ACCESS_TOKEN is missing in GitHub Secrets!")

HISTORY_FILE = "posted_history.txt"
STATE_FILE = "state_tracker.json"
MUSIC_DIR = "music"
VIDEO_DIR = "videos"

# দৈনিক ৫ পোস্টের রোটেশন: ৩টি রিলস + ২টি ফটোকার্ড
POST_ROTATION = ["video", "photo", "video", "photo", "video"]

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
# ২. ফন্ট, ৮টি কালার থিম ও স্টুডিও ভয়েস
# ==========================================
BENGALI_FONTS = [
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 56, "v_size": 58},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 54, "v_size": 56},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 56, "v_size": 58},
    {"name": "Mina", "css": "'Mina', sans-serif", "q_size": 54, "v_size": 56}
]

VIBRANT_THEMES = [
    {"name": "Gold & Midnight", "primary": "#ffea00", "secondary": "#ffffff", "accent": "#00f5d4", "badge_bg": "#ffea00", "badge_txt": "#111827", "card_bg": "#0f172a", "bar_col": "yellow"},
    {"name": "Amber & Deep Ocean", "primary": "#fbbf24", "secondary": "#ffffff", "accent": "#38bdf8", "badge_bg": "#fbbf24", "badge_txt": "#082f49", "card_bg": "#082f49", "bar_col": "gold"},
    {"name": "Mint & Emerald", "primary": "#34d399", "secondary": "#ffffff", "accent": "#fde047", "badge_bg": "#34d399", "badge_txt": "#022c22", "card_bg": "#064e3b", "bar_col": "cyan"},
    {"name": "Rose & Charcoal", "primary": "#fb7185", "secondary": "#ffffff", "accent": "#fcd34d", "badge_bg": "#fb7185", "badge_txt": "#1f2937", "card_bg": "#1f1218", "bar_col": "pink"},
    {"name": "Sky & Indigo", "primary": "#38bdf8", "secondary": "#ffffff", "accent": "#facc15", "badge_bg": "#38bdf8", "badge_txt": "#1e1b4b", "card_bg": "#1e1b4b", "bar_col": "cyan"},
    {"name": "Sunset & Espresso", "primary": "#fb923c", "secondary": "#ffffff", "accent": "#fef08a", "badge_bg": "#fb923c", "badge_txt": "#27140c", "card_bg": "#27140c", "bar_col": "orange"},
    {"name": "Lavender & Plum", "primary": "#c084fc", "secondary": "#ffffff", "accent": "#34d399", "badge_bg": "#c084fc", "badge_txt": "#1e1035", "card_bg": "#1e1035", "bar_col": "violet"},
    {"name": "Cream & Forest", "primary": "#fef08a", "secondary": "#ffffff", "accent": "#4ade80", "badge_bg": "#fef08a", "badge_txt": "#14261c", "card_bg": "#14261c", "bar_col": "yellow"}
]

GEMINI_STUDIO_VOICES = [
    ("Charon", "deep, calm, emotionally resonant male storyteller"),
    ("Orus", "warm, serious, thoughtful male narrator"),
    ("Aoede", "gentle, soulful, expressive female storyteller"),
    ("Kore", "clear, warm, heartfelt female narrator")
]

# ==========================================
# ৩. ৫টি আলাদা ফরম্যাটের ভাইরাল রিলস টপিক (কোনো ৩-পয়েন্ট নয়)
# ==========================================
REEL_DIVERSE_TOPICS = [
    # ফরম্যাট ১: ছোট গল্প (Micro-Story)
    ("micro_story", "ছোট গল্প", "একজন বৃদ্ধ বাবার পুরনো ঘড়ি আর তার ছেলের উপলব্ধি নিয়ে ৩০ সেকেন্ডের হৃদয়ছোঁয়া গল্প"),
    ("psychology_fact", "মানব মনস্তত্ত্ব", "মানুষ যখন ভেতরে ভেতরে খুব ভেঙে পড়ে, তখন কেন হঠাৎ একদম চুপ হয়ে যায়"),
    ("islamic_history", "ইসলামিক ঘটনা", "হযরত উমর (রা.)-এর রাতের অন্ধকারে প্রজাদের খোঁজ নেওয়ার একটি শিক্ষণীয় বাস্তব ঘটনা"),
    ("myth_vs_reality", "ভুল ধারণা বনাম সত্য", "সবাই বলে সময় সব ক্ষত সারিয়ে দেয়, কিন্তু আসল সত্যটা আসলে কী"),
    ("deep_monologue", "জীবনবোধ", "বয়স বাড়ার সাথে সাথে কেন আমাদের পছন্দের মানুষের তালিকা ছোট হয়ে আসে"),

    ("micro_story", "ছোট গল্প", "বৃষ্টির দিনে একজন রিকশাচালকের সততা আর এক যাত্রীর বদলে যাওয়া দৃষ্টিভঙ্গি"),
    ("psychology_fact", "মানব মনস্তত্ত্ব", "অতিরিক্ত চিন্তা বা ওভারথিংকিং কীভাবে নীরবে মানুষের আত্মবিশ্বাস শেষ করে দেয়"),
    ("islamic_history", "ইসলামিক ঘটনা", "ইমাম গাজ্জালি (রহ.)-এর জীবনের একটি ছোট ঘটনা যা আমাদের ধৈর্য ও বিনয় শেখায়"),
    ("myth_vs_reality", "ভুল ধারণা বনাম সত্য", "অনেকে মনে করে চুপ থাকা মানেই দুর্বলতা, কিন্তু বাস্তবে নীরবতার শক্তি কতটা বড়"),
    ("deep_monologue", "জীবনবোধ", "প্রবাসের মাটিতে ঈদের দিন একা বসে থাকা একজন মানুষের মনের অব্যক্ত কথা"),

    ("micro_story", "ছোট গল্প", "একজন মায়ের খালি প্লেট আর সন্তানের জন্য লুকিয়ে রাখা শেষ টুকরো খাবারের গল্প"),
    ("psychology_fact", "মানব মনস্তত্ত্ব", "যে মানুষগুলো অন্যদের সবচেয়ে বেশি হাসায়, তারা কেন রাতে একা থাকলে সবচেয়ে বেশি কষ্ট পায়"),
    ("islamic_history", "ইসলামিক ঘটনা", "সাহাবিদের সময়কার এক অদ্ভুত দানশীলতার ঘটনা যা আজও মানুষকে অবাক করে"),
    ("myth_vs_reality", "ভুল ধারণা বনাম সত্য", "টাকা থাকলেই কি মানুষ সুখী হয়, নাকি মানসিক প্রশান্তির সূত্রটা অন্য কোথাও"),
    ("deep_monologue", "জীবনবোধ", "যখন নিজের সবচেয়ে কাছের মানুষটিও আপনাকে ভুল বোঝে, তখনকার নীরব অনুভূতি"),

    ("micro_story", "ছোট গল্প", "একজন স্কুল শিক্ষকের একটি সাধারণ কথা কীভাবে এক ব্যর্থ ছাত্রের জীবন বদলে দিয়েছিল"),
    ("psychology_fact", "মানব মনস্তত্ত্ব", "কেন আমরা আমাদের সবচেয়ে প্রিয় মানুষগুলোর সাথেই সবচেয়ে বেশি অভিমান করি"),
    ("islamic_history", "ইসলামিক ঘটনা", "বিপদের সময় আল্লাহর ওপর ভরসা বা তাওয়াক্কুলের একটি অনুপ্রেরণাদায়ক ঐতিহাসিক ঘটনা"),
    ("myth_vs_reality", "ভুল ধারণা বনাম সত্য", "সবাইকে খুশি রাখা কি ভালো মানুষের লক্ষণ, নাকি নিজের সাথে সবচেয়ে বড় অবিচার"),
    ("deep_monologue", "জীবনবোধ", "মধ্যবিত্ত ঘরের বড় ছেলের পকেটের হিসাব আর মুখের হাসির পেছনের অজানা গল্প")
]

PHOTO_REFLECTION_TOPICS = [
    ("পারিবারিক ভাবনা", "সংসারে শান্তি ধরে রাখার জন্য অর্থের চেয়েও একে অপরের প্রতি সম্মান কেন বেশি জরুরি?"),
    ("জীবনের উপলব্ধি", "একজন মানুষের আসল চরিত্র বিপদের দিনে নাকি ক্ষমতা পেলে বেশি স্পষ্ট হয়ে ওঠে?"),
    ("মধ্যবিত্তের গল্প", "মধ্যবিত্ত পরিবারের সবচেয়ে বড় চাপ কোনটি, সমাজের কথা নাকি ভবিষ্যতের দুশ্চিন্তা?"),
    ("সম্পর্কের বাস্তবতা", "বিশ্বাস একবার ভেঙে গেলে সেই সম্পর্ক কি আর আগের মতো স্বাভাবিক হয়?"),
    ("সময় ও স্মৃতি", "বড় হয়ে যাওয়ার পর শৈশবের কোন স্মৃতিটি আজও সবচেয়ে বেশি নাড়া দেয়?"),
    ("মানসিক শান্তি", "কেউ অকারণে অপমান করলে চুপ করে সরে আসা কি দুর্বলতা নাকি পরিণত বুদ্ধিমত্তা?"),
    ("প্রবাস ও পরিবার", "দেশের বাইরে বেশি উপার্জন নাকি পরিবারের পাশে থেকে অল্প আয়ে থাকা, কোনটি বেশি প্রশান্তির?"),
    ("ইসলামিক ভাবনা", "মন খুব অস্থির হয়ে পড়লে কোন আমলটি হৃদয়ে সবচেয়ে দ্রুত প্রশান্তি এনে দেয়?"),
    ("বন্ধুত্বের গল্প", "বয়স বাড়ার সাথে সাথে বন্ধুর সংখ্যা কমে যাওয়া কি ক্ষতির নাকি মানসিক শান্তির?"),
    ("মা-বাবার ত্যাগ", "নিজের সন্তানের জন্য একজন বাবার সবচেয়ে বড় ত্যাগ কোনটি বলে আপনার মনে হয়?"),
    ("কর্মজীবন", "পছন্দের কাজ করে কম আয় করা ভালো নাকি অপছন্দের কাজে বেশি বেতন পাওয়া?"),
    ("সমাজ ও মানুষ", "মানুষের পোশাক বা পদবি দেখে বিচার করার অভ্যাস সমাজ থেকে কবে বদলাবে?"),
    ("পারিবারিক বন্ধন", "যৌথ পরিবারে বড় হওয়ার সবচেয়ে সুন্দর দিকটি কী?"),
    ("জীবনের শিক্ষা", "জীবনের কোন কঠিন অভিজ্ঞতাটি আপনাকে সবচেয়ে বেশি বদলে দিয়েছে?"),
    ("আত্মসম্মান", "যেখানে আপনার গুরুত্ব নেই, সেখান থেকে নীরবে সরে আসাই কি সবচেয়ে ভালো সিদ্ধান্ত?"),
    ("ইসলামিক জীবনবোধ", "অল্পতেই সন্তুষ্ট থাকার গুণটি অর্জন করতে পারলে জীবন কতটা সহজ হয়ে যেত?")
]

CATEGORY_HASHTAGS = {
    "ছোট গল্প": ["#ছোট_গল্প", "#অনুপ্রেরণা", "#বাস্তব_গল্প", "#বাংলা_গল্প", "#দৃষ্টিকোণ"],
    "মানব মনস্তত্ত্ব": ["#মানব_মনস্তত্ত্ব", "#সাইকোলজি", "#অজানা_তথ্য", "#জীবনবোধ", "#দৃষ্টিকোণ"],
    "ইসলামিক ঘটনা": ["#ইসলামিক_ঘটনা", "#ইসলামিক_গল্প", "#শিক্ষণীয়", "#তাওয়াক্কুল", "#দৃষ্টিকোণ"],
    "ভুল ধারণা বনাম সত্য": ["#বাস্তবতা", "#জীবনের_সত্য", "#দৃষ্টিভঙ্গি", "#উপলব্ধি", "#দৃষ্টিকোণ"],
    "জীবনবোধ": ["#জীবনবোধ", "#অনুভূতি", "#মানসিক_শান্তি", "#বাস্তব_জীবন", "#দৃষ্টিকোণ"],
    "পারিবারিক ভাবনা": ["#পরিবার", "#সংসারের_বাস্তবতা", "#আপনজন", "#ভাবনা", "#দৃষ্টিকোণ"],
    "মধ্যবিত্তের গল্প": ["#মধ্যবিত্ত", "#জীবনের_গল্প", "#বাস্তবতা", "#অনুভূতি", "#দৃষ্টিকোণ"]
}

# ==========================================
# ৪. স্টেট, মিডিয়া রোটেশন ও হিস্টোরি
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
        "rotation_index": 0,
        "theme_index": 0,
        "layout_index": 0,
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
    return os.path.abspath(chosen)

def fetch_live_fb_history():
    texts = []
    endpoints = [
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/posts?fields=message&limit=50&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos?fields=description&limit=50&access_token={FB_ACCESS_TOKEN}"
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
    state["used_hashes"] = used_list[-500:]

def build_hashtags(cat_name):
    tags = CATEGORY_HASHTAGS.get(cat_name, ["#জীবনবোধ", "#বাস্তব_কথা", "#অনুপ্রেরণা", "#দৃষ্টিকোণ"])
    return " ".join(tags)

# ==========================================
# ৫. Gemini AI (৫টি ভিন্ন ফরম্যাট + দৃশ্য অনুযায়ী AI ছবির প্রম্পট)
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
                print(f"Gemini script received via {model_name}")
                return json.loads(raw)
        except Exception as e:
            print(f"Gemini attempt {attempt+1} failed:", e)
        time.sleep(2)
    return None

def generate_diverse_reel_script(state, used_records):
    idx = state.get("reel_topic_index", 0) % len(REEL_DIVERSE_TOPICS)
    fmt_type, cat_name, topic_idea = REEL_DIVERSE_TOPICS[idx]
    state["reel_topic_index"] = (idx + 1) % len(REEL_DIVERSE_TOPICS)

    recent_list = "\n".join([f"- {rec.split('|||')[-1][:75]}" for rec in used_records[-30:]]) or "কোনোটিই নয়"

    format_instructions = {
        "micro_story": "এটি একটি ৩০ সেকেন্ডের হৃদয়ছোঁয়া ছোট গল্প। কোনো নম্বর বা লিস্ট থাকবে না। ৩টি দৃশ্যে গল্পটি এগিয়ে যাবে এবং শেষে একটি গভীর উপলব্ধি থাকবে।",
        "psychology_fact": "এটি একটি চমকপ্রদ মানব মনস্তত্ত্ব বা অজানা ফ্যাক্ট। ৩টি দৃশ্যে সহজ ও আগ্রহ জাগানো ভাষায় এর আসল কারণ ব্যাখ্যা করবেন।",
        "islamic_history": "এটি একটি শিক্ষণীয় ইসলামিক বা ঐতিহাসিক ছোট ঘটনা। অত্যন্ত শ্রদ্ধার সাথে ও আবেগ দিয়ে ৩টি দৃশ্যে ঘটনাটি বর্ণনা করবেন।",
        "myth_vs_reality": "এটি প্রচলিত ভুল ধারণা বনাম আসল সত্য। প্রথম দৃশ্যে মানুষের ভুল ধারণা, দ্বিতীয় দৃশ্যে আসল সত্য এবং তৃতীয় দৃশ্যে এর বাস্তব শিক্ষা তুলে ধরবেন।",
        "deep_monologue": "এটি কোনো লিস্ট নয়, বরং জীবনের গভীর অনুভূতি নিয়ে ৩টি দৃশ্যে সাজানো একটি আবেগী ও কাব্যিক কথোপকথন।"
    }

    prompt = f"""আপনি বাংলাদেশের জনপ্রিয় ফেসবুক পেজ 'দৃষ্টিকোণ'-এর একজন অত্যন্ত দক্ষ বাংলা গল্পকথক ও কন্টেন্ট ক্রিয়েটর।
ফরম্যাট: {cat_name} ({format_instructions[fmt_type]})
বিষয়: {topic_idea}

একটি ২৫ থেকে ৩৫ সেকেন্ডের ভাইরাল রিলসের জন্য নিচের নিয়মে স্ক্রিপ্ট ও প্রতিটি দৃশ্যের জন্য ইংরেজি ইমেজ প্রম্পট লিখুন:
১. hook: প্রথম ৩ সেকেন্ডে দর্শকের কৌতূহল জাগানোর মতো শক্তিশালী শিরোনাম (৭-১২ শব্দ)।
২. hook_visual: হুক অংশের ব্যাকগ্রাউন্ডের জন্য সিনেম্যাটিক, মুডি ইংরেজি ইমেজ প্রম্পট (কোনো টেক্সট থাকবে না)।
৩. scenes: ঠিক ৩টি দৃশ্যের লিস্ট। প্রতিটি দৃশ্যে থাকবে:
   - text: ১১ থেকে ১৬ শব্দের মধ্যে সাবলীল, আবেগী ও স্বাভাবিক বাংলা বাক্য (কোনো ১, ২, ৩ নম্বর বা 'প্রথমত' লিখবেন না)।
   - visual: ওই বাক্যের ভাবের সাথে মিলে যাওয়া একটি সুন্দর, সিনেম্যাটিক ইংরেজি ইমেজ প্রম্পট (যেমন: "elderly Bangladeshi father holding an old wristwatch in warm evening light, cinematic photography, no text")।
৪. closing: শেষের জন্য ১ বাক্যের গভীর উপলব্ধি বা স্বাভাবিক খোলামেলা প্রশ্ন।
5. closing_visual: শেষ দৃশ্যের জন্য শান্ত ও সিনেম্যাটিক ইংরেজি ইমেজ প্রম্পট।
৬. caption: ফেসবুকে দেওয়ার জন্য ২ লাইনের রুচিশীল ক্যাপশন।
৭. কঠোর নিয়ম: কোথাও "কমেন্ট করুন", "শেয়ার করুন", "ফলো করুন" বা "এটা কি শুধুই... নাকি...?" ধরনের বাক্য ব্যবহার করবেন না। কোনো এম-ড্যাশ (—) ব্যবহার করবেন না।
৮. সম্প্রতি ব্যবহৃত শিরোনামগুলো এড়িয়ে চলুন:
{recent_list}

শুধুমাত্র এই JSON ফরম্যাটে উত্তর দিন:
{{
  "hook": "...",
  "hook_visual": "...",
  "scenes": [
    {{"text": "...", "visual": "..."}},
    {{"text": "...", "visual": "..."}},
    {{"text": "...", "visual": "..."}}
  ],
  "closing": "...",
  "closing_visual": "...",
  "caption": "..."
}}"""

    obj = call_gemini_json(prompt)
    if obj and isinstance(obj.get("scenes"), list) and len(obj["scenes"]) >= 3:
        return {
            "category": cat_name,
            "hook": obj["hook"].strip(),
            "hook_visual": obj.get("hook_visual", "cinematic moody twilight sky over quiet city, dark aesthetic").strip(),
            "scenes": [
                {
                    "text": s["text"].strip(),
                    "visual": s.get("visual", "moody cinematic photography, dramatic lighting, no text").strip()
                } for s in obj["scenes"][:3]
            ],
            "closing": obj.get("closing", "জীবনের এই ছোট উপলব্ধিগুলোই আমাদের ভেতর থেকে বদলে দেয়।").strip(),
            "closing_visual": obj.get("closing_visual", "peaceful sunrise over calm river, cinematic photography").strip(),
            "caption": obj.get("caption", obj["hook"]).strip(),
            "hashtags": build_hashtags(cat_name)
        }

    return {
        "category": cat_name,
        "hook": "মানুষ যখন ভেতরে ভেতরে ভেঙে পড়ে, তখন কেন হঠাৎ চুপ হয়ে যায়?",
        "hook_visual": "lonely person looking out rainy window at night, cinematic moody lighting, no text",
        "scenes": [
            {"text": "মনোবিজ্ঞান বলে, অতিরিক্ত মানসিক চাপ মানুষের কথা বলার আগ্রহ কেড়ে নেয়।", "visual": "quiet empty street at dusk with soft street lights, moody cinematic"},
            {"text": "তখন মানুষ বোঝে, হাজার কথা বললেও সবাই তার অনুভূতি বুঝতে পারবে না।", "visual": "silhouette of a person standing by calm dark ocean, emotional photography"},
            {"text": "তাই নিজেকে অযথা কষ্ট থেকে বাঁচাতেই সে নীরবতাকে নিজের ঢাল বানিয়ে নেয়।", "visual": "warm cup of tea beside a window with raindrops, peaceful dark aesthetic"}
        ],
        "closing": "নীরবতা মানেই দুর্বলতা নয়, কখনো কখনো এটাই মানুষের সবচেয়ে বড় আত্মরক্ষা।",
        "closing_visual": "golden sunrise breaking through dark clouds, hopeful cinematic photography",
        "caption": "সব নীরবতার পেছনেই না বলা কোনো গভীর গল্প লুকিয়ে থাকে।",
        "hashtags": build_hashtags(cat_name)
    }

def generate_discussion_photocard_content(state, used_records):
    idx = state.get("photo_topic_index", 0) % len(PHOTO_REFLECTION_TOPICS)
    cat_name, topic_idea = PHOTO_REFLECTION_TOPICS[idx]
    state["photo_topic_index"] = (idx + 1) % len(PHOTO_REFLECTION_TOPICS)

    prompt = f"""আপনি বাংলাদেশের ফেসবুক পেজ 'দৃষ্টিকোণ'-এর একজন রুচিশীল লেখক।
ক্যাটাগরি: {cat_name}
মূল ভাবনা: {topic_idea}

একটি গভীর ভাবনা জাগানো ফটোকার্ডের জন্য নিচের নিয়মে লেখা তৈরি করুন:
১. question: ১৫ থেকে ২২ শব্দের মধ্যে একটি স্পষ্ট ও হৃদয়ছোঁয়া বাংলা প্রশ্ন বা উপলব্ধি। ("এটা কি শুধুই... নাকি...?" কাঠামো এড়িয়ে চলুন)।
২. subtext: প্রশ্নটির নিচে দেওয়ার জন্য ৬-১০ শব্দের একটি শান্ত ও অর্থবহ লাইন।
৩. caption: ফেসবুকে দেওয়ার জন্য ২ লাইনের রুচিশীল ক্যাপশন।
৪. কঠোর নিষেধাজ্ঞা: কোথাও "কমেন্ট করুন", "শেয়ার করুন" বা "ফলো করুন" লিখবেন না। কোনো এম-ড্যাশ (—) দেবেন না।
৫. img_keyword: ব্যাকগ্রাউন্ড ছবির জন্য ৩-৫ শব্দের ইংরেজি কিওয়ার্ড।

শুধুমাত্র এই JSON ফরম্যাটে উত্তর দিন:
{{"question": "...", "subtext": "...", "caption": "...", "img_keyword": "..."}}"""

    obj = call_gemini_json(prompt)
    if obj and obj.get("question"):
        return {
            "category": cat_name,
            "question": obj["question"].strip(),
            "subtext": obj.get("subtext", "সময়ের সাথে মানুষের দৃষ্টিভঙ্গিও বদলে যায়।").strip(),
            "caption": obj.get("caption", obj["question"]).strip(),
            "img_keyword": obj.get("img_keyword", "moody sunset evening photography").strip(),
            "hashtags": build_hashtags(cat_name)
        }

    return {
        "category": cat_name,
        "question": topic_idea,
        "subtext": "সময়ের সাথে মানুষের দৃষ্টিভঙ্গিও বদলে যায়।",
        "caption": topic_idea,
        "img_keyword": "moody evening sky",
        "hashtags": build_hashtags(cat_name)
    }

# ==========================================
# ৬. গুগল স্টুডিও-গ্রেড ন্যাচারাল ভয়েসওভার (Gemini TTS + Fallback)
# ==========================================
def get_media_duration(filepath):
    cmd = [
        "ffprobe", "-v", "error", "-show_entries", "format=duration",
        "-of", "default=noprint_wrappers=1:nokey=1", filepath
    ]
    out = subprocess.check_output(cmd, text=True).strip()
    return float(out)

def synthesize_gemini_tts(text, voice_name, voice_persona, output_wav):
    if not GEMINI_API_KEY:
        return False

    style_prompt = (
        f"Speak the following Bengali text aloud as a {voice_persona}. "
        "Use natural Bangladeshi Bengali pronunciation, deep emotion, calm gravity, "
        "gentle pauses at commas, and expressive pitch variation. Do not sound robotic. "
        "Speak ONLY the Bengali text below:\n\n"
        f"{text}"
    )

    tts_models = ["gemini-3.8-flash-tts", "gemini-3.8-flash-lite-tts", "gemini-2.5-flash-preview-tts"]
    for model_name in tts_models:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": style_prompt}]}],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {"voiceName": voice_name}
                    }
                }
            }
        }
        try:
            r = requests.post(url, json=payload, timeout=45)
            if r.status_code == 200:
                parts = r.json().get("candidates", [{}])[0].get("content", {}).get("parts", [])
                for part in parts:
                    inline = part.get("inlineData") or part.get("inline_data")
                    if inline and inline.get("data"):
                        audio_bytes = base64.b64decode(inline["data"])
                        if len(audio_bytes) < 1000:
                            continue
                        if audio_bytes[:4] == b"RIFF":
                            with open(output_wav, "wb") as f:
                                f.write(audio_bytes)
                        else:
                            with wave.open(output_wav, "wb") as wf:
                                wf.setnchannels(1)
                                wf.setsampwidth(2)
                                wf.setframerate(24000)
                                wf.writeframes(audio_bytes)
                        print(f"Synthesized studio voice ({voice_name}) via {model_name}")
                        return True
        except Exception as e:
            print(f"Gemini TTS exception ({model_name}):", e)
        time.sleep(1.5)
    return False

async def synthesize_fallback_edge_tts(text, is_female, output_wav):
    voice = "bn-BD-NabanitaNeural" if is_female else "bn-BD-PradeepNeural"
    tmp_mp3 = output_wav.replace(".wav", ".mp3")
    communicate = edge_tts.Communicate(text, voice, rate="-7%", pitch="-3Hz")
    await communicate.save(tmp_mp3)
    subprocess.run(
        ["ffmpeg", "-y", "-i", tmp_mp3, "-ar", "24000", "-ac", "1", output_wav],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )

async def build_voiceover_segments(script, state):
    v_idx = state.get("voice_index", 0) % len(GEMINI_STUDIO_VOICES)
    voice_name, voice_persona = GEMINI_STUDIO_VOICES[v_idx]
    state["voice_index"] = (v_idx + 1) % len(GEMINI_STUDIO_VOICES)
    is_female = voice_name in ("Aoede", "Kore")
    print(f"Selected Studio Voice: {voice_name}")

    spoken_segments = [
        script["hook"],
        script["scenes"][0]["text"],
        script["scenes"][1]["text"],
        script["scenes"][2]["text"],
        script["closing"]
    ]

    seg_files = []
    durations = []

    for i, text in enumerate(spoken_segments):
        wav_path = f"vo_seg_{i}.wav"
        ok = synthesize_gemini_tts(text, voice_name, voice_persona, wav_path)
        if not ok:
            await synthesize_fallback_edge_tts(text, is_female, wav_path)

        padded_wav = f"vo_pad_{i}.wav"
        subprocess.run(
            ["ffmpeg", "-y", "-i", wav_path, "-af", "apad=pad_dur=0.35", "-ar", "24000", "-ac", "1", padded_wav],
            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
        )
        dur = get_media_duration(padded_wav)
        durations.append(dur)
        seg_files.append(padded_wav)

    with open("vo_list.txt", "w", encoding="utf-8") as f:
        for sf in seg_files:
            f.write(f"file '{os.path.abspath(sf)}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "vo_list.txt", "-c:a", "aac", "-b:a", "128k", "full_voice.m4a"],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return "full_voice.m4a", durations, sum(durations)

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
# ৭. ডায়নামিক সিন-বাই-সিন AI ব্যাকগ্রাউন্ড ভিডিও (Ken Burns Motion)
# ==========================================
def download_ai_scene_image(prompt_text, output_path, width=720, height=1280):
    seed = random.randint(1000, 999999)
    safe_prompt = quote(f"{prompt_text}, vertical 9:16, cinematic lighting, ultra realistic, dark atmospheric aesthetic, no text, no watermark")
    urls = [
        f"https://image.pollinations.ai/prompt/{safe_prompt}?width={width}&height={height}&seed={seed}&nologo=true",
        f"https://picsum.photos/seed/{seed}/{width}/{height}"
    ]
    for u in urls:
        try:
            r = requests.get(u, timeout=25)
            if r.status_code == 200 and len(r.content) > 4096:
                with open(output_path, "wb") as f:
                    f.write(r.content)
                return os.path.abspath(output_path)
        except Exception:
            pass
    return None

def build_dynamic_bg_video(visual_prompts, durations, state, output_bg="bg_dynamic.mp4"):
    scene_clips = []
    for i, (v_prompt, dur) in enumerate(zip(visual_prompts, durations)):
        img_path = f"scene_img_{i}.jpg"
        clip_path = f"scene_clip_{i}.mp4"
        dl = download_ai_scene_image(v_prompt, img_path)

        if dl and os.path.exists(dl):
            frames = int(dur * 25) + 5
            # হালকা জুম-ইন ও জুম-আউট মোশন যাতে স্থির ছবির বদলে জীবন্ত ভিডিও লাগে
            if i % 2 == 0:
                zp = f"zoompan=z='min(zoom+0.0012,1.16)':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=25"
            else:
                zp = f"zoompan=z='if(lte(zoom,1.0),1.15,max(1.001,zoom-0.0012))':d={frames}:x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':s=1080x1920:fps=25"

            cmd = [
                "ffmpeg", "-y", "-loop", "1", "-i", dl,
                "-vf", f"scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,{zp},eq=brightness=-0.20:contrast=1.12,setsar=1",
                "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", clip_path
            ]
            subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            scene_clips.append(os.path.abspath(clip_path))
        else:
            fallback_vid = pick_next_local_media(VIDEO_DIR, ["mp4", "mov", "webm", "mkv"], state, "video_index")
            if fallback_vid:
                cmd = [
                    "ffmpeg", "-y", "-stream_loop", "-1", "-i", fallback_vid,
                    "-vf", "scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,eq=brightness=-0.25:contrast=1.12,setsar=1,fps=25",
                    "-t", f"{dur:.2f}", "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p", clip_path
                ]
                subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                scene_clips.append(os.path.abspath(clip_path))

    with open("bg_clips.txt", "w", encoding="utf-8") as f:
        for sc in scene_clips:
            f.write(f"file '{sc}'\n")

    subprocess.run(
        ["ffmpeg", "-y", "-f", "concat", "-safe", "0", "-i", "bg_clips.txt", "-c", "copy", output_bg],
        check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
    )
    return output_bg

# ==========================================
# ৮. রিলস ওভারলে (স্পষ্ট থাম্বনেইল + শব্দে শব্দে টাইপিং)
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

FONT_IMPORT = "<link href='https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@600;700&family=Mina:wght@700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

async def render_typing_overlay_sequence(script, durations, theme, font_obj, layout_style):
    f_css = font_obj["css"]
    v_sz = font_obj["v_size"]

    if layout_style == 0:
        center_css = "text-align:center; padding:50px 42px; background:radial-gradient(circle, rgba(0,0,0,0.75) 0%, rgba(0,0,0,0.35) 75%, rgba(0,0,0,0) 100%); border-radius:36px;"
    elif layout_style == 1:
        center_css = f"text-align:center; padding:54px 46px; background:rgba(10,15,28,0.68); border:2px solid rgba(255,255,255,0.2); border-top:8px solid {theme['primary']}; border-radius:28px; box-shadow:0 20px 55px rgba(0,0,0,0.7);"
    else:
        center_css = f"text-align:left; padding:50px 48px; background:linear-gradient(90deg, rgba(0,0,0,0.80) 0%, rgba(0,0,0,0.38) 100%); border-left:10px solid {theme['primary']}; border-radius:20px;"

    base_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{
        width:1080px; height:1920px; background:transparent;
        font-family:{f_css}; color:#fff;
        display:flex; flex-direction:column; justify-content:space-between;
        padding:125px 72px 235px 72px;
      }}
      .top {{ display:flex; justify-content:space-between; align-items:center; }}
      .cat {{
        background:rgba(0,0,0,0.68); border:2px solid {theme['primary']}; color:{theme['primary']};
        padding:10px 28px; border-radius:40px; font-size:28px; font-weight:700;
      }}
      .center-wrap {{ {center_css} }}
      .typing-text {{
        font-size:{v_sz}px; font-weight:700; line-height:1.48;
        color:#ffffff; text-shadow:0 5px 22px rgba(0,0,0,0.98), 0 2px 6px rgba(0,0,0,0.98);
      }}
      .hook-text {{
        font-size:{v_sz+8}px; font-weight:700; line-height:1.38;
        color:{theme['primary']}; text-shadow:0 6px 24px rgba(0,0,0,0.98), 0 2px 8px rgba(0,0,0,0.98);
      }}
      .hook-bar {{
        width:140px; height:6px; background:{theme['accent']};
        margin:32px auto 0 auto; border-radius:4px;
      }}
      .active-word {{ color:{theme['primary']}; }}
      .cursor {{ color:{theme['accent']}; font-weight:700; margin-left:4px; }}
      .bot {{
        text-align:center; font-size:26px; font-weight:700; color:rgba(255,255,255,0.88);
        letter-spacing:1px; text-shadow:0 3px 12px rgba(0,0,0,0.98);
      }}
    </style></head><body>
      <div class="top">
        <div class="cat">✦ {script['category']}</div>
        {DRISHTYKON_EYE_SVG}
      </div>
      <div class="center-wrap">
        <div id="text-slot" class="typing-text"></div>
      </div>
      <div class="bot">দৃষ্টিকোণ</div>
    </body></html>"""

    with open("typing_stage.html", "w", encoding="utf-8") as f:
        f.write(base_html)

    segments_info = [
        ("hook", script["hook"], durations[0]),
        ("scene", script["scenes"][0]["text"], durations[1]),
        ("scene", script["scenes"][1]["text"], durations[2]),
        ("scene", script["scenes"][2]["text"], durations[3]),
        ("closing", script["closing"], durations[4])
    ]

    os.makedirs("ov_frames", exist_ok=True)
    concat_entries = []
    frame_counter = 0

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath('typing_stage.html')}", wait_until="networkidle")
        await page.wait_for_timeout(600)

        for seg_type, text, seg_dur in segments_info:
            words = text.split()
            if not words:
                continue

            txt_class = "hook-text" if seg_type == "hook" else "typing-text"

            # প্রথম ফ্রেমে পুরো শিরোনাম দেখাবে (আকর্ষণীয় থাম্বনেইলের জন্য)
            if seg_type == "hook":
                display_html = f'“{text}”<div class="hook-bar"></div>'
                await page.evaluate(
                    """([dHtml, tCls]) => {
                        const slot = document.getElementById('text-slot');
                        slot.className = tCls;
                        slot.innerHTML = dHtml;
                    }""",
                    [display_html, txt_class]
                )
                png_path = os.path.abspath(f"ov_frames/f_{frame_counter:04d}.png")
                await page.screenshot(path=png_path, omit_background=True)
                frame_counter += 1
                concat_entries.append((png_path, max(0.5, seg_dur)))
                continue

            typing_window = max(0.8, seg_dur - 0.50)
            hold_tail = max(0.35, seg_dur - typing_window)
            weights = [max(2, len(w)) for w in words]
            total_w = sum(weights)

            for wi in range(len(words)):
                is_last_word = (wi == len(words) - 1)
                prev_part = " ".join(words[:wi])
                curr_word = words[wi]
                display_html = f'{prev_part} <span class="active-word">{curr_word}</span>'.strip()
                if not is_last_word:
                    display_html += '<span class="cursor">|</span>'

                await page.evaluate(
                    """([dHtml, tCls]) => {
                        const slot = document.getElementById('text-slot');
                        slot.className = tCls;
                        slot.innerHTML = dHtml;
                    }""",
                    [display_html, txt_class]
                )

                png_path = os.path.abspath(f"ov_frames/f_{frame_counter:04d}.png")
                await page.screenshot(path=png_path, omit_background=True)
                frame_counter += 1

                w_dur = (weights[wi] / total_w) * typing_window
                if is_last_word:
                    w_dur += hold_tail
                concat_entries.append((png_path, max(0.08, w_dur)))

        await browser.close()

    with open("overlays.txt", "w", encoding="utf-8") as f:
        for path, dur in concat_entries:
            f.write(f"file '{path}'\n")
            f.write(f"duration {dur:.4f}\n")
        if concat_entries:
            f.write(f"file '{concat_entries[-1][0]}'\n")

    return "overlays.txt"

async def build_dynamic_viral_reel(script, theme, font_obj, layout_style, state, output_mp4="reel_video.mp4"):
    voice_file, durations, total_dur = await build_voiceover_segments(script, state)

    visual_prompts = [
        script["hook_visual"],
        script["scenes"][0]["visual"],
        script["scenes"][1]["visual"],
        script["scenes"][2]["visual"],
        script["closing_visual"]
    ]
    bg_video = build_dynamic_bg_video(visual_prompts, durations, state)
    overlays_txt = await render_typing_overlay_sequence(script, durations, theme, font_obj, layout_style)
    bgm_file = prepare_soft_bg_music(total_dur, state)

    video_filter = (
        f"[0:v]fps=25[bg];"
        f"[1:v]fps=25,format=rgba[ov];"
        f"[bg][ov]overlay=0:0:shortest=1[v_ov];"
        f"color=c={theme['bar_col']}:s=1080x12:d={total_dur:.2f}[bar];"
        f"[v_ov][bar]overlay=x='-W+(W*t/{total_dur:.2f})':y=1908:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-i", bg_video,
        "-f", "concat", "-safe", "0", "-i", overlays_txt,
        "-i", voice_file
    ]

    if bgm_file and os.path.exists(bgm_file):
        cmd.extend(["-i", bgm_file])
        full_filter = (
            video_filter + ";"
            "[2:a]volume=1.35[vo];[3:a]volume=0.14[bgm];"
            "[vo][bgm]amix=inputs=2:duration=first:dropout_transition=2[a_final]"
        )
        audio_map = "[a_final]"
    else:
        full_filter = video_filter
        audio_map = "2:a"

    cmd.extend([
        "-filter_complex", full_filter,
        "-map", "[v_final]", "-map", audio_map,
        "-t", f"{total_dur:.2f}",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", output_mp4
    ])

    subprocess.run(cmd, check=True)
    return output_mp4

# ==========================================
# ৯. ৩টি ভিন্ন ডিজাইনের ফটোকার্ড রেন্ডারার
# ==========================================
async def render_clean_photocard(content, theme, font_obj, layout_style, thumb_path, output_img="photocard.png"):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""
    bn_date = get_bengali_date()
    f_css = font_obj["css"]
    q_sz = font_obj["q_size"]

    if layout_style == 0:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['card_bg']}; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; }}
          .full-photo {{ position:absolute; inset:0; background:url('{thumb_url}') center/cover no-repeat; opacity:0.58; }}
          .grad-shadow {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0.62) 45%, rgba(0,0,0,0.95) 100%); }}
          .top-bar {{ position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; padding:45px 55px; }}
          .date-pill {{ font-size:25px; font-weight:700; color:{theme['badge_txt']}; background:{theme['badge_bg']}; padding:8px 24px; border-radius:30px; }}
          .bottom-content {{ position:absolute; left:65px; right:65px; bottom:70px; z-index:3; border-left:8px solid {theme['primary']}; padding-left:34px; }}
          .cat-pill {{ display:inline-block; color:{theme['accent']}; font-size:26px; font-weight:700; margin-bottom:18px; }}
          .main-q {{ font-size:{q_sz+4}px; font-weight:700; color:{theme['primary']}; line-height:1.38; text-shadow:0 4px 20px rgba(0,0,0,0.95); margin-bottom:22px; }}
          .sub-q {{ font-size:30px; font-weight:600; color:#e5e7eb; margin-bottom:28px; }}
          .brand {{ font-size:34px; font-weight:700; color:#ffffff; }}
        </style></head><body>
          <div class="full-photo"></div><div class="grad-shadow"></div>
          <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="bottom-content">
            <div class="cat-pill">✦ {content['category']}</div>
            <div class="main-q">“{content['question']}”</div>
            <div class="sub-q">{content['subtext']}</div>
            <div class="brand">- দৃষ্টিকোণ</div>
          </div>
        </body></html>"""
    elif layout_style == 1:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['card_bg']}; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; display:flex; flex-direction:column; justify-content:space-between; padding:45px 55px 60px 55px; }}
          .full-photo {{ position:absolute; inset:0; background:url('{thumb_url}') center/cover no-repeat; opacity:0.48; filter:blur(2px); }}
          .grad-shadow {{ position:absolute; inset:0; background:rgba(0,0,0,0.52); }}
          .top-bar {{ position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; }}
          .date-pill {{ font-size:24px; font-weight:700; color:#fff; border:2px solid rgba(255,255,255,0.45); padding:8px 24px; border-radius:30px; }}
          .glass-card {{ position:relative; z-index:3; text-align:center; background:rgba(15,23,42,0.72); border:2px solid rgba(255,255,255,0.22); border-top:8px solid {theme['primary']}; border-radius:32px; padding:60px 55px; box-shadow:0 24px 60px rgba(0,0,0,0.7); }}
          .cat-pill {{ display:inline-block; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:8px 28px; border-radius:30px; font-size:24px; font-weight:700; margin-bottom:28px; }}
          .main-q {{ font-size:{q_sz+2}px; font-weight:700; color:#ffffff; line-height:1.42; margin-bottom:24px; }}
          .sub-q {{ font-size:28px; font-weight:600; color:{theme['primary']}; }}
          .bot-brand {{ position:relative; z-index:3; text-align:center; font-size:30px; font-weight:700; color:rgba(255,255,255,0.9); }}
        </style></head><body>
          <div class="full-photo"></div><div class="grad-shadow"></div>
          <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="glass-card">
            <div class="cat-pill">{content['category']}</div>
            <div class="main-q">“{content['question']}”</div>
            <div class="sub-q">{content['subtext']}</div>
          </div>
          <div class="bot-brand">দৃষ্টিকোণ</div>
        </body></html>"""
    else:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['card_bg']}; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; }}
          .top-photo {{ width:1080px; height:470px; background:url('{thumb_url}') center/cover no-repeat; position:relative; }}
          .top-fade {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0.1) 50%, {theme['card_bg']} 100%); }}
          .top-bar {{ position:absolute; top:40px; left:55px; right:55px; z-index:3; display:flex; justify-content:space-between; align-items:center; }}
          .date-pill {{ font-size:24px; font-weight:700; color:{theme['badge_txt']}; background:{theme['badge_bg']}; padding:8px 24px; border-radius:30px; }}
          .text-zone {{ padding:25px 65px 60px 65px; height:610px; display:flex; flex-direction:column; justify-content:space-between; }}
          .cat-pill {{ display:inline-block; color:{theme['accent']}; font-size:26px; font-weight:700; margin-bottom:16px; }}
          .main-q {{ font-size:{q_sz+4}px; font-weight:700; color:{theme['primary']}; line-height:1.38; margin-bottom:20px; }}
          .sub-q {{ font-size:29px; font-weight:600; color:#e5e7eb; }}
          .footer {{ border-top:2px solid rgba(255,255,255,0.2); padding-top:20px; font-size:32px; font-weight:700; color:#ffffff; }}
        </style></head><body>
          <div class="top-photo"><div class="top-fade"></div></div>
          <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="text-zone">
            <div>
              <div class="cat-pill">✦ {content['category']}</div>
              <div class="main-q">“{content['question']}”</div>
              <div class="sub-q">{content['subtext']}</div>
            </div>
            <div class="footer">- দৃষ্টিকোণ</div>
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
# ১০. অফিসিয়াল Facebook Reels API পাবলিশার (Fallback সহ)
# ==========================================
def post_reel_to_facebook(video_path, description_text):
    """ফেসবুকের অফিসিয়াল ৩-ধাপের Reels API দিয়ে আপলোড করে যাতে রিলস ফিডে বেশি রিচ পায়"""
    time.sleep(random.randint(3, 6))
    file_size = os.path.getsize(video_path)

    try:
        # ধাপ ১: রিলস সেশন শুরু
        start_url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/video_reels"
        r1 = requests.post(start_url, data={"upload_phase": "start", "access_token": FB_ACCESS_TOKEN}, timeout=60)
        if r1.status_code == 200 and r1.json().get("video_id"):
            video_id = r1.json()["video_id"]
            upload_url = r1.json()["upload_url"]

            # ধাপ ২: ভিডিও ফাইল আপলোড
            headers = {
                "Authorization": f"OAuth {FB_ACCESS_TOKEN}",
                "offset": "0",
                "file_size": str(file_size)
            }
            with open(video_path, "rb") as vf:
                r2 = requests.post(upload_url, headers=headers, data=vf, timeout=300)

            if r2.status_code == 200:
                # ধাপ ৩: রিলস পাবলিশ করা
                r3 = requests.post(
                    start_url,
                    data={
                        "upload_phase": "finish",
                        "video_id": video_id,
                        "video_state": "PUBLISHED",
                        "description": description_text,
                        "access_token": FB_ACCESS_TOKEN
                    },
                    timeout=120
                )
                if r3.status_code == 200:
                    print(f"Published successfully via Official Facebook Reels API! ID: {video_id}")
                    return
                else:
                    print(f"Reels API finish error: {r3.status_code} - {r3.text}")
            else:
                print(f"Reels API upload error: {r2.status_code} - {r2.text}")
        else:
            print(f"Reels API start error: {r1.status_code} - {r1.text}")
    except Exception as e:
        print(f"Reels API exception: {e}")

    # ব্যাকআপ: কোনো কারণে Reels API কাজ না করলে সাধারণ /videos এন্ডপয়েন্ট ব্যবহার করবে
    print("Falling back to standard /videos endpoint...")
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
                    print("Published via fallback /videos endpoint.")
                    return
                else:
                    print(f"FB Video Error ({resp.status_code}): {resp.text}")
            except Exception as e:
                print(f"FB Video Exception: {e}")
            time.sleep(5)
    raise RuntimeError("Failed to publish reel/video to Facebook.")

def post_photo_to_facebook(image_path, caption_text):
    time.sleep(random.randint(3, 6))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    for _ in range(3):
        try:
            with open(image_path, "rb") as img_f:
                resp = requests.post(url, data={"caption": caption_text, "published": "true", "access_token": FB_ACCESS_TOKEN}, files={"source": img_f}, timeout=120)
            if resp.status_code == 200:
                print("Photo published successfully!")
                return
            else:
                print(f"FB Photo Error ({resp.status_code}): {resp.text}")
        except Exception as e:
            print(f"FB Photo Exception: {e}")
        time.sleep(5)
    raise RuntimeError("Failed to publish photo to Facebook.")

# ==========================================
# ১১. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    used_records = load_all_used_records(state)

    rot_idx = state.get("rotation_index", 0) % len(POST_ROTATION)
    post_type = POST_ROTATION[rot_idx]

    theme_idx = state.get("theme_index", 0) % len(VIBRANT_THEMES)
    layout_idx = state.get("layout_index", 0) % 3
    font_obj = random.choice(BENGALI_FONTS)
    theme_obj = VIBRANT_THEMES[theme_idx]

    print(f"Running slot {rot_idx + 1}/5 -> Type: {post_type} | Theme: {theme_obj['name']} | Layout: {layout_idx}")

    if post_type == "video":
        script = generate_diverse_reel_script(state, used_records)
        record_used_text(script["hook"], state)
        full_caption = (
            f"{script['hook']}\n\n"
            f"{script['caption']}\n\n"
            f"{script['closing']}\n\n"
            f"- দৃষ্টিকোণ\n\n"
            f"{script['hashtags']}"
        )
        vid_out = await build_dynamic_viral_reel(script, theme_obj, font_obj, layout_idx, state)
        post_reel_to_facebook(vid_out, full_caption)
    else:
        content = generate_discussion_photocard_content(state, used_records)
        record_used_text(content["question"], state)
        full_caption = (
            f"{content['question']}\n\n"
            f"{content['caption']}\n\n"
            f"- দৃষ্টিকোণ\n\n"
            f"{content['hashtags']}"
        )
        thumb_path = download_ai_scene_image(content["img_keyword"], "thumb.jpg", width=1080, height=1080)
        img_out = await render_clean_photocard(content, theme_obj, font_obj, layout_idx, thumb_path)
        post_photo_to_facebook(img_out, full_caption)

    state.update({
        "rotation_index": (rot_idx + 1) % len(POST_ROTATION),
        "theme_index": (theme_idx + 1) % len(VIBRANT_THEMES),
        "layout_index": (layout_idx + 1) % 3
    })
    save_state(state)

if __name__ == "__main__":
    asyncio.run(main())
