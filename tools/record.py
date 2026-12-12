"""デモを時刻指定で1コマずつ撮り、media/launch.mp4 と media/poster.jpg を作る。

    uv run --with playwright python tools/record.py            # Chrome と ffmpeg が必要
    uv run --with playwright python tools/record.py --shots    # README 用の画面写真
    uv run --with playwright python tools/record.py --scene origami
"""
import argparse
import subprocess
import tempfile
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from threading import Thread
from urllib.parse import urlencode

from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
FPS = 30


class Quiet(SimpleHTTPRequestHandler):
    def log_message(self, *args):
        pass


def open_page(browser, url, width, height, errors, **options):
    page = browser.new_page(viewport={'width': width, 'height': height}, **options)
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto(url)
    page.wait_for_function('window.show', timeout=90000)
    page.evaluate('document.fonts.ready')
    return page


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--scene', choices=('cat', 'origami'), default='cat')
    parser.add_argument('--shots', action='store_true')
    parser.add_argument('--chrome', type=Path, help='Chrome の実行ファイルを指定する')
    args = parser.parse_args()
    query = {} if args.scene == 'cat' else {'scene': args.scene}
    with ThreadingHTTPServer(('127.0.0.1', 0), partial(Quiet, directory=ROOT / 'docs')) as server, \
            tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
        Thread(target=server.serve_forever, daemon=True).start()
        base = f'http://127.0.0.1:{server.server_port}/'
        chrome = {'executable_path': args.chrome} if args.chrome else {'channel': 'chrome'}
        browser = pw.chromium.launch(**chrome, headless=True, args=['--enable-gpu'])
        errors = []
        if args.shots:
            out = ROOT / 'assets' / 'readme'
            if args.scene != 'cat':
                out = out / args.scene
            out.mkdir(parents=True, exist_ok=True)
            for name, width, height, options, moment in [
                    ('demo-desktop', 1440, 900, {}, 7.6),
                    ('demo-mobile', 390, 844, dict(device_scale_factor=2, is_mobile=True, has_touch=True), 7.6)]:
                page = open_page(browser, base + '?' + urlencode(query), width, height, errors, **options)
                page.evaluate('t => show.seek(t)', moment)
                page.screenshot(path=out / f'{name}.png')
                page.close()
        else:
            page = open_page(browser, base + '?' + urlencode({**query, 'record': ''}), 1920, 1080, errors)
            duration = page.evaluate('show.duration')
            for i in range(int(duration * FPS)):
                page.evaluate('t => show.seek(t)', i / FPS)
                page.screenshot(path=f'{tmp}/{i:04d}.jpg', quality=95, type='jpeg')
            media = ROOT / 'media'
            if args.scene != 'cat':
                media = media / args.scene
            media.mkdir(parents=True, exist_ok=True)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-framerate', str(FPS), '-i', f'{tmp}/%04d.jpg',
                            '-c:v', 'libx264', '-crf', '23', '-pix_fmt', 'yuv420p', '-movflags', '+faststart',
                            str(media / 'launch.mp4')], check=True)
            subprocess.run(['ffmpeg', '-v', 'error', '-y', '-i', f'{tmp}/{int(7.6 * FPS):04d}.jpg', '-vf',
                            'scale=1600:-2', '-q:v', '3', '-update', '1', str(media / 'poster.jpg')], check=True)
        browser.close()
        server.shutdown()
        print('errors:', errors)
        if errors:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
