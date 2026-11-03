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
# ২. ক্যাটাগরি ও বিশাল ইউনিক টপিক ব্যাংক
# ==========================================
CATEGORIES = [
    {
        "name": "পবিত্র কুরআনের বাণী",
        "prompt_hint": "পবিত্র কুরআনের যেকোনো একটি কম প্রচলিত কিন্তু অত্যন্ত হৃদয়ছোঁয়া আয়াতের সরল বাংলা অনুবাদ",
        "sub_topics": ["রিজিক ও তাওয়াক্কুল", "ক্ষমা ও দয়া", "কষ্টের পর স্বস্তি", "সৎকর্মের ফল", "পিতামাতার সেবা", "ন্যায়বিচার", "কৃতজ্ঞতা", "অহংকার বর্জন", "মানসিক প্রশান্তি"],
        "img_keywords": ["islamic mosque sunset dramatic", "open quran glowing lantern", "peaceful desert night stars", "islamic architecture golden light"]
    },
    {
        "name": "সহীহ হাদিসের শিক্ষা",
        "prompt_hint": "রাসূলুল্লাহ (সা.)-এর একটি সহীহ হাদিসের সরল বাংলা মূলভাব (পরিবার বা চরিত্র ছাড়া অন্য বিষয়ে)",
        "sub_topics": ["আল্লাহর ওপর ভরসা", "সৎ কাজের আদেশ", "মিথ্যা বর্জন", "নরম কথা বলা", "প্রতিবেশীর হক", "অন্যকে সাহায্য করা", "হালাল উপার্জন", "অহংকার ত্যাগ"],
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
        "prompt_hint": "সক্রেটিস, অ্যারিস্টটল, আইনস্টাইন, আব্রাহাম লিংকন, এ পি জে আব্দুল কালাম, নেলসন ম্যান্ডেলা, কাজী নজরুল ইসলাম বা রবীন্দ্রনাথ ঠাকুরের বিখ্যাত বাংলা উক্তি",
        "sub_topics": ["স্বপ্ন ও সাফল্য", "পরিশ্রম ও দক্ষতা", "শিক্ষা ও মনুষ্যত্ব", "ব্যর্থতা থেকে ঘুরে দাঁড়ানো", "সততা", "টাকার সঠিক ব্যবহার", "জীবন দর্শন"],
        "img_keywords": ["wise thinker portrait dramatic lighting", "mountain peak climber sunrise", "vintage compass on map", "lone tree in green field"]
    },
    {
        "name": "পারিবারিক ও সম্পর্কের বন্ধন",
        "prompt_hint": "স্বামী-স্ত্রীর মধুর সম্পর্ক, বাবা-মায়ের ত্যাগ অথবা পরিবারের বন্ধন নিয়ে হৃদয়স্পর্শী বাংলা বাণী",
        "sub_topics": ["স্ত্রীর প্রতি সম্মান", "স্বামীর নীরব পরিশ্রম", "মায়ের দোয়া", "বাবার ছায়া", "সংসারের সুখ", "ক্ষমা ও সমঝোতা"],
        "img_keywords": ["two cups of coffee warm light", "cozy home window sunset", "flowers in glass vase sunlight", "walking path in blooming garden"]
    }
]

FALLBACK_QUOTES = [
    {
        "cat": "বিশ্ববিখ্যাত মনীষীদের উক্তি",
        "part1": "অতীতকে বদলানো যায় না,", "part2": "কিন্তু ভবিষ্যৎ এখনো", "part3": "তোমার নিজের হাতে", "part4": "সম্পূর্ণ নিরাপদ।",
        "quote": "অতীতকে বদলানো যায় না, কিন্তু ভবিষ্যৎ এখনো তোমার নিজের হাতে সম্পূর্ণ নিরাপদ।",
        "author": "নেলসন ম্যান্ডেলা", "role": "বিশ্বখ্যাত নেতা ও শান্তিতে নোবেলজয়ী",
        "box1_top": "গতদিনের ভুল নিয়ে", "box1_bold": "বেশি ভাববে না",
        "box2_top": "আজকে নতুন করে", "box2_bold": "জীবন শুরু করো",
        "voice_extra": "পেছনের কথা ভেবে সময় নষ্ট না করে আজকেই নিজের লক্ষ্য ঠিক করুন।",
        "caption": "প্রতিটি নতুন সকাল আমাদের সামনে নতুন সম্ভাবনার দুয়ার খুলে দেয়। 🌅",
        "img_q": "sunrise over mountain peak dramatic light"
    },
    {
        "cat": "ইসলামিক মনীষীদের বাণী",
        "part1": "যে মানুষটি বিপদেও", "part2": "ধৈর্যহারা হয় না,", "part3": "আল্লাহ তাআলা তাকে", "part4": "সবচেয়ে বড় শক্তি দেন।",
        "quote": "যে মানুষটি বিপদেও ধৈর্যহারা হয় না, আল্লাহ তাআলা তাকে সবচেয়ে বড় শক্তি দেন।",
        "author": "ইমাম গাজ্জালী (রহ.)", "role": "প্রখ্যাত ইসলামিক চিন্তাবিদ",
        "box1_top": "কঠিন সময় মানুষের", "box1_bold": "চরিত্র গড়ে তোলে",
        "box2_top": "ধৈর্যের ফল সবসময়", "box2_bold": "অত্যন্ত মধুর হয়",
        "voice_extra": "বিপদের সময় যারা মাথা ঠান্ডা রাখে, সাফল্য তাদের জন্যই অপেক্ষা করে।",
        "caption": "ধৈর্য হলো ঈমানের অর্ধেক। কঠিন সময়ে কখনো ভেঙে পড়বেন না। 🌿",
        "img_q": "peaceful forest sunlight old books"
    },
    {
        "cat": "পবিত্র কুরআনের বাণী",
        "part1": "তোমরা আমাকে স্মরণ করো,", "part2": "আমিও তোমাদের", "part3": "স্মরণ করবো এবং", "part4": "কৃতজ্ঞতা প্রকাশ করো।",
        "quote": "তোমরা আমাকে স্মরণ করো, আমিও তোমাদের স্মরণ করবো এবং আমার কৃতজ্ঞতা প্রকাশ করো।",
        "author": "সূরা বাকারা: ১৫২", "role": "পবিত্র আল কুরআন",
        "box1_top": "আল্লাহর জিকিরে অন্তরে", "box1_bold": "প্রশান্তি নামে",
        "box2_top": "কৃতজ্ঞ বান্দাদের জন্য রয়েছে", "box2_bold": "অফুরন্ত নেয়ামত",
        "voice_extra": "সব অবস্থাতেই রবের শুকরিয়া আদায় করুন, তিনিই বান্দার সবচেয়ে বড় আশ্রয়স্থল।",
        "caption": "আল্লাহর ওপর ভরসা রাখুন, তিনি কখনোই তার বান্দাকে নিরাশ করেন না। ✨",
        "img_q": "open quran glowing light mosque"
    },
    {
        "cat": "নবী-রাসুল ও সাহাবীদের উক্তি",
        "part1": "অহংকার এমন এক রোগ,", "part2": "যা মানুষের সব ভালো", "part3": "কর্মকে নিমেষেই", "part4": "ধ্বংস করে দেয়।",
        "quote": "অহংকার এমন এক রোগ, যা মানুষের সব ভালো কর্মকে নিমেষেই ধ্বংস করে দেয়।",
        "author": "হযরত উমর (রা.)", "role": "ইসলামের দ্বিতীয় খলিফা",
        "box1_top": "বিনীত মানুষ সবার", "box1_bold": "শ্রদ্ধা অর্জন করে",
        "box2_top": "অহংকারী ব্যক্তি இறுதியில்", "box2_bold": "একা হয়ে পড়ে",
        "voice_extra": "মাটির মানুষ হয়ে থাকতে শিখুন, অহংকার মানুষের পতনের মূল কারণ।",
        "caption": "নম্রতা ও ভদ্রতা মানুষের ব্যক্তিত্বকে শতগুণ বাড়িয়ে দেয়। 🤍",
        "img_q": "ancient desert caravan sunset"
    }
]

# ==========================================
# ৩. হিস্টোরি ও ডুপ্লিকেট চেকার (কঠোর লজিক)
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
        if len(parts) > 1 and SequenceMatcher(None, clean_q, parts[1]).ratio() > 0.45: # মিলের হার কঠোর করা হয়েছে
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
    p1 = " ".join(words[0:step])
    p2 = " ".join(words[step:step*2])
    p3 = " ".join(words[step*2:step*3])
    p4 = " ".join(words[step*3:])
    return [p1, p2, p3, p4]

# ==========================================
# ৪. শতভাগ বাংলা এআই কন্টেন্ট জেনারেটর
# ==========================================
def generate_unique_content(category_obj, history_lines):
    recent_quotes = [line.split("|||")[1][:40] for line in history_lines[-30:] if "|||" in line]
    avoid_str = " | ".join(recent_quotes) if recent_quotes else "ধৈর্য ধরো"

    for attempt in range(8):
        sub_topic = random.choice(category_obj["sub_topics"])
        seed = random.randint(100000, 999999)

        prompt = f"""তুমি 'দৃষ্টিকোণ' পেজের প্রধান লেখক।
ক্যাটাগরি: {category_obj['name']} ({category_obj['prompt_hint']})
বিষয়: {sub_topic} (Seed: {seed})

নিয়মাবলি:
১. সম্পূর্ণ নতুন ও ভিন্ন একটি বাণী বা উক্তি তৈরি করো।
২. সাবধান: এই উক্তিগুলোর সাথে যেন মিল না থাকে: "{avoid_str}"
৩. বাংলায় ১২ থেকে ২৪ শব্দের মধ্যে সংক্ষিপ্ত ও আকর্ষণীয় হতে হবে।

শুধুমাত্র নিচের JSON ফরম্যাটে উত্তর দাও:
{{
  "quote": "মূল বাংলা উক্তি বা বাণী (১২ থেকে ২৪ শব্দের মধ্যে)",
  "author": "বক্তার নাম বা সূত্র (বাংলায়)",
  "role": "বক্তার সংক্ষিপ্ত পরিচয় বা পদবি (বাংলায়)",
  "box1_top": "১ম বক্সের ছোট লাইন (৩ শব্দ)",
  "box1_bold": "১ম বক্সের বোল্ড শব্দ (২ শব্দ)",
  "box2_top": "২য় বক্সের ছোট লাইন (৩ শব্দ)",
  "box2_bold": "২য় বক্সের বোল্ড শব্দ (২ শব্দ)",
  "voice_script": "ভিডিওর জন্য সম্পূর্ণ বাংলা ভয়েসওভার স্ক্রিপ্ট",
  "caption": "ফেসবুক পোস্টের জন্য বাংলা ক্যাপশন",
  "image_english_keyword": "4 words English visual scene description"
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
                            "box1_top": clean_bengali_text(data.get("box1_top", "সঠিক সময়ে নেওয়া")),
                            "box1_bold": clean_bengali_text(data.get("box1_bold", "সঠিক সিদ্ধান্ত")),
                            "box2_top": clean_bengali_text(data.get("box2_top", "জীবনে নিয়ে আসে")),
                            "box2_bold": clean_bengali_text(data.get("box2_bold", "বড় সফলতা")),
                            "voice_script": clean_bengali_text(data.get("voice_script", f"{q_text}।")),
                            "caption": clean_bengali_text(data.get("caption", q_text)),
                            "img_keyword": data.get("image_english_keyword", random.choice(category_obj["img_keywords"]))
                        }
        except Exception:
            time.sleep(1)

    # অফলাইন ফলব্যাক থেকে ইউনিক বেছে নেওয়া
    shuffled = random.sample(FALLBACK_QUOTES, len(FALLBACK_QUOTES))
    for fb in shuffled:
        if not is_duplicate(fb["quote"], history_lines):
            return {
                "category": fb["cat"], "quote": fb["quote"],
                "part1": fb["part1"], "part2": fb["part2"], "part3": fb["part3"], "part4": fb["part4"],
                "author": fb["author"], "role": fb["role"],
                "box1_top": fb["box1_top"], "box1_bold": fb["box1_bold"],
                "box2_top": fb["box2_top"], "box2_bold": fb["box2_bold"],
                "voice_script": f"{fb['quote']}। {fb['voice_extra']}",
                "caption": fb["caption"], "img_keyword": fb["img_q"]
            }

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
# ৬. ফটোকার্ড রেন্ডারার (৬টি ভিন্ন ডিজাইন রোটেশন)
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
          .line-yellow {{ font-size:74px; font-weight:700; color:#ffea00; line-height:1.22; }}
          .line-white {{ font-size:70px; font-weight:700; color:#ffffff; line-height:1.22; margin-top:6px; }}
          .mid-bar {{ width:480px; height:5px; background:#ffea00; margin:28px 0; border-radius:3px; }}
          .author-row {{ margin-top:42px; display:flex; align-items:center; gap:18px; }}
          .dash {{ width:80px; height:5px; background:#ffea00; }}
          .author-txt {{ font-size:48px; font-weight:700; color:#ffffff; font-style:italic; }}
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
          .h-white {{ font-size:74px; font-weight:700; color:#ffffff; line-height:1.25; }}
          .h-gold {{ font-size:74px; font-weight:700; color:#f5b935; line-height:1.25; }}
          .boxes-wrap {{ position:relative; z-index:2; display:flex; align-items:center; justify-content:space-between; gap:24px; margin-top:30px; }}
          .box-left {{ flex:1; height:320px; border:2px solid #2d3b4e; border-radius:22px; background:rgba(17,27,43,0.9); padding:40px 35px; display:flex; flex-direction:column; justify-content:center; }}
          .b-left-sub {{ font-size:32px; color:#d0d7e2; line-height:1.4; margin-bottom:18px; }}
          .b-left-bold {{ font-size:52px; font-weight:700; color:#ffffff; }}
          .arrow {{ font-size:44px; color:#f5b935; font-weight:700; }}
          .box-right {{ flex:1; height:320px; border-radius:22px; background:#f5b935; padding:40px 35px; display:flex; flex-direction:column; justify-content:center; color:#0b1320; }}
          .b-right-sub {{ font-size:32px; color:#1a2230; font-weight:600; line-height:1.4; margin-bottom:18px; }}
          .b-right-bold {{ font-size:52px; font-weight:700; color:#0b1320; }}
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
          <div class="footer-author">— {content['author']} ({content['role']})</div>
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
          .main-headline {{ font-size:60px; font-weight:700; color:#ffffff; line-height:1.32; text-shadow:0 4px 20px rgba(0,0,0,0.9); margin-bottom:28px; }}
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
# ৭. ভয়েস ক্লোনিং ও রিলস ভিডিও রেন্ডারার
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
            payload = {"text": script_text, "model_id": "eleven_multilingual_v2", "voice_settings": {"stability": 0.50, "similarity_boost": 0.90}}
            r = requests.post(url, json=payload, headers=headers, timeout=40)
            if r.status_code == 200 and len(r.content) > 5000:
                with open(final_voice_path, "wb") as f:
                    f.write(r.content)
                return final_voice_path
        except Exception:
            pass

    if os.path.exists(MY_VOICE_SAMPLE):
        from gradio_client import Client, handle_file
        try:
            client = Client("IliaZenkov/FreeVC")
            res = client.predict(handle_file("source_bn.mp3"), handle_file(MY_VOICE_SAMPLE), api_name="/predict")
            out_file = res[0] if isinstance(res, (list, tuple)) else res
            if out_file and os.path.exists(str(out_file)):
                shutil.copy(str(out_file), "raw_cloned.mp3")
                cloned_ok = True
        except Exception:
            pass

    input_audio = "raw_cloned.mp3" if cloned_ok else "source_bn.mp3"
    pitch_scale = analyze_voice_sample_pitch(MY_VOICE_SAMPLE)
    target_rate = int(44100 * pitch_scale)
    tempo_comp = 1.0 / pitch_scale
    voice_filter = f"asetrate={target_rate},aresample=44100,atempo={tempo_comp:.4f},equalizer=f=130:width_type=o:width=2:g=5.0,acompressor=threshold=-16dB:ratio=3"
    
    try:
        subprocess.run(["ffmpeg", "-y", "-i", input_audio, "-af", voice_filter, "-ar", "44100", final_voice_path], check=True)
    except Exception:
        shutil.copy(input_audio, final_voice_path)
    return final_voice_path

async def render_reel_layers(content, bg_img_path):
    bg_url = f"file://{bg_img_path}" if bg_img_path and os.path.exists(bg_img_path) else ""
    bg_html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><style>body{{width:1080px;height:1920px;background:#090514;position:relative;overflow:hidden;margin:0;}}.photo{{width:100%;height:100%;background:url('{bg_url}') center/cover no-repeat;opacity:0.55;}}.grad{{position:absolute;inset:0;background:linear-gradient(180deg, rgba(7,9,36,0.75) 0%, rgba(36,11,71,0.55) 50%, rgba(0,0,0,0.92) 100%);}}</style></head><body><div class="photo"></div><div class="grad"></div></body></html>"""
    ov_html = f"""<!DOCTYPE html><html lang="bn"><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@600;700&display=swap" rel="stylesheet"><style>body{{width:1080px;height:1920px;background:transparent;font-family:'Hind Siliguri',sans-serif;color:#fff;display:flex;flex-direction:column;justify-content:space-between;padding:95px 70px 140px 70px;margin:0;}}.top-row{{display:flex;justify-content:space-between;align-items:center;}}.red-badge{{background:#e60000;color:#fff;padding:12px 36px;border-radius:10px;font-size:32px;font-weight:700;}}.q-yellow{{font-size:64px;font-weight:700;color:#ffea00;line-height:1.3;}}.q-white{{font-size:60px;font-weight:700;color:#fff;line-height:1.3;margin-top:10px;}}.bar{{width:420px;height:6px;background:#ffea00;margin:28px 0;}}.a-name{{font-size:46px;font-weight:700;color:#f7b731;}}.a-role{{font-size:32px;color:#ddd;margin-top:4px;}}</style></head><body><div class="top-row"><div class="red-badge">{content['category']}</div>{DRISHTYKON_EYE_SVG}</div><div><div class="q-yellow">“{content['part1']}</div><div class="q-white">{content['part2']}</div><div class="bar"></div><div class="q-yellow">{content['part3']}</div><div class="q-white">{content['part4']}”</div><div style="margin-top:35px;"><div class="a-name">— {content['author']}</div><div class="a-role">{content['role']}</div></div></div><div style="height:60px;"></div></body></html>"""
    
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
    await generate_cloned_bengali_voice(content["voice_script"], "voice.mp3")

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
# ৮. ফেসবুক পাবলিশার
# ==========================================
def post_photo_to_facebook(image_path, caption_text):
    time.sleep(random.randint(15, 35))
    url = f"https://graph.facebook.com/v19.0/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_f:
        resp = requests.post(url, data={"caption": caption_text, "access_token": FB_ACCESS_TOKEN}, files={"source": img_f}, timeout=90)
    resp.raise_for_status()

def post_video_to_facebook(video_path, description_text):
    time.sleep(random.randint(15, 35))
    url = f"https://graph-video.facebook.com/v19.0/{FB_PAGE_ID}/videos"
    with open(video_path, "rb") as vid_f:
        resp = requests.post(url, data={"description": description_text, "access_token": FB_ACCESS_TOKEN}, files={"source": vid_f}, timeout=240)
    resp.raise_for_status()

# ==========================================
# ৯. মেইন রানার
# ==========================================
async def main():
    state = load_state()
    history = load_history()

    cat_idx = random.randint(0, len(CATEGORIES) - 1)
    style_idx = (state.get("style_index", 0) + 1) % 6
    post_type = state.get("post_type", "photo")

    category_obj = CATEGORIES[cat_idx]
    content = generate_unique_content(category_obj, history)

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

    save_to_history(content["quote"])
    save_state({"post_type": next_type, "cat_index": cat_idx, "style_index": style_idx})
    print("Workflow completed successfully!")

if __name__ == "__main__":
    asyncio.run(main())
