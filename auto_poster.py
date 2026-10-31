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

# ================= ৩. চেকলিস্ট থেকে র্যান্ডম টপিক নির্বাচন =================
def select_random_checklist_topic():
    checklist_categories = [
        ("রাজনীতি ও সংবাদ", "চলমান রাজনৈতিক পরিস্থিতি বা সমসাময়িক ইস্যু নিয়ে সহজ বিশ্লেষণ"),
        ("ইতিহাস ও তথ্য", "আপনি জানেন কি ধরনের অজানা তথ্য বা ইতিহাসে আজকের দিনে ঘটে যাওয়া ঘটনা"),
        ("ধর্মীয় ও নৈতিক", "ইসলামিক রিমাইন্ডার, আয়াত বা হাদিসের সহজ ও সুন্দর ব্যাখ্যা এবং নৈতিকতা"),
        ("অর্থনীতি ও দৈনন্দিন জীবন", "দ্রব্যমূল্য, বাজার পরিস্থিতি ও সাধারণ মানুষের জীবনযাত্রার বাস্তবতা"),
        ("প্রেরণামূলক", "সফল মানুষের অনুপ্রেরণামূলক কাহিনি বা সংগ্রাম থেকে সাফল্যের উদাহরণ"),
        ("ক্রিকেট ও জাতীয় গর্ব", "ম্যাচের সংক্ষিপ্ত বিশ্লেষণ বা বাংলাদেশের অর্জন ও গর্বের মুহূর্ত"),
        ("তরুণদের জন্য", "ক্যারিয়ার টিপস, স্কিল ডেভেলপমেন্ট ও সময় ব্যবস্থাপনা"),
        ("সামাজিক ইস্যু", "দুর্নীতি, জবাবদিহিতা, ন্যায়বিচার ও আইনের শাসন"),
        ("এনগেজমেন্ট পোস্ট", "আপনার মতে কোনটি বেশি জরুরি বা কমেন্টে আপনাদের অভিজ্ঞতা জানানোর আহ্বান")
    ]
    
    cat_type, topic_desc = random.choice(checklist_categories)
    
    extra_context = ""
    if cat_type in ["রাজনীতি ও সংবাদ", "অর্থনীতি ও দৈনন্দিন জীবন"]:
        queries = ["বাজার সিন্ডিকেট OR দ্রব্যমূল্য বাংলাদেশ", "রাজনীতি OR সুশাসন বাংলাদেশ"]
        try:
            resp = requests.get(f"https://news.google.com/rss/search?q={urllib.parse.quote(random.choice(queries))}+when:1d&hl=bn&gl=BD&ceid=BD:bn", headers={'User-Agent': 'Mozilla/5.0'}, timeout=8)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                items = root.findall('.//item')
                if items:
                    t = random.choice(items).find('title')
                    if t is not None and t.text:
                        extra_context = f"প্রেক্ষাপট: {t.text.rsplit(' - ', 1)[0]}"
        except:
            pass

    return cat_type, topic_desc, extra_context

# ================= ৪. জেমিনি এপিআই কল =================
def call_gemini_safely(prompt):
    client = genai.Client(api_key=GEMINI_API_KEY)
    for model_name in ['gemini-2.5-flash', 'gemini-2.0-flash']:
        for attempt in range(3):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt)
                if response and response.text:
                    return response.text.strip()
            except:
                time.sleep(2)
    raise RuntimeError("জেমিনি সার্ভার থেকে উত্তর পাওয়া যায়নি।")

# ================= ৫. ফেইসবুক স্ল্যাশ ফিল্টার =================
def apply_facebook_slash_filter(text):
    sensitive_words = {
        "বিএনপি": "বিএ/নপি", "আওয়ামী": "আ/ওয়ামী", "আওয়ামী": "আ/ওয়ামী",
        "চাঁদাবাজি": "চাঁ/দাবাজি", "চাঁদাবাজ": "চাঁ/দাবাজ", "দখলদারিত্ব": "দ/খলদারিত্ব",
        "দখল": "দ/খল", "দুর্নীতি": "দু/র্নীতি", "সন্ত্রাস": "স/ন্ত্রাস",
        "হত্যা": "হ/ত্যা", "খুন": "খু/ন", "সংঘর্ষ": "সং/ঘর্ষ", "হামলা": "হা/মলা",
        "মামলা": "মা/মলা", "অপরাধ": "অপরা/ধ", "শাস্তি": "শা/স্তি", "ষড়যন্ত্র": "ষ/ড়যন্ত্র"
    }
    for pw, sw in sensitive_words.items():
        text = text.replace(pw, sw)
    return text.replace("//", "/")

# ================= ৬. পোস্ট জেনারেটর =================
def generate_dynamic_post():
    cat_type, topic_desc, extra_context = select_random_checklist_topic()
    
    # ৪০% সুযোগ টেক্সট-অনলি (ফটো ছাড়া) হওয়ার জন্য
    is_text_only = random.random() < 0.40
    
    prompt = f"""
    তুমি "দৃষ্টিকোণ" পেজের লেখক। একদম সহজ-সরল, প্রাঞ্জল ও মানুষের মুখের ভাষায় একটি ফেসবুক পোস্ট লেখো। কোনো এআইয়ের রোবটিক ভাব বা কঠিন বইয়ের ভাষা থাকবে না।
    
    ক্যাটাগরি: {cat_type}
    মূল বিষয়: {topic_desc}
    {extra_context}
    
    কঠোর নিয়মাবলি:
    ১. লেখাটি ছোট ও আকর্ষণীয় হবে (৩টি ছোট প্যারাগ্রাফে)। প্রথম লাইনটিই হবে দারুণ একটি হুক (Hook)।
    ২. আউটপুট হুবহু নিচের ফরম্যাটে দেবে (অন্য কোনো অতিরিক্ত কথা লিখবে না):
    KICKER: [ছোট প্রসঙ্গ - ২-৩ শব্দ]
    HEADLINE_MAIN: [শিরোনামের প্রথম অংশ - ৩-৪ শব্দ]
    HEADLINE_HIGHLIGHT: [হাইলাইটেড শেষ অংশ - ২-৪ শব্দ]
    SUBTEXT: [সাবটেক্সট - ৮-১২ শব্দ]
    POST: [মূল ফেসবুক পোস্ট]
    """
    
    raw_text = call_gemini_safely(prompt)
    
    kicker = "জনতার ভাবনা"
    h_main = "সময় এসেছে"
    h_high = "সঠিক সিদ্ধান্ত নেওয়ার!"
    subtext = "জনগণের অধিকার ও ইনসাফ প্রতিষ্ঠায় আমাদের ঐক্যবদ্ধ হতে হবে।"
    post_body = raw_text
    
    try:
        if "KICKER:" in raw_text and "POST:" in raw_text:
            kicker = raw_text.split("KICKER:")[1].split("HEADLINE_MAIN:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            h_main = raw_text.split("HEADLINE_MAIN:")[1].split("HEADLINE_HIGHLIGHT:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            h_high = raw_text.split("HEADLINE_HIGHLIGHT:")[1].split("SUBTEXT:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            subtext = raw_text.split("SUBTEXT:")[1].split("POST:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            post_body = apply_facebook_slash_filter(raw_text.split("POST:")[1].strip())
        else:
            post_body = apply_facebook_slash_filter(raw_text)
    except:
        post_body = apply_facebook_slash_filter(raw_text)
        
    return is_text_only, kicker, h_main, h_high, subtext, post_body

# ================= ৭. ১০ রকমের প্রিমিয়াম ফটোকার্ড ডিজাইন (সুরক্ষিত) =================
def create_standard_photocard(kicker, h_main, h_high, subtext):
    bn_date = get_bangla_date()
    design_id = random.randint(1, 10)
    
    # পাইথনে সিনট্যাক্স এরর এড়াতে এইচটিএমএল আলাদা ভেরিয়েবলে রাখা হয়েছে
    if design_id == 1:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#120407", "rgba(255,255,255,0.03)", "#ffbe0b", "#e63946", "#ffffff", "#ffbe0b"
    elif design_id == 2:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#090d16", "rgba(255,255,255,0.05)", "#00e5ff", "#00e5ff", "#000000", "#00e5ff"
    elif design_id == 3:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#061814", "rgba(255,255,255,0.04)", "#10b981", "#f59e0b", "#000000", "#10b981"
    elif design_id == 4:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#0b0f19", "#1e293b", "#ff5722", "#ff5722", "#ffffff", "#ff5722"
    elif design_id == 5:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#0d0c09", "rgba(251,191,36,0.08)", "#fbbf24", "#fbbf24", "#000000", "#fbbf24"
    elif design_id == 6:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#180d2b", "rgba(255,255,255,0.04)", "#a855f7", "#a855f7", "#ffffff", "#c084fc"
    elif design_id == 7:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#f8fafc", "#ffffff", "#cbd5e1", "#0f172a", "#ffffff", "#2563eb"
    elif design_id == 8:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#450a0a", "rgba(0,0,0,0.3)", "#f87171", "#f87171", "#000000", "#fca5a5"
    elif design_id == 9:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#1e293b", "rgba(0,0,0,0.2)", "#38bdf8", "#38bdf8", "#000000", "#38bdf8"
    else:
        bg_col, card_bg, border_col, badge_bg, badge_fg, accent_col = "#29180b", "rgba(255,255,255,0.04)", "#f59e0b", "#f59e0b", "#000000", "#fbbf24"

    html = f"""
    <!DOCTYPE html>
    <html>
    <head>
        <meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px; height: 1080px;
                background: {bg_col};
                font-family: 'Hind Siliguri', sans-serif;
                padding: 65px;
                display: flex; flex-direction: column; justify-content: space-between;
            }}
            .card-box {{
                flex: 1; background: {card_bg};
                border: 3px solid {border_col};
                border-radius: 24px; padding: 55px;
                display: flex; flex-direction: column; justify-content: space-between;
                box-shadow: 0 25px 50px rgba(0,0,0,0.5);
            }}
            .top-row {{ display: flex; justify-content: space-between; align-items: center; }}
            .badge {{
                background: {badge_bg}; color: {badge_fg};
                font-size: 28px; font-weight: 700; padding: 10px 32px; border-radius: 8px;
            }}
            .date {{ color: #cbd5e1; font-size: 26px; font-weight: 600; }}
            .headline {{
                color: #ffffff; font-size: 64px; font-weight: 700; line-height: 1.35;
            }}
            .headline span {{ color: {accent_col}; }}
            .subtext {{
                color: #e2e8f0; font-size: 30px; font-weight: 500;
                border-top: 2px dashed rgba(255,255,255,0.2); padding-top: 25px; line-height: 1.4;
            }}
            .footer {{
                display: flex; justify-content: space-between; align-items: center;
                color: #94a3b8; font-size: 26px; font-weight: 600;
                border-top: 2px solid rgba(255,255,255,0.1); padding-top: 25px;
            }}
            .brand {{ color: #ffffff; font-weight: 700; }}
        </style>
    </head>
    <body>
        <div class="card-box">
            <div class="top-row">
                <div class="badge">■ {kicker}</div>
                <div class="date">{bn_date}</div>
            </div>
            <div class="headline">
                {h_main}<br><span>{h_high}</span>
            </div>
            <div class="subtext">
                {subtext}
            </div>
            <div class="footer">
                <div class="brand">দৃষ্টিকোণ | Drishtykon</div>
                <div>জনতার কাঠগড়া</div>
            </div>
        </div>
    </body>
    </html>
    """

    output_path = "news_photocard.jpg"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"])
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(html, wait_until="networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=output_path, type="jpeg", quality=95)
        browser.close()
    return output_path

# ================= ৮. ফেসবুকে পাবলিশ করা =================
def publish_to_facebook(content, image_path, is_text_only):
    if is_text_only:
        url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/feed"
        payload = {'message': content, 'access_token': FB_ACCESS_TOKEN}
        response = requests.post(url, data=payload)
    else:
        url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/photos"
        with open(image_path, "rb") as img_file:
            payload = {'caption': content, 'access_token': FB_ACCESS_TOKEN}
            files = {'source': img_file}
            response = requests.post(url, data=payload, files=files)
            
    result = response.json()
    if response.status_code == 200:
        print(f"আলহামদুলিল্লাহ সফলভাবে পোস্ট হয়েছে! Post ID: {result.get('id')}")
    else:
        raise RuntimeError(f"ফেসবুক পোস্ট এরর: {result}")

# ================= ৯. মূল এক্সিকিউশন =================
if __name__ == "__main__":
    is_text_only, kicker, h_main, h_high, subtext, post_text = generate_dynamic_post()
    
    if is_text_only:
        publish_to_facebook(post_text, None, True)
    else:
        photocard_path = create_standard_photocard(kicker, h_main, h_high, subtext)
        publish_to_facebook(post_text, photocard_path, False)
