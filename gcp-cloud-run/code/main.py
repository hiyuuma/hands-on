import html
import os

import markdown
from flask import Flask, jsonify, render_template_string, request

app = Flask(__name__)

PAGE = """<!doctype html>
<html lang="ja">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Markdownプレビュー＆文字数カウンタ</title>
<style>
  body { font-family: sans-serif; margin: 2rem auto; max-width: 960px; padding: 0 1rem; }
  textarea { width: 100%; height: 220px; font-family: monospace; }
  .grid { display: grid; grid-template-columns: 1fr 1fr; gap: 1rem; }
  #preview { border: 1px solid #ccc; padding: 1rem; min-height: 220px; }
  .counts { color: #555; margin: 0.5rem 0; }
  @media (max-width: 700px) { .grid { grid-template-columns: 1fr; } }
</style>
</head>
<body>
<h1>Markdownプレビュー＆文字数カウンタ</h1>
<p>Cloud Run ハンズオン用の小さなWebアプリです。左にMarkdownを書くと、右にプレビューと文字数が出ます。</p>
<div class="counts" id="counts">文字数: 0 / 行数: 0 / 単語数: 0</div>
<div class="grid">
  <textarea id="src" placeholder="# 見出し&#10;ここにMarkdownを書いてください"></textarea>
  <div id="preview"></div>
</div>
<script>
const src = document.getElementById('src');
const preview = document.getElementById('preview');
const counts = document.getElementById('counts');
let timer = null;
src.addEventListener('input', () => {
  clearTimeout(timer);
  timer = setTimeout(async () => {
    const res = await fetch('/render', {
      method: 'POST',
      headers: {'Content-Type': 'application/json'},
      body: JSON.stringify({text: src.value})
    });
    const data = await res.json();
    preview.innerHTML = data.html;
    counts.textContent = `文字数: ${data.chars} / 行数: ${data.lines} / 単語数: ${data.words}`;
  }, 300);
});
</script>
</body>
</html>"""


@app.get("/")
def index():
    return render_template_string(PAGE)


@app.get("/healthz")
def healthz():
    return jsonify(status="ok")


@app.post("/render")
def render():
    text = (request.get_json(silent=True) or {}).get("text", "")
    rendered = markdown.markdown(text, extensions=["fenced_code", "tables"])
    return jsonify(
        html=rendered,
        chars=len(text),
        lines=0 if not text else text.count("\n") + 1,
        words=len(text.split()),
    )


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
