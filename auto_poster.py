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

HISTORY_FILE = "posted_history.txt"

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

# ================= ৩. চেকলিস্ট থেকে র্যান্ডম টপিক ও নিউজ নির্বাচন =================
def select_random_checklist_topic():
    checklist_categories = [
        ("রাজনীতি ও সংবাদ", "চলমান ঘটনার এক মিনিটের সহজ বিশ্লেষণ বা আজকের ইস্যু: কী ঘটল, কেন গুরুত্বপূর্ণ"),
        ("রাজনীতি ও সংবাদ", "সপ্তাহের রাজনীতি ও রাজনৈতিক ঘটনার পেছনের প্রেক্ষাপট"),
        ("ইতিহাস ও তথ্য", "আপনি জানেন কি ধরনের অজানা তথ্য বা ইতিহাসে আজকের দিনে ঘটে যাওয়া ঘটনা"),
        ("ইতিহাস ও তথ্য", "ঐতিহাসিক ব্যক্তিত্ব ও তাঁদের অবদান নিয়ে আলোচনা"),
        ("ধর্মীয় ও নৈতিক", "ইসলামিক রিমাইন্ডার, আয়াত বা হাদিসের সহজ ও সুন্দর ব্যাখ্যা"),
        ("ধর্মীয় ও নৈতিক", "নৈতিকতা, চরিত্র গঠন ও জুমার দিনের বিশেষ ভাবনা"),
        ("অর্থনীতি ও দৈনন্দিন জীবন", "দ্রব্যমূল্য, বাজার পরিস্থিতি ও সাধারণ মানুষের জীবনের কষ্ট নিয়ে কথা"),
        ("অর্থনীতি ও দৈনন্দিন জীবন", "চাকরি, বেকারত্ব, শিক্ষা ব্যবস্থার সমস্যা ও তার সমাধান"),
        ("প্রেরণামূলক", "সফল মানুষের অনুপ্রেরণামূলক কাহিনি বা সংগ্রাম থেকে সাফল্যের উদাহরণ"),
        ("ক্রিকেট ও জাতীয় গর্ব", "ম্যাচের সংক্ষিপ্ত বিশ্লেষণ বা বাংলাদেশের অর্জন ও গর্বের মুহূর্ত"),
        ("তরুণদের জন্য", "ক্যারিয়ার টিপস, স্কিল ডেভেলপমেন্ট (ফ্রিল্যান্সিং, ইংরেজি) ও সময় ব্যবস্থাপনা"),
        ("সামাজিক ইস্যু", "দুর্নীতি, জবাবদিহিতা, ন্যায়বিচার, আইনের শাসন ও সড়ক নিরাপত্তা"),
        ("এনগেজমেন্ট পোস্ট", "আপনার মতে কোনটি বেশি জরুরি বা কমেন্টে আপনাদের অভিজ্ঞতা জানানোর আহ্বান")
    ]
    
    cat_type, topic_desc = random.choice(checklist_categories)
    
    # রাজনীতির ক্ষেত্রে লাইভ নিউজ বা সমসাময়িক বিষয় আনা
    live_news = ""
    if cat_type == "রাজনীতি ও সংবাদ" or cat_type == "অর্থনীতি ও দৈনন্দিন জীবন":
        queries = ["বাজার সিন্ডিকেট OR দ্রব্যমূল্য বাংলাদেশ", "স্থানীয় সরকার নির্বাচন OR রাজনীতি বাংলাদেশ", "দুর্নীতি OR সুশাসন বাংলাদেশ"]
        q = random.choice(queries)
        rss_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}+when:1d&hl=bn&gl=BD&ceid=BD:bn"
        try:
            resp = requests.get(rss_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                items = root.findall('.//item')
                if items:
                    t = random.choice(items).find('title')
                    if t is not None and t.text:
                        live_news = f"সাম্প্রতিক প্রসঙ্গ: {t.text.rsplit(' - ', 1)[0]}"
        except:
            pass

    return cat_type, topic_desc, live_news

# ================= ৪. জেমিনি এপিআই কল =================
def call_gemini_safely(prompt):
    client = genai.Client(api_key=GEMINI_API_KEY)
    for model_name in ['gemini-2.5-flash', 'gemini-2.0-flash']:
        for attempt in range(3):
            try:
                response = client.models.generate_content(model=model_name, contents=prompt)
                if response and response.text:
                    return response.text.strip()
            except Exception as e:
                time.sleep(3)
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

# ================= ৬. লেখার ক্লিনার ও হিউম্যান টোন =================
def format_and_clean_post(text):
    text = text.replace("—", ", ").replace("–", ", ").replace(" - ", ", ")
    banned = ["ঘুরপাক খাচ্ছে", "চাপা ক্ষোভের প্রতিচ্ছবি", "চিন্তার রেখা ফুটে ওঠে", "নতুন দিগন্ত", "পদ্মার ওপারে কি যমুনা", "জাঁতাকলে পিষ্ট"]
    raw_p = [p.strip() for p in re.split(r'\n+', text) if p.strip()]
    final_p = []
    for p in raw_p:
        sentences = re.split(r'(?<=[।?!])\s+', p)
        valid = [s for s in sentences if not any(b in s for b in banned)]
        if valid:
            final_p.append(" ".join(valid))
    return apply_facebook_slash_filter("\n\n".join(final_p))

# ================= ৭. পোস্ট জেনারেটর =================
def generate_dynamic_post():
    cat_type, topic_desc, live_news = select_random_checklist_topic()
    
    # ৪০% সুযোগ টেক্সট-অনলি (কোনো ফটোকার্ড থাকবে না) হওয়ার জন্য
    is_text_only = random.random() < 0.40
    
    prompt = f"""
    তুমি "দৃষ্টিকোণ" পেজের লেখক। একদম সহজ-সরল, প্রাঞ্জল ও মানুষের মুখের ভাষায় (কথ্য ও প্রমিত মিশ্রিত) একটি ফেসবুক পোস্ট লেখো। কোনো এআইয়ের রোবটিক ভাব বা কঠিন বইয়ের ভাষা থাকবে না।
    
    ক্যাটাগরি: {cat_type}
    মূল বিষয়: {topic_desc}
    {live_news}
    
    রাজনৈতিক ও আদর্শিক অবস্থান (প্রযোজ্য ক্ষেত্রে):
    - বিএ/নপি বর্তমানে ক্ষমতাসীন সরকার। তাদের কোনো ব্যর্থতা, সিন্ডিকেট বা অনিয়ম থাকলে সরাসরি গঠনমূলক সমালোচনা করবে।
    - জামায়াতে ইসলামী ও এনসিপি (জাতীয় নাগরিক পার্টি)-এর দেশপ্রেমিক ও ইনসাফভিত্তিক অবস্থানকে সমর্থন জানাবে।
    
    কঠোর নিয়মাবলি:
    ১. লেখাটি ছোট ও আকর্ষণীয় হবে (৩-৪টি ছোট প্যারাগ্রাফে)। প্রথম লাইনটিই হবে দারুণ একটি হুক (Hook)।
    ২. আউটপুট নিচের ফরম্যাটে দেবে:
       KICKER: [ফটোকার্ডের ছোট প্রসঙ্গ - ২-৩ শব্দ]
       HEADLINE_MAIN: [ফটোকার্ডের প্রথম অংশ - ৩-৪ শব্দ]
       HEADLINE_HIGHLIGHT: [ফটোকার্ডের হাইলাইটেড শেষ অংশ - ২-৪ শব্দ]
       SUBTEXT: [ফটোকার্ডের সাবটেক্সট - ৮-১২ শব্দ]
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
            post_body = format_and_clean_post(raw_text.split("POST:")[1].strip())
        else:
            post_body = format_and_clean_post(raw_text)
    except:
        pass
        
    return is_text_only, kicker, h_main, h_high, subtext, post_body

# ================= ৮. ১০ রকমের স্ট্যান্ডার্ড প্রফেশনাল ফটোকার্ড ডিজাইন =================
def create_standard_photocard(kicker, h_main, h_high, subtext):
    bn_date = get_bangla_date()
    design_id = random.randint(1, 10)
    
    # ১০ রকমের ডিজাইন থিম
    if design_id == 1: # প্রিমিয়াম ক্রিমসন বক্স
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#120407; font-family:'Hind Siliguri',sans-serif; display:flex; flex-direction:column; justify-content:space-between; padding:60px; }}
        .box {{ flex:1; border:3px solid #ffbe0b; border-radius:20px; padding:50px; display:flex; flex-direction:column; justify-content:space-between; background:rgba(255,255,255,0.03); }}
        .badge {{ background:#e63946; color:#fff; font-size:28px; font-weight:700; padding:10px 30px; border-radius:8px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:62px; font-weight:700; line-height:1.35; }} span {{ color:#ffbe0b; }}
        .sub {{ color:#cbd5e1; font-size:30px; border-top:2px dashed rgba(255,255,255,0.2); padding-top:20px; }}
        .foot {{ display:flex; justify-content:space-between; align-items:center; color:#fff; font-size:28px; }}
        </style></head><body><div class="box"><div class="badge">■ {kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="sub">{subtext}</div><div class="foot"><div>দৃষ্টিকোণ | Drishtykon</div><div>{bn_date}</div></div></div></body></html>"""
    
    elif design_id == 2: # ডার্ক নিওন সায়ান
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#090d16; font-family:'Hind Siliguri',sans-serif; display:flex; flex-direction:column; justify-content:space-between; padding:60px; }}
        .top {{ display:flex; justify-content:space-between; align-items:center; border-bottom:2px solid rgba(255,255,255,0.1); padding-bottom:30px; }}
        .badge {{ background:#00e5ff; color:#000; font-size:28px; font-weight:700; padding:8px 28px; border-radius:50px; }}
        .head {{ color:#fff; font-size:66px; font-weight:700; line-height:1.3; border-left:14px solid #00e5ff; padding-left:35px; }} span {{ color:#00e5ff; }}
        .foot {{ background:#00e5ff; color:#000; padding:25px 50px; border-radius:12px; font-size:28px; font-weight:700; display:flex; justify-content:space-between; }}
        </style></head><body><div class="top"><div class="badge">{kicker}</div><div style="color:#00e5ff;font-size:26px;">{bn_date}</div></div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ অফিশিয়াল</div><div>জনতার কাঠগড়া</div></div></body></html>"""

    elif design_id == 3: # এমারেল্ড গোল্ড
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#061814; font-family:'Hind Siliguri',sans-serif; display:flex; }}
        .strip {{ width:30px; background:linear-gradient(180deg,#10b981,#f59e0b); }}
        .wrap {{ flex:1; padding:70px; display:flex; flex-direction:column; justify-content:space-between; }}
        .badge {{ background:#f59e0b; color:#000; font-size:28px; font-weight:700; padding:8px 30px; border-radius:8px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:64px; font-weight:700; line-height:1.35; }} span {{ color:#10b981; }}
        .foot {{ color:#a7f3d0; font-size:26px; display:flex; justify-content:space-between; border-top:2px solid rgba(255,255,255,0.1); padding-top:25px; }}
        </style></head><body><div class="strip"></div><div class="wrap"><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ | Drishtykon</div><div>{bn_date}</div></div></div></body></html>"""

    elif design_id == 4: # রয়্যাল ব্লু অরেঞ্জ
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#0b0f19; font-family:'Hind Siliguri',sans-serif; padding:60px; display:flex; flex-direction:column; justify-content:space-between; }}
        .card {{ flex:1; background:#1e293b; border-radius:24px; padding:60px; display:flex; flex-direction:column; justify-content:space-between; border-bottom:12px solid #ff5722; }}
        .badge {{ background:#ff5722; color:#fff; font-size:28px; font-weight:700; padding:8px 30px; border-radius:50px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:64px; font-weight:700; line-height:1.35; }} span {{ color:#ff5722; }}
        .foot {{ color:#cbd5e1; font-size:26px; display:flex; justify-content:space-between; }}
        </style></head><body><div class="card"><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ অফিশিয়াল</div><div>{bn_date}</div></div></div></body></html>"""

    elif design_id == 5: # প্রিমিয়াম ব্ল্যাক গোল্ড
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#0d0c09; font-family:'Hind Siliguri',sans-serif; padding:70px; display:flex; flex-direction:column; justify-content:space-between; }}
        .badge {{ background:#fbbf24; color:#000; font-size:28px; font-weight:700; padding:8px 30px; border-radius:4px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:66px; font-weight:700; line-height:1.35; }} span {{ color:#fbbf24; }}
        .foot {{ background:rgba(251,191,36,0.1); border:1px solid rgba(251,191,36,0.4); padding:25px 40px; border-radius:12px; color:#fde68a; font-size:26px; display:flex; justify-content:space-between; }}
        </style></head><body><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ | Drishtykon</div><div>{bn_date}</div></div></div></body></html>"""

    elif design_id == 6: # ভায়োলেট মডার্ন
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#180d2b; font-family:'Hind Siliguri',sans-serif; padding:60px; display:flex; flex-direction:column; justify-content:space-between; }}
        .badge {{ background:#a855f7; color:#fff; font-size:28px; font-weight:700; padding:8px 30px; border-radius:12px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:64px; font-weight:700; line-height:1.35; }} span {{ color:#c084fc; }}
        .foot {{ color:#e9d5ff; font-size:26px; display:flex; justify-content:space-between; border-top:2px solid rgba(255,255,255,0.1); padding-top:25px; }}
        </style></head><body><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ অফিশিয়াল</div><div>{bn_date}</div></div></div></body></html>"""

    elif design_id == 7: # মিনিমাল হোয়াইট ব্যাকগ্রাউন্ড (ক্লিন নিউজ)
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#f8fafc; font-family:'Hind Siliguri',sans-serif; padding:70px; display:flex; flex-direction:column; justify-content:space-between; }}
        .badge {{ background:#0f172a; color:#fff; font-size:28px; font-weight:700; padding:8px 30px; border-radius:8px; align-self:flex-start; }}
        .head {{ color:#0f172a; font-size:66px; font-weight:700; line-height:1.35; }} span {{ color:#2563eb; }}
        .foot {{ color:#64748b; font-size:26px; display:flex; justify-content:space-between; border-top:2px solid #e2e8f0; padding-top:25px; }}
        </style></head><body><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ | Drishtykon</div><div>{bn_date}</div></div></div></body></html>"""

    elif design_id == 8: # ডিপ রেড এলার্ট
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#450a0a; font-family:'Hind Siliguri',sans-serif; padding:70px; display:flex; flex-direction:column; justify-content:space-between; }}
        .badge {{ background:#f87171; color:#000; font-size:28px; font-weight:700; padding:8px 30px; border-radius:50px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:64px; font-weight:700; line-height:1.35; }} span {{ color:#fca5a5; }}
        .foot {{ color:#fecaca; font-size:26px; display:flex; justify-content:space-between; border-top:2px solid rgba(255,255,255,0.2); padding-top:25px; }}
        </style></head><body><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ অফিশিয়াল</div><div>{bn_date}</div></div></div></body></html>"""

    elif design_id == 9: # মডার্ন চারকোল গ্রে
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#1e293b; font-family:'Hind Siliguri',sans-serif; padding:70px; display:flex; flex-direction:column; justify-content:space-between; }}
        .badge {{ background:#38bdf8; color:#000; font-size:28px; font-weight:700; padding:8px 30px; border-radius:8px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:66px; font-weight:700; line-height:1.35; }} span {{ color:#38bdf8; }}
        .foot {{ color:#94a3b8; font-size:26px; display:flex; justify-content:space-between; border-top:2px solid rgba(255,255,255,0.1); padding-top:25px; }}
        </style></head><body><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ | Drishtykon</div><div>{bn_date}</div></div></div></body></html>"""

    else: # পতেঙ্গা গোল্ডেন সানরাইজ
        html = f"""<!DOCTYPE html><html><head><meta charset="UTF-8"><link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet"><style>
        * {{ margin:0; padding:0; box-sizing:border-box; }} body {{ width:1080px; height:1080px; background:#29180b; font-family:'Hind Siliguri',sans-serif; padding:70px; display:flex; flex-direction:column; justify-content:space-between; }}
        .badge {{ background:#f59e0b; color:#000; font-size:28px; font-weight:700; padding:8px 30px; border-radius:8px; align-self:flex-start; }}
        .head {{ color:#fff; font-size:64px; font-weight:700; line-height:1.35; }} span {{ color:#fbbf24; }}
        .foot {{ color:#fef3c7; font-size:26px; display:flex; justify-content:space-between; border-top:2px solid rgba(255,255,255,0.15); padding-top:25px; }}
        </style></head><body><div class="badge">{kicker}</div><div class="head">{h_main}<br><span>{h_high}</span></div><div class="foot"><div>দৃষ্টিকোণ অফিশিয়াল</div><div>{bn_date}</div></div></div></body></html>"""

    output_path = "news_photocard.jpg"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"])
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(html, wait_until="networkidle")
        page.wait_for_timeout(1000)
        page.screenshot(path=output_path, type="jpeg", quality=95)
        browser.close()
    return output_path

# ================= ৯. ফেসবুকে পাবলিশ করা =================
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

# ================= ১০. মূল এক্সিকিউশন =================
if __name__ == "__main__":
    is_text_only, kicker, h_main, h_high, subtext, post_text = generate_dynamic_post()
    
    print(f"\n[পোস্টের ধরন]: {'টেক্সট অনলি (ফটো ছাড়া)' > is_text_only else
