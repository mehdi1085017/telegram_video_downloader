import os
import requests
import logging
from telegram import Update
from telegram.ext import Application, CommandHandler, MessageHandler, filters, ContextTypes
import uuid

# تنظیم لاگ
logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)
logger = logging.getLogger(__name__)

# توکن بات شما
TOKEN = "8073187577:AAH5AL0RzNVQEqSRt1sIHc_6ERatUv-vhTY"
VIDEO_DIR = "/var/www/videos"  # مسیر ذخیره‌سازی ویدیوها
BASE_URL = "http://31.59.120.244:8080/videos/"  # آدرس سرور با پورت 8080
TELEGRAM_API = f"https://api.telegram.org/bot{TOKEN}"

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("لینک ویدیوی تلگرام یا پیام فوروارد‌شده حاوی ویدیو را بفرستید تا دانلود و لینک مستقیم بدهم!")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    message = update.message
    logger.info(f"Received message: {message}")

    # بررسی پیام‌های فوروارد‌شده یا پیام‌های حاوی ویدیو
    if message.forward_origin or message.video:
        try:
            # اگر پیام حاوی ویدیو باشد (مستقیم یا فوروارد‌شده)
            if message.video:
                file_id = message.video.file_id
                logger.info(f"Video detected in message. File ID: {file_id}")
            elif message.forward_origin:
                # برای پیام‌های فوروارد‌شده، باید پیام اصلی را بررسی کنیم
                if hasattr(message.forward_origin, 'chat') and message.forward_origin.chat:
                    chat_id = message.forward_origin.chat.id
                    message_id = message.forward_origin.message_id
                    logger.info(f"Forwarded message detected. Chat ID: {chat_id}, Message ID: {message_id}")

                    # گرفتن اطلاعات پیام اصلی از API
                    api_url = f"{TELEGRAM_API}/getMessage?chat_id={chat_id}&message_id={message_id}"
                    response = requests.get(api_url)
                    logger.info(f"Telegram API response: {response.status_code}")
                    if response.status_code == 200:
                        message_data = response.json()
                        if message_data.get('ok') and message_data.get('result').get('video'):
                            file_id = message_data['result']['video']['file_id']
                            logger.info(f"Video found in forwarded message. File ID: {file_id}")
                        else:
                            logger.error("No video found in forwarded message")
                            await update.message.reply_text("پیام فوروارد‌شده حاوی ویدیو نیست.")
                            return
                    else:
                        logger.error(f"Failed to get forwarded message: {response.text}")
                        await update.message.reply_text("خطا در دسترسی به پیام فوروارد‌شده. مطمئن شوید بات دسترسی دارد.")
                        return
                else:
                    logger.error("Invalid forward origin")
                    await update.message.reply_text("پیام فوروارد‌شده معتبر نیست.")
                    return
            else:
                logger.error("No video or forward origin found")
                await update.message.reply_text("پیام حاوی ویدیو نیست.")
                return

            # گرفتن مسیر فایل ویدیو
            file_response = requests.get(f"{TELEGRAM_API}/getFile?file_id={file_id}")
            if file_response.status_code == 200:
                file_path = file_response.json()['result']['file_path']
                video_url = f"https://api.telegram.org/file/bot{TOKEN}/{file_path}"
                logger.info(f"Video URL: {video_url}")

                # دانلود ویدیو
                video_response = requests.get(video_url, stream=True, timeout=30)
                if video_response.status_code == 200:
                    file_name = f"{uuid.uuid4()}.mp4"
                    file_path = os.path.join(VIDEO_DIR, file_name)
                    logger.info(f"Saving video to: {file_path}")
                    with open(file_path, 'wb') as f:
                        for chunk in video_response.iter_content(chunk_size=8192):
                            if chunk:
                                f.write(chunk)
                    download_link = f"{BASE_URL}{file_name}"
                    logger.info(f"Video saved successfully. Download link: {download_link}")
                    await update.message.reply_text(f"ویدیو دانلود شد! لینک دانلود:\n{download_link}")
                else:
                    logger.error(f"Failed to download video. Status code: {video_response.status_code}")
                    await update.message.reply_text(f"خطا در دانلود ویدیو. کد وضعیت: {video_response.status_code}")
            else:
                logger.error(f"Failed to get file path: {file_response.text}")
                await update.message.reply_text("خطا در گرفتن مسیر فایل ویدیو.")
        except Exception as e:
            logger.error(f"Error processing message: {str(e)}")
            await update.message.reply_text(f"خطا: {str(e)}")
    # بررسی لینک‌های متنی (t.me)
    elif message.text and ("t.me" in message.text or "telegram.me" in message.text):
        try:
            link = message.text
            logger.info(f"Processing link: {link}")
            parts = link.split('/')
            if len(parts) >= 4 and parts[2] in ['t.me', 'telegram.me']:
                chat_id = parts[3] if not parts[3].startswith('c') else f"-100{parts[3][1:]}"
                message_id = parts[4] if len(parts) > 4 else None

                if message_id:
                    api_url = f"{TELEGRAM_API}/getMessage?chat_id=@{chat_id}&message_id={message_id}"
                    response = requests.get(api_url)
                    logger.info(f"Telegram API response: {response.status_code}")
                    if response.status_code == 200:
                        message_data = response.json()
                        if message_data.get('ok') and message_data.get('result').get('video'):
                            file_id = message_data['result']['video']['file_id']
                            file_response = requests.get(f"{TELEGRAM_API}/getFile?file_id={file_id}")
                            if file_response.status_code == 200:
                                file_path = file_response.json()['result']['file_path']
                                video_url = f"https://api.telegram.org/file/bot{TOKEN}/{file_path}"
                                logger.info(f"Video URL: {video_url}")

                                video_response = requests.get(video_url, stream=True, timeout=30)
                                if video_response.status_code == 200:
                                    file_name = f"{uuid.uuid4()}.mp4"
                                    file_path = os.path.join(VIDEO_DIR, file_name)
                                    logger.info(f"Saving video to: {file_path}")
                                    with open(file_path, 'wb') as f:
                                        for chunk in video_response.iter_content(chunk_size=8192):
                                            if chunk:
                                                f.write(chunk)
                                    download_link = f"{BASE_URL}{file_name}"
                                    logger.info(f"Video saved successfully. Download link: {download_link}")
                                    await update.message.reply_text(f"ویدیو دانلود شد! لینک دانلود:\n{download_link}")
                                else:
                                    logger.error(f"Failed to download video. Status code: {video_response.status_code}")
                                    await update.message.reply_text(f"خطا در دانلود ویدیو. کد وضعیت: {video_response.status_code}")
                            else:
                                logger.error(f"Failed to get file path: {file_response.text}")
                                await update.message.reply_text("خطا در گرفتن مسیر فایل ویدیو.")
                        else:
                            logger.error("No video found in message")
                            await update.message.reply_text("پیام انتخاب‌شده حاوی ویدیو نیست.")
                    else:
                        logger.error(f"Failed to get message: {response.text}")
                        await update.message.reply_text("خطا در دسترسی به پیام. لطفاً مطمئن شوید لینک عمومی است.")
                else:
                    logger.error("Invalid link format")
                    await update.message.reply_text("فرمت لینک نامعتبر است. لطفاً لینک پیام ویدیویی را بفرستید.")
            else:
                logger.error("Invalid link format")
                await update.message.reply_text("فرمت لینک نامعتبر است. لطفاً لینک پیام ویدیویی را بفرستید.")
        except Exception as e:
            logger.error(f"Error processing link: {str(e)}")
            await update.message.reply_text(f"خطا: {str(e)}")
    else:
        logger.info("Invalid message received")
        await update.message.reply_text("لطفاً لینک معتبر تلگرام یا پیام فوروارد‌شده حاوی ویدیو بفرستید.")

def main():
    application = Application.builder().token(TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(MessageHandler(filters.TEXT | filters.VIDEO | filters.FORWARDED, handle_message))
    application.run_polling()

if __name__ == "__main__":
    main()

