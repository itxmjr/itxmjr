#!/usr/bin/env python3
"""Live browser preview of README.md, rendered by GitHub's own Markdown API.

    python3 scripts/preview.py            # http://127.0.0.1:8765
    python3 scripts/preview.py --port 9000

- Uses `gh api markdown` (same renderer/sanitizer as github.com), so what you
  see is what the profile will show. Requires `gh auth login`.
- raw.githubusercontent.com/itxmjr/itxmjr/main/<path> URLs are served from the
  local working tree, so asset edits show up before pushing.
- Dark / light toggle swaps <picture> sources like GitHub's theme does.
- Auto-reloads the page whenever README.md or assets/ change.
"""
import argparse
import html
import json
import re
import subprocess
import threading
import time
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
README = ROOT / "README.md"
RAW_PREFIX = "https://raw.githubusercontent.com/itxmjr/itxmjr/main/"
WATCH = [README, ROOT / "assets", ROOT / "profile-3d-contrib"]

state = {"version": 0, "html": "", "stamp": None}
lock = threading.Lock()

PAGE = """<!doctype html>
<html><head><meta charset="utf-8"><title>README preview</title>
<link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown-dark.css" id="css">
<style>
  body {{ margin:0; background:#0d1117; transition:background .2s; }}
  body.light {{ background:#fff; }}
  .bar {{ position:sticky; top:0; z-index:9; display:flex; gap:8px; justify-content:flex-end; align-items:center;
         padding:8px 16px; background:#161b22cc; backdrop-filter:blur(6px); font:13px system-ui; color:#8b949e; }}
  .bar button {{ background:#7c3aed; color:#fff; border:0; border-radius:6px; padding:5px 12px; cursor:pointer; }}
  .markdown-body {{ box-sizing:border-box; max-width:1012px; margin:24px auto; padding:32px;
                    border:1px solid #30363d; border-radius:6px; }}
  body.light .markdown-body {{ border-color:#d0d7de; }}
</style></head>
<body>
<div class="bar"><span>rendered by GitHub API · v{version}</span>
  <button onclick="toggle()">Toggle dark / light</button></div>
<article class="markdown-body">{body}</article>
<script>
const DARK = "https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown-dark.css";
const LIGHT = "https://cdn.jsdelivr.net/npm/github-markdown-css@5/github-markdown-light.css";
let theme = localStorage.getItem("theme") || "dark";
function apply() {{
  document.body.classList.toggle("light", theme === "light");
  document.getElementById("css").href = theme === "light" ? LIGHT : DARK;
  document.querySelectorAll("picture").forEach(p => {{
    const img = p.querySelector("img");
    if (!img.dataset.orig) img.dataset.orig = img.getAttribute("src");
    let pick = img.dataset.orig;
    p.querySelectorAll("source").forEach(s => {{
      if (!s.dataset.srcset) s.dataset.srcset = s.getAttribute("srcset");
      if ((s.media || "").includes(theme)) pick = s.dataset.srcset;
      s.removeAttribute("srcset");
    }});
    img.src = pick;
  }});
}}
function toggle() {{ theme = theme === "dark" ? "light" : "dark"; localStorage.setItem("theme", theme); apply(); }}
apply();
const v = {version};
setInterval(async () => {{
  try {{ const r = await fetch("/__version"); if ((await r.text()) != v) location.reload(); }} catch (e) {{}}
}}, 1000);
</script></body></html>"""


def snapshot():
    files = []
    for w in WATCH:
        if w.is_file():
            files.append(w)
        elif w.is_dir():
            files.extend(p for p in w.rglob("*") if p.is_file())
    return tuple(sorted((str(p), p.stat().st_mtime_ns) for p in files))


def localize(m):
    url = html.unescape(m.group(2))
    if url.startswith(RAW_PREFIX):
        rel = url[len(RAW_PREFIX):].split("?")[0]
        if (ROOT / rel).is_file():
            url = "/" + rel + f"?v={state['version']}"
    return f'{m.group(1)}="{html.escape(url)}"'


def render():
    payload = json.dumps({"text": README.read_text(), "mode": "gfm", "context": "itxmjr/itxmjr"})
    out = subprocess.run(["gh", "api", "markdown", "--input", "-"], input=payload,
                         capture_output=True, text=True)
    if out.returncode != 0:
        return f"<pre>gh api markdown failed:\n{html.escape(out.stderr)}</pre>"
    body = out.stdout
    # Swap camo proxies for the original URL so local assets and fresh images load.
    body = re.sub(r'(src|srcset)="https://camo\.githubusercontent\.com/[^"]+"\s+data-canonical-src="([^"]+)"',
                  lambda m: f'{m.group(1)}="{m.group(2)}"', body)
    return re.sub(r'(src|srcset|href)="([^"]+)"', localize, body)


def watcher():
    while True:
        stamp = snapshot()
        if stamp != state["stamp"]:
            with lock:
                state["version"] += 1
                state["stamp"] = stamp
                state["html"] = PAGE.format(version=state["version"], body=render())
            print(f"[preview] rendered v{state['version']}", flush=True)
        time.sleep(0.7)


class Handler(SimpleHTTPRequestHandler):
    def __init__(self, *a, **kw):
        super().__init__(*a, directory=str(ROOT), **kw)

    def log_message(self, *a):
        pass

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            data, ctype = state["html"].encode(), "text/html; charset=utf-8"
        elif path == "/__version":
            data, ctype = str(state["version"]).encode(), "text/plain"
        else:
            return super().do_GET()
        self.send_response(200)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    args = ap.parse_args()
    threading.Thread(target=watcher, daemon=True).start()
    while not state["html"]:
        time.sleep(0.1)
    print(f"[preview] http://127.0.0.1:{args.port}  (Ctrl+C to stop)", flush=True)
    ThreadingHTTPServer(("127.0.0.1", args.port), Handler).serve_forever()


if __name__ == "__main__":
    main()
