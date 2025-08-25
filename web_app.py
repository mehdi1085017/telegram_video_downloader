from flask import Flask, request, render_template, send_from_directory, redirect, url_for, os
import subprocess

app = Flask(__name__)

VIDEO_DIR = "/var/www/videos"

@app.route('/', methods=['GET', 'POST'])
def config():
    if request.method == 'POST':
        token = request.form['token']
        port = request.form['port']
        video_dir = request.form['video_dir']

        # ویرایش کد بات برای توکن و BASE_URL
        base_url = f"http://31.59.120.244:{port}/videos/"
        with open('/root/tldl/telegram_bot.py', 'r') as f:
            code = f.read()
        code = code.replace('TOKEN = "8073187577:AAH5AL0RzNVQEqSRt1sIHc_6ERatUv-vhTY"', f'TOKEN = "{token}"')
        code = code.replace('BASE_URL = "http://31.59.120.244:8080/videos/"', f'BASE_URL = "{base_url}"')
        code = code.replace('VIDEO_DIR = "/var/www/videos"', f'VIDEO_DIR = "{video_dir}"')
        with open('/root/tldl/telegram_bot.py', 'w') as f:
            f.write(code)

        # ویرایش تنظیمات Nginx برای پورت جدید
        with open('/etc/nginx/sites-available/videos', 'r') as f:
            config = f.read()
        config = config.replace('listen 8080;', f'listen {port};')
        with open('/etc/nginx/sites-available/videos', 'w') as f:
            f.write(config)

        # ری‌استارت Nginx و بات
        subprocess.run(['sudo', 'systemctl', 'restart', 'nginx'])
        subprocess.run(['sudo', 'systemctl', 'restart', 'telegram_bot'])

        return redirect(url_for('list_files'))

    return render_template('config.html')

@app.route('/list')
def list_files():
    files = []
    for f in os.listdir(VIDEO_DIR):
        path = os.path.join(VIDEO_DIR, f)
        size = os.path.getsize(path) / (1024 * 1024)  # حجم به مگابایت
        files.append({'name': f, 'size': round(size, 2)})

    return render_template('list.html', files=files)

@app.route('/download/<filename>')
def download(filename):
    return send_from_directory(VIDEO_DIR, filename)

@app.route('/delete/<filename>')
def delete(filename):
    path = os.path.join(VIDEO_DIR, filename)
    os.remove(path)
    return redirect(url_for('list_files'))

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=5000)