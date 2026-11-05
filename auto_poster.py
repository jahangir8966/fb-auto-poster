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

# পবিত্র কুরআনের ১১৪টি সূরার সঠিক বাংলা নাম
SURAH_NAMES_BN = {
    1: "ফাতিহা", 2: "বাকারা", 3: "আলে-ইমরান", 4: "নিসা", 5: "মায়িদাহ", 6: "আনআম", 7: "আরাফ", 8: "আনফাল",
    9: "তওবা", 10: "ইউনুস", 11: "হুদ", 12: "ইউসুফ", 13: "রাদ", 14: "ইবরাহীম", 15: "হিজর", 16: "নাহল",
    17: "বনী-ইসরাঈল", 18: "কাহফ", 19: "মারইয়াম", 20: "ত্বোয়া-হা", 21: "আম্বিয়া", 22: "হজ্জ", 23: "মুমিনুন",
    24: "নূর", 25: "ফুরকান", 26: "শুআরা", 27: "নামল", 28: "কাসাস", 29: "আনকাবুত", 30: "রূম", 31: "লুকমান",
    32: "সাজদাহ", 33: "আহযাব", 34: "সাবা", 35: "ফাতির", 36: "ইয়াসীন", 37: "সাফফাত", 38: "সোয়াদ", 39: "যুমার",
    40: "মুমিন", 41: "হা-মীম সাজদাহ", 42: "শূরা", 43: "যুখরুফ", 44: "দুখান", 45: "জাসিয়াহ", 46: "আহকাফ",
    47: "মুহাম্মদ", 48: "ফাতহ", 49: "হুজুরাত", 50: "ক্বাফ", 51: "যারিয়াত", 52: "তূর", 53: "নাজম", 54: "কামার",
    55: "আর-রহমান", 56: "ওয়াকিয়াহ", 57: "হাদীদ", 58: "মুজাদালাহ", 59: "হাশর", 60: "মুমতাহিনাহ", 61: "সফ",
    62: "জুমুআহ", 63: "মুনাফিকুন", 64: "তাগাবুন", 65: "তালাক", 66: "তাহরীম", 67: "মুলক", 68: "কলম",
    69: "হাক্কাহ", 70: "মাআরিজ", 71: "নূহ", 72: "জ্বিন", 73: "মুযযাম্মিল", 74: "মুদ্দাসসির", 75: "কিয়ামাহ",
    76: "দাহর", 77: "মুরসালাত", 78: "নাবা", 79: "নাযিয়াত", 80: "আবাসা", 81: "তাকভীর", 82: "ইনফিতার",
    83: "মুতাফফিফীন", 84: "ইনশিকাক", 85: "বুরুজ", 86: "তারিক", 87: "আলা", 88: "গাশিয়াহ", 89: "ফজর",
    90: "বালাদ", 91: "শামস", 92: "লাইল", 93: "দ্বোহা", 94: "ইনশিরাহ", 95: "ত্বীন", 96: "আলাক", 97: "কদর",
    98: "বাইয়্যিনাহ", 99: "যিলযাল", 100: "আদিয়াত", 101: "কারিআহ", 102: "তাকাসুর", 103: "আসর", 104: "হুমাযাহ",
    105: "ফীল", 106: "কুরাইশ", 107: "মাউন", 108: "কাওসার", 109: "কাফিরুন", 110: "নাসর", 111: "লাহাব",
    112: "ইখলাস", 113: "ফালাক", 114: "নাস"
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
        "primary": "#00f5d4", "secondary": "#ffffff", "accent": "#ffbe0b", "badge_bg
