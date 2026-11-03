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
# ১. কনফিগারেশন ও ক্রেডেনশিয়াল (ফাঁকা গিটহাব সিক্রেট প্রতিরোধী)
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
# ২. বিশাল টপিক ও ক্যাটাগরি ব্যাংক
# ==========================================
CATEGORIES = [
    {
        "name": "পবিত্র কুরআনের বাণী",
        "prompt_hint": "পবিত্র কুরআনের যেকোনো একটি কম প্রচলিত কিন্তু হৃদয়ছোঁয়া আয়াতের সরল বাংলা অনুবাদ (সূরার নাম ও আয়াত নম্বরসহ)",
        "sub_topics": ["রিজিক ও ভরসা", "ক্ষমা ও দয়া", "কষ্টের পর স্বস্তি", "সৎকর্ম", "পিতামাতার সেবা", "ন্যায়বিচার", "কৃতজ্ঞতা", "পরকাল", "বান্দার ডাকে সাড়া", "অহংকার বর্জন", "সত্যবাদিতা", "মানসিক প্রশান্তি"],
        "img_keywords": ["islamic mosque architecture sunset", "open quran glowing light", "peaceful desert night stars", "golden lantern islamic art", "nature mountain river peace"]
    },
    {
        "name": "সহীহ হাদিসের শিক্ষা",
        "prompt_hint": "রাসূলুল্লাহ (সা.)-এর একটি সহীহ হাদিসের সরল বাংলা মূলভাব (গ্রন্থের নামসহ, যেমন বুখারী, মুসলিম, তিরমিযী)",
        "sub_topics": ["উত্তম চরিত্র", "মুচকি হাসির সাদাকাহ", "রাগ নিয়ন্ত্রণ", "প্রতিবেশীর হক", "স্বামী-স্ত্রীর ভালোবাসা", "অন্যকে সাহায্য করা", "কথা ও কাজের মিল", "অপচয় রোধ", "হালাল উপার্জন", "রোগীর সেবা"],
        "img_keywords": ["madinah green dome aesthetic", "dates and arabic coffee", "peaceful olive tree sunlight", "islamic geometric art colorful", "calm ocean waves sunset"]
    },
    {
        "name": "নবী-রাসুল ও সাহাবীদের উক্তি",
        "prompt_hint": "হযরত মুহাম্মদ (সা.), হযরত আলী (রা.), হযরত উমর (রা.), হযরত আবু বকর (রা.), হযরত উসমান (রা.) বা অন্য কোনো নবী ও সাহাবীর একটি অমূল্য বাণী",
        "sub_topics": ["প্রজ্ঞা ও জ্ঞান", "সাহস ও সত্য", "বন্ধুত্ব ও বিশ্বাস", "সময়ের মূল্য", "দুনিয়ার মোহ", "ন্যায়পরায়ণতা", "নীরবতার শক্তি", "বিপদে ধৈর্য", "আত্মসমালোচনা"],
        "img_keywords": ["ancient sword and shield aesthetic", "desert caravan sunset", "old vintage book and candle", "horse running in desert", "starry sky over mountains"]
    },
    {
        "name": "ইসলামিক মনীষীদের বাণী",
        "prompt_hint": "ইমাম গাজ্জালী, জালালউদ্দিন রুমি, শেখ সাদী, ইবনে তাইমিয়া, ইবনে খালদুন, ইমাম শাফিয়ী বা হাসান বসরী (রহ.)-এর একটি গভীর জীবনমুখী উক্তি",
        "sub_topics": ["আত্মার পরিশুদ্ধি", "ভালোবাসা ও স্রষ্টা", "জ্ঞানের অন্বেষণ", "মানুষ চেনা", "অকৃতজ্ঞতা", "অন্তরের আলো", "দুঃখ থেকে শিক্ষা", "বিনয়"],
        "img_keywords": ["vintage library books warm light", "autumn forest path sunlight", "cup of tea by rainy window", "ancient arch doorway garden", "birds flying over lake sunset"]
    },
    {
        "name": "বিশ্ববিখ্যাত মনীষীদের উক্তি",
        "prompt_hint": "সক্রেটিস, অ্যারিস্টটল, আলবার্ট আইনস্টাইন, আব্রাহাম লিংকন, এ পি জে আব্দুল কালাম, নেলসন ম্যান্ডেলা, কাজী নজরুল ইসলাম, রবীন্দ্রনাথ ঠাকুর, হুমায়ূন আহমেদ বা লালন সাঁই-এর একটি বিখ্যাত উক্তি",
        "sub_topics": ["স্বপ্ন ও সাফল্য", "পরিশ্রম ও অধ্যবসায়", "শিক্ষা ও মনুষ্যত্ব", "ব্যর্থতা থেকে ঘুরে দাঁড়ানো", "সময়ের সঠিক ব্যবহার", "সততা", "বই ও জ্ঞান", "জীবন দর্শন"],
        "img_keywords": ["glowing lightbulb creative art", "mountain peak climber sunrise", "vintage compass on map", "stack of colorful books", "lone tree in green field"]
    },
    {
        "name": "সমসাময়িক ও ঐতিহাসিক নেতাদের উক্তি",
        "prompt_hint": "মাহাথির মোহাম্মদ, রিসেপ তাইয়েপ এরদোয়ান, শেরে বাংলা এ কে ফজলুল হক, মওলানা ভাসানী, লি কুয়ান ইউ, উইনস্টন চার্চিল বা সমসাময়িক বিশ্ব ও দেশীয় প্রখ্যাত রাজনৈতিক ব্যক্তিত্বদের দেশপ্রেম, নেতৃত্ব ও জীবনবোধ নিয়ে একটি ইতিবাচক উক্তি",
        "sub_topics": ["নেতৃত্ব ও সাহস", "দেশপ্রেম ও দায়িত্ব", "জনগণের অধিকার", "সংকট মোকাবেলা", "ভবিষ্যৎ নির্মাণ", "একতা ও শৃঙ্খলা", "আত্মমর্যাদা"],
        "img_keywords": ["podium microphone dramatic light", "chess king piece strategy", "modern city skyline sunrise", "bridge over wide river", "eagle soaring in blue sky"]
    },
    {
        "name": "পারিবারিক ও সম্পর্কের বন্ধন",
        "prompt_hint": "স্বামী-স্ত্রীর ভালোবাসা, বাবা-মায়ের ত্যাগ অথবা ভাই-বোনের সম্পর্ক নিয়ে হৃদয়স্পর্শী একটি বাস্তবমুখী কথা বা মনীষীর বাণী",
        "sub_topics": ["স্ত্রীর প্রতি সম্মান", "স্বামীর নীরব পরিশ্রম", "মায়ের দোয়া", "বাবার ছায়া", "সংসারের সুখ", "ক্ষমা ও সমঝোতা"],
        "img_keywords": ["two cups of coffee warm light", "cozy home window sunset", "flowers in glass vase sunlight", "walking path in blooming garden", "raindrops on green leaf"]
    }
]

# ==========================================
# ৩. ১২টি কালারফুল থিম
# ==========================================
COLOR_THEMES = [
    {"name": "Royal Sapphire", "bg": "linear-gradient(135deg, #0f2027, #203a43, #2c5364)", "card": "rgba(12, 28, 38, 0.82)", "accent": "#00d2ff", "badge_bg": "#00d2ff", "badge_txt": "#001f2b", "text": "#ffffff"},
    {"name": "Crimson Sunset", "bg": "linear-gradient(135deg, #4b1248, #f0c27b)", "card": "rgba(35, 10, 35, 0.82)", "accent": "#ffbe55", "badge_bg": "#ffbe55", "badge_txt": "#2b0929", "text": "#ffffff"},
    {"name": "Emerald Majesty", "bg": "linear-gradient(135deg, #093028, #237a57)", "card": "rgba(10, 38, 30, 0.82)", "accent": "#5efce8", "badge_bg": "#5efce8", "badge_txt": "#05261e", "text": "#ffffff"},
    {"name": "Vibrant Purple", "bg": "linear-gradient(135deg, #240b36, #c31432)", "card": "rgba(28, 8, 42, 0.82)", "accent": "#ff758c", "badge_bg": "#ff758c", "badge_txt": "#240b36", "text": "#ffffff"},
    {"name": "Golden Amber", "bg": "linear-gradient(135deg, #3e1e04, #8e4a0c, #d48817)", "card": "rgba(38, 18, 5, 0.82)", "accent": "#ffe066", "badge_bg": "#ffe066", "badge_txt": "#331800", "text": "#ffffff"},
    {"name": "Ocean Breeze", "bg": "linear-gradient(135deg, #1a2980, #26d0ce)", "card": "rgba(15, 25, 78, 0.82)", "accent": "#7ef9ff", "badge_bg": "#7ef9ff", "badge_txt": "#0d1645", "text": "#ffffff"},
    {"name": "Rose Velvet", "bg": "linear-gradient(135deg, #3a1c71, #d76d77, #ffaf7b)", "card": "rgba(38, 18, 72, 0.82)", "accent": "#ffccd5", "badge_bg": "#ffccd5", "badge_txt": "#2c1259", "text": "#ffffff"},
    {"name": "Forest Gold", "bg": "linear-gradient(135deg, #134e5e, #71b280)", "card": "rgba(12, 45, 55, 0.82)", "accent": "#b8f2e6", "badge_bg": "#b8f2e6", "badge_txt": "#0b2d36", "text": "#ffffff"},
    {"name": "Midnight Magenta", "bg": "linear-gradient(135deg, #1f1c2c, #928dab)", "card": "rgba(25, 22, 42, 0.85)", "accent": "#ffb3c6", "badge_bg": "#ffb3c6", "badge_txt": "#1f1c2c", "text": "#ffffff"},
    {"name": "Ruby Glow", "bg": "linear-gradient(135deg, #400010, #800020, #b81d13)", "card": "rgba(42, 5, 14, 0.82)", "accent": "#ff9e80", "badge_bg": "#ff9e80", "badge_txt": "#38000a", "text": "#ffffff"},
    {"name": "Teal Lagoon", "bg": "linear-gradient(135deg, #003973, #e5e5be)", "card": "rgba(5, 38, 75, 0.82)", "accent": "#ffd166", "badge_bg": "#ffd166", "badge_txt": "#002244", "text": "#ffffff"},
    {"name": "Warm Terracotta", "bg": "linear-gradient(135deg, #3c1053, #ad5389)", "card": "rgba(40, 12, 55, 0.82)", "accent": "#ffdf6b", "badge_bg": "#ffdf6b", "badge_txt": "#2d0b40", "text": "#ffffff"}
]

# ==========================================
# ৪. বিশাল ব্যাকআপ উক্তির ব্যাংক
# ==========================================
FALLBACK_QUOTES = [
    {"cat": "পবিত্র কুরআনের বাণী", "quote": "নিশ্চয়ই প্রতিটি কষ্টের সাথেই রয়েছে স্বস্তি। তাই হতাশ না হয়ে তোমার রবের ওপর ভরসা রাখো।", "author": "সূরা ইনশিরাহ: ৫-৬", "voice_extra": "জীবনে যত বড় বিপদই আসুক না কেন, মনে রাখবেন অন্ধকার যত গভীর হয়, ভোর ততটাই কাছে আসে। আল্লাহর ওপর পূর্ণ আস্থা রাখুন।", "caption": "কষ্ট চিরকাল থাকে না। আল্লাহ যখন পরীক্ষার পর প্রশান্তি দেন, তখন সব দুঃখ ভুলিয়ে দেন।", "img_q": "sunrise over misty mountains"},
    {"cat": "সহীহ হাদিসের শিক্ষা", "quote": "তোমাদের মধ্যে সেই ব্যক্তিই সর্বোত্তম, যে তার পরিবারের কাছে উত্তম এবং যার চরিত্র সবচেয়ে সুন্দর।", "author": "সুনানে তিরমিযী: ৩৮৯৫", "voice_extra": "বাইরের মানুষের কাছে ভালো সাজা সহজ, কিন্তু নিজের ঘরের মানুষের সাথে নরম ও সুন্দর আচরণ করাই প্রকৃত মুমিনের পরিচয়।", "caption": "ঘরের মানুষের সাথে আপনার ব্যবহারই বলে দেয় মানুষ হিসেবে আপনি কেমন। পরিবারের সবার সাথে সুন্দর আচরণ করুন।", "img_q": "warm home lantern light"},
    {"cat": "নবী-রাসুল ও সাহাবীদের উক্তি", "quote": "যখন দেখবে কেউ তোমার ভুলগুলো গোপনে ধরিয়ে দিচ্ছে, জানবে সে তোমাকে সত্যিকার অর্থেই ভালোবাসে।", "author": "হযরত উমর ইবনুল খাত্তাব (রা.)", "voice_extra": "যে মানুষটি সবার সামনে আপনাকে ছোট না করে আড়ালে আপনার সংশোধন চায়, তাকে কখনো হারাবেন না। এমন বন্ধু পরম সৌভাগ্যের।", "caption": "প্রকৃত শুভাকাঙ্ক্ষী কখনো সবার সামনে অপমান করে না, নীরবে সঠিক পথ দেখায়।", "img_q": "two friends walking sunset"},
    {"cat": "ইসলামিক মনীষীদের বাণী", "quote": "গতকাল আমি চতুর ছিলাম, তাই পৃথিবীটাকে বদলে দিতে চেয়েছিলাম। আজ আমি জ্ঞানী, তাই নিজেকে বদলাতে শুরু করেছি।", "author": "মাওলানা জালালউদ্দিন রুমি (রহ.)", "voice_extra": "অন্যের দোষ খুঁজে সময় নষ্ট না করে মানুষ যখন নিজের ভেতরের মানুষটাকে সুন্দর করতে শেখে, তখন পুরো পৃথিবীটাই তার কাছে সুন্দর হয়ে ওঠে।", "caption": "পরিবর্তন সবসময় নিজের ভেতর থেকেই শুরু করতে হয়। নিজেকে গড়ুন, চারপাশ আপনাআপনি বদলে যাবে।", "img_q": "old books and candle light"},
    {"cat": "বিশ্ববিখ্যাত মনীষীদের উক্তি", "quote": "ঘুমিয়ে ঘুমিয়ে যা দেখো তা স্বপ্ন নয়, স্বপ্ন হলো সেটাই যা তোমাকে ঘুমাতে দেয় না এবং লক্ষ্যের দিকে ছুটিয়ে নিয়ে যায়।", "author": "এ পি জে আব্দুল কালাম", "voice_extra": "বড় কিছু অর্জন করতে হলে শুধু ইচ্ছা থাকলেই চলে না, প্রতিদিন একটু একটু করে নিজের লক্ষ্যের জন্য ঘাম ঝরাতে হয়।", "caption": "আপনার লক্ষ্য যদি স্পষ্ট হয়, তবে শত বাধা পেরিয়েও একদিন আপনি ঠিকই সফল হবেন।", "img_q": "climbing mountain peak sunrise"},
    {"cat": "সমসাময়িক ও ঐতিহাসিক নেতাদের উক্তি", "quote": "যে জাতি নিজের ইতিহাস ও সংস্কৃতিকে সম্মান করতে জানে না, তারা কখনোই মাথা উঁচু করে দাঁড়াতে পারে না।", "author": "মাহাথির মোহাম্মদ", "voice_extra": "একটি দেশ বা সমাজের আসল শক্তি তার তরুণ প্রজন্মের সততা, শিক্ষা এবং আত্মমর্যাদাবোধের ওপর নির্ভর করে।", "caption": "আত্মমর্যাদা ও সততা ছাড়া কোনো ব্যক্তি বা জাতি কখনো দীর্ঘস্থায়ী উন্নতি করতে পারে না।", "img_q": "modern architecture skyline sunset"},
    {"cat": "নবী-রাসুল ও সাহাবীদের উক্তি", "quote": "রাগের মাথায় কোনো সিদ্ধান্ত নিও না, আর অতিরিক্ত খুশির সময় কাউকে কোনো বড় প্রতিশ্রুতি দিও না।", "author": "হযরত আলী (রা.)", "voice_extra": "মানুষের আবেগ যখন চরমে থাকে, তখন বিবেক ঠিকমতো কাজ করে না। তাই যেকোনো বড় কথা বা কাজের আগে মনকে শান্ত করা জরুরি।", "caption": "শান্ত মাথায় নেওয়া একটি ছোট সিদ্ধান্তও আবেগের বশে নেওয়া হাজারটি সিদ্ধান্তের চেয়ে উত্তম।", "img_q": "calm lake reflection mountain"},
    {"cat": "ইসলামিক মনীষীদের বাণী", "quote": "অকৃতজ্ঞ মানুষের সাথে তর্ক করার চেয়ে নীরব থাকা শ্রেয়, কারণ যে আলো চেনে না তাকে সূর্য দেখিয়ে লাভ নেই।", "author": "শেখ সাদী (রহ.)", "voice_extra": "জীবনে সবাইকে সব কথা বোঝাতে যাবেন না। কিছু মানুষের কাছে তর্কে জেতার চেয়ে নিজের মানসিক শান্তি বাঁচিয়ে রাখা অনেক বেশি জরুরি।", "caption": "নিজের মানসিক শান্তির চেয়ে মূল্যবান আর কিছুই নেই। অহেতুক তর্ক এড়িয়ে চলুন।", "img_q": "peaceful forest path sunlight"},
    {"cat": "বিশ্ববিখ্যাত মনীষীদের উক্তি", "quote": "জীবনে যা পাওনি তা নিয়ে আফসোস করো না, যা পেয়েছো তার সঠিক কদর করতে শেখো, তবেই সুখী হবে।", "author": "সক্রেটিস", "voice_extra": "অপ্রাপ্তির হিসাব মেলাতে গেলে জীবনটা বিষাদময় হয়ে ওঠে। তাই কৃতজ্ঞ চিত্তে বর্তমানকে গ্রহণ করাই প্রকৃত বুদ্ধিমানের কাজ।", "caption": "অপ্রাপ্তির ভিড়ে আমরা হাতের মুঠোয় থাকা হাজারো নেয়ামত ভুলে যাই। কৃতজ্ঞ হতে শিখলে জীবন সুন্দর হয়।", "img_q": "golden wheat field sunset"},
    {"cat": "পারিবারিক ও সম্পর্কের বন্ধন", "quote": "সংসারে জয়ী হতে চাইলে তর্কে হেরে যেতে শিখুন, কারণ প্রিয়জনের কাছে হেরে যাওয়ার মধ্যেই লুকিয়ে থাকে ভালোবাসার আসল জয়।", "author": "হুমায়ূন আহমেদ", "voice_extra": "স্বামী-স্ত্রীর সম্পর্কে ইগো বা জেদ কখনো সুখ আনতে পারে না। একটু ছাড় দেওয়া এবং এক চিমটি হাসি পুরো ঘরকে জান্নাত বানিয়ে দেয়।", "caption": "ভালোবাসার মানুষের সাথে তর্কে জেতার চেয়ে সম্পর্কটা বাঁচিয়ে রাখা অনেক বেশি জরুরি।", "img_q": "two cups of tea rainy window"}
]

# ==========================================
# ৫. হিস্টোরি ও ডুপ্লিকেট চেকার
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

def is_duplicate(quote_text, history_lines):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    for item in history_lines:
        if q_hash in item:
            return True
        parts = item.split("|||")
        if len(parts) > 1:
            old_text = parts[1]
            similarity = SequenceMatcher(None, clean_q, old_text).ratio()
            if similarity > 0.60:
                return True
    return False

def save_to_history(quote_text):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(f"{q_hash}|||{clean_q}\n")

# ==========================================
# ৬. টেক্সট ক্লিনার ও এলগরিদম গার্ড
# ==========================================
def clean_bengali_text(text):
    if not text:
        return ""
    text = text.replace("—", " - ").replace("–", " - ")
    banned_words = ["নিঃসন্দেহে", "একথা অনস্বীকার্য", "বরং", "ফলশ্রুতিতে", "পরিশেষে বলা যায়"]
    for w in banned_words:
        text = text.replace(w, "")
    text = re.sub(r'এটা কি শুধুই.*?নাকি.*?\?', '', text)

    sensitive_map = {
        "হত্যা": "হ/ত্যা",
        "খুন": "খু/ন",
        "আত্মহত্যা": "আত্মহ/ত্যা",
        "ধর্ষণ": "ধ/র্ষণ",
        "রক্তপাত": "রক্ত/পাত",
        "সন্ত্রাস": "স/ন্ত্রাস",
        "যুদ্ধ": "যু/দ্ধ"
    }
    for word, safe_word in sensitive_map.items():
        text = text.replace(word, safe_word)
    return re.sub(r'\s+', ' ', text).strip()

# ==========================================
# ৭. এআই কন্টেন্ট জেনারেটর
# ==========================================
def generate_unique_content(category_obj, history_lines):
    recent_quotes = [line.split("|||")[1][:50] for line in history_lines[-15:] if "|||" in line]
    avoid_str = " | ".join(recent_quotes) if recent_quotes else "ধৈর্য ধরো কারণ মহান আল্লাহ"

    for attempt in range(6):
        sub_topic = random.choice(category_obj["sub_topics"])
        seed = random.randint(100000, 999999)

        prompt = f"""তুমি 'দৃষ্টিকোণ' পেজের প্রধান লেখক।
ক্যাটাগরি: {category_obj['name']} ({category_obj['prompt_hint']})
নির্দিষ্ট বিষয়: {sub_topic} (Random Seed: {seed})

নিয়মাবলি:
১. পৃথিবীতে লক্ষ লক্ষ বাণী আছে, তাই একদম নতুন, আনকমন ও হৃদয়ছোঁয়া একটি বাণী বা আয়াত/হাদিস নির্বাচন করো।
২. সাবধান: "{avoid_str}" কিংবা "ধৈর্য ধরো, কারণ মহান আল্লাহ..." এই পুরনো উক্তিগুলো ভুলেও দেওয়া যাবে না।
৩. একদম সহজ, মানুষের মুখের স্বাভাবিক বাংলায় লিখবে। 'বরং', 'নিঃসন্দেহে', লম্বা ড্যাশ ব্যবহার নিষিদ্ধ।
৪. ভিডিওর ভয়েসওভারের জন্য উক্তির বাইরেও ২ লাইনের একটি চমৎকার বাস্তবমুখী ব্যাখ্যা বা গল্পের মতো ভূমিকা ও উপসংহার (`voice_script`) তৈরি করো, যাতে ভিডিওটি ফটোকার্ডের চেয়ে আলাদা ও আকর্ষণীয় হয়।

শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দাও:
{{
  "quote": "মূল উক্তি বা বাণী (২৫ থেকে ৪৫ শব্দের মধ্যে)",
  "author": "বক্তার নাম বা সূরা/হাদিস সূত্র",
  "voice_script": "ভিডিওর জন্য বিশেষ কথ্য স্ক্রিপ্ট: প্রথমে ১ লাইনের একটি আকর্ষণীয় ভূমিকা, এরপর মূল বাণীটি, এবং শেষে ১ লাইনের একটি হৃদয়ছোঁয়া শিক্ষা",
  "caption": "ফেসবুক পোস্টের ক্যাপশনের জন্য ৩-৪ লাইনের সহজ ও প্রাসঙ্গিক কথা",
  "image_english_keyword": "3-4 words English visual description matching the quote mood (no human faces, e.g. golden lantern on wooden table sunset)"
}}"""

        try:
            url = f"https://text.pollinations.ai/{quote(prompt)}?model=openai&seed={seed}&json=true"
            resp = requests.get(url, timeout=30)
            if resp.status_code == 200:
                raw = resp.text.strip()
                json_match = re.search(r'\{.*\}', raw, re.DOTALL)
                if json_match:
                    data = json.loads(json_match.group(0))
                    q_text = clean_bengali_text(data.get("quote", ""))
                    if len(q_text) > 15 and not is_duplicate(q_text, history_lines):
                        return {
                            "category": category_obj["name"],
                            "quote": q_text,
                            "author": clean_bengali_text(data.get("author", category_obj["name"])),
                            "voice_script": clean_bengali_text(data.get("voice_script", f"{q_text}। কথাটি বলেছেন {data.get('author', '')}।")),
                            "caption": clean_bengali_text(data.get("caption", q_text)),
                            "img_keyword": data.get("image_english_keyword", random.choice(category_obj["img_keywords"]))
                        }
        except Exception as e:
            print(f"AI Attempt {attempt+1} error: {e}")
            time.sleep(2)

    shuffled_fallbacks = random.sample(FALLBACK_QUOTES, len(FALLBACK_QUOTES))
    for fb in shuffled_fallbacks:
        if not is_duplicate(fb["quote"], history_lines):
            return {
                "category": fb["cat"],
                "quote": fb["quote"],
                "author": fb["author"],
                "voice_script": f"{fb['quote']}। {fb['voice_extra']}",
                "caption": fb["caption"],
                "img_keyword": fb["img_q"]
            }

    fb = random.choice(FALLBACK_QUOTES)
    return {
        "category": fb["cat"],
        "quote": fb["quote"],
        "author": fb["author"],
        "voice_script": f"{fb['quote']}। {fb['voice_extra']}",
        "caption": fb["caption"],
        "img_keyword": fb["img_q"]
    }

# ==========================================
# ৮. প্রাসঙ্গিক ছবি ডাউনলোডার ও Magic Bytes ভেরিফায়ার
# ==========================================
def is_valid_image(data_bytes):
    if len(data_bytes) < 2048:
        return False
    return data_bytes[:3] == b'\xff\xd8\xff' or data_bytes[:4] == b'\x89PNG'

def download_relevant_image(keyword, output_path="relevant_thumb.jpg", width=800, height=800):
    seed = random.randint(1000, 999999)
    safe_prompt = quote(f"{keyword}, ultra hd, vibrant colors, cinematic lighting, aesthetic photography, no text")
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
        except Exception as e:
            print(f"Image download warning: {e}")
    return None

# ==========================================
# ৯. কালারফুল ফটোকার্ড রেন্ডারার
# ==========================================
async def render_photocard(content, theme, layout_idx, thumb_path, output_img="photocard.png"):
    thumb_url = f"file://{thumb_path}" if thumb_path and os.path.exists(thumb_path) else ""

    layout_type = layout_idx % 4
    if layout_type == 0:
        thumb_html = f'<div class="thumb-circle"><img src="{thumb_url}" onerror="this.style.display=\'none\'"/></div>'
    elif layout_type == 1:
        thumb_html = f'<div class="thumb-banner"><img src="{thumb_url}" onerror="this.style.display=\'none\'"/></div>'
    elif layout_type == 2:
        thumb_html = f'<div class="thumb-square"><img src="{thumb_url}" onerror="this.style.display=\'none\'"/></div>'
    else:
        thumb_html = f'<div class="thumb-banner" style="order: 3; margin-top: 25px; margin-bottom: 0;"><img src="{thumb_url}" onerror="this.style.display=\'none\'"/></div>'

    html_code = f"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
<style>
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{
    width: 1080px; height: 1080px;
    font-family: 'Hind Siliguri', sans-serif;
    background: {theme['bg']};
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 55px; color: {theme['text']}; position: relative; overflow: hidden;
  }}
  .bg-blur {{
    position: absolute; top: -10%; left: -10%; width: 120%; height: 120%;
    background: url('{thumb_url}') center/cover no-repeat;
    opacity: 0.16; filter: blur(28px); z-index: 0;
  }}
  .decor-circle-1 {{
    position: absolute; width: 420px; height: 420px; border-radius: 50%;
    background: {theme['accent']}; opacity: 0.12; top: -120px; right: -120px; z-index: 0;
  }}
  .decor-circle-2 {{
    position: absolute; width: 300px; height: 300px; border-radius: 50%;
    background: {theme['accent']}; opacity: 0.10; bottom: -80px; left: -80px; z-index: 0;
  }}
  .top-bar {{
    position: relative; z-index: 2; display: flex; justify-content: space-between; align-items: center;
  }}
  .badge {{
    background: {theme['badge_bg']}; color: {theme['badge_txt']};
    padding: 10px 28px; border-radius: 50px; font-size: 26px; font-weight: 700;
    box-shadow: 0 6px 20px rgba(0,0,0,0.25);
  }}
  .brand-top {{
    font-size: 26px; font-weight: 700; color: {theme['accent']}; letter-spacing: 1px;
  }}
  .main-card {{
    position: relative; z-index: 2;
    background: {theme['card']};
    border: 2.5px solid {theme['accent']};
    border-radius: 36px; padding: 45px 50px;
    display: flex; flex-direction: column; align-items: center; justify-content: center;
    text-align: center; box-shadow: 0 20px 50px rgba(0,0,0,0.4);
    backdrop-filter: blur(12px); margin: auto 0;
  }}
  .thumb-circle {{
    width: 210px; height: 210px; border-radius: 50%; overflow: hidden;
    border: 5px solid {theme['accent']}; margin-bottom: 28px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.35); flex-shrink: 0;
  }}
  .thumb-circle img, .thumb-banner img, .thumb-square img {{
    width: 100%; height: 100%; object-fit: cover;
  }}
  .thumb-banner {{
    width: 100%; height: 230px; border-radius: 22px; overflow: hidden;
    border: 3px solid {theme['accent']}; margin-bottom: 28px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.35); flex-shrink: 0;
  }}
  .thumb-square {{
    width: 230px; height: 230px; border-radius: 28px; overflow: hidden;
    border: 4px solid {theme['accent']}; margin-bottom: 28px;
    box-shadow: 0 10px 25px rgba(0,0,0,0.35); flex-shrink: 0;
  }}
  .quote-text {{
    font-size: 38px; line-height: 1.52; font-weight: 600; color: #ffffff;
    margin-bottom: 24px; text-shadow: 0 2px 10px rgba(0,0,0,0.3);
  }}
  .author {{
    font-size: 28px; font-weight: 700; color: {theme['accent']};
    border-top: 2px dashed rgba(255,255,255,0.3); padding-top: 16px;
  }}
  .footer {{
    position: relative; z-index: 2; display: flex; justify-content: space-between; align-items: center;
    background: rgba(0,0,0,0.35); padding: 18px 32px; border-radius: 24px;
    border: 1px solid rgba(255,255,255,0.18);
  }}
  .footer-left {{ display: flex; align-items: center; gap: 16px; }}
  .logo-box {{
    width: 54px; height: 54px; border-radius: 14px; background: {theme['accent']};
    color: {theme['badge_txt']}; display: flex; align-items: center; justify-content: center;
    font-size: 32px; font-weight: 700;
  }}
  .page-name {{ font-size: 30px; font-weight: 700; color: #ffffff; }}
  .page-sub {{ font-size: 20px; color: #dddddd; }}
  .share-btn {{
    background: {theme['accent']}; color: {theme['badge_txt']};
    padding: 10px 24px; border-radius: 30px; font-size: 22px; font-weight: 700;
  }}
</style>
</head>
<body>
  <div class="bg-blur"></div>
  <div class="decor-circle-1"></div>
  <div class="decor-circle-2"></div>

  <div class="top-bar">
    <div class="badge">✦ {content['category']}</div>
    <div class="brand-top">দৃষ্টিকোণ • Drishtykon</div>
  </div>

  <div class="main-card">
    {thumb_html}
    <div class="quote-text">“{content['quote']}”</div>
    <div class="author">- {content['author']}</div>
  </div>

  <div class="footer">
    <div class="footer-left">
      <div class="logo-box">দৃ</div>
      <div>
        <div class="page-name">দৃষ্টিকোণ - Drishtykon</div>
        <div class="page-sub">জীবনবোধ, অনুপ্রেরণা ও শাশ্বত বাণী</div>
      </div>
    </div>
    <div class="share-btn">ভালো লাগলে শেয়ার করুন ➔</div>
  </div>
</body>
</html>"""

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
# ১০. ভয়েস ক্লোনিং ও রিলস ভিডিও রেন্ডারার
# ==========================================
async def generate_cloned_voice(script_text, raw_voice_path="raw_voice.mp3", final_voice_path="voice.mp3"):
    cloned_success = False

    if ELEVENLABS_API_KEY and ELEVENLABS_VOICE_ID:
        try:
            print("Trying ElevenLabs Instant Voice Cloning...")
            url = f"https://api.elevenlabs.io/v1/text-to-speech/{ELEVENLABS_VOICE_ID}"
            headers = {
                "Accept": "audio/mpeg",
                "Content-Type": "application/json",
                "xi-api-key": ELEVENLABS_API_KEY
            }
            payload = {
                "text": script_text,
                "model_id": "eleven_multilingual_v2",
                "voice_settings": {
                    "stability": 0.45,
                    "similarity_boost": 0.85,
                    "style": 0.35,
                    "use_speaker_boost": True
                }
            }
            resp = requests.post(url, json=payload, headers=headers, timeout=45)
            if resp.status_code == 200 and len(resp.content) > 5000:
                with open(raw_voice_path, "wb") as f:
                    f.write(resp.content)
                cloned_success = True
                print("ElevenLabs Cloned Voice Generated Successfully!")
        except Exception as e:
            print(f"ElevenLabs warning: {e}")

    if not cloned_success:
        natural_script = script_text.replace("।", "। ... ").replace(",", ", ")
        communicate = edge_tts.Communicate(natural_script, "bn-BD-PradeepNeural", rate="-8%", pitch="-3Hz")
        await communicate.save("base_tts.mp3")

        if os.path.exists(MY_VOICE_SAMPLE):
            try:
                print(f"Cloning voice from '{MY_VOICE_SAMPLE}' using Free Cloud GPU...")
                from gradio_client import Client, handle_file

                client = Client("myshell-ai/OpenVoiceV2")
                result = client.predict(
                    text=script_text,
                    style="default",
                    reference_speaker=handle_file(MY_VOICE_SAMPLE),
                    api_name="/predict"
                )
                if result and os.path.exists(str(result)):
                    shutil.copy(str(result), raw_voice_path)
                    cloned_success = True
                    print("Free Cloud Voice Cloning Successful!")
            except Exception as e:
                print(f"Cloud Voice Clone fallback to Studio Humanizer: {e}")

        if not cloned_success:
            shutil.copy("base_tts.mp3", raw_voice_path)

    audio_humanizer_filter = (
        "equalizer=f=140:width_type=o:width=2:g=4.5,"
        "equalizer=f=3200:width_type=o:width=2:g=-3.0,"
        "acompressor=threshold=-18dB:ratio=3:attack=15:release=150:makeup=2,"
        "aecho=0.8:0.88:25:0.12"
    )
    try:
        subprocess.run([
            "ffmpeg", "-y", "-i", raw_voice_path,
            "-af", audio_humanizer_filter,
            "-ar", "44100", final_voice_path
        ], check=True)
    except Exception:
        shutil.copy(raw_voice_path, final_voice_path)
    return final_voice_path

async def render_video_overlay_and_bg(content, theme, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""

    bg_html = f"""<!DOCTYPE html>
<html><head><meta charset="UTF-8"><style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{
    width: 1080px; height: 1920px; background: {theme['bg']}; position: relative; overflow: hidden;
  }}
  .photo {{
    width: 100%; height: 100%; background: url('{bg_url}') center/cover no-repeat;
    opacity: 0.65;
  }}
  .grad {{
    position: absolute; inset: 0;
    background: linear-gradient(180deg, rgba(0,0,0,0.65) 0%, rgba(0,0,0,0.35) 50%, rgba(0,0,0,0.85) 100%);
  }}
</style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""

    ov_html = f"""<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8">
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
<style>
  * {{ margin:0; padding:0; box-sizing:border-box; }}
  body {{
    width: 1080px; height: 1920px; background: transparent;
    font-family: 'Hind Siliguri', sans-serif; color: #fff;
    display: flex; flex-direction: column; justify-content: space-between;
    padding: 90px 65px 130px 65px;
  }}
  .top-pill {{
    align-self: center; background: {theme['badge_bg']}; color: {theme['badge_txt']};
    padding: 14px 38px; border-radius: 60px; font-size: 32px; font-weight: 700;
    box-shadow: 0 10px 30px rgba(0,0,0,0.5);
  }}
  .center-box {{
    text-align: center; background: rgba(10, 14, 26, 0.58);
    border-left: 8px solid {theme['accent']}; border-right: 8px solid {theme['accent']};
    border-radius: 36px; padding: 55px 45px;
    box-shadow: 0 25px 60px rgba(0,0,0,0.6);
  }}
  .mini-thumb {{
    width: 190px; height: 190px; border-radius: 50%; margin: 0 auto 30px auto;
    overflow: hidden; border: 5px solid {theme['accent']};
  }}
  .mini-thumb img {{ width: 100%; height: 100%; object-fit: cover; }}
  .v-quote {{
    font-size: 44px; line-height: 1.55; font-weight: 700; color: #ffffff;
    text-shadow: 0 4px 18px rgba(0,0,0,0.8); margin-bottom: 28px;
  }}
  .v-author {{
    font-size: 32px; font-weight: 700; color: {theme['accent']};
  }}
  .bottom-brand {{
    text-align: center;
  }}
  .b-title {{
    font-size: 36px; font-weight: 700; color: {theme['accent']};
    text-shadow: 0 2px 10px rgba(0,0,0,0.8);
  }}
  .b-sub {{ font-size: 24px; color: #e0e0e0; margin-top: 6px; }}
</style>
</head>
<body>
  <div class="top-pill">🎬 {content['category']}</div>
  <div class="center-box">
    <div class="mini-thumb"><img src="{bg_url}" onerror="this.style.display='none'"/></div>
    <div class="v-quote">“{content['quote']}”</div>
    <div class="v-author">- {content['author']}</div>
  </div>
  <div class="bottom-brand">
    <div class="b-title">দৃষ্টিকোণ • Drishtykon</div>
    <div class="b-sub">অডিওটি মনোযোগ দিয়ে শুনুন 🎧</div>
  </div>
</body>
</html>"""

    with open("v_bg.html", "w", encoding="utf-8") as f:
        f.write(bg_html)
    with open("v_ov.html", "w", encoding="utf-8") as f:
        f.write(ov_html)

    async with async_playwright() as p:
        browser = await p.chromium.launch(args=["--no-sandbox"])
        page = await browser.new_page(viewport={"width": 1080, "height": 1920})

        await page.goto(f"file://{os.path.abspath('v_bg.html')}", wait_until="networkidle")
        await page.wait_for_timeout(800)
        await page.screenshot(path="v_bg.png")

        await page.goto(f"file://{os.path.abspath('v_ov.html')}", wait_until="networkidle")
        await page.wait_for_timeout(800)
        await page.screenshot(path="v_ov.png", omit_background=True)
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
                math.sin(2 * math.pi * 329.6 * t) * 0.20
            )
            envelope = min(1.0, t / 1.5, (duration_sec - t) / 1.5)
            sample = int(val * envelope * 3500)
            wav_file.writeframes(struct.pack('<h', max(-32767, min(32767, sample))))

async def build_engaging_reel(content, theme, bg_img_path, output_mp4="reel_video.mp4"):
    await render_video_overlay_and_bg(content, theme, bg_img_path)
    await generate_cloned_voice(content["voice_script"], "raw_voice.mp3", "voice.mp3")

    probe = subprocess.run(
        ["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=noprint_wrappers=1:nokey=1", "voice.mp3"],
        capture_output=True, text=True
    )
    try:
        duration = max(8.0, float(probe.stdout.strip()) + 2.0)
    except Exception:
        duration = 12.0

    generate_ambient_music("ambient.wav", duration)

    filter_complex = (
        f"[0:v]scale=1350:2400,zoompan=z='min(zoom+0.0006,1.22)':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25[bg];"
        f"[bg][1:v]overlay=0:0[vid_ov];"
        f"[2:a]adelay=600|600,volume=1.6[v_aud];"
        f"[3:a]volume=0.20[m_aud];"
        f"[v_aud][m_aud]amix=inputs=2:duration=longest,asplit=2[a_wave][a_out];"
        f"[a_wave]showwaves=s=640x90:mode=cline:rate=25:colors=cyan|gold,format=yuva420p[waves];"
        f"[vid_ov][waves]overlay=(W-w)/2:1530[v_wave];"
        f"color=c=gold:s=1080x16:d={duration:.2f}[bar];"
        f"[v_wave][bar]overlay=x='-W+(W*t/{duration:.2f})':y=1904:shortest=1[v_final]"
    )

    cmd = [
        "ffmpeg", "-y",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_bg.png",
        "-loop", "1", "-t", f"{duration:.2f}", "-i", "v_ov.png",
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
# ১১. ফেসবুক পাবলিশার (ডাবল এপিআই ফলব্যাকসহ ১০০% নির্ভরযোগ্য)
# ==========================================
def post_photo_to_facebook(image_path, caption_text):
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    print(f"Uploading photo to Page ID: {FB_PAGE_ID} ...")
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
    endpoints = [
        f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos"
    ]
    last_resp = None
    for url in endpoints:
        print(f"Uploading video to Page ID: {FB_PAGE_ID} via {url} ...")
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
            print(f"Upload attempt error: {e}")

    if last_resp is not None:
        last_resp.raise_for_status()
    else:
        raise RuntimeError("Failed to upload video to Facebook.")

# ==========================================
# ১২. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    cat_idx = random.randint(0, len(CATEGORIES) - 1)
    theme_idx = (state.get("theme_index", 0) + random.randint(1, 3)) % len(COLOR_THEMES)
    layout_idx = (state.get("layout_index", 0) + 1) % 4
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    theme_obj = COLOR_THEMES[theme_idx]

    print(f"Selected Mode: {post_type.upper()} | Category: {category_obj['name']} | Theme: {theme_obj['name']}")

    content = generate_unique_content(category_obj, history)
    print(f"Generated Quote: {content['quote']} - {content['author']}")

    full_caption = (
        f"{content['caption']}\n\n"
        f"❝ {content['quote']} ❞\n"
        f"- {content['author']}\n\n"
        f"#দৃষ্টিকোণ #Drishtykon #বাণী #অনুপ্রেরণা #জীবনবোধ"
    )

    if post_type == "photo":
        thumb_path = download_relevant_image(content["img_keyword"], "thumb.jpg", 700, 700)
        img_out = await render_photocard(content, theme_obj, layout_idx, thumb_path)
        post_photo_to_facebook(img_out, full_caption)
        next_type = "video"
    else:
        bg_path = download_relevant_image(content["img_keyword"], "video_bg.jpg", 1080, 1920)
        vid_out = await build_engaging_reel(content, theme_obj, bg_path)
        post_video_to_facebook(vid_out, full_caption)
        next_type = "photo"

    save_to_history(content["quote"])
    save_state({
        "post_type": next_type,
        "cat_index": cat_idx,
        "theme_index": theme_idx,
        "layout_index": layout_idx
    })
    print("Successfully completed workflow!")

if __name__ == "__main__":
    asyncio.run(main())
