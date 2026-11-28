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
# ২. ফন্ট, ৮টি স্ট্যান্ডার্ড কালার থিম ও স্টুডিও ভয়েস
# ==========================================
BENGALI_FONTS = [
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 56, "v_size": 60},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 54, "v_size": 58},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 56, "v_size": 60},
    {"name": "Mina", "css": "'Mina', sans-serif", "q_size": 54, "v_size": 58}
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
# ৩. ৫০টি একদম নতুন টপিক (৩০টি রিলস + ২০টি ফটোকার্ড)
# ==========================================
REEL_3POINT_TOPICS = [
    ("মধ্যবিত্তের বাস্তবতা", "মধ্যবিত্ত ঘরের বড় ছেলেদের যে ৩টি নীরব কষ্ট কেউ কখনো বুঝতে পারে না"),
    ("পারিবারিক বন্ধন", "সংসারে শান্তি ধরে রাখার ৩টি সহজ নিয়ম যা অনেকেই মানতে ভুলে যায়"),
    ("মানব চরিত্র", "যে ৩টি লক্ষণ দেখলে বোঝা যায় কাছের মানুষটি আসলেই আপনার ভালো চায়"),
    ("জীবনের উপলব্ধি", "বয়স ২৫ পার হওয়ার পর জীবনের যে ৩টি কঠিন সত্য মানুষ বুঝতে শুরু করে"),
    ("প্রবাস জীবন", "প্রবাসী মানুষদের যে ৩টি ত্যাগ দেশে থাকা অনেকেই কখনো জানতে পারে না"),
    ("ইসলামিক জীবনবোধ", "মানসিক অশান্তি দূর করার ৩টি কার্যকরী ইসলামিক অভ্যাস"),
    ("পারিবারিক বন্ধন", "বিয়ের পর একজন মেয়ের জীবনের যে ৩টি পরিবর্তন কেউ মুখে বলে না"),
    ("মানব চরিত্র", "যে ৩টি ব্যক্তিগত কথা কখনোই কাউকে বিশ্বাস করে বলা উচিত নয়"),
    ("কর্মজীবন ও স্বপ্ন", "নিজের পায়ে দাঁড়াতে চাইলে যে ৩টি অভ্যাস আজই বদলানো জরুরি"),
    ("সময় ও পরিবর্তন", "স্কুল-কলেজ ছাড়ার পর বন্ধুত্বের যে ৩টি পরিবর্তন আমাদের নীরবে ভাবায়"),
    ("পারিবারিক বন্ধন", "বৃদ্ধ বয়সে মা-বাবার যে ৩টি ছোট চাহিদা সন্তানের বোঝা উচিত"),
    ("জীবনের উপলব্ধি", "জীবনে বারবার ঠকা থেকে বাঁচতে যে ৩টি শিক্ষা মনে রাখা দরকার"),
    ("মধ্যবিত্তের বাস্তবতা", "অভাবের দিনে মানুষের যে ৩টি আসল রূপ চোখের সামনে ভেসে ওঠে"),
    ("ইসলামিক জীবনবোধ", "রিজিকে বরকত বাড়ানোর ৩টি সহজ ও সুন্দর আমল"),
    ("জীবনের উপলব্ধি", "রাগের মাথায় কখনো যে ৩টি কাজ করা উচিত নয়"),
    ("মানসিক প্রশান্তি", "রাতে ঘুমানোর আগে যে ৩টি চিন্তা মন থেকে ঝেড়ে ফেলা উচিত"),
    ("সম্পর্কের যত্ন", "স্বামী-স্ত্রীর সম্পর্কে ভালোবাসা টিকিয়ে রাখার ৩টি ছোট অভ্যাস"),
    ("সমাজ ও বাস্তবতা", "মানুষের মন জয় করার চেয়েও যে ৩টি বিষয় জীবনে বেশি জরুরি"),
    ("আত্মসম্মান", "নিজের আত্মসম্মান ধরে রাখতে যে ৩টি জায়গায় চুপ থাকা বুদ্ধিমানের কাজ"),
    ("মা-বাবার ছায়া", "মা-বাবা বেঁচে থাকা অবস্থাতেই যে ৩টি কাজ করে রাখা উচিত"),
    ("কর্মজীবন ও স্বপ্ন", "চাকরি বা ব্যবসায় ব্যর্থতার দিনে যে ৩টি কথা নিজেকে মনে করিয়ে দেবেন"),
    ("ইসলামিক জীবনবোধ", "হৃদয় পরিষ্কার ও শান্ত রাখার ৩টি কুরআনিক নির্দেশনা"),
    ("মধ্যবিত্তের বাস্তবতা", "বাবার নীরব ভালোবাসার যে ৩টি দিক আমরা বড় হওয়ার পর বুঝতে পারি"),
    ("বন্ধুত্ব ও বিশ্বাস", "সত্যিকারের বন্ধু চেনার ৩টি সহজ পরীক্ষা"),
    ("সময় ও পরিবর্তন", "অতীতের ভুল ভুলে সামনে এগিয়ে যাওয়ার ৩টি বাস্তব উপায়"),
    ("মানব চরিত্র", "অহংকারী মানুষের যে ৩টি আচরণ তাকে সবার থেকে একা করে দেয়"),
    ("পারিবারিক বন্ধন", "ভাই-বোনের সম্পর্ক আজীবন সুন্দর রাখার ৩টি সহজ সূত্র"),
    ("জীবনের উপলব্ধি", "নিজেকে একা মনে হলে যে ৩টি কাজ মনকে হালকা করে দেয়"),
    ("প্রবাস জীবন", "বিদেশের মাটিতে একজন প্রবাসীর যে ৩টি স্বপ্ন বুকের ভেতর জমে থাকে"),
    ("মানসিক প্রশান্তি", "সবাইকে খুশি করার চেষ্টা বাদ দিলে জীবনের যে ৩টি সুন্দর পরিবর্তন আসে")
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
    ("ইসলামিক জীবনবোধ", "অল্পতেই সন্তুষ্ট থাকার গুণটি অর্জন করতে পারলে জীবন কতটা সহজ হয়ে যেত?"),
    ("মধ্যবিত্তের বাস্তবতা", "নিজের শখ বিসর্জন দিয়ে পরিবারের মুখে হাসি ফোটানোর আনন্দ কি অন্য কিছুর সাথে তুলনা হয়?"),
    ("সময় ও পরিবর্তন", "পুরনো দিনের চিঠি আর আজকের মেসেজের মধ্যে অনুভূতির পার্থক্য কতটুকু?"),
    ("মানব চরিত্র", "অন্যের সাফল্যে মন থেকে খুশি হতে পারা মানুষ আজকাল এত কম কেন?"),
    ("মানসিক প্রশান্তি", "সবাইকে জবাব না দিয়ে নিজের কাজে মন দেওয়া কি জীবনের সেরা উত্তর?")
]

CATEGORY_HASHTAGS = {
    "মধ্যবিত্তের বাস্তবতা": ["#মধ্যবিত্ত", "#মধ্যবিত্তের_গল্প", "#বাস্তব_জীবন", "#অনুভূতি", "#দৃষ্টিকোণ"],
    "মধ্যবিত্তের গল্প": ["#মধ্যবিত্ত", "#জীবনের_গল্প", "#বাস্তবতা", "#অনুভূতি", "#দৃষ্টিকোণ"],
    "পারিবারিক বন্ধন": ["#পরিবার", "#সুখী_সংসার", "#আপনজন", "#পারিবারিক_গল্প", "#দৃষ্টিকোণ"],
    "পারিবারিক ভাবনা": ["#পরিবার", "#সংসারের_বাস্তবতা", "#আপনজন", "#ভাবনা", "#দৃষ্টিকোণ"],
    "মানব চরিত্র": ["#মানব_চরিত্র", "#বাস্তবতা", "#জীবনের_শিক্ষা", "#আত্মসম্মান", "#দৃষ্টিকোণ"],
    "জীবনের উপলব্ধি": ["#জীবনের_উপলব্ধি", "#মানসিক_শান্তি", "#বাস্তব_সত্য", "#জীবনবোধ", "#দৃষ্টিকোণ"],
    "প্রবাস জীবন": ["#প্রবাসী", "#প্রবাস_জীবন", "#পরিশ্রম", "#পরিবার", "#দৃষ্টিকোণ"],
    "ইসলামিক জীবনবোধ": ["#ইসলামিক_জীবনবোধ", "#তাওয়াক্কুল", "#ধৈর্য", "#মানসিক_প্রশান্তি", "#দৃষ্টিকোণ"],
    "কর্মজীবন ও স্বপ্ন": ["#স্বপ্ন_ও_দায়িত্ব", "#সাফল্য", "#আত্মউন্নয়ন", "#পরিশ্রম", "#দৃষ্টিকোণ"],
    "সময় ও পরিবর্তন": ["#সময়ের_পরিবর্তন", "#স্মৃতি", "#বন্ধুত্ব", "#জীবনের_গল্প", "#দৃষ্টিকোণ"],
    "মানসিক প্রশান্তি": ["#মানসিক_প্রশান্তি", "#শান্তি", "#জীবনবোধ", "#অনুপ্রেরণা", "#দৃষ্টিকোণ"]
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
    state["used_hashes"] = used_list[-500:]

def build_hashtags(cat_name):
    tags = CATEGORY_HASHTAGS.get(cat_name, ["#জীবনের_উপলব্ধি", "#বাস্তব_কথা", "#অনুপ্রেরণা", "#দৃষ্টিকোণ"])
    return " ".join(tags)

def clean_point_prefix(text):
    return re.sub(r'^(প্রথমত|দ্বিতীয়ত|তৃতীয়ত|এক|দুই|তিন|[১২৩123])[\s,।:\-\.]*', '', text.strip()).strip()

# ==========================================
# ৫. Gemini AI (১০০% Bait-Free স্ক্রিপ্ট ও ফটোকার্ড)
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
            "generationConfig": {"temperature": 1.05, "responseMimeType": "application/json"}
        }
        try:
            r = requests.post(url, json=payload, timeout=30)
            if r.status_code == 200:
                raw = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw = re.sub(r'^```json\s*|\s*```$', '', raw).strip()
                print(f"Gemini script received via {model_name}")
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

    recent_list = "\n".join([f"- {rec.split('|||')[-1][:75]}" for rec in used_records[-40:]]) or "কোনোটিই নয়"

    prompt = f"""আপনি বাংলাদেশের জনপ্রিয় ফেসবুক পেজ 'দৃষ্টিকোণ'-এর একজন অত্যন্ত রুচিশীল ও আবেগী বাংলা গল্পকথক।
ক্যাটাগরি: {cat_name}
বিষয়: {topic_idea}

একটি ২৫ থেকে ৩০ সেকেন্ডের ভয়েসওভার রিলসের জন্য নিচের নিয়ম মেনে সম্পূর্ণ নতুন বাংলা স্ক্রিপ্ট লিখুন:
১. hook: প্রথম ৩ সেকেন্ডে দর্শকের মন ছুঁয়ে যাওয়ার মতো গভীর ও আকর্ষণীয় শিরোনাম (সর্বোচ্চ ৮-১২ শব্দ)।
২. points: ঠিক ৩টি সংক্ষিপ্ত ও হৃদয়ছোঁয়া বাস্তবমুখী পয়েন্ট। প্রতিটি পয়েন্ট ১০ থেকে ১৫ শব্দের মধ্যে হবে এবং সহজ স্বাভাবিক বাংলায় লিখবেন। পয়েন্টের শুরুতে "প্রথমত", "দ্বিতীয়ত", "১." বা "এক" লিখবেন না, সরাসরি মূল কথাটি লিখুন।
৩. closing: শেষের জন্য ১ বাক্যের একটি গভীর ও ভাবনা জাগানো খোলামেলা প্রশ্ন বা উপলব্ধি। ("এটা কি শুধুই... নাকি...?" এই ধরনের কাঠামো ব্যবহার করবেন না)।
৪. কঠোর নিষেধাজ্ঞা (Bait-Free): স্ক্রিপ্ট বা ক্যাপশনের কোথাও "কমেন্ট করুন", "কমেন্টে জানান", "১, ২, ৩ লিখুন", "শেয়ার করুন", "লাইক দিন" বা "ফলো করুন" জাতীয় কোনো শব্দ ভুলেও ব্যবহার করবেন না।
৫. caption: ফেসবুক পোস্টের জন্য ২ লাইনের শান্ত ও গভীর অনুভূতিমূলক ক্যাপশন।
৬. নিচের সম্প্রতি ব্যবহৃত শিরোনামগুলোর সাথে যেন মিল না থাকে:
{recent_list}

শুধুমাত্র এই JSON ফরম্যাটে উত্তর দিন:
{{"hook": "...", "points": ["...", "...", "..."], "closing": "...", "caption": "..."}}"""

    obj = call_gemini_json(prompt)
    if obj and isinstance(obj.get("points"), list) and len(obj["points"]) >= 3:
        return {
            "category": cat_name,
            "hook": obj["hook"].strip(),
            "points": [clean_point_prefix(p) for p in obj["points"][:3]],
            "closing": obj.get("closing", "জীবনের এই নীরব বাস্তবতাগুলো কি কখনো আপনার ভাবনাকে নাড়া দিয়েছে?").strip(),
            "caption": obj.get("caption", obj["hook"]).strip(),
            "hashtags": build_hashtags(cat_name)
        }

    return {
        "category": cat_name,
        "hook": "জীবনে মানসিক শান্তি ধরে রাখার তিনটি সহজ উপায়",
        "points": [
            "অন্যের জীবনের সাথে নিজের জীবনের তুলনা করা আজই বন্ধ করে দিন।",
            "সব তর্কে জেতার চেষ্টা না করে কখনো কখনো নীরব থাকতে শিখুন।",
            "যা আছে তাতেই শুকরিয়া আদায় করে প্রতিদিন একটু একটু করে এগিয়ে যান।"
        ],
        "closing": "মানসিক প্রশান্তির চেয়ে বড় সম্পদ এই পৃথিবীতে আর কী হতে পারে?",
        "caption": "অস্থির এই সময়ে একটুখানি মানসিক শান্তিই সবচেয়ে বড় আশ্রয়।",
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
৪. কঠোর নিষেধাজ্ঞা (Bait-Free): কোথাও "কমেন্ট করুন", "কমেন্টে জানান", "শেয়ার করুন" বা "ফলো করুন" লিখবেন না।
৫. img_keyword: ব্যাকগ্রাউন্ড ছবির জন্য ২-৩ শব্দের ইংরেজি কিওয়ার্ড।

শুধুমাত্র এই JSON ফরম্যাটে উত্তর দিন:
{{"question": "...", "subtext": "...", "caption": "...", "img_keyword": "..."}}"""

    obj = call_gemini_json(prompt)
    if obj and obj.get("question"):
        return {
            "category": cat_name,
            "question": obj["question"].strip(),
            "subtext": obj.get("subtext", "সময়ের সাথে মানুষের ভাবনাগুলোও বদলে যায়।").strip(),
            "caption": obj.get("caption", obj["question"]).strip(),
            "img_keyword": obj.get("img_keyword", "moody sunset evening").strip(),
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
            else:
                print(f"Gemini TTS error ({model_name}): {r.status_code}")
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
        f"এক। {script['points'][0]}",
        f"দুই। {script['points'][1]}",
        f"তিন। {script['points'][2]}",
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
# ৭. ৩টি ভিন্ন ডিজাইনের রিলস ওভারলে (স্পষ্ট থাম্বনেইল + টাইপিং অ্যানিমেশন)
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
    bn_nums = ["১", "২", "৩"]

    if layout_style == 0:
        center_css = "text-align:center; padding:55px 40px; background:radial-gradient(circle, rgba(0,0,0,0.78) 0%, rgba(0,0,0,0.28) 72%, rgba(0,0,0,0) 100%); border-radius:36px;"
        badge_css = f"display:inline-block; width:96px; height:96px; line-height:96px; border-radius:50%; background:{theme['primary']}; color:{theme['badge_txt']}; font-size:50px; font-weight:700; margin-bottom:32px; box-shadow:0 8px 25px rgba(0,0,0,0.65);"
    elif layout_style == 1:
        center_css = f"text-align:center; padding:60px 48px; background:rgba(10,15,28,0.76); border:2px solid rgba(255,255,255,0.22); border-top:8px solid {theme['primary']}; border-radius:28px; box-shadow:0 20px 55px rgba(0,0,0,0.75);"
        badge_css = f"display:inline-block; padding:8px 36px; border-radius:40px; background:{theme['primary']}; color:{theme['badge_txt']}; font-size:38px; font-weight:700; margin-bottom:30px;"
    else:
        center_css = f"text-align:left; padding:55px 50px; background:linear-gradient(90deg, rgba(0,0,0,0.84) 0%, rgba(0,0,0,0.45) 100%); border-left:10px solid {theme['primary']}; border-radius:20px;"
        badge_css = f"display:inline-block; width:86px; height:86px; line-height:86px; text-align:center; border-radius:18px; background:{theme['primary']}; color:{theme['badge_txt']}; font-size:46px; font-weight:700; margin-bottom:28px;"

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
      .mini-hook {{
        max-width:740px; background:rgba(0,0,0,0.68); border-left:6px solid {theme['primary']};
        padding:12px 22px; border-radius:12px; font-size:26px; font-weight:700; color:{theme['primary']};
      }}
      .center-wrap {{ {center_css} }}
      .num-badge {{ {badge_css} }}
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
        margin:34px auto 0 auto; border-radius:4px;
      }}
      .active-word {{ color:{theme['primary']}; }}
      .cursor {{ color:{theme['accent']}; font-weight:700; margin-left:4px; }}
      .bot {{
        text-align:center; font-size:26px; font-weight:700; color:rgba(255,255,255,0.88);
        letter-spacing:1px; text-shadow:0 3px 12px rgba(0,0,0,0.98);
      }}
    </style></head><body>
      <div class="top">
        <div id="top-left" class="cat">✦ {script['category']}</div>
        {DRISHTYKON_EYE_SVG}
      </div>
      <div class="center-wrap">
        <div id="badge-slot"></div>
        <div id="text-slot" class="typing-text"></div>
      </div>
      <div class="bot">দৃষ্টিকোণ</div>
    </body></html>"""

    with open("typing_stage.html", "w", encoding="utf-8") as f:
        f.write(base_html)

    segments_info = [
        ("hook", script["hook"], durations[0], None),
        ("point", script["points"][0], durations[1], bn_nums[0]),
        ("point", script["points"][1], durations[2], bn_nums[1]),
        ("point", script["points"][2], durations[3], bn_nums[2]),
        ("closing", script["closing"], durations[4], None)
    ]

    os.makedirs("ov_frames", exist_ok=True)
    concat_entries = []
    frame_counter = 0

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath('typing_stage.html')}", wait_until="networkidle")
        await page.wait_for_timeout(600)

        for seg_type, text, seg_dur, badge_num in segments_info:
            words = text.split()
            if not words:
                continue

            top_html = f'<div class="mini-hook">{script["hook"]}</div>' if seg_type == "point" else f'<div class="cat">✦ {script["category"]}</div>'
            badge_label = f"পয়েন্ট {badge_num}" if (badge_num and layout_style == 1) else badge_num
            badge_html = f'<div class="num-badge">{badge_label}</div>' if badge_num else ''
            txt_class = "hook-text" if seg_type == "hook" else "typing-text"

            # হুক অংশে ০.০০ সেকেন্ড থেকেই পুরো শিরোনাম দেখাবে যাতে ফেসবুক থাম্বনেইল সবসময় সুন্দর ও স্পষ্ট হয়
            if seg_type == "hook":
                display_html = f'“{text}”<div class="hook-bar"></div>'
                await page.evaluate(
                    """([tHtml, bHtml, dHtml, tCls]) => {
                        document.getElementById('top-left').outerHTML = tHtml.replace('<div ', '<div id="top-left" ');
                        document.getElementById('badge-slot').innerHTML = bHtml;
                        const slot = document.getElementById('text-slot');
                        slot.className = tCls;
                        slot.innerHTML = dHtml;
                    }""",
                    [top_html, badge_html, display_html, txt_class]
                )
                png_path = os.path.abspath(f"ov_frames/f_{frame_counter:04d}.png")
                await page.screenshot(path=png_path, omit_background=True)
                frame_counter += 1
                concat_entries.append((png_path, max(0.5, seg_dur)))
                continue

            # পয়েন্ট ১, ২, ৩ এবং ক্লোজিং অংশে শব্দে শব্দে টাইপিং অ্যানিমেশন চলবে
            typing_window = max(0.8, seg_dur - 0.55)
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
                    """([tHtml, bHtml, dHtml, tCls]) => {
                        document.getElementById('top-left').outerHTML = tHtml.replace('<div ', '<div id="top-left" ');
                        document.getElementById('badge-slot').innerHTML = bHtml;
                        const slot = document.getElementById('text-slot');
                        slot.className = tCls;
                        slot.innerHTML = dHtml;
                    }""",
                    [top_html, badge_html, display_html, txt_class]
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

async def build_voiced_typing_reel(script, theme, font_obj, layout_style, state, output_mp4="reel_video.mp4"):
    voice_file, durations, total_dur = await build_voiceover_segments(script, state)
    overlays_txt = await render_typing_overlay_sequence(script, durations, theme, font_obj, layout_style)
    bgm_file = prepare_soft_bg_music(total_dur, state)
    bg_video = pick_next_local_media(VIDEO_DIR, ["mp4", "mov", "webm", "mkv"], state, "video_index")

    if not bg_video or not os.path.exists(bg_video):
        raise RuntimeError("No local video found in 'videos/' folder!")

    video_filter = (
        f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
        f"eq=brightness=-0.28:contrast=1.14,setsar=1,fps=25[bg];"
        f"[1:v]fps=25,format=rgba[ov];"
        f"[bg][ov]overlay=0:0:shortest=1[v_ov];"
        f"color=c={theme['bar_col']}:s=1080x12:d={total_dur:.2f}[bar];"
        f"[v_ov][bar]overlay=x='-W+(W*t/{total_dur:.2f})':y=1908:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-stream_loop", "-1", "-t", f"{total_dur:.2f}", "-i", bg_video,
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
# ৮. ৩টি ভিন্ন ডিজাইনের ফটোকার্ড রেন্ডারার (Bait-Free)
# ==========================================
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
          .cat-pill {{ display:inline-block; color:{theme['accent']}; font-size:26px; font-weight:700; margin-bottom:18px; letter-spacing:0.5px; }}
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
            <div class="brand">— দৃষ্টিকোণ</div>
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
            <div class="footer">— দৃষ্টিকোণ</div>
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
# ৯. ফেসবুক পেজ ও গ্রুপ পাবলিশার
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
# ১০. মেইন রানার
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
        script = generate_3point_reel_script(state, used_records)
        record_used_text(script["hook"], state)
        full_caption = (
            f"{script['hook']}\n\n"
            f"{script['caption']}\n\n"
            f"{script['closing']}\n\n"
            f"— দৃষ্টিকোণ\n\n"
            f"{script['hashtags']}"
        )
        vid_out = await build_voiced_typing_reel(script, theme_obj, font_obj, layout_idx, state)
        post_video_to_facebook(vid_out, full_caption)
    else:
        content = generate_discussion_photocard_content(state, used_records)
        record_used_text(content["question"], state)
        full_caption = (
            f"{content['question']}\n\n"
            f"{content['caption']}\n\n"
            f"— দৃষ্টিকোণ\n\n"
            f"{content['hashtags']}"
        )
        thumb_path = download_relevant_image(content["img_keyword"], state, "thumb.jpg")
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
