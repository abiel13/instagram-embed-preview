"""Command-line interface for generating preview.html."""

from __future__ import annotations

import argparse
from pathlib import Path
import sys

from .client import PreviewError, fetch_embed_html


_PAGE_TEMPLATE = """<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <meta name="theme-color" content="#f6f3ee">
  <meta name="description" content="A clean, client-ready preview of a public Instagram post.">
  <title>Instagram Post Preview</title>
  <style>
    :root {
      color-scheme: light;
      font-family: Inter, ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont,
        "Segoe UI", sans-serif;
      color: #242321;
      background: #f6f3ee;
      font-synthesis: none;
      text-rendering: optimizeLegibility;
      -webkit-font-smoothing: antialiased;
      --ink: #242321;
      --muted: #716f6a;
      --line: #e7e2da;
      --paper: #f6f3ee;
      --coral: #e98a72;
      --green: #566d52;
    }
    * { box-sizing: border-box; }
    body {
      margin: 0;
      min-width: 320px;
      min-height: 100vh;
      background:
        radial-gradient(ellipse at 82% 12%, rgba(233, 138, 114, .13), transparent 34rem),
        radial-gradient(ellipse at 12% 90%, rgba(142, 165, 126, .12), transparent 34rem),
        var(--paper);
    }
    .shell { width: min(1200px, calc(100% - 72px)); margin: 0 auto; }
    .topbar {
      min-height: 86px;
      display: flex;
      align-items: center;
      justify-content: space-between;
      border-bottom: 1px solid var(--line);
    }
    .brand { display: inline-flex; align-items: center; gap: 12px; }
    .brand-mark {
      width: 34px;
      height: 34px;
      display: grid;
      place-items: center;
      border-radius: 11px;
      background: linear-gradient(145deg, #f8c56d 0%, #ee8b72 49%, #c66da5 100%);
      box-shadow: inset 0 0 0 1px rgba(255, 255, 255, .45);
    }
    .brand-mark::after {
      content: "";
      width: 14px;
      height: 14px;
      border: 1.7px solid #fffaf3;
      border-radius: 5px;
      box-shadow: 5px -5px 0 -3px #fffaf3;
    }
    .brand-name { font-size: 13px; font-weight: 720; letter-spacing: -.035em; }
    .platform-tag {
      display: inline-flex;
      align-items: center;
      gap: 9px;
      padding: 9px 13px;
      border: 1px solid #e6dfd6;
      border-radius: 999px;
      background: rgba(255, 255, 255, .56);
      color: #5f5c57;
      font-size: 11px;
      font-weight: 600;
    }
    .platform-mark {
      width: 13px;
      height: 13px;
      position: relative;
      display: inline-block;
      border: 1.5px solid #d87c73;
      border-radius: 4px;
    }
    .platform-mark::before {
      content: "";
      position: absolute;
      width: 4px;
      height: 4px;
      left: 3px;
      top: 3px;
      border: 1px solid #d87c73;
      border-radius: 50%;
    }
    .platform-mark::after {
      content: "";
      position: absolute;
      width: 2px;
      height: 2px;
      top: 1px;
      right: 1px;
      border-radius: 50%;
      background: #d87c73;
    }
    main { padding: 0 0 48px; }
    .hero {
      display: grid;
      grid-template-columns: minmax(0, .9fr) minmax(390px, .84fr);
      align-items: center;
      gap: clamp(48px, 8vw, 112px);
      padding: 74px 0 70px;
    }
    .copy { max-width: 505px; }
    .eyebrow {
      display: flex;
      align-items: center;
      gap: 10px;
      margin: 0 0 23px;
      color: var(--green);
      font-size: 10px;
      font-weight: 750;
      letter-spacing: .16em;
      text-transform: uppercase;
    }
    .eyebrow::before { content: ""; width: 22px; height: 1px; background: var(--coral); }
    h1 {
      max-width: 510px;
      margin: 0;
      font-family: Georgia, "Times New Roman", serif;
      font-size: clamp(48px, 5.7vw, 72px);
      font-weight: 400;
      line-height: .98;
      letter-spacing: -.06em;
    }
    .lede {
      max-width: 390px;
      margin: 24px 0 0;
      color: var(--muted);
      font-size: 15px;
      line-height: 1.75;
    }
    .copy-note {
      display: flex;
      align-items: center;
      gap: 12px;
      margin-top: 37px;
      color: #5e5d58;
      font-size: 11px;
      line-height: 1.5;
    }
    .note-rule { width: 35px; height: 1px; flex: 0 0 auto; background: #c9c0b5; }
    .preview-card {
      width: 100%;
      max-width: 500px;
      justify-self: end;
      padding: 20px;
      border: 1px solid rgba(58, 51, 42, .08);
      border-radius: 25px;
      background: #fff;
      box-shadow: 0 26px 72px rgba(61, 50, 37, .12), 0 3px 8px rgba(61, 50, 37, .035);
    }
    .card-head {
      display: flex;
      align-items: center;
      justify-content: space-between;
      gap: 12px;
      padding: 2px 3px 16px;
    }
    .card-label { color: #8a857d; font-size: 9px; font-weight: 750; letter-spacing: .15em; }
    .card-type { display: inline-flex; align-items: center; gap: 7px; color: #55524d; font-size: 10px; font-weight: 600; }
    .embed-stage {
      min-height: 460px;
      display: flex;
      align-items: flex-start;
      justify-content: center;
      overflow-x: auto;
      padding: 10px 5px;
      border: 1px solid #eeeae4;
      border-radius: 16px;
      background:
        radial-gradient(circle at 1px 1px, rgba(91, 83, 72, .09) 1px, transparent 0) 0 0 / 16px 16px,
        #fbfaf8;
    }
    .embed-stage blockquote { margin-left: auto !important; margin-right: auto !important; }
    .card-foot {
      display: flex;
      align-items: center;
      gap: 9px;
      padding: 14px 3px 1px;
      color: #858079;
      font-size: 10px;
    }
    .foot-dot { width: 6px; height: 6px; border-radius: 50%; background: #95ad7d; }
    footer {
      display: flex;
      justify-content: space-between;
      gap: 16px;
      padding: 23px 0 28px;
      border-top: 1px solid var(--line);
      color: #89847c;
      font-size: 10px;
      letter-spacing: .04em;
    }
    @media (max-width: 900px) {
      .hero { grid-template-columns: 1fr; gap: 38px; padding: 58px 0 48px; }
      .copy { max-width: 680px; }
      .preview-card { justify-self: center; }
      .copy-note { margin-top: 24px; }
    }
    @media (max-width: 600px) {
      .shell { width: min(100% - 36px, 520px); }
      .topbar { min-height: 72px; }
      .platform-tag { padding: 8px 10px; font-size: 10px; }
      .hero { gap: 30px; padding: 47px 0 38px; }
      h1 { font-size: clamp(46px, 13vw, 60px); }
      .lede { margin-top: 18px; font-size: 14px; }
      .copy-note { margin-top: 22px; }
      .preview-card { padding: 12px; border-radius: 20px; }
      .embed-stage { min-height: 430px; padding: 8px 0; }
      footer { flex-direction: column; }
    }
  </style>
</head>
<body>
  <div class="shell">
    <header class="topbar">
      <div class="brand" aria-label="Postview">
        <span class="brand-mark" aria-hidden="true"></span>
        <span class="brand-name">postview</span>
      </div>
      <span class="platform-tag"><span class="platform-mark" aria-hidden="true"></span>Instagram</span>
    </header>
    <main>
      <section class="hero" aria-labelledby="page-title">
        <div class="copy">
          <p class="eyebrow">Client review</p>
          <h1 id="page-title">Your post,<br>beautifully in view.</h1>
          <p class="lede">A clear, client-ready look at your public Instagram post, with the original content front and center.</p>
          <div class="copy-note"><span class="note-rule" aria-hidden="true"></span><span>A thoughtful first look, without distractions.</span></div>
        </div>
        <article class="preview-card" aria-label="Instagram post preview">
          <header class="card-head">
            <span class="card-label">POST PREVIEW</span>
            <span class="card-type"><span class="platform-mark" aria-hidden="true"></span>Instagram</span>
          </header>
          <div class="embed-stage">
            __INSTAGRAM_EMBED_HTML__
          </div>
          <div class="card-foot"><span class="foot-dot" aria-hidden="true"></span>Ready for your review</div>
        </article>
      </section>
    </main>
    <footer><span>POSTVIEW</span><span>Instagram post preview</span></footer>
  </div>
</body>
</html>
"""


def render_page(embed_html: str) -> str:
    """Place Instagram's returned HTML into the client-facing preview."""
    return _PAGE_TEMPLATE.replace("__INSTAGRAM_EMBED_HTML__", embed_html, 1)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m embed_preview",
        description="Write a preview of a public Instagram post or Reel.",
    )
    parser.add_argument("url", help="HTTPS Instagram post or Reel URL")
    args = parser.parse_args(argv)

    try:
        embed_html = fetch_embed_html(args.url)
        Path("preview.html").write_text(render_page(embed_html), encoding="utf-8")
    except PreviewError as exc:
        print(f"error: {exc}", file=sys.stderr)
        return 1
    except OSError as exc:
        print(f"error: could not write preview.html: {exc}", file=sys.stderr)
        return 1

    print("Wrote preview.html")
    return 0
