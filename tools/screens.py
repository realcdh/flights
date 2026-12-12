"""Real-screen captures of the deployed static app (docs/) served locally, with the system Chrome.
Usage: python3 -I tools/screens.py <proto dir> <out dir>"""
import sys, pathlib, subprocess, time, socket
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(sys.argv[1]); OUT = pathlib.Path(sys.argv[2]); OUT.mkdir(parents=True, exist_ok=True)
CHROME = "/Applications/웹 브라우저/Google Chrome.app/Contents/MacOS/Google Chrome"
s = socket.socket(); s.bind(("127.0.0.1", 0)); port = s.getsockname()[1]; s.close()
srv = subprocess.Popen([sys.executable, "-m", "http.server", str(port), "--bind", "127.0.0.1"], cwd=ROOT / "docs",
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
print("server pid", srv.pid, flush=True)
try:
    time.sleep(1.5)
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path=CHROME, headless=True)
        pg = b.new_page(viewport={"width": 1500, "height": 1000}, device_scale_factor=1)
        base = f"http://127.0.0.1:{port}/"
        shots = [("screenshot_1.png", "index.html?city=boston", None),
                 ("screenshot_2.png", "index.html?city=new_york", "filled"),
                 ("screenshot_3.png", "index.html?city=seattle", "mins30"),
                 ("screenshot_4.png", "results.html", None)]
        for name, url, act in shots:
            pg.goto(base + url, wait_until="networkidle"); time.sleep(2.5)
            if act == "filled":
                pg.evaluate("""() => document.getElementById('plancard').click()""")
                time.sleep(3)
            if act == "mins30":
                pg.evaluate("""() => { const m = document.getElementById('mins'); m.value = 20; m.dispatchEvent(new Event('input')); }""")
                time.sleep(1)
            pg.screenshot(path=str(OUT / name))
            print("saved", name, flush=True)
        b.close()
finally:
    srv.terminate(); srv.wait()
