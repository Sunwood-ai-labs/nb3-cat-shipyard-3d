"""docs/index.html をドラッグ操作で左右に揺らし、フレームを撮って orbit.mp4 にする。"""
import math, shutil, subprocess, tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent / 'docs'
FPS, SECONDS = 30, 12


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=ROOT)) as server, tempfile.TemporaryDirectory() as tmp:
    Thread(target=server.serve_forever, daemon=True).start()
    with sync_playwright() as pw:
        browser = pw.chromium.launch(channel='chrome', headless=True, args=['--enable-gpu'])
        page = browser.new_page(viewport={'width': 1920, 'height': 1080})
        page.goto(f'http://127.0.0.1:{server.server_port}/')
        page.wait_for_function('window.experiment')
        page.add_style_tag(content='p{display:none}')
        page.mouse.move(960, 540)
        page.mouse.down()
        for i in range(FPS * SECONDS):
            t = 2 * math.pi * i / (FPS * SECONDS)
            page.mouse.move(960 + 80 * math.sin(t), 540 + 22 * math.sin(2 * t))
            page.screenshot(path=f'{tmp}/{i:04d}.jpg', quality=95, type='jpeg')
        browser.close()
    server.shutdown()
    subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{tmp}/%04d.jpg', '-c:v', 'libx264',
                    '-crf', '20', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', str(ROOT.parent / 'media' / 'orbit.mp4')], check=True)
