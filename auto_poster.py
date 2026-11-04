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
# ৩. সব ক্যাটাগরি (স্বামী-স্ত্রী, সংসার, কুরআন, হাদিস ও মনীষীদের বাণী)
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
    text = re
