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
from urllib.parse import quote
from difflib import SequenceMatcher
from playwright.async_api import async_playwright
import edge_tts

# ==========================================
# ১. কনফিগারেশন ও ক্রেডেনশিয়াল (ফাঁকা সিক্রেট প্রতিরোধী)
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

# বাংলা তারিখ জেনারেটর (৫ম ও ৬ষ্ঠ ছবির মতো)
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
# ২. শতভাগ বাংলা ক্যাটাগরি ও বিশাল টপিক ব্যাংক
# ==========================================
CATEGORIES = [
    {
        "name": "পবিত্র কুরআনের বাণী",
        "prompt_hint": "পবিত্র কুরআনের একটি হৃদয়ছোঁয়া আয়াতের সরল বাংলা অনুবাদ",
        "sub_topics": ["রিজিক ও তাওয়াক্কুল", "ক্ষমা ও দয়া", "কষ্টের পর স্বস্তি", "সৎকর্মের ফল", "পিতামাতার সেবা", "ন্যায়বিচার", "কৃতজ্ঞতা", "অহংকার বর্জন", "মানসিক প্রশান্তি"],
        "img_keywords": ["islamic mosque sunset dramatic", "open quran glowing lantern", "peaceful desert night stars", "islamic architecture golden light"]
    },
    {
        "name": "সহীহ হাদিসের শিক্ষা",
        "prompt_hint": "রাসূলুল্লাহ (সা.)-এর একটি সহীহ হাদিসের সরল বাংলা মূলভাব",
        "sub_topics": ["উত্তম চরিত্র", "মুচকি হাসির সাদাকাহ", "রাগ নিয়ন্ত্রণ", "প্রতিবেশীর হক", "স্বামী-স্ত্রীর ভালোবাসা", "অন্যকে সাহায্য করা", "কথা ও কাজের মিল", "হালাল উপার্জন"],
        "img_keywords": ["madinah green dome aesthetic", "arabic lantern warm light", "peaceful olive tree sunlight", "islamic geometric art"]
    },
    {
        "name": "নবী-রাসুল ও সাহাবীদের উক্তি",
        "prompt_hint": "হযরত মুহাম্মদ (সা.), হযরত আলী (রা.), হযরত উমর (রা.), হযরত আবু বকর (রা.) বা সাহাবীদের একটি অমূল্য বাণী",
        "sub_topics": ["প্রজ্ঞা ও জ্ঞান", "সাহস ও সত্য", "বন্ধুত্ব ও বিশ্বাস", "সময়ের মূল্য", "দুনিয়ার মোহ", "ন্যায়পরায়ণতা", "নীরবতার শক্তি", "বিপদে ধৈর্য"],
        "img_keywords": ["wise arab scholar silhouette sunset", "old vintage book and candle", "desert caravan dramatic sky", "ancient archway sunlight"]
    },
    {
        "name": "ইসলামিক মনীষীদের বাণী",
        "prompt_hint": "ইমাম গাজ্জালী, জালালউদ্দিন রুমি, শেখ সাদী, ইবনে তাইমিয়া, ইবনে খালদুন বা হাসান বসরী (রহ.)-এর একটি জীবনমুখী উক্তি",
        "sub_topics": ["আত্মার পরিশুদ্ধি", "ভালোবাসা ও স্রষ্টা", "জ্ঞানের অন্বেষণ", "মানুষ চেনা", "অন্তরের আলো", "দুঃখ থেকে শিক্ষা", "বিনয়"],
        "img_keywords": ["sufi scholar silhouette warm light", "vintage library books", "autumn forest path sunlight", "cup of tea rainy window"]
    },
    {
        "name": "বিশ্ববিখ্যাত মনীষীদের উক্তি",
        "prompt_hint": "সক্রেটিস, অ্যারিস্টটল, আইনস্টাইন, আব্রাহাম লিংকন, এ পি জে আব্দুল কালাম, নেলসন ম্যান্ডেলা, কাজী নজরুল ইসলাম, রবীন্দ্রনাথ ঠাকুর বা হুমায়ূন আহমেদের বিখ্যাত বাংলা উক্তি",
        "sub_topics": ["স্বপ্ন ও সাফল্য", "পরিশ্রম ও দক্ষতা", "শিক্ষা ও মনুষ্যত্ব", "ব্যর্থতা থেকে ঘুরে দাঁড়ানো", "সততা", "টাকার সঠিক ব্যবহার", "জীবন দর্শন"],
        "img_keywords": ["wise thinker portrait dramatic lighting", "mountain peak climber sunrise", "vintage compass on map", "lone tree in green field"]
    },
    {
        "name": "সমসাময়িক ও ঐতিহাসিক নেতাদের উক্তি",
        "prompt_hint": "মাহাথির মোহাম্মদ, এরদোয়ান, শেরে বাংলা এ কে ফজলুল হক, মওলানা ভাসানী বা বিশ্বনেতাদের দেশপ্রেম, নেতৃত্ব ও জীবনবোধ নিয়ে ইতিবাচক বাংলা উক্তি",
        "sub_topics": ["নেতৃত্ব ও সাহস", "দেশপ্রেম ও দায়িত্ব", "সংকট মোকাবেলা", "ভবিষ্যৎ নির্মাণ", "একতা ও শৃঙ্খলা", "আত্মমর্যাদা"],
        "img_keywords": ["leader speaking at podium dramatic light", "modern city skyline sunrise", "eagle soaring in blue sky", "chess king piece strategy"]
    },
    {
        "name": "পারিবারিক ও সম্পর্কের বন্ধন",
        "prompt_hint": "স্বামী-স্ত্রীর মধুর সম্পর্ক, বাবা-মায়ের ত্যাগ অথবা পরিবারের বন্ধন নিয়ে হৃদয়স্পর্শী বাংলা বাণী",
        "sub_topics": ["স্ত্রীর প্রতি সম্মান", "স্বামীর নীরব পরিশ্রম", "মায়ের দোয়া", "বাবার ছায়া", "সংসারের সুখ", "ক্ষমা ও সমঝোতা"],
        "img_keywords": ["two cups of coffee warm light", "cozy home window sunset", "flowers in glass vase sunlight", "walking path in blooming garden"]
    }
]

# ==========================================
# ৩. বিশাল বাংলা ব্যাকআপ ব্যাংক (৬টি কার্ড ডিজাইনের সব ডাটা ফরম্যাটসহ)
# ==========================================
FALLBACK_QUOTES = [
    {
        "cat": "বিশ্ববিখ্যাত মনীষীদের উক্তি",
        "part1": "ধনী হওয়া মানে", "part2": "বেশি টাকা থাকা নয়,", "part3": "টাকার দুশ্চিন্তা", "part4": "কম থাকা।",
        "quote": "ধনী হওয়া মানে বেশি টাকা থাকা নয়, টাকার দুশ্চিন্তা কম থাকা।",
        "author": "সাইফুল হোসেন", "role": "অর্থনীতি ও জীবনবোধ বিশ্লেষক",
        "box1_top": "অনেকের কোটি টাকা থেকেও", "box1_bold": "মনে শান্তি নেই",
        "box2_top": "আবার অল্প আয়েও অনেকে", "box2_bold": "পরম সুখী",
        "voice_extra": "প্রকৃত সচ্ছলতা ব্যাংকের হিসাবে থাকে না, থাকে মানুষের অল্পে তুষ্ট থাকার মানসিকতায়।",
        "caption": "অতিরিক্ত লোভ মানুষের ঘুম কেড়ে নেয়, আর অল্পে তুষ্ট থাকা হৃদয়ে আনে পরম প্রশান্তি।",
        "img_q": "confident businessman in suit portrait dark background"
    },
    {
        "cat": "পবিত্র কুরআনের বাণী",
        "part1": "নিশ্চয়ই প্রতিটি", "part2": "কষ্টের সাথেই রয়েছে", "part3": "মহান আল্লাহর", "part4": "দেওয়া স্বস্তি।",
        "quote": "নিশ্চয়ই প্রতিটি কষ্টের সাথেই রয়েছে স্বস্তি। তাই হতাশ না হয়ে রবের ওপর ভরসা রাখো।",
        "author": "সূরা ইনশিরাহ: ৫-৬", "role": "আল কুরআনের শাশ্বত বাণী",
        "box1_top": "মানুষ বিপদে পড়লে ভাবে", "box1_bold": "সব পথ বুঝি বন্ধ",
        "box2_top": "অথচ আল্লাহর রহমতে খোলে", "box2_bold": "নতুন দরজা",
        "voice_extra": "জীবনে যত বড় বিপদই আসুক না কেন, মনে রাখবেন অন্ধকার যত গভীর হয়, ভোর ততটাই কাছে আসে।",
        "caption": "কষ্ট চিরকাল থাকে না। আল্লাহ যখন পরীক্ষার পর প্রশান্তি দেন, তখন সব দুঃখ ভুলিয়ে দেন।",
        "img_q": "islamic glowing lantern dark night aesthetic"
    },
    {
        "cat": "সহীহ হাদিসের শিক্ষা",
        "part1": "তোমাদের মধ্যে", "part2": "সেই ব্যক্তিই সর্বোত্তম,", "part3": "যে তার পরিবারের", "part4": "কাছে উত্তম।",
        "quote": "তোমাদের মধ্যে সেই ব্যক্তিই সর্বোত্তম, যে তার পরিবারের কাছে উত্তম এবং যার চরিত্র সুন্দর।",
        "author": "সুনানে তিরমিযী: ৩৮৯৫", "role": "রাসূলুল্লাহ (সা.)-এর বাণী",
        "box1_top": "বাইরে ভালো মানুষ সাজা", "box1_bold": "খুবই সহজ কাজ",
        "box2_top": "কিন্তু পরিবারের কাছে ভালো হওয়াই", "box2_bold": "আসল পরীক্ষা",
        "voice_extra": "নিজের ঘরের মানুষের সাথে নরম ও সুন্দর আচরণ করাই প্রকৃত মুমিনের সবচেয়ে বড় পরিচয়।",
        "caption": "ঘরের মানুষের সাথে আপনার ব্যবহারই বলে দেয় মানুষ হিসেবে আপনি কেমন।",
        "img_q": "madinah mosque sunset warm aesthetic"
    },
    {
        "cat": "নবী-রাসুল ও সাহাবীদের উক্তি",
        "part1": "রাগের মাথায় কখনো", "part2": "সিদ্ধান্ত নিও না,", "part3": "খুশির সময় বড়", "part4": "ওয়াদা করো না।",
        "quote": "রাগের মাথায় কোনো সিদ্ধান্ত নিও না, আর অতিরিক্ত খুশির সময় কাউকে বড় প্রতিশ্রুতি দিও না।",
        "author": "হযরত আলী (রা.)", "role": "ইসলামের চতুর্থ খলিফা",
        "box1_top": "রাগের মাথায় নেওয়া সিদ্ধান্তে", "box1_bold": "অনুতাপ আসে",
        "box2_top": "আর শান্ত মাথার সিদ্ধান্তে মেলে", "box2_bold": "সঠিক সমাধান",
        "voice_extra": "মানুষের আবেগ যখন চরমে থাকে, তখন বিবেক ঠিকমতো কাজ করে না। তাই যেকোনো বড় কাজের আগে মনকে শান্ত করা জরুরি।",
        "caption": "শান্ত মাথায় নেওয়া একটি ছোট সিদ্ধান্তও আবেগের বশে নেওয়া হাজারটি সিদ্ধান্তের চেয়ে উত্তম।",
        "img_q": "ancient islamic scholar silhouette sunset"
    }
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
    return {"post_type": "photo", "cat_index": 0, "style_index": 0}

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
        if len(parts) > 1 and SequenceMatcher(None, clean_q, parts[1]).ratio() > 0.58:
            return True
    return False

def save_to_history(quote_text):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"{q_hash}|||{clean_q}\n")

# ==========================================
# ৫. বাংলা টেক্সট ক্লিনার ও এলগরিদম গার্ড
# ==========================================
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
    """উক্তিকে ৪টি সমান ফ্রেজে ভাগ করে যাতে ১ম, ৩য় ও ৪র্থ ছবির মতো কালারিং করা যায়"""
    words = quote_text.split()
    n = len(words)
    if n < 4:
        return [quote_text, "", "", ""]
    step = max(1, math.ceil(n / 4))
    p1 = " ".join(words[0:step])
    p2 = " ".join(words[step:step*2])
    p3 = " ".join(words[step*2:step*3])
    p4 = " ".join(words[step*3:])
    return [p1, p2, p3, p4]

# ==========================================
# ৬. শতভাগ বাংলা এআই কন্টেন্ট জেনারেটর
# ==========================================
def generate_unique_content(category_obj, history_lines):
    recent_quotes = [line.split("|||")[1][:45] for line in history_lines[-15:] if "|||" in line]
    avoid_str = " | ".join(recent_quotes) if recent_quotes else "ধৈর্য ধরো কারণ মহান আল্লাহ"

    for attempt in range(6):
        sub_topic = random.choice(category_obj["sub_topics"])
        seed = random.randint(100000, 999999)

        prompt = f"""তুমি 'দৃষ্টিকোণ' পেজের প্রধান লেখক।
ক্যাটাগরি: {category_obj['name']} ({category_obj['prompt_hint']})
বিষয়: {sub_topic} (Seed: {seed})

নিয়মাবলি:
১. শুধুমাত্র বিশুদ্ধ, সহজ ও হৃদয়ছোঁয়া বাংলায় লিখবে। কোনো ইংরেজি শব্দ ভেতরে ঢোকাবে না।
২. সাবধান: "{avoid_str}" এই পুরনো কথাগুলো ভুলেও পুনরায় দেবে না।
৩. 'বরং', 'নিঃসন্দেহে', লম্বা ড্যাশ ব্যবহার নিষিদ্ধ।
৪. ফটোকার্ডের পাঞ্চলাইনের জন্য উক্তিটি সংক্ষিপ্ত, শক্তিশালী ও স্পষ্ট রাখবে (১২ থেকে ২৪ শব্দের মধ্যে)।

শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দাও:
{{
  "quote": "মূল বাংলা উক্তি বা বাণী (১২ থেকে ২৪ শব্দের মধ্যে)",
  "author": "বক্তার নাম বা সূত্র (বাংলায়, যেমন: সাইফুল হোসেন / হযরত আলী (রা.) / সূরা বাকারা: ১৫৩)",
  "role": "বক্তার সংক্ষিপ্ত পরিচয় বা পদবি (২-৪ শব্দে বাংলায়, যেমন: ইসলামিক স্কলার / দার্শনিক ও লেখক / আল কুরআনের বাণী)",
  "box1_top": "তুলনামূলক ১ম বক্সের উপরের ছোট লাইন (৩-৪ শব্দে)",
  "box1_bold": "১ম বক্সের মূল বোল্ড শব্দ (১-২ শব্দে)",
  "box2_top": "তুলনামূলক ২য় বক্সের উপরের ছোট লাইন (৩-৪ শব্দে)",
  "box2_bold": "২য় বক্সের মূল বোল্ড শব্দ (১-২ শব্দে)",
  "voice_script": "ভিডিওর জন্য সম্পূর্ণ বাংলা ভয়েসওভার স্ক্রিপ্ট: ১ লাইন ভূমিকা + মূল বাণী + ২ লাইনের হৃদয়ছোঁয়া বাস্তব শিক্ষা",
  "caption": "ফেসবুক পোস্টের জন্য ৩ লাইনের সহজ বাংলা ক্যাপশন",
  "image_english_keyword": "4 words English visual scene or dignified portrait description matching the quote"
}}"""

        try:
            url = f"https://text.pollinations.ai/{quote(prompt)}?model=openai&seed={seed}&json=true"
            resp = requests.get(url, timeout=30)
            if resp.status_code == 200:
                json_match = re.search(r'\{.*\}', resp.text.strip(), re.DOTALL)
                if json_match:
                    data = json.loads(json_match.group(0))
                    q_text = clean_bengali_text(data.get("quote", ""))
                    if len(q_text) > 10 and re.search(r'[\u0980-\u09FF]', q_text) and not is_duplicate(q_text, history_lines):
                        parts = split_quote_into_4_parts(q_text)
                        return {
                            "category": category_obj["name"],
                            "quote": q_text,
                            "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                            "author": clean_bengali_text(data.get("author", category_obj["name"])),
                            "role": clean_bengali_text(data.get("role", category_obj["name"])),
                            "box1_top": clean_bengali_text(data.get("box1_top", "আগে মানুষ ভাবত")),
                            "box1_bold": clean_bengali_text(data.get("box1_bold", "বাহ্যিক চাকচিক্য")),
                            "box2_top": clean_bengali_text(data.get("box2_top", "আসল সত্য হলো")),
                            "box2_bold": clean_bengali_text(data.get("box2_bold", "মনের প্রশান্তি")),
                            "voice_script": clean_bengali_text(data.get("voice_script", f"{q_text}। বাণীটি বলেছেন {data.get('author', '')}।")),
                            "caption": clean_bengali_text(data.get("caption", q_text)),
                            "img_keyword": data.get("image_english_keyword", random.choice(category_obj["img_keywords"]))
                        }
        except Exception as e:
            print(f"AI Attempt {attempt+1} warning: {e}")
            time.sleep(2)

    fb = random.choice(FALLBACK_QUOTES)
    return {
        "category": fb["cat"], "quote": fb["quote"],
        "part1": fb["part1"], "part2": fb["part2"], "part3": fb["part3"], "part4": fb["part4"],
        "author": fb["author"], "role": fb["role"],
        "box1_top": fb["box1_top"], "box1_bold": fb["box1_bold"],
        "box2_top": fb["box2_top"], "box2_bold": fb["box2_bold"],
        "voice_script": f"{fb['quote']}। {fb['voice_extra']}",
        "caption": fb["caption"], "img_keyword": fb["img_q"]
    }

# ==========================================
# ৭. প্রাসঙ্গিক ছবি ডাউনলোডার (Magic Bytes সহ)
# ==========================================
def is_valid_image(data_bytes):
    return len(data_bytes) > 2048 and (data_bytes[:3] == b'\xff\xd8\xff' or data_bytes[:4] == b'\x89PNG')

def download_relevant_image(keyword, output_path="thumb.jpg", width=900, height=900):
    seed = random.randint(1000, 999999)
    safe_prompt = quote(f"{keyword}, ultra hd, dramatic studio lighting, sharp focus, aesthetic photography, no text")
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
# ৮. আপনার সংযুক্ত ৬টি ছবির হুবহু আদলে ফটোকার্ড রেন্ডারার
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

async def render_photocard(content, style_idx, thumb_path, output_img="photocard.png"):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""
    bn_date = get_bengali_date()
    s_type = style_idx % 6

    font_Import = "<link href='https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&family=Noto+Serif+Bengali:wght@600;700&display=swap' rel='stylesheet'>"

    if s_type == 0:
        # স্টাইল ১: সংযুক্ত ১ম ছবির মতো (পিওর ব্ল্যাক ব্যাকগ্রাউন্ড + হলুদ/সাদা বিশাল ফন্ট + হলুদ আন্ডারলাইন + ডান পাশে ছবি)
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#000000; font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; color:#fff; }}
          .right-img {{
            position:absolute; right:0; bottom:0; width:470px; height:860px;
            background:url('{thumb_url}') top center/cover no-repeat;
            -webkit-mask-image: linear-gradient(to right, transparent 0%, black 22%), linear-gradient(to top, transparent 0%, black 12%);
            -webkit-mask-composite: source-in;
          }}
          .top-logo {{ position:absolute; top:38px; right:45px; z-index:5; }}
          .left-panel {{
            position:relative; z-index:3; width:690px; height:100%;
            display:flex; flex-direction:column; justify-content:center; padding:60px 20px 60px 65px;
          }}
          .line-yellow {{ font-size:74px; font-weight:700; color:#ffea00; line-height:1.22; }}
          .line-white {{ font-size:70px; font-weight:700; color:#ffffff; line-height:1.22; margin-top:6px; }}
          .mid-bar {{ width:480px; height:5px; background:#ffea00; margin:28px 0; border-radius:3px; }}
          .author-row {{ margin-top:42px; display:flex; align-items:center; gap:18px; }}
          .dash {{ width:80px; height:5px; background:#ffea00; }}
          .author-txt {{ font-size:48px; font-weight:700; color:#ffffff; font-style:italic; }}
          .curved-underline {{
            width:320px; height:18px; border-top:5px solid #ffea00; border-radius:50% 50% 0 0;
            margin-left:95px; margin-top:6px;
          }}
        </style></head><body>
          <div class="top-logo">{DRISHTYKON_EYE_SVG}</div>
          <div class="right-img"></div>
          <div class="left-panel">
            <div class="line-yellow">{content['part1']}</div>
            <div class="line-white">{content['part2']}</div>
            <div class="mid-bar"></div>
            <div class="line-yellow">{content['part3']}</div>
            <div class="line-white">{content['part4']}</div>
            <div class="author-row">
              <div class="dash"></div>
              <div class="author-txt">{content['author']}</div>
            </div>
            <div class="curved-underline"></div>
          </div>
        </body></html>"""

    elif s_type == 1:
        # স্টাইল ২: সংযুক্ত ২য় ছবির মতো (নেভি ব্লু + বড় সাদা/হলুদ হেডলাইন + নিচে ২টি তুলনামূলক বক্স)
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#0b1320; font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; padding:75px 80px; display:flex; flex-direction:column; justify-content:space-between; color:#fff; }}
          .circle-decor {{ position:absolute; top:-140px; right:-140px; width:460px; height:460px; border-radius:50%; background:rgba(255,255,255,0.06); }}
          .top-row {{ display:flex; justify-content:space-between; align-items:center; position:relative; z-index:2; }}
          .yellow-pill {{ width:95px; height:10px; background:#f5b935; border-radius:10px; }}
          .headline {{ position:relative; z-index:2; margin-top:20px; }}
          .h-white {{ font-size:74px; font-weight:700; color:#ffffff; line-height:1.25; }}
          .h-gold {{ font-size:74px; font-weight:700; color:#f5b935; line-height:1.25; }}
          .boxes-wrap {{ position:relative; z-index:2; display:flex; align-items:center; justify-content:space-between; gap:24px; margin-top:30px; }}
          .box-left {{
            flex:1; height:320px; border:2px solid #2d3b4e; border-radius:22px; background:rgba(17,27,43,0.9);
            padding:40px 35px; display:flex; flex-direction:column; justify-content:center;
          }}
          .b-left-sub {{ font-size:32px; color:#d0d7e2; line-height:1.4; margin-bottom:18px; }}
          .b-left-bold {{ font-size:52px; font-weight:700; color:#ffffff; }}
          .arrow {{ font-size:44px; color:#f5b935; font-weight:700; }}
          .box-right {{
            flex:1; height:320px; border-radius:22px; background:#f5b935;
            padding:40px 35px; display:flex; flex-direction:column; justify-content:center; color:#0b1320;
          }}
          .b-right-sub {{ font-size:32px; color:#1a2230; font-weight:600; line-height:1.4; margin-bottom:18px; }}
          .b-right-bold {{ font-size:52px; font-weight:700; color:#0b1320; }}
          .footer-author {{ font-size:28px; color:#9ba8b8; font-weight:600; }}
        </style></head><body>
          <div class="circle-decor"></div>
          <div class="top-row">
            <div class="yellow-pill"></div>
            {DRISHTYKON_EYE_SVG}
          </div>
          <div class="headline">
            <div class="h-white">{content['part1']}</div>
            <div class="h-gold">{content['part2']} {content['part3']}</div>
            <div class="h-white">{content['part4']}</div>
          </div>
          <div class="boxes-wrap">
            <div class="box-left">
              <div class="b-left-sub">{content['box1_top']}</div>
              <div class="b-left-bold">{content['box1_bold']}</div>
            </div>
            <div class="arrow">➔</div>
            <div class="box-right">
              <div class="b-right-sub">{content['box2_top']}</div>
              <div class="b-right-bold">{content['box2_bold']}</div>
            </div>
          </div>
          <div class="footer-author">— {content['author']} ({content['role']})</div>
        </body></html>"""

    elif s_type == 2:
        # স্টাইল ৩: সংযুক্ত ৩য় ছবির মতো (উপরে ফ্রেম ছবি + লাল ব্রাশ ব্যানার + হলুদ/সাদা হেডলাইন + সাদা পেপার বক্সে লাল/কালো কোটেশন)
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:linear-gradient(135deg, #2b0505 0%, #06260d 50%, #103818 100%); font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; display:flex; flex-direction:column; align-items:center; justify-content:space-between; padding:35px 50px; color:#fff; }}
          .top-frame {{
            width:380px; height:310px; border:8px solid #ffffff; border-radius:6px; overflow:hidden;
            box-shadow:0 15px 40px rgba(0,0,0,0.7); transform:rotate(-1deg); position:relative; z-index:2;
          }}
          .top-frame img {{ width:100%; height:100%; object-fit:cover; }}
          .logo-pos {{ position:absolute; top:35px; right:45px; z-index:5; }}
          .red-brush {{
            background:#e60000; color:#ffffff; padding:8px 50px; border-radius:12px;
            font-size:40px; font-weight:700; margin-top:-28px; position:relative; z-index:3;
            box-shadow:0 8px 25px rgba(0,0,0,0.6); border:2px solid rgba(255,255,255,0.2);
          }}
          .big-title {{ text-align:center; line-height:1.18; margin:10px 0; z-index:3; }}
          .t-yellow {{ font-size:66px; font-weight:700; color:#ffff00; text-shadow:0 4px 15px rgba(0,0,0,0.8); }}
          .t-white {{ font-size:62px; font-weight:700; color:#ffffff; text-shadow:0 4px 15px rgba(0,0,0,0.8); }}
          .paper-box {{
            width:100%; background:#f7f4eb; color:#111111; border-radius:18px; padding:28px 42px;
            text-align:center; box-shadow:0 15px 40px rgba(0,0,0,0.65); border:3px dashed #d5cfc0; z-index:3;
          }}
          .p-quote {{ font-size:38px; font-weight:700; line-height:1.42; }}
          .p-red {{ color:#d90429; }}
          .bottom-author {{ text-align:center; z-index:3; }}
          .a-name {{ font-size:38px; font-weight:700; color:#ffffff; }}
          .a-role {{ font-size:26px; color:#dddddd; }}
        </style></head><body>
          <div class="logo-pos">{DRISHTYKON_EYE_SVG}</div>
          <div class="top-frame"><img src="{thumb_url}"/></div>
          <div class="red-brush">{content['category']}</div>
          <div class="big-title">
            <span class="t-yellow">{content['part1']}</span> <span class="t-white">{content['part2']}</span><br/>
            <span class="t-yellow">{content['part3']} {content['part4']}</span>
          </div>
          <div class="paper-box">
            <div class="p-quote">
              <span class="p-red">“</span>{content['part1']} {content['part2']} <span class="p-red">{content['part3']} {content['part4']}</span><span class="p-red">”</span>
            </div>
          </div>
          <div class="bottom-author">
            <div class="a-name"><span style="color:#ffff00;">——</span> {content['author']}</div>
            <div class="a-role">{content['role']}</div>
          </div>
        </body></html>"""

    elif s_type == 3:
        # স্টাইল ৪: সংযুক্ত ৪র্থ ছবির মতো (ডার্ক পার্পল-ব্লু গ্রিড + উপরে দৃষ্টিকোণ আই লোগো + সাদা ও গোল্ডেন টেক্সট + নিচে বামে নাম ও ডানে ছবি)
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{
            width:1080px; height:1080px;
            background: radial-gradient(circle at 80% 45%, #7b0d5b 0%, #240b47 45%, #070924 100%);
            font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; padding:55px 65px; color:#fff;
          }}
          .grid-overlay {{
            position:absolute; inset:0;
            background-image: linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px);
            background-size: 45px 45px; z-index:0;
          }}
          .top-logo {{ position:absolute; top:38px; right:50px; z-index:5; }}
          .quote-area {{ position:relative; z-index:3; margin-top:55px; width:92%; }}
          .q-white {{ font-size:58px; font-weight:700; color:#ffffff; line-height:1.34; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .q-gold {{ font-size:58px; font-weight:700; color:#f7b731; line-height:1.34; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .bottom-left {{ position:absolute; left:65px; bottom:110px; z-index:4; width:480px; }}
          .author-gold {{ font-size:48px; font-weight:700; color:#f7b731; line-height:1.2; }}
          .role-white {{ font-size:34px; font-weight:700; color:#ffffff; margin-top:6px; }}
          .gold-line {{ width:380px; height:4px; background:linear-gradient(90deg, #f7b731, transparent); margin-top:16px; }}
          .person-box {{
            position:absolute; right:35px; bottom:0; width:460px; height:520px; z-index:3;
            border-radius:240px 240px 0 0; overflow:hidden; border-top:5px solid #f7b731; border-left:5px solid #f7b731;
            box-shadow:-15px 0 45px rgba(0,0,0,0.6);
          }}
          .person-box img {{ width:100%; height:100%; object-fit:cover; }}
        </style></head><body>
          <div class="grid-overlay"></div>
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
        # স্টাইল ৫: সংযুক্ত ৫ম ছবির মতো (সাদা ব্যাকগ্রাউন্ড + সবুজ/লাল ব্রাশ স্ট্রোক + বাংলা তারিখ + লাল/কালো কোটেশন + লাল স্কয়ার বুলেট)
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#f4f3ef; font-family:'Noto Serif Bengali','Hind Siliguri',serif; position:relative; overflow:hidden; padding:55px 70px; color:#111; }}
          .green-brush {{
            position:absolute; right:-120px; bottom:-120px; width:720px; height:950px;
            background:linear-gradient(135deg, #1b6ca8 0%, #0f6848 45%, #c81d25 100%);
            transform:rotate(-18deg); border-radius:120px; opacity:0.88; z-index:1;
          }}
          .date-top {{ position:absolute; top:42px; right:55px; z-index:5; text-align:right; font-family:'Hind Siliguri',sans-serif; }}
          .date-txt {{ font-size:28px; font-weight:700; color:#111; }}
          .red-curve {{ width:190px; height:12px; border-top:5px solid #c81d25; border-radius:50% 50% 0 0; margin-top:2px; }}
          .quote-wrap {{ position:relative; z-index:4; margin-top:45px; width:90%; }}
          .q-mark-top {{ display:flex; align-items:center; gap:20px; color:#b80c09; font-size:110px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-bottom:15px; }}
          .red-line {{ width:260px; height:3px; background:#b80c09; }}
          .txt-red {{ font-size:58px; font-weight:700; color:#b80c09; line-height:1.35; }}
          .txt-black {{ font-size:56px; font-weight:700; color:#111111; line-height:1.35; margin-top:6px; }}
          .q-mark-bot {{ display:flex; align-items:center; gap:20px; color:#b80c09; font-size:90px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-top:25px; }}
          .author-block {{ position:absolute; left:70px; bottom:160px; z-index:4; font-family:'Hind Siliguri',sans-serif; }}
          .a-row {{ display:flex; align-items:center; gap:14px; }}
          .red-sq {{ width:24px; height:24px; background:#b80c09; }}
          .a-title {{ font-size:40px; font-weight:700; color:#111; }}
          .a-sub {{ font-size:30px; font-weight:600; color:#222; margin-left:38px; margin-top:4px; }}
          .photo-cut {{
            position:absolute; right:40px; bottom:0; width:450px; height:500px; z-index:3;
            border-radius:220px 220px 0 0; overflow:hidden; border:6px solid #ffffff; box-shadow:0 15px 40px rgba(0,0,0,0.35);
          }}
          .photo-cut img {{ width:100%; height:100%; object-fit:cover; }}
          .brand-badge {{
            position:absolute; right:30px; bottom:25px; z-index:6; background:#111; color:#fff;
            padding:10px 24px; border-radius:40px; font-family:'Hind Siliguri',sans-serif; font-size:24px; font-weight:700; border:2px solid #c81d25;
          }}
        </style></head><body>
          <div class="green-brush"></div>
          <div class="date-top">
            <div class="date-txt">{bn_date}</div>
            <div class="red-curve"></div>
          </div>
          <div class="quote-wrap">
            <div class="q-mark-top">“ <div class="red-line"></div></div>
            <div class="txt-red">{content['part1']} {content['part2']}</div>
            <div class="txt-black">{content['part3']} <span style="color:#b80c09;">{content['part4']}</span></div>
            <div class="q-mark-bot"><div class="red-line"></div> ”</div>
          </div>
          <div class="author-block">
            <div class="a-row"><div class="red-sq"></div><div class="a-title">{content['author']}</div></div>
            <div class="a-sub">{content['role']}</div>
          </div>
          <div class="photo-cut"><img src="{thumb_url}"/></div>
          <div class="brand-badge">দৃষ্টিকোণ</div>
        </body></html>"""

    else:
        # স্টাইল ৬: সংযুক্ত ৬ষ্ঠ ছবির মতো (ফুল-ব্লিড ব্যাকগ্রাউন্ড ছবি + ডার্ক শ্যাডো + লাল সোর্স বক্স + বিশাল সাদা হেডলাইন)
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#000; font-family:'Noto Serif Bengali','Hind Siliguri',serif; position:relative; overflow:hidden; color:#fff; }}
          .full-photo {{
            position:absolute; inset:0; background:url('{thumb_url}') center/cover no-repeat;
          }}
          .grad-shadow {{
            position:absolute; inset:0;
            background:linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0.2) 35%, rgba(0,0,0,0.88) 70%, rgba(0,0,0,0.98) 100%);
          }}
          .top-bar {{ position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; padding:42px 55px; font-family:'Hind Siliguri',sans-serif; }}
          .date-pill {{ font-size:26px; font-weight:700; color:#fff; background:rgba(0,0,0,0.45); padding:8px 22px; border-radius:30px; }}
          .bottom-content {{
            position:absolute; left:65px; right:65px; bottom:70px; z-index:3;
          }}
          .red-tag {{
            display:inline-block; background:#d90429; color:#ffffff; padding:10px 28px;
            font-size:34px; font-weight:700; margin-bottom:24px; font-family:'Hind Siliguri',sans-serif;
            box-shadow:0 6px 20px rgba(0,0,0,0.5);
          }}
          .main-headline {{
            font-size:60px; font-weight:700; color:#ffffff; line-height:1.32;
            text-shadow:0 4px 20px rgba(0,0,0,0.9); margin-bottom:28px;
          }}
          .sub-footer {{
            display:flex; justify-content:space-between; align-items:center;
            border-top:2px solid rgba(255,255,255,0.25); padding-top:18px; font-family:'Hind Siliguri',sans-serif;
          }}
          .src-author {{ font-size:32px; font-weight:700; color:#ffea00; }}
          .share-txt {{ font-size:24px; color:#dddddd; }}
        </style></head><body>
          <div class="full-photo"></div>
          <div class="grad-shadow"></div>
          <div class="top-bar">
            <div class="date-pill">{bn_date}</div>
            {DRISHTYKON_EYE_SVG}
          </div>
          <div class="bottom-content">
            <div class="red-tag">সূত্র: {content['author']}</div>
            <div class="main-headline">{content['quote']}</div>
            <div class="sub-footer">
              <div class="src-author">✦ {content['category']}</div>
              <div class="share-txt">দৃষ্টিকোণ • Drishtykon</div>
            </div>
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
# ৯. আপনার স্যাম্পল ভয়েস ক্লোনিং ও ভয়েস প্রোফাইল ম্যাচিং (১০০% বাংলা)
# ==========================================
def analyze_voice_sample_pitch(sample_path):
    if not os.path.exists(sample_path):
        return 0.93
    try:
        subprocess.run(["ffmpeg", "-y", "-i", sample_path, "-ac", "1", "-ar", "16000", "sample_norm.wav"],
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=True)
        with wave.open("sample_norm.wav", "rb") as wf:
            frames = wf.readframes(wf.getnframes())
            samples = struct.unpack(f"<{len(frames)//2}h", frames)
            crossings = sum(1 for i in range(1, len(samples)) if (samples[i-1] < 0) != (samples[i] < 0))
            duration = len(samples) / 16000.0
            zcr = crossings / (2.0 * duration) if duration > 0 else 150
            return max(0.88, min(1.04, 0.93 + (zcr - 180) * 0.0002))
    except Exception:
        return 0.93

async def generate_cloned_bengali_voice(script_text, final_voice_path="voice.mp3"):
    natural_script = script_text.replace("।", "। ... ").replace(",", " ... ")
    comm = edge_tts.Communicate(natural_script, "bn-BD-PradeepNeural", rate="-5%", pitch="-2Hz")
    await comm.save("source_bn.mp3")

    cloned_ok = False

    if ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID:
        try:
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
            headers = {"Accept": "audio/mpeg", "Content-Type": "application/json", "xi-api-key": ELEVENLABS_API_KEY}
            payload = {
                "text": script_text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {"stability": 0.50, "similarity_boost": 0.90, "style": 0.35, "use_speaker_boost": True}
            }
            r = requests.post(url, json=payload, headers=headers, timeout=40)
            if r.status_code == 200 and len(r.content) > 5000:
                with open(final_voice_path, "wb") as f:
                    f.write(r.content)
                return final_voice_path
        except Exception as e:
            print(f"ElevenLabs warning: {e}")

    if os.path.exists(MY_VOICE_SAMPLE):
        from gradio_client import Client, handle_file
        conversion_spaces = [
            ("IliaZenkov/FreeVC", "/predict"),
            ("overshiki/openvoice-v2-tone-color-converter", "/convert")
        ]
        for space_name, endpoint in conversion_spaces:
            try:
                print(f"Converting Bengali audio to match '{MY_VOICE_SAMPLE}' via {space_name}...")
                client = Client(space_name)
                res = client.predict(handle_file("source_bn.mp3"), handle_file(MY_VOICE_SAMPLE), api_name=endpoint)
                out_file = res[0] if isinstance(res, (list, tuple)) else res
                if out_file and os.path.exists(str(out_file)):
                    shutil.copy(str(out_file), "raw_cloned.mp3")
                    cloned_ok = True
                    break
            except Exception as e:
                print(f"Space {space_name} fallback: {e}")

    input_audio = "raw_cloned.mp3" if cloned_ok else "source_bn.mp3"
    pitch_scale = analyze_voice_sample_pitch(MY_VOICE_SAMPLE)

    target_rate = int(44100 * pitch_scale)
    tempo_comp = 1.0 / pitch_scale
    voice_match_filter = (
        f"asetrate={target_rate},aresample=44100,atempo={tempo_comp:.4f},"
        "equalizer=f=130:width_type=o:width=2:g=5.0,"
        "equalizer=f=450:width_type=o:width=2:g=2.5,"
        "equalizer=f=3400:width_type=o:width=2:g=-4.5,"
        "acompressor=threshold=-16dB:ratio=3:attack=12:release=140:makeup=2.5,"
        "aecho=0.8:0.88:22:0.10"
    )
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", input_audio,
            "-af", voice_match_filter,
            "-ar", "44100", final_voice_path
        ], check=True)
    except Exception:
        shutil.copy(input_audio, final_voice_path)

    return final_voice_path

# ==========================================
# ১০. জীবন্ত রিলস ভিডিও রেন্ডারার (নতুন বোল্ড ফন্ট ও ইফেক্টসহ)
# ==========================================
async def render_reel_layers(content, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""

    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ width:1080px; height:1920px; background:#090514; position:relative; overflow:hidden; }}
      .photo {{ width:100%; height:100%; background:url('{bg_url}') center/cover no-repeat; opacity:0.55; }}
      .grad {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(7,9,36,0.75) 0%, rgba(36,11,71,0.55) 50%, rgba(0,0,0,0.92) 100%); }}
    </style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""

    ov_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">
    <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@600;700&display=swap" rel="stylesheet">
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{
        width:1080px; height:1920px; background:transparent;
        font-family:'Hind Siliguri',sans-serif; color:#fff;
        display:flex; flex-direction:column; justify-content:space-between;
        padding:95px 70px 140px 70px;
      }}
      .top-row {{ display:flex; justify-content:space-between; align-items:center; }}
      .red-badge {{
        background:#e60000; color:#fff; padding:12px 36px; border-radius:10px;
        font-size:32px; font-weight:700; box-shadow:0 8px 25px rgba(0,0,0,0.6);
      }}
      .center-wrap {{ my:auto; }}
      .circle-frame {{
        width:240px; height:240px; border-radius:50%; overflow:hidden;
        border:6px solid #ffea00; margin-bottom:38px; box-shadow:0 15px 40px rgba(0,0,0,0.7);
      }}
      .circle-frame img {{ width:100%; height:100%; object-fit:cover; }}
      .q-yellow {{ font-size:64px; font-weight:700; color:#ffea00; line-height:1.3; text-shadow:0 4px 18px rgba(0,0,0,0.9); }}
      .q-white {{ font-size:60px; font-weight:700; color:#ffffff; line-height:1.3; margin-top:10px; text-shadow:0 4px 18px rgba(0,0,0,0.9); }}
      .bar {{ width:420px; height:6px; background:#ffea00; margin:28px 0; }}
      .author-block {{ margin-top:35px; }}
      .a-name {{ font-size:46px; font-weight:700; color:#f7b731; }}
      .a-role {{ font-size:32px; color:#dddddd; margin-top:4px; }}
    </style></head><body>
      <div class="top-row">
        <div class="red-badge">{content['category']}</div>
        {DRISHTYKON_EYE_SVG}
      </div>
      <div class="center-wrap">
        <div class="circle-frame"><img src="{bg_url}"/></div>
        <div class="q-yellow">“{content['part1']}</div>
        <div class="q-white">{content['part2']}</div>
        <div class="bar"></div>
        <div class="q-yellow">{content['part3']}</div>
        <div class="q-white">{content['part4']}”</div>
        <div class="author-block">
          <div class="a-name">— {content['author']}</div>
          <div class="a-role">{content['role']}</div>
        </div>
      </div>
      <div style="height:60px;"></div>
    </body></html>"""

    dots_html = "".join([
        f'<div style="position:absolute; left:{random.randint(5,95)}%; top:{random.randint(5,95)}%; '
        f'width:{random.randint(10,28)}px; height:{random.randint(10,28)}px; border-radius:50%; '
        f'background:#ffea00; opacity:{random.uniform(0.18,0.45):.2f}; filter:blur(3px);"></div>'
        for _ in range(35)
    ])
    part_html = f"""<!DOCTYPE html><html><body style="width:1080px;height:1920px;background:transparent;margin:0;overflow:hidden;">{dots_html}</body></html>"""

    with open("v_bg.html", "w", encoding="utf-8") as f: f.write(bg_html)
    with open("v_ov.html", "w", encoding="utf-8") as f: f.write(ov_html)
    with open("v_part.html", "w", encoding="utf-8") as f: f.write(part_html)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})
        await page.goto(f"file://{os.path.abspath('v_bg.html')}", wait_until="networkidle")
        await page.wait_for_timeout(600)
        await page.screenshot(path="v_bg.png")

        await page.goto(f"file://{os.path.abspath('v_ov.html')}", wait_until="networkidle")
        await page.wait_for_timeout(600)
        await page.screenshot(path="v_ov.png", omit_background=True)

        await page.goto(f"file://{os.path.abspath('v_part.html')}", wait_until="networkidle")
        await page.screenshot(path="v_part.png", omit_background=True)
        await browser.close()

def generate_ambient_music(filename, duration_sec):
    sample_rate = 44100
    n_samples = int(sample_rate * duration_sec)
    with wave.open(filename, 'w') as wav_file:
        wav_file.setparams((1, 2, sample_rate, n_samples, 'NONE', 'not compressed'))
        for i in range(n_samples):
            t = i / sample_rate
            val = (
                math.sin(2 * math.pi * 174.0 * t) * 0.35 +
                math.sin(2 * math.pi * 261.6 * t) * 0.25 +
                math.sin(2 * math.pi * 329.6 * t) * 0.18
            )
            envelope = min(1.0, t / 1.5, (duration_sec - t) / 1.5)
            sample = int(val * envelope * 3200)
            wav_file.writeframes(struct.pack('<h', max(-32767, min(32767, sample))))

async def build_alive_bengali_reel(content, bg_img_path, output_mp4="reel_video.mp4"):
    await render_reel_layers(content, bg_img_path)
    await generate_cloned_bengali_voice(content["voice_script"], "voice.mp3")

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"],
        capture_output=True, text=True
    )
    try:
        duration = max(9.0, float(probe.stdout.strip()) + 2.2)
    except Exception:
        duration = 13.0

    generate_ambient_music("ambient.wav", duration)

    filter_complex = (
        f"[0:v]scale=1380:2450,zoompan=z='min(zoom+0.00065,1.25)':"
        f"x='iw/2-(iw/zoom/2)+sin(on/35)*20':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25[bg];"
        f"[bg][2:v]overlay=x='sin(t*1.2)*25':y='mod(t*45,1920)-960'[bg_part];"
        f"[bg_part][1:v]overlay=0:0[vid_ov];"
        f"[3:a]adelay=500|500,volume=1.65[v_aud];"
        f"[4:a]volume=0.18[m_aud];"
        f"[v_aud][m_aud]amix=inputs=2:duration=longest,asplit=2[a_wave][a_out];"
        f"[a_wave]showwaves=s=660x90:mode=cline:rate=25:colors=yellow|cyan,format=yuva420p[waves];"
        f"[vid_ov][waves]overlay=(W-w)/2:1680[v_wave];"
        f"color=c=yellow:s=1080x16:d={duration:.2f}[bar];"
        f"[v_wave][bar]overlay=x='-W+(W*t/{duration:.2f})':y=1904:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_bg.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_part.png",
        "-i", "voice.mp3",
        "-i", "ambient.wav",
        "-filter_complex", filter_complex,
        "-map", "[v_final]", "-map", "[a_out]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k",
        "-shortest", output_mp4
    ]
    subprocess.run(cmd, check=True)
    return output_mp4

# ==========================================
# ১১. ফেসবুক পাবলিশার (অ্যান্টি-স্প্যাম ডিলেসহ)
# ==========================================
def apply_anti_spam_delay():
    delay = random.randint(15, 45)
    print(f"Anti-Spam Protection: Waiting {delay} seconds before posting...")
    time.sleep(delay)

def post_photo_to_facebook(image_path, caption_text):
    apply_anti_spam_delay()
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_f:
        resp = requests.post(
            url,
            data={"caption": caption_text, "access_token": FB_ACCESS_TOKEN},
            files={"source": img_f},
            timeout=90
        )
    print("Photo Upload Response:", resp.status_code, resp.text)
    resp.raise_for_status()

def post_video_to_facebook(video_path, description_text):
    apply_anti_spam_delay()
    endpoints = [
        f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos"
    ]
    last_resp = None
    for url in endpoints:
        try:
            with open(video_path, "rb") as vid_f:
                resp = requests.post(
                    url,
                    data={"description": description_text, "access_token": FB_ACCESS_TOKEN},
                    files={"source": vid_f},
                    timeout=240
                )
            print("Video Upload Response:", resp.status_code, resp.text)
            if resp.status_code == 200:
                return
            last_resp = resp
        except Exception as e:
            print(f"Video upload retry warning: {e}")

    if last_resp is not None:
        last_resp.raise_for_status()
    else:
        raise RuntimeError("Video upload failed.")

# ==========================================
# ১২. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    cat_idx = random.randint(0, len(CATEGORIES) - 1)
    style_idx = (state.get("style_index", 0) + 1) % 6
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    print(f"Mode: {post_type.upper()} | Category: {category_obj['name']} | Card Style: #{style_idx + 1}")

    content = generate_unique_content(category_obj, history)
    print(f"Generated Bengali Quote: {content['quote']} - {content['author']}")

    emojis = ["✨", "🤍", "🌿", "🌙", "💫", "🌸"]
    em = random.choice(emojis)
    full_caption = (
        f"{content['caption']} {em}\n\n"
        f"❝ {content['quote']} ❞\n"
        f"- {content['author']} ({content['role']})\n\n"
        f"#দৃষ্টিকোণ #Drishtykon #বাণী #অনুপ্রেরণা #জীবনবোধ"
    )

    if post_type == "photo":
        thumb_path = download_relevant_image(content["img_keyword"], "thumb.jpg", 900, 900)
        img_out = await render_photocard(content, style_idx, thumb_path)
        post_photo_to_facebook(img_out, full_caption)
        next_type = "video"
    else:
        bg_path = download_relevant_image(content["img_keyword"], "video_bg.jpg", 1080, 1920)
        vid_out = await build_alive_bengali_reel(content, bg_path)
        post_video_to_facebook(vid_out, full_caption)
        next_type = "photo"

    save_to_history(content["quote"])
    save_state({
        "post_type": next_type,
        "cat_index": cat_idx,
        "style_index": style_idx
    })
    print("Successfully completed workflow!")

if __name__ == "__main__":
    asyncio.run(main())
