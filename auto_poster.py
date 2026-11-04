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
import datetime
import requests
import subprocess
import numpy as np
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
# ২. র‍্যান্ডম ফন্ট, সাইজ এবং উজ্জ্বল কালার থিম ব্যাংক
# ==========================================
BENGALI_FONTS = [
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 58, "v_size": 60},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 54, "v_size": 56},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 56, "v_size": 58},
    {"name": "Mina", "css": "'Mina', sans-serif", "q_size": 55, "v_size": 58},
    {"name": "Atma", "css": "'Atma', cursive", "q_size": 60, "v_size": 62},
    {"name": "Galada", "css": "'Galada', cursive", "q_size": 60, "v_size": 62}
]

VIBRANT_THEMES = [
    {
        "name": "Electric Magenta & Gold",
        "bg": "linear-gradient(135deg, #6a0572 0%, #ab1480 50%, #ff007f 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(106,5,114,0.65) 0%, rgba(171,20,128,0.45) 50%, rgba(40,0,50,0.88) 100%)",
        "primary": "#ffea00", "secondary": "#ffffff", "accent": "#00f5d4", "badge_bg": "#ffea00", "badge_txt": "#3b0044",
        "wave_col": "yellow|cyan", "orb_col": "#ffea00"
    },
    {
        "name": "Vibrant Ocean & Coral",
        "bg": "linear-gradient(135deg, #0052d4 0%, #4364f7 50%, #6fb1fc 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(0,50,140,0.65) 0%, rgba(20,80,180,0.45) 50%, rgba(0,25,75,0.88) 100%)",
        "primary": "#ffbe0b", "secondary": "#ffffff", "accent": "#ff006e", "badge_bg": "#ff006e", "badge_txt": "#ffffff",
        "wave_col": "gold|white", "orb_col": "#00f5d4"
    },
    {
        "name": "Lush Emerald & Lime",
        "bg": "linear-gradient(135deg, #004b23 0%, #007200 55%, #38b000 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(0,65,30,0.65) 0%, rgba(0,100,45,0.45) 50%, rgba(0,35,15,0.88) 100%)",
        "primary": "#ffff3f", "secondary": "#ffffff", "accent": "#70e000", "badge_bg": "#ffff3f", "badge_txt": "#003515",
        "wave_col": "yellow|lime", "orb_col": "#ffff3f"
    },
    {
        "name": "Fiery Sunset & Crimson",
        "bg": "linear-gradient(135deg, #800f2f 0%, #c9184a 50%, #ff758f 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(128,15,47,0.65) 0%, rgba(180,20,60,0.45) 50%, rgba(65,5,22,0.88) 100%)",
        "primary": "#ffee32", "secondary": "#ffffff", "accent": "#ff9e00", "badge_bg": "#ffee32", "badge_txt": "#590d22",
        "wave_col": "gold|orange", "orb_col": "#ffee32"
    },
    {
        "name": "Royal Violet & Cyan",
        "bg": "linear-gradient(135deg, #240046 0%, #5a189a 50%, #9d4edd 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(45,0,85,0.65) 0%, rgba(90,24,154,0.45) 50%, rgba(25,0,50,0.88) 100%)",
        "primary": "#00f5d4", "secondary": "#ffffff", "accent": "#ffbe0b", "badge_bg": "#00f5d4", "badge_txt": "#10002b",
        "wave_col": "cyan|yellow", "orb_col": "#00f5d4"
    },
    {
        "name": "Golden Tangerine & Deep Red",
        "bg": "linear-gradient(135deg, #7f1d1d 0%, #b91c1c 45%, #ea580c 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(120,20,10,0.65) 0%, rgba(185,35,15,0.45) 50%, rgba(60,10,5,0.88) 100%)",
        "primary": "#fde047", "secondary": "#ffffff", "accent": "#38bdf8", "badge_bg": "#fde047", "badge_txt": "#450a0a",
        "wave_col": "yellow|white", "orb_col": "#fde047"
    },
    {
        "name": "Turquoise Lagoon & Gold",
        "bg": "linear-gradient(135deg, #003554 0%, #006494 50%, #00a6fb 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(0,53,84,0.65) 0%, rgba(0,100,148,0.45) 50%, rgba(0,30,50,0.88) 100%)",
        "primary": "#ffd166", "secondary": "#ffffff", "accent": "#06d6a0", "badge_bg": "#ffd166", "badge_txt": "#00253b",
        "wave_col": "gold|cyan", "orb_col": "#ffd166"
    }
]

# ==========================================
# ৩. পূর্বের সব ক্যাটাগরি + স্বামী-স্ত্রী ও সংসারের দায়িত্ব ও উন্নতির নতুন ক্যাটাগরি
# ==========================================
CATEGORIES = [
    {
        "name": "স্বামীর প্রতি স্ত্রীর দায়িত্ব",
        "prompt_hint": "স্বামীর প্রতি স্ত্রীর ভালোবাসা, সম্মান, মানসিক প্রশান্তি ও সহযোগিতা নিয়ে হৃদয়ছোঁয়া বাণী বা ইসলামিক শিক্ষা",
        "sub_topics": ["স্বামীর পরিশ্রমের কদর", "বিপদে স্বামীর পাশে থাকা", "স্বামীর সম্মান ও আমানত রক্ষা", "মিষ্টি কথায় ক্লান্তি দূর করা", "অল্পে তুষ্ট থেকে সংসার গড়া", "স্বামীর জন্য দোয়া করা"],
        "img_keywords": ["happy peaceful home lantern light", "two cups of tea warm sunset", "blooming roses sunlight garden"]
    },
    {
        "name": "স্ত্রীর প্রতি স্বামীর দায়িত্ব",
        "prompt_hint": "স্ত্রীর প্রতি স্বামীর ভালোবাসা, সম্মান, যত্ন, ধৈর্য ও অধিকার আদায় নিয়ে হৃদয়ছোঁয়া বাণী বা হাদিসের শিক্ষা",
        "sub_topics": ["স্ত্রীর ত্যাগের মূল্যায়ন", "স্ত্রীর সাথে নরম ও সুন্দর আচরণ", "স্ত্রীর মানসিক যত্ন ও সময় দেওয়া", "স্ত্রীর ভুলগুলো ক্ষমা সুন্দর দৃষ্টিতে দেখা", "স্ত্রীর মুখে হাসি ফোটানো", "ভালোবাসা ও বিশ্বস্ততা"],
        "img_keywords": ["beautiful flowers in vase warm light", "sunset over calm lake aesthetic", "cozy home window golden hour"]
    },
    {
        "name": "সংসারের প্রতি দায়িত্ব ও কর্তব্য",
        "prompt_hint": "সুখী পরিবার গঠনে স্বামী-স্ত্রী ও পরিবারের প্রতিটি সদস্যের পারস্পরিক দায়িত্ব, সমঝোতা ও ছাড় দেওয়ার মানসিকতা নিয়ে বাণী",
        "sub_topics": ["ইগো বা জেদ বিসর্জন দেওয়া", "একে অপরের ভুল গোপন রাখা", "বাবা-মা ও পরিবারের সেবা", "সন্তানকে আদর্শ শিক্ষা দেওয়া", "রাগের সময় নীরব থাকা", "পারস্পরিক শ্রদ্ধা ও বিশ্বাস"],
        "img_keywords": ["warm family home garden sunlight", "green tree strong roots sunrise", "peaceful river valley morning"]
    },
    {
        "name": "সংসারে বরকত ও উন্নতির উপায়",
        "prompt_hint": "সংসারে সুখ, সমৃদ্ধি, রিজিকের বরকত এবং আর্থিক ও মানসিক উন্নতি আনার বাস্তবমুখী ও ইসলামিক উপায় নিয়ে বাণী",
        "sub_topics": ["হালাল উপার্জন ও অপচয় রোধ", "সকালবেলা কাজের বরকত", "কৃতজ্ঞতা ও শুকরিয়া আদায়", "পারিবারিক পরামর্শ ও সঞ্চয়", "ঘরে সালাম ও দোয়ার অভ্যাস", "মেহমানদারী ও দানশীলতা"],
        "img_keywords": ["golden wheat field bright sunrise", "coins and growing plant sunlight", "islamic lantern glowing prosperity"]
    },
    {
        "name": "পবিত্র কুরআনের বাণী",
        "prompt_hint": "পবিত্র কুরআনের একটি হৃদয়ছোঁয়া আয়াতের সরল বাংলা অনুবাদ (সূরার নাম ও আয়াত নম্বরসহ)",
        "sub_topics": ["রিজিক ও তাওয়াক্কুল", "ক্ষমা ও দয়া", "কষ্টের পর স্বস্তি", "সৎকর্মের পুরস্কার", "পিতামাতার প্রতি কর্তব্য", "মানসিক প্রশান্তি"],
        "img_keywords": ["islamic mosque colorful sunset", "open quran glowing golden light", "peaceful desert night stars"]
    },
    {
        "name": "সহীহ হাদিসের শিক্ষা",
        "prompt_hint": "রাসূলুল্লাহ (সা.)-এর একটি সহীহ হাদিসের সরল বাংলা মূলভাব (গ্রন্থের নামসহ)",
        "sub_topics": ["আল্লাহর ওপর ভরসা", "নরম আচরণ", "প্রতিবেশীর অধিকার", "হালাল উপার্জন", "অহংকার বর্জন", "রাগ নিয়ন্ত্রণ"],
        "img_keywords": ["madinah green dome vibrant sky", "arabic lantern warm light", "peaceful olive tree sunlight"]
    },
    {
        "name": "নবী-রাসুল ও সাহাবীদের উক্তি",
        "prompt_hint": "হযরত মুহাম্মদ (সা.), হযরত আলী (রা.), হযরত উমর (রা.) বা আবু বকর (রা.)-এর অমূল্য বাণী",
        "sub_topics": ["প্রজ্ঞা ও জ্ঞান", "সাহস ও সত্য", "বন্ধুত্ব ও বিশ্বাস", "সময়ের মূল্য", "নীরবতার শক্তি", "বিপদে ধৈর্য"],
        "img_keywords": ["old vintage book and candle", "desert caravan dramatic sunset", "ancient archway golden sunlight"]
    },
    {
        "name": "মনীষী ও বিশ্বনেতাদের উক্তি",
        "prompt_hint": "ইমাম গাজ্জালী, রুমি, শেখ সাদী, এ পি জে আব্দুল কালাম, আব্রাহাম লিংকন, মাহাথির মোহাম্মদ বা রবীন্দ্রনাথ ঠাকুরের বিখ্যাত বাংলা উক্তি",
        "sub_topics": ["স্বপ্ন ও সাফল্য", "পরিশ্রম ও দক্ষতা", "আত্মার পরিশুদ্ধি", "সততা ও নেতৃত্ব", "জীবন দর্শন", "ব্যর্থতা থেকে শিক্ষা"],
        "img_keywords": ["mountain peak climber bright sunrise", "vintage compass on map", "lone tree in vibrant green field"]
    }
]

RAW_BACKUP_QUOTES = [
    ("স্বামীর প্রতি স্ত্রীর দায়িত্ব", "একজন বুদ্ধিমতী স্ত্রী স্বামীর সামর্থ্যকে সম্মান করে এবং তার অল্প উপার্জনেও সংসারে জান্নাতের সুখ ফুটিয়ে তোলে।", "ইমাম গাজ্জালী (রহ.)", "ইসলামিক দার্শনিক", "অতিরিক্ত আবদার সংসারে", "অশান্তি ডেকে আনে", "অল্পে তুষ্ট থাকাই", "সুখী সংসারের মূলমন্ত্র", "happy home lantern warm light"),
    ("স্ত্রীর প্রতি স্বামীর দায়িত্ব", "স্ত্রীকে কখনো অবহেলা করো না, কারণ সে নিজের বাবা-মায়ের ঘর ছেড়ে শুধু তোমার বিশ্বাসের ওপর ভর করে এসেছে।", "হযরত আলী (রা.)", "ইসলামের চতুর্থ খলিফা", "স্ত্রীর ওপর কঠোর হওয়া", "পুরুষত্বের পরিচয় নয়", "তাকে আগলে রাখাই", "প্রকৃত ভালোবাসা", "blooming red rose morning sunlight"),
    ("সংসারের প্রতি দায়িত্ব ও কর্তব্য", "সংসার টিকে থাকে ক্ষমা ও সমঝোতার ওপর; যেখানে স্বামী-স্ত্রী একে অপরের ভুল ঢেকে রাখে, সেখানেই সুখ বাসা বাঁধে।", "মাওলানা জালালউদ্দিন রুমি", "প্রখ্যাত সুফি সাধক", "জেদ ও অহংকার", "সম্পর্ক ভেঙে দেয়", "একটু ছাড় ও ভালোবাসা", "সংসারকে করে মধুর", "two cups of coffee sunset window"),
    ("সংসারে বরকত ও উন্নতির উপায়", "যে ঘরে প্রতিদিন সালামের প্রচলন থাকে, হালাল খাবার খাওয়া হয় এবং অপচয় করা হয় না, সে ঘরে আল্লাহর বরকত নেমে আসে।", "সহীহ হাদিসের শিক্ষা", "নববী জীবনাদর্শ", "অপচয় ও অকৃতজ্ঞতা", "বরকত নষ্ট করে", "সততা ও শুকরিয়ায় আসে", "সংসারের প্রকৃত উন্নতি", "golden wheat field bright sunrise"),
    ("স্ত্রীর প্রতি স্বামীর দায়িত্ব", "সারাদিনের ব্যস্ততার পর স্ত্রীর সাথে একটু মুচকি হাসি ও নরম সুরে কথা বলাও সাদাকাহ হিসেবে গণ্য হয়।", "সহীহ বুখারী ও মুসলিম", "রাসূলুল্লাহ (সা.)-এর বাণী", "বাইরের মানুষের সাথে", "সবাই ভালো কথা বলে", "কিন্তু স্ত্রীর সাথে নরম আচরণই", "উত্তম চরিত্রের প্রমাণ", "peaceful lake sunset reflection"),
    ("স্বামীর প্রতি স্ত্রীর দায়িত্ব", "স্বামী যখন ক্লান্ত হয়ে ঘরে ফেরে, তখন স্ত্রীর হাসিমুখ ও একটু সহানুভূতি তার হাজারো কষ্ট ভুলিয়ে দেওয়ার জন্য যথেষ্ট।", "শেখ সাদী (রহ.)", "প্রখ্যাত মনীষী", "কটু কথা মানুষের", "মন ভেঙে দেয়", "স্ত্রীর মিষ্টি ব্যবহারে", "ঘর হয়ে ওঠে শান্তির নীড়", "cozy window flowers sunlight"),
    ("সংসারে বরকত ও উন্নতির উপায়", "আয়ের চেয়ে ব্যয় কম রাখুন এবং স্বামী-স্ত্রী মিলে পরামর্শ করে কাজ করুন, সংসারে কখনো অভাব স্থায়ী হবে না।", "হযরত উমর (রা.)", "ইসলামের দ্বিতীয় খলিফা", "হিসেব ছাড়া খরচ করলে", "ঋণের বোঝা বাড়ে", "পরিকল্পিত জীবনযাপনে আসে", "আর্থিক সচ্ছলতা", "growing green plant morning light"),
    ("পবিত্র কুরআনের বাণী", "তোমরা আল্লাহর রহমত থেকে কখনো নিরাশ হয়ো না, নিশ্চয়ই আল্লাহ সমস্ত গুনাহ ক্ষমা করে দেন।", "সূরা যুমার: ৫৩", "পবিত্র আল কুরআন", "মানুষ ভুল করে", "হতাশ হয়ে পড়ে", "কিন্তু আল্লাহর ক্ষমার দরজা", "সবসময় খোলা থাকে", "islamic mosque glowing sunset"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "সাফল্যের মূল রহস্য হলো যখন চারপাশের সবাই হাল ছেড়ে দেয়, তখনো নিজের লক্ষ্যে অবিচল থেকে চেষ্টা চালিয়ে যাওয়া।", "এ পি জে আব্দুল কালাম", "বিজ্ঞানী ও দার্শনিক", "বাধা দেখলে অনেকেই", "থেমে যেতে চায়", "কিন্তু ধৈর্য ধরে টিকে থাকলেই", "ধরা দেয় বিজয়", "mountain peak sunrise clouds")
]

# ==========================================
# ৪. হিস্টোরি ও ডুপ্লিকেট চেকার
# ==========================================
def load_state():
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception:
            pass
    return {"post_type": "photo", "cat_index": 0, "style_index": 0, "theme_index": 0}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def load_history():
    if not os.path.exists(HISTORY_FILE):
        return []
    with open(HISTORY_FILE, "r", encoding="utf-8") as f:
        return [line.strip() for line in f if line.strip()]

def is_duplicate(quote_text, history_lines):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    for item in history_lines:
        if q_hash in item:
            return True
        parts = item.split("|||")
        if len(parts) > 1 and SequenceMatcher(None, clean_q, parts[1]).ratio() > 0.42:
            return True
    return False

def save_to_history(quote_text):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"{q_hash}|||{clean_q}\n")

def clean_bengali_text(text):
    if not text:
        return ""
    text = text.replace("—", "-").replace("–", "-")
    banned_words = ["নিঃসন্দেহে", "একথা অনস্বীকার্য", "বরং", "ফলশ্রুতিতে", "পরিশেষে বলা যায়"]
    for w in banned_words:
        text = text.replace(w, "")
    text = re.sub(r'এটা কি শুধুই.*?নাকি.*?\?', '', text)
    return re.sub(r'\s+', ' ', text).strip()

def split_quote_into_4_parts(quote_text):
    words = quote_text.split()
    n = len(words)
    if n < 4:
        return [quote_text, "", "", ""]
    step = max(1, math.ceil(n / 4))
    return [
        " ".join(words[0:step]),
        " ".join(words[step:step*2]),
        " ".join(words[step*2:step*3]),
        " ".join(words[step*3:])
    ]

# ==========================================
# ৫. এআই কনটেন্ট জেনারেটর
# ==========================================
def generate_unique_content(category_obj, history_lines):
    recent_quotes = [line.split("|||")[1][:35] for line in history_lines[-35:] if "|||" in line]
    avoid_str = " | ".join(recent_quotes[-12:]) if recent_quotes else "ধৈর্য ধরো"
    models = ["openai", "mistral", "llama"]

    for attempt in range(6):
        sub_topic = random.choice(category_obj["sub_topics"])
        seed = random.randint(100000, 9999999)
        model_name = models[attempt % len(models)]

        prompt = f"""তুমি 'দৃষ্টিকোণ' পেজের প্রধান লেখক।
ক্যাটাগরি: {category_obj['name']} ({category_obj['prompt_hint']})
নির্দিষ্ট বিষয়: {sub_topic} (Seed: {seed})

নিয়মাবলি:
১. সম্পূর্ণ নতুন, বাস্তবমুখী ও হৃদয়ছোঁয়া একটি বাংলা বাণী বা উপদেশ লিখবে।
২. সাবধান, এই পুরনো কথাগুলো ভুলেও দেওয়া যাবে না: "{avoid_str}"
৩. উক্তিটি ১২ থেকে ২২ শব্দের মধ্যে সংক্ষিপ্ত ও স্পষ্ট হতে হবে।

শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দাও:
{{
  "quote": "মূল বাংলা উক্তি বা বাণী (১২ থেকে ২২ শব্দের মধ্যে)",
  "author": "বক্তার নাম বা সূত্র (বাংলায়)",
  "role": "বক্তার পরিচয় বা বিষয়সূত্র (বাংলায়)",
  "box1_top": "১ম বক্সের ছোট লাইন (৩ শব্দ)",
  "box1_bold": "১ম বক্সের বোল্ড শব্দ (২ শব্দ)",
  "box2_top": "২য় বক্সের ছোট লাইন (৩ শব্দ)",
  "box2_bold": "২য় বক্সের বোল্ড শব্দ (২ শব্দ)",
  "voice_script": "ভিডিওর জন্য সম্পূর্ণ সাবলীল বাংলা ভয়েসওভার স্ক্রিপ্ট (মূল বাণীসহ ২-৩ বাক্যে সুন্দর কথা)",
  "caption": "ফেসবুক পোস্টের জন্য সুন্দর বাংলা ক্যাপশন",
  "image_english_keyword": "4 words English vibrant nature or aesthetic scene description (no text)"
}}"""

        try:
            resp = requests.post(
                "https://text.pollinations.ai/",
                json={
                    "messages": [{"role": "user", "content": prompt}],
                    "model": model_name,
                    "seed": seed,
                    "jsonMode": True
                },
                timeout=30
            )
            if resp.status_code == 200:
                json_match = re.search(r'\{.*\}', resp.text.strip(), re.DOTALL)
                if json_match:
                    data = json.loads(json_match.group(0))
                    q_text = clean_bengali_text(data.get("quote", ""))
                    if len(q_text) > 12 and re.search(r'[\u0980-\u09FF]', q_text) and not is_duplicate(q_text, history_lines):
                        parts = split_quote_into_4_parts(q_text)
                        return {
                            "category": category_obj["name"],
                            "quote": q_text,
                            "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                            "author": clean_bengali_text(data.get("author", category_obj["name"])),
                            "role": clean_bengali_text(data.get("role", "জীবনবোধ ও শিক্ষা")),
                            "box1_top": clean_bengali_text(data.get("box1_top", "অবহেলা ও অহংকারে")),
                            "box1_bold": clean_bengali_text(data.get("box1_bold", "দূরত্ব বাড়ে")),
                            "box2_top": clean_bengali_text(data.get("box2_top", "যত্ন ও সম্মানে মেলে")),
                            "box2_bold": clean_bengali_text(data.get("box2_bold", "সুখী সংসার")),
                            "voice_script": clean_bengali_text(data.get("voice_script", f"{q_text}। এই কথাটি আমাদের সবার মনে রাখা প্রয়োজন।")),
                            "caption": clean_bengali_text(data.get("caption", q_text)),
                            "img_keyword": data.get("image_english_keyword", random.choice(category_obj["img_keywords"]))
                        }
        except Exception as e:
            print(f"AI Attempt {attempt+1} warning: {e}")
            time.sleep(2)

    shuffled_backups = random.sample(RAW_BACKUP_QUOTES, len(RAW_BACKUP_QUOTES))
    for item in shuffled_backups:
        cat, q_text, auth, role, b1_t, b1_b, b2_t, b2_b, img_q = item
        if not is_duplicate(q_text, history_lines):
            parts = split_quote_into_4_parts(q_text)
            return {
                "category": cat, "quote": q_text,
                "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                "author": auth, "role": role,
                "box1_top": b1_t, "box1_bold": b1_b,
                "box2_top": b2_t, "box2_bold": b2_b,
                "voice_script": f"{q_text}। আমাদের সুন্দর ও সুখী জীবনের জন্য এই শিক্ষাটি অত্যন্ত মূল্যবান।",
                "caption": f"{q_text} — ভালো লাগলে শেয়ার করুন।",
                "img_keyword": img_q
            }

    item = random.choice(RAW_BACKUP_QUOTES)
    cat, q_text, auth, role, b1_t, b1_b, b2_t, b2_b, img_q = item
    parts = split_quote_into_4_parts(q_text)
    return {
        "category": cat, "quote": q_text,
        "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
        "author": auth, "role": role,
        "box1_top": b1_t, "box1_bold": b1_b,
        "box2_top": b2_t, "box2_bold": b2_b,
        "voice_script": f"{q_text}।",
        "caption": q_text, "img_keyword": img_q
    }

# ==========================================
# ৬. উজ্জ্বল ছবি ডাউনলোডার
# ==========================================
def is_valid_image(data_bytes):
    return len(data_bytes) > 2048 and (data_bytes[:3] == b'\xff\xd8\xff' or data_bytes[:4] == b'\x89PNG')

def download_relevant_image(keyword, output_path="thumb.jpg", width=900, height=900):
    seed = random.randint(1000, 999999)
    safe_prompt = quote(f"{keyword}, vibrant colorful lighting, rich colors, ultra hd, aesthetic photography, no text")
    urls = [
        f"https://image.pollinations.ai/prompt/{safe_prompt}?width={width}&height={height}&seed={seed}&nologo=true",
        f"https://picsum.photos/seed/{seed}/{width}/{height}"
    ]
    for u in urls:
        try:
            r = requests.get(u, timeout=25)
            if r.status_code == 200 and is_valid_image(r.content):
                with open(output_path, "wb") as f:
                    f.write(r.content)
                return os.path.abspath(output_path)
        except Exception:
            pass
    return None

# ==========================================
# ৭. র‍্যান্ডম ফন্ট, সাইজ ও উজ্জ্বল কালারে ফটোকার্ড রেন্ডারার (কোনো লেখা দুইবার আসবে না)
# ==========================================
DRISHTYKON_EYE_SVG = """
<div style="display:flex; flex-direction:column; align-items:center;">
  <svg width="68" height="42" viewBox="0 0 68 42" fill="none" xmlns="http://www.w3.org/2000/svg">
    <path d="M4 21C14 6 26 2 34 2C42 2 54 6 64 21C54 36 42 40 34 40C26 40 14 36 4 21Z" stroke="white" stroke-width="4"/>
    <circle cx="34" cy="21" r="11" stroke="white" stroke-width="3.5"/>
    <circle cx="34" cy="21" r="5" fill="white"/>
  </svg>
  <div style="font-size:24px; font-weight:700; color:#ffffff; margin-top:2px; letter-spacing:0.5px;">দৃষ্টিকোণ</div>
</div>
"""

async def render_photocard(content, style_idx, theme, font_obj, thumb_path, output_img="photocard.png"):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""
    bn_date = get_bengali_date()
    s_type = style_idx % 6

    f_css = font_obj["css"]
    base_sz = font_obj["q_size"] + random.randint(-3, 5)

    font_Import = "<link href='https://fonts.googleapis.com/css2?family=Atma:wght@600;700&family=Galada&family=Hind+Siliguri:wght@500;600;700&family=Mina:wght@700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

    if s_type == 0:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; }}
          .right-img {{ position:absolute; right:0; bottom:0; width:460px; height:840px; background:url('{thumb_url}') center/cover no-repeat; border-radius:240px 0 0 0; border-left:6px solid {theme['primary']}; border-top:6px solid {theme['primary']}; box-shadow:-15px 0 40px rgba(0,0,0,0.5); }}
          .top-logo {{ position:absolute; top:38px; right:45px; z-index:5; }}
          .cat-badge {{ position:absolute; top:45px; left:65px; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:10px 28px; border-radius:40px; font-size:26px; font-weight:700; z-index:5; }}
          .left-panel {{ position:relative; z-index:3; width:640px; height:100%; display:flex; flex-direction:column; justify-content:center; padding:80px 20px 60px 65px; }}
          .line-p {{ font-size:{base_sz+8}px; font-weight:700; color:{theme['primary']}; line-height:1.26; text-shadow:0 4px 15px rgba(0,0,0,0.4); }}
          .line-s {{ font-size:{base_sz+4}px; font-weight:700; color:{theme['secondary']}; line-height:1.26; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.4); }}
          .mid-bar {{ width:440px; height:6px; background:{theme['accent']}; margin:28px 0; border-radius:4px; }}
          .author-row {{ margin-top:38px; display:flex; align-items:center; gap:16px; }}
          .dash {{ width:65px; height:5px; background:{theme['primary']}; }}
          .author-txt {{ font-size:40px; font-weight:700; color:#ffffff; }}
          .curved-underline {{ width:280px; height:16px; border-top:5px solid {theme['primary']}; border-radius:50% 50% 0 0; margin-left:80px; margin-top:6px; }}
        </style></head><body>
          <div class="cat-badge">✦ {content['category']}</div>
          <div class="top-logo">{DRISHTYKON_EYE_SVG}</div>
          <div class="right-img"></div>
          <div class="left-panel">
            <div class="line-p">{content['part1']}</div>
            <div class="line-s">{content['part2']}</div>
            <div class="mid-bar"></div>
            <div class="line-p">{content['part3']}</div>
            <div class="line-s">{content['part4']}</div>
            <div class="author-row"><div class="dash"></div><div class="author-txt">{content['author']}</div></div>
            <div class="curved-underline"></div>
          </div>
        </body></html>"""
    elif s_type == 1:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; padding:70px 75px; display:flex; flex-direction:column; justify-content:space-between; color:#fff; }}
          .circle-decor {{ position:absolute; top:-120px; right:-120px; width:420px; height:420px; border-radius:50%; background:rgba(255,255,255,0.1); }}
          .top-row {{ display:flex; justify-content:space-between; align-items:center; position:relative; z-index:2; }}
          .cat-pill {{ background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:10px 30px; border-radius:40px; font-size:26px; font-weight:700; }}
          .headline {{ position:relative; z-index:2; margin-top:15px; }}
          .h-white {{ font-size:{base_sz+6}px; font-weight:700; color:{theme['secondary']}; line-height:1.3; text-shadow:0 4px 12px rgba(0,0,0,0.4); }}
          .h-gold {{ font-size:{base_sz+8}px; font-weight:700; color:{theme['primary']}; line-height:1.3; text-shadow:0 4px 12px rgba(0,0,0,0.4); }}
          .boxes-wrap {{ position:relative; z-index:2; display:flex; align-items:center; justify-content:space-between; gap:24px; margin-top:25px; }}
          .box-left {{ flex:1; height:300px; border:3px solid rgba(255,255,255,0.35); border-radius:24px; background:rgba(0,0,0,0.35); padding:35px; display:flex; flex-direction:column; justify-content:center; backdrop-filter:blur(10px); }}
          .b-left-sub {{ font-size:30px; color:#f0f0f0; line-height:1.4; margin-bottom:14px; }}
          .b-left-bold {{ font-size:46px; font-weight:700; color:{theme['primary']}; }}
          .arrow {{ font-size:44px; color:{theme['primary']}; font-weight:700; }}
          .box-right {{ flex:1; height:300px; border-radius:24px; background:{theme['primary']}; padding:35px; display:flex; flex-direction:column; justify-content:center; color:#111; box-shadow:0 15px 35px rgba(0,0,0,0.4); }}
          .b-right-sub {{ font-size:30px; color:#222; font-weight:600; line-height:1.4; margin-bottom:14px; }}
          .b-right-bold {{ font-size:46px; font-weight:700; color:#000; }}
          .footer-author {{ font-size:30px; color:#ffffff; font-weight:700; }}
        </style></head><body>
          <div class="circle-decor"></div>
          <div class="top-row"><div class="cat-pill">✦ {content['category']}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="headline"><div class="h-white">{content['part1']}</div><div class="h-gold">{content['part2']} {content['part3']}</div><div class="h-white">{content['part4']}</div></div>
          <div class="boxes-wrap">
            <div class="box-left"><div class="b-left-sub">{content['box1_top']}</div><div class="b-left-bold">{content['box1_bold']}</div></div>
            <div class="arrow">➔</div>
            <div class="box-right"><div class="b-right-sub">{content['box2_top']}</div><div class="b-right-bold">{content['box2_bold']}</div></div>
          </div>
          <div class="footer-author">- {content['author']} ({content['role']})</div>
        </body></html>"""
    elif s_type == 2:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; display:flex; flex-direction:column; align-items:center; justify-content:space-between; padding:40px 55px; color:#fff; }}
          .top-frame {{ width:420px; height:340px; border:8px solid #ffffff; border-radius:16px; overflow:hidden; box-shadow:0 15px 40px rgba(0,0,0,0.6); position:relative; z-index:2; }}
          .top-frame img {{ width:100%; height:100%; object-fit:cover; }}
          .logo-pos {{ position:absolute; top:35px; right:45px; z-index:5; }}
          .red-brush {{ background:#e60000; color:#ffffff; padding:10px 48px; border-radius:50px; font-size:36px; font-weight:700; margin-top:-32px; position:relative; z-index:3; box-shadow:0 8px 25px rgba(0,0,0,0.5); border:3px solid #fff; }}
          .paper-box {{ width:100%; background:#fffdf7; color:#111111; border-radius:26px; padding:45px 50px; text-align:center; box-shadow:0 20px 50px rgba(0,0,0,0.55); border:4px dashed {theme['primary']}; z-index:3; margin:auto 0; }}
          .p-quote {{ font-size:{base_sz}px; font-weight:700; line-height:1.45; }}
          .p-red {{ color:#d90429; }}
          .bottom-author {{ text-align:center; z-index:3; }}
          .a-name {{ font-size:40px; font-weight:700; color:{theme['primary']}; }}
          .a-role {{ font-size:28px; color:#ffffff; }}
        </style></head><body>
          <div class="logo-pos">{DRISHTYKON_EYE_SVG}</div>
          <div class="top-frame"><img src="{thumb_url}"/></div>
          <div class="red-brush">{content['category']}</div>
          <div class="paper-box">
            <div class="p-quote"><span class="p-red">“</span>{content['part1']} {content['part2']} <span class="p-red">{content['part3']} {content['part4']}</span><span class="p-red">”</span></div>
          </div>
          <div class="bottom-author">
            <div class="a-name">- {content['author']}</div>
            <div class="a-role">{content['role']}</div>
          </div>
        </body></html>"""
    elif s_type == 3:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; padding:55px 65px; color:#fff; }}
          .grid-overlay {{ position:absolute; inset:0; background-image: linear-gradient(rgba(255,255,255,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.06) 1px, transparent 1px); background-size: 45px 45px; z-index:0; }}
          .top-logo {{ position:absolute; top:38px; right:50px; z-index:5; }}
          .cat-tag {{ display:inline-block; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:8px 26px; border-radius:30px; font-size:25px; font-weight:700; position:relative; z-index:4; }}
          .quote-area {{ position:relative; z-index:3; margin-top:40px; width:92%; }}
          .q-white {{ font-size:{base_sz+2}px; font-weight:700; color:{theme['secondary']}; line-height:1.36; text-shadow:0 4px 15px rgba(0,0,0,0.45); }}
          .q-gold {{ font-size:{base_sz+2}px; font-weight:700; color:{theme['primary']}; line-height:1.36; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.45); }}
          .bottom-left {{ position:absolute; left:65px; bottom:110px; z-index:4; width:480px; }}
          .author-gold {{ font-size:44px; font-weight:700; color:{theme['primary']}; line-height:1.2; }}
          .role-white {{ font-size:30px; font-weight:700; color:#ffffff; margin-top:6px; }}
          .gold-line {{ width:380px; height:5px; background:{theme['primary']}; margin-top:16px; border-radius:3px; }}
          .person-box {{ position:absolute; right:35px; bottom:0; width:450px; height:500px; z-index:3; border-radius:240px 240px 0 0; overflow:hidden; border-top:6px solid {theme['primary']}; border-left:6px solid {theme['primary']}; box-shadow:-15px 0 45px rgba(0,0,0,0.5); }}
          .person-box img {{ width:100%; height:100%; object-fit:cover; }}
        </style></head><body>
          <div class="grid-overlay"></div>
          <div class="cat-tag">✦ {content['category']}</div>
          <div class="top-logo">{DRISHTYKON_EYE_SVG}</div>
          <div class="quote-area">
            <div class="q-white">“{content['part1']} {content['part2']}</div>
            <div class="q-gold">{content['part3']} {content['part4']}”</div>
          </div>
          <div class="bottom-left">
            <div class="author-gold">{content['author']}</div>
            <div class="role-white">{content['role']}</div>
            <div class="gold-line"></div>
          </div>
          <div class="person-box"><img src="{thumb_url}"/></div>
        </body></html>"""
    elif s_type == 4:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#fffdf9; font-family:{f_css}; position:relative; overflow:hidden; padding:55px 70px; color:#111; }}
          .color-brush {{ position:absolute; right:-120px; bottom:-120px; width:720px; height:950px; background:{theme['bg']}; transform:rotate(-18deg); border-radius:120px; opacity:0.92; z-index:1; }}
          .date-top {{ position:absolute; top:42px; right:55px; z-index:5; text-align:right; }}
          .date-txt {{ font-size:28px; font-weight:700; color:#111; }}
          .red-curve {{ width:190px; height:12px; border-top:5px solid #e60000; border-radius:50% 50% 0 0; margin-top:2px; }}
          .quote-wrap {{ position:relative; z-index:4; margin-top:45px; width:90%; }}
          .q-mark-top {{ display:flex; align-items:center; gap:20px; color:#d90429; font-size:100px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-bottom:15px; }}
          .red-line {{ width:260px; height:4px; background:#d90429; }}
          .txt-red {{ font-size:{base_sz}px; font-weight:700; color:#d90429; line-height:1.36; }}
          .txt-black {{ font-size:{base_sz-2}px; font-weight:700; color:#111111; line-height:1.36; margin-top:6px; }}
          .q-mark-bot {{ display:flex; align-items:center; gap:20px; color:#d90429; font-size:85px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-top:25px; }}
          .author-block {{ position:absolute; left:70px; bottom:160px; z-index:4; }}
          .a-row {{ display:flex; align-items:center; gap:14px; }}
          .red-sq {{ width:24px; height:24px; background:#d90429; }}
          .a-title {{ font-size:38px; font-weight:700; color:#111; }}
          .a-sub {{ font-size:28px; font-weight:600; color:#333; margin-left:38px; margin-top:4px; }}
          .photo-cut {{ position:absolute; right:40px; bottom:0; width:450px; height:500px; z-index:3; border-radius:220px 220px 0 0; overflow:hidden; border:6px solid #ffffff; box-shadow:0 15px 40px rgba(0,0,0,0.35); }}
          .photo-cut img {{ width:100%; height:100%; object-fit:cover; }}
          .brand-badge {{ position:absolute; right:30px; bottom:25px; z-index:6; background:#111; color:#fff; padding:10px 24px; border-radius:40px; font-size:24px; font-weight:700; border:2px solid {theme['primary']}; }}
        </style></head><body>
          <div class="color-brush"></div>
          <div class="date-top"><div class="date-txt">{bn_date}</div><div class="red-curve"></div></div>
          <div class="quote-wrap">
            <div class="q-mark-top">“ <div class="red-line"></div></div>
            <div class="txt-red">{content['part1']} {content['part2']}</div>
            <div class="txt-black">{content['part3']} <span style="color:#d90429;">{content['part4']}</span></div>
            <div class="q-mark-bot"><div class="red-line"></div> ”</div>
          </div>
          <div class="author-block">
            <div class="a-row"><div class="red-sq"></div><div class="a-title">{content['author']}</div></div>
            <div class="a-sub">{content['category']}</div>
          </div>
          <div class="photo-cut"><img src="{thumb_url}"/></div>
          <div class="brand-badge">দৃষ্টিকোণ</div>
        </body></html>"""
    else:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; }}
          .full-photo {{ position:absolute; inset:0; background:url('{thumb_url}') center/cover no-repeat; opacity:0.65; }}
          .grad-shadow {{ position:absolute; inset:0; background:{theme['vid_grad']}; }}
          .top-bar {{ position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; padding:42px 55px; }}
          .date-pill {{ font-size:26px; font-weight:700; color:{theme['badge_txt']}; background:{theme['badge_bg']}; padding:8px 24px; border-radius:30px; }}
          .bottom-content {{ position:absolute; left:65px; right:65px; bottom:70px; z-index:3; }}
          .red-tag {{ display:inline-block; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:10px 28px; border-radius:12px; font-size:32px; font-weight:700; margin-bottom:24px; box-shadow:0 6px 20px rgba(0,0,0,0.4); }}
          .main-headline {{ font-size:{base_sz+4}px; font-weight:700; color:#ffffff; line-height:1.34; text-shadow:0 4px 20px rgba(0,0,0,0.8); margin-bottom:28px; }}
          .sub-footer {{ display:flex; justify-content:space-between; align-items:center; border-top:2px solid rgba(255,255,255,0.35); padding-top:18px; }}
          .src-author {{ font-size:34px; font-weight:700; color:{theme['primary']}; }}
          .share-txt {{ font-size:24px; color:#ffffff; }}
        </style></head><body>
          <div class="full-photo"></div><div class="grad-shadow"></div>
          <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="bottom-content">
            <div class="red-tag">✦ {content['category']}</div>
            <div class="main-headline">“{content['quote']}”</div>
            <div class="sub-footer"><div class="src-author">- {content['author']}</div><div class="share-txt">দৃষ্টিকোণ • Drishtykon</div></div>
          </div>
        </body></html>"""

    with open("temp_card.html", "w", encoding="utf-8") as f:
        f.write(html_code)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1080})
        await page.goto(f"file://{os.path.abspath('temp_card.html')}", wait_until="networkidle")
        await page.wait_for_timeout(1200)
        await page.screenshot(path=output_img)
        await browser.close()
    return output_img

# ==========================================
# ৮. আপনার ভয়েস স্যাম্পল (my_voice.wav) হুবহু ক্লোনিং ইঞ্জিন
# ==========================================
def get_speaker_f0_and_eq(wav_path):
    if not os.path.exists(wav_path):
        return 135.0
    try:
        subprocess.run(["ffmpeg", "-y", "-i", wav_path, "-ac", "1", "-ar", "16000", "ref_16k.wav"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        with wave.open("ref_16k.wav", "rb") as wf:
            raw = wf.readframes(wf.getnframes())
            sig = np.frombuffer(raw, dtype=np.int16).astype(np.float32)
        if len(sig) < 1600:
            return 135.0
        f0_list = []
        frame_len = 1024
        for start in range(0, min(len(sig) - frame_len, 16000 * 10), frame_len):
            chunk = sig[start:start + frame_len]
            if np.max(np.abs(chunk)) < 500:
                continue
            corr = np.correlate(chunk, chunk, mode='full')[frame_len - 1:]
            min_lag, max_lag = int(16000 / 300), int(16000 / 75)
            peak_lag = min_lag + np.argmax(corr[min_lag:max_lag])
            f0_list.append(16000.0 / peak_lag)
        if f0_list:
            return float(np.median(f0_list))
    except Exception as e:
        print(f"F0 analysis note: {e}")
    return 135.0

async def clone_my_exact_voice(script_text, final_voice_path="voice.mp3"):
    if ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID:
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
            headers = {"Accept": "audio/mpeg", "Content-Type": "application/json", "xi-api-key": ELEVENLABS_API_KEY}
            payload = {
                "text": script_text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.50, "similarity_boost": 0.95, "style": 0.35, "use_speaker_boost": True}
            }
            r = requests.post(url, json=payload, headers=headers, timeout=45)
            if r.status_code == 200 and len(r.content) > 5000:
                with open(final_voice_path, "wb") as f:
                    f.write(r.content)
                print("ElevenLabs Exact Voice Clone Generated!")
                return final_voice_path
        except Exception as e:
            print(f"ElevenLabs warning: {e}")

    clean_text = script_text.replace("।", "। ... ").replace(",", " ... ")
    comm = edge_tts.Communicate(clean_text, "bn-BD-PradeepNeural", rate="-4%", pitch="+0Hz")
    await comm.save("source_bn.mp3")

    cloned_ok = False

    if os.path.exists(MY_VOICE_SAMPLE):
        from gradio_client import Client, handle_file
        cloning_spaces = [
            ("Plachta/Seed-VC", "/predict"),
            ("IliaZenkov/FreeVC", "/predict"),
            ("myshell-ai/OpenVoiceV2", "/predict")
        ]
        for sp_name, api_ep in cloning_spaces:
            try:
                print(f"Cloning exact voice timbre from '{MY_VOICE_SAMPLE}' via {sp_name}...")
                client = Client(sp_name)
                if "Seed-VC" in sp_name:
                    res = client.predict(handle_file("source_bn.mp3"), handle_file(MY_VOICE_SAMPLE), True, 1.0, api_name=api_ep)
                else:
                    res = client.predict(handle_file("source_bn.mp3"), handle_file(MY_VOICE_SAMPLE), api_name=api_ep)
                out_f = res[0] if isinstance(res, (list, tuple)) else res
                if out_f and os.path.exists(str(out_f)):
                    shutil.copy(str(out_f), "cloned_raw.mp3")
                    cloned_ok = True
                    print(f"Voice successfully cloned via {sp_name}!")
                    break
            except Exception as e:
                print(f"Cloud cloner {sp_name} note: {e}")

    src_audio = "cloned_raw.mp3" if cloned_ok else "source_bn.mp3"

    my_f0 = get_speaker_f0_and_eq(MY_VOICE_SAMPLE)
    base_f0 = get_speaker_f0_and_eq(src_audio)
    pitch_ratio = max(0.85, min(1.15, my_f0 / base_f0 if base_f0 > 0 else 0.95))

    target_sr = int(44100 * pitch_ratio)
    tempo_fix = 1.0 / pitch_ratio
    exact_match_filter = (
        f"asetrate={target_sr},aresample=44100,atempo={tempo_fix:.4f},"
        "equalizer=f=135:width_type=o:width=2:g=4.5,"
        "equalizer=f=420:width_type=o:width=2:g=2.5,"
        "equalizer=f=3300:width_type=o:width=2:g=-3.5,"
        "acompressor=threshold=-16dB:ratio=3:attack=12:release=140:makeup=2.2"
    )
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", src_audio,
            "-af", exact_match_filter,
            "-ar", "44100", final_voice_path
        ], check=True)
    except Exception:
        shutil.copy(src_audio, final_voice_path)

    return final_voice_path

# ==========================================
# ৯. উজ্জ্বল ভিডিও ইফেক্ট, ১ বার টেক্সট ও হালকা মিষ্টি মিউজিকসহ রিলস রেন্ডারার
# ==========================================
async def render_reel_layers(content, theme, font_obj, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""
    f_css = font_obj["css"]
    v_sz = font_obj["v_size"] + random.randint(-2, 4)

    font_Import = "<link href='https://fonts.googleapis.com/css2?family=Atma:wght@600;700&family=Galada&family=Hind+Siliguri:wght@500;600;700&family=Mina:wght@700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ width:1080px; height:1920px; background:{theme['bg']}; position:relative; overflow:hidden; }}
      .photo {{ width:100%; height:100%; background:url('{bg_url}') center/cover no-repeat; opacity:0.65; filter:saturate(1.35) contrast(1.1); }}
      .grad {{ position:absolute; inset:0; background:{theme['vid_grad']}; }}
    </style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""

    ov_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{
        width:1080px; height:1920px; background:transparent;
        font-family:{f_css}; color:#fff;
        display:flex; flex-direction:column; justify-content:space-between;
        padding:95px 70px 150px 70px;
      }}
      .top-row {{ display:flex; justify-content:space-between; align-items:center; }}
      .cat-badge {{
        background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:12px 36px; border-radius:40px;
        font-size:32px; font-weight:700; box-shadow:0 8px 25px rgba(0,0,0,0.45);
      }}
      .center-card {{
        background:rgba(0, 0, 0, 0.48); border:3px solid {theme['primary']};
        border-radius:36px; padding:55px 45px; text-align:center;
        box-shadow:0 25px 60px rgba(0,0,0,0.6); backdrop-filter:blur(10px);
      }}
      .circle-frame {{
        width:210px; height:210px; border-radius:50%; overflow:hidden;
        border:5px solid {theme['primary']}; margin:0 auto 32px auto; box-shadow:0 12px 30px rgba(0,0,0,0.5);
      }}
      .circle-frame img {{ width:100%; height:100%; object-fit:cover; }}
      .single-quote {{
        font-size:{v_sz}px; font-weight:700; color:{theme['secondary']}; line-height:1.42;
        text-shadow:0 4px 16px rgba(0,0,0,0.8);
      }}
      .highlight {{ color:{theme['primary']}; }}
      .bar {{ width:320px; height:5px; background:{theme['accent']}; margin:30px auto; border-radius:4px; }}
      .a-name {{ font-size:42px; font-weight:700; color:{theme['primary']}; }}
      .a-role {{ font-size:28px; color:#f0f0f0; margin-top:6px; }}
    </style></head><body>
      <div class="top-row">
        <div class="cat-badge">✦ {content['category']}</div>
        {DRISHTYKON_EYE_SVG}
      </div>
      <div class="center-card">
        <div class="circle-frame"><img src="{bg_url}"/></div>
        <div class="single-quote">
          “<span class="highlight">{content['part1']} {content['part2']}</span> {content['part3']} {content['part4']}”
        </div>
        <div class="bar"></div>
        <div class="a-name">- {content['author']}</div>
        <div class="a-role">{content['role']}</div>
      </div>
      <div style="height:50px;"></div>
    </body></html>"""

    orbs_html = "".join([
        f'<div style="position:absolute; left:{random.randint(3,94)}%; top:{random.randint(3,94)}%; '
        f'width:{random.randint(14,42)}px; height:{random.randint(14,42)}px; border-radius:50%; '
        f'background:{random.choice([theme["primary"], theme["accent"], "#ffffff"])}; '
        f'opacity:{random.uniform(0.22,0.55):.2f}; filter:blur(4px); box-shadow:0 0 18px {theme["orb_col"]};"></div>'
        for _ in range(40)
    ])
    part_html = f"""<!DOCTYPE html><html><body style="width:1080px;height:1920px;background:transparent;margin:0;overflow:hidden;">{orbs_html}</body></html>"""

    with open("v_bg.html", "w", encoding="utf-8") as f: f.write(bg_html)
    with open("v_ov.html", "w", encoding="utf-8") as f: f.write(ov_html)
    with open("v_part.html", "w", encoding="utf-8") as f: f.write(part_html)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath('v_bg.html')}", wait_until="networkidle")
        await page.screenshot(path="v_bg.png")
        await page.goto(f"file://{os.path.abspath('v_ov.html')}", wait_until="networkidle")
        await page.screenshot(path="v_ov.png", omit_background=True)
        await page.goto(f"file://{os.path.abspath('v_part.html')}", wait_until="networkidle")
        await page.screenshot(path="v_part.png", omit_background=True)
        await browser.close()

def generate_soft_melodic_music(filename, duration_sec):
    sample_rate = 44100
    t = np.linspace(0, duration_sec, int(sample_rate * duration_sec), endpoint=False)
    chords = [
        (261.63, 329.63, 392.00, 493.88),
        (220.00, 261.63, 329.63, 392.00),
        (174.61, 220.00, 261.63, 349.23),
        (196.00, 246.94, 293.66, 392.00)
    ]
    audio = np.zeros_like(t)
    seg_len = duration_sec / len(chords)
    for idx, (f1, f2, f3, f4) in enumerate(chords):
        mask = (t >= idx * seg_len) & (t < (idx + 1) * seg_len)
        lt = t[mask] - idx * seg_len
        env = np.sin(np.pi * lt / seg_len) ** 0.5
        wave_seg = (
            np.sin(2 * np.pi * f1 * lt) * 0.30 +
            np.sin(2 * np.pi * f2 * lt) * 0.25 +
            np.sin(2 * np.pi * f3 * lt) * 0.20 +
            np.sin(2 * np.pi * f4 * lt) * 0.12
        ) * env
        audio[mask] = wave_seg

    fade_in = np.minimum(1.0, t / 1.5)
    fade_out = np.minimum(1.0, (duration_sec - t) / 1.5)
    audio = audio * fade_in * fade_out * 2400.0
    pcm = np.clip(audio, -32767, 32767).astype(np.int16)

    with wave.open(filename, 'w') as wf:
        wf.setparams((1, 2, sample_rate, len(pcm), 'NONE', 'not compressed'))
        wf.writeframes(pcm.tobytes())

async def build_alive_bengali_reel(content, theme, font_obj, bg_img_path, output_mp4="reel_video.mp4"):
    await render_reel_layers(content, theme, font_obj, bg_img_path)
    await clone_my_exact_voice(content["voice_script"], "voice.mp3")

    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"], capture_output=True, text=True)
    duration = max(9.0, float(probe.stdout.strip()) + 2.2) if probe.stdout.strip() else 13.0
    generate_soft_melodic_music("ambient.wav", duration)

    filter_complex = (
        f"[0:v]scale=1380:2450,zoompan=z='min(zoom+0.00065,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25[bg];"
        f"[bg][2:v]overlay=x='sin(t*1.4)*30':y='mod(t*55,1920)-960'[bg_fx];"
        f"[bg_fx][1:v]overlay=0:0[vid_ov];"
        f"[3:a]adelay=500|500,volume=1.75[v_aud];[4:a]volume=0.14[m_aud];"
        f"[v_aud][m_aud]amix=inputs=2:duration=longest,asplit=2[a_wave][a_out];"
        f"[a_wave]showwaves=s=660x90:mode=cline:rate=25:colors={theme['wave_col']},format=yuva420p[waves];"
        f"[vid_ov][waves]overlay=(W-w)/2:1710[v_wave];"
        f"color=c={theme['primary']}:s=1080x16:d={duration:.2f}[bar];"
        f"[v_wave][bar]overlay=x='-W+(W*t/{duration:.2f})':y=1904:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_bg.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_part.png",
        "-i", "voice.mp3", "-i", "ambient.wav",
        "-filter_complex", filter_complex, "-map", "[v_final]", "-map", "[a_out]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", output_mp4
    ]
    subprocess.run(cmd, check=True)
    return output_mp4

# ==========================================
# ১০. ফেসবুক পাবলিশার
# ==========================================
def post_photo_to_facebook(image_path, caption_text):
    time.sleep(random.randint(10, 25))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    for _ in range(2):
        try:
            with open(image_path, "rb") as img_f:
                resp = requests.post(url, data={"caption": caption_text, "access_token": FB_ACCESS_TOKEN}, files={"source": img_f}, timeout=90)
            if resp.status_code == 200:
                print("Photo posted successfully!")
                return
        except Exception as e:
            print(f"Photo upload retry: {e}")
        time.sleep(5)
    resp.raise_for_status()

def post_video_to_facebook(video_path, description_text):
    time.sleep(random.randint(10, 25))
    endpoints = [
        f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos"
    ]
    for url in endpoints:
        try:
            with open(video_path, "rb") as vid_f:
                resp = requests.post(url, data={"description": description_text, "access_token": FB_ACCESS_TOKEN}, files={"source": vid_f}, timeout=240)
            if resp.status_code == 200:
                print("Video posted successfully!")
                return
        except Exception as e:
            print(f"Video upload retry: {e}")
        time.sleep(5)
    resp.raise_for_status()

# ==========================================
# ১১. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    cat_idx = (state.get("cat_index", 0) + random.randint(1, len(CATEGORIES) - 1)) % len(CATEGORIES)
    style_idx = (state.get("style_index", 0) + random.randint(1, 5)) % 6
    theme_idx = (state.get("theme_index", 0) + random.randint(1, len(VIBRANT_THEMES) - 1)) % len(VIBRANT_THEMES)
    font_obj = random.choice(BENGALI_FONTS)
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    theme_obj = VIBRANT_THEMES[theme_idx]

    print(f"Mode: {post_type.upper()} | Category: {category_obj['name']} | Theme: {theme_obj['name']} | Font: {font_obj['name']}")

    content = generate_unique_content(category_obj, history)
    save_to_history(content["quote"])

    full_caption = f"{content['caption']} ✨\n\n❝ {content['quote']} ❞\n- {content['author']} ({content['role']})\n\n#দৃষ্টিকোণ #Drishtykon #সংসার #ভালোবাসা #জীবনবোধ"

    if post_type == "photo":
        thumb_path = download_relevant_image(content["img_keyword"], "thumb.jpg", 900, 900)
        img_out = await render_photocard(content, style_idx, theme_obj, font_obj, thumb_path)
        post_photo_to_facebook(img_out, full_caption)
        next_type = "video"
    else:
        bg_path = download_relevant_image(content["img_keyword"], "video_bg.jpg", 1080, 1920)
        vid_out = await build_alive_bengali_reel(content, theme_obj, font_obj, bg_path)
        post_video_to_facebook(vid_out, full_caption)
        next_type = "photo"

    save_state({
        "post_type": next_type,
        "cat_index": cat_idx,
        "style_index": style_idx,
        "theme_index": theme_idx
    })
    print("Workflow completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
