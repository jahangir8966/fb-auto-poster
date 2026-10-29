import os
import re
import time
import random
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
import requests
from playwright.sync_api import sync_playwright
from google import genai

# ================= ১. কনফিগারেশন =================
GEMINI_API_KEY = "AQ.Ab8RN6Kc487wU_gLhaul88LYB4-qu_nLyEIIcCH2fp6IUF03AQ"
FB_PAGE_ID = "1016136271582008"
FB_ACCESS_TOKEN = "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"

TOPICS_FILE = "topics.txt"

# ================= ২. বাংলা তারিখ তৈরি করা (শুধু ফটোকার্ডের জন্য) =================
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

# ================= ৩. আজকের সর্বশেষ রাজনৈতিক খবর সংগ্রহ =================
def fetch_latest_bd_politics_news():
    queries = [
        "বিএনপি মির্জা ফখরুল OR রিজভী OR গয়েশ্বর বক্তব্য",
        "বিএনপি চাঁদাবাজি OR দখল OR বহিষ্কার",
        "জামায়াতে ইসলামী ডা. শফিকুর রহমান OR গোলাম পরওয়ার",
        "জাতীয় নাগরিক পার্টি এনসিপি নাহিদ OR হাসনাত OR সারজিস",
        "বাংলাদেশ রাজনীতি সংস্কার OR নির্বাচন"
    ]
    selected_query = random.choice(queries)
    encoded_q = urllib.parse.quote(selected_query)
    rss_url = f"https://news.google.com/rss/search?q={encoded_q}+when:1d&hl=bn&gl=BD&ceid=BD:bn"
    
    news_items = []
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        resp = requests.get(rss_url, headers=headers, timeout=15)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            for item in root.findall('.//item')[:6]:
                title_elem = item.find('title')
                desc_elem = item.find('description')
                
                # পত্রিকার নাম বাদ দিয়ে শুধু মূল শিরোনাম নেওয়া
                title = title_elem.text.rsplit(' - ', 1)[0] if (title_elem is not None and title_elem.text) else ""
                
                desc = ""
                if desc_elem is not None and desc_elem.text:
                    desc = re.sub('<[^<]+?>', ' ', desc_elem.text)
                    desc = " ".join(desc.split())
                    # বর্ণনা থেকেও পত্রিকার নাম বা অতিরিক্ত সোর্স পরিষ্কার করা
                    desc = desc.rsplit(' - ', 1)[0]
                
                if title:
                    news_items.append(f"ঘটনা: {title} (প্রেক্ষাপট: {desc})")
    except Exception as e:
        print(f"লাইভ নিউজ আনতে সমস্যা হয়েছে: {e}")
        
    return news_items

# ================= ৪. ফাইল থেকে র‍্যান্ডম টপিক নেওয়া =================
def get_saved_topic():
    if not os.path.exists(TOPICS_FILE):
        return "নতুন বাংলাদেশ বিনির্মাণ ও ইনসাফ কায়েমে দেশপ্রেমিক শক্তির ঐক্যবদ্ধ অবস্থান"
    with open(TOPICS_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]
    if not lines:
        return "পুরনো দখলদারিত্বের রাজনীতি বনাম ছাত্র-জনতার কাঙ্ক্ষিত রাষ্ট্র সংস্কার"
        
    chosen_line = random.choice(lines)
    if "|" in chosen_line:
        return chosen_line.split("|")[0].strip()
    return chosen_line

# ================= ৫. জেমিনি এপিআই কল =================
def call_gemini_safely(prompt):
    client = genai.Client(api_key=GEMINI_API_KEY)
    models_to_try = ['gemini-2.5-flash', 'gemini-2.0-flash']
    
    for model_name in models_to_try:
        for attempt in range(3):
            try:
                response = client.models.generate_content(
                    model=model_name,
                    contents=prompt,
                )
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                print(f"[{model_name}] চেষ্টা {attempt+1} ব্যর্থ হয়েছে: {e}")
                time.sleep(5)
    raise RuntimeError("জেমিনি সার্ভার থেকে উত্তর পাওয়া যায়নি।")

# ================= ৬. প্যারাগ্রাফ ও শুরুর তারিখ ক্লিনার =================
def format_and_clean_post(text):
    # লম্বা ড্যাশ মুছে ফেলা
    text = text.replace("—", ", ").replace("–", ", ")
    
    # শুরুতে যদি এআই ভুল করেও "আজ ২৯ অক্টোবর, ২০২৬।" বা "২৯ অক্টোবর তারিখে প্রকাশিত খবরে," দেয় তা কেটে ফেলা
    text = re.sub(r'^(আজ\s+)?[০-৯]{1,2}(ই|শে|রা|ঠা|এ)?\s+[অ-হড়ঢ়য়ংঁ]+\s*,?\s*[০-৯]{4}\s*(সালের|তারিখের|তারিখে)?\s*(প্রকাশিত\s*)?(খবর\s*অনুযায়ী|খবরে)?[।,:\-\s]*', '', text.strip())
    
    # কৃত্রিম ও সাংবাদিকসুলভ নিরপেক্ষ শব্দ রিপ্লেস করা
    replacements = {
        "করেননি, বরং ": "করেননি, একইসাথে ",
        "নয়, বরং ": "নয়, ",
        "বরং ": "",
        "নিঃসন্দেহে ": "",
        "একথা অনস্বীকার্য যে, ": "",
        "একথা অনস্বীকার্য যে ": "",
        "সুস্পষ্ট লক্ষণ": "বাস্তব চিত্র",
        "অপরিহার্য পূর্বশর্ত": "প্রধান দাবি",
        "আলোচনার কেন্দ্রবিন্দুতে আসে।": "নিয়ে তোলপাড় শুরু হয়েছে।",
        "জনমনে ব্যাপক উদ্বেগ তৈরি করেছে।": "সাধারণ মানুষকে ক্ষুব্ধ করে তুলেছে।",
        "এক গভীর আলোচনার জন্ম দিয়েছে।": "আমাদের সামনে বড় প্রশ্ন দাঁড় করিয়েছে।"
    }
    for old_w, new_w in replacements.items():
        text = text.replace(old_w, new_w)
        
    # কোনো সংখ্যা (১., ২., ৩.) থাকলে নতুন প্যারাগ্রাফে নামানো
    text = re.sub(r'(?<!\n)\s*([১-৯]\.)\s*', r'\n\n\1 ', text)
    
    raw_paragraphs = [p.strip() for p in re.split(r'\n+', text) if p.strip()]
    final_paragraphs = []
    
    banned_phrases = [
        "ঘুরপাক খাচ্ছে", "চাপা ক্ষোভের প্রতিচ্ছবি", "চিন্তার রেখা ফুটে ওঠে", 
        "নতুন দিগন্ত", "সংবাদ পরিবেশন করে", "প্রকাশিত খবরে", "খবর অনুযায়ী"
    ]
    
    for para in raw_paragraphs:
        sentences = re.split(r'(?<=[।?!])\s+', para)
        valid_sentences = []
        for s in sentences:
            if re.search(r'কি\s+(কেবল|শুধু|শুধুই).*নাকি', s):
                continue
            if "নাকি সময় এসেছে" in s or "নাকি এর পেছনে" in s:
                continue
            if any(bp in s for bp in banned_phrases):
                continue
            valid_sentences.append(s.strip())
            
        if valid_sentences:
            final_paragraphs.append(" ".join(valid_sentences))
            
    return "\n\n".join(final_paragraphs)

# ================= ৭. আকর্ষণীয় হুক ও মানুষের ভাষায় পোস্ট তৈরি =================
def generate_dynamic_post():
    live_news = fetch_latest_bd_politics_news()
    use_live_news = (len(live_news) > 0) and (random.random() < 0.75)
    
    # ৬ ধরনের ভিন্ন ভিন্ন হুক (যাতে প্রতিটি পোস্টের শুরু একদম আলাদা ও আকর্ষণীয় হয়)
    hooks = [
        "হুক স্টাইল ১ (তীক্ষ্ণ প্রশ্ন দিয়ে শুরু): প্রথম বাক্যটিই হবে পাঠকের মগজে নাড়া দেওয়ার মতো একটি সরাসরি ও আক্রমণাত্মক প্রশ্ন।",
        "হুক স্টাইল ২ (তীব্র ব্যঙ্গ বা খোঁচা দিয়ে শুরু): ক্ষমতালোভী রাজনীতিবিদদের দ্বিচারিতা বা ভণ্ডামিকে চরম বিদ্রূপ বা খোঁচা মেরে প্রথম লাইনটি শুরু করুন।",
        "হুক স্টাইল ৩ (নেতার উক্তি ধরে সরাসরি কাউন্টার বা সমর্থন): আলোচিত নেতার বক্তব্যের মূল কথাটি কোটেশনে রেখে প্রথম লাইনেই সেটির পক্ষে বা বিপক্ষে কড়া মন্তব্য ছুড়ে দিন।",
        "হুক স্টাইল ৪ (সাধারণ মানুষের বাস্তব চিত্র): বাজার, রাস্তাঘাট, ক্যাম্পাস বা সাধারণ মানুষের দৈনন্দিন জীবনের চরম ভোগান্তির একটি জীবন্ত দৃশ্য দিয়ে লেখা শুরু করুন।",
        "হুক স্টাইল ৫ (ইতিহাসের আয়না ও চরম সত্য): দুই শব্দের বা এক লাইনের একটি চরম রাজনৈতিক সত্য বাক্য দিয়ে শুরু করুন, যা পাঠককে থমকে দেবে।",
        "হুক স্টাইল ৬ (সরাসরি চ্যালেঞ্জ বা হুঁশিয়ারি): চাঁ/দাবাজ বা ফ্যাসিবাদের দোসরদের সরাসরি কাঠগড়ায় দাঁড় করিয়ে প্রথম বাক্যটি শুরু করুন।"
    ]
    chosen_hook = random.choice(hooks)
    
    if use_live_news:
        news_context = "\n".join([f"- {h}" for h in live_news])
        source_instruction = f"""
        সাম্প্রতিক রাজনৈতিক প্রেক্ষাপট ও খবর:
        {news_context}
        
        নির্দেশনা: উপরের খবরগুলো থেকে সবচেয়ে গুরুত্বপূর্ণ বিষয়টি বেছে নাও। লেখার ভেতরে প্রাসঙ্গিকভাবে কে কোথায় কী বলেছেন বা কোন ঘটনার প্রেক্ষিতে কথাটি এসেছে তা উল্লেখ করবে।
        """
    else:
        saved_topic = get_saved_topic()
        source_instruction = f"নির্ধারিত বিষয়: {saved_topic}\nএই বিষয়ের ওপর বর্তমান রাজনৈতিক প্রেক্ষাপট ও বাস্তব উদাহরণ টেনে ক্ষুরধার বিশ্লেষণ লেখো।"

    prompt = f"""
    তুমি "দৃষ্টিকোণ" ফেসবুক পেজের প্রধান রাজনৈতিক বিশ্লেষক ও লেখক। তুমি কোনো রোবট বা সাধারণ সংবাদ পাঠক নও; তুমি একজন রক্ত-মাংসের দেশপ্রেমিক মানুষ।
    
    {source_instruction}
    
    আজকের লেখার শুরুর হুক (Hook): {chosen_hook}
    
    রাজনৈতিক অবস্থান ও প্রেক্ষাপট (কঠোরভাবে মনে রাখবে):
    ১. ২০২৪ সালের ৫ আগস্ট ছাত্র-জনতার গণঅভ্যুত্থানে ফ্যাসিস্ট শেখ হাসিনা ও আ/ওয়ামী লীগ সরকারের পতন হয়েছে এবং হাসিনা পালিয়ে গেছে। তাই শেখ হাসিনাকে কখনোই বর্তমান প্রধানমন্ত্রী বলবে না, বলবে "পলাতক স্বৈরাচার হাসিনা" বা "পতিত ফ্যাসিস্ট"।
    ২. জামায়াতে ইসলামী (ডা. শফিকুর রহমান, মিয়া গোলাম পরওয়ার প্রমুখ), এনসিপি (জাতীয় নাগরিক পার্টি - নাহিদ, হাসনাত, সারজিস প্রমুখ) এবং দেশপ্রেমিক ইসলামী ও ফ্যাসিবাদবিরোধী নেতাদের বক্তব্যের সাথে তুমি ১০০% একমত পোষণ করবে। তাদের বক্তব্যের কখনোই বিরোধিতা বা সমালোচনা করবে না; বরং তাদের বক্তব্যকে জোরালোভাবে সমর্থন দিয়ে সেটির পক্ষে আরও কড়া যুক্তি দাঁড় করাবে।
    ৩. বিএ/নপি নেতাদের অযাচিত বক্তব্য, ক্ষমতায় যাওয়ার অস্থিরতা, সংস্কারে বাধা দেওয়া, আ/ওয়ামী প্রীতি এবং মাঠপর্যায়ের চাঁ/দাবাজি ও দ/খলদারিত্বের বিরুদ্ধে অত্যন্ত আক্রমণাত্মক ও যুক্তিনিষ্ঠ কাউন্টার দেবে।
    
    লেখার কঠোরতম নিয়মাবলী (মানুষের মতো লেখার জন্য):
    ১. আউটপুট অবশ্যই নিচের ৩টি অংশে দেবে:
       BADGE: [২-৩ শব্দের ক্যাটাগরি, যেমন: কড়া জবাব / রাজনৈতিক ব্যবচ্ছেদ / জনতার কাঠগড়া / ভেতরের খবর]
       HEADLINE: [ফটোকার্ডে দেওয়ার জন্য ৪ থেকে ৭ শব্দের অত্যন্ত আকর্ষণীয়, তীক্ষ্ণ ও পাঞ্চি একটি শিরোনাম। শিরোনামে কোনো '/' চিহ্ন দেবে না]
       POST: [মূল ফেসবুক পোস্ট]
    
    ২. শুরুর লাইনে তারিখ ও পত্রিকার নাম সম্পূর্ণ নিষিদ্ধ:
       - "আজ ২৯ অক্টোবর, ২০২৬", "২৯ অক্টোবর তারিখে প্রকাশিত খবরে", "ঢাকা ডায়েরি জানিয়েছে যে", "দৈনিক আমার দেশ-এ প্রকাশিত" — এভাবে খবর পড়ার মতো করে কখনোই লেখা শুরু করবে না!
       - শুরুতেই পাঠককে আটকে ফেলার মতো দারুণ একটি হুক (Hook) দেবে। 
       - কোনো ঐতিহাসিক ঘটনা (যেমন: ২০০৬ সালের ২৮ অক্টোবরের লগি-বৈঠা তাণ্ডব বা ২০২৪ সালের জুলাই বিপ্লব) অথবা নেতা কবে কোথায় কোন সমাবেশে কথাটি বলেছেন, তা লেখার মাঝখানে রেফারেন্স বা প্রমাণ হিসেবে মানুষের কথার ছলে খুব স্বাভাবিকভাবে আনবে।
    
    ৩. নিজস্ব কণ্ঠস্বর ও মানবিক টোন:
       - তৃতীয় পক্ষের মতো নিরপেক্ষভাবে ("মামুনুল হকের এই বক্তব্য তার অনুসারীদের কাছে যৌক্তিক হিসেবে বিবেচিত" বা "জনমনে উদ্বেগ তৈরি করেছে") লিখবে না। 
       - এটি তোমার নিজের লেখা কলাম বা স্ট্যাটাস। তুমি নিজে যা বিশ্বাস করো, সরাসরি নিজের ভাষায় চাঁছাছোলাভাবে তা লিখবে।
    
    ৪. প্যারাগ্রাফ ও ফরম্যাট:
       - পুরো লেখাটি ৩ থেকে ৪টি ছোট ছোট প্যারাগ্রাফে বিভক্ত থাকবে। প্রতিটি প্যারাগ্রাফের মাঝখানে একটি খালি লাইন ফাঁকা রাখবে।
       - "এটি কেবল X নয়, বরং Y", "বরং", "নিঃসন্দেহে", "একথা অনস্বীকার্য যে" এবং কোনো লম্বা ড্যাশ (— বা –) ব্যবহার করবে না।
    
    ৫. শুধুমাত্র মূল POST অংশে সেনসিটিভ শব্দের মাঝখানে '/' চিহ্ন দেবে (যেমন: বিএ/নপি, আ/ওয়ামী, সং/ঘর্ষ, চাঁ/দাবাজি, দ/খল, দু/র্নীতি, স/ন্ত্রাস, হ/ত্যা, হ/ত্যাকাণ্ড, র/ক্তাক্ত, মা/রধর, অপরা/ধ, শা/স্তি, মা/মলা, হা/মলা)। কিন্তু HEADLINE-এ কোনো '/' চিহ্ন দেবে না। কোনো হ্যাশট্যাগ দেবে না।
    """
    
    raw_text = call_gemini_safely(prompt)
    
    badge = "রাজনৈতিক ব্যবচ্ছেদ"
    headline = "ক্ষমতার দম্ভ বনাম জনগণের অধিকার: রাজনীতির নতুন সমীকরণ"
    post_body = raw_text
    
    try:
        if "BADGE:" in raw_text and "HEADLINE:" in raw_text and "POST:" in raw_text:
            badge_part = raw_text.split("BADGE:")[1].split("HEADLINE:")[0].strip()
            headline_part = raw_text.split("HEADLINE:")[1].split("POST:")[0].strip()
            post_part = raw_text.split("POST:")[1].strip()
            
            badge = badge_part.replace("*", "").replace('"', '').strip()
            headline = headline_part.replace("*", "").replace('"', '').replace("/", "").strip()
            post_body = format_and_clean_post(post_part)
        else:
            post_body = format_and_clean_post(raw_text)
    except Exception as e:
        print(f"পার্সিং সমস্যা: {e}")
        
    return badge, headline, post_body

# ================= ৮. স্ট্যান্ডার্ড নিউজ পোর্টাল ফটোকার্ড তৈরি =================
def create_standard_photocard(badge_text, headline_text):
    bn_date = get_bangla_date()
    
    themes = [
        {"bg1": "#0a1118", "bg2": "#162936", "accent": "#f5b919", "badge_bg": "#d9232e", "badge_txt": "#ffffff"},
        {"bg1": "#1a090d", "bg2": "#38121c", "accent": "#ffbe0b", "badge_bg": "#ffbe0b", "badge_txt": "#111111"},
        {"bg1": "#071c15", "bg2": "#0f382a", "accent": "#00e676", "badge_bg": "#f5b919", "badge_txt": "#111111"},
        {"bg1": "#0d1326", "bg2": "#1d2b53", "accent": "#ff9f1c", "badge_bg": "#e63946", "badge_txt": "#ffffff"}
    ]
    t = random.choice(themes)
    
    html_content = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px;
                height: 1080px;
                background: radial-gradient(circle at 85% 15%, {t['bg2']} 0%, {t['bg1']} 75%);
                font-family: 'Hind Siliguri', sans-serif;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                position: relative;
                overflow: hidden;
            }}
            .top-accent-bar {{
                width: 100%;
                height: 16px;
                background: linear-gradient(90deg, {t['accent']}, {t['badge_bg']});
            }}
            .main-container {{
                flex: 1;
                padding: 65px 75px 40px 75px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                z-index: 2;
            }}
            .header-row {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                width: 100%;
            }}
            .category-badge {{
                background-color: {t['badge_bg']};
                color: {t['badge_txt']};
                font-size: 30px;
                font-weight: 700;
                padding: 10px 34px;
                border-radius: 8px;
            }}
            .date-box {{
                color: rgba(255, 255, 255, 0.9);
                font-size: 26px;
                font-weight: 500;
                background: rgba(255, 255, 255, 0.08);
                padding: 8px 24px;
                border-radius: 8px;
                border: 1px solid rgba(255, 255, 255, 0.15);
            }}
            .center-box {{
                position: relative;
                margin: auto 0;
                padding: 35px 0 35px 38px;
                border-left: 12px solid {t['accent']};
            }}
            .headline {{
                color: #ffffff;
                font-size: 64px;
                font-weight: 700;
                line-height: 1.38;
                text-shadow: 0 6px 18px rgba(0, 0, 0, 0.5);
            }}
            .highlight-bar {{
                width: 180px;
                height: 6px;
                background-color: {t['accent']};
                margin-top: 30px;
                border-radius: 3px;
            }}
            .footer-bar {{
                background: rgba(0, 0, 0, 0.45);
                border-top: 2px solid rgba(255, 255, 255, 0.1);
                padding: 32px 75px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                z-index: 2;
            }}
            .brand-left {{
                display: flex;
                align-items: center;
                gap: 20px;
            }}
            .brand-logo-box {{
                width: 68px;
                height: 68px;
                background-color: {t['accent']};
                color: #0b0b0b;
                font-size: 42px;
                font-weight: 700;
                border-radius: 14px;
                display: flex;
                align-items: center;
                justify-content: center;
            }}
            .brand-info {{
                display: flex;
                flex-direction: column;
            }}
            .brand-title {{
                color: #ffffff;
                font-size: 42px;
                font-weight: 700;
                line-height: 1.15;
            }}
            .brand-title span {{
                color: {t['accent']};
                font-size: 32px;
                font-weight: 600;
            }}
            .brand-sub {{
                color: #cccccc;
                font-size: 24px;
                margin-top: 4px;
            }}
            .social-pill {{
                background: rgba(255, 255, 255, 0.1);
                color: {t['accent']};
                padding: 12px 28px;
                border-radius: 50px;
                font-size: 25px;
                font-weight: 600;
                border: 1px solid rgba(255, 255, 255, 0.2);
            }}
        </style>
    </head>
    <body>
        <div class="top-accent-bar"></div>
        <div class="main-container">
            <div class="header-row">
                <div class="category-badge">{badge_text}</div>
                <div class="date-box">{bn_date}</div>
            </div>
            <div class="center-box">
                <div class="headline">{headline_text}</div>
                <div class="highlight-bar"></div>
            </div>
            <div></div>
        </div>
        <div class="footer-bar">
            <div class="brand-left">
                <div class="brand-logo-box">দৃ</div>
                <div class="brand-info">
                    <div class="brand-title">দৃষ্টিকোণ <span>| Drishtykon</span></div>
                    <div class="brand-sub">সত্য ও ইনসাফের পক্ষে আপসহীন বিশ্লেষণ</div>
                </div>
            </div>
            <div class="social-pill">জনতার কাঠগড়া</div>
        </div>
    </body>
    </html>
    """
    
    output_path = "news_photocard.jpg"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"])
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(html_content, wait_until="networkidle")
        page.wait_for_timeout(1500)
        page.screenshot(path=output_path, type="jpeg", quality=95)
        browser.close()
        
    return output_path

# ================= ৯. ফেসবুকে পাবলিশ করা =================
def publish_photo_to_facebook(content, image_path):
    url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_file:
        payload = {'caption': content, 'access_token': FB_ACCESS_TOKEN}
        files = {'source': img_file}
        response = requests.post(url, data=payload, files=files)
        
    result = response.json()
    if response.status_code == 200:
        print(f"আলহামদুলিল্লাহ! আকর্ষণীয় হুক ও ফটোকার্ডসহ পোস্ট হয়েছে! Post ID: {result.get('id')}")
    else:
        raise RuntimeError(f"ফেসবুকে পোস্ট করতে সমস্যা হয়েছে: {result}")

# ================= ১০. এক্সিকিউশন =================
if __name__ == "__main__":
    print("আজকের সর্বশেষ নিউজ ও টপিক বিশ্লেষণ করে পোস্ট তৈরি হচ্ছে...")
    badge, headline, post_text = generate_dynamic_post()
    
    print(f"\n[ব্যাজ]: {badge}")
    print(f"[ফটোকার্ড হেডলাইন]: {headline}")
    print("\n--- তৈরি হওয়া পোস্ট ---\n", post_text, "\n----------------------\n")
    
    print("প্রিমিয়াম বাংলা ফটোকার্ড তৈরি করা হচ্ছে...")
    photocard_path = create_standard_photocard(badge, headline)
    
    print("ফেসবুকে আপলোড করা হচ্ছে...")
    publish_photo_to_facebook(post_text, photocard_path)
