from flask import Flask, request, send_file, jsonify
import yt_dlp
import os
import re
import tempfile
import shutil
from urllib.parse import urlparse

app = Flask(__name__)

BASE = os.path.dirname(os.path.abspath(__file__))
DOWNLOADS = os.path.join(BASE, "downloads")
os.makedirs(DOWNLOADS, exist_ok=True)

@app.route("/")
def home():
    return send_file(os.path.join(BASE, "index.html"))

@app.route("/api/download", methods=["POST"])
def download():
    data = request.get_json(silent=True) or {}
    url = data.get("url", "").strip()

    try:
        parsed = urlparse(url)
        host = parsed.hostname or ""

        if (
            parsed.scheme != "https"
            or host not in ("instagram.com", "www.instagram.com", "m.instagram.com")
            or not re.match(r"^/(reel|reels|p|tv)/[A-Za-z0-9_-]+/?$", parsed.path)
        ):
            return jsonify({"error": "Invalid Instagram URL"}), 400

        folder = tempfile.mkdtemp(dir=DOWNLOADS)

        options = {
            "outtmpl": os.path.join(folder, "video.%(ext)s"),
            "format": "best[ext=mp4]/best",
            "noplaylist": True,
            "quiet": True,
            "no_warnings": True,
            "socket_timeout": 30
        }

        with yt_dlp.YoutubeDL(options) as ydl:
            ydl.download([url])

        files = os.listdir(folder)
        if not files:
            raise Exception("Video not found")

        filepath = os.path.join(folder, files[0])
        response = send_file(
            filepath,
            as_attachment=True,
            download_name="InstaSave.mp4"
        )
        response.call_on_close(
            lambda: shutil.rmtree(folder, ignore_errors=True)
        )
        return response

    except Exception:
        if 'folder' in locals():
            shutil.rmtree(folder, ignore_errors=True)
        return jsonify({"error": "Video unavailable or restricted."}), 422
