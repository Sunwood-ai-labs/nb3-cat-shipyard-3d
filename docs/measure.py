import argparse
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
from threading import Thread

from PIL import Image, ImageChops
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parent


def measure(url, output):
    with sync_playwright() as pw:
        browser = pw.chromium.launch(executable_path=Path('C:/Program Files/Google/Chrome/Application/chrome.exe'),
                                     headless=True, timeout=12000,
                                     args=['--enable-gpu', '--enable-unsafe-swiftshader'])
        page = browser.new_page(viewport={'width': 1920, 'height': 1080}, device_scale_factor=1)
        page.set_default_timeout(20000)
        errors = []
        page.on('pageerror', lambda error: errors.append(str(error)))
        page.goto(url, wait_until='load', timeout=12000)
        page.wait_for_function('window.experiment')
        canvas = page.locator('canvas')
        start = page.evaluate('experiment.pose()')
        frontal = output / 'front.png'
        angled = output / 'orbit.png'
        canvas.screenshot(path=frontal, timeout=12000)
        page.mouse.move(960, 500)
        page.mouse.down()
        page.mouse.move(1110, 500, steps=6)
        page.mouse.up()
        end = page.evaluate('experiment.pose()')
        canvas.screenshot(path=angled, timeout=12000)
        with Image.open(frontal) as left, Image.open(angled) as right:
            assert left.size == right.size == (1920, 1080)
            assert ImageChops.difference(left.convert('RGB'), right.convert('RGB')).getbbox()
        assert abs(start['yaw'] - end['yaw']) >= .25 and start['position'] != end['position']
        page.mouse.dblclick(960, 500)
        assert page.evaluate('experiment.pose().yaw') == 0
        browser_data = page.evaluate("""async () => {
            const {gpu, vertices, triangles, canvas} = experiment
            const stats = await Promise.race([experiment.benchmark(), new Promise((_, reject) =>
                setTimeout(() => reject(Error('Benchmark exceeded 20 seconds')), 20000))])
            return {gpu, vertices, triangles, canvas, ...stats, user_agent: navigator.userAgent}
        }""")
        assert not errors, errors
        meta = json.loads((ROOT / 'mesh.json').read_text(encoding='utf-8'))
        assert browser_data['vertices'] == meta['vertices']
        assert browser_data['triangles'] == meta['triangles']
        result = {**browser_data, 'drag_before': start, 'drag_after': end}
        (output / 'benchmark.json').write_text(json.dumps(result, indent=2), encoding='utf-8')
        print(json.dumps(result))
        browser.close()


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--url')
    parser.add_argument('--output', type=Path, default=ROOT)
    args = parser.parse_args()
    if args.url:
        measure(args.url, args.output)
    else:
        with ThreadingHTTPServer(('127.0.0.1', 0), partial(SimpleHTTPRequestHandler, directory=ROOT)) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                measure(f'http://127.0.0.1:{server.server_port}/', args.output)
            finally:
                server.shutdown()
