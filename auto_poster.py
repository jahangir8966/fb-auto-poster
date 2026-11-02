import os
import re
import json
import time
import base64
import random
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
import requests
from playwright.sync_api import sync_playwright

# ================= ১. কনফিগারেশন =================
GEMINI_API_KEY = "AQ.Ab8RN6Kc487wU_gLhaul88LYB4-qu_nLyEIIcCH2fp6IUF03AQ"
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

# ================= ৩. স্টেট ট্র্যাকার (চক্রাকার রোটেশন) =================
def get_next_state(total_topics):
    state = {"post_count": 0, "topic_index": 0, "design_index": 0, "tone_index": 0}
    if os.path.exists(STATE_FILE):
        try:
            with open(STATE_FILE, "r", encoding="utf-8") as f:
                state = json.load(f)
        except:
            pass
            
    state["post_count"] = state.get("post_count", 0) + 1
    state["topic_index"] = (state.get("topic_index", 0) + 1) % total_topics
    state["design_index"] = (state.get("design_index", 0) % 10) + 1
    state["tone_index"] = (state.get("tone_index", 0) + 1) % 6
    
    try:
        with open(STATE_FILE, "w", encoding="utf-8") as f:
            json.dump(state, f)
    except:
        pass
        
    # প্রতি ৫টি পোস্টে ৩টি ফটোকার্ড (১ম, ২য়, ৪র্থ) এবং ২টি টেক্সট-অনলি (৩য়, ৫ম)
    cycle_pos = state["post_count"] % 5
    is_text_only = True if cycle_pos in [3, 0] else False
    
    return state["topic_index"], state["design_index"], state["tone_index"], is_text_only

# ================= ৪. আপনার দেওয়া সম্পূর্ণ চেকলিস্ট (খেলা বাদে ও ভাইরাল রাজনীতিসহ) =================
CHECKLIST_ITEMS = [
    ("ভাইরাল রাজনীতি", "সমসাময়িক ফেসবুকে সবচেয়ে আলোচিত ও ভাইরাল রাজনৈতিক বিতর্ক নিয়ে ক্ষুরধার বিশ্লেষণ", "বিএনপি সরকার OR জামায়াতে ইসলামী OR এনসিপি"),
    ("রাজনীতি ও সংবাদ", "আজকের ইস্যু: কী ঘটল এবং কেন এটি সাধারণ মানুষের জন্য গুরুত্বপূর্ণ (১ মিনিটের সহজ বিশ্লেষণ)", "বাংলাদেশ রাজনীতি OR নির্বাচন কমিশন OR সংস্কার"),
    ("ইতিহাস ও তথ্য", "আপনি জানেন কি? — চমকে দেওয়ার মতো একটি ঐতিহাসিক সত্য বা অজানা তথ্য", None),
    ("ধর্মীয় ও নৈতিক", "ইসলামিক রিমাইন্ডার: কুরআনের একটি আয়াত বা হাদিসের সহজ ও জীবনঘনিষ্ঠ ব্যাখ্যা", None),
    ("রাজনীতি ও সংবাদ", "ক্ষমতাসীন দলের নেতাদের সাম্প্রতিক বক্তব্য বনাম মাঠের আসল বাস্তবতা", "মির্জা ফখরুল OR রিজভী OR আমীর খসরু বক্তব্য"),
    ("তরুণদের জন্য", "তরুণদের ক্যারিয়ার ও স্কিল ডেভেলপমেন্ট: বাস্তব দক্ষতা অর্জনের কার্যকর গাইডলাইন", None),
    ("সামাজিক ইস্যু", "দুর্নীতি, জবাবদিহিতা ও সরকারি অফিস-আদালতে সাধারণ মানুষের ভোগান্তি নিয়ে সরাসরি কথা", "দুর্নীতি দুদক OR সচিবালয় OR আদালত বাংলাদেশ"),
    ("এনগেজমেন্ট পোস্ট", "চলমান একটি জাতীয় ইস্যু তুলে ধরে দুটি অপশনের মধ্যে পাঠকদের রায় জানতে চাওয়া পোস্ট", "বাংলাদেশ সমসাময়িক রাজনীতি"),
    ("রাজনীতি ও সংবাদ", "জামায়াতে ইসলামী ও এনসিপি নেতাদের সাম্প্রতিক জনবান্ধব অবস্থান ও সংস্কার ভাবনা", "ডা. শফিকুর রহমান OR গোলাম পরওয়ার OR নাহিদ ইসলাম OR হাসনাত আব্দুল্লাহ"),
    ("ইতিহাস ও তথ্য", "ইতিহাসের পাতায় আজকের দিন বা একজন কিংবদন্তি ঐতিহাসিক ব্যক্তিত্বের অবদান", None),
    ("অর্থনীতি ও জীবন", "চাকরির বাজার ও বেকারত্ব সংকট: তরুণ প্রজন্মের হতাশা ও উত্তরণের বাস্তব পথ", "কর্মসংস্থান OR বেকারত্ব OR অর্থনীতি বাংলাদেশ"),
    ("প্রেরণামূলক", "শূন্য থেকে শুরু করে সংগ্রাম ও পরিশ্রমের মাধ্যমে সাফল্যের চূড়ায় পৌঁছানোর একটি সত্যিকারের গল্প", None),
    ("ভাইরাল রাজনীতি", "স্থানীয় সরকার নির্বাচন, প্রশাসন ও ক্ষমতার ভারসাম্য নিয়ে ভেতরের সমীকরণ", "স্থানীয় সরকার নির্বাচন OR প্রশাসন বাংলাদেশ"),
    ("ধর্মীয় ও নৈতিক", "নৈতিকতা, আমানতদারিতা ও চরিত্র গঠনের বাস্তবধর্মী আলোচনা", None),
    ("অর্থনীতি ও জীবন", "আমাদের শিক্ষা ব্যবস্থার আসল গলদ কোথায় এবং কীভাবে এর সমাধান সম্ভব?", "শিক্ষা ব্যবস্থা OR বিশ্ববিদ্যালয় বাংলাদেশ"),
    ("সামাজিক ইস্যু", "সড়ক নিরাপত্তা, ন্যায়বিচার ও আইনের শাসন: সাধারণ নাগরিকের নিরাপত্তা কোথায়?", "আইনশৃঙ্খলা OR পুলিশ OR সড়ক বাংলাদেশ"),
    ("রাজনীতি ও সংবাদ", "সপ্তাহের রাজনৈতিক সারসংক্ষেপ: কোন পথে হাঁটছে দেশের রাজনীতি?", "রাজনীতি বাংলাদেশ সমীকরণ"),
    ("এনগেজমেন্ট পোস্ট", "আপনার মতে বর্তমানে দেশের সবচেয়ে বড় সমস্যা কোনটি এবং কেন? — পাঠকদের অভিজ্ঞতা জানতে চাওয়া পোস্ট", None),
    ("জাতীয় গর্ব ও ইতিহাস", "ভাষা আন্দোলন, মুক্তিযুদ্ধ ও চব্বিশের গণঅভ্যুত্থান: আমাদের জাতীয় গর্ব ও আত্মত্যাগের ইতিহাস", None),
    ("প্রেরণামূলক", "হতাশা কাটিয়ে নতুন উদ্যমে দিন শুরু করার মতো বাস্তবসম্মত ও শক্তিশালী জীবনবোধ", None)
]

# ================= ৫. লাইভ নিউজ ও নিউজের লিংক সংগ্রহ =================
def fetch_fresh_news(search_query):
    if not search_query:
        return "", "", ""
        
    posted_titles = set()
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                posted_titles = set(line.strip() for line in f if line.strip())
        except:
            pass

    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    rss_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(search_query)}+when:2d&hl=bn&gl=BD&ceid=BD:bn"
    
    try:
        resp = requests.get(rss_url, headers=headers, timeout=12)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            items = root.findall('.//item')
            random.shuffle(items)
            for item in items[:8]:
                t_elem = item.find('title')
                d_elem = item.find('description')
                l_elem = item.find('link')
                if t_elem is not None and t_elem.text:
                    clean_t = t_elem.text.rsplit(' - ', 1)[0].strip()
                    if clean_t not in posted_titles:
                        desc = ""
                        if d_elem is not None and d_elem.text:
                            desc = re.sub('<[^<]+?>', ' ', d_elem.text)
                            desc = " ".join(desc.split()).rsplit(' - ', 1)[0]
                        news_link = l_elem.text.strip() if (l_elem is not None and l_elem.text) else ""
                        try:
                            with open(HISTORY_FILE, "a", encoding="utf-8") as f:
                                f.write(clean_t + "\n")
                        except:
                            pass
                        return f"সাম্প্রতিক সুনির্দিষ্ট ঘটনা: {clean_t}\nবিস্তারিত প্রেক্ষাপট: {desc}", clean_t, news_link
    except Exception as e:
        print(f"News fetch error: {e}")
    return "", "", ""

# ================= ৬. ১০০% ভেরিফাইড ইমেজ ডাউনলোডার (ভাঙা আইকন প্রতিরোধক) =================
def validate_and_convert_image(content_bytes):
    """ফাইলটি সত্যিই আসল ছবি কি না (HTML বা নষ্ট ফাইল নয়) তা Magic Bytes দিয়ে পরীক্ষা করে"""
    if not content_bytes or len(content_bytes) < 8000:
        return None
    # JPEG check (\xff\xd8\xff)
    if content_bytes[:3] == b'\xff\xd8\xff':
        return f"data:image/jpeg;base64,{base64.b64encode(content_bytes).decode('utf-8')}"
    # PNG check (\x89PNG\r\n\x1a\n)
    if content_bytes[:8] == b'\x89PNG\r\n\x1a\n':
        return f"data:image/png;base64,{base64.b64encode(content_bytes).decode('utf-8')}"
    # WebP check (RIFF....WEBP)
    if content_bytes[:4] == b'RIFF' and content_bytes[8:12] == b'WEBP':
        return f"data:image/webp;base64,{base64.b64encode(content_bytes).decode('utf-8')}"
    return None

def fetch_relevant_image_base64(search_query, news_link=""):
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0.0.0 Safari/537.36",
        "Accept": "image/avif,image/webp,image/apng,image/svg+xml,image/*,*/*;q=0.8"
    }
    candidate_urls = []

    # স্তর ১: যদি নিউজের লিংক থাকে, তবে সরাসরি সেই নিউজ পেজের আসল ছবি (og:image) বের করা
    if news_link:
        try:
            r_page = requests.get(news_link, headers={"User-Agent": headers["User-Agent"]}, timeout=10, allow_redirects=True)
            if r_page.status_code == 200:
                og_match = re.search(r'<meta[^>]+property=["\']og:image["\'][^>]+content=["\'](https?://[^"\']+)["\']', r_page.text, re.I)
                if not og_match:
                    og_match = re.search(r'<meta[^>]+content=["\'](https?://[^"\']+)["\'][^>]+property=["\']og:image["\']', r_page.text, re.I)
                if og_match:
                    candidate_urls.append(og_match.group(1))
        except:
            pass

    # স্তর ২: Bing Image Search থেকে ছবি খোঁজা
    try:
        q_enc = urllib.parse.quote(search_query)
        b_url = f"https://www.bing.com/images/search?q={q_enc}&qft=+filterui:photo-photo"
        resp = requests.get(b_url, headers={"User-Agent": headers["User-Agent"]}, timeout=10)
        if resp.status_code == 200:
            matches = re.findall(r'murl&quot;:&quot;(https?://[^&]+?)&quot;', resp.text)
            if not matches:
                matches = re.findall(r'"murl":"(https?://[^"]+?)"', resp.text)
            for m in matches[:8]:
                if not any(bad in m.lower() for bad in ["logo", "icon", "svg", "gif", "avatar", "placeholder"]):
                    candidate_urls.append(m)
    except:
        pass

    # স্তর ৩: Wikimedia Commons API থেকে খোঁজা
    try:
        w_url = f"https://commons.wikimedia.org/w/api.php?action=query&generator=search&gsrsearch=filetype:bitmap+{urllib.parse.quote(search_query)}&prop=imageinfo&iiprop=url&format=json"
        r_w = requests.get(w_url, headers={"User-Agent": headers["User-Agent"]}, timeout=10).json()
        pages = r_w.get("query", {}).get("pages", {})
        for _, p_info in pages.items():
            ii = p_info.get("imageinfo", [{}])[0]
            if ii.get("url"):
                candidate_urls.append(ii.get("url"))
    except:
        pass

    # খুঁজে পাওয়া লিংকগুলো ডাউনলোড ও Magic Byte ভেরিফিকেশন করা
    for url in candidate_urls:
        try:
            r_img = requests.get(url, headers=headers, timeout=8, allow_redirects=True)
            if r_img.status_code == 200:
                valid_b64 = validate_and_convert_image(r_img.content)
                if valid_b64:
                    print(f"ভেরিফাইড আসল ছবি যুক্ত হয়েছে: {url[:60]}")
                    return valid_b64
        except:
            continue

    # স্তর ৪ (১০০% গ্যারান্টিড ফলব্যাক): যদি সব সার্চ ব্লকও হয়, তবে টপিক অনুযায়ী লাইভ ফটো জেনারেট করে আনা
    try:
        clean_prompt = urllib.parse.quote(f"Realistic news photography of {search_query}, high quality photojournalism, no text")
        ai_img_url = f"https://image.pollinations.ai/prompt/{clean_prompt}?width=900&height=550&nologo=true&seed={random.randint(1,99999)}"
        r_ai = requests.get(ai_img_url, headers=headers, timeout=20)
        if r_ai.status_code == 200:
            valid_b64 = validate_and_convert_image(r_ai.content)
            if valid_b64:
                print("AI ফটো-জার্নালিজম ইমেজ সফলভাবে যুক্ত হয়েছে।")
                return valid_b64
    except Exception as e:
        print(f"AI Image fallback warning: {e}")

    return None

# ================= ৭. মাল্টি-ইঞ্জিন এআই কল (Gemini + Free Cloud AI) =================
def call_ai_unstoppable(prompt):
    if GEMINI_API_KEY and GEMINI_API_KEY.startswith("AIza"):
        for m in ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-1.5-flash']:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{m}:generateContent?key={GEMINI_API_KEY}"
            try:
                r = requests.post(url, json={"contents": [{"parts": [{"text": prompt}]}]}, timeout=30)
                if r.status_code == 200:
                    txt = r.json()["candidates"][0]["content"]["parts"][0]["text"]
                    if txt and "POST:" in txt:
                        return txt.strip()
            except:
                pass

    for ai_m in ["openai", "openai-large", "deepseek", "mistral"]:
        for attempt in range(2):
            try:
                resp = requests.post(
                    "https://text.pollinations.ai/openai",
                    headers={"Content-Type": "application/json"},
                    json={
                        "model": ai_m,
                        "messages": [
                            {"role": "system", "content": "তুমি বাংলাদেশের একজন জনপ্রিয় কলামিস্ট ও লেখক। একদম মানুষের মতো প্রাকৃতিক ও ঝরঝরে বাংলায় লেখো।"},
                            {"role": "user", "content": prompt}
                        ],
                        "temperature": 0.8,
                        "seed": random.randint(1, 999999)
                    },
                    timeout=45
                )
                if resp.status_code == 200:
                    txt = resp.json()["choices"][0]["message"]["content"]
                    if txt and len(txt.strip()) > 60:
                        return txt.strip()
            except:
                time.sleep(2)

    raise RuntimeError("সকল এআই সার্ভার ব্যস্ত রয়েছে।")

# ================= ৮. পূর্বের সকল কারেকশনসহ মাস্টার ক্লিনার ও পরিমিত স্ল্যাশ ফিল্টার =================
def apply_minimal_slash_filter(text):
    extreme_words = {
        "হত্যাকাণ্ড": "হ/ত্যাকাণ্ড",
        "হত্যাযজ্ঞ": "হ/ত্যাযজ্ঞ",
        "হত্যা": "হ/ত্যা",
        "খুন": "খু/ন",
        "ধর্ষণ": "ধ/র্ষণ",
        "সন্ত্রাসী": "স/ন্ত্রাসী",
        "সন্ত্রাস": "স/ন্ত্রাস",
        "রক্তাক্ত": "র/ক্তাক্ত",
        "চাঁদাবাজি": "চাঁ/দাবাজি",
        "চাঁদাবাজ": "চাঁ/দাবাজ",
        "বোমাবাজি": "বো/মাবাজি"
    }
    text = text.replace("বিএ/নপি", "বিএনপি").replace("আ/ওয়ামী", "আওয়ামী").replace("আ/ওয়ামী", "আওয়ামী")
    text = text.replace("মা/মলা", "মামলা").replace("হা/মলা", "হামলা").replace("শা/স্তি", "শাস্তি").replace("অপরা/ধ", "অপরাধ")
    text = text.replace("দ/খল", "দখল").replace("দু/র্নীতি", "দুর্নীতি").replace("সং/ঘর্ষ", "সংঘর্ষ").replace("হু/মকি", "হুমকি")
    
    for pw, sw in extreme_words.items():
        text = text.replace(pw, sw)
    return text.replace("//", "/")

def format_and_clean_post(text):
    text = text.replace("—", ", ").replace("–", ", ").replace(" - ", ", ")
    text = re.sub(r'^(আজ\s+)?[০-৯]{1,2}(ই|শে|রা|ঠা|এ)?\s+[অ-হড়ঢ়য়ংঁ]+\s*,?\s*[০-৯]{4}\s*(সালের|তারিখের|তারিখে)?\s*(প্রকাশিত\s*)?(খবর\s*অনুযায়ী|খবরে)?[।,:\-\s]*', '', text.strip())
    
    replacements = {
        "তথাকথিত বিরোধী দল বিএনপি": "ক্ষমতাসীন বিএনপি",
        "বিরোধী দল বিএনপি": "ক্ষমতাসীন বিএনপি",
        "প্রধানমন্ত্রী শেখ হাসিনা": "পতিত স্বৈরাচার শেখ হাসিনা",
        "করেননি, বরং ": "করেননি, একইসাথে ",
        "নয়, বরং ": "নয়, ",
        "শুধু তাই নয়, বরং ": "সেই সাথে ",
        "বরং ": "",
        "নিঃসন্দেহে ": "",
        "একথা অনস্বীকার্য যে, ": "",
        "একথা অনস্বীকার্য যে ": "",
        "দুঃখজনক হলেও সত্য, ": "",
        "মনে রাখতে হবে, ": "",
        "পরিশেষে বলা যায়, ": "",
        "এটাই আজকের বাস্তবতা, মানতেই হবে।": ""
    }
    for old_w, new_w in replacements.items():
        text = text.replace(old_w, new_w)
        
    raw_paragraphs = [p.strip() for p in re.split(r'\n+', text) if p.strip()]
    final_paragraphs = []
    
    banned_phrases = [
        "গণঅভ্যুত্থানের পর মানুষের মনে যে", "পলাতক স্বৈরাচার হাসিনার পতনের",
        "নতুন এক বাংলাদেশের স্বপ্ন দেখিয়েছিল", "গভীর এক আশা জেগেছিল",
        "পদ্মার ওপারে কি যমুনা", "নতুন মোড়কে ফিরে আসে", "গভীর প্রশ্ন তৈরি হয়েছে",
        "ঘুরপাক খাচ্ছে", "চাপা ক্ষোভের প্রতিচ্ছবি", "চিন্তার রেখা ফুটে ওঠে",
        "নতুন দিগন্ত", "মিথ্যার পতন অনিবার্য", "জাঁতাকলে পিষ্ট", "কমফোর্ট জোন বানিয়ে বসে থাকলে"
    ]
    
    for para in raw_paragraphs:
        sentences = re.split(r'(?<=[।?!])\s+', para)
        valid_sentences = []
        for s in sentences:
            if re.search(r'কি\s+(কেবল|শুধু|শুধুই).*নাকি', s):
                continue
            if re.search(r'কি\s+(কেবল|শুধু|শুধুই)\s+.*সীমাবদ্ধ', s):
                continue
            if any(bp in s for bp in banned_phrases):
                continue
            valid_sentences.append(s.strip())
        if valid_sentences:
            final_paragraphs.append(" ".join(valid_sentences))
            
    cleaned_text = "\n\n".join(final_paragraphs)
    return apply_minimal_slash_filter(cleaned_text)

# ================= ৯. চক্রাকার বৈচিত্র্যময় পোস্ট জেনারেটর =================
def generate_dynamic_post():
    topic_idx, design_idx, tone_idx, is_text_only = get_next_state(len(CHECKLIST_ITEMS))
    cat_type, topic_desc, search_q = CHECKLIST_ITEMS[topic_idx]
    news_context, raw_news_title, news_link = fetch_fresh_news(search_q)
    
    tones = [
        "সুর ১ (একদম ঘরোয়া ও অন্তরঙ্গ আলাপ): একজন বুদ্ধিমান বন্ধু চায়ের টেবিলে বসে যেভাবে সহজ ও স্বাভাবিক ভাষায় কথা বলে, ঠিক সেভাবে লিখুন। কোনো ভারী বা কেতাবি শব্দ ব্যবহার করবেন না।",
        "সুর ২ (সোজা কথার তীক্ষ্ণ খোঁচা): কোনো ভণিতা না করে প্রথম লাইনেই মূল অসঙ্গতি বা ভণ্ডামিকে চোখে আঙুল দিয়ে দেখিয়ে দিন। ছোট ছোট পাঞ্চি বাক্যে লিখুন।",
        "সুর ৩ (গল্পের ছলে বাস্তব উদাহরণ): একটি বাস্তব দৃশ্য, উক্তি বা সুনির্দিষ্ট ঘটনা দিয়ে লেখা শুরু করে পাঠককে মূল বার্তায় নিয়ে যান।",
        "সুর ৪ (পয়েন্ট আকারে স্পষ্ট বিশ্লেষণ): প্রথম প্যারায় মূল কথাটি বলে পরের অংশে '◾' চিহ্ন দিয়ে ৩টি সুনির্দিষ্ট পয়েন্টে বিষয়টি ভেঙে দেখান।",
        "সুর ৫ (সরাসরি প্রশ্ন ও নাগরিক ভাবনা): পাঠকের মগজে নাড়া দেওয়ার মতো কিছু বাস্তব প্রশ্ন তুলে ধরুন, যা মানুষকে কমেন্ট করতে বাধ্য করবে।",
        "সুর ৬ (শান্ত, গভীর ও প্রজ্ঞাপূর্ণ কলাম): কোনো উত্তেজনা না দেখিয়ে অত্যন্ত যুক্তিনিষ্ঠ, তথ্যবহুল ও প্রজ্ঞাপূর্ণ ভাষায় সমাধানমুখী আলোচনা করুন।"
    ]
    selected_tone = tones[tone_idx]

    prompt = f"""
    তুমি "দৃষ্টিকোণ" ফেসবুক পেজের জনপ্রিয় লেখক। তোমার লেখা পড়লে যেন ১০০% মনে হয় একজন রক্ত-মাংসের সচেতন মানুষ নিজে কিবোর্ডে টাইপ করে স্ট্যাটাস দিয়েছে। কোনো এআই বা রোবটিক ভাব থাকা চলবে না।

    আজকের নির্ধারিত বিভাগ: {cat_type}
    আজকের সুনির্দিষ্ট টপিক: {topic_desc}
    {news_context}

    আজকের লেখার বাধ্যতামূলক সুর ও ফরম্যাট:
    {selected_tone}

    ⚠️ রাজনৈতিক ও আদর্শিক নিয়মাবলি (শুধুমাত্র রাজনৈতিক পোস্টের ক্ষেত্রে প্রযোজ্য, অন্য টপিকে রাজনীতি টানবে না!):
    ১. যদি টপিকটি ধর্মীয়, ক্যারিয়ার, ইতিহাস বা প্রেরণামূলক হয়, তবে তার ভেতরে ভুলেও রাজনীতি, সরকার, বাজারদর বা সিন্ডিকেট টেনে আনবে না! যে টপিক দেওয়া হয়েছে, ১০০% সেই টপিকের ওপরেই লিখবে।
    ২. শুধু রাজনৈতিক পোস্টের ক্ষেত্রে মনে রাখবে: বর্তমানে (২০২৬ সালে) বাংলাদেশে বিএনপি ক্ষমতাসীন সরকার (তাদের কখনোই বিরোধী দল বলবে না)। আর জামায়াতে ইসলামী ও এনসিপি (জাতীয় নাগরিক পার্টি) দেশপ্রেমিক ও ইনসাফের পক্ষের শক্তি। শেখ হাসিনা চব্বিশের ৫ আগস্ট পালিয়ে যাওয়া পতিত স্বৈরাচার।

    🚫 কঠোরতম নিষেধাজ্ঞা (এগুলো ভুলেও লেখা যাবে না):
    - "এটা কি শুধুই..., নাকি...?" বা "কেবল X নয়, বরং Y" — এই ধরনের বাক্য সম্পূর্ণ নিষিদ্ধ।
    - "বরং", "নিঃসন্দেহে", "একথা অনস্বীকার্য", "ঘুরপাক খাচ্ছে", "চিন্তার রেখা", "এটাই আজকের বাস্তবতা, মানতেই হবে", "কমফোর্ট জোন" — এই ধরনের ক্লিশে এআই বাক্য একদমই লিখবে না।
    - লেখার ভেতর কোনো লম্বা ড্যাশ (— বা –) দেবে না। শুরুতে কোনো তারিখ দেবে না।
    - 'বিএনপি' বা সাধারণ শব্দের মাঝখানে কোনো '/' চিহ্ন দেবে না। শুধু চরম সহিংস শব্দ (যেমন: হ/ত্যা, খু/ন, চাঁ/দাবাজি) থাকলে '/' দেবে।

    ✅ আউটপুট ফরম্যাট (হুবহু নিচের ৬টি অংশে উত্তর দেবে, লাইনের শুরুতে ইংরেজি কিউওয়ার্ডগুলো ঠিক রাখবে):
    KICKER: [ফটোকার্ডের একদম উপরে দেওয়ার জন্য ২-৩ শব্দের বাংলা ক্যাটাগরি]
    HEADLINE_MAIN: [ফটোকার্ডের মূল বাংলা শিরোনামের প্রথম অংশ - ৩ থেকে ৫ শব্দ]
    HEADLINE_HIGHLIGHT: [ফটোকার্ডের বাংলা শিরোনামের সবচেয়ে আকর্ষণীয় শেষ অংশ - ২ থেকে ৪ শব্দ]
    SUBTEXT: [ফটোকার্ডের নিচে দেওয়ার জন্য ৮ থেকে ১২ শব্দের এক লাইনের বাংলা সারাংশ]
    IMAGE_QUERY: [গুগল/বিং থেকে এই পোস্টের সাথে সম্পর্কিত আসল ছবি খুঁজে বের করার জন্য ইংরেজিতে সুনির্দিষ্ট নাম বা বিষয়। যেমন: নির্বাচন নিয়ে হলে 'Bangladesh Election Commission Dhaka', ডোনাল্ড ট্রাম্প হলে 'Donald Trump', মির্জা ফখরুল হলে 'Mirza Fakhrul Islam Alamgir', ডা. শফিকুর রহমান হলে 'Shafiqur Rahman Jamaat', ইসলামিক হলে 'Mosque Quran aesthetic']
    POST: [মূল ফেসবুক পোস্ট - ৩টি ছোট ও আলাদা প্যারাগ্রাফে, প্রতিটি প্যারার মাঝে একটি খালি লাইন থাকবে]
    """
    
    raw_text = call_ai_unstoppable(prompt)
    
    kicker = cat_type
    h_main = "দৃষ্টিকোণ বিশ্লেষণ"
    h_high = "আমাদের ভাবনা"
    subtext = "সত্য ও ইনসাফের পথে আমাদের নিয়মিত আয়োজন।"
    img_query = raw_news_title if raw_news_title else "Bangladesh Dhaka landmark"
    post_body = raw_text
    
    try:
        if "KICKER:" in raw_text and "POST:" in raw_text:
            kicker = raw_text.split("KICKER:")[1].split("HEADLINE_MAIN:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            h_main = raw_text.split("HEADLINE_MAIN:")[1].split("HEADLINE_HIGHLIGHT:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            h_high = raw_text.split("HEADLINE_HIGHLIGHT:")[1].split("SUBTEXT:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            if "IMAGE_QUERY:" in raw_text:
                subtext = raw_text.split("SUBTEXT:")[1].split("IMAGE_QUERY:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
                img_query = raw_text.split("IMAGE_QUERY:")[1].split("POST:")[0].strip().replace("*", "").replace('"', '').replace("\n", " ")
            else:
                subtext = raw_text.split("SUBTEXT:")[1].split("POST:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            post_body = format_and_clean_post(raw_text.split("POST:")[1].strip())
        else:
            post_body = format_and_clean_post(raw_text)
    except Exception as e:
        print(f"Parse warning: {e}")
        post_body = format_and_clean_post(raw_text)
        
    return is_text_only, design_idx, kicker, h_main, h_high, subtext, img_query, news_link, post_body

# ================= ১০. প্রাসঙ্গিক ছবিসহ ১০ রকমের স্ট্যান্ডার্ড ফটোকার্ড ইঞ্জিন =================
def create_standard_photocard(design_idx, kicker, h_main, h_high, subtext, img_query, news_link=""):
    bn_date = get_bangla_date()
    img_b64 = fetch_relevant_image_base64(img_query, news_link)
    
    themes = [
        {"bg": "#0b0f19", "panel": "#151d2e", "accent": "#ffcc00", "badge": "#e6192e", "b_txt": "#ffffff", "layout": "top_banner"},
        {"bg": "#140508", "panel": "#290a11", "accent": "#ffbe0b", "badge": "#ffbe0b", "b_txt": "#000000", "layout": "split_right"},
        {"bg": "#061712", "panel": "#0d2e24", "accent": "#00f5d4", "badge": "#10b981", "b_txt": "#000000", "layout": "framed_left"},
        {"bg": "#120924", "panel": "#211142", "accent": "#ff9e00", "badge": "#ff0055", "b_txt": "#ffffff", "layout": "overlay_hero"},
        {"bg": "#111111", "panel": "#22201b", "accent": "#fbbf24", "badge": "#fbbf24", "b_txt": "#000000", "layout": "top_banner"},
        {"bg": "#081c24", "panel": "#103240", "accent": "#38bdf8", "badge": "#f97316", "b_txt": "#ffffff", "layout": "split_right"},
        {"bg": "#1f0812", "panel": "#381022", "accent": "#f43f5e", "badge": "#facc15", "b_txt": "#000000", "layout": "framed_left"},
        {"bg": "#0f172a", "panel": "#1e293b", "accent": "#ff5722", "badge": "#38bdf8", "b_txt": "#000000", "layout": "overlay_hero"},
        {"bg": "#18181b", "panel": "#27272a", "accent": "#a3e635", "badge": "#ef4444", "b_txt": "#ffffff", "layout": "top_banner"},
        {"bg": "#1c1309", "panel": "#302110", "accent": "#f59e0b", "badge": "#ffffff", "b_txt": "#000000", "layout": "split_right"}
    ]
    t = themes[(design_idx - 1) % 10]
    layout = t["layout"] if img_b64 else "no_photo"

    if layout == "top_banner":
        stage_html = f"""
        <div style="width:100%; height:440px; border-radius:22px; overflow:hidden; position:relative; border:3px solid {t['accent']}; box-shadow:0 15px 40px rgba(0,0,0,0.6);">
            <img src="{img_b64}" onerror="this.style.display='none'" style="width:100%; height:100%; object-fit:cover; object-position:center top;" />
            <div style="position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.1) 45%, {t['panel']} 100%);"></div>
            <div style="position:absolute; top:22px; left:22px; background:{t['badge']}; color:{t['b_txt']}; font-size:26px; font-weight:700; padding:8px 26px; border-radius:8px;">■ {kicker}</div>
            <div style="position:absolute; top:22px; right:22px; background:rgba(0,0,0,0.75); color:#fff; font-size:24px; font-weight:600; padding:8px 22px; border-radius:8px;">{bn_date}</div>
        </div>
        <div style="background:{t['panel']}; border-left:14px solid {t['accent']}; border-radius:0 22px 22px 0; padding:38px 45px; box-shadow:0 20px 50px rgba(0,0,0,0.5);">
            <div style="color:#ffffff; font-size:54px; font-weight:700; line-height:1.28;">{h_main}</div>
            <div style="color:{t['accent']}; font-size:60px; font-weight:700; line-height:1.25; margin-top:6px;">{h_high}</div>
            <div style="color:#e2e8f0; font-size:28px; margin-top:20px; padding-top:16px; border-top:2px dashed rgba(255,255,255,0.2); line-height:1.4;">{subtext}</div>
        </div>
        """
    elif layout == "split_right":
        stage_html = f"""
        <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(0,0,0,0.45); padding:20px 35px; border-radius:16px; border:1px solid rgba(255,255,255,0.12);">
            <div style="background:{t['badge']}; color:{t['b_txt']}; font-size:28px; font-weight:700; padding:8px 28px; border-radius:8px;">■ {kicker}</div>
            <div style="color:#ffffff; font-size:26px; font-weight:600;">{bn_date}</div>
        </div>
        <div style="display:flex; gap:35px; align-items:stretch; height:640px; background:{t['panel']}; border:2px solid rgba(255,255,255,0.12); border-radius:26px; padding:42px; box-shadow:0 25px 60px rgba(0,0,0,0.6);">
            <div style="flex:1.2; display:flex; flex-direction:column; justify-content:center; border-left:12px solid {t['accent']}; padding-left:32px;">
                <div style="color:#ffffff; font-size:52px; font-weight:700; line-height:1.3;">{h_main}</div>
                <div style="color:{t['accent']}; font-size:58px; font-weight:700; line-height:1.28; margin-top:12px;">{h_high}</div>
                <div style="color:#cbd5e1; font-size:28px; margin-top:28px; padding-top:22px; border-top:2px dashed rgba(255,255,255,0.2); line-height:1.42;">{subtext}</div>
            </div>
            <div style="flex:1; border-radius:20px; overflow:hidden; border:4px solid {t['accent']}; position:relative; box-shadow:0 15px 35px rgba(0,0,0,0.5);">
                <img src="{img_b64}" onerror="this.style.display='none'" style="width:100%; height:100%; object-fit:cover; object-position:center;" />
            </div>
        </div>
        """
    elif layout == "framed_left":
        stage_html = f"""
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <div style="background:{t['badge']}; color:{t['b_txt']}; font-size:28px; font-weight:700; padding:10px 30px; border-radius:50px;">● {kicker}</div>
            <div style="color:{t['accent']}; font-size:27px; font-weight:700;">{bn_date}</div>
        </div>
        <div style="background:{t['panel']}; border:3px solid {t['accent']}; border-radius:26px; overflow:hidden; box-shadow:0 25px 60px rgba(0,0,0,0.65);">
            <div style="display:flex; align-items:center; gap:38px; padding:45px;">
                <img src="{img_b64}" onerror="this.style.display='none'" style="width:330px; height:330px; object-fit:cover; border-radius:22px; border:4px solid #ffffff; flex-shrink:0;" />
                <div>
                    <div style="color:#ffffff; font-size:52px; font-weight:700; line-height:1.3;">{h_main}</div>
                    <div style="color:{t['accent']}; font-size:58px; font-weight:700; line-height:1.26; margin-top:10px;">{h_high}</div>
                </div>
            </div>
            <div style="background:rgba(0,0,0,0.45); padding:26px 45px; color:#f1f5f9; font-size:29px; border-top:1px solid rgba(255,255,255,0.15);">
                <span style="color:{t['accent']}; font-weight:700;">প্রেক্ষাপট:</span> {subtext}
            </div>
        </div>
        """
    elif layout == "overlay_hero":
        stage_html = f"""
        <div style="width:100%; height:760px; border-radius:26px; overflow:hidden; position:relative; border:3px solid {t['accent']}; box-shadow:0 25px 60px rgba(0,0,0,0.7);">
            <img src="{img_b64}" onerror="this.style.display='none'" style="width:100%; height:100%; object-fit:cover; object-position:center;" />
            <div style="position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.25) 0%, rgba(0,0,0,0.85) 60%, #05070b 100%);"></div>
            <div style="position:absolute; top:30px; left:30px; right:30px; display:flex; justify-content:space-between; align-items:center;">
                <div style="background:{t['badge']}; color:{t['b_txt']}; font-size:28px; font-weight:700; padding:8px 28px; border-radius:8px;">■ {kicker}</div>
                <div style="background:rgba(0,0,0,0.7); color:#fff; font-size:25px; font-weight:600; padding:8px 24px; border-radius:8px;">{bn_date}</div>
            </div>
            <div style="position:absolute; bottom:40px; left:45px; right:45px;">
                <div style="color:#ffffff; font-size:58px; font-weight:700; line-height:1.28; text-shadow:0 4px 15px rgba(0,0,0,0.9);">{h_main}</div>
                <div style="color:{t['accent']}; font-size:64px; font-weight:700; line-height:1.25; margin-top:8px; text-shadow:0 4px 15px rgba(0,0,0,0.9);">{h_high}</div>
                <div style="color:#e2e8f0; font-size:29px; margin-top:22px; padding-top:18px; border-top:2px solid {t['accent']}; line-height:1.4;">{subtext}</div>
            </div>
        </div>
        """
    else:
        stage_html = f"""
        <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(0,0,0,0.4); padding:22px 35px; border-radius:16px; border:1px solid rgba(255,255,255,0.14);">
            <div style="background:{t['badge']}; color:{t['b_txt']}; font-size:29px; font-weight:700; padding:8px 30px; border-radius:8px;">■ {kicker}</div>
            <div style="color:#ffffff; font-size:27px; font-weight:600;">{bn_date}</div>
        </div>
        <div style="background:{t['panel']}; border:2px solid rgba(255,255,255,0.15); border-left:16px solid {t['accent']}; border-radius:0 28px 28px 0; padding:60px; box-shadow:0 30px 60px rgba(0,0,0,0.55);">
            <div style="color:#ffffff; font-size:64px; font-weight:700; line-height:1.3;">{h_main}</div>
            <div style="color:{t['accent']}; font-size:70px; font-weight:700; line-height:1.25; margin-top:12px;">{h_high}</div>
            <div style="margin-top:36px; padding-top:26px; border-top:2px dashed rgba(255,255,255,0.22); color:#e2e8f0; font-size:32px; line-height:1.45;">
                <span style="color:{t['accent']}; font-weight:700;">মূল কথা:</span> {subtext}
            </div>
        </div>
        """

    html = f"""<!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px; height: 1080px;
                background: radial-gradient(circle at 80% 15%, {t['panel']} 0%, {t['bg']} 85%);
                font-family: 'Hind Siliguri', sans-serif;
                display: flex; flex-direction: column; justify-content: space-between;
                position: relative; overflow: hidden;
            }}
            .grid-bg {{
                position: absolute; inset: 0;
                background-image: radial-gradient(rgba(255,255,255,0.1) 1.5px, transparent 1.5px);
                background-size: 32px 32px; opacity: 0.4; z-index: 1;
            }}
            .top-bar {{ width: 100%; height: 16px; background: linear-gradient(90deg, {t['badge']}, {t['accent']}); z-index: 5; }}
            .main-wrap {{ position: relative; z-index: 3; flex: 1; padding: 42px 60px 32px 60px; display: flex; flex-direction: column; justify-content: space-between; }}
            .footer-bar {{
                position: relative; z-index: 5;
                background: #05070b; border-top: 3px solid {t['accent']};
                padding: 26px 60px; display: flex; justify-content: space-between; align-items: center;
            }}
            .brand-left {{ display: flex; align-items: center; gap: 20px; }}
            .logo {{
                width: 66px; height: 66px; background: {t['accent']}; color: #000;
                font-size: 42px; font-weight: 700; border-radius: 14px;
                display: flex; align-items: center; justify-content: center;
            }}
            .b-title {{ color: #ffffff; font-size: 40px; font-weight: 700; line-height: 1.1; }}
            .b-sub {{ color: #94a3b8; font-size: 22px; margin-top: 4px; }}
            .pill {{
                background: rgba(255,255,255,0.08); border: 1.5px solid {t['accent']};
                color: {t['accent']}; padding: 10px 28px; border-radius: 50px;
                font-size: 24px; font-weight: 700;
            }}
        </style>
    </head>
    <body>
        <div class="top-bar"></div>
        <div class="grid-bg"></div>
        <div class="main-wrap">
            {stage_html}
        </div>
        <div class="footer-bar">
            <div class="brand-left">
                <div class="logo">দৃ</div>
                <div>
                    <div class="b-title">দৃষ্টিকোণ <span style="color:{t['accent']};font-size:28px;">| Drishtykon</span></div>
                    <div class="b-sub">সত্য ও ইনসাফের পক্ষে আপসহীন বিশ্লেষণ</div>
                </div>
            </div>
            <div class="pill">জনতার কাঠগড়া</div>
        </div>
    </body>
    </html>"""

    output_path = "news_photocard.jpg"
    with sync_playwright() as p_pw:
        browser = p_pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"])
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(html, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2000)
        page.screenshot(path=output_path, type="jpeg", quality=95)
        browser.close()
    return output_path

# ================= ১১. ফেসবুকে পাবলিশ করা =================
def publish_to_facebook(content, image_path, is_text_only):
    if is_text_only:
        url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/feed"
        payload = {'message': content, 'access_token': FB_ACCESS_TOKEN}
        response = requests.post(url, data=payload, timeout=30)
    else:
        url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/photos"
        with open(image_path, "rb") as img_file:
            payload = {'caption': content, 'access_token': FB_ACCESS_TOKEN}
            files = {'source': img_file}
            response = requests.post(url, data=payload, files=files, timeout=45)
            
    result = response.json()
    if response.status_code == 200:
        print(f"আলহামদুলিল্লাহ! সফলভাবে পোস্ট হয়েছে! Post ID: {result.get('id')}")
    else:
        raise RuntimeError(f"ফেসবুক পোস্ট এরর: {result}")

# ================= ১২. মূল এক্সিকিউশন =================
if __name__ == "__main__":
    is_text_only, design_idx, kicker, h_main, h_high, subtext, img_query, news_link, post_text = generate_dynamic_post()
    
    post_mode = "টেক্সট অনলি (ফটো ছাড়া)" if is_text_only else f"ছবিসহ ফটোকার্ড (ডিজাইন #{design_idx} | সার্চ: {img_query})"
    print(f"\n[পোস্টের ধরন]: {post_mode}")
    print(f"\n--- তৈরি হওয়া পোস্ট ---\n{post_text}\n----------------------\n")
    
    if is_text_only:
        publish_to_facebook(post_text, None, True)
    else:
        photocard_path = create_standard_photocard(design_idx, kicker, h_main, h_high, subtext, img_query, news_link)
        publish_to_facebook(post_text, photocard_path, False)
