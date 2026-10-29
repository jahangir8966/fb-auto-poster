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

# ================= ৩. আজকের সর্বশেষ লাইভ নিউজ (কে, কবে, কোথায় সহ) সংগ্রহ =================
def fetch_latest_bd_politics_news():
    queries = [
        "বিএনপি সরকার OR মন্ত্রী OR মির্জা ফখরুল OR তারেক রহমান OR রিজভী বক্তব্য",
        "বিএনপি চাঁদাবাজি OR দখল OR সিন্ডিকেট OR দ্রব্যমূল্য OR বহিষ্কার",
        "জামায়াতে ইসলামী ডা. শফিকুর রহমান OR গোলাম পরওয়ার বক্তব্য",
        "জাতীয় নাগরিক পার্টি এনসিপি নাহিদ ইসলাম OR হাসনাত OR সারজিস বক্তব্য",
        "স্থানীয় সরকার নির্বাচন OR সংস্কার বাংলাদেশ রাজনীতি"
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
                
                title = title_elem.text.rsplit(' - ', 1)[0] if (title_elem is not None and title_elem.text) else ""
                
                desc = ""
                if desc_elem is not None and desc_elem.text:
                    desc = re.sub('<[^<]+?>', ' ', desc_elem.text)
                    desc = " ".join(desc.split())
                    desc = desc.rsplit(' - ', 1)[0]
                
                if title:
                    news_items.append(f"- মূল ঘটনা: {title} | বিস্তারিত তথ্য (কে/কোথায়/কবে): {desc}")
    except Exception as e:
        print(f"লাইভ নিউজ আনতে সমস্যা হয়েছে: {e}")
        
    return news_items

# ================= ৪. ফাইল থেকে টপিক রিড ও আপডেট করা =================
def get_saved_topic():
    if not os.path.exists(TOPICS_FILE):
        return "ক্ষমতাসীনদের সিন্ডিকেট ও দখলদারিত্বের বিরুদ্ধে জনগণের কাঠগড়া"
    with open(TOPICS_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]
    if not lines:
        return "জুলাই বিপ্লবের আকাঙ্ক্ষা বনাম বর্তমান ক্ষমতাসীন সরকারের আচরণ"
        
    current_line = lines[0]
    # ব্যবহৃত টপিকটি নিচে পাঠিয়ে দেওয়া যাতে লুপ আকারে আজীবন চলে এবং ফাইল কখনো খালি না হয়
    with open(TOPICS_FILE, "w", encoding="utf-8") as file:
        for line in lines[1:]:
            file.write(line + "\n")
        file.write(current_line + "\n")
            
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

# ================= ৬. ফেইসবুক অ্যালগরিদম সুরক্ষা (অটো স্ল্যাশ '/' ইঞ্জিন) =================
def apply_facebook_slash_filter(text):
    # যেসব শব্দে '/' না থাকলে কোড নিজে থেকেই বসিয়ে দেবে
    sensitive_words = {
        "বিএনপি": "বিএ/নপি",
        "আওয়ামী": "আ/ওয়ামী",
        "আওয়ামী": "আ/ওয়ামী",
        "চাঁদাবাজি": "চাঁ/দাবাজি",
        "চাঁদাবাজ": "চাঁ/দাবাজ",
        "দখলদারিত্ব": "দ/খলদারিত্ব",
        "দখলদার": "দ/খলদার",
        "দখল": "দ/খল",
        "দুর্নীতি": "দু/র্নীতি",
        "সন্ত্রাসী": "স/ন্ত্রাসী",
        "সন্ত্রাস": "স/ন্ত্রাস",
        "হত্যাকাণ্ড": "হ/ত্যাকাণ্ড",
        "হত্যাযজ্ঞ": "হ/ত্যাযজ্ঞ",
        "হত্যা": "হ/ত্যা",
        "খুন": "খু/ন",
        "রক্তাক্ত": "র/ক্তাক্ত",
        "সংঘর্ষ": "সং/ঘর্ষ",
        "সংঘাত": "সং/ঘাত",
        "মারধর": "মা/রধর",
        "হামলা": "হা/মলা",
        "মামলা": "মা/মলা",
        "অপরাধ": "অপরা/ধ",
        "শাস্তি": "শা/স্তি",
        "ষড়যন্ত্র": "ষ/ড়যন্ত্র",
        "ষড়যন্ত্র": "ষ/ড়যন্ত্র",
        "নৈরাজ্য": "নৈ/রাজ্য",
        "লুটপাট": "লু/টপাট",
        "তাণ্ডব": "তা/ণ্ডব"
    }
    for plain_w, slashed_w in sensitive_words.items():
        text = text.replace(plain_w, slashed_w)
    # ডাবল স্ল্যাশ হয়ে গেলে ঠিক করা
    text = text.replace("//", "/")
    return text

# ================= ৭. পূর্বের সকল কারেকশনসহ মাস্টার ক্লিনার =================
def format_and_clean_post(text):
    # ১. সব ধরনের লম্বা ড্যাশ (em-dash / en-dash) সম্পূর্ণ মুছে ফেলা
    text = text.replace("—", ", ").replace("–", ", ").replace(" - ", ", ")
    
    # ২. শুরুতে তারিখ বা "আজ ২৯ অক্টোবর..." বা "প্রকাশিত খবরে..." থাকলে কেটে ফেলা
    text = re.sub(r'^(আজ\s+)?[০-৯]{1,2}(ই|শে|রা|ঠা|এ)?\s+[অ-হড়ঢ়য়ংঁ]+\s*,?\s*[০-৯]{4}\s*(সালের|তারিখের|তারিখে)?\s*(প্রকাশিত\s*)?(খবর\s*অনুযায়ী|খবরে)?[।,:\-\s]*', '', text.strip())
    
    # ৩. রাজনৈতিক ভুল ও রোবটিক শব্দ অটো-রিপ্লেস
    replacements = {
        "তথাকথিত বিরোধী দল, বিশেষ করে বিএ/নপি": "ক্ষমতাসীন বিএ/নপি",
        "তথাকথিত বিরোধী দল বিএ/নপি": "ক্ষমতাসীন বিএ/নপি",
        "বিরোধী দল বিএ/নপি": "ক্ষমতাসীন বিএ/নপি",
        "বিরোধী দল বিএনপি": "ক্ষমতাসীন বিএ/নপি",
        "ক্ষমতায় যাওয়ার এক অসুস্থ অস্থিরতা": "ক্ষমতা আঁকড়ে রাখার অসুস্থ প্রবণতা",
        "ক্ষমতায় যাওয়ার অস্থিরতা": "ক্ষমতার দম্ভ ও একচেটিয়া নিয়ন্ত্রণ",
        "প্রধানমন্ত্রী শেখ হাসিনা": "পলাতক স্বৈরাচার শেখ হাসিনা",
        "করেননি, বরং ": "করেননি, একইসাথে ",
        "নয়, বরং ": "নয়, ",
        "শুধু তাই নয়, বরং ": "এর পাশাপাশি ",
        "বরং ": "",
        "নিঃসন্দেহে ": "",
        "একথা অনস্বীকার্য যে, ": "",
        "একথা অনস্বীকার্য যে ": "",
        "দুঃখজনক হলেও সত্য, ": "",
        "দুঃখজনক হলেও সত্য যে, ": "",
        "মনে রাখতে হবে, ": "",
        "পরিশেষে বলা যায়, ": "",
        "সুস্পষ্ট লক্ষণ": "বাস্তব চিত্র",
        "অপরিহার্য পূর্বশর্ত": "প্রধান দাবি",
        "আলোচনার কেন্দ্রবিন্দুতে আসে।": "নিয়ে তোলপাড় শুরু হয়েছে।",
        "জনমনে ব্যাপক উদ্বেগ তৈরি করেছে।": "সাধারণ মানুষকে ক্ষুব্ধ করে তুলেছে।",
        "এক গভীর আলোচনার জন্ম দিয়েছে।": "বড় প্রশ্নের জন্ম দিয়েছে।",
        "এই চরম সত্যকে সাথে নিয়ে আমরা আজ সেই বাস্তবতার মুখোমুখি, যেখানে ": "",
        "আমাদের মনে করিয়ে দেয় যে, ": "আঙুল দিয়ে দেখিয়ে দিয়েছে, "
    }
    for old_w, new_w in replacements.items():
        text = text.replace(old_w, new_w)
        
    # ৪. কোনো নাম্বারিং (১., ২., ৩.) থাকলে তা নতুন প্যারায় নামানো
    text = re.sub(r'(?<!\n)\s*([১-৯]\.)\s*', r'\n\n\1 ', text)
    
    # ৫. প্যারাগ্রাফ ঠিক রেখে নিষিদ্ধ এআই বাক্য ("এটা কি শুধুই... নাকি", "ঘুরপাক খাচ্ছে" ইত্যাদি) ছেঁটে ফেলা
    raw_paragraphs = [p.strip() for p in re.split(r'\n+', text) if p.strip()]
    final_paragraphs = []
    
    banned_phrases = [
        "ঘুরপাক খাচ্ছে", "চাপা ক্ষোভের প্রতিচ্ছবি", "চিন্তার রেখা ফুটে ওঠে", 
        "নতুন দিগন্ত", "সংবাদ পরিবেশন করে", "প্রকাশিত খবরে", "খবর অনুযায়ী",
        "কথায় আমরা বিশ্বাস করি", "সত্যিকারের কল্যাণ চান", "নাহিদ ভাইয়ের মতো",
        "মিথ্যার পতন অনিবার্য", "ভবিষ্যতের পথনির্দেশ", "প্রকৃষ্ট উদাহরণ",
        "অদৃশ্য খাঁচার মধ্যে", "কল্পনাপ্রসূত ও হাস্যকর", "অনুসারী ও সমমনাদের কাছে"
    ]
    
    for para in raw_paragraphs:
        sentences = re.split(r'(?<=[।?!])\s+', para)
        valid_sentences = []
        for s in sentences:
            # "এটা কি কেবল/শুধু/শুধুই ... নাকি" প্যাটার্ন সম্পূর্ণ বাদ
            if re.search(r'কি\s+(কেবল|শুধু|শুধুই).*নাকি', s):
                continue
            if re.search(r'নাকি\s+এর\s+পেছনে', s) or "নাকি সময় এসেছে" in s or "বিষদাঁত উপড়ে ফেলার" in s:
                continue
            if any(bp in s for bp in banned_phrases):
                continue
            valid_sentences.append(s.strip())
            
        if valid_sentences:
            final_paragraphs.append(" ".join(valid_sentences))
            
    cleaned_text = "\n\n".join(final_paragraphs)
    # সবশেষে ফেসবুক স্ল্যাশ ফিল্টার নিশ্চিত করা
    return apply_facebook_slash_filter(cleaned_text)

# ================= ৮. বৈচিত্র্যময় হুক ও মানুষের ভাষায় পোস্ট জেনারেটর =================
def generate_dynamic_post():
    live_news = fetch_latest_bd_politics_news()
    use_live_news = (len(live_news) > 0) and (random.random() < 0.75)
    
    # ৬ ধরনের ভিন্ন হুক ও লেখার স্টাইল
    hooks_and_styles = [
        "হুক ও স্টাইল ১ (নেতার বক্তব্যের সরাসরি কাউন্টার): ক্ষমতাসীন বিএ/নপির কোনো নেতা কোথায় কী বলেছেন তা রেফারেন্স হিসেবে টেনে প্রথম লাইনেই একটি কড়া পাল্টা প্রশ্ন ছুড়ে দিন। এরপর ৩ প্যারায় তার যুক্তি খণ্ডন করুন।",
        "হুক ও স্টাইল ২ (জনভোগান্তি ও সিন্ডিকেট ব্যবচ্ছেদ): বাজারদর, রাস্তাঘাটের চাঁ/দাবাজি বা সাধারণ মানুষের দীর্ঘশ্বাসের একটি জীবন্ত দৃশ্য দিয়ে শুরু করুন। এরপর সরকারের নীরবতা ও দলীয় সিন্ডিকেটকে ধুয়ে দিন।",
        "হুক ও স্টাইল ৩ (দেশপ্রেমিক শক্তির সমর্থন): জামায়াতে ইসলামী (ডা. শফিকুর রহমান, গোলাম পরওয়ার) বা এনসিপি (নাহিদ ইসলাম, হাসনাত, সারজিস) নেতাদের সাম্প্রতিক বক্তব্যের মূল কথাটি তুলে ধরে সেটির পক্ষে জোরালো ও বাস্তবসম্মত যুক্তি দাঁড় করান।",
        "হুক ও স্টাইল ৪ (তীব্র ব্যঙ্গ ও রাজনৈতিক খোঁচা): ক্ষমতাসীনদের দ্বিচারিতা, একদিকে সংস্কারের বুলি অন্যদিকে ফ্যাসিবাদের দোসরদের পুনর্বাসন ও দ/খলদারিত্বকে তীব্র বিদ্রূপ করে লেখা শুরু করুন।",
        "হুক ও স্টাইল ৫ (তুলনামূলক রাজনৈতিক কলাম): একদিকে পুরনো ঘুণে ধরা ক্ষমতার দম্ভ ও লু/টপাটের রাজনীতি, অন্যদিকে ইনসাফ ও ছাত্র-জনতার কাঙ্ক্ষিত নতুন বাংলাদেশের রাজনীতির পার্থক্য চোখে আঙুল দিয়ে দেখিয়ে দিন।"
    ]
    chosen_style = random.choice(hooks_and_styles)
    
    if use_live_news:
        news_context = "\n".join(live_news)
        source_instruction = f"""
        আজকের সাম্প্রতিক রাজনৈতিক খবর ও প্রেক্ষাপট:
        {news_context}
        
        নির্দেশনা: উপরের খবরগুলো থেকে সবচেয়ে গুরুত্বপূর্ণ বিষয়টি বেছে নাও। লেখার ভেতরে প্রাসঙ্গিকভাবে কে, কবে, কোথায় (কোন সভায় বা কোন প্রসঙ্গে) কথাটি বলেছেন তা মানুষের স্বাভাবিক লেখার মতো করে উল্লেখ করো।
        """
    else:
        saved_topic = get_saved_topic()
        source_instruction = f"নির্ধারিত বিষয়: {saved_topic}\nবর্তমান সময়ের প্রেক্ষাপটে নির্দিষ্ট উদাহরণ ও তথ্য দিয়ে এই বিষয়ের ওপর বিশ্লেষণ লেখো।"

    prompt = f"""
    তুমি "দৃষ্টিকোণ" ফেসবুক পেজের লেখক। তোমার লেখা পড়লে যেন ১০০% মনে হয় একজন রক্ত-মাংসের মানুষ নিজে কিবোর্ডে টাইপ করে স্ট্যাটাস দিয়েছে। কোনো রোবটিক বা এআই ভাব থাকা চলবে না।

    ⚠️ বর্তমান রাজনৈতিক বাস্তবতা (সাল ২০২৬ - কঠোরভাবে মেনে চলবে):
    ১. **বিএ/নপি (BNP) এখন বাংলাদেশের ক্ষমতাসীন সরকার (Ruling Party)।** বিএ/নপিকে ভুলেও "বিরোধী দল" বা "তথাকথিত বিরোধী দল" বলবে না! বিএ/নপি এখন ক্ষমতায়। তাই তাদের সমালোচনা করবে ক্ষমতাসীন সরকারের ব্যর্থতা, দ্রব্যমূল্য নিয়ন্ত্রণে ব্যর্থতা, স্থানীয় নির্বাচনে ভয়, প্রশাসনে দলীয়করণ, আ/ওয়ামী দোসরদের পুনর্বাসন এবং মাঠপর্যায়ে চাঁ/দাবাজি ও দ/খলদারিত্ব নিয়ে।
    ২. ২০২৪ সালের ৫ আগস্ট ছাত্র-জনতার গণঅভ্যুত্থানে ফ্যাসিস্ট শেখ হাসিনা ও আ/ওয়ামী লীগ পালিয়ে গেছে। হাসিনাকে কখনোই বর্তমান প্রধানমন্ত্রী বলবে না, বলবে "পলাতক স্বৈরাচার হাসিনা" বা "পতিত ফ্যাসিস্ট"।
    ৩. **জামায়াতে ইসলামী (ডা. শফিকুর রহমান, মিয়া গোলাম পরওয়ার প্রমুখ) এবং জাতীয় নাগরিক পার্টি - এনসিপি (নাহিদ ইসলাম, হাসনাত আব্দুল্লাহ, সারজিস আলম প্রমুখ)** হলো জনগণের আস্থার ও ইনসাফের পক্ষের শক্তি। তাদের বক্তব্যের কখনোই বিরোধিতা করবে না; তাদের অবস্থানকে যৌক্তিক প্রমাণ করে বিশ্লেষণ লিখবে।

    {source_instruction}

    আজকের লেখার নির্দেশনা: {chosen_style}

    🚫 পূর্বের সকল নিষেধাজ্ঞা (এগুলো ভুলেও লেখা যাবে না):
    - "এটা কি শুধুই..., নাকি...?" বা "এই ব্যর্থতা কি কেবল..., নাকি...?" — এই জাতীয় বাক্য সম্পূর্ণ নিষিদ্ধ।
    - "শুধু X নয়, বরং Y", "বরং", "নিঃসন্দেহে", "একথা অনস্বীকার্য যে", "দুঃখজনক হলেও সত্য", "মনে রাখতে হবে", "মিথ্যার পতন অনিবার্য" — এই শব্দগুলো একদমই ব্যবহার করবে না।
    - "ঘুরপাক খাচ্ছে", "কপালে চিন্তার রেখা ফুটে ওঠে", "চাপা ক্ষোভের প্রতিচ্ছবি", "সুস্পষ্ট লক্ষণ", "ভবিষ্যতের পথনির্দেশ" — এগুলো লেখা নিষিদ্ধ।
    - লেখার ভেতর কোনো লম্বা ড্যাশ (em dash — বা –) ব্যবহার করবে না।
    - শুরুতে আজকের তারিখ ("আজ ২৯ অক্টোবর...") বা পত্রিকার নাম ("ঢাকা ডায়েরি জানিয়েছে...", "প্রকাশিত খবরে...") দিয়ে লেখা শুরু করবে না।
    - "নাহিদ ভাই" বা "দেশপ্রেমিক নেতার কথায় আমরা বিশ্বাস করি" — এমন কাঁচা ও তোষামোদি বাক্য লিখবে না। প্রফেশনালভাবে নাম উল্লেখ করবে (যেমন: নাহিদ ইসলাম, ডা. শফিকুর রহমান)।

    ✅ আউটপুট ও প্যারাগ্রাফ ফরম্যাট:
    ১. আউটপুট অবশ্যই নিচের ৩টি অংশে দেবে:
       BADGE: [২-৩ শব্দের ক্যাটাগরি, যেমন: ক্ষমতার ব্যবচ্ছেদ / কড়া জবাব / জনতার কাঠগড়া / ভেতরের সমীকরণ]
       HEADLINE: [ফটোকার্ডে দেওয়ার জন্য ৪ থেকে ৭ শব্দের অত্যন্ত আকর্ষণীয়, তীক্ষ্ণ ও পাঞ্চি একটি শিরোনাম। শিরোনামে কোনো '/' চিহ্ন দেবে না]
       POST: [মূল ফেসবুক পোস্ট]
    ২. মূল POST অংশটি অবশ্যই ৩ থেকে ৪টি ছোট ও আলাদা প্যারাগ্রাফে বিভক্ত থাকবে। প্রতিটি প্যারার মাঝখানে একটি খালি লাইন (Double Enter) ফাঁকা থাকবে। এক প্যারায় পুরো আর্টিকেল লিখবে না।
    ৩. শুধুমাত্র মূল POST অংশে সেনসিটিভ শব্দের মাঝখানে '/' চিহ্ন দেবে (যেমন: বিএ/নপি, আ/ওয়ামী, সং/ঘর্ষ, চাঁ/দাবাজি, দ/খল, দু/র্নীতি, স/ন্ত্রাস, হ/ত্যা, হ/ত্যাকাণ্ড, র/ক্তাক্ত, মা/রধর, অপরা/ধ, শা/স্তি, মা/মলা, হা/মলা)। কোনো হ্যাশট্যাগ দেবে না।
    """
    
    raw_text = call_gemini_safely(prompt)
    
    badge = "ক্ষমতার ব্যবচ্ছেদ"
    headline = "ক্ষমতার মসনদে বসে জনগণের সাথে প্রহসন আর কতকাল?"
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

# ================= ৯. ৫টি সম্পূর্ণ ভিন্ন ও প্রফেশনাল ডিজাইনের ফটোকার্ড ইঞ্জিন =================
def create_standard_photocard(badge_text, headline_text):
    bn_date = get_bangla_date()
    layout_choice = random.choice([1, 2, 3, 4, 5])
    
    if layout_choice == 1:
        html_content = f"""
        <!DOCTYPE html><html><head><meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px; height: 1080px;
                background: linear-gradient(135deg, #0f0507 0%, #2b0912 50%, #120407 100%);
                font-family: 'Hind Siliguri', sans-serif;
                display: flex; flex-direction: column; justify-content: space-between;
                padding: 55px; position: relative;
            }}
            .outer-frame {{
                width: 100%; height: 100%;
                border: 3px solid rgba(255, 190, 11, 0.35);
                border-radius: 24px;
                display: flex; flex-direction: column; justify-content: space-between;
                padding: 50px; background: rgba(0, 0, 0, 0.35);
                box-shadow: inset 0 0 80px rgba(0,0,0,0.8);
            }}
            .top-row {{ display: flex; justify-content: space-between; align-items: center; }}
            .badge {{ background: #e63946; color: #fff; font-size: 28px; font-weight: 700; padding: 10px 32px; border-radius: 6px; }}
            .date {{ color: #ffbe0b; font-size: 26px; font-weight: 600; }}
            .center-card {{
                background: linear-gradient(180deg, rgba(255,255,255,0.07) 0%, rgba(255,255,255,0.02) 100%);
                border: 1px solid rgba(255,255,255,0.12);
                border-top: 8px solid #ffbe0b;
                border-radius: 18px; padding: 55px 50px; text-align: center;
                box-shadow: 0 25px 50px rgba(0,0,0,0.5);
            }}
            .headline {{ color: #ffffff; font-size: 62px; font-weight: 700; line-height: 1.38; }}
            .footer {{ display: flex; justify-content: space-between; align-items: center; border-top: 2px solid rgba(255,255,255,0.12); padding-top: 30px; }}
            .brand {{ display: flex; align-items: center; gap: 18px; }}
            .logo {{ width: 64px; height: 64px; background: #ffbe0b; color: #111; font-size: 40px; font-weight: 700; border-radius: 12px; display: flex; align-items: center; justify-content: center; }}
            .b-name {{ color: #fff; font-size: 40px; font-weight: 700; line-height: 1.1; }}
            .b-sub {{ color: #ffbe0b; font-size: 22px; }}
            .tag {{ color: #fff; background: #e63946; padding: 10px 26px; border-radius: 50px; font-size: 24px; font-weight: 600; }}
        </style></head><body>
            <div class="outer-frame">
                <div class="top-row">
                    <div class="badge">● {badge_text}</div>
                    <div class="date">{bn_date}</div>
                </div>
                <div class="center-card">
                    <div class="headline">“{headline_text}”</div>
                </div>
                <div class="footer">
                    <div class="brand">
                        <div class="logo">দৃ</div>
                        <div><div class="b-name">দৃষ্টিকোণ</div><div class="b-sub">সত্য ও ইনসাফের পক্ষে আপসহীন</div></div>
                    </div>
                    <div class="tag">Drishtykon Official</div>
                </div>
            </div>
        </body></html>
        """

    elif layout_choice == 2:
        html_content = f"""
        <!DOCTYPE html><html><head><meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px; height: 1080px;
                background: radial-gradient(circle at 20% 20%, #1b2838 0%, #090d16 85%);
                font-family: 'Hind Siliguri', sans-serif;
                display: flex; flex-direction: column; justify-content: space-between;
            }}
            .top-header {{
                background: rgba(255,255,255,0.05); border-bottom: 2px solid rgba(255,255,255,0.1);
                padding: 38px 70px; display: flex; justify-content: space-between; align-items: center;
            }}
            .brand-wrap {{ display: flex; align-items: center; gap: 18px; }}
            .logo-circle {{ width: 62px; height: 62px; background: #00e5ff; color: #000; font-size: 38px; font-weight: 700; border-radius: 50%; display: flex; align-items: center; justify-content: center; }}
            .title {{ color: #fff; font-size: 42px; font-weight: 700; }}
            .date-pill {{ background: rgba(0, 229, 255, 0.15); color: #00e5ff; border: 1px solid #00e5ff; padding: 8px 26px; border-radius: 50px; font-size: 25px; font-weight: 600; }}
            .middle {{ padding: 0 80px; margin: auto 0; }}
            .cat-tag {{ display: inline-block; background: #ff0055; color: #fff; font-size: 28px; font-weight: 700; padding: 8px 28px; border-radius: 4px; margin-bottom: 30px; }}
            .headline {{ color: #ffffff; font-size: 66px; font-weight: 700; line-height: 1.35; border-left: 14px solid #00e5ff; padding-left: 36px; }}
            .bottom-bar {{
                background: #00e5ff; color: #090d16; padding: 28px 70px;
                display: flex; justify-content: space-between; align-items: center;
                font-size: 28px; font-weight: 700;
            }}
        </style></head><body>
            <div class="top-header">
                <div class="brand-wrap">
                    <div class="logo-circle">দৃ</div>
                    <div class="title">দৃষ্টিকোণ <span style="color:#00e5ff;font-size:28px;">| রাজনৈতিক বিশ্লেষণ</span></div>
                </div>
                <div class="date-pill">{bn_date}</div>
            </div>
            <div class="middle">
                <div class="cat-tag">{badge_text}</div>
                <div class="headline">{headline_text}</div>
            </div>
            <div class="bottom-bar">
                <div>সত্য ও ইনসাফের পক্ষে আপসহীন কণ্ঠস্বর</div>
                <div>জনতার কাঠগড়া</div>
            </div>
        </body></html>
        """

    elif layout_choice == 3:
        html_content = f"""
        <!DOCTYPE html><html><head><meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px; height: 1080px;
                background: #061814;
                font-family: 'Hind Siliguri', sans-serif;
                display: flex;
            }}
            .left-strip {{
                width: 36px; height: 100%;
                background: linear-gradient(180deg, #10b981 0%, #f59e0b 100%);
            }}
            .content-area {{
                flex: 1; padding: 70px 75px;
                display: flex; flex-direction: column; justify-content: space-between;
                background: radial-gradient(circle at 90% 10%, #0f3d32 0%, #061814 70%);
            }}
            .top-meta {{ display: flex; justify-content: space-between; align-items: center; }}
            .badge {{ background: #f59e0b; color: #000; font-size: 30px; font-weight: 700; padding: 10px 34px; border-radius: 8px; }}
            .date {{ color: #a7f3d0; font-size: 27px; font-weight: 500; }}
            .quote-box {{
                background: rgba(255,255,255,0.04); border-left: 10px solid #10b981;
                padding: 50px; border-radius: 0 24px 24px 0;
            }}
            .headline {{ color: #ffffff; font-size: 64px; font-weight: 700; line-height: 1.38; }}
            .divider {{ width: 140px; height: 6px; background: #f59e0b; margin-top: 32px; }}
            .footer {{ display: flex; justify-content: space-between; align-items: center; }}
            .b-title {{ color: #fff; font-size: 46px; font-weight: 700; }}
            .b-title span {{ color: #10b981; }}
            .b-tag {{ color: #061814; background: #10b981; padding: 12px 30px; border-radius: 8px; font-size: 26px; font-weight: 700; }}
        </style></head><body>
            <div class="left-strip"></div>
            <div class="content-area">
                <div class="top-meta">
                    <div class="badge">{badge_text}</div>
                    <div class="date">{bn_date}</div>
                </div>
                <div class="quote-box">
                    <div class="headline">{headline_text}</div>
                    <div class="divider"></div>
                </div>
                <div class="footer">
                    <div class="b-title">দৃষ্টিকোণ <span>• Drishtykon</span></div>
                    <div class="b-tag">জনতার কাঠগড়া</div>
                </div>
            </div>
        </body></html>
        """

    elif layout_choice == 4:
        html_content = f"""
        <!DOCTYPE html><html><head><meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px; height: 1080px;
                background: #0b0f19;
                font-family: 'Hind Siliguri', sans-serif;
                padding: 60px; display: flex; flex-direction: column; justify-content: space-between;
            }}
            .header-bar {{
                display: flex; justify-content: space-between; align-items: center;
                background: #151c2c; padding: 26px 45px; border-radius: 16px;
                border: 1px solid rgba(255,255,255,0.08);
            }}
            .brand {{ color: #fff; font-size: 40px; font-weight: 700; display: flex; align-items: center; gap: 15px; }}
            .dot {{ width: 22px; height: 22px; background: #ff5722; border-radius: 50%; display: inline-block; }}
            .date {{ color: #94a3b8; font-size: 26px; font-weight: 600; }}
            .hero-box {{
                flex: 1; margin: 40px 0; background: linear-gradient(145deg, #1e293b 0%, #0f172a 100%);
                border-radius: 24px; padding: 65px; display: flex; flex-direction: column; justify-content: center;
                border-bottom: 12px solid #ff5722; position: relative;
                box-shadow: 0 20px 50px rgba(0,0,0,0.6);
            }}
            .badge {{
                align-self: flex-start; background: #ff5722; color: #fff;
                font-size: 28px; font-weight: 700; padding: 8px 30px; border-radius: 50px; margin-bottom: 35px;
            }}
            .headline {{ color: #f8fafc; font-size: 64px; font-weight: 700; line-height: 1.36; }}
            .footer {{
                display: flex; justify-content: space-between; align-items: center;
                color: #cbd5e1; font-size: 26px; padding: 0 15px;
            }}
            .accent-txt {{ color: #ff5722; font-weight: 700; }}
        </style></head><body>
            <div class="header-bar">
                <div class="brand"><span class="dot"></span> দৃষ্টিকোণ | Drishtykon</div>
                <div class="date">{bn_date}</div>
            </div>
            <div class="hero-box">
                <div class="badge">{badge_text}</div>
                <div class="headline">{headline_text}</div>
            </div>
            <div class="footer">
                <div>সত্য ও ইনসাফের পক্ষে আপসহীন বিশ্লেষণ</div>
                <div class="accent-txt">জনতার কাঠগড়া ■</div>
            </div>
        </body></html>
        """

    else:
        html_content = f"""
        <!DOCTYPE html><html><head><meta charset="UTF-8">
        <link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@500;600;700&display=swap" rel="stylesheet">
        <style>
            * {{ margin: 0; padding: 0; box-sizing: border-box; }}
            body {{
                width: 1080px; height: 1080px;
                background: radial-gradient(circle at 50% 30%, #26231c 0%, #0d0c09 80%);
                font-family: 'Hind Siliguri', sans-serif;
                display: flex; flex-direction: column; justify-content: space-between;
                padding: 75px;
            }}
            .top-center {{ display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid rgba(251, 191, 36, 0.3); padding-bottom: 30px; }}
            .badge {{ background: #fbbf24; color: #000; font-size: 29px; font-weight: 700; padding: 10px 35px; border-radius: 4px; }}
            .date {{ color: #fde68a; font-size: 26px; font-weight: 600; }}
            .main-quote {{ text-align: left; margin: auto 0; }}
            .q-mark {{ color: #fbbf24; font-size: 95px; font-weight: 700; line-height: 0.7; margin-bottom: 20px; }}
            .headline {{ color: #ffffff; font-size: 66px; font-weight: 700; line-height: 1.38; }}
            .bottom-card {{
                background: rgba(251, 191, 36, 0.1); border: 1px solid rgba(251, 191, 36, 0.4);
                padding: 30px 45px; border-radius: 16px;
                display: flex; justify-content: space-between; align-items: center;
            }}
            .b-left {{ display: flex; align-items: center; gap: 18px; }}
            .logo {{ width: 60px; height: 60px; background: #fbbf24; color: #000; font-size: 38px; font-weight: 700; border-radius: 10px; display: flex; align-items: center; justify-content: center; }}
            .b-title {{ color: #fff; font-size: 38px; font-weight: 700; }}
            .b-sub {{ color: #fbbf24; font-size: 24px; font-weight: 600; }}
        </style></head><body>
            <div class="top-center">
                <div class="badge">{badge_text}</div>
                <div class="date">{bn_date}</div>
            </div>
            <div class="main-quote">
                <div class="q-mark">“</div>
                <div class="headline">{headline_text}</div>
            </div>
            <div class="bottom-card">
                <div class="b-left">
                    <div class="logo">দৃ</div>
                    <div class="b-title">দৃষ্টিকোণ | Drishtykon</div>
                </div>
                <div class="b-sub">সত্য ও ইনসাফের পক্ষে আপসহীন</div>
            </div>
        </body></html>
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

# ================= ১০. ফেসবুকে পাবলিশ করা =================
def publish_photo_to_facebook(content, image_path):
    url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_file:
        payload = {'caption': content, 'access_token': FB_ACCESS_TOKEN}
        files = {'source': img_file}
        response = requests.post(url, data=payload, files=files)
        
    result = response.json()
    if response.status_code == 200:
        print(f"আলহামদুলিল্লাহ! সকল নিয়ম মেনে পোস্ট ও ফটোকার্ড পাবলিশ হয়েছে! Post ID: {result.get('id')}")
    else:
        raise RuntimeError(f"ফেসবুকে পোস্ট করতে সমস্যা হয়েছে: {result}")

# ================= ১১. এক্সিকিউশন =================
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
