#!/bin/bash

# بروزرسانی سیستم
sudo apt update && sudo apt upgrade -y

# نصب پیش‌نیازها
sudo apt install python3 python3-pip python3-venv nginx ufw -y

# ایجاد دایرکتوری برای پروژه
mkdir -p /root/tldl
cd /root/tldl

# ایجاد محیط مجازی
python3 -m venv venv

# فعال‌سازی محیط مجازی و نصب کتابخانه‌ها
source venv/bin/activate
pip install python-telegram-bot requests flask

# دانلود و ذخیره فایل telegram_bot.py (فرض کنید کد بات در فایل جداگانه است)
curl -o telegram_bot.py "https://example.com/telegram_bot.py"  # جایگزین با لینک واقعی یا کد را دستی اضافه کنید

# دانلود و ذخیره فایل web_app.py (وب‌اپ Flask)
curl -o web_app.py "https://example.com/web_app.py"  # جایگزین با لینک واقعی یا کد را دستی اضافه کنید

# تنظیم Nginx برای پورت 8080 و وب‌اپ
sudo mkdir -p /etc/nginx/sites-available
sudo mkdir -p /etc/nginx/sites-enabled

sudo bash -c 'cat > /etc/nginx/sites-available/videos <<EOF
server {
    listen 8080;
    server_name 31.59.120.244;

    location /videos/ {
        root /var/www;
        autoindex on;
    }

    location / {
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host \$host;
        proxy_set_header X-Real-IP \$remote_addr;
    }
}
EOF'

sudo ln -s /etc/nginx/sites-available/videos /etc/nginx/sites-enabled/

# باز کردن پورت‌ها در faw
sudo ufw allow 8080
sudo ufw allow 80
sudo ufw allow 22
sudo ufw enable

# ری‌استارت Nginx
sudo systemctl restart nginx

# ایجاد دایرکتوری برای ویدیوها
sudo mkdir -p /var/www/videos
sudo chown -R www-data:www-data /var/www/videos
sudo chmod -R 755 /var/www/videos

# تنظیم سرویس برای بات
sudo bash -c 'cat > /etc/systemd/system/telegram_bot.service <<EOF
[Unit]
Description=Telegram Video Download Bot
After=network.target

[Service]
User=root
WorkingDirectory=/root/tldl
ExecStart=/root/tldl/venv/bin/python3 /root/tldl/telegram_bot.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF'

sudo systemctl daemon-reload
sudo systemctl enable telegram_bot
sudo systemctl start telegram_bot

# تنظیم سرویس برای وب‌اپ Flask
sudo bash -c 'cat > /etc/systemd/system/web_app.service <<EOF
[Unit]
Description=Flask Web App for Telegram Bot Config
After=network.target

[Service]
User=root
WorkingDirectory=/root/tldl
ExecStart=/root/tldl/venv/bin/python3 /root/tldl/web_app.py
Restart=always

[Install]
WantedBy=multi-user.target
EOF'

sudo systemctl daemon-reload
sudo systemctl enable web_app
sudo systemctl start web_app

echo "تنظیمات انجام شد. وب‌اپ روی http://31.59.120.244:8080 در دسترس است."