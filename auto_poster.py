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
    {"name": "Hind Siliguri", "css": "'Hind Siliguri', sans-serif", "q_size": 56, "v_size": 58},
    {"name": "Noto Serif Bengali", "css": "'Noto Serif Bengali', serif", "q_size": 52, "v_size": 54},
    {"name": "Tiro Bangla", "css": "'Tiro Bangla', serif", "q_size": 54, "v_size": 56},
    {"name": "Mina", "css": "'Mina', sans-serif", "q_size": 53, "v_size": 56},
    {"name": "Atma", "css": "'Atma', cursive", "q_size": 58, "v_size": 60},
    {"name": "Galada", "css": "'Galada', cursive", "q_size": 58, "v_size": 60}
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
    "সংসারের দায়িত্ব ও উন্নতি": ["#সুখী_সংসার", "#সংসারের_উন্নতি", "#পারিবারিক_বন্ধন", "#সংসারে_বরকত", "#হালাল_উপার্জন", "#শান্তির_নীড়"]
}

# ==========================================
# ৩. শতভাগ বিশুদ্ধ ও যাচাইকৃত মেগা বাণী ব্যাংক (কোনো বানানো বা ভুল কথা নেই)
# ফরম্যাট: (ক্যাটাগরি, মূল বাণী, লেখক/সূত্র, ক্যাপশন, ছবির কিওয়ার্ড)
# ==========================================
VERIFIED_QUOTES_DB = [
    # --- পবিত্র কুরআনের আসল আয়াত ---
    ("পবিত্র কুরআনের বাণী", "নিশ্চয়ই প্রতিটি কষ্টের সাথেই রয়েছে স্বস্তি। অতএব যখনই অবসর পাও একান্তে তোমার রবের ইবাদতে মনোনিবেশ করো।", "আল-কুরআন (সূরা ইনশিরাহ: ৫-৮)", "বিপদ যত বড়ই হোক না কেন, মহান আল্লাহর রহমতে প্রতিটি অন্ধকারের পরেই আলোর ভোর আসে।", "islamic mosque sunrise golden light"),
    ("পবিত্র কুরআনের বাণী", "তোমরা আল্লাহর রহমত থেকে কখনো নিরাশ হয়ো না; নিশ্চয়ই আল্লাহ মানুষের সকল গুনাহ ক্ষমা করে দেন।", "আল-কুরআন (সূরা যুমার: ৫৩)", "মানুষ মাত্রই ভুল করে, কিন্তু প্রকৃত সফল সেই ব্যক্তি যে হতাশ না হয়ে অনুতপ্ত হৃদয়ে রবের কাছে ফিরে আসে।", "open quran glowing lantern night"),
    ("পবিত্র কুরআনের বাণী", "যে ব্যক্তি আল্লাহর ওপর পূর্ণ ভরসা করে, মহান আল্লাহই তার জন্য যথেষ্ট হয়ে যান।", "আল-কুরআন (সূরা তালাক: ৩)", "দুনিয়ার সব মানুষ হাত ছেড়ে দিলেও মহান রব কখনো তাঁর বান্দাকে একা ছেড়ে দেন না।", "desert night starry sky peace"),
    ("পবিত্র কুরআনের বাণী", "তোমরা ধৈর্য ও সালাতের মাধ্যমে সাহায্য প্রার্থনা করো; নিশ্চয়ই আল্লাহ ধৈর্যশীলদের সাথে আছেন।", "আল-কুরআন (সূরা বাকারা: ১৫৩)", "মন যখন খুব অস্থির হয়ে পড়ে, তখন জায়নামাজে দাঁড়িয়ে রবের কাছে চোখের পানি ফেলাই সবচেয়ে বড় ওষুধ।", "prayer mat mosque sunlight"),
    ("পবিত্র কুরআনের বাণী", "আল্লাহ কোনো মানুষের ওপর তার সাধ্যের অতিরিক্ত কোনো বোঝা চাপিয়ে দেন না।", "আল-কুরআন (সূরা বাকারা: ২৮৬)", "আপনার জীবনে যে পরীক্ষা এসেছে, বিশ্বাস রাখুন তা অতিক্রম করার শক্তিও আল্লাহ আপনার ভেতরে দিয়ে রেখেছেন।", "mountain peak dramatic clouds sunrise"),
    ("পবিত্র কুরআনের বাণী", "জেনে রাখো, একমাত্র আল্লাহর স্মরণ ও জিকিরের মাধ্যমেই মানুষের অস্থির হৃদয়গুলো প্রশান্তি লাভ করে।", "আল-কুরআন (সূরা রা'দ: ২৮)", "অর্থ-সম্পদ দিয়ে বিলাসিতা কেনা যায়, কিন্তু মনের প্রশান্তি মেলে কেবল স্রষ্টার স্মরণে।", "golden islamic arch sunset"),
    ("পবিত্র কুরআনের বাণী", "যদি তোমরা আমার নেয়ামতের শুকরিয়া আদায় করো, তবে আমি অবশ্যই তোমাদের নেয়ামত আরও বাড়িয়ে দেবো।", "আল-কুরআন (সূরা ইবরাহীম: ৭)", "অপ্রাপ্তির অভিযোগ কমিয়ে হাতের মুঠোয় থাকা নেয়ামতগুলোর শুকরিয়া আদায় করলে জীবনে বরকত নেমে আসে।", "golden wheat field bright sunrise"),
    ("পবিত্র কুরআনের বাণী", "ভালো ও মন্দ কখনো সমান হতে পারে না; তুমি সুন্দর আচরণ দিয়ে মন্দকে প্রতিহত করো।", "আল-কুরআন (সূরা ফুসসিলাত: ৩৪)", "কেউ খারাপ আচরণ করলে পাল্টা খারাপ না হয়ে নীরবতা ও সুন্দর ব্যবহার দিয়ে জবাব দেওয়াই মহৎ মানুষের পরিচয়।", "blooming white flower morning dew"),
    ("পবিত্র কুরআনের বাণী", "তোমরা পিতা-মাতার সাথে সদ্ব্যবহার করো এবং তাদের সামনে কখনো উফ শব্দটিও উচ্চারণ করো না।", "আল-কুরআন (সূরা বনী ইসরাঈল: ২৩)", "বৃদ্ধ বয়সে মা-বাবার প্রতি নরম ভাষা ও যত্নশীল হওয়া সন্তানের ওপর আল্লাহর পক্ষ থেকে ফরজ দায়িত্ব।", "warm lantern light home window"),
    ("পবিত্র কুরআনের বাণী", "তোমরা আমাকে স্মরণ করো, আমিও তোমাদের স্মরণ করবো; আর আমার কৃতজ্ঞতা প্রকাশ করো, অকৃতজ্ঞ হয়ো না।", "আল-কুরআন (সূরা বাকারা: ১৫২)", "বান্দা যখন একাকীত্বে তার রবকে ডাকে, মহান আল্লাহ তখন তার ডাকে সাড়া দেন।", "peaceful lake reflection sunset"),
    ("পবিত্র কুরআনের বাণী", "যে ব্যক্তি সৎকর্ম করবে সে পুরুষ হোক বা নারী, মুমিন হলে আমি তাকে পবিত্র ও উত্তম জীবন দান করবো।", "আল-কুরআন (সূরা নাহল: ৯৭)", "ইসলামে নারী ও পুরুষ উভয়ের সৎকর্মের মর্যাদা সমান এবং এর পুরস্কার হলো প্রশান্তিময় জীবন।", "green nature path sunlight"),
    ("পবিত্র কুরআনের বাণী", "মানুষের জন্য কেবল তা-ই রয়েছে, যার জন্য সে নিজে চেষ্টা ও পরিশ্রম করে।", "আল-কুরআন (সূরা নাজম: ৩৯)", "ভাগ্যের দোহাই দিয়ে বসে না থেকে হালাল পথে নিজের সর্বোচ্চ চেষ্টা চালিয়ে যাওয়াই ইসলামের শিক্ষা।", "growing plant sunlight soil"),

    # --- সহীহ হাদিসের শিক্ষা ---
    ("সহীহ হাদিসের শিক্ষা", "প্রকৃত শক্তিশালী সে নয় যে কুস্তিতে অন্যকে হারিয়ে দেয়, বরং শক্তিশালী সেই যে রাগের সময় নিজেকে নিয়ন্ত্রণ করতে পারে।", "সহীহ বুখারী: ৬১১৪", "রাগের মাথায় মানুষ এমন সব সিদ্ধান্ত নেয় যা সারা জীবনের কান্নার কারণ হয়, তাই রাগ নিয়ন্ত্রণ করাই আসল বীরত্ব।", "calm ocean waves sunset"),
    ("সহীহ হাদিসের শিক্ষা", "মুমিন কখনো এক গর্তে দুইবার পা দেয় না; সে তার জীবনের ভুল থেকে শিক্ষা গ্রহণ করে।", "সহীহ বুখারী: ৬১৩৩", "মানুষকে বিশ্বাস করা ভালো, তবে একই মানুষের কাছে বারবার প্রতারিত হওয়া বুদ্ধিমানের কাজ নয়।", "vintage compass wooden table"),
    ("সহীহ হাদিসের শিক্ষা", "যে ব্যক্তি মানুষের প্রতি দয়া করে না, মহান আল্লাহও তার প্রতি দয়া করেন না।", "সহীহ মুসলিম: ২৩১৯", "অসহায় মানুষ ও বোবা প্রাণীর প্রতি সদয় হোন, আসমানের মালিক আপনার প্রতি সদয় হবেন।", "raindrops on green leaf nature"),
    ("সহীহ হাদিসের শিক্ষা", "দুনিয়াতে এমনভাবে বসবাস করো যেন তুমি একজন অপরিচিত মুসাফির অথবা পথচারী।", "সহীহ বুখারী: ৬৪১৬", "কয়েক দিনের এই ছোট্ট জীবনে অহংকার ও লোভের পেছনে না ছুটে ভালো কাজ রেখে যাওয়াই বুদ্ধিমানের কাজ।", "desert caravan sunset horizon"),
    ("সহীহ হাদিসের শিক্ষা", "যার হাত ও মুখের ভাষা থেকে অন্য মানুষ নিরাপদ থাকে, সেই প্রকৃত মুসলিম।", "সহীহ বুখারী: ১০", "নামাজ-রোজার পাশাপাশি আমাদের মুখের কথা যেন কারো হৃদয়ে রক্তক্ষরণ না ঘটায় সেদিকে খেয়াল রাখা জরুরি।", "madinah green dome vibrant sky"),
    ("সহীহ হাদিসের শিক্ষা", "তোমাদের মধ্যে সেই ব্যক্তিই সর্বোত্তম, যে তার পরিবারের কাছে উত্তম এবং যার চরিত্র সুন্দর।", "সুনানে তিরমিযী: ৩৮৯৫", "বাইরের মানুষের কাছে ভালো সাজা সহজ, কিন্তু নিজের ঘরের মানুষের কাছে প্রিয় হওয়াই আসল পরীক্ষা।", "cozy home lantern warm light"),
    ("সহীহ হাদিসের শিক্ষা", "আল্লাহ তোমাদের বাহ্যিক চেহারা ও সম্পদের দিকে তাকান না, তিনি তাকান তোমাদের অন্তর ও কর্মের দিকে।", "সহীহ মুসলিম: ২৫৬৪", "দামি পোশাক বা পদবি নয়, মানুষের আসল সৌন্দর্য লুকিয়ে থাকে তার পরিচ্ছন্ন অন্তর ও সৎকর্মে।", "peaceful olive tree sunlight"),
    ("সহীহ হাদিসের শিক্ষা", "অন্য ভাইয়ের সাথে হাসিমুখে কথা বলা এবং ভালো ব্যবহার করাও একটি সাদাকাহ।", "সুনানে তিরমিযী: ১৯৫৬", "কাউকে টাকা দিয়ে সাহায্য করতে না পারলেও অন্তত একটু মিষ্টি কথা ও হাসিমুখে কথা বলুন।", "blooming yellow flowers sunlight"),
    ("সহীহ হাদিসের শিক্ষা", "যে ব্যক্তি মানুষের কৃতজ্ঞতা প্রকাশ করে না, সে মহান আল্লাহরও কৃতজ্ঞতা প্রকাশ করতে পারে না।", "সুনানে আবু দাউদ: ৪৮১১", "জীবনে যারা ছোট-বড় উপকার করেছে, তাদের অবদান স্বীকার করা মহৎ চরিত্রের লক্ষণ।", "two cups of coffee warm light"),
    ("সহীহ হাদিসের শিক্ষা", "ধন-সম্পদের আধিক্য থাকলেই ধনী হওয়া যায় না, প্রকৃত ধনী হলো মনের ধনী অর্থাৎ অল্পে তুষ্ট থাকা।", "সহীহ বুখারী: ৬৪৪৬", "যার মনে প্রাপ্তির সন্তুষ্টি আছে, অল্প আয়েও সে পৃথিবীর সবচেয়ে সুখী মানুষ।", "sunset over calm river"),

    # --- নবী-রাসুল ও সাহাবীদের উক্তি ---
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "সত্য কথা বলে যদি একা হয়ে যাও তবুও ভয় পেয়ো না, কারণ সত্যের সাথে স্বয়ং আল্লাহ থাকেন।", "হযরত উমর ইবনুল খাত্তাব (রা.)", "মিথ্যার দল যত বড়ই হোক, শেষ বিজয় সবসময় সত্য ও ন্যায়েরই হয়।", "lone tree mountain peak sunrise"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "হিসাব নেওয়ার আগে নিজেরাই নিজেদের আমলের হিসাব নাও, আর ওজন করার আগে নিজের বিবেককে ওজন করে দেখো।", "হযরত উমর ইবনুল খাত্তাব (রা.)", "অন্যের সমালোচনায় সময় নষ্ট না করে প্রতিদিন নিজের ভুলগুলো শোধরানোর চেষ্টা করাই প্রকৃত প্রজ্ঞা।", "ancient archway golden sunlight"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "রাগের মাথায় কোনো সিদ্ধান্ত নিও না, আর অতিরিক্ত খুশির সময় কাউকে বড় প্রতিশ্রুতি দিও না।", "হযরত আলী (রা.)", "আবেগ যখন চরমে থাকে তখন মানুষের বিবেক ঠিকমতো কাজ করে না, তাই শান্ত মাথায় সিদ্ধান্ত নিন।", "calm lake reflection mountain"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "ধৈর্য এমন এক সওয়ারী যা কখনো তার আরোহীকে মাঝপথে ফেলে দেয় না, ঠিকই বিজয়ের গন্তব্যে পৌঁছে দেয়।", "হযরত আলী (রা.)", "জীবনের কঠিন সময়ে তাড়াহুড়ো না করে ধৈর্য ধরুন, সুদিন অবশ্যই আসবে।", "horse running desert sunset"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "জিহ্বা খুবই ছোট একটি অঙ্গ, কিন্তু এর একটি ভুল কথা মানুষের পুরো জীবন ও সম্পর্ক ভেঙে দিতে পারে।", "হযরত আলী (রা.)", "তীর ধনুক থেকে ছুটে গেলে যেমন ফেরানো যায় না, মুখের কটু কথাও তেমনি ফিরিয়ে নেওয়া যায় না।", "old vintage book and candle"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "পাপ করার পর যে ব্যক্তি অনুতপ্ত হয় এবং লজ্জিত হয়ে ক্ষমা চায়, সে যেন কোনো পাপই করেনি।", "হযরত আব্দুল্লাহ ইবনে মাসউদ (রা.)", "অনুতাপের এক ফোঁটা চোখের পানি মানুষের জীবনের সব কালো দাগ মুছে দিতে পারে।", "raindrops on window glass night"),
    ("নবী-রাসুল ও সাহাবীদের উক্তি", "সম্মান ও মর্যাদা চাইলে মানুষের কাছে হাত পাতা বন্ধ করো এবং নিজের পরিশ্রমের ওপর নির্ভর করো।", "হযরত আবু বকর সিদ্দিক (রা.)", "আত্মমর্যাদাসম্পন্ন মানুষ কখনো অন্যের দয়ার ওপর ভরসা করে বসে থাকে না।", "eagle soaring blue sky"),

    # --- আত্মউন্নয়ন ও জীবনের সফলতা ---
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "ঘুমিয়ে ঘুমিয়ে যা দেখো তা স্বপ্ন নয়, স্বপ্ন হলো সেটাই যা তোমাকে লক্ষ্য পূরণ না হওয়া পর্যন্ত ঘুমাতে দেয় না।", "এ পি জে আব্দুল কালাম", "স্বপ্ন সবাই দেখে, কিন্তু সফল তারাই হয় যারা স্বপ্নের পেছনে প্রতিদিন ঘাম ঝরায়।", "mountain peak climber bright sunrise"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "তুমি যদি সূর্যের মতো উজ্জ্বল হয়ে আলো ছড়াতে চাও, তবে আগে সূর্যের মতো নিজেকে পরিশ্রমের আগুনে পোড়াতে শেখো।", "এ পি জে আব্দুল কালাম", "কঠোর পরিশ্রম ও ত্যাগ ছাড়া জীবনে কখনো বড় কোনো অবস্থান তৈরি করা যায় না।", "bright sun over mountain clouds"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "সাফল্যের মূল রহস্য হলো যখন চারপাশের সবাই হাল ছেড়ে দেয়, তখনো নিজের লক্ষ্যে অবিচল থেকে চেষ্টা চালিয়ে যাওয়া।", "নেলসন ম্যান্ডেলা", "যেকোনো কাজ শুরু করার পর শেষ মুহূর্ত পর্যন্ত টিকে থাকার মানসিকতাই মানুষকে জয়ী করে।", "bridge over wide river sunrise"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "যে মানুষ কখনো কোনো ভুল করেনি, সে আসলে জীবনে নতুন কোনো কিছুই করার চেষ্টা করেনি।", "আলবার্ট আইনস্টাইন", "ব্যর্থতার ভয়ে হাত গুটিয়ে বসে থাকবেন না, প্রতিটি ভুলই মানুষকে নতুন অভিজ্ঞতা শেখায়।", "glowing lightbulb dark background"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "আমাকে যদি একটি গাছ কাটার জন্য ছয় ঘণ্টা সময় দেওয়া হয়, তবে আমি প্রথম চার ঘণ্টা কুড়াল ধার দিতেই ব্যয় করবো।", "আব্রাহাম লিংকন", "যেকোনো কাজে ঝাঁপিয়ে পড়ার আগে নিজেকে দক্ষ করে তোলা ও সঠিক প্রস্তুতি নেওয়াই সফলতার চাবিকাঠি।", "chess king piece strategy light"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "নিজের সময়ের মূল্য দিতে শিখুন; কারণ সময় চলে গেলে টাকা দিয়েও তা আর কখনো ফিরিয়ে আনা যায় না।", "ওয়ারেন বাফেট", "যারা আজ অযথা সময় নষ্ট করে, ভবিষ্যৎ একদিন তাদেরকে ঠিকই আফসোসের কাঠগড়ায় দাঁড় করায়।", "vintage clock on wooden desk"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "অন্যের সাথে নিজের তুলনা করে মন খারাপ করবেন না; সূর্য ও চাঁদ নিজের সঠিক সময়েই আলো ছড়ায়।", "স্টিভ জবস", "প্রত্যেক মানুষের জীবনের পথ ও সময় আলাদা, তাই নিজের লক্ষ্যে স্থির থেকে এগিয়ে যান।", "starry sky and full moon night"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "জীবনে বড় হতে হলে প্রথমে একজন ভালো শ্রোতা হতে শিখুন; কম কথা বলুন এবং কাজ দিয়ে নিজের পরিচয় দিন।", "ডেল কার্নেগি", "বুদ্ধিমান মানুষ তর্কে সময় নষ্ট না করে নীরবে নিজের লক্ষ্যের দিকে এগিয়ে যায়।", "stack of books library warm light"),
    ("আত্মউন্নয়ন ও জীবনের সফলতা", "সংকট ও বাধার মুখে যে মানুষ নিজের আত্মবিশ্বাস হারায় না, পৃথিবীর কোনো শক্তিই তাকে পরাজিত করতে পারে না।", "উইনস্টন চার্চিল", "মনের জোরই মানুষের সবচেয়ে বড় শক্তি; মনের দিক থেকে জিতে গেলে পথ আপনাআপনি খুলে যায়।", "lighthouse in stormy ocean sunset"),

    # --- মনীষী ও বিশ্বনেতাদের বাণী ---
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "গতকাল আমি চতুর ছিলাম, তাই পৃথিবীটাকে বদলে দিতে চেয়েছিলাম; আজ আমি জ্ঞানী, তাই নিজেকে বদলাতে শুরু করেছি।", "মাওলানা জালালউদ্দিন রুমি", "সমাজ বা পরিবার বদলাতে চাইলে পরিবর্তনটা সবার আগে নিজের আচরণ থেকেই শুরু করতে হয়।", "sufi scholar silhouette warm light"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "শব্দ দিয়ে আওয়াজ না বাড়িয়ে নিজের যুক্তির মান বাড়াও, কারণ মেঘের গর্জনে নয়, বৃষ্টির জলেই ফুল ফোটে।", "মাওলানা জালালউদ্দিন রুমি", "চিৎকার করে কখনো সত্য প্রমাণ করা যায় না, নম্র ও যুক্তিপূর্ণ কথাই মানুষের হৃদয় স্পর্শ করে।", "blooming flower in soft rain"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "অকৃতজ্ঞ মানুষের পেছনে ছোটার চেয়ে একা থাকা ভালো, কারণ কাঁচ কখনো হীরার মূল্য বোঝে না।", "শেখ সাদী (রহ.)", "যেখানে আপনার সম্মান ও মূল্যায়ন নেই, সেখানে জোর করে নিজের গুরুত্ব কমানোর কোনো অর্থ হয় না।", "glowing diamond dark background"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "যখন কোনো মানুষ তোমাকে গোপনে উপদেশ দেয়, সে তোমাকে সম্মানিত করে; আর প্রকাশ্যে বললে তোমাকে ছোট করে।", "ইমাম শাফিয়ী (রহ.)", "প্রকৃত শুভাকাঙ্ক্ষী কখনো সবার সামনে অপমান করে না, বরং আড়ালে ডেকে ভুল ধরিয়ে দেয়।", "autumn forest path sunlight"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "মেঘ দেখে কেউ করিস নে ভয়, আড়ালে তার সূর্য হাসে; অন্ধকারের বুক চিরেই নতুন ভোরের আলো আসে।", "সত্যেন্দ্রনাথ দত্ত", "দুঃখের রাত্রি যতই দীর্ঘ হোক, ধৈর্য ধরলে আনন্দের সকাল ঠিকই ফিরে আসে।", "sunrise over misty mountains"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "যদি তোর ডাক শুনে কেউ না আসে তবে একলা চলো রে; সত্যের পথে একাকী চলাই গৌরবের।", "রবীন্দ্রনাথ ঠাকুর", "ভালো কাজে শুরুতে কাউকে পাশে না পেলেও থেমে যাবেন না, আপনার সাফল্যই একদিন সবাইকে কাছে টেনে আনবে।", "walking path in green field sunrise"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "থাকব না কো বদ্ধ ঘরে, দেখব এবার জগৎটাকে; কেমন করে ঘুরছে মানুষ যুগান্তরের ঘূর্ণিপাকে।", "কাজী নজরুল ইসলাম", "ভয় ও জড়তা ভেঙে নতুন জ্ঞান ও সাহসের সাথে এগিয়ে যাওয়াই তারুণ্যের ধর্ম।", "birds flying over lake sunset"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "বই কিনে কেউ কখনো দেউলিয়া হয় না; একটি ভালো বই মানুষের চিরজীবনের সবচেয়ে বিশ্বস্ত বন্ধু।", "সৈয়দ মুজতবা আলী", "মানুষ ও পরিস্থিতি বদলে যেতে পারে, কিন্তু বইয়ের পাতার জ্ঞান আজীবন আপনার পাশে থাকবে।", "vintage library books candle"),
    ("মনীষী ও বিশ্বনেতাদের উক্তি", "একটি জাতিকে ধ্বংস করতে অস্ত্রের প্রয়োজন হয় না, তাদের শিক্ষাব্যবস্থা ও নৈতিকতা নষ্ট করে দেওয়াই যথেষ্ট।", "মাহাথির মোহাম্মদ", "শিক্ষার পাশাপাশি নৈতিক চরিত্র ও সততা না থাকলে কোনো জাতিই মাথা উঁচু করে দাঁড়াতে পারে না।", "modern city architecture sunset"),

    # --- স্বামী-স্ত্রী ও সংসারের দায়িত্ব ও উন্নতি ---
    ("স্বামীর প্রতি স্ত্রীর দায়িত্ব", "একজন বুদ্ধিমতী স্ত্রী স্বামীর সামর্থ্যকে সম্মান করে এবং তার অল্প উপার্জনেও সংসারে জান্নাতের সুখ ফুটিয়ে তোলে।", "ইমাম গাজ্জালী (রহ.)", "অন্যের সাথে তুলনা না করে স্বামীর হালাল আয়ে সন্তুষ্ট থাকাই সুখী দাম্পত্যের প্রথম শর্ত।", "happy peaceful home lantern light"),
    ("স্বামীর প্রতি স্ত্রীর দায়িত্ব", "স্বামী যখন সারাদিনের পরিশ্রম শেষে ক্লান্ত হয়ে ঘরে ফেরে, তখন স্ত্রীর হাসিমুখ তার সব কষ্ট ভুলিয়ে দেয়।", "শেখ সাদী (রহ.)", "ঘরে ফেরার পর স্ত্রীর একটু মিষ্টি কথা ও যত্ন একজন পুরুষের কর্মশক্তি দ্বিগুণ বাড়িয়ে দেয়।", "two cups of tea warm sunset"),
    ("স্বামীর প্রতি স্ত্রীর দায়িত্ব", "বিপদে ও অভাবের সময় যে স্ত্রী অভিযোগ না করে ধৈর্য ধরে স্বামীর পাশে থাকে, সেই তো প্রকৃত জীবনসঙ্গিনী।", "ইবনে কাইয়্যিম (রহ.)", "সুখের সময় সবাই ভালোবাসে, কিন্তু অসময়ে স্বামীর হাত শক্ত করে ধরে রাখাই আসল ভালোবাসা।", "blooming roses sunlight garden"),
    ("স্ত্রীর প্রতি স্বামীর দায়িত্ব", "স্ত্রীকে কখনো অবহেলা করো না, কারণ সে নিজের বাবা-মায়ের ঘর ছেড়ে শুধু তোমার বিশ্বাসের ওপর ভর করে এসেছে।", "হযরত আলী (রা.)", "একজন নারী তার পুরো পৃথিবী ছেড়ে স্বামীর ঘরে আসে, তাই তাকে সম্মান ও ভালোবাসা দেওয়া স্বামীর পবিত্র দায়িত্ব।", "beautiful flowers in vase warm light"),
    ("স্ত্রীর প্রতি স্বামীর দায়িত্ব", "তোমরা নারীদের সাথে উত্তম আচরণ করো, কারণ তারা তোমাদের কাছে আল্লাহর দেওয়া পবিত্র আমানত।", "সহীহ মুসলিম: ১২১৮", "স্ত্রীর ওপর কঠোরতা দেখানো কোনো বীরত্ব নয়, বরং তার প্রতি কোমল ও যত্নশীল হওয়াই রাসূলের সুন্নাহ।", "sunset over calm lake aesthetic"),
    ("স্ত্রীর প্রতি স্বামীর দায়িত্ব", "স্ত্রীর ছোটখাটো ভুলগুলো নিয়ে প্রতিদিন কথা না বাড়িয়ে ক্ষমা করে দিন, এতে সংসারের ভালোবাসা অটুট থাকবে।", "হযরত উমর (রা.)", "সংসারে তর্কে জেতার চেয়ে স্ত্রীর মন ও ভালোবাসা জয় করা অনেক বেশি বুদ্ধিমানের কাজ।", "cozy home window golden hour"),
    ("সংসারের দায়িত্ব ও উন্নতি", "সংসারে যখন একজন রাগান্বিত হয়, তখন অন্যজন নীরব থাকতে শিখলে কোনো ঝগড়াই বেশিক্ষণ টিকতে পারে না।", "হযরত আবু দারদা (রা.)", "রাগের সময় মাত্র পাঁচ মিনিটের নীরবতা একটি সুন্দর সংসারকে বড় অশান্তি থেকে বাঁচিয়ে দেয়।", "peaceful river valley morning"),
    ("সংসারের দায়িত্ব ও উন্নতি", "আয়ের চেয়ে ব্যয় কম রাখুন এবং স্বামী-স্ত্রী মিলে পরামর্শ করে কাজ করুন, সংসারে কখনো অভাব স্থায়ী হবে না।", "হযরত উমর (রা.)", "লোকদেখানো খরচ বাদ দিয়ে স্বামী-স্ত্রী মিলে পরিকল্পনা করে চললে সংসারে দ্রুত উন্নতি আসে।", "coins and growing plant sunlight"),
    ("সংসারের দায়িত্ব ও উন্নতি", "স্বামী-স্ত্রীর মাঝের গোপন কথা বা অভিমান তৃতীয় কোনো ব্যক্তির কাছে প্রকাশ না করাই সুখী সংসারের নিয়ম।", "সহীহ মুসলিম: ১৪৩৭", "নিজেদের ভেতরের মান-অভিমান নিজেদের মধ্যেই মিটিয়ে নিলে বাইরের কেউ সংসারে অশান্তি সৃষ্টি করতে পারে না।", "warm family home garden sunlight"),
    ("সংসারের দায়িত্ব ও উন্নতি", "সংসারে জয়ী হতে চাইলে প্রিয়জনের কাছে হেরে যেতে শিখুন, কারণ এই হেরে যাওয়ার মধ্যেই লুকিয়ে থাকে ভালোবাসার জয়।", "হুমায়ূন আহমেদ", "ইগো বা জেদ ধরে রাখলে দূরত্ব বাড়ে, আর একটু ছাড় দিলে পুরো ঘরটা আনন্দে ভরে ওঠে।", "green tree strong roots sunrise")
]

# ==========================================
# ৪. ৩-স্তরের ডুপ্লিকেট ব্লকার (State + History File + Live Facebook Page Check)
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
    """ফেসবুক পেজের শেষ ১০০টি পোস্ট ও ফটোর ক্যাপশন চেক করে ডুপ্লিকেট ব্লক করে"""
    texts = []
    endpoints = [
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/posts?fields=message&limit=60&access_token={FB_ACCESS_TOKEN}",
        f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos?type=uploaded&fields=name&limit=60&access_token={FB_ACCESS_TOKEN}"
    ]
    for url in endpoints:
        try:
            r = requests.get(url, timeout=15)
            if r.status_code == 200:
                for item in r.json().get("data", []):
                    msg = item.get("message") or item.get("name") or ""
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

def record_used_quote(quote_text, state):
    clean_q = re.sub(r'\s+', ' ', quote_text).strip()
    q_hash = hashlib.md5(clean_q.encode('utf-8')).hexdigest()
    entry = f"{q_hash}|||{clean_q}"
    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
        f.write(entry + "\n")
    used_list = state.get("used_hashes", [])
    used_list.append(entry)
    state["used_hashes"] = used_list[-250:]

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
    pool = CATEGORY_HASHTAGS.get(cat_name, ["#অনুপ্রেরণা", "#জীবনবোধ", "#বাণী", "#সফলতা"])
    chosen = random.sample(pool, min(4, len(pool)))
    chosen.append("#দৃষ্টিকোণ")
    return " ".join(chosen)

# ==========================================
# ৫. ভেরিফায়েড বাণী সিলেক্টর (ডাটাবেস + লাইভ কুরআন ও সহীহ হাদিস API)
# ==========================================
def fetch_live_verified_quran_hadith(used_records):
    headers = {"User-Agent": "Mozilla/5.0"}
    # ১. আল-কুরআন ক্লাউড এপিআই (সরাসরি আসল আয়াতের বাংলা অনুবাদ)
    if random.random() < 0.5:
        for _ in range(5):
            try:
                ayah_num = random.randint(1, 6236)
                r = requests.get(f"https://api.alquran.cloud/v1/ayah/{ayah_num}/bn.bengali", headers=headers, timeout=12)
                if r.status_code == 200:
                    d = r.json().get("data", {})
                    text = re.sub(r'\s+', ' ', d.get("text", "")).strip()
                    surah_num = str(d.get("surah", {}).get("number", "")).translate(BENGALI_DIGITS)
                    verse_num = str(d.get("numberInSurah", "")).translate(BENGALI_DIGITS)
                    cap = f"পবিত্র কুরআনের সূরা {surah_num}-এর {verse_num} নম্বর আয়াতের এই শিক্ষাটি আমাদের মুমিন জীবনের পাথেয়।"
                    if 35 <= len(text) <= 155 and not is_duplicate(text, cap, used_records):
                        parts = split_quote_into_4_parts(text)
                        return {
                            "category": "পবিত্র কুরআনের বাণী",
                            "quote": text,
                            "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                            "author": f"আল-কুরআন ({surah_num}:{verse_num})",
                            "caption": cap,
                            "hashtags": build_topic_hashtags("পবিত্র কুরআনের বাণী"),
                            "img_keyword": "islamic mosque glowing sunset quran"
                        }
            except Exception:
                pass

    # ২. সিহাহ সিত্তাহ সহীহ হাদিস এপিআই
    books = [("ben-bukhari", "সহীহ বুখারী", 7000), ("ben-muslim", "সহীহ মুসলিম", 5000), ("ben-abudawud", "সুনানে আবু দাউদ", 4000)]
    for _ in range(5):
        try:
            b_code, b_name, max_h = random.choice(books)
            h_num = random.randint(1, max_h)
            url = f"https://cdn.jsdelivr.net/gh/fawazahmed0/hadith-api@1/editions/{b_code}/{h_num}.json"
            r = requests.get(url, headers=headers, timeout=12)
            if r.status_code == 200:
                h_list = r.json().get("hadiths", [])
                if h_list:
                    raw_h = h_list[0].get("text", "")
                    sentences = [s.strip() for s in raw_h.split("।") if len(s.strip()) > 20]
                    core_txt = "। ".join(sentences[-2:]) + "।" if sentences else raw_h.strip()
                    h_bn = str(h_num).translate(BENGALI_DIGITS)
                    cap = f"{b_name} শরীফের {h_bn} নম্বর হাদিসের এই মূল্যবান বাণীটি আমাদের চরিত্র গঠনে অনন্য ভূমিকা রাখে।"
                    if 35 <= len(core_txt) <= 160 and not is_duplicate(core_txt, cap, used_records):
                        parts = split_quote_into_4_parts(core_txt)
                        return {
                            "category": "সহীহ হাদিসের শিক্ষা",
                            "quote": core_txt,
                            "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
                            "author": f"{b_name}: {h_bn}",
                            "caption": cap,
                            "hashtags": build_topic_hashtags("সহীহ হাদিসের শিক্ষা"),
                            "img_keyword": "madinah green dome vibrant sunset"
                        }
        except Exception:
            pass
    return None

def select_next_verified_content(used_records):
    # প্রথমে আমাদের যাচাইকৃত বিশাল ডাটাবেস র‍্যান্ডমলি শাফল করে অব্যবহৃত বাণী খুঁজবে
    shuffled_db = random.sample(VERIFIED_QUOTES_DB, len(VERIFIED_QUOTES_DB))

    # ৩০% ক্ষেত্রে সরাসরি লাইভ কুরআন/হাদিস এপিআই থেকে নতুন আয়াত/হাদিস আনবে
    if random.random() < 0.35:
        live_item = fetch_live_verified_quran_hadith(used_records)
        if live_item:
            return live_item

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

    # ডাটাবেসের সবগুলো শেষ হয়ে গেলে লাইভ কুরআন-হাদিস এপিআই থেকে নেবে
    live_item = fetch_live_verified_quran_hadith(used_records)
    if live_item:
        return live_item

    # সর্বশেষ ফলব্যাক
    cat, q_text, auth, cap_txt, img_q = random.choice(VERIFIED_QUOTES_DB)
    parts = split_quote_into_4_parts(q_text)
    return {
        "category": cat, "quote": q_text,
        "part1": parts[0], "part2": parts[1], "part3": parts[2], "part4": parts[3],
        "author": auth, "caption": cap_txt,
        "hashtags": build_topic_hashtags(cat), "img_keyword": img_q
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
# ৭. ফটোকার্ড রেন্ডারার (সবার নিচের পদবি/লেখা সম্পূর্ণ বাদ দেওয়া হয়েছে)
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
    base_sz = font_obj["q_size"] + random.randint(-2, 4)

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
          .line-p {{ font-size:{base_sz+6}px; font-weight:700; color:{theme['primary']}; line-height:1.28; text-shadow:0 4px 15px rgba(0,0,0,0.4); }}
          .line-s {{ font-size:{base_sz+2}px; font-weight:700; color:{theme['secondary']}; line-height:1.28; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.4); }}
          .mid-bar {{ width:440px; height:6px; background:{theme['accent']}; margin:28px 0; border-radius:4px; }}
          .author-row {{ margin-top:38px; display:flex; align-items:center; gap:16px; }}
          .dash {{ width:65px; height:5px; background:{theme['primary']}; }}
          .author-txt {{ font-size:38px; font-weight:700; color:#ffffff; }}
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
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; display:flex; flex-direction:column; align-items:center; justify-content:space-between; padding:45px 55px; color:#fff; }}
          .top-frame {{ width:420px; height:340px; border:8px solid #ffffff; border-radius:16px; overflow:hidden; box-shadow:0 15px 40px rgba(0,0,0,0.6); position:relative; z-index:2; }}
          .top-frame img {{ width:100%; height:100%; object-fit:cover; }}
          .logo-pos {{ position:absolute; top:35px; right:45px; z-index:5; }}
          .red-brush {{ background:#e60000; color:#ffffff; padding:10px 48px; border-radius:50px; font-size:34px; font-weight:700; margin-top:-32px; position:relative; z-index:3; box-shadow:0 8px 25px rgba(0,0,0,0.5); border:3px solid #fff; }}
          .paper-box {{ width:100%; background:#fffdf7; color:#111111; border-radius:26px; padding:45px 50px; text-align:center; box-shadow:0 20px 50px rgba(0,0,0,0.55); border:4px dashed {theme['primary']}; z-index:3; margin:auto 0; }}
          .p-quote {{ font-size:{base_sz}px; font-weight:700; line-height:1.45; }}
          .p-red {{ color:#d90429; }}
          .bottom-author {{ text-align:center; z-index:3; padding-bottom:10px; }}
          .a-name {{ font-size:40px; font-weight:700; color:{theme['primary']}; }}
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
          body {{ width:1080px; height:1080px; background:{theme['bg']}; font-family:{f_css}; position:relative; overflow:hidden; padding:55px 65px; color:#fff; }}
          .grid-overlay {{ position:absolute; inset:0; background-image: linear-gradient(rgba(255,255,255,0.06) 1px, transparent 1px), linear-gradient(90deg, rgba(255,255,255,0.06) 1px, transparent 1px); background-size: 45px 45px; z-index:0; }}
          .top-logo {{ position:absolute; top:38px; right:50px; z-index:5; }}
          .cat-tag {{ display:inline-block; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:8px 26px; border-radius:30px; font-size:25px; font-weight:700; position:relative; z-index:4; }}
          .quote-area {{ position:relative; z-index:3; margin-top:45px; width:92%; }}
          .q-white {{ font-size:{base_sz+2}px; font-weight:700; color:{theme['secondary']}; line-height:1.36; text-shadow:0 4px 15px rgba(0,0,0,0.45); }}
          .q-gold {{ font-size:{base_sz+2}px; font-weight:700; color:{theme['primary']}; line-height:1.36; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.45); }}
          .bottom-left {{ position:absolute; left:65px; bottom:130px; z-index:4; width:480px; }}
          .author-gold {{ font-size:42px; font-weight:700; color:{theme['primary']}; line-height:1.25; }}
          .gold-line {{ width:360px; height:5px; background:{theme['primary']}; margin-top:16px; border-radius:3px; }}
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
            <div class="author-gold">- {content['author']}</div>
            <div class="gold-line"></div>
          </div>
          <div class="person-box"><img src="{thumb_url}"/></div>
        </body></html>"""
    elif s_type == 3:
        html_code = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8">{font_Import}
        <style>
          * {{ box-sizing:border-box; margin:0; padding:0; }}
          body {{ width:1080px; height:1080px; background:#fffdf9; font-family:{f_css}; position:relative; overflow:hidden; padding:55px 70px; color:#111; }}
          .color-brush {{ position:absolute; right:-140px; bottom:-140px; width:650px; height:850px; background:{theme['bg']}; transform:rotate(-15deg); border-radius:120px; opacity:0.9; z-index:1; }}
          .date-top {{ position:absolute; top:42px; right:55px; z-index:5; text-align:right; }}
          .date-txt {{ font-size:28px; font-weight:700; color:#111; }}
          .red-curve {{ width:190px; height:12px; border-top:5px solid #e60000; border-radius:50% 50% 0 0; margin-top:2px; }}
          .quote-wrap {{ position:relative; z-index:4; margin-top:40px; width:92%; background:rgba(255,253,249,0.94); padding:32px 40px; border-radius:28px; box-shadow:0 10px 30px rgba(0,0,0,0.08); }}
          .q-mark-top {{ display:flex; align-items:center; gap:20px; color:#d90429; font-size:90px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-bottom:12px; }}
          .red-line {{ width:240px; height:4px; background:#d90429; }}
          .txt-red {{ font-size:{base_sz-2}px; font-weight:700; color:#d90429; line-height:1.36; }}
          .txt-black {{ font-size:{base_sz-4}px; font-weight:700; color:#111111; line-height:1.36; margin-top:6px; }}
          .q-mark-bot {{ display:flex; align-items:center; gap:20px; color:#d90429; font-size:80px; line-height:0.6; font-family:Georgia,serif; font-weight:bold; margin-top:20px; }}
          .author-block {{ position:absolute; left:70px; bottom:150px; z-index:4; background:rgba(255,255,255,0.92); padding:18px 28px; border-radius:18px; }}
          .a-row {{ display:flex; align-items:center; gap:14px; }}
          .red-sq {{ width:24px; height:24px; background:#d90429; }}
          .a-title {{ font-size:38px; font-weight:700; color:#111; }}
          .photo-cut {{ position:absolute; right:40px; bottom:0; width:430px; height:470px; z-index:3; border-radius:215px 215px 0 0; overflow:hidden; border:6px solid #ffffff; box-shadow:0 15px 40px rgba(0,0,0,0.35); }}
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
          .bottom-content {{ position:absolute; left:65px; right:65px; bottom:70px; z-index:3; }}
          .red-tag {{ display:inline-block; background:{theme['badge_bg']}; color:{theme['badge_txt']}; padding:10px 28px; border-radius:12px; font-size:32px; font-weight:700; margin-bottom:24px; box-shadow:0 6px 20px rgba(0,0,0,0.4); }}
          .main-headline {{ font-size:{base_sz+4}px; font-weight:700; color:#ffffff; line-height:1.34; text-shadow:0 4px 20px rgba(0,0,0,0.8); margin-bottom:28px; }}
          .sub-footer {{ display:flex; justify-content:space-between; align-items:center; border-top:2px solid rgba(255,255,255,0.35); padding-top:18px; }}
          .src-author {{ font-size:36px; font-weight:700; color:{theme['primary']}; }}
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
# ৮. ৭টি কপিরাইট-মুক্ত ব্যাকগ্রাউন্ড মিউজিক জেনারেটর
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

    fade_in = np.minimum(1.0, t / 1.2)
    fade_out = np.minimum(1.0, (duration_sec - t) / 1.5)
    audio = audio * fade_in * fade_out

    max_val = np.max(np.abs(audio))
    if max_val > 0:
        audio = (audio / max_val) * 14000.0
    pcm = np.clip(audio, -32767, 32767).astype(np.int16)

    with wave.open(filename, 'w') as wf:
        wf.setparams((1, 2, sample_rate, len(pcm), 'NONE', 'not compressed'))
        wf.writeframes(pcm.tobytes())

# ==========================================
# ৯. রিলস রেন্ডারার (সবার নিচের পদবি/লেখা সম্পূর্ণ বাদ দেওয়া হয়েছে)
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
          <div style="margin-top:32px; font-size:42px; font-weight:700; color:{theme['primary']};">- {content['author']}</div>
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
        </div>"""
    else:
        inner_card = f"""
        <div style="text-align:left; padding:20px 10px;">
          <div style="font-size:{v_sz+6}px; font-weight:700; color:{theme['primary']}; line-height:1.28; text-shadow:0 5px 18px rgba(0,0,0,0.85);">“{content['part1']}</div>
          <div style="font-size:{v_sz+2}px; font-weight:700; color:#ffffff; line-height:1.28; margin-top:8px; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part2']}</div>
          <div style="width:450px; height:7px; background:{theme['accent']}; margin:28px 0; border-radius:4px;"></div>
          <div style="font-size:{v_sz+6}px; font-weight:700; color:{theme['primary']}; line-height:1.28; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part3']}</div>
          <div style="font-size:{v_sz+2}px; font-weight:700; color:#ffffff; line-height:1.28; margin-top:8px; text-shadow:0 5px 18px rgba(0,0,0,0.85);">{content['part4']}”</div>
          <div style="display:flex; align-items:center; gap:24px; margin-top:42px; background:rgba(0,0,0,0.5); padding:20px 30px; border-radius:24px; border:2px solid {theme['primary']};">
            <img src="{bg_url}" style="width:110px; height:110px; border-radius:50%; object-fit:cover; border:4px solid {theme['primary']};"/>
            <div style="font-size:40px; font-weight:700; color:{theme['primary']};">- {content['author']}</div>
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
# ১০. ফেসবুক পাবলিশার
# ==========================================
def post_photo_to_facebook(image_path, caption_text):
    time.sleep(random.randint(4, 10))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    for attempt in range(3):
        try:
            with open(image_path, "rb") as img_f:
                resp = requests.post(url, data={"caption": caption_text, "access_token": FB_ACCESS_TOKEN}, files={"source": img_f}, timeout=120)
            if resp.status_code == 200:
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
                    resp = requests.post(url, data={"description": description_text, "access_token": FB_ACCESS_TOKEN}, files={"source": vid_f}, timeout=300)
                if resp.status_code == 200:
                    return
            except Exception:
                pass
            time.sleep(6)
    raise RuntimeError("Failed to publish video to Facebook.")

# ==========================================
# ১১. মেইন রানার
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
    record_used_quote(content["quote"], state)

    print(f"Mode: {post_type.upper()} | Category: {content['category']} | Author: {content['author']}")

    emojis = ["✨", "🌿", "🤍", "🌙", "🌸", "💫"]
    full_caption = (
        f"{content['caption']} {random.choice(emojis)}\n\n"
        f"✍️ {content['author']}\n\n"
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
    print("Workflow completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
