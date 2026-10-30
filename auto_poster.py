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

# ================= ৩. বৈচিত্র্যময় ও আনকোরা সিঙ্গেল নিউজ সংগ্রহ (ডুপ্লিকেট রোধকসহ) =================
def get_unique_single_news():
    # ১২টি সম্পূর্ণ ভিন্ন ভিন্ন রাজনৈতিক ও জনগুরুত্বপূর্ণ বিট (যাতে একই বিষয়ের রিপিট না হয়)
    diverse_queries = [
        "দ্রব্যমূল্য OR বাজার সিন্ডিকেট OR নিত্যপণ্য বাংলাদেশ",
        "বিএনপি নেতা বহিষ্কার OR শোকজ OR অভ্যন্তরীণ কোন্দল",
        "চাঁদাবাজি OR দখল OR টেন্ডারবাজি বাংলাদেশ",
        "মির্জা ফখরুল OR রুহুল কবির রিজভী OR আমীর খসরু বক্তব্য",
        "জামায়াতে ইসলামী শফিকুর রহমান OR গোলাম পরওয়ার বক্তব্য",
        "জাতীয় নাগরিক পার্টি এনসিপি নাহিদ ইসলাম OR হাসনাত আব্দুল্লাহ OR সারজিস",
        "পুলিশ প্রশাসন OR সচিবালয় OR রদবদল বাংলাদেশ",
        "নির্বাচন কমিশন OR স্থানীয় সরকার নির্বাচন বাংলাদেশ",
        "বিদ্যুৎ জ্বালানি OR গ্যাস সংকট OR ব্যাংকিং খাত বাংলাদেশ",
        "ঢাকা বিশ্ববিদ্যালয় OR ক্যাম্পাস রাজনীতি OR ছাত্রদল OR ছাত্রশিবির",
        "আদালত OR জামিন OR মামলা বাংলাদেশ রাজনীতি",
        "উপদেষ্টা OR মন্ত্রণালয় OR সরকারি সিদ্ধান্ত বাংলাদেশ"
    ]
    random.shuffle(diverse_queries)
    
    posted_titles = set()
    if os.path.exists(HISTORY_FILE):
        with open(HISTORY_FILE, "r", encoding="utf-8") as f:
            posted_titles = set(line.strip() for line in f if line.strip())

    headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
    
    for q in diverse_queries[:4]:
        encoded_q = urllib.parse.quote(q)
        rss_url = f"https://news.google.com/rss/search?q={encoded_q}+when:1d&hl=bn&gl=BD&ceid=BD:bn"
        try:
            resp = requests.get(rss_url, headers=headers, timeout=12)
            if resp.status_code == 200:
                root = ET.fromstring(resp.content)
                items = root.findall('.//item')
                random.shuffle(items)
                for item in items[:6]:
                    title_elem = item.find('title')
                    desc_elem = item.find('description')
                    if title_elem is None or not title_elem.text:
                        continue
                    
                    clean_title = title_elem.text.rsplit(' - ', 1)[0].strip()
                    if clean_title in posted_titles:
                        continue
                        
                    desc = ""
                    if desc_elem is not None and desc_elem.text:
                        desc = re.sub('<[^<]+?>', ' ', desc_elem.text)
                        desc = " ".join(desc.split()).rsplit(' - ', 1)[0]
                        
                    # মেমোরিতে সেভ রাখা যাতে একই খবর নিয়ে দ্বিতীয়বার পোস্ট না হয়
                    with open(HISTORY_FILE, "a", encoding="utf-8") as f:
                        f.write(clean_title + "\n")
                        
                    return f"মূল খবর: {clean_title}\nবিস্তারিত তথ্য: {desc}"
        except Exception as e:
            print(f"নিউজ সার্চ এরর: {e}")
            
    return None

# ================= ৪. ফাইল থেকে টপিক রিড করা =================
def get_saved_topic():
    if not os.path.exists(TOPICS_FILE):
        return "বাজার সিন্ডিকেট ও সাধারণ মানুষের নাভিশ্বাস: সরকারের দায় কোথায়?"
    with open(TOPICS_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]
    if not lines:
        return "প্রশাসনের দলীয়করণ বনাম সাধারণ মানুষের ন্যায়বিচার পাওয়ার অধিকার"
        
    current_line = lines[0]
    with open(TOPICS_FILE, "w", encoding="utf-8") as file:
        for line in lines[1:]:
            file.write(line + "\n")
        file.write(current_line + "\n")
            
    if "|" in current_line:
        return current_line.split("|")[0].strip()
    return current_line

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

# ================= ৬. ফেইসবুক অ্যালগরিদম সুরক্ষা (অটো স্ল্যাশ '/' ইঞ্জিন) =================
def apply_facebook_slash_filter(text):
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
        "তাণ্ডব": "তা/ণ্ডব",
        "হুমকি": "হু/মকি",
        "অবিচার": "অ/বিচার"
    }
    for plain_w, slashed_w in sensitive_words.items():
        text = text.replace(plain_w, slashed_w)
    text = text.replace("//", "/")
    return text

# ================= ৭. মাস্টার ক্লিনার (যান্ত্রিক ও ক্লিশে বাক্য ছাঁকনি) =================
def format_and_clean_post(text):
    text = text.replace("—", ", ").replace("–", ", ").replace(" - ", ", ")
    text = re.sub(r'^(আজ\s+)?[০-৯]{1,2}(ই|শে|রা|ঠা|এ)?\s+[অ-হড়ঢ়য়ংঁ]+\s*,?\s*[০-৯]{4}\s*(সালের|তারিখের|তারিখে)?\s*(প্রকাশিত\s*)?(খবর\s*অনুযায়ী|খবরে)?[।,:\-\s]*', '', text.strip())
    
    replacements = {
        "তথাকথিত বিরোধী দল, বিশেষ করে বিএ/নপি": "ক্ষমতাসীন বিএ/নপি",
        "বিরোধী দল বিএ/নপি": "ক্ষমতাসীন বিএ/নপি",
        "বিরোধী দল বিএনপি": "ক্ষমতাসীন বিএ/নপি",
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
        "পরিশেষে বলা যায়, ": ""
    }
    for old_w, new_w in replacements.items():
        text = text.replace(old_w, new_w)
        
    raw_paragraphs = [p.strip() for p in re.split(r'\n+', text) if p.strip()]
    final_paragraphs = []
    
    # স্ক্রিনশটে ধরা পড়া সব ক্লিশে ও যান্ত্রিক বাক্য ব্লক লিস্ট
    banned_phrases = [
        "গণঅভ্যুত্থানের পর মানুষের মনে যে",
        "গণঅভ্যুত্থান যখন পুরনো দিনের",
        "পলাতক স্বৈরাচার হাসিনার পতনের",
        "নতুন এক বাংলাদেশের স্বপ্ন দেখিয়েছিল",
        "গভীর এক আশা জেগেছিল",
        "পদ্মার ওপারে কি যমুনা",
        "নতুন মোড়কে ফিরে আসে",
        "গভীর প্রশ্ন তৈরি হয়েছে",
        "ঘুরপাক খাচ্ছে",
        "চাপা ক্ষোভের প্রতিচ্ছবি",
        "চিন্তার রেখা ফুটে ওঠে",
        "নতুন দিগন্ত",
        "প্রকাশিত খবরে",
        "খবর অনুযায়ী",
        "কথায় আমরা বিশ্বাস করি",
        "সত্যিকারের কল্যাণ চান",
        "মিথ্যার পতন অনিবার্য",
        "জাঁতাকলে পিষ্ট"
    ]
    
    for para in raw_paragraphs:
        sentences = re.split(r'(?<=[।?!])\s+', para)
        valid_sentences = []
        for s in sentences:
            if re.search(r'কি\s+(কেবল|শুধু|শুধুই).*নাকি', s):
                continue
            if re.search(r'কি\s+(কেবল|শুধু|শুধুই)\s+.*সীমাবদ্ধ', s):
                continue
            if re.search(r'নাকি\s+এর\s+পেছনে', s) or "নাকি সময় এসেছে" in s or "বিষদাঁত উপড়ে ফেলার" in s:
                continue
            if any(bp in s for bp in banned_phrases):
                continue
            valid_sentences.append(s.strip())
            
        if valid_sentences:
            final_paragraphs.append(" ".join(valid_sentences))
            
    cleaned_text = "\n\n".join(final_paragraphs)
    return apply_facebook_slash_filter(cleaned_text)

# ================= ৮. ৬টি ভিন্ন মানবিক ফরম্যাটে পোস্ট জেনারেটর =================
def generate_dynamic_post():
    single_news = get_unique_single_news()
    
    # ৬টি সম্পূর্ণ আলাদা ফরম্যাট ও দৈর্ঘ্য (যাতে কোনো দুটি পোস্ট একই রকম না হয়)
    post_formats = [
        {
            "name": "ফরম্যাট ১: ছোট ও তীক্ষ্ণ ওয়ান-পাঞ্চ স্ট্যাটাস (Short & Punchy)",
            "instruction": "মাত্র ২ প্যারাগ্রাফে (সব মিলিয়ে ৭০-৯০ শব্দে) অত্যন্ত কড়া ও সরাসরি একটি স্ট্যাটাস লেখো। কোনো লম্বা রচনা লিখবে না। প্রথম লাইনেই মূল ঘটনা বা বক্তব্যটি ধরে তীব্র খোঁচা বা কাউন্টার দেবে, আর দ্বিতীয় প্যারায় আসল সত্যটা চোখে আঙুল দিয়ে দেখিয়ে শেষ করবে।"
        },
        {
            "name": "ফরম্যাট ২: উক্তি বনাম মাঠের বাস্তবতা (Quote vs Reality)",
            "instruction": "প্রথম প্যারায় আলোচিত নেতার বক্তব্য বা সরকারি দাবিটি কোটেশনে তুলে ধরো (কে, কোথায় বলেছেন উল্লেখসহ)। এরপর দ্বিতীয় ও তৃতীয় প্যারায় মাঠের রূঢ় বাস্তবতা দিয়ে সেই বক্তব্যের ধাপ্পাবাজি বা যৌক্তিকতা ব্যবচ্ছেদ করো।"
        },
        {
            "name": "ফরম্যাট ৩: সরাসরি প্রশ্নবাণ ও জবাবদিহিতা (Direct Interrogation)",
            "instruction": "ঘটনাটি সংক্ষেপে প্রথম প্যারায় উল্লেখ করে পরবর্তী ২ প্যারায় সংশ্লিষ্ট নেতা বা ক্ষমতাসীনদের উদ্দেশ্যে ৩-৪টি সুনির্দিষ্ট, চাঁছাছোলা ও অস্বস্তিকর প্রশ্ন ছুড়ে দাও, যার উত্তর দেওয়ার সাহস তাদের নেই।"
        },
        {
            "name": "ফরম্যাট ৪: পিনাকী/অ্যাক্টিভিস্ট স্টাইল ইনসাইডার থ্রিলার (Storytelling)",
            "instruction": "কথ্য ও প্রমিত বাংলার মিশেলে একদম মানুষের মুখের ভাষায় (যেমন: 'ব্যাপারটা খেয়াল করেছেন?', 'হিসাবটা খুব পরিষ্কার') ঘটনাটির পেছনের আসল রাজনৈতিক খেলা ও সমীকরণ ৩টি ছোট প্যারায় খুলে বলো।"
        },
        {
            "name": "ফরম্যাট ৫: নাগরিকের রোজনামচা ও ক্ষোভ (Citizen's Ground Reality)",
            "instruction": "কোনো তাত্ত্বিক কথা না বলে সরাসরি এই ঘটনাটি সাধারণ মানুষ, বাজার, অফিস-আদালত বা রাজপথে কী প্রভাব ফেলছে তা নিয়ে একদম বাস্তববাদী ৩টি অনুচ্ছেদে ক্ষোভ প্রকাশ করো।"
        },
        {
            "name": "ফরম্যাট ৬: পয়েন্ট-বাই-পয়েন্ট ফ্যাক্টচেক ও কাউন্টার (Bullet Dissection)",
            "instruction": "প্রথম প্যারায় ২ লাইনে মূল ঘটনাটি বলো। এরপর '◾' চিহ্ন দিয়ে ৩টি আলাদা ছোট প্যারায় এই ঘটনার ৩টি দিক বা অসঙ্গতি একদম পয়েন্ট আকারে ভেঙে দেখাও।"
        }
    ]
    chosen_format = random.choice(post_formats)
    
    if single_news:
        source_instruction = f"""
        আজকের সুনির্দিষ্ট খবর (শুধুমাত্র এই একটি ঘটনা নিয়েই লিখবে, অন্য কোনো অপ্রাসঙ্গিক খবর এর সাথে মেশাবে না):
        {single_news}
        """
    else:
        saved_topic = get_saved_topic()
        source_instruction = f"আজকের সুনির্দিষ্ট বিষয়: {saved_topic}"

    prompt = f"""
    তুমি "দৃষ্টিকোণ" পেজের লেখক। তুমি কোনো এআই বা রোবট নও, বাংলাদেশের রাজনীতির একজন রক্ত-মাংসের পর্যবেক্ষক।

    {source_instruction}

    আজকের লেখার বাধ্যতামূলক স্ট্রাকচার:
    {chosen_format['instruction']}

    রাজনৈতিক প্রেক্ষাপট (এটি শুধু তোমার মাথায় রাখবে, কিন্তু পোস্টের ভেতর তোতাপাখির মতো মুখস্থ আওড়াবে না!):
    - বর্তমানে বাংলাদেশে বিএ/নপি ক্ষমতাসীন সরকার। খবরটি যদি বিএ/নপির কোনো নেতার অযাচিত বক্তব্য, সরকারি ব্যর্থতা, দ্রব্যমূল্য বা দলীয় লোকজনের অপকর্ম নিয়ে হয়, তবে সরাসরি তাদের কাঠগড়ায় দাঁড় করাবে।
    - খবরটি যদি জামায়াতে ইসলামী (ডা. শফিকুর রহমান, গোলাম পরওয়ার প্রমুখ) বা এনসিপি (নাহিদ ইসলাম, হাসনাত আব্দুল্লাহ, সারজিস আলম প্রমুখ) নিয়ে হয়, তবে তাদের বক্তব্যের যৌক্তিকতা তুলে ধরে সমর্থন দেবে।

    🚫 কঠোরতম নিষেধাজ্ঞা (এই ভুলগুলো করলে পোস্ট বাতিল হবে):
    ১. **৫ আগস্ট বা শেখ হাসিনার রেফারেন্স টানা নিষিদ্ধ:** খবরটি যদি সরাসরি শেখ হাসিনা বা ৫ আগস্ট নিয়ে না হয়, তবে ভুলেও লেখার শুরুতে বা ভেতরে "৫ আগস্টের গণঅভ্যুত্থানের পর মানুষের মনে যে স্বপ্ন জেগেছিল...", "পলাতক স্বৈরাচার হাসিনার পতনের পর...", "১৭ বছরের ফ্যাসিবাদ..." — এই ধরনের পুরনো ক্যাসেট বাজাবে না! সরাসরি আজকের যে খবরটি দেওয়া হয়েছে, প্রথম শব্দ থেকেই সেই খবরের মূল পয়েন্টে হিট করবে।
    ২. **কবিতা বা রূপক নিষিদ্ধ:** "পদ্মার ওপারে কি যমুনা আর এপারে তিস্তা?", "জাঁতাকলে পিষ্ট", "নতুন মোড়কে ফিরে আসে", "গভীর প্রশ্ন তৈরি হয়েছে", "আশা জাগিয়েছিল"—এই ধরনের যান্ত্রিক ও নাটকীয় বাক্য একদমই লিখবে না।
    ৩. **"এটা কি শুধুই..., নাকি...?"**, "বরং", "নিঃসন্দেহে", "একথা অনস্বীকার্য" এবং লম্বা ড্যাশ (—) ব্যবহার সম্পূর্ণ নিষিদ্ধ।

    ✅ ফটোকার্ড ও পোস্টের আউটপুট ফরম্যাট (ঠিক এই ৫টি অংশে উত্তর দেবে):
    KICKER: [ফটোকার্ডের একদম উপরে ছোট করে দেওয়ার জন্য ২-৩ শব্দের প্রসঙ্গ, যেমন: স্থানীয় নির্বাচন বিতর্ক / বাজার সিন্ডিকেটের দৌরাত্ম্য / রিজভীর বক্তব্যের জবাব]
    HEADLINE_MAIN: [ফটোকার্ডের মূল শিরোনামের প্রথম অংশ - ৩ থেকে ৪ শব্দে, সাদা রঙে থাকবে]
    HEADLINE_HIGHLIGHT: [ফটোকার্ডের মূল শিরোনামের সবচেয়ে পাঞ্চি ও আকর্ষণীয় শেষ অংশ - ২ থেকে ৪ শব্দে, যা উজ্জ্বল হলুদ/লাল রঙে হাইলাইট হবে। যেমন: গদি কি তবে নড়বড়ে? / জনগণকে আর কত বোকা ভাববেন?]
    SUBTEXT: [ফটোকার্ডের নিচে বক্সে দেওয়ার জন্য ৮ থেকে ১২ শব্দের একটি প্রামাণ্য এক লাইনের সারাংশ]
    POST: [মূল ফেসবুক পোস্ট - এখানে সেনসিটিভ শব্দে '/' দেবে, কিন্তু উপরের ৪টি অংশে কোনো '/' চিহ্ন দেবে না]
    """
    
    raw_text = call_gemini_safely(prompt)
    
    kicker = "সমসাময়িক রাজনীতি"
    h_main = "ক্ষমতার মসনদে বসে"
    h_high = "জনগণের সাথে তামাশা!"
    subtext = "মাঠের বাস্তবতা এড়িয়ে শুধু ফাঁকা বুলি দিয়ে কি শেষ রক্ষা হবে?"
    post_body = raw_text
    
    try:
        if "KICKER:" in raw_text and "POST:" in raw_text:
            kicker = raw_text.split("KICKER:")[1].split("HEADLINE_MAIN:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            h_main = raw_text.split("HEADLINE_MAIN:")[1].split("HEADLINE_HIGHLIGHT:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            h_high = raw_text.split("HEADLINE_HIGHLIGHT:")[1].split("SUBTEXT:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            subtext = raw_text.split("SUBTEXT:")[1].split("POST:")[0].strip().replace("*", "").replace('"', '').replace("/", "")
            post_part = raw_text.split("POST:")[1].strip()
            post_body = format_and_clean_post(post_part)
        else:
            post_body = format_and_clean_post(raw_text)
    except Exception as e:
        print(f"পার্সিং সমস্যা: {e}")
        
    return kicker, h_main, h_high, subtext, post_body

# ================= ৯. হাই-এন্ড নিউজ পোর্টাল ও অ্যাক্টিভিস্ট গ্রাফিক ফটোকার্ড ইঞ্জিন =================
def create_standard_photocard(kicker, h_main, h_high, subtext):
    bn_date = get_bangla_date()
    style_id = random.choice([1, 2, 3, 4])
    
    # ৬টি প্রিমিয়াম নিউজ-ব্রডকাস্ট কালার প্যালেট
    palettes = [
        {"bg1": "#090d16", "bg2": "#162238", "accent": "#ffcc00", "badge": "#e6192e", "card": "rgba(255,255,255,0.06)"},
        {"bg1": "#1a0508", "bg2": "#3d0c14", "accent": "#00f5d4", "badge": "#ffbe0b", "card": "rgba(0,0,0,0.45)"},
        {"bg1": "#071a12", "bg2": "#0f3828", "accent": "#ffbe0b", "badge": "#ff3366", "card": "rgba(255,255,255,0.07)"},
        {"bg1": "#120924", "bg2": "#28154a", "accent": "#ff9e00", "badge": "#00bbf9", "card": "rgba(255,255,255,0.06)"},
        {"bg1": "#141414", "bg2": "#29251c", "accent": "#ff4d4d", "badge": "#fbbf24", "card": "rgba(255,255,255,0.05)"}
    ]
    p = random.choice(palettes)
    badge_txt_color = "#000000" if p['badge'] in ["#ffbe0b", "#fbbf24", "#00bbf9"] else "#ffffff"

    # সব কার্ডেই থাকবে ব্যাকগ্রাউন্ড ডট-ম্যাট্রিক্স গ্রিড, গ্লোয়িং সার্কেল, ডুয়াল-টোন বিশাল হেডলাইন ও সাব-হেডলাইন বক্স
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
                background: radial-gradient(circle at 80% 20%, {p['bg2']} 0%, {p['bg1']} 85%);
                font-family: 'Hind Siliguri', sans-serif;
                position: relative;
                overflow: hidden;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
            }}
            /* নিউজ পোর্টাল ডট-গ্রিড টেক্সচার */
            .grid-overlay {{
                position: absolute;
                inset: 0;
                background-image: radial-gradient(rgba(255, 255, 255, 0.12) 1.5px, transparent 1.5px);
                background-size: 32px 32px;
                opacity: 0.45;
                z-index: 1;
            }}
            /* সাইড গ্লো ও জ্যামিতিক শেপ */
            .glow-orb {{
                position: absolute;
                width: 550px;
                height: 550px;
                border-radius: 50%;
                background: {p['accent']};
                filter: blur(190px);
                opacity: 0.14;
                top: -120px;
                right: -120px;
                z-index: 1;
            }}
            .glow-orb-2 {{
                position: absolute;
                width: 450px;
                height: 450px;
                border-radius: 50%;
                background: {p['badge']};
                filter: blur(180px);
                opacity: 0.15;
                bottom: 50px;
                left: -100px;
                z-index: 1;
            }}
            .top-stripe {{
                width: 100%;
                height: 18px;
                background: linear-gradient(90deg, {p['badge']} 0%, {p['accent']} 100%);
                z-index: 5;
            }}
            .wrapper {{
                position: relative;
                z-index: 3;
                flex: 1;
                padding: 55px 70px 45px 70px;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
            }}
            .header-bar {{
                display: flex;
                justify-content: space-between;
                align-items: center;
                background: rgba(0, 0, 0, 0.45);
                border: 1.5px solid rgba(255, 255, 255, 0.14);
                padding: 20px 35px;
                border-radius: 16px;
                backdrop-filter: blur(10px);
            }}
            .kicker-badge {{
                background: {p['badge']};
                color: {badge_txt_color};
                font-size: 29px;
                font-weight: 700;
                padding: 8px 30px;
                border-radius: 8px;
                letter-spacing: 0.5px;
                box-shadow: 0 6px 20px rgba(0,0,0,0.4);
            }}
            .date-tag {{
                color: #ffffff;
                font-size: 27px;
                font-weight: 600;
                display: flex;
                align-items: center;
                gap: 10px;
            }}
            .date-dot {{
                width: 14px;
                height: 14px;
                background: {p['accent']};
                border-radius: 50%;
            }}
            /* মাঝখানের মেইন ফোকাস জোন */
            .main-stage {{
                background: {p['card']};
                border: 2px solid rgba(255, 255, 255, 0.13);
                border-left: 16px solid {p['accent']};
                border-radius: 0 28px 28px 0;
                padding: 55px 55px 50px 55px;
                position: relative;
                box-shadow: 0 30px 60px rgba(0,0,0,0.55);
            }}
            .bg-quote {{
                position: absolute;
                right: 35px;
                top: -35px;
                font-size: 200px;
                color: rgba(255, 255, 255, 0.05);
                font-family: Georgia, serif;
                line-height: 1;
            }}
            .headline-main {{
                color: #ffffff;
                font-size: 68px;
                font-weight: 700;
                line-height: 1.28;
                margin-bottom: 12px;
                text-shadow: 0 6px 20px rgba(0,0,0,0.7);
            }}
            .headline-highlight {{
                color: {p['accent']};
                font-size: 74px;
                font-weight: 700;
                line-height: 1.25;
                text-shadow: 0 6px 25px rgba(0,0,0,0.8);
                display: inline-block;
            }}
            .subtext-box {{
                margin-top: 36px;
                padding-top: 26px;
                border-top: 2px dashed rgba(255, 255, 255, 0.22);
                color: #e2e8f0;
                font-size: 33px;
                font-weight: 500;
                line-height: 1.45;
            }}
            .subtext-box span {{
                color: {p['accent']};
                font-weight: 700;
            }}
            /* ফুটার ব্র্যান্ডিং */
            .footer-bar {{
                background: #06080c;
                border-top: 3px solid {p['accent']};
                padding: 30px 70px;
                display: flex;
                justify-content: space-between;
                align-items: center;
                z-index: 5;
            }}
            .brand-left {{
                display: flex;
                align-items: center;
                gap: 22px;
            }}
            .logo-box {{
                width: 72px;
                height: 72px;
                background: linear-gradient(135deg, {p['accent']}, {p['badge']});
                color: #000000;
                font-size: 46px;
                font-weight: 700;
                border-radius: 16px;
                display: flex;
                align-items: center;
                justify-content: center;
                box-shadow: 0 6px 18px rgba(0,0,0,0.5);
            }}
            .brand-name {{
                color: #ffffff;
                font-size: 44px;
                font-weight: 700;
                line-height: 1.1;
            }}
            .brand-name span {{
                color: {p['accent']};
                font-size: 30px;
                font-weight: 600;
            }}
            .brand-slogan {{
                color: #94a3b8;
                font-size: 23px;
                margin-top: 5px;
            }}
            .cta-pill {{
                background: rgba(255, 255, 255, 0.08);
                border: 1.5px solid {p['accent']};
                color: {p['accent']};
                padding: 12px 32px;
                border-radius: 50px;
                font-size: 26px;
                font-weight: 700;
            }}
        </style>
    </head>
    <body>
        <div class="top-stripe"></div>
        <div class="grid-overlay"></div>
        <div class="glow-orb"></div>
        <div class="glow-orb-2"></div>
        
        <div class="wrapper">
            <div class="header-bar">
                <div class="kicker-badge">■ {kicker}</div>
                <div class="date-tag"><span class="date-dot"></span> {bn_date}</div>
            </div>
            
            <div class="main-stage">
                <div class="bg-quote">”</div>
                <div class="headline-main">{h_main}</div>
                <div class="headline-highlight">{h_high}</div>
                <div class="subtext-box"><span>পটভূমি:</span> {subtext}</div>
            </div>
            
            <div></div>
        </div>
        
        <div class="footer-bar">
            <div class="brand-left">
                <div class="logo-box">দৃ</div>
                <div>
                    <div class="brand-name">দৃষ্টিকোণ <span>| Drishtykon</span></div>
                    <div class="brand-slogan">সত্য ও ইনসাফের পক্ষে আপসহীন বিশ্লেষণ</div>
                </div>
            </div>
            <div class="cta-pill">জনতার কাঠগড়া</div>
        </div>
    </body>
    </html>
    """
    
    output_path = "news_photocard.jpg"
    with sync_playwright() as p_pw:
        browser = p_pw.chromium.launch(headless=True, args=["--no-sandbox", "--disable-setuid-sandbox"])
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
        print(f"আলহামদুলিল্লাহ! নতুন ব্রডকাস্ট কোয়ালিটি ফটোকার্ড ও পোস্ট পাবলিশ হয়েছে! Post ID: {result.get('id')}")
    else:
        raise RuntimeError(f"ফেসবুকে পোস্ট করতে সমস্যা হয়েছে: {result}")

# ================= ১১. এক্সিকিউশন =================
if __name__ == "__main__":
    print("আজকের আনকোরা নিউজ ও ভিন্ন ফরম্যাট বিশ্লেষণ করে পোস্ট তৈরি হচ্ছে...")
    kicker, h_main, h_high, subtext, post_text = generate_dynamic_post()
    
    print(f"\n[কিকার]: {kicker}")
    print(f"[হেডলাইন]: {h_main} {h_high}")
    print(f"[সাব-টেক্সট]: {subtext}")
    print("\n--- তৈরি হওয়া পোস্ট ---\n", post_text, "\n----------------------\n")
    
    print("হাই-এন্ড বাংলা ফটোকার্ড তৈরি করা হচ্ছে...")
    photocard_path = create_standard_photocard(kicker, h_main, h_high, subtext)
    
    print("ফেসবুকে আপলোড করা হচ্ছে...")
    publish_photo_to_facebook(post_text, photocard_path)
