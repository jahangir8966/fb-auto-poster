import os
import random
import urllib.parse
import xml.etree.ElementTree as ET
from datetime import datetime, timedelta, timezone
import requests
from playwright.sync_api import sync_playwright
from google import genai

# ================= ১. কনফিগারেশন =================
GEMINI_API_KEY = "AQ.Ab8RN6Kc487wU_gLhaul88LYB4-qu_nLyEIIcCH2fp6IUF03AQ"
FB_PAGE_ID = "1016136271582008"  # আপনার 'দৃষ্টিকোণ' পেজের আইডি[cite: 5]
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

# ================= ৩. আজকের সর্বশেষ রাজনৈতিক খবর সংগ্রহ =================
def fetch_latest_bd_politics_news():
    queries = [
        "বিএনপি বক্তব্য OR বিবৃতি",
        "জামায়াতে ইসলামী শফিকুর রহমান",
        "জাতীয় নাগরিক পার্টি এনসিপি",
        "বাংলাদেশ রাজনীতি সমসাময়িক"
    ]
    selected_query = random.choice(queries)
    encoded_q = urllib.parse.quote(selected_query)
    rss_url = f"https://news.google.com/rss/search?q={encoded_q}+when:1d&hl=bn&gl=BD&ceid=BD:bn"
    
    headlines = []
    try:
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        resp = requests.get(rss_url, headers=headers, timeout=12)
        if resp.status_code == 200:
            root = ET.fromstring(resp.content)
            for item in root.findall('.//item')[:8]:
                title = item.find('title').text
                if title:
                    clean_t = title.rsplit(' - ', 1)[0]
                    headlines.append(clean_t)
    except Exception as e:
        print(f"লাইভ নিউজ আনতে সমস্যা হয়েছে: {e}")
        
    return headlines

# ================= ৪. ফাইল থেকে টপিক রিড করা =================
def get_saved_topic():
    if not os.path.exists(TOPICS_FILE):
        return None
    with open(TOPICS_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]
    if not lines:
        return None
        
    current_line = lines[0]
    with open(TOPICS_FILE, "w", encoding="utf-8") as file:
        for line in lines[1:]:
            file.write(line + "\n")
            
    if "|" in current_line:
        return current_line.split("|")[0].strip()
    return current_line

# ================= ৫. বৈচিত্র্যময় ও কাউন্টার-লজিক পোস্ট তৈরি =================
def generate_dynamic_post():
    client = genai.Client(api_key=GEMINI_API_KEY)
    live_news = fetch_latest_bd_politics_news()
    saved_topic = get_saved_topic()
    
    # ৭০% ক্ষেত্রে আজকের লাইভ নিউজ নিয়ে লিখবে, ৩০% ক্ষেত্রে ফাইলের টপিক নেবে
    use_live_news = (len(live_news) > 0) and (random.random() < 0.7 or not saved_topic)
    
    styles = [
        "পয়েন্ট আকারে যুক্তি খণ্ডন (Counter-Logic): নেতাদের বক্তব্যের অসারতা ৩-৪টি বুলেট পয়েন্টে বা সংক্ষিপ্ত অনুচ্ছেদে চোখে আঙুল দিয়ে দেখিয়ে দিন।",
        "ক্ষুরধার রাজনৈতিক কলাম: সরাসরি, আক্রমণাত্মক ও বিশ্লেষণধর্মী কলামের ভাষায় বাস্তবতা তুলে ধরুন।",
        "জনভোগান্তি ও বাস্তব চিত্র: সাধারণ মানুষের প্রত্যাশা এবং মাঠপর্যায়ের চাঁ/দাবাজি বা ক্ষমতার লোভের বৈপরীত্য তীব্র ভাষায় তুলে ধরুন।",
        "তুলনামূলক ব্যবচ্ছেদ: একদিকে পুরনো ঘুণে ধরা ও দ/খলদারিত্বের রাজনীতি, অন্যদিকে জামায়াতে ইসলামী ও এনসিপির গঠনমূলক ও ইনসাফভিত্তিক রাজনীতির পার্থক্য স্পষ্ট করুন।"
    ]
    chosen_style = random.choice(styles)
    
    if use_live_news:
        news_context = "\n".join([f"- {h}" for h in live_news])
        source_instruction = f"""
        আজকের সর্বশেষ রাজনৈতিক খবরসমূহ:
        {news_context}
        
        নির্দেশনা: উপরের সাম্প্রতিক খবরগুলোর মধ্য থেকে সবচেয়ে গুরুত্বপূর্ণ বিষয়টি বেছে নাও। যদি বিএ/নপি নেতাদের কোনো অযাচিত বক্তব্য বা বিবৃতি থাকে, তবে তার কড়া ও যুক্তিসঙ্গত কাউন্টার দাও। আর যদি জামায়াতে ইসলামী বা এনসিপির খবর হয়, তবে তাদের দূরদর্শী ও দেশপ্রেমিক অবস্থানকে জোরালোভাবে সমর্থন দিয়ে বিশ্লেষণ করো।
        """
    else:
        source_instruction = f"নির্ধারিত বিষয়: {saved_topic}\nএই বিষয়ের ওপর বর্তমান সময়ের প্রেক্ষাপট মিলিয়ে বিশ্লেষণ লেখো।"

    prompt = f"""
    {source_instruction}
    
    আজকের লেখার স্টাইল: {chosen_style}
    
    কঠোর নিয়মাবলী:
    ১. আউটপুট অবশ্যই নিচের ৩টি অংশে দেবে (যাতে ফটোকার্ড ও ক্যাপশন আলাদা করা যায়):
       BADGE: [২-৩ শব্দের ক্যাটাগরি, যেমন: কড়া জবাব / রাজনৈতিক ব্যবচ্ছেদ / জনতার কাঠগড়া / সমসাময়িক বিশ্লেষণ]
       HEADLINE: [ফটোকার্ডে দেওয়ার জন্য ৪ থেকে ৭ শব্দের অত্যন্ত আকর্ষণীয়, তীক্ষ্ণ ও পাঞ্চি একটি শিরোনাম। শিরোনামে কোনো '/' চিহ্ন দেবে না]
       POST: [মূল ফেসবুক পোস্ট]
    ২. মূল পোস্টের শুরুতে কোনো সালাম, সম্ভাষণ বা ভূমিকা থাকবে না। প্রথম বাক্য থেকেই সরাসরি মূল বিষয়ে আঘাত করবে।
    ৩. লেখার ভাষা হবে অত্যন্ত শক্তিশালী, আক্রমণাত্মক, নির্ভীক এবং স্ট্যান্ডার্ড মানের।
    ৪. "এটা কি শুধুই..., নাকি...?" এই ধরনের বাক্য এবং লেখার ভেতর কোনো লম্বা ড্যাশ (em dash) ব্যবহার করবে না।
    ৫. শুধুমাত্র মূল POST অংশে যেসব শব্দ ফেসবুক অ্যালগরিদম রেস্ট্রিক্ট করতে পারে, সেগুলোর মাঝখানে '/' চিহ্ন দেবে (যেমন: বিএ/নপি, সং/ঘর্ষ, চাঁ/দাবাজি, দ/খল, দু/র্নীতি, স/ন্ত্রাস, হ/ত্যা, মা/মলা, হা/মলা)। কিন্তু HEADLINE-এ কোনো '/' চিহ্ন দেবে না।
    ৬. কোনো হ্যাশট্যাগ দেবে না।
    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    raw_text = response.text.strip()
    
    badge = "রাজনৈতিক ব্যবচ্ছেদ"
    headline = "ক্ষমতার দম্ভ নাকি জনগণের মুক্তি: রাজনীতির নতুন সমীকরণ"
    post_body = raw_text
    
    try:
        if "BADGE:" in raw_text and "HEADLINE:" in raw_text and "POST:" in raw_text:
            badge_part = raw_text.split("BADGE:")[1].split("HEADLINE:")[0].strip()
            headline_part = raw_text.split("HEADLINE:")[1].split("POST:")[0].strip()
            post_part = raw_text.split("POST:")[1].strip()
            
            badge = badge_part.replace("*", "").replace('"', '')
            headline = headline_part.replace("*", "").replace('"', '').replace("/", "")
            post_body = post_part
    except Exception as e:
        print(f"পার্সিং সমস্যা: {e}")
        
    return badge, headline, post_body

# ================= ৬. স্ট্যান্ডার্ড নিউজ পোর্টাল ফটোকার্ড তৈরি =================
def create_standard_photocard(badge_text, headline_text):
    bn_date = get_bangla_date()
    
    # ৪টি প্রিমিয়াম নিউজ-গ্রেড কালার থিম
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
            /* ব্যাকগ্রাউন্ড ডেকোরেশন গ্রিড ও সার্কেল */
            .bg-circle {{
                position: absolute;
                width: 650px;
                height: 650px;
                border-radius: 50%;
                border: 2px solid rgba(255, 255, 255, 0.04);
                top: -200px;
                right: -200px;
            }}
            .bg-circle-2 {{
                position: absolute;
                width: 450px;
                height: 450px;
                border-radius: 50%;
                border: 1px dashed rgba(255, 255, 255, 0.06);
                bottom: 80px;
                left: -180px;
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
                letter-spacing: 0.5px;
                box-shadow: 0 8px 20px rgba(0,0,0,0.35);
            }}
            .date-box {{
                color: rgba(255, 255, 255, 0.85);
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
            .quote-watermark {{
                position: absolute;
                top: -85px;
                left: 20px;
                font-size: 220px;
                color: rgba(255, 255, 255, 0.05);
                font-family: Georgia, serif;
                line-height: 1;
                user-select: none;
            }}
            .headline {{
                color: #ffffff;
                font-size: 66px;
                font-weight: 700;
                line-height: 1.38;
                text-shadow: 0 6px 18px rgba(0, 0, 0, 0.5);
                position: relative;
                z-index: 3;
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
                box-shadow: 0 4px 14px rgba(0,0,0,0.4);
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
        <div class="bg-circle"></div>
        <div class="bg-circle-2"></div>
        
        <div class="main-container">
            <div class="header-row">
                <div class="category-badge">{badge_text}</div>
                <div class="date-box">{bn_date}</div>
            </div>
            
            <div class="center-box">
                <div class="quote-watermark">“</div>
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
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(html_content)
        page.wait_for_timeout(1500)
        page.screenshot(path=output_path, type="jpeg", quality=95)
        browser.close()
        
    return output_path

# ================= ৭. ফেসবুকে পাবলিশ করা =================
def publish_photo_to_facebook(content, image_path):
    url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_file:
        payload = {'caption': content, 'access_token': FB_ACCESS_TOKEN}
        files = {'source': img_file}
        response = requests.post(url, data=payload, files=files)
        
    result = response.json()
    if response.status_code == 200:
        print(f"আলহামদুলিল্লাহ! নতুন স্ট্যান্ডার্ড ফটোকার্ড ও লাইভ নিউজ বিশ্লেষণসহ পোস্ট হয়েছে! Post ID: {result.get('id')}")
    else:
        print(f"পোস্ট করতে সমস্যা হয়েছে: {result}")

# ================= ৮. এক্সিকিউশন =================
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
