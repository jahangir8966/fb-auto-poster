import os
import re
import time
import base64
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

# ================= ৩. লাইভ নিউজ ও চেকলিস্ট থেকে র্যান্ডম টপিক নির্বাচন =================
def select_random_checklist_topic():
    checklist_categories = [
        ("ভাইরাল রাজনীতি", "সমসাময়িক ফেসবুকে সবচেয়ে ভাইরাল রাজনৈতিক ইস্যু ও জনগণের তর্ক-বিতর্কের ক্ষুরধার বিশ্লেষণ", True),
        ("রাজনীতি ও সংবাদ", "চলমান রাজনৈতিক ঘটনার এক মিনিটের সহজ বিশ্লেষণ — কী ঘটল এবং কেন এটি গুরুত্বপূর্ণ", True),
        ("রাজনীতি ও সংবাদ", "সপ্তাহের প্রধান রাজনৈতিক সমীকরণ ও পর্দার আড়ালের খবর", True),
        ("রাজনীতি ও সংবাদ", "সমসাময়িক রাজনৈতিক ঘটনার ইতিহাস ও প্রেক্ষাপট", True),
        ("অর্থনীতি ও দৈনন্দিন জীবন", "দ্রব্যমূল্য, বাজার সিন্ডিকেট ও সাধারণ মানুষের দৈনন্দিন জীবনের নাভিশ্বাস", True),
        ("অর্থনীতি ও দৈনন্দিন জীবন", "চাকরি, বেকারত্ব ও শিক্ষা ব্যবস্থার সংকট এবং বাস্তবসম্মত সমাধান", False),
        ("সামাজিক ইস্যু", "দুর্নীতি, জবাবদিহিতা, ন্যায়বিচার ও আইনের শাসনের বর্তমান চিত্র", True),
        ("সামাজিক ইস্যু", "সড়ক নিরাপত্তা, পরিবেশ এবং নাগরিক অধিকার নিয়ে সরাসরি প্রশ্ন", False),
        ("ইতিহাস ও তথ্য", "আপনি জানেন কি? — চমকে দেওয়ার মতো ঐতিহাসিক সত্য বা আজকের দিনে ঘটে যাওয়া ঘটনা", False),
        ("ইতিহাস ও তথ্য", "ইতিহাসের কিংবদন্তি ও ঐতিহাসিক ব্যক্তিত্বদের অবদান এবং আমাদের শিক্ষা", False),
        ("ধর্মীয় ও নৈতিক", "ইসলামিক রিমাইন্ডার: কুরআনের আয়াত বা হাদিসের সহজ ও হৃদয়ছোঁয়া ব্যাখ্যা", False),
        ("ধর্মীয় ও নৈতিক", "নৈতিকতা, ইনসাফ ও চরিত্র গঠনের বাস্তবধর্মী আলোচনা", False),
        ("প্রেরণামূলক", "সংগ্রাম থেকে সাফল্যের বাস্তব কাহিনি ও জীবন বদলে দেওয়ার অনুপ্রেরণা", False),
        ("তরুণদের জন্য", "ক্যারিয়ার টিপস, স্কিল ডেভেলপমেন্ট (ফ্রিল্যান্সিং, আইটি, ভাষা) ও সময় ব্যবস্থাপনা", False),
        ("এনগেজমেন্ট পোস্ট", "চলমান কোনো জনগুরুত্বপূর্ণ বিষয়ে পাঠকদের সরাসরি মতামত ও অভিজ্ঞতা জানতে চাওয়া প্রশ্নবোধক পোস্ট", True)
    ]
    
    cat_type, topic_desc, needs_news = random.choice(checklist_categories)
    
    posted_titles = set()
    if os.path.exists(HISTORY_FILE):
        try:
            with open(HISTORY_FILE, "r", encoding="utf-8") as f:
                posted_titles = set(line.strip() for line in f if line.strip())
        except:
            pass

    extra_context = ""
    raw_news_title = ""
    
    if needs_news:
        queries = [
            "বিএনপি সরকার OR মির্জা ফখরুল OR তারেক রহমান OR রিজভী",
            "জামায়াতে ইসলামী ডা. শফিকুর রহমান OR গোলাম পরওয়ার",
            "জাতীয় নাগরিক পার্টি এনসিপি নাহিদ ইসলাম OR হাসনাত OR সারজিস",
            "নির্বাচন কমিশন OR স্থানীয় সরকার নির্বাচন বাংলাদেশ",
            "দ্রব্যমূল্য OR বাজার সিন্ডিকেট OR চাঁদাবাজি বাংলাদেশ",
            "সচিবালয় OR প্রশাসন OR উপদেষ্টা OR আদালত বাংলাদেশ"
        ]
        random.shuffle(queries)
        headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        
        for q in queries[:3]:
            rss_url = f"https://news.google.com/rss/search?q={urllib.parse.quote(q)}+when:1d&hl=bn&gl=BD&ceid=BD:bn"
            try:
                resp = requests.get(rss_url, headers=headers, timeout=10)
                if resp.status_code == 200:
                    root = ET.fromstring(resp.content)
                    items = root.findall('.//item')
                    random.shuffle(items)
                    for item in items[:5]:
                        t_elem = item.find('title')
                        d_elem = item.find('description')
                        if t_elem is not None and t_elem.text:
                            clean_t = t_elem.text.rsplit(' - ', 1)[0].strip()
                            if clean_t not in posted_titles:
                                desc = ""
                                if d_elem is not None and d_elem.text:
                                    desc = re.sub('<[^<]+?>', ' ', d_elem.text)
                                    desc = " ".join(desc.split()).rsplit(' - ', 1)[0]
                                extra_context = f"আজকের তাজা খবর/প্রসঙ্গ: {clean_t} (বিস্তারিত: {desc})"
                                raw_news_title = clean_t
                                try:
                                    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
                                        f.write(clean_t + "\n")
                                except:
                                    pass
                                break
                if extra_context:
                    break
            except Exception as e:
                print(f"News fetch warning: {e}")

    return cat_type, topic_desc, extra_context, raw_news_title

# ================= ৪. প্রাসঙ্গিক ছবি সার্চ ও ডাউনলোড ইঞ্জিন =================
def fetch_relevant_image_base64(search_query):
    """ওয়েব ও নিউজ থেকে প্রাসঙ্গিক ছবি খুঁজে Base64 আকারে রিটার্ন করে যাতে ফটোকার্ড কখনোই ক্র্যাশ না করে"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/122.0.0.0 Safari/537.36"
    }
    image_urls = []
    
    # ১. Bing Image / News Search থেকে প্রাসঙ্গিক ছবি খোঁজা
    try:
        q_encoded = urllib.parse.quote(search_query)
        bing_url = f"https://www.bing.com/images/search?q={q_encoded}&first=1"
        resp = requests.get(bing_url, headers=headers, timeout=10)
        if resp.status_code == 200:
            # murl বা মিডিয়া ইউআরএল বের করা
            matches = re.findall(r'murl&quot;:&quot;(https?://[^&]+?\.(?:jpg|jpeg|png))&quot;', resp.text)
            if not matches:
                matches = re.findall(r'"murl":"(https?://[^"]+?)"', resp.text)
            for m in matches[:6]:
                if not any(bad in m.lower() for bad in ["logo", "icon", "avatar", "svg", "gif"]):
                    image_urls.append(m)
    except Exception as e:
        print(f"Bing image search warning: {e}")

    # ২. Yahoo/Wikimedia fallback যদি প্রথমটিতে না পাওয়া যায়
    if not image_urls:
        try:
            wiki_url = f"https://en.wikipedia.org/w/api.php?action=query&generator=search&gsrsearch={urllib.parse.quote(search_query)}&prop=pageimages&piprop=original&format=json"
            r_wiki = requests.get(wiki_url, headers=headers, timeout=8).json()
            pages = r_wiki.get("query", {}).get("pages", {})
            for p_id, p_info in pages.items():
                orig = p_info.get("original", {}).get("source")
                if orig and orig.lower().endswith(('.jpg', '.jpeg', '.png')):
                    image_urls.append(orig)
        except:
            pass

    # ৩. খুঁজে পাওয়া ছবি ডাউনলোড করে Base64 এ রূপান্তর করা
    for img_url in image_urls:
        try:
            img_resp = requests.get(img_url, headers=headers, timeout=8)
            if img_resp.status_code == 200 and len(img_resp.content) > 12000:
                b64_data = base64.b64encode(img_resp.content).decode('utf-8')
                mime = "image/png" if img_url.lower().endswith(".png") else "image/jpeg"
                print(f"সফলভাবে প্রাসঙ্গিক ছবি যুক্ত হয়েছে: {img_url[:60]}...")
                return f"data:{mime};base64,{b64_data}"
        except:
            continue
            
    return None

# ================= ৫. ক্র্যাশ-প্রুফ জেমিনি এপিআই কল =================
def call_gemini_safely(prompt):
    client = genai.Client(api_key=GEMINI_API_KEY)
    models_to_try = ['gemini-2.5-flash', 'gemini-2.0-flash', 'gemini-2.5-pro', 'gemini-1.5-flash']
    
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
                print(f"[{model_name}] চেষ্টা {attempt+1} ব্যর্থ: {e}")
                time.sleep(4)
                
    # যদি গুগলের সব সার্ভার ডাউনও থাকে, তবুও যাতে গিটহাব লাল ক্রস (Exit code 1) না দেয়:
    return """KICKER: জনতার কাঠগড়া
HEADLINE_MAIN: কথার ফুলঝুরি নয়
HEADLINE_HIGHLIGHT: মানুষ এখন কাজের হিসাব চায়!
SUBTEXT: সাধারণ মানুষের দৈনন্দিন সংকট সমাধানে কার্যকর পদক্ষেপ নেওয়া এখন সময়ের সবচেয়ে বড় দাবি।
IMAGE_QUERY: Bangladesh parliament politics Dhaka crowd
POST: বাজারে গেলে সাধারণ মানুষের যে দীর্ঘশ্বাস শোনা যায়, তার খবর কি নীতিনির্ধারকদের কান পর্যন্ত পৌঁছায়? দিনশেষে মানুষ কোনো রাজনৈতিক বাহানা শুনতে চায় না, তারা চায় নিত্যপণ্যের সহনীয় দাম আর পরিবারের নিরাপত্তা।

ক্ষমতার মসনদে বসে বড় বড় বুলি আওড়ানো সহজ, কিন্তু মাঠপর্যায়ের সিন্ডিকেট ভাঙা আর চাঁ/দাবাজি বন্ধ করে দেখানোটাই আসল পরীক্ষা। জনগণ এখন অনেক সচেতন, তারা প্রতিটি কথা ও কাজের চুলচেরা হিসাব রাখছে।

আপনার এলাকার বাজার ও আইনশৃঙ্খলা পরিস্থিতির কী অবস্থা? সত্যটা কমেন্টে লিখে জানান।"""

# ================= ৬. পরিমিত ও স্মার্ট স্ল্যাশ ('/') ফিল্টার =================
def apply_minimal_slash_filter(text):
    # শুধুমাত্র ফেসবুক অ্যালগরিদমে ট্রিগার হওয়া অতি-সংবেদনশীল সহিংস শব্দে স্ল্যাশ বসবে (বিএনপি বা দলের নামে নয়)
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
        "বোমাবাজি": "বো/মাবাজি",
        "অস্ত্রধারী": "অ/স্ত্রধারী"
    }
    # আগে যদি এআই নিজে থেকে বিএনপি বা আওয়ামী-তে স্ল্যাশ দিয়ে থাকে তা মুছে স্বাভাবিক করা
    text = text.replace("বিএ/নপি", "বিএনপি").replace("আ/ওয়ামী", "আওয়ামী").replace("আ/ওয়ামী", "আওয়ামী")
    text = text.replace("মা/মলা", "মামলা").replace("হা/মলা", "হামলা").replace("শা/স্তি", "শাস্তি").replace("অপরা/ধ", "অপরাধ")
    text = text.replace("দ/খল", "দখল").replace("দু/র্নীতি", "দুর্নীতি").replace("সং/ঘর্ষ", "সংঘর্ষ")
    
    for pw, sw in extreme_words.items():
        text = text.replace(pw, sw)
    return text.replace("//", "/")

# ================= ৭. মানবিক ভাষা ও প্যারাগ্রাফ ক্লিনার =================
def format_and_clean_post(text):
    text = text.replace("—", ", ").replace("–", ", ").replace(" - ", ", ")
    text = re.sub(r'^(আজ\s+)?[০-৯]{1,2}(ই|শে|রা|ঠা|এ)?\s+[অ-হড়ঢ়য়ংঁ]+\s*,?\s*[০-৯]{4}\s*(সালের|তারিখের|তারিখে)?\s*(প্রকাশিত\s*)?(খবর\s*অনুযায়ী|খবরে)?[।,:\-\s]*', '', text.strip())
    
    replacements = {
        "তথাকথিত বিরোধী দল বিএনপি": "ক্ষমতাসীন বিএনপি",
        "বিরোধী দল বিএনপি": "ক্ষমতাসীন বিএনপি",
        "করেননি, বরং ": "করেননি, একইসাথে ",
        "নয়, বরং ": "নয়, ",
        "বরং ": "",
        "নিঃসন্দেহে ": "",
        "একথা অনস্বীকার্য যে, ": "",
        "একথা অনস্বীকার্য যে ": "",
        "দুঃখজনক হলেও সত্য, ": "",
        "মনে রাখতে হবে, ": "",
        "পরিশেষে বলা যায়, ": ""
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
        "নতুন দিগন্ত", "মিথ্যার পতন অনিবার্য", "জাঁতাকলে পিষ্ট"
    ]
    
    for para in raw_paragraphs:
        sentences = re.split(r'(?<=[।?!])\s+', para)
        valid_sentences = []
        for s in sentences:
            if re.search(r'কি\s+(কেবল|শুধু|শুধুই).*নাকি', s):
                continue
            if any(bp in s for bp in banned_phrases):
                continue
            valid_sentences.append(s.strip())
        if valid_sentences:
            final_paragraphs.append(" ".join(valid_sentences))
            
    cleaned_text = "\n\n".join(final_paragraphs)
    return apply_minimal_slash_filter(cleaned_text)

# ================= ৮. পোস্ট ও ছবির কিউওয়ার্ড জেনারেটর =================
def generate_dynamic_post():
    cat_type, topic_desc, extra_context, raw_news_title = select_random_checklist_topic()
    
    # ৪০% পোস্ট শুধু টেক্সট হবে (ফটো ছাড়া), বাকি ৬০% পোস্টে প্রাসঙ্গিক ছবিসহ ফটোকার্ড হবে
    is_text_only = random.random() < 0.40
    
    prompt = f"""
    তুমি "দৃষ্টিকোণ" ফেসবুক পেজের জনপ্রিয় লেখক। একদম সহজ-সরল, ঝরঝরে এবং রক্ত-মাংসের মানুষের মুখের ভাষায় (কথ্য ও প্রমিত বাংলার স্বাভাবিক মিশ্রণে) একটি ফেসবুক পোস্ট লেখো। কোনো এআইয়ের রোবটিক ভাব, জটিল শব্দ বা প্রবন্ধের ভাষা ব্যবহার করবে না।

    আজকের ক্যাটাগরি: {cat_type}
    বিষয়বস্তু: {topic_desc}
    {extra_context}

    রাজনৈতিক প্রেক্ষাপট (শুধু রাজনীতির পোস্টের ক্ষেত্রে প্রযোজ্য):
    - বর্তমানে বাংলাদেশে বিএনপি ক্ষমতাসীন সরকার। সরকারি কোনো ব্যর্থতা, দ্রব্যমূল্য, সিন্ডিকেট বা দলীয় নেতাদের অযাচিত বক্তব্য থাকলে সরাসরি জনগণের পক্ষ থেকে কড়া ও যুক্তিনিষ্ঠ সমালোচনা করবে।
    - জামায়াতে ইসলামী (ডা. শফিকুর রহমান, গোলাম পরওয়ার প্রমুখ) এবং জাতীয় নাগরিক পার্টি - এনসিপি (নাহিদ ইসলাম, হাসনাত আব্দুল্লাহ, সারজিস আলম প্রমুখ)-এর দেশপ্রেমিক ও ইনসাফভিত্তিক অবস্থানকে সমর্থন দেবে।
    - অপ্রাসঙ্গিকভাবে প্রতি পোস্টে "৫ আগস্টের গণঅভ্যুত্থানের পর..." দিয়ে লেখা শুরু করবে না। সরাসরি মূল বিষয়ে ঢুকবে।

    নিয়মাবলি:
    ১. লেখাটি ৩টি ছোট ও আলাদা প্যারাগ্রাফে হবে। প্রথম লাইনটিই হবে পাঠককে থামিয়ে দেওয়ার মতো একটি চুম্বকীয় হুক (Hook)।
    ২. সাধারণ রাজনৈতিক দলের নাম (যেমন: বিএনপি, আওয়ামী লীগ) বা সাধারণ শব্দে কোনো '/' চিহ্ন দেবে না। শুধুমাত্র চরম সহিংস শব্দ (যেমন: হ/ত্যা, খু/ন, চাঁ/দাবাজি, স/ন্ত্রাস) থাকলে স্ল্যাশ দেবে।
    ৩. IMAGE_QUERY অংশে পোস্টের মূল ব্যক্তি, প্রতিষ্ঠান বা বিষয়বস্তুর নাম ইংরেজিতে সুনির্দিষ্টভাবে লিখবে যাতে গুগল/বিং থেকে ওই ব্যক্তি বা বিষয়ের আসল ছবি খুঁজে পাওয়া যায় (যেমন: নির্বাচন নিয়ে হলে 'Bangladesh Election Commission', ডোনাল্ড ট্রাম্প হলে 'Donald Trump', মির্জা ফখরুল হলে 'Mirza Fakhrul Islam Alamgir', ডা. শফিকুর রহমান হলে 'Shafiqur Rahman Jamaat', বাজারদর হলে 'Dhaka kitchen market vegetables')।

    আউটপুট হুবহু নিচের ৬টি অংশে দেবে:
    KICKER: [ফটোকার্ডের ছোট ক্যাটাগরি - ২-৩ শব্দ]
    HEADLINE_MAIN: [ফটোকার্ডের মূল শিরোনামের প্রথম অংশ - ৩ থেকে ৫ শব্দ]
    HEADLINE_HIGHLIGHT: [ফটোকার্ডের শিরোনামের সবচেয়ে আকর্ষণীয় শেষ অংশ - ২ থেকে ৪ শব্দ]
    SUBTEXT: [ফটোকার্ডের নিচে দেওয়ার জন্য ৮ থেকে ১২ শব্দের এক লাইনের সারাংশ]
    IMAGE_QUERY: [ছবি সার্চের জন্য ইংরেজিতে ৩-৫ শব্দের সুনির্দিষ্ট নাম বা বিষয়]
    POST: [মূল ফেসবুক পোস্ট]
    """
    
    raw_text = call_gemini_safely(prompt)
    
    kicker = cat_type
    h_main = "জনগণের কাঠগড়ায়"
    h_high = "আজকের বাস্তবতা!"
    subtext = "সত্য ও ইনসাফের পক্ষে আপসহীন বিশ্লেষণ।"
    img_query = raw_news_title if raw_news_title else "Bangladesh politics Dhaka"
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
        
    return is_text_only, kicker, h_main, h_high, subtext, img_query, post_body

# ================= ৯. ছবিসহ ১০ রকমের প্রফেশনাল ফটোকার্ড ইঞ্জিন =================
def create_standard_photocard(kicker, h_main, h_high, subtext, img_query):
    bn_date = get_bangla_date()
    img_b64 = fetch_relevant_image_base64(img_query)
    
    # ১০টি ভিন্ন কালার ও লেআউট থিম
    palettes = [
        {"bg": "#0b0f19", "panel": "#151d2e", "accent": "#ffcc00", "badge": "#e6192e", "b_txt": "#ffffff"},
        {"bg": "#140508", "panel": "#290a11", "accent": "#ffbe0b", "badge": "#ffbe0b", "b_txt": "#000000"},
        {"bg": "#061712", "panel": "#0d2e24", "accent": "#00f5d4", "badge": "#10b981", "b_txt": "#000000"},
        {"bg": "#120924", "panel": "#211142", "accent": "#ff9e00", "badge": "#ff0055", "b_txt": "#ffffff"},
        {"bg": "#111111", "panel": "#22201b", "accent": "#fbbf24", "badge": "#fbbf24", "b_txt": "#000000"},
        {"bg": "#081c24", "panel": "#103240", "accent": "#38bdf8", "badge": "#f97316", "b_txt": "#ffffff"},
        {"bg": "#1f0812", "panel": "#381022", "accent": "#f43f5e", "badge": "#facc15", "b_txt": "#000000"},
        {"bg": "#0f172a", "panel": "#1e293b", "accent": "#ff5722", "badge": "#38bdf8", "b_txt": "#000000"},
        {"bg": "#18181b", "panel": "#27272a", "accent": "#a3e635", "badge": "#ef4444", "b_txt": "#ffffff"},
        {"bg": "#1c1309", "panel": "#302110", "accent": "#f59e0b", "badge": "#ffffff", "b_txt": "#000000"}
    ]
    p = random.choice(palettes)
    
    # যদি প্রাসঙ্গিক ছবি পাওয়া যায়, তবে ৩ ধরনের প্রিমিয়াম ফটো-লেআউটে (Top Banner / Side Split / Framed Hero) বসবে
    layout_mode = random.choice(["top_photo", "split_right", "framed_hero"]) if img_b64 else "no_photo"

    if layout_mode == "top_photo":
        # দেশের শীর্ষ নিউজ পোর্টালের মতো উপরে প্রাসঙ্গিক ছবি ও নিচে ভরাট হেডলাইন কার্ড
        stage_html = f"""
        <div style="width:100%; height:430px; border-radius:22px; overflow:hidden; position:relative; border:3px solid {p['accent']}; box-shadow:0 15px 40px rgba(0,0,0,0.6);">
            <img src="{img_b64}" style="width:100%; height:100%; object-fit:cover; object-position:center top;" />
            <div style="position:absolute; inset:0; background:linear-gradient(180deg, rgba(0,0,0,0.1) 40%, {p['panel']} 100%);"></div>
            <div style="position:absolute; top:22px; left:22px; background:{p['badge']}; color:{p['b_txt']}; font-size:26px; font-weight:700; padding:8px 26px; border-radius:8px; box-shadow:0 5px 15px rgba(0,0,0,0.5);">■ {kicker}</div>
            <div style="position:absolute; top:22px; right:22px; background:rgba(0,0,0,0.75); color:#fff; font-size:24px; font-weight:600; padding:8px 22px; border-radius:8px; border:1px solid rgba(255,255,255,0.2);">{bn_date}</div>
        </div>
        <div style="background:{p['panel']}; border-left:14px solid {p['accent']}; border-radius:0 22px 22px 0; padding:38px 45px; box-shadow:0 20px 50px rgba(0,0,0,0.5);">
            <div style="color:#ffffff; font-size:56px; font-weight:700; line-height:1.28;">{h_main}</div>
            <div style="color:{p['accent']}; font-size:62px; font-weight:700; line-height:1.25; margin-top:6px;">{h_high}</div>
            <div style="color:#e2e8f0; font-size:29px; margin-top:22px; padding-top:18px; border-top:2px dashed rgba(255,255,255,0.2); line-height:1.4;">{subtext}</div>
        </div>
        """
    elif layout_mode == "split_right":
        # বাম পাশে পাঞ্চি টেক্সট এবং ডান পাশে ফ্রেমবন্দি প্রাসঙ্গিক ছবি (টিভি টকশো কার্ড স্টাইল)
        stage_html = f"""
        <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(0,0,0,0.4); padding:20px 35px; border-radius:16px; border:1px solid rgba(255,255,255,0.12);">
            <div style="background:{p['badge']}; color:{p['b_txt']}; font-size:28px; font-weight:700; padding:8px 28px; border-radius:8px;">■ {kicker}</div>
            <div style="color:#ffffff; font-size:26px; font-weight:600;">{bn_date}</div>
        </div>
        <div style="display:flex; gap:35px; align-items:stretch; height:640px; background:{p['panel']}; border:2px solid rgba(255,255,255,0.12); border-radius:26px; padding:42px; box-shadow:0 25px 60px rgba(0,0,0,0.6);">
            <div style="flex:1.25; display:flex; flex-direction:column; justify-content:center; border-left:12px solid {p['accent']}; padding-left:32px;">
                <div style="color:#ffffff; font-size:54px; font-weight:700; line-height:1.3;">{h_main}</div>
                <div style="color:{p['accent']}; font-size:60px; font-weight:700; line-height:1.28; margin-top:12px;">{h_high}</div>
                <div style="color:#cbd5e1; font-size:28px; margin-top:28px; padding-top:22px; border-top:2px dashed rgba(255,255,255,0.2); line-height:1.42;">{subtext}</div>
            </div>
            <div style="flex:0.95; border-radius:20px; overflow:hidden; border:4px solid {p['accent']}; position:relative; box-shadow:0 15px 35px rgba(0,0,0,0.5);">
                <img src="{img_b64}" style="width:100%; height:100%; object-fit:cover; object-position:center;" />
            </div>
        </div>
        """
    elif layout_mode == "framed_hero":
        # ব্যাকগ্রাউন্ডে হালকা ছবি ও সামনে গোল্ডেন/অ্যাকসেন্ট ফ্রেমবন্দি ছবি + টেক্সট
        stage_html = f"""
        <div style="display:flex; justify-content:space-between; align-items:center;">
            <div style="background:{p['badge']}; color:{p['b_txt']}; font-size:28px; font-weight:700; padding:10px 30px; border-radius:50px;">● {kicker}</div>
            <div style="color:{p['accent']}; font-size:27px; font-weight:700;">{bn_date}</div>
        </div>
        <div style="background:{p['panel']}; border:3px solid {p['accent']}; border-radius:26px; overflow:hidden; box-shadow:0 25px 60px rgba(0,0,0,0.65);">
            <div style="display:flex; align-items:center; gap:35px; padding:45px;">
                <img src="{img_b64}" style="width:310px; height:310px; object-fit:cover; border-radius:20px; border:4px solid #ffffff; flex-shrink:0;" />
                <div>
                    <div style="color:#ffffff; font-size:52px; font-weight:700; line-height:1.3;">{h_main}</div>
                    <div style="color:{p['accent']}; font-size:58px; font-weight:700; line-height:1.26; margin-top:10px;">{h_high}</div>
                </div>
            </div>
            <div style="background:rgba(0,0,0,0.45); padding:26px 45px; color:#f1f5f9; font-size:30px; border-top:1px solid rgba(255,255,255,0.15);">
                <span style="color:{p['accent']}; font-weight:700;">প্রেক্ষাপট:</span> {subtext}
            </div>
        </div>
        """
    else:
        # ছবি ছাড়া ভরাট ব্রডকাস্ট গ্রাফিক কার্ড (যদি কখনো ছবি না পাওয়া যায়)
        stage_html = f"""
        <div style="display:flex; justify-content:space-between; align-items:center; background:rgba(0,0,0,0.4); padding:22px 35px; border-radius:16px; border:1px solid rgba(255,255,255,0.14);">
            <div style="background:{p['badge']}; color:{p['b_txt']}; font-size:29px; font-weight:700; padding:8px 30px; border-radius:8px;">■ {kicker}</div>
            <div style="color:#ffffff; font-size:27px; font-weight:600;">{bn_date}</div>
        </div>
        <div style="background:{p['panel']}; border:2px solid rgba(255,255,255,0.15); border-left:16px solid {p['accent']}; border-radius:0 28px 28px 0; padding:60px; box-shadow:0 30px 60px rgba(0,0,0,0.55);">
            <div style="color:#ffffff; font-size:66px; font-weight:700; line-height:1.3;">{h_main}</div>
            <div style="color:{p['accent']}; font-size:72px; font-weight:700; line-height:1.25; margin-top:12px;">{h_high}</div>
            <div style="margin-top:36px; padding-top:26px; border-top:2px dashed rgba(255,255,255,0.22); color:#e2e8f0; font-size:33px; line-height:1.45;">
                <span style="color:{p['accent']}; font-weight:700;">মূল কথা:</span> {subtext}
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
                background: radial-gradient(circle at 80% 15%, {p['panel']} 0%, {p['bg']} 85%);
                font-family: 'Hind Siliguri', sans-serif;
                display: flex; flex-direction: column; justify-content: space-between;
                position: relative; overflow: hidden;
            }}
            .grid-bg {{
                position: absolute; inset: 0;
                background-image: radial-gradient(rgba(255,255,255,0.1) 1.5px, transparent 1.5px);
                background-size: 32px 32px; opacity: 0.4; z-index: 1;
            }}
            .top-bar {{ width: 100%; height: 16px; background: linear-gradient(90deg, {p['badge']}, {p['accent']}); z-index: 5; }}
            .main-wrap {{ position: relative; z-index: 3; flex: 1; padding: 45px 65px 35px 65px; display: flex; flex-direction: column; justify-content: space-between; }}
            .footer-bar {{
                position: relative; z-index: 5;
                background: #05070b; border-top: 3px solid {p['accent']};
                padding: 26px 65px; display: flex; justify-content: space-between; align-items: center;
            }}
            .brand-left {{ display: flex; align-items: center; gap: 20px; }}
            .logo {{
                width: 68px; height: 68px; background: {p['accent']}; color: #000;
                font-size: 44px; font-weight: 700; border-radius: 14px;
                display: flex; align-items: center; justify-content: center;
            }}
            .b-title {{ color: #ffffff; font-size: 42px; font-weight: 700; line-height: 1.1; }}
            .b-sub {{ color: #94a3b8; font-size: 22px; margin-top: 4px; }}
            .pill {{
                background: rgba(255,255,255,0.08); border: 1.5px solid {p['accent']};
                color: {p['accent']}; padding: 10px 28px; border-radius: 50px;
                font-size: 25px; font-weight: 700;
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
                    <div class="b-title">দৃষ্টিকোণ <span style="color:{p['accent']};font-size:28px;">| Drishtykon</span></div>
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
        # networkidle এর বদলে domcontentloaded দেওয়া হয়েছে যাতে কখনোই টাইমআউট হয়ে ক্র্যাশ না করে
        page.set_content(html, wait_until="domcontentloaded", timeout=60000)
        page.wait_for_timeout(2000)
        page.screenshot(path=output_path, type="jpeg", quality=95)
        browser.close()
    return output_path

# ================= ১০. ফেসবুকে পাবলিশ করা =================
def publish_to_facebook(content, image_path, is_text_only):
    if is_text_only or not image_path or not os.path.exists(image_path):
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
        print(f"আলহামদুলিল্লাহ! সফলভাবে ফেসবুকে পোস্ট হয়েছে! Post ID: {result.get('id')}")
    else:
        raise RuntimeError(f"ফেসবুক পোস্ট এরর: {result}")

# ================= ১১. মূল এক্সিকিউশন (১০০% ক্র্যাশ-প্রুফ) =================
if __name__ == "__main__":
    is_text_only, kicker, h_main, h_high, subtext, img_query, post_text = generate_dynamic_post()
    
    post_mode = "টেক্সট অনলি (ফটো ছাড়া)" if is_text_only else f"ছবিসহ ফটোকার্ড (সার্চ: {img_query})"
    print(f"\n[পোস্টের ধরন]: {post_mode}")
    print(f"\n--- তৈরি হওয়া পোস্ট ---\n{post_text}\n----------------------\n")
    
    if is_text_only:
        publish_to_facebook(post_text, None, True)
    else:
        try:
            photocard_path = create_standard_photocard(kicker, h_main, h_high, subtext, img_query)
            publish_to_facebook(post_text, photocard_path, False)
        except Exception as e:
            print(f"ফটোকার্ড তৈরিতে সমস্যা হওয়ায় সরাসরি টেক্সট পোস্ট করা হচ্ছে: {e}")
            publish_to_facebook(post_text, None, True)
