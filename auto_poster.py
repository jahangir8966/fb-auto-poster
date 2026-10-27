import os
import time
import random
import requests
from playwright.sync_api import sync_playwright
from google import genai

# ================= ১. কনফিগারেশন =================
GEMINI_API_KEY = "AQ.Ab8RN6Kc487wU_gLhaul88LYB4-qu_nLyEIIcCH2fp6IUF03AQ"
FB_PAGE_ID = "1016136271582008"  # আপনার 'দৃষ্টিকোণ' পেজের আইডি[cite: 5]
FB_ACCESS_TOKEN = "EAATZCA36mtmYBSxBS75XdzaSw6iIY67nOgf0aStxObZA6X1vqSKwZCZBLzbidrmfeYQJzkW6h7ZCG8XBnv5vJcQg5VnmbQYFCxikuWvHfmkOCy5uSSEqgEZAu4cWTTCbE4va1zjjxTnHlx1CnyZADgJTLGnxEZC6zsa4P3txIFMAJozmcYzTYa0mc7xOmEMZCGRigXwHNgwZDZD"

TOPICS_FILE = "topics.txt"

# ================= ২. টপিক রিড করা =================
def get_next_topic():
    if not os.path.exists(TOPICS_FILE):
        print("topics.txt ফাইলটি পাওয়া যায়নি!")
        return None
        
    with open(TOPICS_FILE, "r", encoding="utf-8") as file:
        lines = [line.strip() for line in file.readlines() if line.strip()]
        
    if not lines:
        print("topics.txt ফাইলে আর কোনো টপিক বাকি নেই!")
        return None
        
    current_line = lines[0]
    
    with open(TOPICS_FILE, "w", encoding="utf-8") as file:
        for line in lines[1:]:
            file.write(line + "\n")
            
    if "|" in current_line:
        return current_line.split("|")[0].strip()
    return current_line

# ================= ৩. ক্ষুরধার ও আক্রমণাত্মক পোস্ট তৈরি =================
def generate_human_post(topic):
    client = genai.Client(api_key=GEMINI_API_KEY)
    
    prompt = f"""
    বিষয়: {topic}
    
    এই রাজনৈতিক বিষয়ের ওপর 'দৃষ্টিকোণ' ফেসবুক পেজের জন্য একটি ক্ষুরধার, আক্রমণাত্মক এবং হাই-স্ট্যান্ডার্ড রাজনৈতিক বিশ্লেষণমূলক পোস্ট লেখো।
    
    কঠোর নিয়মাবলী:
    ১. শুরুতে কোনো সালাম, সম্ভাষণ বা ভূমিকা (Introduction) একদমই থাকবে না। প্রথম বাক্য থেকেই সরাসরি মূল টপিকে আঘাত করে লেখা শুরু করবে।
    ২. লেখার ভাষা হতে হবে অত্যন্ত শক্তিশালী, আক্রমণাত্মক (Aggressive), নির্ভীক এবং প্রমিত/স্ট্যান্ডার্ড মানের। যেন একজন অভিজ্ঞ রাজনৈতিক বিশ্লেষক বা কলামিস্ট কড়া ভাষায় বাস্তবতা তুলে ধরছেন।
    ৩. জামায়াতে ইসলামী এবং এনসিপি (জাতীয় নাগরিক পার্টি)-এর নেতাদের অবস্থান ও দেশপ্রেমকে অত্যন্ত বলিষ্ঠ, আপসহীন ও অনিবার্য শক্তি হিসেবে তুলে ধরবে।
    ৪. বিএ/নপির সমালোচনার ক্ষেত্রে তাদের চাঁ/দাবাজি, দ/খলদারিত্ব ও দ্বিমুখী আচরণের বিরুদ্ধে একদম চাঁছাছোলা এবং আক্রমণাত্মক ভাষায় সমালোচনা করবে।
    ৫. "এটা কি শুধুই..., নাকি...?" এই ধরনের ক্লিশে বাক্য এবং লেখার ভেতর কোনো লম্বা ড্যাশ (em dash) ব্যবহার করবে না।
    ৬. যেসব শব্দ ফেসবুক অ্যালগরিদম রেস্ট্রিক্ট করতে পারে, সেগুলোর মাঝখানে অবশ্যই '/' চিহ্ন দেবে (যেমন: সং/ঘর্ষ, চাঁ/দাবাজি, দ/খল, দু/র্নীতি, স/ন্ত্রাস, হ/ত্যা, মা/মলা, হা/মলা)।
    ৭. প্যারাগ্রাফগুলো ছোট ও তীক্ষ্ণ রাখবে। কোনো হ্যাশট্যাগ দেবে না।
    """
    
    response = client.models.generate_content(
        model='gemini-2.5-flash',
        contents=prompt,
    )
    return response.text.strip()

# ================= ৪. ১০০% নিখুঁত বাংলা ফটোকার্ড তৈরি =================
def create_perfect_bangla_photocard(topic_text):
    clean_title = topic_text.replace("/", "")
    
    bg_themes = ["#0f2027", "#230c16", "#101830", "#0e261a"]
    bg_color = random.choice(bg_themes)
    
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
                background-color: {bg_color};
                font-family: 'Hind Siliguri', sans-serif;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                border-top: 28px solid #f5b919;
                border-bottom: 28px solid #f5b919;
                padding: 45px;
            }}
            .inner-box {{
                border: 2px solid rgba(255, 255, 255, 0.85);
                width: 100%;
                height: 100%;
                display: flex;
                flex-direction: column;
                justify-content: space-between;
                align-items: center;
                padding: 65px 55px;
                text-align: center;
            }}
            .badge {{
                background-color: #f5b919;
                color: #111111;
                font-size: 32px;
                font-weight: 700;
                padding: 10px 40px;
                border-radius: 12px;
            }}
            .title {{
                color: #ffffff;
                font-size: 56px;
                font-weight: 700;
                line-height: 1.45;
                margin: auto 0;
            }}
            .footer {{
                display: flex;
                flex-direction: column;
                align-items: center;
                width: 100%;
            }}
            .divider {{
                width: 450px;
                height: 3px;
                background-color: #f5b919;
                margin-bottom: 20px;
            }}
            .brand {{
                color: #f5b919;
                font-size: 46px;
                font-weight: 700;
            }}
            .tagline {{
                color: #d0d0d0;
                font-size: 28px;
                font-weight: 500;
                margin-top: 5px;
            }}
        </style>
    </head>
    <body>
        <div class="inner-box">
            <div class="badge">সমসাময়িক বিশ্লেষণ</div>
            <div class="title">{clean_title}</div>
            <div class="footer">
                <div class="divider"></div>
                <div class="brand">দৃষ্টিকোণ - Drishtykon</div>
                <div class="tagline">সত্য ও ন্যায়ের পক্ষে প্রতিদিন</div>
            </div>
        </div>
    </body>
    </html>
    """
    
    output_path = "news_photocard.jpg"
    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        page = browser.new_page(viewport={"width": 1080, "height": 1080})
        page.set_content(html_content)
        page.wait_for_timeout(1500)  # গুগল ফন্ট লোড হওয়ার সময়
        page.screenshot(path=output_path, type="jpeg", quality=95)
        browser.close()
        
    return output_path

# ================= ৫. ফেসবুকে পাবলিশ করা =================
def publish_photo_to_facebook(content, image_path):
    url = f"https://graph.facebook.com/v26.0/{FB_PAGE_ID}/photos"
    with open(image_path, "rb") as img_file:
        payload = {'caption': content, 'access_token': FB_ACCESS_TOKEN}
        files = {'source': img_file}
        response = requests.post(url, data=payload, files=files)
        
    result = response.json()
    if response.status_code == 200:
        print(f"আলহামদুলিল্লাহ! নিখুঁত বাংলা ফটোকার্ডসহ পোস্ট হয়েছে! Post ID: {result.get('id')}")
    else:
        print(f"পোস্ট করতে সমস্যা হয়েছে: {result}")

# ================= ৬. এক্সিকিউশন =================
if __name__ == "__main__":
    topic = get_next_topic()
    if topic:
        print(f"নির্বাচিত টপিক: {topic}\nপোস্ট লেখা হচ্ছে...")
        post_text = generate_human_post(topic)
        print("\n--- তৈরি হওয়া পোস্ট ---\n", post_text, "\n----------------------\n")
        
        print("নিখুঁত বাংলা ফটোকার্ড তৈরি করা হচ্ছে...")
        photocard_path = create_perfect_bangla_photocard(topic)
        
        print("ফেসবুকে আপলোড করা হচ্ছে...")
        publish_photo_to_facebook(post_text, photocard_path)