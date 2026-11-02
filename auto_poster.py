import os
import re
import json
import time
import math
import wave
import struct
import base64
import random
import asyncio
import subprocess
import urllib.parse
from datetime import datetime, timedelta, timezone
import requests
import edge_tts
from playwright.sync_api import sync_playwright

# ================= ১. কনফিগারেশন =================
FB_PAGE_ID = "1016136271582008"
FB_ACCESS_TOKEN = "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"

HISTORY_FILE = "posted_history.txt"
STATE_FILE = "state_tracker.json"

# ================= ২. বাংলা তারিখ তৈরি করা =================
def get_bangla_date():
    bd_tz = timezone(timedelta(hours=6))
    now = datetime.now(bd_tz)
    eng_to_bn = str.maketrans("0123456789", "০১২৩৪৫৬৭৮৯")
    months = ["জানুয়ারি", "ফেব্রুয়ারি", "মার্চ", "এপ্রিল", "মে", "জুন", 
              "জুলাই", "আগস্ট", "সেপ্টেম্বর", "অক্টোবর", "নভেম্বর", "ডিসেম্বর"]
    day = str(now.day).translate(eng_to_bn)
    month = months[now.month - 1]
    year = str(now.year).translate(eng_to_bn)
    return f"{day} {month}, {year}"

# ================= ৩. স্টেট ট্র্যাকার (ফটোকার্ড ও রিলস ভিডিও রোটেশন) =================
def get_next_state(total_categories):
    state = {"post_count": 0, "cat_index": 0, "design_index": 0}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
        except:
            pass
            
    state["post_count"] = state.get("post_count", 0) + 1
    state["cat_index"] = (state.get("cat_index", 0) + 1) % total_categories
    state["design_index"] = (state.get("design_index", 0) % 10) + 1
    
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f)
    except:
        pass
        
    # জোড় সংখ্যায় ফটোকার্ড (Photo) এবং বিজোড় সংখ্যায় রিলস ভিডিও (Reels Video) যাবে
    is_video_reel = (state["post_count"] % 2 == 1)
    return state["cat_index"], state["design_index"], is_video_reel

# ================= ৪. ৮টি হৃদয়ছোঁয়া ও ভাইরাল বাণীর ক্যাটাগরি =================
QUOTE_CATEGORIES = [
    (
        "আল-কুরআনের বাণী",
        "পবিত্র কুরআনের অত্যন্ত হৃদয়ছোঁয়া ও জীবনমুখী একটি আয়াতের বিশুদ্ধ বাংলা অর্থ (সূরার নাম ও আয়াত নম্বরসহ) এবং ক্যাপশনে তার সহজ ও মর্মস্পর্শী শিক্ষা।",
        "Peaceful mosque silhouette sunset sky islamic aesthetic nature"
    ),
    (
        "হাদিসের আলো",
        "রাসূলুল্লাহ (সা.)-এর একটি বিখ্যাত ও সহীহ হাদিসের বাংলা অনুবাদ (গ্রন্থের নামসহ, যেমন: সহীহ বুখারী বা মুসলিম) যা মানুষের আখলাক, ধৈর্য বা ইবাদতকে সুন্দর করে।",
        "Madinah aesthetic lantern warm light peaceful night"
    ),
    (
        "স্বামী-স্ত্রীর সম্পর্ক",
        "স্বামী-স্ত্রীর ভালোবাসা, একে অপরের প্রতি সম্মান, ক্ষমা, ধৈর্য ও সুখী দাম্পত্য জীবন নিয়ে অত্যন্ত আবেগপূর্ণ ও বাস্তবসম্মত একটি বাণী বা নসিহত।",
        "Romantic peaceful sunset couple silhouette nature warm sky"
    ),
    (
        "বাবা-মায়ের প্রতি কর্তব্য",
        "মা-বাবার নিঃস্বার্থ ত্যাগ, বৃদ্ধ বয়সে তাঁদের প্রতি সন্তানের দায়িত্ব এবং মা-বাবার দোয়ার বরকত নিয়ে চোখে পানি আসার মতো একটি মর্মস্পর্শী বাণী।",
        "Old hands holding young hands warm sunset emotional aesthetic"
    ),
    (
        "মনীষীদের অমর বাণী",
        "বিশ্ববিখ্যাত মনীষী বা দার্শনিকদের (যেমন: শেখ সাদী, জালালউদ্দিন রুমি, এপিজে আব্দুল কালাম, আব্রাহাম লিংকন, নেলসন ম্যান্ডেলা) জীবন বদলে দেওয়া একটি বিখ্যাত উক্তি (মনীষীর নামসহ)।",
        "Vintage library books candle light dark aesthetic moody"
    ),
    (
        "ইসলামিক মনীষীদের উক্তি",
        "খোলাফায়ে রাশেদীন বা বিখ্যাত ইসলামিক মনীষীদের (যেমন: হযরত উমর রা., হযরত আলী রা., ইমাম শাফিয়ী র., ইমাম গাজ্জালী র., ইবনুল কায়্যিম র.) একটি প্রজ্ঞাপূর্ণ বাণী।",
        "Desert stars night sky peaceful islamic architecture"
    ),
    (
        "তাওয়াক্কুল ও মানসিক শান্তি",
        "বিপদ-আপদে ভেঙে না পড়ে মহান আল্লাহর ওপর ভরসা (তাওয়াক্কুল), সবর এবং মানসিক প্রশান্তি নিয়ে মন ভালো করে দেওয়া একটি অনুপ্রেরণামূলক বাণী।",
        "Misty mountain morning sunlight rays through trees peaceful nature"
    ),
    (
        "জীবনবোধ ও মনুষ্যত্ব",
        "মানুষের চরিত্র, অহংকার বর্জন, পরোপকার, সততা ও প্রকৃত সুখের সংজ্ঞা নিয়ে একটি গভীর জীবনমুখী বাণী।",
        "Raindrops on window warm blurred lights cozy emotional background"
    )
]

# ================= ৫. বাণী ডুপ্লিকেট রোধক মেমোরি =================
def is_duplicate_quote(quote_text):
    if not os.path.exists(HISTORY_FILE):
        return False
    try:
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            past = [line.strip() for line in f if line.strip()]
        short_key = quote_text[:35].strip()
        return any(short_key in p for p in past)
    except:
        return False

def save_quote_history(quote_text):
    try:
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(quote_text[:60].replace("\n", " ") + "\n")
    except:
        pass

# ================= ৬. নান্দনিক ব্যাকগ্রাউন্ড ইমেজ ইঞ্জিন =================
def validate_and_convert_image(content_bytes):
    if not content_bytes or len(content_bytes) < 8000:
        return None
    if content_bytes[:3] == b'\xff\xd8\xff':
        return f"data:image/jpeg;base64,{base64.b64encode(content_bytes).decode('utf-8')}"
    if content_bytes[:8] == b'\x89PNG\r\n\x1a\n':
        return f"data:image/png;base64,{base64.b64encode(content_bytes).decode('utf-8')}"
    if content_bytes[:4] == b'RIFF' and content_bytes[8:12] == b'WEBP':
        return f"data:image/webp;base64,{base64.b64encode(content_bytes).decode('utf-8')}"
    return None

def fetch_aesthetic_background_b64(img_prompt):
    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    # ১. AI Aesthetic Wallpaper Generator
    try:
        clean_p = urllib.parse.quote(f"{img_prompt}, cinematic lighting, ultra hd, peaceful, no text, no watermark")
        url = f"https://image.pollinations.ai/prompt/{clean_p}?width=1080&height=1080&nologo=true&seed={random.randint(1,999999)}"
        r = requests.get(url, headers=headers, timeout=20)
        if r.status_code == 200:
            b64 = validate_and_convert_image(r.content)
            if b64:
                return b64
    except:
        pass

    # ২. Bing Aesthetic Photo Search Fallback
    try:
        b_url = f"https://www.bing.com/images/search?q={urllib.parse.quote(img_prompt)}&qft=+filterui:photo-photo"
        resp = requests.get(b_url, headers=headers, timeout=10)
        if resp.status_code == 200:
            matches = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', resp.text)
            for m in matches[:5]:
                try:
                    ri = requests.get(m, headers=headers, timeout=8)
                    b64 = validate_and_convert_image(ri.content)
                    if b64:
                        return b64
                except:
                    continue
    except:
        pass
    return None

# ================= ৭. এআই বাণী ও ক্যাপশন জেনারেটর =================
def generate_quote_post():
    cat_idx, design_idx, is_video_reel = get_next_state(len(QUOTE_CATEGORIES))
    cat_title, cat_instruction, default_bg_prompt = QUOTE_CATEGORIES[cat_idx]
    
    prompt = f"""
    তুমি "দৃষ্টিকোণ" ফেসবুক পেজের লেখক। তোমার কাজ হলো মানুষের হৃদয় ছুঁয়ে যাওয়ার মতো বিশুদ্ধ, প্রামাণ্য ও প্রভাবশালী বাণী এবং তার সাথে একটি সংক্ষিপ্ত জীবনঘনিষ্ঠ ক্যাপশন তৈরি করা।

    আজকের নির্ধারিত বিষয়: {cat_title}
    নির্দেশনা: {cat_instruction}

    কঠোর নিয়মাবলি:
    ১. বাণীটি (QUOTE) অবশ্যই প্রামাণ্য, নির্ভুল এবং ২৪ থেকে ৩৮ শব্দের মধ্যে হতে হবে, যাতে ফটোকার্ডে ও রিলস ভিডিওতে বড় ও স্পষ্ট ফন্টে খুব সুন্দরভাবে পড়া যায়।
    ২. SOURCE অংশে বাণীটি কার (যেমন: — আল-কুরআন (সূরা বাকারা: ১৫৩) / — সহীহ বুখারী / — হযরত আলী (রা.) / — শেখ সাদী / — দৃষ্টিকোণ জীবনবোধ) তা সুনির্দিষ্টভাবে উল্লেখ করবে।
    ৩. CAPTION অংশে ওই বাণীটির আলোকে ২টি ছোট অনুচ্ছেদে (৫০-৮০ শব্দে) একদম মানুষের মুখের সহজ-সরল, দরদী ও হৃদয়ছোঁয়া ভাষায় একটি ফেসবুক স্ট্যাটাস লিখবে। কোনো জটিল বা যান্ত্রিক শব্দ ব্যবহার করবে না। শেষে পাঠকদের একটি সুন্দর প্রশ্ন বা দোয়ার আহ্বান জানাবে।

    আউটপুট হুবহু নিচের ৪টি অংশে দেবে:
    KICKER: [{cat_title}]
    QUOTE: [মূল বাণী বা আয়াত/হাদিসের বাংলা অনুবাদ - কোটেশন চিহ্ন ছাড়া]
    SOURCE: [বাণীর উৎস বা মনীষীর নাম]
    CAPTION: [ফেসবুক পোস্টের মূল ক্যাপশন]
    """
    
    raw_text = ""
    for ai_m in ["openai", "openai-large", "deepseek", "mistral"]:
        try:
            resp = requests.post(
                "https://text.pollinations.ai/openai",
                headers={"Content-Type": "application/json"},
                json={
                    "model": ai_m,
                    "messages": [
                        {"role": "system", "content": "তুমি একজন প্রজ্ঞাবান বাংলা লেখক। বিশুদ্ধ ও হৃদয়গ্রাহী বাংলায় কুরআন, হাদিস, মনীষীদের বাণী ও পারিবারিক মূল্যবোধ নিয়ে লেখো।"},
                        {"role": "user", "content": prompt}
                    ],
                    "temperature": 0.85,
                    "seed": random.randint(1, 999999)
                },
                timeout=40
            )
            if resp.status_code == 200:
                txt = resp.json()["choices"][0]["message"]["content"]
                if txt and "QUOTE:" in txt:
                    raw_text = txt.strip()
                    break
        except:
            time.sleep(2)

    kicker = cat_title
    quote_text = "ধৈর্য ধরো, কারণ মহান আল্লাহ ধৈর্যশীলদের সাথেই আছেন। সময়ের ব্যবধানে তোমার প্রতিটি নীরব প্রার্থনার শ্রেষ্ঠ প্রতিদান তিনি তোমাকে দেবেন।"
    source_text = "— ইসলামিক রিমাইন্ডার"
    caption_text = "জীবনের পথে চলতে গিয়ে অনেক সময় আমাদের মনে হয় চারপাশের সব দরজা হয়তো বন্ধ হয়ে গেছে। কিন্তু মুমিনের জন্য আল্লাহর রহমতের দরজা কখনোই বন্ধ হয় না।\n\nআপনার জীবনের কঠিন সময়গুলোতে কীভাবে ধৈর্য ধারণ করেন? কমেন্টে আপনার অনুভূতি শেয়ার করুন।"

    try:
        if "QUOTE:" in raw_text and "CAPTION:" in raw_text:
            if "KICKER:" in raw_text:
                kicker = raw_text.split("KICKER:")[1].split("QUOTE:")[0].strip().replace("*", "").replace('"', '')
            quote_text = raw_text.split("QUOTE:")[1].split("SOURCE:")[0].strip().replace("*", "").strip('"\'“”')
            source_text = raw_text.split("SOURCE:")[1].split("CAPTION:")[0].strip().replace("*", "").replace('"', '')
            if not source_text.startswith("—") and not source_text.startswith("-"):
                source_text = f"— {source_text}"
            caption_text = raw_text.split("CAPTION:")[1].strip().replace("*", "")
    except Exception as e:
        print(f"Parse warning: {e}")

    save_quote_history(quote_text)
    full_fb_caption = f"❝ {quote_text} ❞\n{source_text}\n\n{caption_text}"
    return is_video_reel, design_idx, kicker, quote_text, source_text, full_fb_caption, default_bg_prompt

# ================= ৮. ফটোকার্ড ও রিলস (১০৮০x১৯২০) ইমেজ রেন্ডারার =================
def render_visual_card(design_idx, kicker, quote_text, source_text, bg_prompt, is_reel_size=False):
    bn_date = get_bangla_date()
    bg_b64 = fetch_aesthetic_background_b64(bg_prompt)
    
    width = 1080
    height = 1920 if is_reel_size else 1080
    
    # ১০টি রাজকীয় ও শান্তিময় কালার থিম
    themes = [
        {"bg1": "#071318", "bg2": "#102a36", "accent": "#fbbf24", "badge": "#d97706", "card": "rgba(10, 25, 35, 0.84)"},
        {"bg1": "#091912", "bg2": "#143828", "accent": "#34d399", "badge": "#059669", "card": "rgba(8, 28, 20, 0.84)"},
        {"bg1": "#170b1c", "bg2": "#2e1638", "accent": "#f472b6", "badge": "#db2777", "card": "rgba(25, 12, 32, 0.84)"},
        {"bg1": "#171108", "bg2": "#332411", "accent": "#fcd34d", "badge": "#b45309", "card": "rgba(28, 20, 10, 0.85)"},
        {"bg1": "#0b1120", "bg2": "#1e293b", "accent": "#38bdf8", "badge": "#0284c7", "card": "rgba(15, 23, 42, 0.84)"},
        {"bg1": "#1c0a0e", "bg2": "#3b151e", "accent": "#fda4af", "badge": "#e11d48", "card": "rgba(32, 10, 16, 0.84)"},
        {"bg1": "#0f171e", "bg2": "#1e2d3b", "accent": "#eab308", "badge": "#ca8a04", "card": "rgba(15, 23, 30, 0.85)"},
        {"bg1": "#121316", "bg2": "#272930", "accent": "#fde047", "badge": "#ea580c", "card": "rgba(20, 20, 24, 0.86)"},
        {"bg1": "#081c15", "bg2": "#1b4332", "accent": "#ffd166", "badge": "#2d6a4f", "card": "rgba(8, 28, 21, 0.84)"},
        {"bg1": "#1a1423", "bg2": "#2d233d", "accent": "#ffbe0b", "badge": "#8338ec", "card": "rgba(26, 20, 35, 0.85)"}
    ]
    t = themes[(design_idx - 1) % 10]
    
    bg_img_html = f'<img src="{bg_b64}" onerror="this.style.display=\'none\'" style="position:absolute; inset:0; width:100%; height:100%; object-fit:cover; opacity:0.42; filter:blur(2px);" />' if bg_b64 else ""
    
    quote_font_size = "56px" if len(quote_text) < 160 else "48px"
    card_padding = "85px 70px" if is_reel_size else "60px 65px"
    outer_padding = "130px 75px 110px 75px" if is_reel_size else "55px 65px 45px 65px"

    html = f"""<!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: {width}px; height: {height}px;
                background: linear-gradient(145deg, {t['bg2']} 0%, {t['bg1']} 100%);
                font-family: 'Hind Siliguri', sans-serif;
                position: relative; overflow: hidden;
                display: flex; flex-direction: column; justify-content: space-between;
            }}
            .overlay-grad {{
                position: absolute; inset: 0;
                background: radial-gradient(circle at center, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0.82) 100%);
                z-index: 2;
            }}
            .top-border {{
                position: relative; z-index: 5; width: 100%; height: 16px;
                background: linear-gradient(90deg, {t['badge']}, {t['accent']}, {t['badge']});
            }}
            .container {{
                position: relative; z-index: 4; flex: 1;
                padding: {outer_padding};
                display: flex; flex-direction: column; justify-content: space-between;
            }}
            .header {{
                display: flex; justify-content: space-between; align-items: center;
                background: rgba(0, 0, 0, 0.55); border: 1.5px solid rgba(255, 255, 255, 0.18);
                padding: 18px 34px; border-radius: 50px; backdrop-filter: blur(8px);
            }}
            .badge {{
                background: {t['badge']}; color: #ffffff;
                font-size: 27px; font-weight: 700; padding: 6px 28px; border-radius: 50px;
            }}
            .date {{ color: #e2e8f0; font-size: 25px; font-weight: 600; }}
            
            .quote-box {{
                background: {t['card']};
                border: 2.5px solid {t['accent']};
                border-radius: 32px;
                padding: {card_padding};
                position: relative;
                box-shadow: 0 30px 70px rgba(0, 0, 0, 0.7);
                text-align: center;
                backdrop-filter: blur(12px);
            }}
            .quote-icon {{
                font-size: 110px; line-height: 0.7; color: {t['accent']};
                opacity: 0.85; margin-bottom: 25px; font-family: Georgia, serif;
            }}
            .quote-text {{
                color: #ffffff; font-size: {quote_font_size}; font-weight: 700;
                line-height: 1.42; text-shadow: 0 4px 15px rgba(0,0,0,0.8);
            }}
            .divider {{
                width: 140px; height: 5px; background: {t['accent']};
                margin: 38px auto 25px auto; border-radius: 10px;
            }}
            .source-text {{
                color: {t['accent']}; font-size: 34px; font-weight: 700;
                letter-spacing: 0.5px;
            }}
            
            .footer {{
                position: relative; z-index: 5;
                background: rgba(5, 7, 11, 0.92); border-top: 3px solid {t['accent']};
                padding: 28px 65px; display: flex; justify-content: space-between; align-items: center;
            }}
            .brand-wrap {{ display: flex; align-items: center; gap: 20px; }}
            .logo {{
                width: 68px; height: 68px;
                background: linear-gradient(135deg, {t['accent']}, {t['badge']});
                color: #000000; font-size: 44px; font-weight: 700;
                border-radius: 16px; display: flex; align-items: center; justify-content: center;
                box-shadow: 0 6px 20px rgba(0,0,0,0.5);
            }}
            .b-name {{ color: #ffffff; font-size: 42px; font-weight: 700; line-height: 1.1; }}
            .b-sub {{ color: #cbd5e1; font-size: 22px; margin-top: 4px; }}
            .tag-pill {{
                border: 1.5px solid {t['accent']}; color: {t['accent']};
                padding: 10px 28px; border-radius: 50px; font-size: 24px; font-weight: 700;
            }}
        </style>
    </head>
    <body>
        {bg_img_html}
        <div class="overlay-grad"></div>
        <div class="top-border"></div>
        <div class="container">
            <div class="header">
                <div class="badge">✦ {kicker}</div>
                <div class="date">{bn_date}</div>
            </div>
            
            <div class="quote-box">
                <div class="quote-icon">❝</div>
                <div class="quote-text">{quote_text}</div>
                <div class="divider"></div>
                <div class="source-text">{source_text}</div>
            </div>
            
            <div></div>
        </div>
        <div class="footer">
            <div class="brand-wrap">
                <div class="logo">দৃ</div>
                <div>
                    <div class="b-name">দৃষ্টিকোণ <span style="color:{t['accent']};font-size:28px;">| Drishtykon</span></div>
                    <div class="b-sub">জীবনবোধ, ঈমান ও ইতিবাচক ভাবনার ঠিকানা</div>
                </div>
            </div>
            <div class="tag-pill">আলোর পথ</div>
        </div>
    </body>
    </html>"""

    out_img = "reel_frame.jpg" if is_reel_size else "quote_photocard.jpg"
    with sync_playwright() as p_pw:
        browser = p_pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"])
        page = browser.new_page(viewport={"width": width, "height": height})
        page.set_content(html, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2000)
        page.screenshot(path=out_img, type="jpeg", quality=95)
        browser.close()
    return out_img

# ================= ৯. সুমধুর ব্যাকগ্রাউন্ড মিউজিক, ভয়েস ও রিলস ভিডিও (MP4) ইঞ্জিন =================
def generate_peaceful_ambient_music(filename="bg_music.wav", duration=14):
    """কপিরাইট-মুক্ত সুমধুর ও প্রশান্তিদায়ক ইসলামিক/অ্যাম্বিয়েন্ট হামিং কর্ড জেনারেট করে"""
    sample_rate = 44100
    n_samples = int(sample_rate * duration)
    # A minor peaceful ambient frequencies (A2, E3, A3, C4, E4)
    freqs = [110.0, 164.81, 220.0, 261.63, 329.63]
    
    with wave.open(filename, 'w') as wav_file:
        wav_file.setparams((1, 2, sample_rate, n_samples, 'NONE', 'not compressed'))
        for i in range(n_samples):
            t_sec = i / sample_rate
            # Smooth fade-in and fade-out envelope
            fade = 1.0
            if t_sec < 2.0:
                fade = t_sec / 2.0
            elif t_sec > duration - 2.5:
                fade = max(0.0, (duration - t_sec) / 2.5)
                
            val = 0.0
            for idx, f in enumerate(freqs):
                slow_lfo = 0.7 + 0.3 * math.sin(2 * math.pi * (0.15 + idx * 0.05) * t_sec)
                val += math.sin(2 * math.pi * f * t_sec) * slow_lfo * (0.22 / (idx + 1))
                
            sample = int(max(-1.0, min(1.0, val * fade)) * 12000)
            wav_file.writeframesraw(struct.pack('<h', sample))
    return filename

async def create_bangla_voiceover(text, out_audio="voice.mp3"):
    communicate = edge_tts.Communicate(text, "bn-BD-PradeepNeural", rate="-8%")
    await communicate.save(out_audio)

def create_reel_video(reel_img_path, quote_text, source_text):
    bg_wav = generate_peaceful_ambient_music("bg_music.wav", duration=15)
    voice_mp3 = "voice.mp3"
    video_out = "drishtykon_reel.mp4"
    
    # বাংলা ভয়েসওভার তৈরি চেষ্টা করা, না পারলে শুধু ব্যাকগ্রাউন্ড মিউজিক থাকবে
    has_voice = False
    try:
        clean_speech = f"{quote_text}। {source_text.replace('—', '')}"
        asyncio.run(create_bangla_voiceover(clean_speech, voice_mp3))
        if os.path.exists(voice_mp3) and os.path.getsize(voice_mp3) > 2000:
            has_voice = True
    except Exception as e:
        print(f"TTS note: {e}")

    # FFmpeg দিয়ে 1080x1920 রিলস ভিডিও + ব্যাকগ্রাউন্ড মিউজিক রেন্ডার করা
    if has_voice:
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", reel_img_path,
            "-i", voice_mp3,
            "-i", bg_wav,
            "-filter_complex", "[1:a]volume=1.3[v];[2:a]volume=0.35[bg];[v][bg]amix=inputs=2:duration=longest[aout]",
            "-map", "0:v", "-map", "[aout]",
            "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p", "-shortest", "-t", "15", video_out
        ]
    else:
        cmd = [
            "ffmpeg", "-y",
            "-loop", "1", "-i", reel_img_path,
            "-i", bg_wav,
            "-c:v", "libx264", "-tune", "stillimage", "-c:a", "aac", "-b:a", "192k",
            "-pix_fmt", "yuv420p", "-shortest", "-t", "12", video_out
        ]
        
    subprocess.run(cmd, check=True)
    return video_out

# ================= ১০. ফেসবুকে ফটোকার্ড অথবা ভিডিও পাবলিশ করা =================
def publish_to_facebook(caption, media_path, is_video=False):
    if is_video and os.path.exists(media_path):
        url = f"https://graph-video.facebook.com/v26.0/{FB_PAGE_ID}/videos"
        with open(media_path, "rb") as vid_file:
            payload = {'description': caption, 'access_token': FB_ACCESS_TOKEN}
            files = {'source': vid_file}
            response = requests.post(url, data=payload, files=files, timeout=120)
    else:
        url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/photos"
        with open(media_path, "rb") as img_file:
            payload = {'caption': caption, 'access_token': FB_ACCESS_TOKEN}
            files = {'source': img_file}
            response = requests.post(url, data=payload, files=files, timeout=60)
            
    result = response.json()
    if response.status_code == 200:
        print(f"আলহামদুলিল্লাহ! সফলভাবে {'রিলস ভিডিও' if is_video else 'ফটোকার্ড'} পাবলিশ হয়েছে! ID: {result.get('id')}")
    else:
        raise RuntimeError(f"ফেসবুক পোস্ট এরর: {result}")

# ================= ১১. মূল এক্সিকিউশন =================
if __name__ == "__main__":
    is_video_reel, design_idx, kicker, quote_text, source_text, full_caption, bg_prompt = generate_quote_post()
    
    print(f"\n[ক্যাটাগরি]: {kicker}")
    print(f"[বাণী]: {quote_text} ({source_text})")
    print(f"[ফরম্যাট]: {'রিলস ভিডিও (1080x1920 + মিউজিক/ভয়েস)' if is_video_reel else 'ফটোকার্ড (1080x1080)'}")
    
    if is_video_reel:
        try:
            reel_img = render_visual_card(design_idx, kicker, quote_text, source_text, bg_prompt, is_reel_size=True)
            video_path = create_reel_video(reel_img, quote_text, source_text)
            publish_to_facebook(full_caption, video_path, is_video=True)
        except Exception as e:
            print(f"ভিডিও আপলোডে সমস্যা হওয়ায় ফটোকার্ড হিসেবে পাবলিশ করা হচ্ছে: {e}")
            card_img = render_visual_card(design_idx, kicker, quote_text, source_text, bg_prompt, is_reel_size=False)
            publish_to_facebook(full_caption, card_img, is_video=False)
    else:
        card_img = render_visual_card(design_idx, kicker, quote_text, source_text, bg_prompt, is_reel_size=False)
        publish_to_facebook(full_caption, card_img, is_video=False)
