import os
from urllib.parse import urlparse

from playwright.sync_api import sync_playwright

_proxy_url = os.environ.get("HTTPS_PROXY") or os.environ.get("https_proxy")
PROXY = None
if _proxy_url:
    u = urlparse(_proxy_url)
    PROXY = {"server": f"{u.scheme}://{u.hostname}:{u.port}"}
    if u.username:
        PROXY["username"] = u.username
    if u.password:
        PROXY["password"] = u.password

URL = "https://md-tools-1096573216062.asia-northeast1.run.app"
OUT = os.path.expanduser("~/workspace/hands-on/gcp-cloud-run/screenshots")
SAMPLE = """# Cloud Runにデプロイ成功

これは**ハンズオン**の動作確認です。

- MarkdownがHTMLに変換される
- 文字数が数えられる

## まとめ
GCPの Cloud Run で動いています。"""

with sync_playwright() as p:
    b = p.chromium.launch(proxy=PROXY)
    pg = b.new_page(viewport={"width": 1280, "height": 800})
    pg.goto(URL, wait_until="networkidle", timeout=120000)
    pg.fill("#src", SAMPLE)
    pg.wait_for_function(
        "document.querySelector('#preview').innerHTML.includes('デプロイ成功')",
        timeout=30000,
    )
    pg.wait_for_timeout(500)
    pg.screenshot(path=f"{OUT}/app_desktop.png", full_page=True)
    pg2 = b.new_page(viewport={"width": 390, "height": 844})
    pg2.goto(URL, wait_until="networkidle", timeout=120000)
    pg2.fill("#src", SAMPLE)
    pg2.wait_for_function(
        "document.querySelector('#preview').innerHTML.includes('デプロイ成功')",
        timeout=30000,
    )
    pg2.wait_for_timeout(500)
    pg2.screenshot(path=f"{OUT}/app_mobile.png", full_page=True)
    b.close()
print("SHOTS_OK")
