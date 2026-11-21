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
# ১. কনফিগারেশন, পেজ ও গ্রুপ ক্রেডেনশিয়াল
# ==========================================
FB_PAGE_ID = (os.getenv("FB_PAGE_ID") or "").strip() or "1016136271582008"
FB_ACCESS_TOKEN = (os.getenv("FB_ACCESS_TOKEN") or "").strip() or (
    "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"
)

RAW_GROUP_IDS = (os.getenv("FB_GROUP_IDS") or "").strip() or ""
FB_GROUP_IDS = [gid.strip() for gid in RAW_GROUP_IDS.split(",") if gid.strip()]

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
# ২. ফন্ট এবং উজ্জ্বল কালার থিম ব্যাংক
# ==========================================
BENGALI_FONTS = [
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 62, "v_size": 64},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 58, "v_size": 60},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 60, "v_size": 62},
    {"name": "Mina", "css": "'Mina', sans-serif", "q_size": 58, "v_size": 60},
    {"name": "Atma", "css": "'Atma', cursive", "q_size": 64, "v_size": 66}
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

CATEGORY_HASHTAGS = {
    "পবিত্র কুরআনের বাণী": ["#আল_কুরআন", "#কুরআনের_আলো", "#তাওয়াক্কুল", "#ইসলামিক_বাণী", "#রবের_রহমত", "#মানসিক_প্রশান্তি"],
    "সহীহ হাদিসের শিক্ষা": ["#সহীহ_হাদিস", "#রাসূলের_বাণী", "#সুন্নাহ", "#উত্তম_চরিত্র", "#ইসলামিক_শিক্ষা", "#আখলাক"],
    "নবী-রাসুল ও সাহাবীদের উক্তি": ["#সাহাবীদের_বাণী", "#হযরত_আলী", "#হযরত_উমর", "#ইসলামের_ইতিহাস", "#প্রজ্ঞা", "#ধৈর্য"],
    "মনীষী ও বিশ্বনেতাদের উক্তি": ["#মনীষীদের_বাণী", "#বিখ্যাত_উক্তি", "#অনুপ্রেরণা", "#জীবনবোধ", "#বাস্তব_কথা", "#প্রজ্ঞাময়_বাণী"],
    "আত্মউন্নয়ন ও জীবনের সফলতা": ["#আত্মউন্নয়ন", "#জীবনের_সফলতা", "#সাফল্যের_মন্ত্র", "#অনুপ্রেরণামূলক_উক্তি", "#লক্ষ্য_ও_স্বপ্ন", "#পরিশ্রম"],
    "স্বামীর প্রতি স্ত্রীর দায়িত্ব": ["#স্বামী_স্ত্রী", "#উত্তম_স্ত্রী", "#দাম্পত্য_জীবন", "#ভালোবাসার_সংসার", "#সুখী_পরিবার", "#হালাল_ভালোবাসা"],
    "স্ত্রীর প্রতি স্বামীর দায়িত্ব": ["#স্ত্রীর_মর্যাদা", "#দায়িত্বশীল_স্বামী", "#স্বামী_স্ত্রীর_ভালোবাসা", "#সুখী_দাম্পত্য", "#নারীর_সম্মান", "#আদর্শ_স্বামী"],
    "সংসারের দায়িত্ব ও উন্নতি": ["#সুখী_সংসার", "#সংসারের_উন্নতি", "#পারিবারিক_বন্ধন", "#সংসারে_বরকত", "#হালাল_উপার্জন", "#শান্তির_নীড়"],
    "মধ্যবিত্তের নীরব কষ্ট": ["#মধ্যবিত্ত", "#মধ্যবিত্তের_কষ্ট", "#বাস্তব_জীবন", "#নীরব_কান্না", "#দায়িত্ব", "#জীবনের_গল্প"],
    "স্বার্থপর মানুষ ও চেনা মুখ": ["#স্বার্থপর_মানুষ", "#চেনা_মানুষের_অচেনা_রূপ", "#বাস্তবতা", "#জীবনের_শিক্ষা", "#সময়ের_পরিবর্তন", "#মুখোশ"],
    "পারিবারিক টানাপোড়েন": ["#পারিবারিক_গল্প", "#আপনজন", "#সম্পর্কের_টানাপোড়েন", "#সংসারের_বাস্তবতা", "#অভিমান", "#বাস্তব_কথা"],
    "বাস্তব জীবনের ধাক্কা": ["#জীবনের_ধাক্কা", "#কঠিন_বাস্তবতা", "#জীবন_যুদ্ধ", "#অভিজ্ঞতা", "#ধৈর্য_ও_সাফল্য", "#বাস্তব_সত্য"]
}

ENGAGEMENT_HOOKS = [
    "কথাটি জীবনের বাস্তবতার সাথে কতটুকু মিলে যায়, কমেন্টে আপনার অভিজ্ঞতা লিখুন। 👇",
    "এই চরম সত্য কথাটি নিয়ে আপনার অভিমত কমেন্টে লিখে জানান। 💬",
    "কথাটি হৃদয়ে ছুঁয়ে গেলে আপনার টাইমলাইনে শেয়ার করে রাখুন, প্রিয়জনরাও দেখার সুযোগ পাবে। ❤️",
    "বাস্তব জীবনের এই কথাটি সম্পর্কে আপনার ভাবনা কমেন্ট করে জানান। ✨",
    "এমন আরও হৃদয়ছোঁয়া ও জীবনমুখী কথা প্রতিদিন পেতে আমাদের 'দৃষ্টিকোণ' পেজটি ফলো করে সাথেই থাকুন। 🌿"
]

# ==========================================
# ৩. বিশাল মেগা বাণী ব্যাংক (১০০+ ইউনিক বাণী)
# ==========================================
VERIFIED_QUOTES_DB = [
    # --- মধ্যবিত্তের নীরব কষ্ট ---
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত পরিবারের সন্তানরা কখনো নিজের শখের কথা মুখ ফুটে বলতে পারে না, পকেটের অবস্থা দেখে নিজেরাই নিজেদের শখ মাটিচাপা দিয়ে দেয়।", "বাস্তব জীবনবোধ", "পরিবারের সবার মুখে হাসি ফোটাতে গিয়ে মধ্যবিত্ত সন্তানরা নিজেদের কত স্বপ্ন যে নীরবে বিসর্জন দেয়, তার খবর কেউ রাখে না।", "lonely man walking rain evening street"),
    ("মধ্যবিত্তের নীরব কষ্ট", "পকেটে টাকা না থাকলে পৃথিবীর সবচেয়ে আপন মানুষগুলোও কেমন যেন অপরিচিত আচরণ শুরু করে, তখন বোঝা যায় ভালোবাসার চেয়ে টাকার মূল্য কত বেশি।", "জীবনের কঠিন সত্য", "অভাবের দিনে মানুষের আসল রূপ চেনা যায়, তখন শত ডাকলেও কাউকে পাশে পাওয়া যায় না।", "empty wallet wooden table warm light"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত ঘরের ছেলেদের কাঁদতে নেই, শত ক্লান্তি আর বুকের ভেতর পাহাড় সমান চাপা কষ্ট নিয়েও সবার সামনে হাসিমুখে দায়িত্ব পালন করে যেতে হয়।", "বাস্তব অভিজ্ঞতা", "মাথার ওপর পুরো পরিবারের দায়িত্ব থাকলে নিজের ক্লান্তির কথা বলার মতো জায়গাটুকুও আর অবশিষ্ট থাকে না।", "man looking at city lights night window"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মাসের শেষ দিকে মানিব্যাগের খালি পকেট আর পরিবারের হাজারো প্রয়োজনের মাঝখানে দাঁড়িয়ে যে নীরব যুদ্ধ চলে, তার নামই মধ্যবিত্ত জীবন।", "হুমায়ূন আহমেদ", "বাইরে থেকে পরিপাটি পোশাক দেখে মধ্যবিত্তের ভেতরের হাহাকার কখনো অনুমান করা যায় না।", "rainy window glass city lights blur"),
    ("মধ্যবিত্তের নীরব কষ্ট", "নিজের ছেঁড়া জুতো আর পুরনো পোশাক লুকিয়ে রেখে যে মানুষটি পুরো পরিবারের ঈদের নতুন জামা কেনে, সেই মানুষটির নাম হলো একজন মধ্যবিত্ত বাবা।", "জীবনের গল্প", "বাবার ত্যাগের কথা কোনো বইয়ের পাতায় লেখা না থাকলেও সন্তানের পুরো জীবনজুড়ে জড়িয়ে থাকে।", "old shoes father hard work sunlight"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্তদের সবচেয়ে বড় ভয় হলো সম্মান হারানোর ভয়, তারা না পারে কারো কাছে হাত পাততে, আর না পারে বুকের ভেতরের অভাব কাউকে দেখাতে।", "বাস্তব জীবনবোধ", "আত্মসম্মান বাঁচিয়ে রেখে সংসার চালানোর লড়াইটা মধ্যবিত্ত ছাড়া অন্য কেউ কখনো বুঝবে না।", "single candle glowing dark room"),
    ("মধ্যবিত্তের নীরব কষ্ট", "হাসপাতালের বিলের কাগজ হাতে নিয়ে একজন মধ্যবিত্ত পুরুষের অসহায় চোখের দিকে তাকালে বোঝা যায়, এই পৃথিবীতে টাকা ছাড়া মানুষ কতটা অসহায়।", "জীবনের কঠিন সত্য", "সুস্থ থাকাটা যে কত বড় নেয়ামত, তা কেবল অসুস্থ হলেই হাড়ে হাড়ে টের পাওয়া যায়।", "hospital corridor lonely light"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত পরিবারের মেয়েরাও বাবার পকেটের দিকে তাকিয়ে কখনো দামি শাড়ি বা গয়নার আবদার করে না, অল্পতেই তারা সুখ খুঁজে নেয়।", "বাস্তব জীবনবোধ", "বাবার কষ্ট বুঝতে পারা মেয়েরাই পৃথিবীর সবচেয়ে সুন্দর মনের অধিকারী হয়।", "girl looking through window rain"),
    ("মধ্যবিত্তের নীরব কষ্ট", "সারা মাস হাড়ভাঙা পরিশ্রম করে বেতন পাওয়ার পর ঘরভাড়া, বাজার আর ঋণের টাকা শোধ করতেই যখন পকেট খালি হয়ে যায়, তখন দীর্ঘশ্বাস ছাড়া আর কিছুই থাকে না।", "জীবনের গল্প", "তবুও পরদিন সকালে নতুন আশায় বুক বেঁধে আবার কাজে বেরিয়ে পড়াই মধ্যবিত্তের জীবন।", "morning commuter bus city street"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্তরা কখনো রেস্তোরাঁর মেনু কার্ডে খাবারের নাম দেখে না, তারা আগে ডান পাশের দামের তালিকা দেখে তারপর খাবারের অর্ডার দেয়।", "বাস্তব অভিজ্ঞতা", "পকেটের হিসাব করে চলতে চলতে মধ্যবিত্তরা নিজেদের শখ-আহ্লাদগুলো ভুলে যেতেই অভ্যস্ত হয়ে যায়।", "simple tea cup wooden table"),

    # --- স্বার্থপর মানুষ ও বিশ্বাসঘাতকতা ---
    ("স্বার্থপর মানুষ ও চেনা মুখ", "মানুষ কখনো হঠাৎ করে বদলে যায় না, কেবল তাদের প্রয়োজন আর স্বার্থ ফুরিয়ে গেলে নিজেদের আসল চেহারাটা সামনে নিয়ে আসে।", "জীবনের কঠিন সত্য", "যাদের জন্য নিজের সবটুকু উজাড় করে দেবেন, স্বার্থ শেষ হলে তারাই সবার আগে আপনাকে ভুলে যাবে।", "autumn dry leaves falling lonely path"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "বাইরের শ/ত্রুদেরকে ভয় পাওয়ার কিছু নেই, জীবনের সবচেয়ে বড় আ/ঘাতগুলো সবসময় তাদের কাছ থেকেই আসে যাদেরকে আপনি অন্ধের মতো বিশ্বাস করেছিলেন।", "বাস্তব অভিজ্ঞতা", "অতিরিক্ত সরলতা আর অন্ধ বিশ্বাস মানুষকে বারবার ভুল মানুষের কাছে ঠকতে বাধ্য করে।", "broken glass reflection dark aesthetic"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "আপনার সুসময়ে চারপাশে শত মানুষের ভিড় থাকবে, কিন্তু খারাপ সময়ে পেছন ফিরে দেখবেন ছায়াটাও আপনার সাথে প্র/তারণা করে দূরে সরে গেছে।", "শেখ সাদী (রহ.)", "বিপদের দিনগুলো কষ্টের হলেও এই দিনগুলোই আমাদেরকে আসল আর নকল মানুষ চিনিয়ে দিয়ে যায়।", "lone person standing on misty bridge"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "মিষ্টি কথা বলা মানুষগুলোকে একটু দূর থেকেই ভালোবাসুন, কারণ সামনে যারা অতিরিক্ত প্রশংসা করে আড়ালে তারাই সবচেয়ে বেশি কুৎসা রটায়।", "হযরত আলী (রা.)", "মুখের মিষ্টি কথায় ভুলে না গিয়ে মানুষের আচরণের দিকে লক্ষ্য রাখলে জীবনে ঠকার সম্ভাবনা কমে যায়।", "two masks theater dark background"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "উপকার করার পর মানুষের কাছ থেকে প্রতিদানের আশা করবেন না, এই শহরে মানুষ উপকারের কথা ভুলে যেতে কয়েক মুহূর্তও সময় নেয় না।", "বাস্তব জীবনবোধ", "ভালো কাজ করুন কেবল আল্লাহর সন্তুষ্টির জন্য, মানুষের আশায় করলে কেবল দীর্ঘশ্বাসই বাড়বে।", "birds flying away sunset sky"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "সবচেয়ে বেশি কষ্ট তখনই লাগে যখন দেখা যায় নিজের হাতে গড়ে দেওয়া মানুষগুলোই একদিন সামান্য স্বার্থের জন্য অচেনা মানুষের মতো আচরণ করছে।", "জীবনের গল্প", "সময় মানুষকে অনেক কিছু শেখায়, তবে আপন মানুষের দেওয়া ধোঁ/কা মানুষকে পাথর করে দেয়।", "wilted rose on old book"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "যাকে আপনি নিজের জীবনের সবচেয়ে গোপন কথাগুলো বিশ্বাস করে বলবেন, মনে রাখবেন সম্পর্ক খারাপ হলে সেই মানুষটিই ওই কথাগুলো আপনার বিরুদ্ধে অস্ত্র হিসেবে ব্যবহার করবে।", "বাস্তব অভিজ্ঞতা", "নিজের দুর্বলতা আর গোপন কথা কখনোই কারো কাছে প্রকাশ করা বুদ্ধিমানের কাজ নয়।", "locked vintage diary key"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "স্বার্থপর মানুষগুলো ঠিক মৌমাছির মতো, যতক্ষণ আপনার কাছে মধু অর্থাৎ টাকা ও ক্ষমতা থাকবে, ততক্ষণই তারা আপনার চারপাশে গুণগুণ করবে।", "জীবনের কঠিন সত্য", "সময় বদলে গেলে এই মানুষগুলোর ফোন নম্বরও চিরতরে ব্যস্ত হয়ে যায়।", "sunset silhouette lone tree"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "কাউকে অতিরিক্ত গুরুত্ব দিলে সে আপনাকে সস্তা ভাবতে শুরু করে, তাই সম্পর্কের ক্ষেত্রে নিজের আত্মসম্মান বজায় রেখে চলুন।", "বাস্তব জীবনবোধ", "যেখানে আপনার কদর নেই, সেখান থেকে নীরবে সরে আসাই সবচেয়ে বড় বুদ্ধিমত্তা।", "footsteps on sand beach"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "মানুষ চিনতে হলে তার সাথে একবার টাকার লেনদেন করুন অথবা বিপদে পড়ে সাহায্য চান, মুহূর্তেই তার মুখোশ খুলে আসল চেহারা বেরিয়ে আসবে।", "হযরত উমর (রা.)", "বিপদ আর অর্থই মানুষের চরিত্র পরীক্ষার সবচেয়ে বড় কষ্টিপাথর।", "old balance scale vintage"),

    # --- পারিবারিক টানাপোড়েন ---
    ("পারিবারিক টানাপোড়েন", "একই ছাদের নিচে থেকেও মানুষ যখন একে অপরের মনের ভাষা বুঝতে পারে না, তখন সেই ঘরটা আর শান্তির নীড় না থেকে নীরব কারাগারে পরিণত হয়।", "বাস্তব জীবনবোধ", "সংসারে দামি আসবাবপত্রের চেয়ে একে অপরের প্রতি একটু সহানুভূতি আর শ্রদ্ধাবোধ থাকা অনেক বেশি জরুরি।", "empty chairs in living room warm light"),
    ("পারিবারিক টানাপোড়েন", "পরিবারে যে মানুষটি সবার সব আবদার মুখ বুজে পূরণ করে যায়, দিনশেষে তার নিজের মন খারাপের খবর নেওয়ার মতো মানুষ সংসারে একজনও থাকে না।", "জীবনের কঠিন সত্য", "দায়িত্বশীল মানুষদের সবাই কেবল ব্যবহারের বস্তু মনে করে, তাদেরও যে একটা অনুভূতি আছে তা সবাই ভুলে যায়।", "cup of tea by rainy window"),
    ("পারিবারিক টানাপোড়েন", "রক্তের সম্পর্ক থাকলেই সবাই আপন হয় না, অসময়ে আর বিপদের দিনে যে মানুষটি নিঃস্বার্থভাবে হাত ধরে পাশে দাঁড়ায় সেই তো আসল পরিবার।", "বাস্তব অভিজ্ঞতা", "সম্পত্তির ভাগাভাগি আর স্বার্থের টানে আজকাল রক্তের সম্পর্কগুলোও কাগজের মতো ছিঁড়ে যায়।", "old wooden door sunlight shadow"),
    ("পারিবারিক টানাপোড়েন", "সংসারে একটুখানি ধৈর্য আর ভুল বোঝাবুঝির সময় নীরবতা পালন করলে হয়তো আমাদের চারপাশের হাজারো সুন্দর সম্পর্ক এভাবে অকালে ভেঙে যেত না।", "জীবনের গল্প", "রাগের মাথায় বলা কয়েকটি তিক্ত শব্দ সারা জীবনের জমানো ভালোবাসা নিমেষেই শেষ করে দেয়।", "calm lake reflection evening sky"),
    ("পারিবারিক টানাপোড়েন", "সারা জীবন মাথার ঘাম পায়ে ফেলে সন্তানদের মানুষ করার পর বৃদ্ধ বয়সে মা-বাবা যখন সন্তানের কাছে বোঝা হয়ে যান, তার চেয়ে বড় অভিশাপ আর কিছু নেই।", "বাস্তব জীবনবোধ", "সময়ের চাকা ঘুরে একদিন আমাদের সবাইকেই বার্ধক্যে পৌঁছাতে হবে, এই সত্যটি ভুলে যাওয়া উচিত নয়।", "elderly hands holding walking stick"),
    ("পারিবারিক টানাপোড়েন", "দাম্পত্য জীবনে তৃতীয় ব্যক্তির কথায় কান দিলে সেই সংসারে কখনোই সুখ থাকে না, নিজেদের অভিমান নিজেদের চার দেয়ালের ভেতরেই মিটিয়ে নেওয়া বুদ্ধিমানের কাজ।", "পারিবারিক শিক্ষা", "বাইরের মানুষ কখনো সংসার জোড়া লাগাতে আসে না, তারা কেবল তামাশা দেখতেই পছন্দ করে।", "two lanterns glowing warm home"),
    ("পারিবারিক টানাপোড়েন", "ভাই-বোনের সম্পর্কটা শৈশবে যতটা মধুর থাকে, বড় হয়ে সংসার ও স্বার্থের হিসাব শুরু হলে সেই সম্পর্কটাই কেমন যেন অচেনা হয়ে যায়।", "বাস্তব জীবনবোধ", "টাকা-পয়সা ও সম্পত্তির চেয়ে রক্তের সম্পর্কের ভালোবাসা অনেক বড়, এই বোধটুকু থাকলে পরিবার কখনো ভাঙে না।", "childhood swing in garden"),
    ("পারিবারিক টানাপোড়েন", "সংসারে স্বামী-স্ত্রী দুজনেই যদি জিততে চায় তবে সংসারটাই হেরে যায়, আর একজন যদি ভালোবাসার খাতিরে হার মেনে নেয় তবে পুরো পরিবার জিতে যায়।", "পারিবারিক শিক্ষা", "ইগো বা জেদ ধরে রাখার চেয়ে প্রিয়জনের মুখের হাসি অনেক বেশি মূল্যবান।", "cozy home evening light"),

    # --- বাস্তব জীবনের ধাক্কা ---
    ("বাস্তব জীবনের ধাক্কা", "বইয়ের পাতা থেকে আমরা কেবল অক্ষর চিনতে শিখি, কিন্তু জীবনের আসল শিক্ষাগুলো পাওয়া যায় কাছের মানুষের অবহেলা আর কঠিন বাস্তবতার ধাক্কা খাওয়ার পর।", "বাস্তব অভিজ্ঞতা", "ঠকে যাওয়া মানেই হেরে যাওয়া নয়, প্রতিটি আ/ঘাত মানুষকে আগের চেয়ে আরও বেশি পরিণত ও শক্তিশালী করে তোলে।", "rough ocean waves hitting rocks sunset"),
    ("বাস্তব জীবনের ধাক্কা", "আপনার চোখের পানির মূল্য এই পৃথিবীতে কেউ দেবে না, তাই মানুষের কাছে নিজের দুর্বলতা প্রকাশ না করে একান্তে রবের কাছে সাহায্য প্রার্থনা করুন।", "জীবনের কঠিন সত্য", "মানুষ দুর্বলতা জানলে সেটিকে নিয়ে উপহাস করে, আর মহান রব বান্দার চোখের পানিকে সম্মানের চোখে দেখেন।", "person praying silhouette sunset mosque"),
    ("বাস্তব জীবনের ধাক্কা", "জীবনে সফল না হওয়া পর্যন্ত আপনার ত্যাগের গল্প কেউ শুনতে চাইবে না, কারণ এই নিষ্ঠুর সমাজ কেবল বিজয়ীর মুখের হাসি আর ফলাফলটুকুই দেখতে চায়।", "বাস্তব জীবনবোধ", "অভিযোগ করা বন্ধ করে নীরবে নিজের লক্ষ্যের দিকে এগিয়ে যান, আপনার সাফল্যই একদিন সব অবহেলার জবাব দেবে।", "mountain climber reaching top sunrise"),
    ("বাস্তব জীবনের ধাক্কা", "সময় যখন খারাপ যায় তখন নিজের ছায়াটাও অন্ধকারে মিলিয়ে যায়, তাই কারো ওপর ভরসা না করে নিজের পায়ে শক্ত হয়ে দাঁড়াতে শেখাই জীবনের সবচেয়ে বড় জয়।", "জীবনের গল্প", "নিজের যোগ্যতা আর পরিশ্রম ছাড়া এই পৃথিবীতে কেউ কাউকে এক ইঞ্চি জায়গাও ছেড়ে দেয় না।", "straight road through dark forest sunlight"),
    ("বাস্তব জীবনের ধাক্কা", "ভালো মানুষ হওয়ার কারণে হয়তো আপনি বারবার ঠকে যাচ্ছেন, কিন্তু বিশ্বাস রাখুন সময়ের বিচারে আপনার এই সততাই একদিন আপনাকে সেরা সম্মানের আসনে বসাবে।", "বাস্তব অভিজ্ঞতা", "মানুষের চালাকি হয়তো সাময়িক জয় এনে দেয়, কিন্তু সততা মানুষকে আজীবন মানসিক প্রশান্তিতে রাখে।", "golden wheat field glowing sun"),
    ("বাস্তব জীবনের ধাক্কা", "সবাইকে খুশি রাখার চেষ্টা করাটা পৃথিবীর সবচেয়ে বড় বোকামি, কারণ আপনি নিজের সবটুকু দিয়ে দিলেও মানুষ আপনার একটি সামান্য ভুল ধরেই সমালোচনা করবে।", "জীবনের কঠিন সত্য", "মানুষ কী বলবে সেই ভয়ে নিজের স্বপ্নকে থামিয়ে দেবেন না, বিবেক ও ন্যায়ের পথে অবিচল থাকুন।", "lone eagle flying high above clouds"),
    ("বাস্তব জীবনের ধাক্কা", "একসময় যাদের ছাড়া এক মুহূর্ত চলত না, সময়ের ব্যবধানে আজ তাদের সাথে দেখা হলেও না চেনার ভান করে পাশ কাটিয়ে চলে যেতে হয়—এটাই জীবনের নিয়ম।", "বাস্তব জীবনবোধ", "পৃথিবীতে কোনো সম্পর্কই চিরস্থায়ী নয়, তাই কারো ওপর অতিরিক্ত মায়া বাড়ানো নিজের কষ্টের কারণ হয়।", "train tracks fading into mist"),
    ("বাস্তব জীবনের ধাক্কা", "হাজারো মানুষের ভিড়ে দাঁড়িয়েও নিজেকে ভীষণ একা মনে হয় তখনই, যখন বুকের ভেতর জমে থাকা কথাগুলো শোনার মতো কোনো বিশ্বস্ত মানুষ থাকে না।", "জীবনের গল্প", "বয়স বাড়ার সাথে সাথে মানুষের বন্ধুর তালিকা ছোট হতে থাকে আর নীরবতা প্রিয় হয়ে ওঠে।", "bench in quiet park autumn"),

    # --- পবিত্র কুরআনের পূর্ণাঙ্গ ও অর্থবহ আয়াত ---
    ("পবিত্র কুরআনের বাণী", "নিশ্চয়ই প্রতিটি কঠিন কষ্টের সাথেই রয়েছে স্বস্তি ও মুক্তি; অতএব যখনই অবসর পাও একান্ত মনে তোমার রবের ইবাদতে মনোনিবেশ করো।", "আল-কুরআন (সূরা ইনশিরাহ: ৫-৮)", "বিপদ যত বড়ই হোক না কেন, মহান আল্লাহর রহমতে প্রতিটি অন্ধকারের পরেই আলোর ভোর আসে।", "islamic mosque sunrise golden light"),
    ("পবিত্র কুরআনের বাণী", "হে আমার বান্দাগণ, যারা নিজেদের ওপর জুলুম করেছ, তোমরা আল্লাহর রহমত থেকে কখনো নিরাশ হয়ো না; নিশ্চয়ই আল্লাহ সকল গুনাহ ক্ষমা করেন।", "আল-কুরআন (সূরা যুমার: ৫৩)", "মানুষ মাত্রই ভুল করে, কিন্তু প্রকৃত সফল সেই ব্যক্তি যে হতাশ না হয়ে অনুতপ্ত হৃদয়ে রবের কাছে ফিরে আসে।", "open quran glowing lantern night"),
    ("পবিত্র কুরআনের বাণী", "যে ব্যক্তি আল্লাহকে ভয় করে আল্লাহ তার জন্য উত্তরণের পথ তৈরি করে দেন এবং তাকে এমন উৎস থেকে রিজিক দেন যা সে কল্পনাও করেনি।", "আল-কুরআন (সূরা তালাক: ২-৩)", "তাওয়াক্কুল ও তাকওয়া থাকলে মহান রব অভাবনীয় উৎস থেকে বান্দার রিজিকের ব্যবস্থা করে দেন।", "desert night starry sky peace"),
    ("পবিত্র কুরআনের বাণী", "হে মুমিনগণ, তোমরা ধৈর্য ও নামাজের মাধ্যমে আল্লাহর কাছে সাহায্য প্রার্থনা করো; নিশ্চয়ই মহান আল্লাহ ধৈর্যশীলদের সাথেই আছেন।", "আল-কুরআন (সূরা বাকারা: ১৫৩)", "মন যখন খুব অস্থির হয়ে পড়ে, তখন জায়নামাজে দাঁড়িয়ে রবের কাছে সাহায্য চাওয়াই সবচেয়ে বড় প্রশান্তি।", "prayer mat mosque sunlight"),
    ("পবিত্র কুরআনের বাণী", "যারা ঈমান আনে এবং আল্লাহর স্মরণে যাদের অন্তর প্রশান্ত হয়; জেনে রাখো, আল্লাহর স্মরণেই কেবল অস্থির হৃদয়গুলো প্রশান্তি লাভ করে।", "আল-কুরআন (সূরা রা'দ: ২৮)", "অর্থ-সম্পদ দিয়ে বিলাসিতা কেনা যায়, কিন্তু মনের আসল প্রশান্তি মেলে কেবল স্রষ্টার স্মরণে।", "golden islamic arch sunset"),
    ("পবিত্র কুরআনের বাণী", "ভালো ও মন্দ কাজ কখনো সমান হতে পারে না; তুমি সুন্দর আচরণ দিয়ে মন্দকে প্রতিহত করো, দেখবে তোমার শ/ত্রুও প্রাণের বন্ধু হয়ে গেছে।", "আল-কুরআন (সূরা ফুসসিলাত: ৩৪)", "কেউ খারাপ আচরণ করলে পাল্টা খারাপ না হয়ে নীরবতা ও সুন্দর ব্যবহার দিয়ে জবাব দেওয়াই মহৎ মানুষের পরিচয়।", "blooming white flower morning dew"),
    ("পবিত্র কুরআনের বাণী", "তোমরা পিতা-মাতার সাথে সদ্ব্যবহার করো; তাদের একজন বা উভয়েই বার্ধক্যে পৌঁছালে তাদেরকে উফ শব্দটিও বলো না এবং ধমক দিও না।", "আল-কুরআন (সূরা বনী ইসরাঈল: ২৩)", "বৃদ্ধ বয়সে মা-বাবার প্রতি নরম ভাষা ও যত্নশীল হওয়া সন্তানের ওপর আল্লাহর পক্ষ থেকে ফরজ দায়িত্ব।", "warm lantern light home window"),
    ("পবিত্র কুরআনের বাণী", "হয়তো তোমরা এমন কোনো বিষয়কে অপছন্দ করছ যা আসলে তোমাদের জন্য কল্যাণকর; বস্তুত আল্লাহ সব জানেন এবং তোমরা তা জানো না।", "আল-কুরআন (সূরা বাকারা: ২১৬)", "জীবনে কোনো কিছু হারিয়ে গেলে হতাশ হবেন না, আল্লাহর প্রতিটি ফয়সালার পেছনেই উত্তম রহস্য লুকিয়ে থাকে।", "sunrise over misty mountains"),
    ("পবিত্র কুরআনের বাণী", "তোমরা আমাকে স্মরণ করো, আমিও তোমাদেরকে স্মরণ করবো; আর আমার কৃতজ্ঞতা আদায় করো এবং কখনো অকৃতজ্ঞ হয়ো না।", "আল-কুরআন (সূরা বাকারা: ১৫২)", "বান্দা যখন স্রষ্টাকে ডাকে, আসমানের মালিক তখন পরম মমতায় বান্দার ডাকে সাড়া দেন।", "starry desert sky mosque"),
    ("পবিত্র কুরআনের বাণী", "যে ব্যক্তি সৎকর্ম করবে সে পুরুষ হোক বা নারী, যদি সে ঈমানদার হয় তবে আমি তাকে পবিত্র ও শান্তিময় জীবন দান করবো।", "আল-কুরআন (সূরা নাহল: ৯৭)", "ঈমান ও সৎকর্মই মানুষের জীবনে প্রকৃত শান্তি ও বরকত নিয়ে আসে।", "peaceful river valley sunrise"),

    # --- সহীহ হাদিসের শিক্ষা ---
    ("সহীহ হাদিসের শিক্ষা", "প্রকৃত শক্তিশালী বীর সে নয় যে কুস্তিতে অন্যকে হারিয়ে দেয়, শক্তিশালী তো সেই ব্যক্তি যে প্রচণ্ড রাগের সময় নিজেকে নিয়ন্ত্রণ করতে পারে।", "সহীহ বুখারী: ৬১১৪", "রাগের মাথায় মানুষ এমন সব সিদ্ধান্ত নেয় যা সারা জীবনের কান্নার কারণ হয়, তাই রাগ নিয়ন্ত্রণ করাই আসল বীরত্ব।", "calm ocean waves sunset"),
    ("সহীহ হাদিসের শিক্ষা", "একজন সচেতন মুমিন কখনো এক গর্তে দুইবার পা দেয় না; সে তার অতীতের প্রতিটি ভুল ও ঠকে যাওয়া থেকে শিক্ষা গ্রহণ করে।", "সহীহ বুখারী: ৬১৩৩", "মানুষকে বিশ্বাস করা ভালো, তবে একই মানুষের কাছে বারবার প্র/তারিত হওয়া বুদ্ধিমানের কাজ নয়।", "vintage compass wooden table"),
    ("সহীহ হাদিসের শিক্ষা", "যে ব্যক্তি পৃথিবীর মানুষের প্রতি দয়া ও অনুগ্রহ দেখায় না, আসমানের মালিক মহান আল্লাহও তার প্রতি কখনো দয়া করেন না।", "সহীহ মুসলিম: ২৩১৯", "অসহায় মানুষ ও বোবা প্রাণীর প্রতি সদয় হোন, আসমানের মালিক আপনার প্রতি সদয় হবেন।", "raindrops on green leaf nature"),
    ("সহীহ হাদিসের শিক্ষা", "মহান আল্লাহ তোমাদের বাহ্যিক সুন্দর চেহারা ও ধন-সম্পদের দিকে তাকান না, তিনি তাকান তোমাদের পবিত্র অন্তর ও নেক আমলের দিকে।", "সহীহ মুসলিম: ২৫৬৪", "দামি পোশাক বা পদবি নয়, মানুষের আসল সৌন্দর্য লুকিয়ে থাকে তার পরিচ্ছন্ন অন্তর ও সৎকর্মে।", "peaceful olive tree sunlight"),
    ("সহীহ হাদিসের শিক্ষা", "অঢেল ধন-সম্পদের মালিক হলেই প্রকৃত ধনী হওয়া যায় না, আসল ধনী হলো মনের ধনী অর্থাৎ যা আছে তাতেই সন্তুষ্ট থাকা।", "সহীহ বুখারী: ৬৪৪৬", "যার মনে প্রাপ্তির সন্তুষ্টি আছে, অল্প আয়েও সে পৃথিবীর সবচেয়ে সুখী মানুষ।", "sunset over calm river"),
    ("সহীহ হাদিসের শিক্ষা", "প্রকৃত মুসলিম সেই ব্যক্তি যার হাত ও মুখের ভাষা থেকে অন্য সকল মানুষ সম্পূর্ণ নিরাপদ থাকে এবং কেউ কষ্ট পায় না।", "সহীহ বুখারী: ১০", "আমাদের মুখের কথা যেন কারো হৃদয়ে কষ্ট না দেয় সেদিকে খেয়াল রাখা জরুরি।", "madinah green dome vibrant sky"),

    # --- নবী-রাসুল, সাহাবী ও মনীষীদের উক্তি ---
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "সত্য কথা বলার কারণে যদি তুমি দুনিয়াতে একা হয়ে যাও তবুও ভয় পেয়ো না, কারণ সত্যবাদীদের সাথে স্বয়ং আল্লাহ থাকেন।", "হযরত উমর ইবনুল খাত্তাব (রা.)", "মিথ্যার দল যত বড়ই হোক, শেষ বিজয় সবসময় সত্য ও ন্যায়েরই হয়।", "lone tree mountain peak sunrise"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "প্রচণ্ড রাগের মাথায় কখনো কোনো সিদ্ধান্ত নিও না, আর অতিরিক্ত খুশির সময় কাউকে কোনো বড় প্রতিশ্রুতি দিও না।", "হযরত আলী (রা.)", "আবেগ যখন চরমে থাকে তখন মানুষের বিবেক ঠিকমতো কাজ করে না, তাই শান্ত মাথায় সিদ্ধান্ত নিন।", "calm lake reflection mountain"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "ধৈর্য এমন এক বিশ্বস্ত সওয়ারী যা কখনো তার আরোহীকে মাঝপথে ফেলে দেয় না, ঠিকই বিজয়ের গন্তব্যে পৌঁছে দেয়।", "হযরত আলী (রা.)", "জীবনের কঠিন সময়ে তাড়াহুড়ো না করে ধৈর্য ধরুন, সুদিন অবশ্যই আসবে।", "horse running desert sunset"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "কণ্ঠস্বর উঁচু করে শব্দের আওয়াজ না বাড়িয়ে নিজের যুক্তির মান বাড়াও, কারণ মেঘের গর্জনে নয় বৃষ্টির জলেই ফুল ফোটে।", "মাওলানা জালালউদ্দিন রুমি", "চিৎকার করে কখনো সত্য প্রমাণ করা যায় না, নম্র ও যুক্তিপূর্ণ কথাই মানুষের হৃদয় স্পর্শ করে।", "blooming flower in soft rain"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "অকৃতজ্ঞ ও স্বার্থপর মানুষের পেছনে ছোটার চেয়ে একা থাকা অনেক ভালো, কারণ সাধারণ কাঁচ কখনো হীরার মূল্য বোঝে না।", "শেখ সাদী (রহ.)", "যেখানে আপনার সম্মান ও মূল্যায়ন নেই, সেখানে জোর করে নিজের গুরুত্ব কমানোর কোনো অর্থ হয় না।", "glowing diamond dark background"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "নিজের সময়ের মূল্য দিতে শিখুন; কারণ সময় একবার হাত ফসকে চলে গেলে কোটি টাকা দিয়েও তা আর ফিরিয়ে আনা যায় না।", "ওয়ারেন বাফেট", "যারা আজ অযথা সময় নষ্ট করে, ভবিষ্যৎ একদিন তাদেরকে ঠিকই আফসোসের কাঠগড়ায় দাঁড় করায়।", "vintage clock on wooden desk"),
    ("স্বামীর প্রতি স্ত্রীর দায়িত্ব", "একজন বুদ্ধিমতী ও পুণ্যবতী স্ত্রী স্বামীর সামর্থ্যকে সম্মান করে এবং তার অল্প উপার্জনেও সংসারে জান্নাতের সুখ ফুটিয়ে তোলে।", "ইমাম গাজ্জালী (রহ.)", "অন্যের সাথে তুলনা না করে স্বামীর হালাল আয়ে সন্তুষ্ট থাকাই সুখী দাম্পত্যের প্রথম শর্ত।", "happy peaceful home lantern light"),
    ("স্ত্রীর প্রতি স্বামীর দায়িত্ব", "স্ত্রীকে কখনো অবহেলা বা অসম্মান করো না, কারণ সে নিজের বাবা-মায়ের ঘর ছেড়ে শুধু তোমার বিশ্বাসের ওপর ভর করে এসেছে।", "হযরত আলী (রা.)", "একজন নারী তার পুরো পৃথিবী ছেড়ে স্বামীর ঘরে আসে, তাই তাকে সম্মান ও ভালোবাসা দেওয়া স্বামীর পবিত্র দায়িত্ব।", "beautiful flowers in vase warm light")
]

# ডাইনামিক সেন্টেন্স জেনারেটর (যাতে ডাটাবেসের বাণী শেষ হলেও লক্ষ লক্ষ ইউনিক বাণী তৈরি হয়)
DYNAMIC_OPENERS = [
    "জীবনের কঠিন সময়ে এসে উপলব্ধি করলাম,",
    "সময় আর পরিস্থিতি মানুষকে শিখিয়ে দেয় যে,",
    "বাস্তবতার মুখোমুখি দাঁড়ালে বোঝা যায়,",
    "নিজের অভিজ্ঞতা থেকে বলছি,",
    "বয়স বাড়ার সাথে সাথে মানুষ বুঝতে পারে,"
]
DYNAMIC_MIDDLES = [
    "সবাইকে নিজের মতো সরল ভাবাটা সবচেয়ে বড় ভুল,",
    "পকেটে টাকা আর ক্ষমতা না থাকলে আপন মানুষও পর হয়ে যায়,",
    "মুখের মিষ্টি কথার আড়ালে অনেক মানুষ স্বার্থের হিসাব কষে,",
    "মধ্যবিত্ত পরিবারের মানুষগুলো নীরবে সব কষ্ট বুকে চেপে রাখে,",
    "বিপদের দিনে পাশে দাঁড়ানো মানুষগুলোই কেবল আসল আপনজন,"
]
DYNAMIC_ENDINGS = [
    "তাই কারো ওপর ভরসা না করে মহান আল্লাহর ওপর তাওয়াক্কুল রাখুন।",
    "তাই নিজের যোগ্যতা দিয়ে শক্ত হয়ে দাঁড়াতে শেখাই জীবনের আসল জয়।",
    "তাই অতিরিক্ত আবেগ কমিয়ে বাস্তবতাকে মেনে নেওয়াই বুদ্ধিমানের কাজ।",
    "তাই নীরবে নিজের লক্ষ্যের দিকে এগিয়ে যাওয়াই সবচেয়ে উত্তম জবাব।",
    "তাই সম্পর্কের ক্ষেত্রে আত্মসম্মান বজায় রেখে চলাই সবচেয়ে নিরাপদ।"
]

def generate_dynamic_unique_quote(used_records):
    for _ in range(30):
        q_text = f"{random.choice(DYNAMIC_OPENERS)} {random.choice(DYNAMIC_MIDDLES)} {random.choice(DYNAMIC_ENDINGS)}"
        cap_txt = "বাস্তব জীবনের এই চিরন্তন সত্যটি আমাদের প্রতিদিন নতুন করে ভাবতে শেখায়।"
        if not is_duplicate(q_text, cap_txt, used_records):
            parts = split_quote_into_4_parts(q_text)
            return {
                "category": "বাস্তব জীবনের ধাক্কা",
                "quote": q_text,
                "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                "author": "বাস্তব জীবনবোধ",
                "caption": cap_txt,
                "hashtags": build_topic_hashtags("বাস্তব জীবনের ধাক্কা"),
                "img_keyword": "lonely sunset road aesthetic"
            }
    return None

# ==========================================
# ৪. ফটো ও রিলস উভয়ের লাইভ ফেসবুক হিস্টোরি চেকার (জিরো ডুপ্লিকেট)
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
    return {"post_type": "photo", "style_index": 0, "theme_index": 0, "music_index": 0, "v_style_index": 0, "used_hashes": []}

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def fetch_live_fb_history():
    """ফেসবুক পেজের সর্বশেষ ১০০টি ফটো, পোস্ট এবং রিলস/ভিডিওর লেখা সরাসরি সংগ্রহ করে"""
    texts = []
    endpoints = [
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/posts?fields=message&limit=100&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos?type=uploaded&fields=name&limit=100&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos?fields=description,title&limit=100&access_token={FB_ACCESS_TOKEN}"
    ]
    for url in endpoints:
        try:
            r = requests.get(url, timeout=20)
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
    fb_captions = fetch_live_fb_history()
    records.extend(fb_captions)
    return records

def is_duplicate(quote_text, caption_text, used_records):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    clean_c = re.sub(r'\s+', ' ', caption_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()

    for rec in used_records:
        if q_hash in rec:
            return True
        if clean_q[:20] in rec or (len(clean_c) > 20 and clean_c[:22] in rec):
            return True
        parts = rec.split("|||")
        old_q = parts[1] if len(parts) > 1 else rec
        if SequenceMatcher(None, clean_q, old_q).ratio() > 0.45:
            return True
    return False

def record_used_quote(quote_text, caption_text, state):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    clean_c = re.sub(r'\s+', ' ', caption_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    entry = f"{q_hash}|||{clean_q}|||{clean_c}"
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    used_list = state.get("used_hashes", [])
    used_list.append(entry)
    state["used_hashes"] = used_list[-350:]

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

def build_topic_hashtags(cat_name):
    pool = CATEGORY_HASHTAGS.get(cat_name, ["#অনুপ্রেরণা", "#জীবনবোধ", "#বাস্তব_কথা", "#সফলতা"])
    chosen = random.sample(pool, min(4, len(pool)))
    chosen.append("#দৃষ্টিকোণ")
    return " ".join(chosen)

def select_next_verified_content(used_records):
    shuffled_db = random.sample(VERIFIED_QUOTES_DB, len(VERIFIED_QUOTES_DB))

    for cat, q_text, auth, cap_txt, img_q in shuffled_db:
        if not is_duplicate(q_text, cap_txt, used_records):
            parts = split_quote_into_4_parts(q_text)
            return {
                "category": cat,
                "quote": q_text,
                "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                "author": auth,
                "caption": cap_txt,
                "hashtags": build_topic_hashtags(cat),
                "img_keyword": img_q
            }

    # ডাটাবেসের সব বাণী ব্যবহৃত হয়ে গেলে ডাইনামিক ইঞ্জিন থেকে নতুন ইউনিক বাণী তৈরি করবে
    dyn_item = generate_dynamic_unique_quote(used_records)
    if dyn_item:
        return dyn_item

    cat, q_text, auth, cap_txt, img_q = random.choice(VERIFIED_QUOTES_DB)
    parts = split_quote_into_4_parts(q_text)
    return {
        "category": cat, "quote": q_text,
        "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
        "author": auth, "caption": cap_txt,
        "hashtags": build_topic_hashtags(cat), "img_keyword": img_q
    }

# ==========================================
# ৫. উজ্জ্বল ছবি ডাউনলোডার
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
# ৬. ফটোকার্ড রেন্ডারার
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
    s_type = style_idx % 5

    f_css = font_obj["css"]
    base_sz = font_obj["q_size"] + random.randint(0, 4)

    font_Import = "<link href='https://fonts.googleapis.com/css2?family=Atma:wght@600;700&family=Hind+Siliguri:wght@600;700&family=Mina:wght@700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

    if s_type == 0:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; color:#fff; }}
          .right-img {{ position:absolute; right:0; bottom:0; width:430px; height:820px; background:url('{thumb_url}') center/cover no-repeat; border-radius:220px 0 0 0; border-left:6px solid {theme['primary']}; border-top:6px solid {theme['primary']}; box-shadow:-15px 0 40px rgba(0,0,0,0.5); }}
          .top-logo {{ position:absolute; top:38px; right:45px; z-index:5; }}
          .cat-badge {{ position:absolute; top:45px; left:60px; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:10px 28px; border-radius:40px; font-size:28px; font-weight:700; z-index:5; }}
          .left-panel {{ position:relative; z-index:3; width:670px; height:100%; display:flex; flex-direction:column; justify-content:center; padding:85px 20px 60px 60px; }}
          .line-p {{ font-size:{base_sz+4}px; font-weight:700; color:{theme['primary']}; line-height:1.3; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .line-s {{ font-size:{base_sz}px; font-weight:700; color:{theme['secondary']}; line-height:1.3; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .mid-bar {{ width:440px; height:6px; background:{theme['accent']}; margin:26px 0; border-radius:4px; }}
          .author-row {{ margin-top:36px; display:flex; align-items:center; gap:16px; }}
          .dash {{ width:60px; height:5px; background:{theme['primary']}; }}
          .author-txt {{ font-size:40px; font-weight:700; color:#ffffff; }}
          .curved-underline {{ width:280px; height:16px; border-top:5px solid {theme['primary']}; border-radius:50% 50% 0 0; margin-left:75px; margin-top:6px; }}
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
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; display:flex; flex-direction:column; align-items:center; justify-content:space-between; padding:42px 50px; color:#fff; }}
          .top-frame {{ width:400px; height:310px; border:8px solid #ffffff; border-radius:18px; overflow:hidden; box-shadow:0 15px 40px rgba(0,0,0,0.6); position:relative; z-index:2; }}
          .top-frame img {{ width:100%; height:100%; object-fit:cover; }}
          .logo-pos {{ position:absolute; top:35px; right:45px; z-index:5; }}
          .red-brush {{ background:#e60000; color:#ffffff; padding:10px 48px; border-radius:50px; font-size:34px; font-weight:700; margin-top:-30px; position:relative; z-index:3; box-shadow:0 8px 25px rgba(0,0,0,0.5); border:3px solid #fff; }}
          .paper-box {{ width:100%; background:#fffdf7; color:#111111; border-radius:28px; padding:48px 45px; text-align:center; box-shadow:0 20px 50px rgba(0,0,0,0.55); border:5px dashed {theme['primary']}; z-index:3; margin:auto 0; }}
          .p-quote {{ font-size:{base_sz+2}px; font-weight:700; line-height:1.42; }}
          .p-red {{ color:#d90429; }}
          .bottom-author {{ text-align:center; z-index:3; padding-bottom:8px; }}
          .a-name {{ font-size:42px; font-weight:700; color:{theme['primary']}; }}
        </style></head><body>
          <div class="logo-pos">{DRISHTYKON_EYE_SVG}</div>
          <div class="top-frame"><img src="{thumb_url}"/></div>
          <div class="red-brush">{content['category']}</div>
          <div class="paper-box">
            <div class="p-quote"><span class="p-red">“</span>{content['part1']} {content['part2']} <span class="p-red">{content['part3']} {content['part4']}</span><span class="p-red">”</span></div>
          </div>
          <div class="bottom-author">
            <div class="a-name">- {content['author']}</div>
          </div>
        </body></html>"""
    elif s_type == 2:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; padding:55px 60px; color:#fff; }}
          .grid-overlay {{ position:absolute; inset:0; background-image: linear-gradient(rgba(255,255,255,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.06) 1px, transparent 1px); background-size: 45px 45px; z-index:0; }}
          .top-logo {{ position:absolute; top:38px; right:50px; z-index:5; }}
          .cat-tag {{ display:inline-block; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:10px 28px; border-radius:30px; font-size:26px; font-weight:700; position:relative; z-index:4; }}
          .quote-area {{ position:relative; z-index:3; margin-top:42px; width:95%; }}
          .q-white {{ font-size:{base_sz+2}px; font-weight:700; color:{theme['secondary']}; line-height:1.36; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .q-gold {{ font-size:{base_sz+2}px; font-weight:700; color:{theme['primary']}; line-height:1.36; margin-top:10px; text-shadow:0 4px 15px rgba(0,0,0,0.5); }}
          .bottom-left {{ position:absolute; left:60px; bottom:120px; z-index:4; width:500px; }}
          .author-gold {{ font-size:44px; font-weight:700; color:{theme['primary']}; line-height:1.25; }}
          .gold-line {{ width:360px; height:5px; background:{theme['primary']}; margin-top:16px; border-radius:3px; }}
          .person-box {{ position:absolute; right:35px; bottom:0; width:430px; height:470px; z-index:3; border-radius:220px 220px 0 0; overflow:hidden; border-top:6px solid {theme['primary']}; border-left:6px solid {theme['primary']}; box-shadow:-15px 0 45px rgba(0,0,0,0.5); }}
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
            <div class="author-gold">- {content['author']}</div>
            <div class="gold-line"></div>
          </div>
          <div class="person-box"><img src="{thumb_url}"/></div>
        </body></html>"""
    elif s_type == 3:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#fffdf9; font-family:{f_css}; position:relative; overflow:hidden; padding:50px 65px; color:#111; }}
          .color-brush {{ position:absolute; right:-140px; bottom:-140px; width:650px; height:850px; background:{theme['bg']}; transform:rotate(-15deg); border-radius:120px; opacity:0.9; z-index:1; }}
          .date-top {{ position:absolute; top:42px; right:55px; z-index:5; text-align:right; }}
          .date-txt {{ font-size:28px; font-weight:700; color:#111; }}
          .red-curve {{ width:190px; height:12px; border-top:5px solid #e60000; border-radius:50% 50% 0 0; margin-top:2px; }}
          .quote-wrap {{ position:relative; z-index:4; margin-top:45px; width:94%; background:rgba(255,253,249,0.95); padding:36px 42px; border-radius:28px; box-shadow:0 12px 35px rgba(0,0,0,0.1); border:2px solid #eee; }}
          .q-mark-top {{ display:flex; align-items:center; gap:20px; color:#d90429; font-size:90px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-bottom:14px; }}
          .red-line {{ width:240px; height:4px; background:#d90429; }}
          .txt-red {{ font-size:{base_sz}px; font-weight:700; color:#d90429; line-height:1.36; }}
          .txt-black {{ font-size:{base_sz-2}px; font-weight:700; color:#111111; line-height:1.36; margin-top:8px; }}
          .q-mark-bot {{ display:flex; align-items:center; gap:20px; color:#d90429; font-size:80px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-top:20px; }}
          .author-block {{ position:absolute; left:65px; bottom:135px; z-index:4; background:rgba(255,255,255,0.95); padding:18px 28px; border-radius:18px; box-shadow:0 6px 20px rgba(0,0,0,0.1); }}
          .a-row {{ display:flex; align-items:center; gap:14px; }}
          .red-sq {{ width:24px; height:24px; background:#d90429; }}
          .a-title {{ font-size:38px; font-weight:700; color:#111; }}
          .photo-cut {{ position:absolute; right:40px; bottom:0; width:420px; height:450px; z-index:3; border-radius:210px 210px 0 0; overflow:hidden; border:6px solid #ffffff; box-shadow:0 15px 40px rgba(0,0,0,0.35); }}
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
          .bottom-content {{ position:absolute; left:60px; right:60px; bottom:70px; z-index:3; }}
          .red-tag {{ display:inline-block; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:10px 28px; border-radius:12px; font-size:32px; font-weight:700; margin-bottom:24px; box-shadow:0 6px 20px rgba(0,0,0,0.4); }}
          .main-headline {{ font-size:{base_sz+4}px; font-weight:700; color:#ffffff; line-height:1.35; text-shadow:0 4px 20px rgba(0,0,0,0.85); margin-bottom:28px; }}
          .sub-footer {{ display:flex; justify-content:space-between; align-items:center; border-top:2px solid rgba(255,255,255,0.35); padding-top:18px; }}
          .src-author {{ font-size:38px; font-weight:700; color:{theme['primary']}; }}
          .share-txt {{ font-size:24px; color:#ffffff; }}
        </style></head><body>
          <div class="full-photo"></div><div class="grad-shadow"></div>
          <div class="top-bar"><div class="date-pill">{bn_date}</div>{DRISHTYKON_EYE_SVG}</div>
          <div class="bottom-content">
            <div class="red-tag">✦ {content['category']}</div>
            <div class="main-headline">“{content['quote']}”</div>
            <div class="sub-footer"><div class="src-author">- {content['author']}</div><div class="share-txt">ফলো করুন: দৃষ্টিকোণ</div></div>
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
# ৭. ব্যাকগ্রাউন্ড মিউজিক জেনারেটর
# ==========================================
MUSIC_STYLES = [
    {"name": "Peaceful Acoustic Piano", "prog": [(261.63, 329.63, 392.00), (220.00, 261.63, 329.63), (174.61, 220.00, 261.63), (196.00, 246.94, 293.66)], "arp": [523.25, 659.25, 783.99, 659.25, 587.33, 698.46, 659.25, 523.25], "warmth": 1.0},
    {"name": "Islamic Spiritual Humming", "prog": [(146.83, 220.00, 293.66), (130.81, 196.00, 261.63), (116.54, 174.61, 233.08), (110.00, 164.81, 220.00)], "arp": [293.66, 329.63, 349.23, 440.00, 349.23, 329.63, 293.66, 261.63], "warmth": 1.4},
    {"name": "Morning Flute Serenity", "prog": [(293.66, 369.99, 440.00), (246.94, 293.66, 369.99), (196.00, 246.94, 293.66), (220.00, 277.18, 329.63)], "arp": [587.33, 739.99, 880.00, 739.99, 659.25, 587.33, 493.88, 587.33], "warmth": 0.85},
    {"name": "Emotional Strings & Harp", "prog": [(220.00, 261.63, 329.63), (174.61, 220.00, 261.63), (130.81, 164.81, 196.00), (196.00, 246.94, 293.66)], "arp": [440.00, 523.25, 659.25, 880.00, 783.99, 659.25, 523.25, 440.00], "warmth": 1.15},
    {"name": "Calm Nature Ambient", "prog": [(196.00, 246.94, 293.66), (164.81, 196.00, 246.94), (130.81, 164.81, 246.94), (146.83, 185.00, 220.00)], "arp": [392.00, 493.88, 587.33, 783.99, 587.33, 493.88, 440.00, 392.00], "warmth": 1.2},
    {"name": "Soft Santoor & Bell Melody", "prog": [(246.94, 293.66, 369.99), (196.00, 246.94, 293.66), (220.00, 261.63, 329.63), (185.00, 220.00, 277.18)], "arp": [493.88, 587.33, 739.99, 659.25, 587.33, 493.88, 440.00, 493.88], "warmth": 0.95},
    {"name": "Deep Meditative Horizon", "prog": [(130.81, 196.00, 246.94), (146.83, 220.00, 261.63), (164.81, 246.94, 329.63), (174.61, 261.63, 349.23)], "arp": [261.63, 329.63, 392.00, 493.88, 523.25, 493.88, 392.00, 329.63], "warmth": 1.3}
]

def generate_standard_music_track(filename, duration_sec, music_idx):
    sample_rate = 44100
    n_samples = int(sample_rate * duration_sec)
    t = np.linspace(0, duration_sec, n_samples, endpoint=False)
    style = MUSIC_STYLES[music_idx % len(MUSIC_STYLES)]

    audio = np.zeros_like(t)
    chords = style["prog"]
    seg_len = duration_sec / len(chords)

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

    arp_notes = style["arp"]
    note_dur = duration_sec / (len(arp_notes) * 2)
    for n_idx in range(len(arp_notes) * 2):
        freq = arp_notes[n_idx % len(arp_notes)]
        start_t = n_idx * note_dur
        mask = (t >= start_t) & (t < start_t + note_dur)
        lt = t[mask] - start_t
        if len(lt) == 0:
            continue
        pluck_env = np.exp(-3.2 * lt / note_dur) * np.minimum(1.0, lt / 0.02)
        note_wave = (
            np.sin(2 * np.pi * freq * lt) * 0.32 +
            np.sin(2 * np.pi * (freq * 2.0) * lt) * 0.10
        ) * pluck_env
        audio[mask] += note_wave

    fade_in = np.minimum(1.0, t / 0.8)
    fade_out = np.minimum(1.0, (duration_sec - t) / 1.0)
    audio = audio * fade_in * fade_out

    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = (audio / max_val) * 14000.0
    pcm = np.clip(audio, -32767, 32767).astype(np.int16)

    with wave.open(filename, 'w') as wf:
        wf.setparams((1, 2, sample_rate, len(pcm), 'NONE', 'not compressed'))
        wf.writeframes(pcm.tobytes())

# ==========================================
# ৮. রিলস রেন্ডারার
# ==========================================
async def render_reel_layers(content, theme, font_obj, v_style_idx, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""
    f_css = font_obj["css"]
    v_sz = font_obj["v_size"] + random.randint(0, 4)
    v_type = v_style_idx % 4

    font_Import = "<link href='https://fonts.googleapis.com/css2?family=Atma:wght@600;700&family=Hind+Siliguri:wght@600;700&family=Mina:wght@700&family=Noto+Serif+Bengali:wght@600;700&family=Tiro+Bangla&display=swap' rel='stylesheet'>"

    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{ width:1080px; height:1920px; background:{theme['bg']}; position:relative; overflow:hidden; }}
      .photo {{ width:100%; height:100%; background:url('{bg_url}') center/cover no-repeat; opacity:0.65; filter:saturate(1.35) contrast(1.1); }}
      .grad {{ position:absolute; inset:0; background:{theme['vid_grad']}; }}
    </style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""

    if v_type == 0:
        inner_card = f"""
        <div style="background:rgba(0,0,0,0.56); border:4px solid {theme['primary']}; border-radius:40px; padding:55px 45px; text-align:center; box-shadow:0 25px 60px rgba(0,0,0,0.65); backdrop-filter:blur(12px);">
          <div style="width:210px; height:210px; border-radius:50%; overflow:hidden; border:5px solid {theme['primary']}; margin:0 auto 32px auto; box-shadow:0 12px 30px rgba(0,0,0,0.5);">
            <img src="{bg_url}" style="width:100%; height:100%; object-fit:cover;"/>
          </div>
          <div style="font-size:{v_sz}px; font-weight:700; color:{theme['secondary']}; line-height:1.42; text-shadow:0 4px 16px rgba(0,0,0,0.8);">
            “<span style="color:{theme['primary']};">{content['part1']} {content['part2']}</span> {content['part3']} {content['part4']}”
          </div>
          <div style="width:320px; height:5px; background:{theme['accent']}; margin:30px auto; border-radius:4px;"></div>
          <div style="font-size:44px; font-weight:700; color:{theme['primary']};">- {content['author']}</div>
        </div>"""
    elif v_type == 1:
        inner_card = f"""
        <div style="background:rgba(10,14,28,0.68); border-left:10px solid {theme['primary']}; border-right:10px solid {theme['accent']}; border-radius:32px; padding:55px 48px; text-align:center; box-shadow:0 25px 60px rgba(0,0,0,0.7);">
          <div style="width:100%; height:250px; border-radius:22px; overflow:hidden; border:4px solid {theme['primary']}; margin-bottom:34px;">
            <img src="{bg_url}" style="width:100%; height:100%; object-fit:cover;"/>
          </div>
          <div style="font-size:{v_sz}px; font-weight:700; color:#ffffff; line-height:1.42;">
            “{content['part1']} <span style="color:{theme['primary']};">{content['part2']} {content['part3']}</span> {content['part4']}”
          </div>
          <div style="margin-top:32px; font-size:44px; font-weight:700; color:{theme['primary']};">- {content['author']}</div>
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
          <div style="font-size:42px; font-weight:700; color:#d90429;">- {content['author']}</div>
        </div>"""
    else:
        inner_card = f"""
        <div style="text-align:left; padding:20px 10px;">
          <div style="font-size:{v_sz+6}px; font-weight:700; color:{theme['primary']}; line-height:1.28; text-shadow:0 5px 18px rgba(0,0,0,0.85);">“{content['part1']}</div>
          <div style="font-size:{v_sz+2}px; font-weight:700; color:#ffffff; line-height:1.28; margin-top:8px; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part2']}</div>
          <div style="width:450px; height:7px; background:{theme['accent']}; margin:28px 0; border-radius:4px;"></div>
          <div style="font-size:{v_sz+6}px; font-weight:700; color:{theme['primary']}; line-height:1.28; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part3']}</div>
          <div style="font-size:{v_sz+2}px; font-weight:700; color:#ffffff; line-height:1.28; margin-top:8px; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part4']}”</div>
          <div style="display:flex; align-items:center; gap:24px; margin-top:42px; background:rgba(0,0,0,0.55); padding:20px 30px; border-radius:24px; border:2px solid {theme['primary']};">
            <img src="{bg_url}" style="width:110px; height:110px; border-radius:50%; object-fit:cover; border:4px solid {theme['primary']};"/>
            <div style="font-size:42px; font-weight:700; color:{theme['primary']};">- {content['author']}</div>
          </div>
        </div>"""

    ov_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
    <style>
      * {{ margin:0; padding:0; box-sizing:border-box; }}
      body {{
        width:1080px; height:1920px; background:transparent;
        font-family:{f_css}; color:#fff;
        display:flex; flex-direction:column; justify-content:space-between;
        padding:95px 65px 150px 65px;
      }}
      .top-row {{ display:flex; justify-content:space-between; align-items:center; }}
      .cat-badge {{
        background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:12px 36px; border-radius:40px;
        font-size:32px; font-weight:700; box-shadow:0 8px 25px rgba(0,0,0,0.45);
      }}
      .follow-pill {{
        margin:0 auto; background:rgba(0,0,0,0.65); border:2.5px solid {theme['primary']};
        color:#ffffff; padding:12px 42px; border-radius:50px; font-size:28px; font-weight:700;
        text-align:center;
      }}
    </style></head><body>
      <div class="top-row">
        <div class="cat-badge">✦ {content['category']}</div>
        {DRISHTYKON_EYE_SVG}
      </div>
      {inner_card}
      <div class="follow-pill">ফলো করুন: দৃষ্টিকোণ • শেয়ার করুন ❤️</div>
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

    duration = round(random.uniform(8.0, 9.5), 2)
    generate_standard_music_track("music.wav", duration, music_idx)

    filter_complex = (
        f"[0:v]scale=1380:2450,zoompan=z='min(zoom+0.0008,1.25)':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:s=1080x1920:fps=25[bg];"
        f"[bg][2:v]overlay=x='sin(t*1.5)*30':y='mod(t*60,1920)-960'[bg_fx];"
        f"[bg_fx][1:v]overlay=0:0[vid_ov];"
        f"[3:a]volume=1.4,asplit=2[a_wave][a_out];"
        f"[a_wave]showwaves=s=660x85:mode=cline:rate=25:colors={theme['wave_col']},format=yuva420p[waves];"
        f"[vid_ov][waves]overlay=(W-w)/2:1650[v_wave];"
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
    except Exception:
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
# ৯. ফেসবুক পেজ ও গ্রুপ অটো-পাবলিশার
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
    time.sleep(random.randint(4, 10))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    for attempt in range(3):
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
    time.sleep(random.randint(4, 10))
    endpoints = [
        f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos"
    ]
    for url in endpoints:
        for attempt in range(2):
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

    style_idx = (state.get("style_index", 0) + random.randint(1, 4)) % 5
    theme_idx = (state.get("theme_index", 0) + random.randint(1, len(VIBRANT_THEMES) - 1)) % len(VIBRANT_THEMES)
    music_idx = (state.get("music_index", 0) + random.randint(1, len(MUSIC_STYLES) - 1)) % len(MUSIC_STYLES)
    v_style_idx = (state.get("v_style_index", 0) + 1) % 4
    font_obj = random.choice(BENGALI_FONTS)
    post_type = state.get("post_type", "photo")

    theme_obj = VIBRANT_THEMES[theme_idx]
    content = select_next_verified_content(used_records)
    record_used_quote(content["quote"], content["caption"], state)

    emojis = ["✨", "🌿", "🤍", "🌙", "🌸", "💫"]
    cta_hook = random.choice(ENGAGEMENT_HOOKS)
    full_caption = (
        f"{content['caption']} {random.choice(emojis)}\n\n"
        f"✍️ {content['author']}\n\n"
        f"{cta_hook}\n\n"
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

    state.update({
        "post_type": next_type,
        "style_index": style_idx,
        "theme_index": theme_idx,
        "music_index": music_idx,
        "v_style_index": v_style_idx
    })
    save_state(state)

if __name__ == "__main__":
    asyncio.run(main())
