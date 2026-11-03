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
# ২. ক্যাটাগরি ও বিশাল ইউনিক টপিক ব্যাংক
# ==========================================
CATEGORIES = [
    {
        "name": "পবিত্র কুরআনের বাণী",
        "prompt_hint": "পবিত্র কুরআনের একটি হৃদয়ছোঁয়া আয়াতের সরল বাংলা অনুবাদ (সূরার নাম ও আয়াত নম্বরসহ)",
        "sub_topics": ["রিজিক ও তাওয়াক্কুল", "ক্ষমা ও দয়া", "কষ্টের পর স্বস্তি", "সৎকর্মের পুরস্কার", "পিতামাতার প্রতি কর্তব্য", "মানসিক প্রশান্তি", "ন্যায়বিচার", "কৃতজ্ঞতা", "ধৈর্যশীলদের জয়", "তওবা ও ফিরে আসা"],
        "img_keywords": ["islamic mosque sunset dramatic", "open quran glowing lantern", "peaceful desert night stars", "golden islamic arch sunlight"]
    },
    {
        "name": "সহীহ হাদিসের শিক্ষা",
        "prompt_hint": "রাসূলুল্লাহ (সা.)-এর একটি সহীহ হাদিসের সরল বাংলা মূলভাব (গ্রন্থের নামসহ)",
        "sub_topics": ["আল্লাহর ওপর ভরসা", "নরম আচরণ", "প্রতিবেশীর অধিকার", "হালাল উপার্জন", "অহংকার বর্জন", "রাগ নিয়ন্ত্রণ", "অন্যের উপকার করা", "আমানত রক্ষা", "ক্ষমাশীলতা", "সত্যবাদিতা"],
        "img_keywords": ["madinah green dome aesthetic", "arabic lantern warm light", "peaceful olive tree sunlight", "islamic geometric art"]
    },
    {
        "name": "নবী-রাসুল ও সাহাবীদের উক্তি",
        "prompt_hint": "হযরত আলী (রা.), হযরত উমর (রা.), হযরত আবু বকর (রা.) বা হযরত উসমান (রা.)-এর অমূল্য বাণী",
        "sub_topics": ["প্রজ্ঞা ও জ্ঞান", "সাহস ও সত্য", "বন্ধুত্ব ও বিশ্বাস", "সময়ের মূল্য", "নীরবতার শক্তি", "বিপদে ধৈর্য", "নিজের ভুল সংশোধন", "দুনিয়ার ক্ষণস্থায়ী জীবন"],
        "img_keywords": ["old vintage book and candle", "desert caravan dramatic sky", "ancient archway sunlight", "starry night over desert"]
    },
    {
        "name": "ইসলামিক মনীষীদের বাণী",
        "prompt_hint": "ইমাম গাজ্জালী, জালালউদ্দিন রুমি, শেখ সাদী, ইবনে তাইমিয়া বা হাসান বসরী (রহ.)-এর জীবনমুখী উক্তি",
        "sub_topics": ["আত্মার পরিশুদ্ধি", "ভালোবাসা ও স্রষ্টা", "জ্ঞানের অন্বেষণ", "মানুষ চেনা", "অন্তরের আলো", "বিনয়", "লোভ বর্জন", "একাকীত্ব ও চিন্তা"],
        "img_keywords": ["sufi scholar silhouette warm light", "vintage library books", "autumn forest path sunlight", "raindrops on window glass"]
    },
    {
        "name": "বিশ্ববিখ্যাত মনীষীদের উক্তি",
        "prompt_hint": "সক্রেটিস, আইনস্টাইন, আব্রাহাম লিংকন, এ পি জে আব্দুল কালাম, কাজী নজরুল ইসলাম, রবীন্দ্রনাথ ঠাকুর বা হুমায়ূন আহমেদের বিখ্যাত বাংলা উক্তি",
        "sub_topics": ["স্বপ্ন ও সাফল্য", "পরিশ্রম ও দক্ষতা", "শিক্ষা ও মনুষ্যত্ব", "সততা", "জীবন দর্শন", "ব্যর্থতা থেকে শিক্ষা", "আত্মবিশ্বাস", "বই পড়ার গুরুত্ব"],
        "img_keywords": ["mountain peak climber sunrise", "vintage compass on map", "lone tree in green field", "glowing lightbulb dark background"]
    },
    {
        "name": "সমসাময়িক ও ঐতিহাসিক নেতাদের উক্তি",
        "prompt_hint": "মাহাথির মোহাম্মদ, রিসেপ তাইয়েপ এরদোয়ান, শেরে বাংলা ফজলুল হক, মওলানা ভাসানী বা নেলসন ম্যান্ডেলার দেশপ্রেম ও নেতৃত্বের বাণী",
        "sub_topics": ["নেতৃত্ব ও সাহস", "দেশপ্রেম ও দায়িত্ব", "সংকট মোকাবেলা", "ভবিষ্যৎ নির্মাণ", "একতা ও শৃঙ্খলা", "আত্মমর্যাদা", "তরুণ প্রজন্মের শক্তি"],
        "img_keywords": ["modern city skyline sunrise", "bridge over wide river", "eagle soaring in blue sky", "chess king piece dramatic"]
    },
    {
        "name": "পারিবারিক ও সম্পর্কের বন্ধন",
        "prompt_hint": "স্বামী-স্ত্রীর মধুর সম্পর্ক, বাবা-মায়ের ত্যাগ অথবা পরিবারের বন্ধন নিয়ে হৃদয়স্পর্শী বাংলা বাণী",
        "sub_topics": ["স্ত্রীর প্রতি সম্মান", "স্বামীর নীরব পরিশ্রম", "মায়ের দোয়া", "বাবার ছায়া", "সংসারের সুখ", "ক্ষমা ও সমঝোতা"],
        "img_keywords": ["two cups of coffee warm light", "cozy home window sunset", "flowers in glass vase sunlight", "green garden path morning"]
    }
]

# বিশাল ব্যাকআপ ব্যাংক (যেন নেটওয়ার্ক ফেইল করলেও কখনো পরপর একই বাণী না আসে)
RAW_BACKUP_QUOTES = [
    ("পবিত্র কুরআনের বাণী", "তোমরা আল্লাহর রহমত থেকে কখনো নিরাশ হয়ো না, তিনি সব গুনাহ ক্ষমা করতে পারেন।", "সূরা যুমার: ৫৩", "পবিত্র আল কুরআন", "মানুষ ভুল করে হতাশ হয়", "নিরাশ হয়ো না", "আল্লাহর ক্ষমার দরজা", "সবসময় খোলা", "islamic mosque night glowing"),
    ("পবিত্র কুরআনের বাণী", "যে ব্যক্তি আল্লাহর ওপর ভরসা করে, আল্লাহই তার জন্য যথেষ্ট হয়ে যান।", "সূরা তালাক: ৩", "পবিত্র আল কুরআন", "দুনিয়ার মানুষের ভরসা", "ক্ষণস্থায়ী হয়", "কিন্তু মহান আল্লাহর ভরসা", "চিরস্থায়ী আশ্রয়", "desert sunrise golden light"),
    ("পবিত্র কুরআনের বাণী", "তোমরা ধৈর্য ও সালাতের মাধ্যমে সাহায্য প্রার্থনা করো, আল্লাহ ধৈর্যশীলদের সাথে আছেন।", "সূরা বাকারা: ১৫৩", "পবিত্র আল কুরআন", "বিপদে অস্থির হলে", "কষ্ট আরও বাড়ে", "ধৈর্য ও নামাজে মেলে", "আসল সমাধান", "prayer mat sunlight mosque"),
    ("সহীহ হাদিসের শিক্ষা", "প্রকৃত শক্তিশালী সে নয় যে কুস্তিতে জেতে, শক্তিশালী তো সেই যে রাগের সময় নিজেকে নিয়ন্ত্রণ করে।", "সহীহ বুখারী: ৬১১৪", "রাসূলুল্লাহ (সা.)-এর বাণী", "রাগের মাথায় মানুষ", "নিজেকে হারিয়ে ফেলে", "রাগ থামাতে পারাই", "আসল বীরত্ব", "calm ocean waves sunset"),
    ("সহীহ হাদিসের শিক্ষা", "মুমিন কখনো এক গর্তে দুইবার পা দেয় না, সে তার অতীতের ভুল থেকে শিক্ষা নেয়।", "সহীহ বুখারী: ৬১৩৩", "রাসূলুল্লাহ (সা.)-এর বাণী", "ভুল করা মানুষের", "স্বাভাবিক স্বভাব", "কিন্তু একই ভুল বারবার করা", "বোকামির পরিচয়", "vintage compass on wooden table"),
    ("সহীহ হাদিসের শিক্ষা", "যে ব্যক্তি মানুষের প্রতি দয়া করে না, মহান আল্লাহও তার প্রতি দয়া করেন না।", "সহীহ মুসলিম: ২৩১৯", "রাসূলুল্লাহ (সা.)-এর বাণী", "কঠোর হৃদয়ের মানুষ", "শান্তি পায় না", "অন্যের প্রতি দয়াতেই মেলে", "রবের ভালোবাসা", "raindrops on green leaf"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "সত্য কথা বলে যদি একা হয়ে যাও তবুও ভয় পেয়ো না, কারণ সত্যের সাথে স্বয়ং আল্লাহ থাকেন।", "হযরত উমর (রা.)", "ইসলামের দ্বিতীয় খলিফা", "মিথ্যার ভিড় সবসময়", "অনেক বড় দেখায়", "কিন্তু সত্যের শক্তি", "সবার চেয়ে জয়ী", "lone tree mountain peak"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "জিহ্বা খুবই ছোট একটি অঙ্গ, কিন্তু এর একটি ভুল কথা মানুষের পুরো জীবন ভেঙে দিতে পারে।", "হযরত আলী (রা.)", "ইসলামের চতুর্থ খলিফা", "শরীরের আঘাত একদিন", "শুকিয়ে যায়", "কিন্তু কথার আঘাত", "হৃদয়ে থেকে যায়", "old book and feather pen"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "যখন কোনো মানুষ তোমাকে গোপনে উপদেশ দেয়, সে তোমাকে সম্মানিত করে; আর প্রকাশ্যে বললে অপমান করে।", "ইমাম শাফিয়ী (রহ.)", "প্রখ্যাত ইসলামিক ইমাম", "সবার সামনে ভুল ধরা", "অহংকারের কাজ", "গোপনে শুধরে দেওয়াই", "প্রকৃত বন্ধুত্ব", "two cups of tea sunset"),
    ("ইসলামিক মনীষীদের বাণী", "শব্দ দিয়ে আওয়াজ না বাড়িয়ে নিজের যুক্তির মান বাড়াও, কারণ মেঘের গর্জনে নয়, বৃষ্টির জলেই ফুল ফোটে।", "মাওলানা জালালউদ্দিন রুমি", "বিশ্বখ্যাত সুফি দার্শনিক", "চিৎকার চেঁচামেচি করলে", "সত্য প্রমাণ হয় না", "শান্ত ও সুন্দর কথাই", "হৃদয় জয় করে", "blooming flower in rain"),
    ("ইসলামিক মনীষীদের বাণী", "অকৃতজ্ঞ মানুষের পেছনে ছোটার চেয়ে একা থাকা ভালো, কারণ কাঁচ কখনো হীরার মূল্য বোঝে না।", "শেখ সাদী (রহ.)", "প্রখ্যাত ফারসি কবি", "ভুল মানুষের কাছে", "কদর পাওয়া যায় না", "সঠিক মানুষের কাছেই", "সম্মান মিলে", "glowing diamond dark background"),
    ("ইসলামিক মনীষীদের বাণী", "দুনিয়ার সাথে ততটুকুই সম্পর্ক রাখো যতটুকু এখানে থাকবে, আর পরকালের জন্য ততটুকু করো যতটুকু সেখানে থাকবে।", "হাসান বসরী (রহ.)", "প্রখ্যাত তাবেয়ী ও মনীষী", "দুনিয়ার জীবন আসলে", "কয়েক দিনের সফর", "আসল ঠিকানা হলো", "চিরস্থায়ী পরকাল", "starry night sky desert"),
    ("বিশ্ববিখ্যাত মনীষীদের উক্তি", "সাফল্যের মূল চাবিকাঠি হলো যখন সবাই হাল ছেড়ে দেয়, তখনো নিজের লক্ষ্যে অবিচল থেকে চেষ্টা চালিয়ে যাওয়া।", "এ পি জে আব্দুল কালাম", "বিজ্ঞানী ও সাবেক রাষ্ট্রপতি", "বাধা দেখলে অনেকেই", "থেমে যেতে চায়", "কিন্তু শেষ পর্যন্ত টিকে থাকলেই", "আসে সফলতা", "climber reaching mountain top"),
    ("বিশ্ববিখ্যাত মনীষীদের উক্তি", "বই কিনে কেউ কখনো দেউলিয়া হয় না, একটি ভালো বই মানুষের চিরজীবনের সবচেয়ে বিশ্বস্ত বন্ধু।", "সৈয়দ মুজতবা আলী", "প্রখ্যাত সাহিত্যিক ও লেখক", "অন্য সব সম্পদ একদিন", "ফুরিয়ে যেতে পারে", "কিন্তু অর্জিত জ্ঞান", "চিরকাল সাথে থাকে", "stack of vintage books library"),
    ("বিশ্ববিখ্যাত মনীষীদের উক্তি", "মেধা থাকলেই বড় হওয়া যায় না, বড় হতে হলে মেধার সাথে কঠোর পরিশ্রম ও সততার যোগ থাকতে হয়।", "আব্রাহাম লিংকন", "সাবেক মার্কিন প্রেসিডেন্ট", "শুধু প্রতিভা দিয়ে", "বেশিদূর যাওয়া যায় না", "পরিশ্রম ও সততাই গড়ে", "মহান ব্যক্তিত্ব", "sunrise over modern bridge"),
    ("সমসাময়িক ও ঐতিহাসিক নেতাদের উক্তি", "একটি জাতিকে ধ্বংস করতে অস্ত্রের প্রয়োজন হয় না, তাদের শিক্ষাব্যবস্থা ও নৈতিকতা নষ্ট করে দেওয়াই যথেষ্ট।", "মাহাথির মোহাম্মদ", "আধুনিক মালয়েশিয়ার রূপকার", "অস্ত্রের আঘাত থেকে", "ঘুরে দাঁড়ানো যায়", "কিন্তু নৈতিকতা হারালে", "জাতি পঙ্গু হয়", "modern city architecture sunset"),
    ("পারিবারিক ও সম্পর্কের বন্ধন", "পৃথিবীতে মায়ের দোয়ার চেয়ে বড় কোনো সুরক্ষা কবচ নেই, যা সন্তানকে হাজারো অদৃশ্য বিপদ থেকে বাঁচিয়ে রাখে।", "হুমায়ূন আহমেদ", "কথাসাহিত্যিক ও লেখক", "জীবনে সব সম্পর্ক", "স্বার্থের হতে পারে", "কিন্তু মা-বাবার ভালোবাসা", "নিঃস্বার্থ ও খাঁটি", "warm lantern light home window"),
    ("পারিবারিক ও সম্পর্কের বন্ধন", "সংসারে সুখী হতে চাইলে একে অপরের দোষ না খুঁজে গুণগুলোকে প্রশংসা করতে শিখুন, ভালোবাসা বহুগুণ বেড়ে যাবে।", "ডেল কার্নেগি", "মনোবিদ ও লেখক", "দোষ ধরা শুরু করলে", "দূরত্ব বাড়তে থাকে", "একটু প্রশংসা ও ছাড় দিলেই", "সংসার হয় জান্নাত", "peaceful garden path morning")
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
    return [" ".join(words[0:step]), " ".join(words[step:step*2]), " ".join(words[step*2:step*3]), " ".join(words[step*3:])]

# ==========================================
# ৪. মাল্টি-মডেল এআই জেনারেটর (ফটো ও ভিডিওতে কখনো একই বাণী আসবে না)
# ==========================================
def generate_unique_content(category_obj, history_lines):
    recent_quotes = [line.split("|||")[1][:35] for line in history_lines[-35:] if "|||" in line]
    avoid_str = " | ".join(recent_quotes[-12:]) if recent_quotes else "ধৈর্য ধরো"
    models = ["openai", "mistral", "llama"]

    for attempt in range(6):
        sub_topic = random.choice(category_obj["sub_topics"])
        seed = random.randint(100000, 9999999)
        model_name = models[attempt % len(models)]

        prompt = f"""তুমি 'দৃষ্টিকোণ' পেজের লেখক।
ক্যাটাগরি: {category_obj['name']} ({category_obj['prompt_hint']})
নির্দিষ্ট বিষয়: {sub_topic} (Unique ID: {seed})

নিয়মাবলি:
১. সম্পূর্ণ নতুন ও আনকমন একটি বাংলা বাণী বা উক্তি লিখবে।
২. সাবধান, এই পুরনো কথাগুলো ভুলেও দেওয়া যাবে না: "{avoid_str}"
৩. উক্তিটি ১২ থেকে ২২ শব্দের মধ্যে সংক্ষিপ্ত ও শক্তিশালী হতে হবে।

শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দাও:
{{
  "quote": "মূল বাংলা উক্তি বা বাণী (১২ থেকে ২২ শব্দের মধ্যে)",
  "author": "বক্তার নাম বা সূত্র (বাংলায়)",
  "role": "বক্তার সংক্ষিপ্ত পরিচয় বা পদবি (বাংলায়)",
  "box1_top": "১ম বক্সের ছোট লাইন (৩ শব্দ)",
  "box1_bold": "১ম বক্সের বোল্ড শব্দ (২ শব্দ)",
  "box2_top": "২য় বক্সের ছোট লাইন (৩ শব্দ)",
  "box2_bold": "২য় বক্সের বোল্ড শব্দ (২ শব্দ)",
  "voice_script": "ভিডিওর জন্য সম্পূর্ণ সাবলীল বাংলা ভয়েসওভার স্ক্রিপ্ট (৩ বাক্য)",
  "caption": "ফেসবুক পোস্টের জন্য সুন্দর বাংলা ক্যাপশন",
  "image_english_keyword": "4 words English visual scene description"
}}"""

        try:
            # POST রিকোয়েস্ট যাতে বড় প্রম্পট কখনোই ব্লক বা ক্যাশ না হয়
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
                            "role": clean_bengali_text(data.get("role", category_obj["name"])),
                            "box1_top": clean_bengali_text(data.get("box1_top", "আবেগের বশে নেওয়া")),
                            "box1_bold": clean_bengali_text(data.get("box1_bold", "ভুল সিদ্ধান্ত")),
                            "box2_top": clean_bengali_text(data.get("box2_top", "বিবেক ও ধৈর্যে মেলে")),
                            "box2_bold": clean_bengali_text(data.get("box2_bold", "প্রকৃত জয়")),
                            "voice_script": clean_bengali_text(data.get("voice_script", f"{q_text}। বাণীটি আমাদের জীবনের জন্য এক বড় শিক্ষা।")),
                            "caption": clean_bengali_text(data.get("caption", q_text)),
                            "img_keyword": data.get("image_english_keyword", random.choice(category_obj["img_keywords"]))
                        }
        except Exception as e:
            print(f"AI Attempt {attempt+1} ({model_name}) warning: {e}")
            time.sleep(2)

    # ব্যাকআপ থেকে শুধুমাত্র সেই বাণীই নেবে যা আগে কখনো পোস্ট হয়নি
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
                "voice_script": f"{q_text}। বাণীটি বলেছেন {auth}। আমাদের ব্যক্তিজীবনে এই শিক্ষাটি অত্যন্ত মূল্যবান।",
                "caption": f"{q_text} — কথাটি আমাদের সবাইকে নতুন করে ভাবতে শেখায়।",
                "img_keyword": img_q
            }

    # যদি সব শেষ হয়ে যায় তবে র‍্যান্ডম একটি নেবে
    item = random.choice(RAW_BACKUP_QUOTES)
    cat, q_text, auth, role, b1_t, b1_b, b2_t, b2_b, img_q = item
    parts = split_quote_into_4_parts(q_text)
    return {
        "category": cat, "quote": q_text,
        "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
        "author": auth, "role": role,
        "box1_top": b1_t, "box1_bold": b1_b,
        "box2_top": b2_t, "box2_bold": b2_b,
        "voice_script": f"{q_text}। বাণীটি বলেছেন {auth}।",
        "caption": q_text, "img_keyword": img_q
    }

# ==========================================
# ৫. প্রাসঙ্গিক ছবি ডাউনলোডার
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
# ৬. আপনার সংযুক্ত ৬টি ছবির আদলে ফটোকার্ড রেন্ডারার (৬টি স্টাইলই সচল)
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
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#000000; font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; color:#fff; }}
          .right-img {{ position:absolute; right:0; bottom:0; width:470px; height:860px; background:url('{thumb_url}') top center/cover no-repeat; -webkit-mask-image: linear-gradient(to right, transparent 0%, black 22%), linear-gradient(to top, transparent 0%, black 12%); }}
          .top-logo {{ position:absolute; top:38px; right:45px; z-index:5; }}
          .left-panel {{ position:relative; z-index:3; width:690px; height:100%; display:flex; flex-direction:column; justify-content:center; padding:60px 20px 60px 65px; }}
          .line-yellow {{ font-size:72px; font-weight:700; color:#ffea00; line-height:1.22; }}
          .line-white {{ font-size:68px; font-weight:700; color:#ffffff; line-height:1.22; margin-top:6px; }}
          .mid-bar {{ width:480px; height:5px; background:#ffea00; margin:28px 0; border-radius:3px; }}
          .author-row {{ margin-top:42px; display:flex; align-items:center; gap:18px; }}
          .dash {{ width:80px; height:5px; background:#ffea00; }}
          .author-txt {{ font-size:46px; font-weight:700; color:#ffffff; font-style:italic; }}
          .curved-underline {{ width:320px; height:18px; border-top:5px solid #ffea00; border-radius:50% 50% 0 0; margin-left:95px; margin-top:6px; }}
        </style></head><body>
          <div class="top-logo">{DRISHTYKON_EYE_SVG}</div>
          <div class="right-img"></div>
          <div class="left-panel">
            <div class="line-yellow">{content['part1']}</div>
            <div class="line-white">{content['part2']}</div>
            <div class="mid-bar"></div>
            <div class="line-yellow">{content['part3']}</div>
            <div class="line-white">{content['part4']}</div>
            <div class="author-row"><div class="dash"></div><div class="author-txt">{content['author']}</div></div>
            <div class="curved-underline"></div>
          </div>
        </body></html>"""
    elif s_type == 1:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#0b1320; font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; padding:75px 80px; display:flex; flex-direction:column; justify-content:space-between; color:#fff; }}
          .circle-decor {{ position:absolute; top:-140px; right:-140px; width:460px; height:460px; border-radius:50%; background:rgba(255,255,255,0.06); }}
          .top-row {{ display:flex; justify-content:space-between; align-items:center; position:relative; z-index:2; }}
          .yellow-pill {{ width:95px; height:10px; background:#f5b935; border-radius:10px; }}
          .headline {{ position:relative; z-index:2; margin-top:20px; }}
          .h-white {{ font-size:70px; font-weight:700; color:#ffffff; line-height:1.25; }}
          .h-gold {{ font-size:70px; font-weight:700; color:#f5b935; line-height:1.25; }}
          .boxes-wrap {{ position:relative; z-index:2; display:flex; align-items:center; justify-content:space-between; gap:24px; margin-top:30px; }}
          .box-left {{ flex:1; height:320px; border:2px solid #2d3b4e; border-radius:22px; background:rgba(17,27,43,0.9); padding:40px 35px; display:flex; flex-direction:column; justify-content:center; }}
          .b-left-sub {{ font-size:32px; color:#d0d7e2; line-height:1.4; margin-bottom:18px; }}
          .b-left-bold {{ font-size:50px; font-weight:700; color:#ffffff; }}
          .arrow {{ font-size:44px; color:#f5b935; font-weight:700; }}
          .box-right {{ flex:1; height:320px; border-radius:22px; background:#f5b935; padding:40px 35px; display:flex; flex-direction:column; justify-content:center; color:#0b1320; }}
          .b-right-sub {{ font-size:32px; color:#1a2230; font-weight:600; line-height:1.4; margin-bottom:18px; }}
          .b-right-bold {{ font-size:50px; font-weight:700; color:#0b1320; }}
          .footer-author {{ font-size:28px; color:#9ba8b8; font-weight:600; }}
        </style></head><body>
          <div class="circle-decor"></div>
          <div class="top-row"><div class="yellow-pill"></div>{DRISHTYKON_EYE_SVG}</div>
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
          body {{ width:1080px; height:1080px; background:linear-gradient(135deg, #2b0505 0%, #06260d 50%, #103818 100%); font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; display:flex; flex-direction:column; align-items:center; justify-content:space-between; padding:35px 50px; color:#fff; }}
          .top-frame {{ width:380px; height:310px; border:8px solid #ffffff; border-radius:6px; overflow:hidden; box-shadow:0 15px 40px rgba(0,0,0,0.7); transform:rotate(-1deg); position:relative; z-index:2; }}
          .top-frame img {{ width:100%; height:100%; object-fit:cover; }}
          .logo-pos {{ position:absolute; top:35px; right:45px; z-index:5; }}
          .red-brush {{ background:#e60000; color:#ffffff; padding:8px 50px; border-radius:12px; font-size:38px; font-weight:700; margin-top:-28px; position:relative; z-index:3; box-shadow:0 8px 25px rgba(0,0,0,0.6); }}
          .big-title {{ text-align:center; line-height:1.18; margin:10px 0; z-index:3; }}
          .t-yellow {{ font-size:62px; font-weight:700; color:#ffff00; text-shadow:0 4px 15px rgba(0,0,0,0.8); }}
          .t-white {{ font-size:58px; font-weight:700; color:#ffffff; text-shadow:0 4px 15px rgba(0,0,0,0.8); }}
          .paper-box {{ width:100%; background:#f7f4eb; color:#111111; border-radius:18px; padding:28px 42px; text-align:center; box-shadow:0 15px 40px rgba(0,0,0,0.65); border:3px dashed #d5cfc0; z-index:3; }}
          .p-quote {{ font-size:36px; font-weight:700; line-height:1.42; }}
          .p-red {{ color:#d90429; }}
          .bottom-author {{ text-align:center; z-index:3; }}
          .a-name {{ font-size:36px; font-weight:700; color:#ffffff; }}
          .a-role {{ font-size:25px; color:#dddddd; }}
        </style></head><body>
          <div class="logo-pos">{DRISHTYKON_EYE_SVG}</div>
          <div class="top-frame"><img src="{thumb_url}"/></div>
          <div class="red-brush">{content['category']}</div>
          <div class="big-title">
            <span class="t-yellow">{content['part1']}</span> <span class="t-white">{content['part2']}</span><br/>
            <span class="t-yellow">{content['part3']} {content['part4']}</span>
          </div>
          <div class="paper-box">
            <div class="p-quote"><span class="p-red">“</span>{content['part1']} {content['part2']} <span class="p-red">{content['part3']} {content['part4']}</span><span class="p-red">”</span></div>
          </div>
          <div class="bottom-author">
            <div class="a-name"><span style="color:#ffff00;">--</span> {content['author']}</div>
            <div class="a-role">{content['role']}</div>
          </div>
        </body></html>"""
    elif s_type == 3:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background: radial-gradient(circle at 80% 45%, #7b0d5b 0%, #240b47 45%, #070924 100%); font-family:'Hind Siliguri',sans-serif; position:relative; overflow:hidden; padding:55px 65px; color:#fff; }}
          .grid-overlay {{ position:absolute; inset:0; background-image: linear-gradient(rgba(255,255,255,0.04) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.04) 1px, transparent 1px); background-size: 45px 45px; z-index:0; }}
          .top-logo {{ position:absolute; top:38px; right:50px; z-index:5; }}
          .quote-area {{ position:relative; z-index:3; margin-top:55px; width:92%; }}
          .q-white {{ font-size:56px; font-weight:700; color:#ffffff; line-height:1.34; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .q-gold {{ font-size:56px; font-weight:700; color:#f7b731; line-height:1.34; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .bottom-left {{ position:absolute; left:65px; bottom:110px; z-index:4; width:480px; }}
          .author-gold {{ font-size:46px; font-weight:700; color:#f7b731; line-height:1.2; }}
          .role-white {{ font-size:32px; font-weight:700; color:#ffffff; margin-top:6px; }}
          .gold-line {{ width:380px; height:4px; background:linear-gradient(90deg, #f7b731, transparent); margin-top:16px; }}
          .person-box {{ position:absolute; right:35px; bottom:0; width:460px; height:520px; z-index:3; border-radius:240px 240px 0 0; overflow:hidden; border-top:5px solid #f7b731; border-left:5px solid #f7b731; box-shadow:-15px 0 45px rgba(0,0,0,0.6); }}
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
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#f4f3ef; font-family:'Noto Serif Bengali','Hind Siliguri',serif; position:relative; overflow:hidden; padding:55px 70px; color:#111; }}
          .green-brush {{ position:absolute; right:-120px; bottom:-120px; width:720px; height:950px; background:linear-gradient(135deg, #1b6ca8 0%, #0f6848 45%, #c81d25 100%); transform:rotate(-18deg); border-radius:120px; opacity:0.88; z-index:1; }}
          .date-top {{ position:absolute; top:42px; right:55px; z-index:5; text-align:right; font-family:'Hind Siliguri',sans-serif; }}
          .date-txt {{ font-size:28px; font-weight:700; color:#111; }}
          .red-curve {{ width:190px; height:12px; border-top:5px solid #c81d25; border-radius:50% 50% 0 0; margin-top:2px; }}
          .quote-wrap {{ position:relative; z-index:4; margin-top:45px; width:90%; }}
          .q-mark-top {{ display:flex; align-items:center; gap:20px; color:#b80c09; font-size:105px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-bottom:15px; }}
          .red-line {{ width:260px; height:3px; background:#b80c09; }}
          .txt-red {{ font-size:56px; font-weight:700; color:#b80c09; line-height:1.35; }}
          .txt-black {{ font-size:54px; font-weight:700; color:#111111; line-height:1.35; margin-top:6px; }}
          .q-mark-bot {{ display:flex; align-items:center; gap:20px; color:#b80c09; font-size:85px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-top:25px; }}
          .author-block {{ position:absolute; left:70px; bottom:160px; z-index:4; font-family:'Hind Siliguri',sans-serif; }}
          .a-row {{ display:flex; align-items:center; gap:14px; }}
          .red-sq {{ width:24px; height:24px; background:#b80c09; }}
          .a-title {{ font-size:38px; font-weight:700; color:#111; }}
          .a-sub {{ font-size:28px; font-weight:600; color:#222; margin-left:38px; margin-top:4px; }}
          .photo-cut {{ position:absolute; right:40px; bottom:0; width:450px; height:500px; z-index:3; border-radius:220px 220px 0 0; overflow:hidden; border:6px solid #ffffff; box-shadow:0 15px 40px rgba(0,0,0,0.35); }}
          .photo-cut img {{ width:100%; height:100%; object-fit:cover; }}
          .brand-badge {{ position:absolute; right:30px; bottom:25px; z-index:6; background:#111; color:#fff; padding:10px 24px; border-radius:40px; font-family:'Hind Siliguri',sans-serif; font-size:24px; font-weight:700; border:2px solid #c81d25; }}
        </style></head><body>
          <div class="green-brush"></div>
          <div class="date-top"><div class="date-txt">{bn_date}</div><div class="red-curve"></div></div>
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
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#000; font-family:'Noto Serif Bengali','Hind Siliguri',serif; position:relative; overflow:hidden; color:#fff; }}
          .full-photo {{ position:absolute; inset:0; background:url('{thumb_url}') center/cover no-repeat; }}
          .grad-shadow {{ position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.45) 0%, rgba(0,0,0,0.2) 35%, rgba(0,0,0,0.88) 70%, rgba(0,0,0,0.98) 100%); }}
          .top-bar {{ position:relative; z-index:3; display:flex; justify-content:space-between; align-items:center; padding:42px 55px; font-family:'Hind Siliguri',sans-serif; }}
          .date-pill {{ font-size:26px; font-weight:700; color:#fff; background:rgba(0,0,0,0.45); padding:8px 22px; border-radius:30px; }}
          .bottom-content {{ position:absolute; left:65px; right:65px; bottom:70px; z-index:3; }}
          .red-tag {{ display:inline-block; background:#d90429; color:#ffffff; padding:10px 28px; font-size:34px; font-weight:700; margin-bottom:24px; font-family:'Hind Siliguri',sans-serif; }}
          .main-headline {{ font-size:58px; font-weight:700; color:#ffffff; line-height:1.32; text-shadow:0 4px 20px rgba(0,0,0,0.9); margin-bottom:28px; }}
          .sub-footer {{ display:flex; justify-content:space-between; align-items:center; border-top:2px solid rgba(255,255,255,0.25); padding-top:18px; font-family:'Hind Siliguri',sans-serif; }}
          .src-author {{ font-size:32px; font-weight:700; color:#ffea00; }}
          .share-txt {{ font-size:24px; color:#dddddd; }}
        </style></head><body>
          <div class="full-photo"></div><div class="grad-shadow"></div>
          <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="bottom-content">
            <div class="red-tag">উৎস: {content['author']}</div>
            <div class="main-headline">{content['quote']}</div>
            <div class="sub-footer"><div class="src-author">✦ {content['category']}</div><div class="share-txt">দৃষ্টিকোণ • Drishtykon</div></div>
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
# ৭. প্রাকৃতিক বাংলা ভয়েস ও রিলস রেন্ডারার
# ==========================================
async def generate_natural_bengali_voice(script_text, final_voice_path="voice.mp3"):
    clean_text = script_text.replace("।", "। ... ").replace(",", ", ")
    comm = edge_tts.Communicate(clean_text, "bn-BD-PradeepNeural", rate="-4%", pitch="-1Hz")
    await comm.save("base_bn.mp3")

    studio_filter = (
        "equalizer=f=120:width_type=o:width=2:g=4.0,"
        "equalizer=f=3200:width_type=o:width=2:g=-3.0,"
        "acompressor=threshold=-18dB:ratio=3:attack=10:release=120:makeup=2,"
        "aecho=0.8:0.88:20:0.1"
    )
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", "base_bn.mp3",
            "-af", studio_filter,
            "-ar", "44100", final_voice_path
        ], check=True)
    except Exception:
        shutil.copy("base_bn.mp3", final_voice_path)

    return final_voice_path

async def render_reel_layers(content, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""
    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>body{{width:1080px;height:1920px;background:#090514;position:relative;overflow:hidden;margin:0;}}.photo{{width:100%;height:100%;background:url('{bg_url}') center/cover no-repeat;opacity:0.55;}}.grad{{position:absolute;inset:0;background:linear-gradient(180deg, rgba(7,9,36,0.75) 0%, rgba(36,11,71,0.55) 50%, rgba(0,0,0,0.92) 100%);}}</style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""
    ov_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@600;700&display=swap" rel="stylesheet"><style>body{{width:1080px;height:1920px;background:transparent;font-family:'Hind Siliguri',sans-serif;color:#fff;display:flex;flex-direction:column;justify-content:space-between;padding:95px 70px 140px 70px;margin:0;}}.top-row{{display:flex;justify-content:space-between;align-items:center;}}.red-badge{{background:#e60000;color:#fff;padding:12px 36px;border-radius:10px;font-size:32px;font-weight:700;}}.q-yellow{{font-size:62px;font-weight:700;color:#ffea00;line-height:1.3;}}.q-white{{font-size:58px;font-weight:700;color:#fff;line-height:1.3;margin-top:10px;}}.bar{{width:420px;height:6px;background:#ffea00;margin:28px 0;}}.a-name{{font-size:44px;font-weight:700;color:#f7b731;}}.a-role{{font-size:30px;color:#ddd;margin-top:4px;}}</style></head><body><div class="top-row"><div class="red-badge">{content['category']}</div>{DRISHTYKON_EYE_SVG}</div><div><div class="q-yellow">“{content['part1']}</div><div class="q-white">{content['part2']}</div><div class="bar"></div><div class="q-yellow">{content['part3']}</div><div class="q-white">{content['part4']}”</div><div style="margin-top:35px;"><div class="a-name">- {content['author']}</div><div class="a-role">{content['role']}</div></div></div><div style="height:60px;"></div></body></html>"""
    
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
            val = math.sin(2 * math.pi * 174.0 * t) * 0.35 + math.sin(2 * math.pi * 261.6 * t) * 0.25
            envelope = min(1.0, t / 1.5, (duration_sec - t) / 1.5)
            wav.writeframes(struct.pack('<h', max(-32767, min(32767, int(val * envelope * 3000)))))

async def build_alive_bengali_reel(content, bg_img_path, output_mp4="reel_video.mp4"):
    await render_reel_layers(content, bg_img_path)
    await generate_natural_bengali_voice(content["voice_script"], "voice.mp3")

    probe = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"], capture_output=True, text=True)
    duration = max(9.0, float(probe.stdout.strip()) + 2.2) if probe.stdout.strip() else 13.0
    generate_ambient_music("ambient.wav", duration)

    filter_complex = (
        f"[0:v]scale=1380:2450,zoompan=z='min(zoom+0.00065,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25[bg];"
        f"[bg][1:v]overlay=0:0[vid_ov];"
        f"[2:a]adelay=500|500,volume=1.65[v_aud];[3:a]volume=0.18[m_aud];"
        f"[v_aud][m_aud]amix=inputs=2:duration=longest,asplit=2[a_wave][a_out];"
        f"[a_wave]showwaves=s=660x90:mode=cline:rate=25:colors=yellow|cyan,format=yuva420p[waves];"
        f"[vid_ov][waves]overlay=(W-w)/2:1680[v_wave];"
        f"color=c=yellow:s=1080x16:d={duration:.2f}[bar];"
        f"[v_wave][bar]overlay=x='-W+(W*t/{duration:.2f})':y=1904:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y", "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_bg.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
        "-i", "voice.mp3", "-i", "ambient.wav",
        "-filter_complex", filter_complex, "-map", "[v_final]", "-map", "[a_out]",
        "-c:v", "libx264", "-preset", "ultrafast", "-pix_fmt", "yuv420p",
        "-c:a", "aac", "-b:a", "128k", "-shortest", output_mp4
    ]
    subprocess.run(cmd, check=True)
    return output_mp4

# ==========================================
# ৮. ফেসবুক পাবলিশার (ডাবল ট্রাই ও এরর হ্যান্ডলিংসহ)
# ==========================================
def post_photo_to_facebook(image_path, caption_text):
    time.sleep(random.randint(10, 25))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    for attempt in range(2):
        try:
            with open(image_path, "rb") as img_f:
                resp = requests.post(url, data={"caption": caption_text, "access_token": FB_ACCESS_TOKEN}, files={"source": img_f}, timeout=90)
            if resp.status_code == 200:
                print("Photo posted successfully!")
                return
            print(f"Photo attempt {attempt+1} response:", resp.text)
        except Exception as e:
            print(f"Photo upload error: {e}")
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
            print("Video attempt response:", resp.text)
        except Exception as e:
            print(f"Video upload error: {e}")
        time.sleep(5)
    resp.raise_for_status()

# ==========================================
# ৯. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    # আগের চেয়ে ভিন্ন ক্যাটাগরি ও স্টাইল নির্বাচন নিশ্চিত করা
    last_cat = state.get("cat_index", 0)
    cat_idx = (last_cat + random.randint(1, len(CATEGORIES) - 1)) % len(CATEGORIES)
    style_idx = (state.get("style_index", 0) + 1) % 6
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    content = generate_unique_content(category_obj, history)

    # সাথে সাথে হিস্টোরি সেভ করা যাতে পরের রানে ভুলেও এই বাণী আর না আসে
    save_to_history(content["quote"])

    full_caption = f"{content['caption']} ✨\n\n❝ {content['quote']} ❞\n- {content['author']} ({content['role']})\n\n#দৃষ্টিকোণ #Drishtykon #বাণী #অনুপ্রেরণা #জীবনবোধ"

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

    save_state({"post_type": next_type, "cat_index": cat_idx, "style_index": style_idx})
    print("Workflow completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
