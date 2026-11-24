import os
import re
import glob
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
# ২. ফন্ট এবং কালার থিম ব্যাংক
# ==========================================
BENGALI_FONTS = [
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 62, "v_size": 66},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 58, "v_size": 62},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 60, "v_size": 64},
    {"name": "Mina", "css": "'Mina', sans-serif", "q_size": 58, "v_size": 62}
]

VIBRANT_THEMES = [
    {
        "name": "Gold & Midnight",
        "primary": "#ffea00", "secondary": "#ffffff", "accent": "#00f5d4",
        "badge_bg": "#ffea00", "badge_txt": "#1e1b4b", "bar_col": "yellow"
    },
    {
        "name": "Ocean & Amber",
        "primary": "#ffbe0b", "secondary": "#ffffff", "accent": "#ff006e",
        "badge_bg": "#ffbe0b", "badge_txt": "#00253b", "bar_col": "gold"
    },
    {
        "name": "Emerald & Lemon",
        "primary": "#ffff3f", "secondary": "#ffffff", "accent": "#70e000",
        "badge_bg": "#ffff3f", "badge_txt": "#003515", "bar_col": "yellow"
    },
    {
        "name": "Crimson & Gold",
        "primary": "#fde047", "secondary": "#ffffff", "accent": "#38bdf8",
        "badge_bg": "#fde047", "badge_txt": "#450a0a", "bar_col": "yellow"
    },
    {
        "name": "Cyan & Violet",
        "primary": "#00f5d4", "secondary": "#ffffff", "accent": "#ffbe0b",
        "badge_bg": "#00f5d4", "badge_txt": "#10002b", "bar_col": "cyan"
    }
]

CATEGORY_HASHTAGS = {
    "পবিত্র কুরআনের বাণী": ["#আল_কুরআন", "#কুরআনের_আলো", "#তাওয়াক্কুল", "#ইসলামিক_বাণী", "#মানসিক_প্রশান্তি"],
    "সহীহ হাদিসের শিক্ষা": ["#সহীহ_হাদিস", "#রাসূলের_বাণী", "#সুন্নাহ", "#উত্তম_চরিত্র", "#ইসলামিক_শিক্ষা"],
    "নবী-রাসুল ও সাহাবীদের উক্তি": ["#সাহাবীদের_বাণী", "#হযরত_আলী", "#হযরত_উমর", "#প্রজ্ঞা", "#ধৈর্য"],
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

# ==========================================
# ৩. সংক্ষিপ্ত ও ধারালো বাণী ব্যাংক
# ==========================================
VERIFIED_QUOTES_DB = [
    # --- মধ্যবিত্তের নীরব কষ্ট ---
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত পরিবারের সন্তানরা কখনো নিজের শখের কথা মুখ ফুটে বলে না, পকেটের অবস্থা দেখে নিজেরাই শখ মাটিচাপা দেয়।", "বাস্তব জীবনবোধ", "পরিবারের মুখে হাসি ফোটাতে গিয়ে মধ্যবিত্ত সন্তানরা নীরবে নিজেদের স্বপ্ন বিসর্জন দেয়।", "rain night city"),
    ("মধ্যবিত্তের নীরব কষ্ট", "পকেটে টাকা না থাকলে পৃথিবীর সবচেয়ে আপন মানুষগুলোও কেমন যেন অপরিচিত আচরণ শুরু করে।", "জীবনের কঠিন সত্য", "অভাবের দিনে মানুষের আসল রূপ চেনা যায়, তখন শত ডাকলেও কাউকে পাশে পাওয়া যায় না।", "lonely man walking rain"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত ঘরের ছেলেদের কাঁদতে নেই, বুকের ভেতর পাহাড় সমান কষ্ট নিয়েও সবার সামনে হাসিমুখে দায়িত্ব পালন করতে হয়।", "বাস্তব অভিজ্ঞতা", "মাথার ওপর পরিবারের দায়িত্ব থাকলে নিজের ক্লান্তির কথা বলার জায়গাটুকুও থাকে না।", "city lights night"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মাসের শেষ দিকে মানিব্যাগের খালি পকেট আর পরিবারের হাজারো প্রয়োজনের মাঝখানে দাঁড়িয়ে যে নীরব যুদ্ধ চলে, তার নামই মধ্যবিত্ত জীবন।", "হুমায়ূন আহমেদ", "বাইরে থেকে পরিপাটি পোশাক দেখে মধ্যবিত্তের ভেতরের হাহাকার কখনো অনুমান করা যায় না।", "rainy window night"),
    ("মধ্যবিত্তের নীরব কষ্ট", "নিজের ছেঁড়া জুতো লুকিয়ে রেখে যে মানুষটি পুরো পরিবারের ঈদের নতুন জামা কেনে, তার নাম মধ্যবিত্ত বাবা।", "জীবনের গল্প", "বাবার ত্যাগের কথা কোনো বইয়ে লেখা না থাকলেও সন্তানের পুরো জীবনজুড়ে জড়িয়ে থাকে।", "sunset nature"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্তদের সবচেয়ে বড় ভয় হলো সম্মান হারানোর ভয়, তারা না পারে হাত পাততে আর না পারে বুকের অভাব কাউকে দেখাতে।", "বাস্তব জীবনবোধ", "আত্মসম্মান বাঁচিয়ে সংসার চালানোর লড়াইটা মধ্যবিত্ত ছাড়া অন্য কেউ বুঝবে না।", "candle dark room"),
    ("মধ্যবিত্তের নীরব কষ্ট", "হাসপাতালের বিলের কাগজ হাতে নিয়ে একজন মধ্যবিত্ত পুরুষের অসহায় চোখের দিকে তাকালে বোঝা যায় টাকা ছাড়া মানুষ কতটা অসহায়।", "জীবনের কঠিন সত্য", "সুস্থ থাকাটা যে কত বড় নেয়ামত, তা কেবল অসুস্থ হলেই হাড়ে হাড়ে টের পাওয়া যায়।", "quiet street night"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্তরা রেস্তোরাঁর মেনু কার্ডে খাবারের নাম নয়, আগে ডান পাশের দামের তালিকা দেখে অর্ডার দেয়।", "বাস্তব অভিজ্ঞতা", "পকেটের হিসাব করে চলতে চলতে মধ্যবিত্তরা নিজেদের শখ ভুলে যেতেই অভ্যস্ত হয়ে যায়।", "coffee rain window"),
    ("মধ্যবিত্তের নীরব কষ্ট", "মধ্যবিত্ত পরিবারের মেয়েরা বাবার পকেটের দিকে তাকিয়ে কখনো দামি গয়না বা শাড়ির আবদার করে না, অল্পতেই তারা সুখ খুঁজে নেয়।", "বাস্তব জীবনবোধ", "বাবার কষ্ট বুঝতে পারা মেয়েরাই পৃথিবীর সবচেয়ে সুন্দর মনের অধিকারী হয়।", "evening window rain"),
    ("মধ্যবিত্তের নীরব কষ্ট", "সারা মাস হাড়ভাঙা খাটুনির পর ঘরভাড়া আর বাজার করতেই যখন পকেট খালি হয়ে যায়, তখন দীর্ঘশ্বাস ছাড়া আর কিছুই থাকে না।", "জীবনের গল্প", "তবুও পরদিন সকালে নতুন আশায় বুক বেঁধে আবার কাজে বেরিয়ে পড়াই মধ্যবিত্তের জীবন।", "morning city road"),

    # --- স্বার্থপর মানুষ ও চেনা মুখ ---
    ("স্বার্থপর মানুষ ও চেনা মুখ", "মানুষ কখনো হঠাৎ করে বদলে যায় না, কেবল স্বার্থ ফুরিয়ে গেলে নিজেদের আসল চেহারাটা সামনে নিয়ে আসে।", "জীবনের কঠিন সত্য", "যাদের জন্য সবটুকু উজাড় করে দেবেন, স্বার্থ শেষ হলে তারাই সবার আগে ভুলে যাবে।", "autumn leaves falling"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "বাইরের শ/ত্রুকে ভয় পাওয়ার কিছু নেই, জীবনের সবচেয়ে বড় আ/ঘাতগুলো আসে অন্ধের মতো বিশ্বাস করা মানুষদের কাছ থেকেই।", "বাস্তব অভিজ্ঞতা", "অতিরিক্ত সরলতা মানুষকে বারবার ভুল মানুষের কাছে ঠকতে বাধ্য করে।", "dark ocean waves"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "সুসময়ে চারপাশে শত মানুষের ভিড় থাকবে, কিন্তু খারাপ সময়ে দেখবেন নিজের ছায়াটাও প্র/তারণা করে দূরে সরে গেছে।", "শেখ সাদী (রহ.)", "বিপদের দিনগুলো কষ্টের হলেও এই দিনগুলোই আসল আর নকল মানুষ চিনিয়ে দেয়।", "misty forest road"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "মিষ্টি কথা বলা মানুষগুলোকে একটু দূর থেকেই ভালোবাসুন, কারণ সামনে যারা বেশি প্রশংসা করে আড়ালে তারাই বেশি কুৎসা রটায়।", "হযরত আলী (রা.)", "মুখের মিষ্টি কথায় না ভুলে মানুষের আচরণ লক্ষ্য করলে জীবনে ঠকার সম্ভাবনা কমে যায়।", "dramatic night sky"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "উপকার করার পর মানুষের কাছ থেকে প্রতিদানের আশা করবেন না, এই শহরে মানুষ উপকার ভুলতে কয়েক মুহূর্তও সময় নেয় না।", "বাস্তব জীবনবোধ", "ভালো কাজ করুন কেবল আল্লাহর সন্তুষ্টির জন্য, মানুষের আশায় করলে দীর্ঘশ্বাসই বাড়বে।", "birds sunset sky"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "কাউকে অতিরিক্ত গুরুত্ব দিলে সে আপনাকে সস্তা ভাবতে শুরু করে, তাই সম্পর্কের ক্ষেত্রে আত্মসম্মান বজায় রাখুন।", "বাস্তব জীবনবোধ", "যেখানে আপনার কদর নেই, সেখান থেকে নীরবে সরে আসাই সবচেয়ে বড় বুদ্ধিমত্তা।", "beach waves sunset"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "মানুষ চিনতে হলে তার সাথে টাকার লেনদেন করুন বা বিপদে সাহায্য চান, মুহূর্তেই তার মুখোশ খুলে যাবে।", "হযরত উমর (রা.)", "বিপদ আর অর্থই মানুষের চরিত্র পরীক্ষার সবচেয়ে বড় কষ্টিপাথর।", "dramatic clouds sky"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "সবচেয়ে বেশি কষ্ট তখনই লাগে যখন নিজের হাতে গড়ে দেওয়া মানুষগুলোই সামান্য স্বার্থের জন্য অচেনা আচরণ করে।", "জীবনের গল্প", "সময় অনেক কিছু শেখায়, তবে আপন মানুষের দেওয়া ধোঁ/কা মানুষকে পাথর করে দেয়।", "wilted rose book"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "যাকে আপনি নিজের জীবনের গোপন কথাগুলো বিশ্বাস করে বলবেন, সম্পর্ক খারাপ হলে সেই মানুষটিই তা আপনার বিরুদ্ধে অস্ত্র হিসেবে ব্যবহার করবে।", "বাস্তব অভিজ্ঞতা", "নিজের দুর্বলতা আর গোপন কথা কখনোই কারো কাছে প্রকাশ করা বুদ্ধিমানের কাজ নয়।", "dark forest path"),
    ("স্বার্থপর মানুষ ও চেনা মুখ", "স্বার্থপর মানুষগুলো মৌমাছির মতো, যতক্ষণ আপনার কাছে টাকা ও ক্ষমতা থাকবে ততক্ষণই তারা আপনার চারপাশে ঘুরবে।", "জীবনের কঠিন সত্য", "সময় বদলে গেলে এই মানুষগুলোর ফোন নম্বরও চিরতরে ব্যস্ত হয়ে যায়।", "sunset lone tree"),

    # --- পারিবারিক টানাপোড়েন ---
    ("পারিবারিক টানাপোড়েন", "একই ছাদের নিচে থেকেও মানুষ যখন মনের ভাষা বোঝে না, তখন সেই ঘরটা শান্তির নীড় না থেকে নীরব কারাগার হয়ে যায়।", "বাস্তব জীবনবোধ", "সংসারে দামি আসবাবের চেয়ে একে অপরের প্রতি একটু সহানুভূতি থাকা অনেক বেশি জরুরি।", "rain on window"),
    ("পারিবারিক টানাপোড়েন", "পরিবারে যে মানুষটি সবার সব আবদার পূরণ করে, দিনশেষে তার মন খারাপের খবর নেওয়ার মতো কেউ থাকে না।", "জীবনের কঠিন সত্য", "দায়িত্বশীল মানুষদের সবাই কেবল ব্যবহারের বস্তু মনে করে, তাদের অনুভূতির কথা ভুলে যায়।", "evening sky clouds"),
    ("পারিবারিক টানাপোড়েন", "রক্তের সম্পর্ক থাকলেই সবাই আপন হয় না, অসময়ে যে নিঃস্বার্থভাবে হাত ধরে পাশে দাঁড়ায় সেই আসল পরিবার।", "বাস্তব অভিজ্ঞতা", "সম্পত্তি আর স্বার্থের টানে আজকাল রক্তের সম্পর্কগুলোও কাগজের মতো ছিঁড়ে যায়।", "calm lake sunset"),
    ("পারিবারিক টানাপোড়েন", "সংসারে একটুখানি ধৈর্য আর ভুল বোঝাবুঝির সময় নীরব থাকলে হয়তো চারপাশের হাজারো সুন্দর সম্পর্ক এভাবে ভেঙে যেত না।", "জীবনের গল্প", "রাগের মাথায় বলা কয়েকটি তিক্ত শব্দ সারা জীবনের ভালোবাসা নিমেষেই শেষ করে দেয়।", "calm river evening"),
    ("পারিবারিক টানাপোড়েন", "বৃদ্ধ বয়সে মা-বাবা যখন সন্তানের কাছে বোঝা হয়ে যান, পৃথিবীতে এর চেয়ে বড় অভিশাপ আর কিছু নেই।", "বাস্তব জীবনবোধ", "সময়ের চাকা ঘুরে একদিন আমাদের সবাইকেই বার্ধক্যে পৌঁছাতে হবে, এই সত্য ভুলে যাওয়া উচিত নয়।", "warm home light"),
    ("পারিবারিক টানাপোড়েন", "দাম্পত্য জীবনে তৃতীয় ব্যক্তির কথায় কান দিলে সেই সংসারে কখনো সুখ থাকে না, নিজেদের অভিমান নিজেদের ভেতরেই মেটান।", "পারিবারিক শিক্ষা", "বাইরের মানুষ কখনো সংসার জোড়া লাগাতে আসে না, তারা কেবল তামাশা দেখতেই পছন্দ করে।", "two lanterns night"),
    ("পারিবারিক টানাপোড়েন", "ভাই-বোনের সম্পর্কটা শৈশবে যতটা মধুর থাকে, বড় হয়ে স্বার্থের হিসাব শুরু হলে সেই সম্পর্কটাই কেমন যেন অচেনা হয়ে যায়।", "বাস্তব জীবনবোধ", "সম্পত্তির চেয়ে রক্তের সম্পর্কের ভালোবাসা অনেক বড়, এই বোধটুকু থাকলে পরিবার কখনো ভাঙে না।", "old wooden bridge"),
    ("পারিবারিক টানাপোড়েন", "সংসারে স্বামী-স্ত্রী দুজনেই জিততে চাইলে সংসার হেরে যায়, আর একজন ছাড় দিলে পুরো পরিবার জিতে যায়।", "পারিবারিক শিক্ষা", "ইগো বা জেদ ধরে রাখার চেয়ে প্রিয়জনের মুখের হাসি অনেক বেশি মূল্যবান।", "warm lantern night"),

    # --- বাস্তব জীবনের ধাক্কা ---
    ("বাস্তব জীবনের ধাক্কা", "বইয়ের পাতা থেকে আমরা অক্ষর চিনি, কিন্তু জীবনের আসল শিক্ষা পাওয়া যায় কাছের মানুষের অবহেলা ও বাস্তবতার ধাক্কায়।", "বাস্তব অভিজ্ঞতা", "ঠকে যাওয়া মানে হেরে যাওয়া নয়, প্রতিটি আ/ঘাত মানুষকে আরও শক্তিশালী করে তোলে।", "ocean waves rocks"),
    ("বাস্তব জীবনের ধাক্কা", "আপনার চোখের পানির মূল্য এই পৃথিবীতে কেউ দেবে না, তাই মানুষের কাছে নয় একান্তে রবের কাছে সাহায্য চান।", "জীবনের কঠিন সত্য", "মানুষ দুর্বলতা জানলে উপহাস করে, আর মহান রব বান্দার চোখের পানিকে সম্মান করেন।", "mosque sunset"),
    ("বাস্তব জীবনের ধাক্কা", "সফল না হওয়া পর্যন্ত আপনার ত্যাগের গল্প কেউ শুনবে না, এই সমাজ কেবল বিজয়ীর ফলাফলটুকুই দেখতে চায়।", "বাস্তব জীবনবোধ", "অভিযোগ বন্ধ করে নীরবে কাজ করুন, আপনার সাফল্যই একদিন সব অবহেলার জবাব দেবে।", "mountain sunrise"),
    ("বাস্তব জীবনের ধাক্কা", "সময় খারাপ গেলে নিজের ছায়াটাও অন্ধকারে মিলিয়ে যায়, তাই নিজের পায়ে শক্ত হয়ে দাঁড়াতে শেখাই জীবনের সবচেয়ে বড় জয়।", "জীবনের গল্প", "নিজের যোগ্যতা ছাড়া এই পৃথিবীতে কেউ কাউকে এক ইঞ্চি জায়গাও ছেড়ে দেয় না।", "straight forest road"),
    ("বাস্তব জীবনের ধাক্কা", "ভালো মানুষ হওয়ার কারণে হয়তো বারবার ঠকছেন, কিন্তু বিশ্বাস রাখুন সময়ের বিচারে আপনার সততাই একদিন সেরা সম্মান এনে দেবে।", "বাস্তব অভিজ্ঞতা", "মানুষের চালাকি সাময়িক জয় এনে দেয়, কিন্তু সততা মানুষকে আজীবন মানসিক প্রশান্তিতে রাখে।", "golden field sun"),
    ("বাস্তব জীবনের ধাক্কা", "সবাইকে খুশি রাখার চেষ্টা করা সবচেয়ে বড় বোকামি, সবটুকু দিয়ে দিলেও মানুষ সামান্য ভুল ধরেই সমালোচনা করবে।", "জীবনের কঠিন সত্য", "মানুষ কী বলবে সেই ভয়ে নিজের স্বপ্ন থামিয়ে দেবেন না, ন্যায়ের পথে অবিচল থাকুন।", "birds flying sky"),
    ("বাস্তব জীবনের ধাক্কা", "একসময় যাদের ছাড়া এক মুহূর্ত চলত না, সময়ের ব্যবধানে আজ দেখা হলেও না চেনার ভান করে পাশ কাটিয়ে চলে যেতে হয়।", "বাস্তব জীবনবোধ", "পৃথিবীতে কোনো সম্পর্কই চিরস্থায়ী নয়, তাই কারো ওপর অতিরিক্ত মায়া বাড়ানো নিজের কষ্টের কারণ হয়।", "misty railway track"),
    ("বাস্তব জীবনের ধাক্কা", "হাজারো মানুষের ভিড়ে দাঁড়িয়েও নিজেকে একা মনে হয় তখনই, যখন বুকের জমে থাকা কথা শোনার মতো কোনো বিশ্বস্ত মানুষ থাকে না।", "জীবনের গল্প", "বয়স বাড়ার সাথে সাথে মানুষের বন্ধুর তালিকা ছোট হতে থাকে আর নীরবতা প্রিয় হয়ে ওঠে।", "quiet park bench"),

    # --- কুরআন, হাদিস ও সাহাবীদের বাণী ---
    ("পবিত্র কুরআনের বাণী", "নিশ্চয়ই প্রতিটি কঠিন কষ্টের সাথেই রয়েছে স্বস্তি ও মুক্তি।", "আল-কুরআন (সূরা ইনশিরাহ: ৫-৬)", "বিপদ যত বড়ই হোক, মহান আল্লাহর রহমতে প্রতিটি অন্ধকারের পরেই আলোর ভোর আসে।", "sunrise mountains"),
    ("পবিত্র কুরআনের বাণী", "হে মুমিনগণ, তোমরা ধৈর্য ও নামাজের মাধ্যমে আল্লাহর কাছে সাহায্য চাও; নিশ্চয়ই আল্লাহ ধৈর্যশীলদের সাথেই আছেন।", "আল-কুরআন (সূরা বাকারা: ১৫৩)", "মন অস্থির হলে জায়নামাজে দাঁড়িয়ে রবের কাছে সাহায্য চাওয়াই সবচেয়ে বড় প্রশান্তি।", "islamic architecture"),
    ("পবিত্র কুরআনের বাণী", "যারা ঈমান আনে এবং আল্লাহর স্মরণে যাদের অন্তর প্রশান্ত হয়; জেনে রাখো, আল্লাহর স্মরণেই কেবল অস্থির হৃদয় প্রশান্তি পায়।", "আল-কুরআন (সূরা রা'দ: ২৮)", "অর্থ-সম্পদ দিয়ে বিলাসিতা কেনা যায়, কিন্তু মনের আসল প্রশান্তি মেলে কেবল স্রষ্টার স্মরণে।", "golden mosque sunset"),
    ("পবিত্র কুরআনের বাণী", "যে ব্যক্তি আল্লাহকে ভয় করে আল্লাহ তার জন্য উত্তরণের পথ তৈরি করে দেন এবং অভাবনীয় উৎস থেকে রিজিক দেন।", "আল-কুরআন (সূরা তালাক: ২-৩)", "তাওয়াক্কুল ও তাকওয়া থাকলে মহান রব অভাবনীয় উৎস থেকে বান্দার রিজিকের ব্যবস্থা করে দেন।", "starry desert night"),
    ("সহীহ হাদিসের শিক্ষা", "প্রকৃত শক্তিশালী বীর সে নয় যে কুস্তিতে জেতে, শক্তিশালী তো সেই যে রাগের সময় নিজেকে নিয়ন্ত্রণ করতে পারে।", "সহীহ বুখারী: ৬১১৪", "রাগের মাথায় নেওয়া সিদ্ধান্ত সারা জীবনের কান্নার কারণ হয়, তাই রাগ নিয়ন্ত্রণ করাই আসল বীরত্ব।", "calm sea sunset"),
    ("সহীহ হাদিসের শিক্ষা", "অঢেল ধন-সম্পদের মালিক হলেই ধনী হওয়া যায় না, আসল ধনী হলো মনের ধনী অর্থাৎ যা আছে তাতেই সন্তুষ্ট থাকা।", "সহীহ বুখারী: ৬৪৪৬", "যার মনে প্রাপ্তির সন্তুষ্টি আছে, অল্প আয়েও সে পৃথিবীর সবচেয়ে সুখী মানুষ।", "peaceful river nature"),
    ("সহীহ হাদিসের শিক্ষা", "যে ব্যক্তি পৃথিবীর মানুষের প্রতি দয়া দেখায় না, আসমানের মালিক মহান আল্লাহও তার প্রতি দয়া করেন না।", "সহীহ মুসলিম: ২৩১৯", "অসহায় মানুষ ও প্রাণীর প্রতি সদয় হোন, আসমানের মালিক আপনার প্রতি সদয় হবেন।", "green leaf rain"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "সত্য কথা বলার কারণে যদি তুমি দুনিয়াতে একা হয়ে যাও তবুও ভয় পেয়ো না, কারণ সত্যবাদীদের সাথে স্বয়ং আল্লাহ থাকেন।", "হযরত উমর ইবনুল খাত্তাব (রা.)", "মিথ্যার দল যত বড়ই হোক, শেষ বিজয় সবসময় সত্য ও ন্যায়েরই হয়।", "mountain peak sunrise"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "প্রচণ্ড রাগের মাথায় কখনো সিদ্ধান্ত নিও না, আর অতিরিক্ত খুশির সময় কাউকে কোনো বড় প্রতিশ্রুতি দিও না।", "হযরত আলী (রা.)", "আবেগ যখন চরমে থাকে তখন বিবেক ঠিকমতো কাজ করে না, তাই শান্ত মাথায় সিদ্ধান্ত নিন।", "calm lake mountain")
]

# ডাটাবেসের বাণী শেষ হলে অটোমেটিক নতুন বাণী তৈরির ইঞ্জিন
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

# ==========================================
# ৪. স্টেট, স্মার্ট মিডিয়া রোটেশন ও ডুপ্লিকেট চেকার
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
        "used_hashes": []
    }

def save_state(state):
    with open(STATE_FILE, "w", encoding="utf-8") as f:
        json.dump(state, f, ensure_ascii=False, indent=2)

def pick_next_local_media(folder, extensions, state, state_key):
    """ফোল্ডার থেকে সব ফাইল পড়ে পর্যায়ক্রমে একটি করে সিলেক্ট করে, যাতে রিপিট না হয়"""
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
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos?type=uploaded&fields=name&limit=80&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/videos?fields=description&limit=80&access_token={FB_ACCESS_TOKEN}"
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

def is_duplicate(quote_text, caption_text, used_records):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    for rec in used_records:
        if q_hash in rec or clean_q[:20] in rec:
            return True
        parts = rec.split("|||")
        old_q = parts[1] if len(parts) > 1 else rec
        if SequenceMatcher(None, clean_q, old_q).ratio() > 0.50:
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
    state["used_hashes"] = used_list[-350:]

def split_quote_into_2_parts(quote_text):
    words = quote_text.split()
    mid = max(1, len(words) // 2)
    return " ".join(words[:mid]), " ".join(words[mid:])

def build_topic_hashtags(cat_name):
    pool = CATEGORY_HASHTAGS.get(cat_name, ["#অনুপ্রেরণা", "#জীবনবোধ", "#বাস্তব_কথা"])
    chosen = random.sample(pool, min(4, len(pool)))
    chosen.append("#দৃষ্টিকোণ")
    return " ".join(chosen)

def select_next_verified_content(used_records):
    shuffled_db = random.sample(VERIFIED_QUOTES_DB, len(VERIFIED_QUOTES_DB))
    for cat, q_text, auth, cap_txt, media_q in shuffled_db:
        if not is_duplicate(q_text, cap_txt, used_records):
            p1, p2 = split_quote_into_2_parts(q_text)
            return {
                "category": cat, "quote": q_text, "part1": p1, "part2": p2,
                "author": auth, "caption": cap_txt,
                "hashtags": build_topic_hashtags(cat), "media_keyword": media_q
            }

    for _ in range(30):
        q_text = f"{random.choice(DYNAMIC_OPENERS)} {random.choice(DYNAMIC_MIDDLES)} {random.choice(DYNAMIC_ENDINGS)}"
        cap_txt = "বাস্তব জীবনের এই চিরন্তন সত্যটি আমাদের প্রতিদিন নতুন করে ভাবতে শেখায়।"
        if not is_duplicate(q_text, cap_txt, used_records):
            p1, p2 = split_quote_into_2_parts(q_text)
            return {
                "category": "বাস্তব জীবনের ধাক্কা", "quote": q_text, "part1": p1, "part2": p2,
                "author": "বাস্তব জীবনবোধ", "caption": cap_txt,
                "hashtags": build_topic_hashtags("বাস্তব জীবনের ধাক্কা"), "media_keyword": "sunset road aesthetic"
            }

    cat, q_text, auth, cap_txt, media_q = random.choice(VERIFIED_QUOTES_DB)
    p1, p2 = split_quote_into_2_parts(q_text)
    return {
        "category": cat, "quote": q_text, "part1": p1, "part2": p2,
        "author": auth, "caption": cap_txt,
        "hashtags": build_topic_hashtags(cat), "media_keyword": media_q
    }

# ==========================================
# ৫. অডিও এবং ছবি প্রস্তুতি (লোকাল মিউজিক ও ভিডিও প্রায়োরিটি)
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
    else:
        print("No audio found in 'music/' folder, using fallback synth.")
        generate_fallback_music("fallback.wav", duration_sec)
        return "fallback.wav"

def extract_frame_from_local_video(state, output_path="thumb.jpg"):
    """ফটোকার্ডের জন্য ব্যাকআপ হিসেবে লোকাল ভিডিও থেকে একটি সুন্দর ফ্রেম কেটে নেয়"""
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
        print("No video found in 'videos/' folder, using smooth zoompan image...")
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
    content = select_next_verified_content(used_records)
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
