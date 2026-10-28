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

# ================= ১. কনফিগারেশন (আপনার কি এবং টোকেন বসানো আছে) =================
GEMINI_API_KEY = "AQ.Ab8RN6Kc487wU_gLhaul88LYB4-qu_nLyEIIcCH2fp6IUF03AQ"
FB_PAGE_ID = "1016136271582008"
FB_ACCESS_TOKEN = "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"

TOPICS_FILE = "topics.txt"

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

# ================= ৩. আজকের সর্বশেষ রাজনৈতিক খবর (স্থান, কাল ও পাত্রসহ) সংগ্রহ =================
def fetch_latest_bd_politics_news():
    queries = [
        "বিএনপি বক্তব্য OR বিবৃতি OR সমাবেশ",
        "জামায়াতে ইসলামী ডা. শফিকুর রহমান বক্তব্য",
        "জাতীয় নাগরিক পার্টি এনসিপি বক্তব্য",
        "বাংলাদেশ রাজনীতি সমসাময়িক"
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
                pub_elem = item.find('pubDate')
                
                title = title_elem.text.rsplit(' - ', 1)[0] if (title_elem is not None and title_elem.text) else ""
                
                # এইচটিএমএল ট্যাগ সরিয়ে ভেতরের মূল অংশ নেওয়া (যাতে কে, কোথায়, কবে বলেছে তা পাওয়া যায়)
                desc = ""
                if desc_elem is not None and desc_elem.text:
                    desc = re.sub('<[^<]+?>', ' ', desc_elem.text)
                    desc = " ".join(desc.split())
                    
                pub_date = pub_elem.text[:16] if (pub_elem is not None and pub_elem.text) else "আজ"
                
                if title:
                    news_items.append(f"শিরোনাম: {title} | সময়: {pub_date} | বিস্তারিত: {desc}")
    except Exception as e:
        print(f"লাইভ নিউজ আনতে সমস্যা হয়েছে (বিকল্প টপিক ব্যবহার করা হবে): {e}")
        
    return news_items

# ================= ৪. ফাইল থেকে টপিক রিড করা =================
def get_saved_topic():
    if not os.path.exists(TOPICS_FILE):
        return "নতুন বাংলাদেশ বিনির্মাণ ও ইনসাফ কায়েমে দেশপ্রেমিক শক্তির ঐক্যবদ্ধ অবস্থান"
    with open(TOPICS_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]
    if not lines:
        return "পুরনো দখলদারিত্বের রাজনীতি বনাম ছাত্র-জনতার কাঙ্ক্ষিত রাষ্ট্র সংস্কার"
        
    current_line = lines[0]
    with open(TOPICS_FILE, "w", encoding="utf-8") as file:
        for line in lines[1:]:
            file.write(line + "\n")
            
    if "|" in current_line:
        return current_line.split("|")[0].strip()
    return current_line

# ================= ৫. জেমিনি এপিআই কল (অটো রিট্রাই) =================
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

# ================= ৬. পাইথন লেভেলে এআই শব্দ ও প্যাটার্ন ক্লিনার =================
def clean_ai_patterns(text):
    # যেকোনো লম্বা ড্যাশ (em-dash / en-dash) সম্পূর্ণ মুছে কমা বা দাড়ি দেওয়া
    text = text.replace("—", ", ").replace("–", ", ").replace(" - ", ", ")
    
    # এআই যদি ভুল করেও "কি কেবল... নাকি..." জাতীয় বাক্য লেখে তবে সেই বাক্যটি মুছে ফেলা
    sentences = re.split(r'(?<=[।?!])\s+', text)
    cleaned_sentences = []
    
    banned_fragments = [
        "ঘুরপাক খাচ্ছে",
        "চাপা ক্ষোভের প্রতিচ্ছবি",
        "চিন্তার রেখা ফুটে ওঠে",
        "সুস্পষ্ট লক্ষণ",
        "ভবিষ্যতের পথনির্দেশ",
        "নতুন দিগন্ত",
        "একথা অনস্বীকার্য",
        "নিঃসন্দেহে বলা যায়"
    ]
    
    for s in sentences:
        # "কি কেবল/শুধু ... নাকি" প্যাটার্ন চেক
        if re.search(r'কি\s+(কেবল|শুধু|শুধুই).*নাকি', s):
            continue
        # "নাকি সময় এসেছে" চেক
        if "নাকি সময় এসেছে" in s or "নাকি এর পেছনে" in s:
            continue
        # নিষিদ্ধ ফ্রেজ থাকলে বাদ বা পরিবর্তন
        skip = False
        for frag in banned_fragments:
            if frag in s:
                skip = True
                break
        if not skip:
            cleaned_sentences.append(s)
            
    result = " ".join(cleaned_sentences)
    # অতিরিক্ত "বরং" শব্দের ব্যবহার কমানো
    result = result.replace("নয়, বরং ", "নয়, ")
    return result.strip()

# ================= ৭. প্রাণবন্ত, তথ্যবহুল ও কাউন্টার-লজিক পোস্ট তৈরি =================
def generate_dynamic_post():
    bn_today = get_bangla_date()
    live_news = fetch_latest_bd_politics_news()
    use_live_news = (len(live_news) > 0) and (random.random() < 0.75)
    
    styles = [
        "সরাসরি কাউন্টার-লজিক: নেতা কবে, কোথায় কী বলেছেন তা সুনির্দিষ্টভাবে উল্লেখ করে তার বক্তব্যের অসারতা ও স্ববিরোধিতা ৩-৪টি তীক্ষ্ণ যুক্তিতে খণ্ডন করুন।",
        "ক্ষুরধার রাজনৈতিক বিশ্লেষণ: ঘটনা ও বক্তব্যের স্থান-কাল উল্লেখ করে একদম বাস্তববাদী ও চাঁছাছোলা ভাষায় রাজনৈতিক সমীকরণ তুলে ধরুন।",
        "মাঠের বাস্তবতা বনাম নেতাদের বুলি: একদিকে সাধারণ মানুষের ভোগান্তি ও মাঠপর্যায়ের চাঁ/দাবাজি, অন্যদিকে নেতাদের কাণ্ডজ্ঞানহীন বক্তব্যের বৈপরীত্য সরাসরি আঘাত করে লিখুন।",
        "তুলনামূলক ব্যবচ্ছেদ: সাম্প্রতিক বক্তব্যের সূত্র ধরে পুরনো দ/খলদারিত্বের রাজনীতির সাথে জামায়াতে ইসলামী ও এনসিপির গঠনমূলক রাজনীতির পার্থক্য তুলে ধরুন।"
    ]
    chosen_style = random.choice(styles)
    
    if use_live_news:
        news_context = "\n".join([f"- {h}" for h in live_news])
        source_instruction = f"""
        আজকের তারিখ: {bn_today}
        আজকের সর্বশেষ রাজনৈতিক খবরসমূহ (শিরোনাম ও বিস্তারিত):
        {news_context}
        
        নির্দেশনা: উপরের খবরগুলো থেকে সবচেয়ে গুরুত্বপূর্ণ খবরটি বেছে নাও। পোস্টের ভেতর অবশ্যই সুনির্দিষ্টভাবে উল্লেখ করবে **কে (কোন নেতা), কবে (আজ/গতকাল/তারিখ), কোথায় (কোন সভায়, কোন জেলায় বা কোন অনুষ্ঠানে)** কথাটি বলেছেন। যদি বিএ/নপি নেতাদের কোনো অযাচিত বক্তব্য থাকে, তবে তার কড়া ও যুক্তিসঙ্গত কাউন্টার দাও। আর যদি জামায়াতে ইসলামী (যেমন ডা. শফিকুর রহমান) বা এনসিপির নেতাদের বক্তব্য হয়, তবে তারা কোথায় কী বলেছেন তা উল্লেখ করে তাদের যৌক্তিক অবস্থানকে জোরালো সমর্থন দাও।
        """
    else:
        saved_topic = get_saved_topic()
        source_instruction = f"আজকের তারিখ: {bn_today}\nনির্ধারিত বিষয়: {saved_topic}\nএই বিষয়ের ওপর সাম্প্রতিক রাজনৈতিক প্রেক্ষাপট ও বাস্তব উদাহরণ টেনে ক্ষুরধার বিশ্লেষণ লেখো।"

    prompt = f"""
    {source_instruction}
    
    আজকের লেখার ফরম্যাট: {chosen_style}
    
    কঠোরতম নিয়মাবলী (এআই-এর যান্ত্রিক ভাষা সম্পূর্ণ নিষিদ্ধ):
    ১. আউটপুট অবশ্যই নিচের ৩টি অংশে দেবে:
       BADGE: [২-৩ শব্দের ক্যাটাগরি, যেমন: কড়া জবাব / রাজনৈতিক ব্যবচ্ছেদ / জনতার কাঠগড়া / সমসাময়িক বিশ্লেষণ]
       HEADLINE: [ফটোকার্ডে দেওয়ার জন্য ৪ থেকে ৭ শব্দের অত্যন্ত আকর্ষণীয়, তীক্ষ্ণ ও পাঞ্চি একটি শিরোনাম। শিরোনামে কোনো '/' চিহ্ন দেবে না]
       POST: [মূল ফেসবুক পোস্ট]
    
    ২. স্থান-কাল-পাত্র উল্লেখ: লেখার শুরুতেই বা প্রথম অনুচ্ছেদে কে, কবে, কোথায় বা কোন অনুষ্ঠানে বক্তব্যটি দিয়েছেন তা সুনির্দিষ্টভাবে উল্লেখ করে সরাসরি মূল আলোচনায় ঢুকবে। এতে লেখাটি প্রামাণ্য ও প্রাণবন্ত হবে।
    
    ৩. নিষিদ্ধ এআই বাক্য কাঠামো (এগুলো ভুলেও লেখা যাবে না):
       - "এটি শুধু X নয়, বরং Y" বা "কেবল অতীতের পুনরাবৃত্তি নয়, এটি ভবিষ্যতের পথনির্দেশ" — এই ধরনের তুলনামূলক বাক্য একদমই লিখবে না। "বরং" শব্দটি ব্যবহারই করবে না।
       - "আজকের খবরগুলো শুধু কয়েকটি শিরোনাম নয়, দেশের গভীর ক্ষত আর জনগণের চাপা ক্ষোভের প্রতিচ্ছবি" — এমন নাটকীয় ও কৃত্রিম লাইন দিয়ে লেখা শুরু করবে না।
       - "এই ব্যর্থতা কি কেবল..., নাকি...?" অথবা "নাকি সময় এসেছে...?" — এই ধরনের প্রশ্নবোধক বাক্য সম্পূর্ণ নিষিদ্ধ।
       - "ঘুরপাক খাচ্ছে", "কপালে চিন্তার রেখা ফুটে ওঠে", "সুস্পষ্ট লক্ষণ", "নতুন দিগন্ত", "একথা অনস্বীকার্য যে" — এই শব্দগুলো একদমই ব্যবহার করবে না।
       - লেখার ভেতর কোনো হাইফেন বা লম্বা ড্যাশ (— বা –) ব্যবহার করা যাবে না।
    
    ৪. লেখার টোন: বাংলাদেশের একজন অভিজ্ঞ রাজনৈতিক কলামিস্ট বা সচেতন নাগরিক ফেসবুকে যেভাবে সরাসরি, স্পষ্ট এবং আক্রমণাত্মক ভাষায় স্ট্যাটাস দেন, ঠিক সেভাবে ঝরঝরে ও স্বাভাবিক বাংলায় লিখবে।
    
    ৫. শুধুমাত্র মূল POST অংশে যেসব শব্দ ফেসবুক অ্যালগরিদম রেস্ট্রিক্ট করতে পারে, সেগুলোর মাঝখানে '/' চিহ্ন দেবে (যেমন: বিএ/নপি, সং/ঘর্ষ, চাঁ/দাবাজি, দ/খল, দু/র্নীতি, স/ন্ত্রাস, হ/ত্যা, মা/মলা, হা/মলা)। কিন্তু HEADLINE-এ কোনো '/' চিহ্ন দেবে না।
    
    ৬. লেখার শেষে জোড়াতালি দেওয়া ক্লিশে প্রশ্ন ("নাকি সময় এসেছে বিষদাঁত উপড়ে ফেলার?" বা "মতামত জানান") না লিখে, একটি শক্তিশালী ও বাস্তবসম্মত মন্তব্য বা সরাসরি প্রশ্ন দিয়ে শেষ করবে। কোনো হ্যাশট্যাগ দেবে না।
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
            post_body = clean_ai_patterns(post_part)
        else:
            post_body = clean_ai_patterns(raw_text)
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
        print(f"আলহামদুলিল্লাহ! নতুন ফটোকার্ড ও লাইভ নিউজ বিশ্লেষণসহ পোস্ট হয়েছে! Post ID: {result.get('id')}")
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
