import telebot
import schedule
import time
import threading
import requests
import csv
import os
from openai import OpenAI
from PIL import Image
from io import BytesIO

# ===== LOAD ENVIRONMENT VARIABLES =====
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY")
GROUP_ID = int(os.getenv("GROUP_ID"))
WEBSITE_LINK = os.getenv("WEBSITE_LINK")

client = OpenAI(api_key=OPENAI_API_KEY)
bot = telebot.TeleBot(TELEGRAM_TOKEN)

# ===== SAVE LEADS =====
def save_lead(user):
    with open("leads.csv", "a", newline="") as file:
        writer = csv.writer(file)
        writer.writerow([user.id, user.username, user.first_name])

# ===== GENERATE PROFESSIONAL CONTENT =====
def generate_content(topic):
    prompt = f"""
    Write a strictly professional, emotionally compelling and highly convincing 
    Telegram investment post about AgroVest Company.

    Topic focus: {topic}

    Include:
    - Real agriculture market insights
    - Long-term wealth building
    - Asset-backed security
    - Strong professional call to action

    Tone: authoritative, strategic, trustworthy.
    """

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[{"role":"user","content":prompt}],
        max_tokens=800
    )

    return response.choices[0].message.content.strip()

# ===== GENERATE IMAGE + WATERMARK =====
def generate_branded_image():
    image = client.images.generate(
        model="gpt-image-1",
        prompt="High-end professional agriculture investment marketing visual, green farmland, financial growth graph, corporate premium look",
        size="1024x1024"
    )

    img_url = image.data[0].url
    img_data = requests.get(img_url).content
    base_img = Image.open(BytesIO(img_data)).convert("RGBA")

    # Optional: If you upload agrovest_logo.png later, it will watermark automatically
    if os.path.exists("agrovest_logo.png"):
        logo = Image.open("agrovest_logo.png").convert("RGBA")
        logo = logo.resize((250, 120))
        base_img.paste(logo, (30, 30), logo)

    output = BytesIO()
    base_img.save(output, format="PNG")
    output.seek(0)
    return output

# ===== POST FUNCTION =====
def post_update(topic):
    text = generate_content(topic)
    image = generate_branded_image()

    caption = text[:900] + f"\n\n🌍 Learn More: {WEBSITE_LINK}"

    bot.send_photo(GROUP_ID, image, caption=caption)

# ===== DAILY SCHEDULE =====
schedule.every().day.at("07:00").do(lambda: post_update("Global agricultural investment opportunity"))
schedule.every().day.at("12:00").do(lambda: post_update("Agriculture market growth statistics"))
schedule.every().day.at("16:00").do(lambda: post_update("Long-term ROI in agriculture investments"))
schedule.every().day.at("20:00").do(lambda: post_update("Strategic wealth building through farming assets"))
schedule.every().day.at("00:00").do(lambda: post_update("Legacy and generational agricultural wealth"))

# ===== /INVEST COMMAND =====
@bot.message_handler(commands=["invest"])
def invest_command(message):
    save_lead(message.from_user)

    faq = f"""
🌾 AgroVest Investment Framework

AgroVest provides structured access to agricultural asset-backed investments.

Why Agriculture?
• Global food demand continues to rise
• Farmland is a real appreciating asset
• Agriculture remains resilient across economic cycles

We position investors into scalable farming operations with strategic oversight.

🌍 Begin your journey: {WEBSITE_LINK}

Reply START to receive full onboarding assistance.
    """

    bot.reply_to(message, faq)

    bot.send_message(
        message.from_user.id,
        f"""
Hello {message.from_user.first_name},

Thank you for your interest in AgroVest.

Here is your private investment guide:
{WEBSITE_LINK}
        """
    )

# ===== AUTO REPLY =====
@bot.message_handler(func=lambda message: True)
def auto_reply(message):
    keywords = ["invest", "roi", "returns", "profit", "how"]

    if any(word in message.text.lower() for word in keywords):
        save_lead(message.from_user)

        prompt = f"""
        Provide a detailed, professional and convincing explanation
        about AgroVest investment in response to this question:

        {message.text}
        """

        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[{"role":"user","content":prompt}],
            max_tokens=600
        )

        reply = response.choices[0].message.content.strip()

        bot.reply_to(message, reply)

        bot.send_message(
            message.from_user.id,
            f"""
We’ve sent you this private follow-up regarding AgroVest investment.

🌍 Full Details: {WEBSITE_LINK}
            """
        )

# ===== WELCOME NEW MEMBERS =====
@bot.message_handler(content_types=["new_chat_members"])
def welcome_user(message):
    for user in message.new_chat_members:
        bot.send_message(
            message.chat.id,
            f"Welcome {user.first_name} to AgroVest 🌾 Where Agriculture Meets Strategic Investment."
        )

        bot.send_message(
            user.id,
            f"""
Welcome to AgroVest.

We specialize in professionally structured agricultural investments.

🌍 Learn more: {WEBSITE_LINK}
            """
        )

# ===== RUN SCHEDULER =====
def run_schedule():
    while True:
        schedule.run_pending()
        time.sleep(1)

threading.Thread(target=run_schedule).start()

bot.infinity_polling()
