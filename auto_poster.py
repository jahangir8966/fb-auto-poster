import os
import re
import json
import time
import math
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
# ১. কনফিগারেশন ও ক্রেডেনশিয়াল
# ==========================================
FB_PAGE_ID = (os.getenv("FB_PAGE_ID") or "").strip() or "1016136271582008"
FB_ACCESS_TOKEN = (os.getenv("FB_ACCESS_TOKEN") or "").strip() or (
    "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"
)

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
        "vid_grad": "linear-gradient(180deg, rgba(106,5,114,0.62) 0%, rgba(171,20,128,0.42) 50%, rgba(40,0,50,0.88) 100%)",
        "primary": "#ffea00", "secondary": "#ffffff", "accent": "#00f5d4", "badge_bg": "#ffea00", "badge_txt": "#3b0044",
        "wave_col": "yellow|cyan", "bar_col": "yellow", "orb_col": "#ffea00"
    },
    {
        "name": "Vibrant Ocean & Coral",
        "bg": "linear-gradient(135deg, #0052d4 0%, #4364f7 50%, #6fb1fc 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(0,50,140,0.62) 0%, rgba(20,80,180,0.42) 50%, rgba(0,25,75,0.88) 100%)",
        "primary": "#ffbe0b", "secondary": "#ffffff", "accent": "#ff006e", "badge_bg": "#ff006e", "badge_txt": "#ffffff",
        "wave_col": "gold|white", "bar_col": "gold", "orb_col": "#00f5d4"
    },
    {
        "name": "Lush Emerald & Lime",
        "bg": "linear-gradient(135deg, #004b23 0%, #007200 55%, #38b000 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(0,65,30,0.62) 0%, rgba(0,100,45,0.42) 50%, rgba(0,35,15,0.88) 100%)",
        "primary": "#ffff3f", "secondary": "#ffffff", "accent": "#70e000", "badge_bg": "#ffff3f", "badge_txt": "#003515",
        "wave_col": "yellow|lime", "bar_col": "yellow", "orb_col": "#ffff3f"
    },
    {
        "name": "Fiery Sunset & Crimson",
        "bg": "linear-gradient(135deg, #800f2f 0%, #c9184a 50%, #ff758f 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(128,15,47,0.62) 0%, rgba(180,20,60,0.42) 50%, rgba(65,5,22,0.88) 100%)",
        "primary": "#ffee32", "secondary": "#ffffff", "accent": "#ff9e00", "badge_bg": "#ffee32", "badge_txt": "#590d22",
        "wave_col": "gold|orange", "bar_col": "gold", "orb_col": "#ffee32"
    },
    {
        "name": "Royal Violet & Cyan",
        "bg": "linear-gradient(135deg, #240046 0%, #5a189a 50%, #9d4edd 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(45,0,85,0.62) 0%, rgba(90,24,154,0.42) 50%, rgba(25,0,50,0.88) 100%)",
        "primary": "#00f5d4", "secondary": "#ffffff", "accent": "#ffbe0b", "badge_bg": "#00f5d4", "badge_txt": "#10002b",
        "wave_col": "cyan|yellow", "bar_col": "cyan", "orb_col": "#00f5d4"
    },
    {
        "name": "Golden Tangerine & Deep Red",
        "bg": "linear-gradient(135deg, #7f1d1d 0%, #b91c1c 45%, #ea580c 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(120,20,10,0.62) 0%, rgba(185,35,15,0.42) 50%, rgba(60,10,5,0.88) 100%)",
        "primary": "#fde047", "secondary": "#ffffff", "accent": "#38bdf8", "badge_bg": "#fde047", "badge_txt": "#450a0a",
        "wave_col": "yellow|white", "bar_col": "yellow", "orb_col": "#fde047"
    },
    {
        "name": "Turquoise Lagoon & Gold",
        "bg": "linear-gradient(135deg, #003554 0%, #006494 50%, #00a6fb 100%)",
        "vid_grad": "linear-gradient(180deg, rgba(0,53,84,0.62) 0%, rgba(0,100,148,0.42) 50%, rgba(0,30,50,0.88) 100%)",
        "primary": "#ffd166", "secondary": "#ffffff", "accent": "#06d6a0", "badge_bg": "#ffd166", "badge_txt": "#00253b",
        "wave_col": "gold|cyan", "bar_col": "gold", "orb_col": "#ffd166"
    }
]

# ==========================================
# ৩. ক্যাটাগরি ব্যাংক ও টপিকভিত্তিক ডাইনামিক হ্যাশট্যাগ পুল
# ==========================================
CATEGORIES = [
    {
        "name": "স্বামীর প্রতি স্ত্রীর দায়িত্ব",
        "prompt_hint": "স্বামীর প্রতি স্ত্রীর ভালোবাসা, সম্মান, মানসিক প্রশান্তি ও সহযোগিতা নিয়ে হৃদয়ছোঁয়া বাণী",
        "sub_topics": ["স্বামীর পরিশ্রমের কদর", "বিপদে স্বামীর পাশে থাকা", "স্বামীর সম্মান ও আমানত রক্ষা", "মিষ্টি কথায় ক্লান্তি দূর করা", "অল্পে তুষ্ট থেকে সংসার গড়া", "স্বামীর জন্য দোয়া করা"],
        "img_keywords": ["happy peaceful home lantern light", "two cups of tea warm sunset", "blooming roses sunlight garden"],
        "hashtags": ["#স্বামী_স্ত্রী", "#উত্তম_স্ত্রী", "#দাম্পত্য_জীবন", "#ভালোবাসার_সংসার", "#স্বামীর_সম্মান", "#সুখী_পরিবার", "#হালাল_ভালোবাসা"]
    },
    {
        "name": "স্ত্রীর প্রতি স্বামীর দায়িত্ব",
        "prompt_hint": "স্ত্রীর প্রতি স্বামীর ভালোবাসা, সম্মান, যত্ন, ধৈর্য ও অধিকার আদায় নিয়ে হৃদয়ছোঁয়া বাণী",
        "sub_topics": ["স্ত্রীর ত্যাগের মূল্যায়ন", "স্ত্রীর সাথে নরম ও সুন্দর আচরণ", "স্ত্রীর মানসিক যত্ন ও সময় দেওয়া", "স্ত্রীর ভুলগুলো ক্ষমা সুন্দর দৃষ্টিতে দেখা", "স্ত্রীর মুখে হাসি ফোটানো", "ভালোবাসা ও বিশ্বস্ততা"],
        "img_keywords": ["beautiful flowers in vase warm light", "sunset over calm lake aesthetic", "cozy home window golden hour"],
        "hashtags": ["#স্ত্রীর_মর্যাদা", "#দায়িত্বশীল_স্বামী", "#স্বামী_স্ত্রীর_ভালোবাসা", "#সুখী_দাম্পত্য", "#নারীর_সম্মান", "#ভালোবাসা_ও_যত্ন", "#আদর্শ_স্বামী"]
    },
    {
        "name": "সংসারের প্রতি দায়িত্ব ও কর্তব্য",
        "prompt_hint": "সুখী পরিবার গঠনে স্বামী-স্ত্রী ও পরিবারের প্রতিটি সদস্যের পারস্পরিক দায়িত্ব ও সমঝোতা নিয়ে বাণী",
        "sub_topics": ["ইগো বা জেদ বিসর্জন দেওয়া", "একে অপরের ভুল গোপন রাখা", "বাবা-মা ও পরিবারের সেবা", "সন্তানকে আদর্শ শিক্ষা দেওয়া", "রাগের সময় নীরব থাকা", "পারস্পরিক শ্রদ্ধা ও বিশ্বাস"],
        "img_keywords": ["warm family home garden sunlight", "green tree strong roots sunrise", "peaceful river valley morning"],
        "hashtags": ["#সুখী_সংসার", "#পারিবারিক_বন্ধন", "#সংসারের_নিয়ম", "#সমঝোতা", "#পরিবার_ও_ভালোবাসা", "#বাবা_মা", "#শান্তির_নীড়"]
    },
    {
        "name": "সংসারে বরকত ও উন্নতির উপায়",
        "prompt_hint": "সংসারে সুখ, সমৃদ্ধি, রিজিকের বরকত এবং আর্থিক ও মানসিক উন্নতি আনার ইসলামিক উপায় নিয়ে বাণী",
        "sub_topics": ["হালাল উপার্জন ও অপচয় রোধ", "সকালবেলা কাজের বরকত", "কৃতজ্ঞতা ও শুকরিয়া আদায়", "পারিবারিক পরামর্শ ও সঞ্চয়", "ঘরে সালাম ও দোয়ার অভ্যাস", "মেহমানদারী ও দানশীলতা"],
        "img_keywords": ["golden wheat field bright sunrise", "coins and growing plant sunlight", "islamic lantern glowing prosperity"],
        "hashtags": ["#সংসারে_বরকত", "#রিজিক_বৃদ্ধির_আমল", "#হালাল_উপার্জন", "#সচ্ছলতা", "#শুকরিয়া", "#জীবনে_উন্নতি", "#বরকতময়_জীবন"]
    },
    {
        "name": "পবিত্র কুরআনের বাণী",
        "prompt_hint": "পবিত্র কুরআনের একটি হৃদয়ছোঁয়া আয়াতের সরল বাংলা অনুবাদ",
        "sub_topics": ["রিজিক ও তাওয়াক্কুল", "ক্ষমা ও দয়া", "কষ্টের পর স্বস্তি", "সৎকর্মের পুরস্কার", "পিতামাতার প্রতি কর্তব্য", "মানসিক প্রশান্তি"],
        "img_keywords": ["islamic mosque colorful sunset", "open quran glowing golden light", "peaceful desert night stars"],
        "hashtags": ["#আল_কুরআন", "#কুরআনের_আলো", "#তাওয়াক্কুল", "#ইসলামিক_বাণী", "#রবের_রহমত", "#মানসিক_প্রশান্তি", "#দ্বীনের_কথা"]
    },
    {
        "name": "সহীহ হাদিসের শিক্ষা",
        "prompt_hint": "রাসূলুল্লাহ (সা.)-এর একটি সহীহ হাদিসের সরল বাংলা মূলভাব",
        "sub_topics": ["আল্লাহর ওপর ভরসা", "নরম আচরণ", "প্রতিবেশীর অধিকার", "হালাল উপার্জন", "অহংকার বর্জন", "রাগ নিয়ন্ত্রণ"],
        "img_keywords": ["madinah green dome vibrant sky", "arabic lantern warm light", "peaceful olive tree sunlight"],
        "hashtags": ["#সহীহ_হাদিস", "#রাসূলের_বাণী", "#সুন্নাহ", "#উত্তম_চরিত্র", "#ইসলামিক_শিক্ষা", "#হাদিস_শরীফ", "#আখলাক"]
    },
    {
        "name": "নবী-রাসুল ও সাহাবীদের উক্তি",
        "prompt_hint": "হযরত মুহাম্মদ (সা.), হযরত আলী (রা.), হযরত উমর (রা.) বা আবু বকর (রা.)-এর অমূল্য বাণী",
        "sub_topics": ["প্রজ্ঞা ও জ্ঞান", "সাহস ও সত্য", "বন্ধুত্ব ও বিশ্বাস", "সময়ের মূল্য", "নীরবতার শক্তি", "বিপদে ধৈর্য"],
        "img_keywords": ["old vintage book and candle", "desert caravan dramatic sunset", "ancient archway golden sunlight"],
        "hashtags": ["#সাহাবীদের_বাণী", "#হযরত_আলী", "#হযরত_উমর", "#ইসলামের_ইতিহাস", "#প্রজ্ঞা", "#সত্যের_পথ", "#ধৈর্য"]
    },
    {
        "name": "মনীষী ও বিশ্বনেতাদের উক্তি",
        "prompt_hint": "ইমাম গাজ্জালী, রুমি, শেখ সাদী, এ পি জে আব্দুল কালাম বা রবীন্দ্রনাথ ঠাকুরের বিখ্যাত বাংলা উক্তি",
        "sub_topics": ["স্বপ্ন ও সাফল্য", "পরিশ্রম ও দক্ষতা", "আত্মার পরিশুদ্ধি", "সততা ও নেতৃত্ব", "জীবন দর্শন", "ব্যর্থতা থেকে শিক্ষা"],
        "img_keywords": ["mountain peak climber bright sunrise", "vintage compass on map", "lone tree in vibrant green field"],
        "hashtags": ["#মনীষীদের_বাণী", "#বিখ্যাত_উক্তি", "#অনুপ্রেরণা", "#সাফল্যের_গল্প", "#জীবনবোধ", "#বাস্তব_কথা", "#আত্মউন্নয়ন"]
    }
]

RAW_BACKUP_QUOTES = [
    ("স্বামীর প্রতি স্ত্রীর দায়িত্ব", "একজন বুদ্ধিমতী স্ত্রী স্বামীর সামর্থ্যকে সম্মান করে এবং তার অল্প উপার্জনেও সংসারে জান্নাতের সুখ ফুটিয়ে তোলে।", "ইমাম গাজ্জালী (রহ.)", "ইসলামিক দার্শনিক", "অতিরিক্ত আবদার সংসারে", "অশান্তি ডেকে আনে", "অল্পে তুষ্ট থাকাই", "সুখী সংসারের মূলমন্ত্র", "সংসারের সুখ অট্টালিকায় থাকে না, থাকে পরস্পরের প্রতি শ্রদ্ধা ও অল্পে তুষ্ট থাকার মানসিকতায়।", "happy home lantern warm light"),
    ("স্ত্রীর প্রতি স্বামীর দায়িত্ব", "স্ত্রীকে কখনো অবহেলা করো না, কারণ সে নিজের বাবা-মায়ের ঘর ছেড়ে শুধু তোমার বিশ্বাসের ওপর ভর করে এসেছে।", "হযরত আলী (রা.)", "ইসলামের চতুর্থ খলিফা", "স্ত্রীর ওপর কঠোর হওয়া", "পুরুষত্বের পরিচয় নয়", "তাকে আগলে রাখাই", "প্রকৃত ভালোবাসা", "একজন নারীর সবচেয়ে বড় আশ্রয় তার স্বামীর ভালোবাসা ও সম্মান। তাকে কখনো অসম্মান করবেন না।", "blooming red rose morning sunlight"),
    ("সংসারের প্রতি দায়িত্ব ও কর্তব্য", "সংসার টিকে থাকে ক্ষমা ও সমঝোতার ওপর; যেখানে স্বামী-স্ত্রী একে অপরের ভুল ঢেকে রাখে, সেখানেই সুখ বাসা বাঁধে।", "মাওলানা জালালউদ্দিন রুমি", "প্রখ্যাত সুফি সাধক", "জেদ ও অহংকার", "সম্পর্ক ভেঙে দেয়", "একটু ছাড় ও ভালোবাসা", "সংসারকে করে মধুর", "প্রিয় মানুষের সাথে তর্কে জেতার চেয়ে সম্পর্কটা সুন্দর রাখা অনেক বেশি জরুরি।", "two cups of coffee sunset window"),
    ("সংসারে বরকত ও উন্নতির উপায়", "যে ঘরে প্রতিদিন সালামের প্রচলন থাকে, হালাল খাবার খাওয়া হয় এবং অপচয় করা হয় না, সে ঘরে আল্লাহর বরকত নেমে আসে।", "সহীহ হাদিসের শিক্ষা", "নববী জীবনাদর্শ", "অপচয় ও অকৃতজ্ঞতা", "বরকত নষ্ট করে", "সততা ও শুকরিয়ায় আসে", "সংসারের প্রকৃত উন্নতি", "সংসারে বরকত আনতে হলে হালাল রিজিক ও আল্লাহর প্রতি শুকরিয়ার কোনো বিকল্প নেই।", "golden wheat field bright sunrise"),
    ("পবিত্র কুরআনের বাণী", "তোমরা আল্লাহর রহমত থেকে কখনো নিরাশ হয়ো না, নিশ্চয়ই আল্লাহ সমস্ত গুনাহ ক্ষমা করে দেন।", "সূরা যুমার: ৫৩", "পবিত্র আল কুরআন", "মানুষ ভুল করে", "হতাশ হয়ে পড়ে", "আল্লাহর ক্ষমার দরজা", "সবসময় খোলা থাকে", "জীবনের যেকোনো পরিস্থিতিতে হতাশ না হয়ে মহান রবের দিকে ফিরে আসাই মুমিনের পরিচয়।", "islamic mosque colorful sunset"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "সাফল্যের মূল রহস্য হলো যখন চারপাশের সবাই হাল ছেড়ে দেয়, তখনো নিজের লক্ষ্যে অবিচল থেকে চেষ্টা চালিয়ে যাওয়া।", "এ পি জে আব্দুল কালাম", "বিজ্ঞানী ও দার্শনিক", "বাধা দেখলে অনেকেই", "থেমে যেতে চায়", "ধৈর্য ধরে টিকে থাকলেই", "ধরা দেয় বিজয়", "প্রতিটি বড় অর্জনের পেছনে থাকে অসংখ্য নির্ঘুম রাত ও হাল না ছাড়ার গল্প।", "mountain peak climber bright sunrise")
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
    return {"post_type": "photo", "cat_index": 0, "style_index": 0, "theme_index": 0, "music_index": 0, "v_style_index": 0}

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
    sensitive_map = {
        "হত্যা": "হ/ত্যা", "খুন": "খু/ন", "আত্মহত্যা": "আত্মহ/ত্যা",
        "ধর্ষণ": "ধ/র্ষণ", "রক্তপাত": "রক্ত/পাত", "সন্ত্রাস": "স/ন্ত্রাস", "যুদ্ধ": "যু/দ্ধ"
    }
    for word, safe_word in sensitive_map.items():
        text = text.replace(word, safe_word)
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
# ৫. এআই কনটেন্ট জেনারেটর (আলাদা ক্যাপশন ও টপিকভিত্তিক হ্যাশট্যাগসহ)
# ==========================================
def build_topic_hashtags(category_obj, sub_topic, ai_tags=None):
    base_pool = list(category_obj.get("hashtags", []))
    topic_tag = "#" + re.sub(r'[^\u0980-\u09FFa-zA-Z0-9]+', '_', sub_topic).strip('_')
    selected = [topic_tag] + random.sample(base_pool, min(4, len(base_pool)))
    if ai_tags and isinstance(ai_tags, list):
        for t in ai_tags[:2]:
            clean_t = "#" + re.sub(r'[^\u0980-\u09FFa-zA-Z0-9]+', '_', str(t)).strip('_')
            if len(clean_t) > 2 and clean_t not in selected:
                selected.append(clean_t)
    selected.append("#দৃষ্টিকোণ")
    return " ".join(selected[:6])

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
১. সম্পূর্ণ নতুন, বাস্তবমুখী ও হৃদয়ছোঁয়া একটি বাংলা বাণী বা উপদেশ (`quote`) লিখবে (১২ থেকে ২২ শব্দের মধ্যে)।
২. সাবধান, এই পুরনো কথাগুলো ভুলেও দেওয়া যাবে না: "{avoid_str}"
৩. `caption` হবে ফটোকার্ডের লেখার বাইরে ২ লাইনের একটি সংক্ষিপ্ত জীবনমুখী শিক্ষা বা অনুভূতি (ফটোকার্ডের মূল বাণীটি `caption`-এ হুবহু কপি করবে না)।

শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দাও:
{{
  "quote": "মূল বাংলা উক্তি বা বাণী (১২ থেকে ২২ শব্দের মধ্যে)",
  "author": "বক্তার নাম বা সূত্র (বাংলায়)",
  "role": "বক্তার পরিচয় বা বিষয়সূত্র (বাংলায়)",
  "box1_top": "১ম বক্সের ছোট লাইন (৩ শব্দ)",
  "box1_bold": "১ম বক্সের বোল্ড শব্দ (২ শব্দ)",
  "box2_top": "২য় বক্সের ছোট লাইন (৩ শব্দ)",
  "box2_bold": "২য় বক্সের বোল্ড শব্দ (২ শব্দ)",
  "caption": "পোস্টের টাইটেলের জন্য মূল বাণীর বাইরে ২ লাইনের প্রাসঙ্গিক হৃদয়ছোঁয়া কথা (বাণীটি পুনরায় লিখবে না)",
  "topic_tags": ["টপিক_শব্দ১", "টপিক_শব্দ২"],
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
                    cap_text = clean_bengali_text(data.get("caption", ""))
                    if cap_text == q_text or not cap_text:
                        cap_text = f"{sub_topic} নিয়ে এই চমৎকার শিক্ষাটি আমাদের সবার জীবনেই অত্যন্ত মূল্যবান।"
                    if len(q_text) > 12 and re.search(r'[\u0980-\u09FF]', q_text) and not is_duplicate(q_text, history_lines):
                        parts = split_quote_into_4_parts(q_text)
                        hashtags_str = build_topic_hashtags(category_obj, sub_topic, data.get("topic_tags"))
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
                            "caption": cap_text,
                            "hashtags": hashtags_str,
                            "img_keyword": data.get("image_english_keyword", random.choice(category_obj["img_keywords"]))
                        }
        except Exception as e:
            print(f"AI Attempt {attempt+1} warning: {e}")
            time.sleep(2)

    shuffled_backups = random.sample(RAW_BACKUP_QUOTES, len(RAW_BACKUP_QUOTES))
    for item in shuffled_backups:
        cat, q_text, auth, role, b1_t, b1_b, b2_t, b2_b, cap_txt, img_q = item
        if not is_duplicate(q_text, history_lines):
            parts = split_quote_into_4_parts(q_text)
            hashtags_str = build_topic_hashtags(category_obj, cat)
            return {
                "category": cat, "quote": q_text,
                "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                "author": auth, "role": role,
                "box1_top": b1_t, "box1_bold": b1_b,
                "box2_top": b2_t, "box2_bold": b2_b,
                "caption": cap_txt,
                "hashtags": hashtags_str,
                "img_keyword": img_q
            }

    item = random.choice(RAW_BACKUP_QUOTES)
    cat, q_text, auth, role, b1_t, b1_b, b2_t, b2_b, cap_txt, img_q = item
    parts = split_quote_into_4_parts(q_text)
    return {
        "category": cat, "quote": q_text,
        "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
        "author": auth, "role": role,
        "box1_top": b1_t, "box1_bold": b1_b,
        "box2_top": b2_t, "box2_bold": b2_b,
        "caption": cap_txt,
        "hashtags": build_topic_hashtags(category_obj, cat),
        "img_keyword": img_q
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
# ৭. ফটোকার্ড রেন্ডারার (৬টি স্টাইল, প্রতিটিতে বাণী ১ বারই থাকবে)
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
# ৮. ৭টি ভিন্ন কপিরাইট-মুক্ত স্ট্যান্ডার্ড ব্যাকগ্রাউন্ড মিউজিক জেনারেটর (No Voice)
# ==========================================
MUSIC_STYLES = [
    {
        "name": "Peaceful Acoustic Piano",
        "prog": [(261.63, 329.63, 392.00), (220.00, 261.63, 329.63), (174.61, 220.00, 261.63), (196.00, 246.94, 293.66)],
        "arp": [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 659.25, 523.25],
        "warmth": 1.0
    },
    {
        "name": "Islamic Spiritual Humming",
        "prog": [(146.83, 220.00, 293.66), (130.81, 196.00, 261.63), (116.54, 174.61, 233.08), (110.00, 164.81, 220.00)],
        "arp": [293.66, 329.63, 349.23, 440.00, 349.23, 329.63, 293.66, 261.63],
        "warmth": 1.4
    },
    {
        "name": "Morning Flute Serenity",
        "prog": [(293.66, 369.99, 440.00), (246.94, 293.66, 369.99), (196.00, 246.94, 293.66), (220.00, 277.18, 329.63)],
        "arp": [587.33, 739.99, 880.00, 739.99, 659.25, 587.33, 493.88, 587.33],
        "warmth": 0.85
    },
    {
        "name": "Emotional Strings & Harp",
        "prog": [(220.00, 261.63, 329.63), (174.61, 220.00, 261.63), (130.81, 164.81, 196.00), (196.00, 246.94, 293.66)],
        "arp": [440.00, 523.25, 659.25, 880.00, 783.99, 659.25, 523.25, 440.00],
        "warmth": 1.15
    },
    {
        "name": "Calm Nature Ambient",
        "prog": [(196.00, 246.94, 293.66), (164.81, 196.00, 246.94), (130.81, 164.81, 246.94), (146.83, 185.00, 220.00)],
        "arp": [392.00, 493.88, 587.33, 783.99, 587.33, 493.88, 440.00, 392.00],
        "warmth": 1.2
    },
    {
        "name": "Soft Santoor & Bell Melody",
        "prog": [(246.94, 293.66, 369.99), (196.00, 246.94, 293.66), (220.00, 261.63, 329.63), (185.00, 220.00, 277.18)],
        "arp": [493.88, 587.33, 739.99, 659.25, 587.33, 493.88, 440.00, 493.88],
        "warmth": 0.95
    },
    {
        "name": "Deep Meditative Horizon",
        "prog": [(130.81, 196.00, 246.94), (146.83, 220.00, 261.63), (164.81, 246.94, 329.63), (174.61, 261.63, 349.23)],
        "arp": [261.63, 329.63, 392.00, 493.88, 523.25, 493.88, 392.00, 329.63],
        "warmth": 1.3
    }
]

def generate_standard_music_track(filename, duration_sec, music_idx):
    """৭টি ভিন্ন কপিরাইট-মুক্ত সুমধুর মিউজিক ট্র্যাক তৈরি করে (কখনো কপিরাইট ক্লেইম আসবে না)"""
    sample_rate = 44100
    n_samples = int(sample_rate * duration_sec)
    t = np.linspace(0, duration_sec, n_samples, endpoint=False)

    style = MUSIC_STYLES[music_idx % len(MUSIC_STYLES)]
    print(f"Generating Copyright-Free Music Track: {style['name']}")

    audio = np.zeros_like(t)
    chords = style["prog"]
    seg_len = duration_sec / len(chords)

    # ১. ব্যাকগ্রাউন্ড ওয়ার্ম হারমোনিক প্যাড (Warm Pad Chords)
    for idx, (f1, f2, f3) in enumerate(chords):
        mask = (t >= idx * seg_len) & (t < (idx + 1) * seg_len)
        lt = t[mask] - idx * seg_len
        env = np.sin(np.pi * lt / seg_len) ** 0.45
        pad = (
            np.sin(2 * np.pi * f1 * lt) * 0.35 +
            np.sin(2 * np.pi * (f1 * 0.5) * lt) * 0.20 * style["warmth"] +
            np.sin(2 * np.pi * f2 * lt) * 0.25 +
            np.sin(2 * np.pi * f3 * lt) * 0.20
        ) * env
        audio[mask] += pad

    # ২. মিষ্টি পিয়ানো/সুরের প্লাক মেলোডি (Soft Melodic Notes) যাতে সাউন্ড ওয়েভ জীবন্তভাবে নড়ে
    arp_notes = style["arp"]
    note_dur = duration_sec / (len(arp_notes) * 2)
    for n_idx in range(len(arp_notes) * 2):
        freq = arp_notes[n_idx % len(arp_notes)]
        start_t = n_idx * note_dur
        mask = (t >= start_t) & (t < start_t + note_dur)
        lt = t[mask] - start_t
        if len(lt) == 0:
            continue
        # অ্যাকোস্টিক পিয়ানো এনভেলপ (দ্রুত শুরু হয়ে ধীরে মিলিয়ে যাওয়া)
        pluck_env = np.exp(-3.2 * lt / note_dur) * np.minimum(1.0, lt / 0.02)
        note_wave = (
            np.sin(2 * np.pi * freq * lt) * 0.32 +
            np.sin(2 * np.pi * (freq * 2.0) * lt) * 0.10 +
            np.sin(2 * np.pi * (freq * 3.0) * lt) * 0.04
        ) * pluck_env
        audio[mask] += note_wave

    # ৩. সফট ফেড-ইন ও ফেড-আউট
    fade_in = np.minimum(1.0, t / 1.2)
    fade_out = np.minimum(1.0, (duration_sec - t) / 1.5)
    audio = audio * fade_in * fade_out

    # নরমালইজ ও ১৬-বিট ওয়েভে সংরক্ষণ
    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = (audio / max_val) * 14000.0
    pcm = np.clip(audio, -32767, 32767).astype(np.int16)

    with wave.open(filename, 'w') as wf:
        wf.setparams((1, 2, sample_rate, len(pcm), 'NONE', 'not compressed'))
        wf.writeframes(pcm.tobytes())

# ==========================================
# ৯. ৬টি ভিন্ন গ্রাফিক্স লেআউটে উজ্জ্বল রিলস রেন্ডারার (১ বার টেক্সট)
# ==========================================
async def render_reel_layers(content, theme, font_obj, v_style_idx, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""
    f_css = font_obj["css"]
    v_sz = font_obj["v_size"] + random.randint(-2, 4)
    v_type = v_style_idx % 4

    font_Import = "<link href='https://fonts.googleapis.com/css2?family=Atma:wght@600;700&family=Galada&family=Hind+Siliguri:wght@500;600;700&family=Mina:wght@700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ width:1080px; height:1920px; background:{theme['bg']}; position:relative; overflow:hidden; }}
      .photo {{ width:100%; height:100%; background:url('{bg_url}') center/cover no-repeat; opacity:0.65; filter:saturate(1.35) contrast(1.1); }}
      .grad {{ position:absolute; inset:0; background:{theme['vid_grad']}; }}
    </style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""

    # ভিডিওর ভেতরের গ্রাফিক্সও প্রতিবার ভিন্ন ভিন্ন হবে (কখনো গোল ছবি, কখনো আর্চ ফ্রেম, কখনো ওয়াইড ব্যানার)
    if v_type == 0:
        inner_card = f"""
        <div style="background:rgba(0,0,0,0.52); border:3.5px solid {theme['primary']}; border-radius:40px; padding:55px 45px; text-align:center; box-shadow:0 25px 60px rgba(0,0,0,0.65); backdrop-filter:blur(12px);">
          <div style="width:220px; height:220px; border-radius:50%; overflow:hidden; border:5px solid {theme['primary']}; margin:0 auto 32px auto; box-shadow:0 12px 30px rgba(0,0,0,0.5);">
            <img src="{bg_url}" style="width:100%; height:100%; object-fit:cover;"/>
          </div>
          <div style="font-size:{v_sz}px; font-weight:700; color:{theme['secondary']}; line-height:1.42; text-shadow:0 4px 16px rgba(0,0,0,0.8);">
            “<span style="color:{theme['primary']};">{content['part1']} {content['part2']}</span> {content['part3']} {content['part4']}”
          </div>
          <div style="width:320px; height:5px; background:{theme['accent']}; margin:30px auto; border-radius:4px;"></div>
          <div style="font-size:42px; font-weight:700; color:{theme['primary']};">- {content['author']}</div>
          <div style="font-size:28px; color:#f0f0f0; margin-top:6px;">{content['role']}</div>
        </div>"""
    elif v_type == 1:
        inner_card = f"""
        <div style="background:rgba(10,14,28,0.65); border-left:10px solid {theme['primary']}; border-right:10px solid {theme['accent']}; border-radius:32px; padding:55px 48px; text-align:center; box-shadow:0 25px 60px rgba(0,0,0,0.7);">
          <div style="width:100%; height:260px; border-radius:22px; overflow:hidden; border:4px solid {theme['primary']}; margin-bottom:34px;">
            <img src="{bg_url}" style="width:100%; height:100%; object-fit:cover;"/>
          </div>
          <div style="font-size:{v_sz}px; font-weight:700; color:#ffffff; line-height:1.42;">
            “{content['part1']} <span style="color:{theme['primary']};">{content['part2']} {content['part3']}</span> {content['part4']}”
          </div>
          <div style="margin-top:32px; font-size:42px; font-weight:700; color:{theme['primary']};">— {content['author']}</div>
          <div style="font-size:28px; color:#dddddd; margin-top:4px;">{content['role']}</div>
        </div>"""
    elif v_type == 2:
        inner_card = f"""
        <div style="background:#fffdf7; color:#111; border:6px dashed {theme['primary']}; border-radius:36px; padding:55px 45px; text-align:center; box-shadow:0 25px 65px rgba(0,0,0,0.75);">
          <div style="width:200px; height:200px; border-radius:32px; transform:rotate(-3deg); overflow:hidden; border:5px solid #d90429; margin:0 auto 32px auto;">
            <img src="{bg_url}" style="width:100%; height:100%; object-fit:cover;"/>
          </div>
          <div style="font-size:{v_sz}px; font-weight:700; color:#111111; line-height:1.42;">
            <span style="color:#d90429;">“</span>{content['part1']} {content['part2']} <span style="color:#d90429;">{content['part3']} {content['part4']}</span><span style="color:#d90429;">”</span>
          </div>
          <div style="width:280px; height:4px; background:#d90429; margin:28px auto;"></div>
          <div style="font-size:40px; font-weight:700; color:#d90429;">- {content['author']}</div>
          <div style="font-size:28px; color:#333333; font-weight:600; margin-top:4px;">{content['role']}</div>
        </div>"""
    else:
        inner_card = f"""
        <div style="text-align:left; padding:20px 10px;">
          <div style="font-size:{v_sz+8}px; font-weight:700; color:{theme['primary']}; line-height:1.28; text-shadow:0 5px 18px rgba(0,0,0,0.85);">“{content['part1']}</div>
          <div style="font-size:{v_sz+4}px; font-weight:700; color:#ffffff; line-height:1.28; margin-top:8px; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part2']}</div>
          <div style="width:450px; height:7px; background:{theme['accent']}; margin:28px 0; border-radius:4px;"></div>
          <div style="font-size:{v_sz+8}px; font-weight:700; color:{theme['primary']}; line-height:1.28; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part3']}</div>
          <div style="font-size:{v_sz+4}px; font-weight:700; color:#ffffff; line-height:1.28; margin-top:8px; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part4']}”</div>
          <div style="display:flex; align-items:center; gap:24px; margin-top:42px; background:rgba(0,0,0,0.5); padding:20px 30px; border-radius:24px; border:2px solid {theme['primary']};">
            <img src="{bg_url}" style="width:120px; height:120px; border-radius:50%; object-fit:cover; border:4px solid {theme['primary']};"/>
            <div>
              <div style="font-size:40px; font-weight:700; color:{theme['primary']};">{content['author']}</div>
              <div style="font-size:28px; color:#ffffff; margin-top:4px;">{content['role']}</div>
            </div>
          </div>
        </div>"""

    ov_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{
        width:1080px; height:1920px; background:transparent;
        font-family:{f_css}; color:#fff;
        display:flex; flex-direction:column; justify-content:space-between;
        padding:95px 70px 160px 70px;
      }}
      .top-row {{ display:flex; justify-content:space-between; align-items:center; }}
      .cat-badge {{
        background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:12px 36px; border-radius:40px;
        font-size:32px; font-weight:700; box-shadow:0 8px 25px rgba(0,0,0,0.45);
      }}
    </style></head><body>
      <div class="top-row">
        <div class="cat-badge">✦ {content['category']}</div>
        {DRISHTYKON_EYE_SVG}
      </div>
      {inner_card}
      <div style="height:40px;"></div>
    </body></html>"""

    orbs_html = "".join([
        f'<div style="position:absolute; left:{random.randint(3,94)}%; top:{random.randint(3,94)}%; '
        f'width:{random.randint(14,44)}px; height:{random.randint(14,44)}px; border-radius:50%; '
        f'background:{random.choice([theme["primary"], theme["accent"], "#ffffff"])}; '
        f'opacity:{random.uniform(0.25,0.58):.2f}; filter:blur(4px); box-shadow:0 0 18px {theme["orb_col"]};"></div>'
        for _ in range(42)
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

async def build_musical_bengali_reel(content, theme, font_obj, v_style_idx, music_idx, bg_img_path, output_mp4="reel_video.mp4"):
    await render_reel_layers(content, theme, font_obj, v_style_idx, bg_img_path)

    # রিলস মনিটাইজেশন ও ওয়াচ-টাইমের জন্য আদর্শ দৈর্ঘ্য (১১ থেকে ১৪ সেকেন্ড)
    duration = round(random.uniform(11.0, 14.0), 2)
    generate_standard_music_track("music.wav", duration, music_idx)

    filter_complex = (
        f"[0:v]scale=1380:2450,zoompan=z='min(zoom+0.00065,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25[bg];"
        f"[bg][2:v]overlay=x='sin(t*1.4)*30':y='mod(t*55,1920)-960'[bg_fx];"
        f"[bg_fx][1:v]overlay=0:0[vid_ov];"
        f"[3:a]volume=1.4,asplit=2[a_wave][a_out];"
        f"[a_wave]showwaves=s=660x90:mode=cline:rate=25:colors={theme['wave_col']},format=yuva420p[waves];"
        f"[vid_ov][waves]overlay=(W-w)/2:1710[v_wave];"
        f"color=c={theme['bar_col']}:s=1080x16:d={duration:.2f}[bar];"
        f"[v_wave][bar]overlay=x='-W+(W*t/{duration:.2f})':y=1904:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_bg.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_part.png",
        "-i", "music.wav",
        "-filter_complex", filter_complex, "-map", "[v_final]", "-map", "[a_out]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", output_mp4
    ]
    try:
        subprocess.run(cmd, check=True)
    except Exception as e:
        print(f"Primary FFmpeg filter note ({e}), running ultra-safe fallback render...")
        fallback_filter = "[0:v][1:v]overlay=0:0[v_final]"
        fallback_cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_bg.png",
            "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
            "-i", "music.wav",
            "-filter_complex", fallback_filter, "-map", "[v_final]", "-map", "2:a",
            "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
            "-c:a", "aac", "-b:a", "128k", "-shortest", output_mp4
        ]
        subprocess.run(fallback_cmd, check=True)
    return output_mp4

# ==========================================
# ১০. ফেসবুক পাবলিশার
# ==========================================
def post_photo_to_facebook(image_path, caption_text):
    time.sleep(random.randint(5, 12))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    for attempt in range(3):
        try:
            print(f"Uploading photo to Facebook (Attempt {attempt+1})...")
            with open(image_path, "rb") as img_f:
                resp = requests.post(url, data={"caption": caption_text, "access_token": FB_ACCESS_TOKEN}, files={"source": img_f}, timeout=120)
            print("Facebook Photo API Response:", resp.status_code, resp.text)
            if resp.status_code == 200:
                return
        except Exception as e:
            print(f"Photo upload exception: {e}")
        time.sleep(6)
    raise RuntimeError("Failed to publish photo to Facebook.")

def post_video_to_facebook(video_path, description_text):
    time.sleep(random.randint(5, 12))
    endpoints = [
        f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos"
    ]
    for url in endpoints:
        for attempt in range(2):
            try:
                print(f"Uploading video to Facebook via {url} (Attempt {attempt+1})...")
                with open(video_path, "rb") as vid_f:
                    resp = requests.post(url, data={"description": description_text, "access_token": FB_ACCESS_TOKEN}, files={"source": vid_f}, timeout=300)
                print("Facebook Video API Response:", resp.status_code, resp.text)
                if resp.status_code == 200:
                    return
            except Exception as e:
                print(f"Video upload exception: {e}")
            time.sleep(8)
    raise RuntimeError("Failed to publish video to Facebook.")

# ==========================================
# ১১. মেইন রানার (সবকিছু র‍্যান্ডমাইজড)
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    cat_idx = (state.get("cat_index", 0) + random.randint(1, len(CATEGORIES) - 1)) % len(CATEGORIES)
    style_idx = (state.get("style_index", 0) + random.randint(1, 5)) % 6
    theme_idx = (state.get("theme_index", 0) + random.randint(1, len(VIBRANT_THEMES) - 1)) % len(VIBRANT_THEMES)
    music_idx = (state.get("music_index", 0) + random.randint(1, len(MUSIC_STYLES) - 1)) % len(MUSIC_STYLES)
    v_style_idx = (state.get("v_style_index", 0) + 1) % 4
    font_obj = random.choice(BENGALI_FONTS)
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    theme_obj = VIBRANT_THEMES[theme_idx]

    print(f"Mode: {post_type.upper()} | Category: {category_obj['name']} | Theme: {theme_obj['name']} | Font: {font_obj['name']}")

    content = generate_unique_content(category_obj, history)
    save_to_history(content["quote"])

    emojis = ["✨", "🌿", "🤍", "🌙", "🌸", "💫"]
    full_caption = (
        f"{content['caption']} {random.choice(emojis)}\n\n"
        f"✍️ {content['author']} ({content['category']})\n\n"
        f"{content['hashtags']}"
    )

    if post_type == "photo":
        thumb_path = download_relevant_image(content["img_keyword"], "thumb.jpg", 900, 900)
        img_out = await render_photocard(content, style_idx, theme_obj, font_obj, thumb_path)
        post_photo_to_facebook(img_out, full_caption)
        next_type = "video"
    else:
        bg_path = download_relevant_image(content["img_keyword"], "video_bg.jpg", 1080, 1920)
        vid_out = await build_musical_bengali_reel(content, theme_obj, font_obj, v_style_idx, music_idx, bg_path)
        post_video_to_facebook(vid_out, full_caption)
        next_type = "photo"

    save_state({
        "post_type": next_type,
        "cat_index": cat_idx,
        "style_index": style_idx,
        "theme_index": theme_idx,
        "music_index": music_idx,
        "v_style_index": v_style_idx
    })
    print("Workflow completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
