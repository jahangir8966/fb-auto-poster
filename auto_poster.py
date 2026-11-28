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
# ২. ফন্ট, কালার থিম ও ৪০+ বৈচিত্র্যময় সাব-টপিক
# ==========================================
BENGALI_FONTS = [
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 62, "v_size": 66},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 58, "v_size": 62},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 60, "v_size": 64},
    {"name": "Mina", "css": "'Mina', sans-serif", "q_size": 58, "v_size": 62}
]

VIBRANT_THEMES = [
    {"name": "Gold & Midnight", "primary": "#ffea00", "secondary": "#ffffff", "accent": "#00f5d4", "badge_bg": "#ffea00", "badge_txt": "#1e1b4b", "bar_col": "yellow"},
    {"name": "Ocean & Amber", "primary": "#ffbe0b", "secondary": "#ffffff", "accent": "#ff006e", "badge_bg": "#ffbe0b", "badge_txt": "#00253b", "bar_col": "gold"},
    {"name": "Emerald & Lemon", "primary": "#ffff3f", "secondary": "#ffffff", "accent": "#70e000", "badge_bg": "#ffff3f", "badge_txt": "#003515", "bar_col": "yellow"},
    {"name": "Crimson & Gold", "primary": "#fde047", "secondary": "#ffffff", "accent": "#38bdf8", "badge_bg": "#fde047", "badge_txt": "#450a0a", "bar_col": "yellow"},
    {"name": "Cyan & Violet", "primary": "#00f5d4", "secondary": "#ffffff", "accent": "#ffbe0b", "badge_bg": "#00f5d4", "badge_txt": "#10002b", "bar_col": "cyan"}
]

# ৪০টি আলাদা বাস্তবমুখী সাব-টপিক (এআই প্রতিবার নতুন টপিকে একদম নতুন লেখা তৈরি করবে)
AI_SUBTOPICS = [
    ("মধ্যবিত্তের নীরব কষ্ট", "মাসের শেষ দিকে মধ্যবিত্তের পকেটের টানাটানি ও বাজারের হিসাব"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত বাবার নীরব ত্যাগ ও সন্তানের জন্য স্বপ্ন বিসর্জন"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত বড় ছেলের কাঁধে পুরো সংসারের দায়িত্ব ও চাপা কান্না"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত পরিবারের মেয়েদের অল্পতেই মানিয়ে নেওয়ার মানসিকতা"),
    ("মধ্যবিত্তের নীরব কষ্ট", "টাকা না থাকলে সমাজ ও আত্মীয়স্বজনের বদলে যাওয়া আচরণ"),
    ("মধ্যবিত্তের নীরব কষ্ট", "বেকার যুবকের মানসিক চাপ ও পরিবারের নীরব প্রত্যাশা"),
    ("মধ্যবিত্তের নীরব কষ্ট", "প্রবাসী মানুষের নিঃসঙ্গতা, ত্যাগ আর পরিবারের জন্য টাকা পাঠানো"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্তের আত্মসম্মানবোধ—না পারে হাত পাততে, না পারে কষ্ট দেখাতে"),

    ("পারিবারিক টানাপোড়েন", "যৌথ পরিবারে ভুল বোঝাবুঝি, নীরব অভিমান ও মানিয়ে চলা"),
    ("পারিবারিক টানাপোড়েন", "স্বামী-স্ত্রীর সম্পর্কে ইগো বনাম একটুখানি ছাড় দেওয়ার গুরুত্ব"),
    ("পারিবারিক টানাপোড়েন", "সংসারে যে মানুষটা সবার খেয়াল রাখে, তার খোঁজ কেউ নেয় না"),
    ("পারিবারিক টানাপোড়েন", "বৃদ্ধ বয়সে মা-বাবার অসহায়ত্ব ও সন্তানের অবহেলা"),
    ("পারিবারিক টানাপোড়েন", "শৈশবের ভাই-বোনের ভালোবাসা বড় হয়ে সম্পত্তির ভাগে হারিয়ে যাওয়া"),
    ("পারিবারিক টানাপোড়েন", "দাম্পত্য জীবনে তৃতীয় ব্যক্তির কানকথা ও সংসার ভাঙার বাস্তবতা"),
    ("পারিবারিক টানাপোড়েন", "মায়ের নিঃস্বার্থ ভালোবাসা যা আমরা মা বেঁচে থাকতে বুঝি না"),
    ("পারিবারিক টানাপোড়েন", "রক্তের সম্পর্কের চেয়ে বিপদে পাশে দাঁড়ানো মানুষের মূল্য বেশি"),

    ("স্বার্থপর মানুষ ও চেনা মুখ", "প্রয়োজন ফুরিয়ে গেলে কাছের মানুষের বদলে যাওয়া ও এড়িয়ে চলা"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "সামনে মিষ্টি কথা আর আড়ালে সমালোচনা করা মুখোশধারী মানুষ"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "উপকার করার পর মানুষের অকৃতজ্ঞতা ও ভুলে যাওয়ার স্বভাব"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "টাকার লেনদেন আর বিপদের দিনে আসল বন্ধু চেনার পরীক্ষা"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "অতিরিক্ত সরলতা ও অন্ধ বিশ্বাসের কারণে বারবার ঠকে যাওয়া"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "কাউকে অতিরিক্ত গুরুত্ব দিলে নিজের কদর কমে যাওয়ার বাস্তবতা"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "গোপন কথা বিশ্বাস করে বলার পর সম্পর্ক খারাপ হলে তার অপব্যবহার"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "সুসময়ের শত বন্ধু আর দুঃসময়ের নিঃসঙ্গতা"),

    ("বাস্তব জীবনের ধাক্কা", "বয়স বাড়ার সাথে সাথে বন্ধুর তালিকা ছোট হয়ে যাওয়া ও নীরবতা প্রিয় হওয়া"),
    ("বাস্তব জীবনের ধাক্কা", "সফল না হওয়া পর্যন্ত কেউ আপনার পরিশ্রমের গল্প শুনতে চায় না"),
    ("বাস্তব জীবনের ধাক্কা", "সবাইকে খুশি রাখতে গিয়ে নিজের মানসিক শান্তি নষ্ট করা"),
    ("বাস্তব জীবনের ধাক্কা", "চোখের পানির মূল্য মানুষ দেয় না, কেবল মহান রবই বোঝেন"),
    ("বাস্তব জীবনের ধাক্কা", "অবহেলা ও ধাক্কা খাওয়ার পর মানুষের ভেতর থেকে বদলে যাওয়া ও শক্ত হওয়া"),
    ("বাস্তব জীবনের ধাক্কা", "একসময় যাদের ছাড়া চলত না, আজ তাদের সাথে অচেনা হয়ে যাওয়া"),
    ("বাস্তব জীবনের ধাক্কা", "হাজার মানুষের ভিড়েও মনের কথা বলার মতো মানুষ না থাকার একাকীত্ব"),
    ("বাস্তব জীবনের ধাক্কা", "সময় ও পরিস্থিতি কীভাবে মানুষকে বাস্তববাদী ও শান্ত করে তোলে"),

    ("ইসলামিক জীবনবোধ", "কঠিন বিপদে ধৈর্য ধরা ও মহান আল্লাহর ওপর পূর্ণ তাওয়াক্কুল রাখা"),
    ("ইসলামিক জীবনবোধ", "অল্প রিজিকে সন্তুষ্ট থাকা ও শুকরিয়া আদায়ের মানসিক প্রশান্তি"),
    ("ইসলামিক জীবনবোধ", "রাগের সময় নিজেকে নিয়ন্ত্রণ করা ও সুন্দর আচরণ দিয়ে মন জয় করা"),
    ("ইসলামিক জীবনবোধ", "দুনিয়ার মানুষ ফিরিয়ে দিলেও মহান রবের দরজা সবসময় খোলা থাকা"),
    ("ইসলামিক জীবনবোধ", "সততা ও হালাল উপার্জনের বরকত এবং মানসিক শান্তি"),
    ("ইসলামিক জীবনবোধ", "অন্যের গীবত ও হিংসা থেকে দূরে থেকে নিজের অন্তর পরিষ্কার রাখা"),
    ("পবিত্র কুরআনের বাণী", "পবিত্র কুরআনের ধৈর্য, রহমত, তাওয়াক্কুল বা পিতা-মাতার প্রতি আচরণ বিষয়ক যেকোনো একটি বিশুদ্ধ আয়াতের বাংলা অনুবাদ (সূরা ও আয়াত নম্বরসহ)"),
    ("সহীহ হাদিসের শিক্ষা", "সহীহ বুখারী বা মুসলিম থেকে চরিত্র, দয়া, সততা বা সংসার বিষয়ক যেকোনো একটি বিশুদ্ধ হাদিসের সংক্ষিপ্ত বাংলা শিক্ষা (রেফারেন্সসহ)")
]

CATEGORY_HASHTAGS = {
    "পবিত্র কুরআনের বাণী": ["#আল_কুরআন", "#কুরআনের_আলো", "#তাওয়াক্কুল", "#ইসলামিক_বাণী", "#মানসিক_প্রশান্তি"],
    "সহীহ হাদিসের শিক্ষা": ["#সহীহ_হাদিস", "#রাসূলের_বাণী", "#সুন্নাহ", "#উত্তম_চরিত্র", "#ইসলামিক_শিক্ষা"],
    "ইসলামিক জীবনবোধ": ["#ইসলামিক_জীবনবোধ", "#তাওয়াক্কুল", "#ধৈর্য", "#মানসিক_প্রশান্তি", "#বাস্তব_কথা"],
    "মধ্যবিত্তের নীরব কষ্ট": ["#মধ্যবিত্ত", "#মধ্যবিত্তের_কষ্ট", "#বাস্তব_জীবন", "#নীরব_কান্না", "#জীবনের_গল্প"],
    "স্বার্থপর মানুষ ও চেনা মুখ": ["#স্বার্থপর_মানুষ", "#চেনা_মানুষের_অচেনা_রূপ", "#বাস্তবতা", "#জীবনের_শিক্ষা", "#মুখোশ"],
    "পারিবারিক টানাপোড়েন": ["#পারিবারিক_গল্প", "#আপনজন", "#সম্পর্কের_টানাপোড়েন", "#সংসারের_বাস্তবতা", "#বাস্তব_কথা"],
    "বাস্তব জীবনের ধাক্কা": ["#জীবনের_ধাক্কা", "#কঠিন_বাস্তবতা", "#জীবন_যুদ্ধ", "#অভিজ্ঞতা", "#বাস্তব_সত্য"]
}

ENGAGEMENT_HOOKS = [
    "কথাটি জীবনের বাস্তবতার সাথে কতটুকু মিলে যায়, কমেন্টে জানান। 👇",
    "এই সত্য কথাটি নিয়ে আপনার অভিমত কমেন্টে লিখে জানান। 💬",
    "কথাটি হৃদয়ে ছুঁয়ে গেলে টাইমলাইনে শেয়ার করে রাখুন। ❤️",
    "এমন আরও জীবনমুখী কথা পেতে 'দৃষ্টিকোণ' পেজটি ফলো করে সাথেই থাকুন। 🌿"
]

# এআই কোনো কারণে কাজ না করলে ব্যাকআপ বাণী ব্যাংক
FALLBACK_QUOTES_DB = [
    ("মধ্যবিত্তের নীরব কষ্ট", "মাসের শেষ দিকে মানিব্যাগের খালি পকেট আর পরিবারের হাজারো প্রয়োজনের মাঝখানে দাঁড়িয়ে যে নীরব যুদ্ধ চলে, তার নামই মধ্যবিত্ত জীবন।", "দৃষ্টিকোণ", "বাইরে থেকে পরিপাটি পোশাক দেখে মধ্যবিত্তের ভেতরের হাহাকার কখনো অনুমান করা যায় না।", "rainy window night"),
    ("পারিবারিক টানাপোড়েন", "সংসারে স্বামী-স্ত্রী দুজনেই জিততে চাইলে সংসার হেরে যায়, আর একজন ভালোবাসার খাতিরে ছাড় দিলে পুরো পরিবার জিতে যায়।", "দৃষ্টিকোণ", "ইগো বা জেদ ধরে রাখার চেয়ে প্রিয়জনের মুখের হাসি অনেক বেশি মূল্যবান।", "warm lantern night"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "মানুষ কখনো হঠাৎ করে বদলে যায় না, কেবল স্বার্থ ফুরিয়ে গেলে নিজেদের আসল চেহারাটা সামনে নিয়ে আসে।", "দৃষ্টিকোণ", "যাদের জন্য সবটুকু উজাড় করে দেবেন, স্বার্থ শেষ হলে তারাই সবার আগে ভুলে যাবে।", "autumn leaves falling"),
    ("বাস্তব জীবনের ধাক্কা", "বইয়ের পাতা থেকে আমরা অক্ষর চিনি, কিন্তু জীবনের আসল শিক্ষা পাওয়া যায় কাছের মানুষের অবহেলা ও বাস্তবতার ধাক্কায়।", "দৃষ্টিকোণ", "ঠকে যাওয়া মানে হেরে যাওয়া নয়, প্রতিটি আ/ঘাত মানুষকে আরও শক্তিশালী করে তোলে।", "ocean waves rocks"),
    ("পবিত্র কুরআনের বাণী", "নিশ্চয়ই প্রতিটি কঠিন কষ্টের সাথেই রয়েছে স্বস্তি ও মুক্তি।", "আল-কুরআন (সূরা ইনশিরাহ: ৫-৬)", "বিপদ যত বড়ই হোক, মহান আল্লাহর রহমতে প্রতিটি অন্ধকারের পরেই আলোর ভোর আসে।", "sunrise mountains")
]

# ==========================================
# ৩. স্টেট, স্মার্ট মিডিয়া রোটেশন ও ডুপ্লিকেট চেকার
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
        "topic_index": 0,
        "fallback_index": 0,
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
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/posts?fields=message&limit=100&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos?type=uploaded&fields=name&limit=100&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos?fields=description&limit=100&access_token={FB_ACCESS_TOKEN}"
    ]
    for url in endpoints:
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200:
                for item in r.json().get("data", []):
                    msg = item.get("message") or item.get("name") or item.get("description") or ""
                    if msg:
                        texts.append(re.sub(r'\s+', ' ', msg).strip())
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

def is_duplicate(quote_text, used_records):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    for rec in used_records:
        if q_hash in rec or clean_q[:22] in rec:
            return True
        parts = rec.split("|||")
        old_q = parts[1] if len(parts) > 1 else rec
        if SequenceMatcher(None, clean_q, old_q).ratio() > 0.52:
            return True
    return False

def record_used_quote(quote_text, state):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    entry = f"{q_hash}|||{clean_q}"
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    used_list = state.get("used_hashes", [])
    used_list.append(entry)
    state["used_hashes"] = used_list[-400:]

def split_quote_into_2_parts(quote_text):
    words = quote_text.split()
    mid = max(1, len(words) // 2)
    return " ".join(words[:mid]), " ".join(words[mid:])

def build_topic_hashtags(cat_name):
    pool = CATEGORY_HASHTAGS.get(cat_name, ["#অনুপ্রেরণা", "#জীবনবোধ", "#বাস্তব_কথা"])
    chosen = random.sample(pool, min(4, len(pool)))
    chosen.append("#দৃষ্টিকোণ")
    return " ".join(chosen)

# ==========================================
# ৪. ফ্রি Gemini AI ইউনিক কন্টেন্ট জেনারেটর (অসীম নতুন বাণী)
# ==========================================
def generate_unique_content_via_gemini(state, used_records):
    if not GEMINI_API_KEY:
        print("GEMINI_API_KEY is not set! Falling back to local DB.")
        return None

    # সিরিয়াল অনুযায়ী ৪০টি সাব-টপিক ঘুরিয়ে ফিরিয়ে নেওয়া
    t_idx = state.get("topic_index", 0) % len(AI_SUBTOPICS)
    cat_name, subtopic_desc = AI_SUBTOPICS[t_idx]
    state["topic_index"] = (t_idx + 1) % len(AI_SUBTOPICS)

    # সম্প্রতি পোস্ট হওয়া শেষ ২৫টি বাণী এআই-কে জানিয়ে দেওয়া যাতে রিপিট না করে
    recent_quotes = []
    for rec in used_records[-25:]:
        parts = rec.split("|||")
        txt = parts[1] if len(parts) > 1 else rec
        if txt:
            recent_quotes.append(txt[:90])
    recent_block = "\n".join([f"- {q}" for q in recent_quotes]) if recent_quotes else "কোনোটিই নয়"

    is_scripture = cat_name in ("পবিত্র কুরআনের বাণী", "সহীহ হাদিসের শিক্ষা")
    author_rule = (
        "author হিসেবে সঠিক সূরা/আয়াত বা সহীহ হাদিসের সংক্ষিপ্ত রেফারেন্স লিখুন (যেমন: আল-কুরআন বা সহীহ বুখারী)।"
        if is_scripture else
        "author হিসেবে অবশ্যই হুবহু 'দৃষ্টিকোণ' লিখুন।"
    )

    prompt = f"""আপনি বাংলাদেশের জনপ্রিয় ফেসবুক পেজ 'দৃষ্টিকোণ'-এর একজন দক্ষ বাংলা কন্টেন্ট লেখক।
ক্যাটাগরি: {cat_name}
মূল বিষয়: {subtopic_desc}

নিচের নিয়মগুলো অক্ষরে অক্ষরে মেনে ১টি সম্পূর্ণ নতুন, হৃদয়ছোঁয়া ও বাস্তবমুখী বাংলা বাণী তৈরি করুন:
১. বাণীটি (quote) সর্বোচ্চ ১৮ থেকে ২৮ শব্দের মধ্যে সংক্ষিপ্ত, ধারালো ও গভীর আবেগী হতে হবে যাতে ফেসবুকে মানুষ ২-৩ সেকেন্ডে পড়ে রিলেট করতে পারে।
২. ফেসবুকের নীতিমালার কারণে কোনো সংবেদনশীল শব্দ থাকলে (যেমন: শত্রু, আঘাত, প্রতারণা, ধোঁকা, ঘৃণা, মৃত্যু) তা এড়িয়ে চলুন অথবা স্ল্যাশ দিয়ে লিখুন।
৩. {author_rule}
৪. caption হিসেবে বাণীটির সাথে মানানসই ১ বাক্যের একটি সুন্দর অনুভূতি বা ব্যাখ্যা লিখুন।
৫. img_keyword হিসেবে ২-৪ শব্দের ইংরেজি aesthetic ব্যাকগ্রাউন্ড ছবির কিওয়ার্ড দিন (যেমন: rainy window night, lonely road sunset)।
৬. নিচে দেওয়া সম্প্রতি পোস্ট হওয়া বাণীগুলোর সাথে যেন কোনোভাবেই মিল না থাকে:
{recent_block}

শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দিন:
{{"quote": "...", "author": "...", "caption": "...", "img_keyword": "..."}}"""

    models = ["gemini-3.5-flash-lite", "gemini-4-hydrogen", "gemini-2.5-flash-lite"]
    for attempt in range(3):
        model_name = models[attempt % len(models)]
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model_name}:generateContent?key={GEMINI_API_KEY}"
        payload = {
            "contents": [{"parts": [{"text": prompt}]}],
            "generationConfig": {
                "temperature": 1.05,
                "responseMimeType": "application/json"
            }
        }
        try:
            r = requests.post(url, json=payload, timeout=30)
            if r.status_code == 200:
                raw_text = r.json()["candidates"][0]["content"]["parts"][0]["text"].strip()
                raw_text = re.sub(r'^```json\s*|\s*```$', '', raw_text).strip()
                obj = json.loads(raw_text)
                q_text = re.sub(r'\s+', ' ', obj.get("quote", "")).strip().strip('“”"')
                cap_txt = re.sub(r'\s+', ' ', obj.get("caption", "")).strip()
                auth = obj.get("author", "দৃষ্টিকোণ").strip() if is_scripture else "দৃষ্টিকোণ"
                img_kw = obj.get("img_keyword", "moody sunset aesthetic").strip()

                if len(q_text) >= 25 and not is_duplicate(q_text, used_records):
                    p1, p2 = split_quote_into_2_parts(q_text)
                    print(f"Generated brand-new AI quote via {model_name} for topic: {subtopic_desc}")
                    return {
                        "category": cat_name,
                        "quote": q_text,
                        "part1": p1,
                        "part2": p2,
                        "author": auth,
                        "caption": cap_txt or "বাস্তব জীবনের এই কথাটি আমাদের অনেক কিছু ভাবিয়ে তোলে।",
                        "hashtags": build_topic_hashtags(cat_name),
                        "media_keyword": img_kw
                    }
            else:
                print(f"Gemini API error ({model_name}): {r.status_code} - {r.text[:200]}")
        except Exception as e:
            print(f"Gemini generation attempt {attempt+1} failed:", e)
        time.sleep(2)
    return None

def select_next_content(state, used_records):
    # ১. প্রথমেই Gemini AI থেকে ১০০% নতুন ইউনিক বাণী তৈরি করবে
    ai_content = generate_unique_content_via_gemini(state, used_records)
    if ai_content:
        return ai_content

    # ২. কোনো কারণে এআই না পাওয়া গেলে সিরিয়াল অনুযায়ী ব্যাকআপ থেকে নেবে (random নয়)
    fb_idx = state.get("fallback_index", 0) % len(FALLBACK_QUOTES_DB)
    state["fallback_index"] = (fb_idx + 1) % len(FALLBACK_QUOTES_DB)
    cat, q_text, auth, cap_txt, media_q = FALLBACK_QUOTES_DB[fb_idx]
    p1, p2 = split_quote_into_2_parts(q_text)
    return {
        "category": cat, "quote": q_text, "part1": p1, "part2": p2,
        "author": auth, "caption": cap_txt,
        "hashtags": build_topic_hashtags(cat), "media_keyword": media_q
    }

# ==========================================
# ৫. অডিও এবং ছবি প্রস্তুতি (লোকাল ১০ মিউজিক ও ১৩ ভিডিও)
# ==========================================
def generate_fallback_music(filename, duration_sec):
    sample_rate = 44100
    n_samples = int(sample_rate * duration_sec)
    t = np.linspace(0, duration_sec, n_samples, endpoint=False)
    audio = (np.sin(2 * np.pi * 220.0 * t) * 0.3 + np.sin(2 * np.pi * 329.63 * t) * 0.2) * np.sin(np.pi * t / duration_sec)
    pcm = np.clip(audio * 12000, -32767, 32767).astype(np.int16)
    with wave.open(filename, 'w') as wf:
        wf.setparams((1, 2, sample_rate, len(pcm), 'NONE', 'not compressed'))
        wf.writeframes(pcm.tobytes())

def prepare_audio_track(duration_sec, state, output_audio="final_audio.m4a"):
    chosen_track = pick_next_local_media(MUSIC_DIR, ["mp3", "wav", "m4a", "aac", "ogg"], state, "music_index")
    if chosen_track:
        fade_out_start = max(0.5, duration_sec - 1.2)
        cmd = [
            "ffmpeg", "-y", "-stream_loop", "-1", "-i", chosen_track,
            "-t", f"{duration_sec:.2f}",
            "-af", f"afade=t=in:st=0:d=0.8,afade=t=out:st={fade_out_start:.2f}:d=1.2,volume=0.85",
            "-c:a", "aac", "-b:a", "128k", output_audio
        ]
        subprocess.run(cmd, check=True)
        return output_audio
    generate_fallback_music("fallback.wav", duration_sec)
    return "fallback.wav"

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

def download_relevant_image(keyword, state, output_path="thumb.jpg", width=1080, height=1080):
    seed = random.randint(1000, 999999)
    safe_prompt = quote(f"{keyword}, moody aesthetic photography, cinematic lighting, no text")
    urls = [
        f"https://image.pollinations.ai/prompt/{safe_prompt}?width={width}&height={height}&seed={seed}&nologo=true",
        f"https://picsum.photos/seed/{seed}/{width}/{height}"
    ]
    for u in urls:
        try:
            r = requests.get(u, timeout=20)
            if r.status_code == 200 and len(r.content) > 2048:
                with open(output_path, "wb") as f:
                    f.write(r.content)
                return os.path.abspath(output_path)
        except Exception:
            pass
    return extract_frame_from_local_video(state, output_path)

# ==========================================
# ৬. ফটোকার্ড ও সিনেমাটিক রিলস ওভারলে রেন্ডারার
# ==========================================
DRISHTYKON_EYE_SVG = """
<div style="display:flex; flex-direction:column; align-items:center;">
  <svg width="60" height="36" viewBox="0 0 68 42" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M4 21C14 6 26 2 34 2C42 2 54 6 64 21C54 36 42 40 34 40C26 40 14 36 4 21Z" stroke="white" stroke-width="4"/>
    <circle cx="34" cy="21" r="11" stroke="white" stroke-width="3.5"/>
    <circle cx="34" cy="21" r="5" fill="white"/>
  </svg>
  <div style="font-size:22px; font-weight:700; color:#ffffff; margin-top:2px;">দৃষ্টিকোণ</div>
</div>
"""

FONT_IMPORT = "<link href='https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@600;700&family=Mina:wght@700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

async def render_photocard(content, theme, font_obj, thumb_path, output_img="photocard.png"):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""
    bn_date = get_bengali_date()
    f_css = font_obj["css"]
    q_sz = font_obj["q_size"]

    html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
    <style>
      * {{ box-sizing:border-box; margin:0; padding:0; }}
      body {{ width:1080px; height:1080px; background:#0b1120; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; }}
      .full-photo {{ position:absolute; inset:0; background:url('{thumb_url}') center/cover no-repeat; opacity:0.65; }}
      .grad-shadow {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0.55) 45%, rgba(0,0,0,0.92) 100%); }}
      .top-bar {{ position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; padding:45px 55px; }}
      .date-pill {{ font-size:26px; font-weight:700; color:{theme['badge_txt']}; background:{theme['badge_bg']}; padding:8px 24px; border-radius:30px; }}
      .bottom-content {{ position:absolute; left:65px; right:65px; bottom:75px; z-index:3; }}
      .cat-tag {{ display:inline-block; background:rgba(255,255,255,0.18); backdrop-filter:blur(6px); border:2px solid {theme['primary']}; color:{theme['primary']}; padding:8px 24px; border-radius:30px; font-size:28px; font-weight:700; margin-bottom:26px; }}
      .main-headline {{ font-size:{q_sz+4}px; font-weight:700; color:#ffffff; line-height:1.38; text-shadow:0 4px 20px rgba(0,0,0,0.9); margin-bottom:32px; }}
      .sub-footer {{ display:flex; justify-content:space-between; align-items:center; border-top:2px solid rgba(255,255,255,0.3); padding-top:20px; }}
      .src-author {{ font-size:38px; font-weight:700; color:{theme['primary']}; }}
      .share-txt {{ font-size:24px; color:#e5e7eb; }}
    </style></head><body>
      <div class="full-photo"></div><div class="grad-shadow"></div>
      <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
      <div class="bottom-content">
        <div class="cat-tag">✦ {content['category']}</div>
        <div class="main-headline">“<span style="color:{theme['primary']};">{content['part1']}</span> {content['part2']}”</div>
        <div class="sub-footer"><div class="src-author">- {content['author']}</div><div class="share-txt">ফলো করুন: দৃষ্টিকোণ</div></div>
      </div>
    </body></html>"""

    with open("temp_card.html", "w", encoding="utf-8") as f:
        f.write(html_code)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1080})
        await page.goto(f"file://{os.path.abspath('temp_card.html')}", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=output_img)
        await browser.close()
    return output_img

async def render_clean_reel_overlay(content, theme, font_obj, output_png="v_ov.png"):
    f_css = font_obj["css"]
    v_sz = font_obj["v_size"]

    ov_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{FONT_IMPORT}
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{
        width:1080px; height:1920px; background:transparent;
        font-family:{f_css}; color:#fff;
        display:flex; flex-direction:column; justify-content:space-between;
        padding:120px 75px 220px 75px;
      }}
      .top-row {{ display:flex; justify-content:space-between; align-items:center; }}
      .cat-badge {{
        background:rgba(0,0,0,0.55); border:2px solid {theme['primary']}; color:{theme['primary']};
        padding:10px 30px; border-radius:40px; font-size:30px; font-weight:700;
      }}
      .center-text {{
        text-align:center;
        padding:45px 25px;
        background:radial-gradient(circle, rgba(0,0,0,0.62) 0%, rgba(0,0,0,0) 78%);
      }}
      .quote-txt {{
        font-size:{v_sz}px; font-weight:700; line-height:1.45;
        color:#ffffff;
        text-shadow: 0 6px 25px rgba(0,0,0,0.95), 0 2px 6px rgba(0,0,0,0.95);
      }}
      .highlight {{ color:{theme['primary']}; }}
      .divider {{ width:180px; height:5px; background:{theme['primary']}; margin:35px auto; border-radius:4px; box-shadow:0 2px 10px rgba(0,0,0,0.8); }}
      .author-txt {{
        font-size:42px; font-weight:700; color:{theme['primary']};
        text-shadow: 0 4px 15px rgba(0,0,0,0.95);
      }}
      .bottom-cta {{
        text-align:center; font-size:28px; font-weight:700; color:rgba(255,255,255,0.92);
        text-shadow: 0 3px 12px rgba(0,0,0,0.95);
      }}
    </style></head><body>
      <div class="top-row">
        <div class="cat-badge">✦ {content['category']}</div>
        {DRISHTYKON_EYE_SVG}
      </div>
      <div class="center-text">
        <div class="quote-txt">“<span class="highlight">{content['part1']}</span> {content['part2']}”</div>
        <div class="divider"></div>
        <div class="author-txt">- {content['author']}</div>
      </div>
      <div class="bottom-cta">ফলো করুন: দৃষ্টিকোণ • শেয়ার করুন ❤️</div>
    </body></html>"""

    with open("v_ov.html", "w", encoding="utf-8") as f:
        f.write(ov_html)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath('v_ov.html')}", wait_until="networkidle")
        await page.wait_for_timeout(1000)
        await page.screenshot(path=output_png, omit_background=True)
        await browser.close()
    return output_png

async def build_cinematic_reel(content, theme, font_obj, state, output_mp4="reel_video.mp4"):
    await render_clean_reel_overlay(content, theme, font_obj, "v_ov.png")
    duration = round(random.uniform(9.5, 11.5), 2)
    audio_file = prepare_audio_track(duration, state)

    bg_video = pick_next_local_media(VIDEO_DIR, ["mp4", "mov", "webm", "mkv"], state, "video_index")

    if bg_video and os.path.exists(bg_video):
        filter_complex = (
            f"[0:v]scale=1080:1920:force_original_aspect_ratio=increase,crop=1080:1920,"
            f"eq=brightness=-0.16:contrast=1.12,setsar=1,fps=25[bg];"
            f"[bg][1:v]overlay=0:0[vid_ov];"
            f"color=c={theme['bar_col']}:s=1080x12:d={duration:.2f}[bar];"
            f"[vid_ov][bar]overlay=x='-W+(W*t/{duration:.2f})':y=1908:shortest=1[v_final]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-stream_loop", "-1", "-t", f"{duration:.2f}", "-i", bg_video,
            "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
            "-i", audio_file,
            "-filter_complex", filter_complex, "-map", "[v_final]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest", output_mp4
        ]
    else:
        bg_img = download_relevant_image(content["media_keyword"], state, "video_bg.jpg", 1080, 1920)
        filter_complex = (
            f"[0:v]scale=1300:2310,zoompan=z='min(zoom+0.001,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25,eq=brightness=-0.18[bg];"
            f"[bg][1:v]overlay=0:0[v_final]"
        )
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", f"{duration:.2f}", "-i", bg_img,
            "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
            "-i", audio_file,
            "-filter_complex", filter_complex, "-map", "[v_final]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest", output_mp4
        ]

    subprocess.run(cmd, check=True)
    return output_mp4

# ==========================================
# ৭. ফেসবুক পেজ ও গ্রুপ অটো-পাবলিশার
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
    time.sleep(random.randint(3, 8))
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
    time.sleep(random.randint(3, 8))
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
    content = select_next_content(state, used_records)
    record_used_quote(content["quote"], state)

    emojis = ["✨", "🌿", "🤍", "🌙", "🌸"]
    cta_hook = random.choice(ENGAGEMENT_HOOKS)
    full_caption = (
        f"{content['quote']} {random.choice(emojis)}\n\n"
        f"{content['caption']}\n\n"
        f"✍️ {content['author']}\n\n"
        f"{cta_hook}\n\n"
        f"{content['hashtags']}"
    )

    if post_type == "photo":
        thumb_path = download_relevant_image(content["media_keyword"], state, "thumb.jpg", 1080, 1080)
        img_out = await render_photocard(content, theme_obj, font_obj, thumb_path)
        post_photo_to_facebook(img_out, full_caption)
        next_type = "video"
    else:
        vid_out = await build_cinematic_reel(content, theme_obj, font_obj, state)
        post_video_to_facebook(vid_out, full_caption)
        next_type = "photo"

    state.update({
        "post_type": next_type,
        "theme_index": theme_idx
    })
    save_state(state)

if __name__ == "__main__":
    asyncio.run(main())
