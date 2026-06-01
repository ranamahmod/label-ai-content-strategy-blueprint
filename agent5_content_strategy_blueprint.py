"""
Agent 5: Content Strategy Blueprint
Generates a 30-day content calendar based on brand niche, target audience,
and competitor post analysis. Outputs HTML calendar, Notion-ready CSV, and
Chart.js format mix visualization.

Usage:
    python agent5_content_strategy_blueprint.py \
        --niche "fitness coaching" \
        --audience "women 25-45" \
        --competitors "url1,url2,url3"
"""

import argparse
import csv
import json
import os
import re
import sys
import time
from datetime import datetime, timedelta
from urllib.parse import urlparse

import requests
from bs4 import BeautifulSoup
from dotenv import load_dotenv
from groq import Groq

load_dotenv()

GROQ_API_KEY = os.getenv("GROQ_API_KEY")
GROQ_MODEL = "llama3-70b-8192"

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-US,en;q=0.9",
}

DAYS_IN_CALENDAR = 30


def parse_args():
    parser = argparse.ArgumentParser(
        description="Content Strategy Blueprint — 30-Day Calendar powered by Groq AI"
    )
    parser.add_argument("--niche", required=True, help="Your brand niche (e.g. 'fitness coaching')")
    parser.add_argument("--audience", required=True, help="Target audience description (e.g. 'women 25-45')")
    parser.add_argument(
        "--competitors",
        default="",
        help="Comma-separated competitor post or profile URLs (optional but recommended)",
    )
    return parser.parse_args()


def scrape_competitor_post(url: str) -> dict:
    """Scrape a single competitor post or profile for content signals."""
    result = {"url": url, "text": "", "platform": "unknown", "status": "partial"}
    try:
        if "instagram.com" in url:
            result["platform"] = "instagram"
        elif "tiktok.com" in url:
            result["platform"] = "tiktok"
        elif "linkedin.com" in url:
            result["platform"] = "linkedin"
        elif "youtube.com" in url or "youtu.be" in url:
            result["platform"] = "youtube"
        else:
            result["platform"] = "web"

        resp = requests.get(url, headers=HEADERS, timeout=12)
        resp.raise_for_status()
        soup = BeautifulSoup(resp.text, "lxml")

        # Pull og:description, meta description, and visible text
        og_desc = soup.find("meta", {"property": "og:description"})
        meta_desc = soup.find("meta", {"name": "description"})
        og_title = soup.find("meta", {"property": "og:title"})

        parts = []
        if og_title:
            parts.append(og_title.get("content", ""))
        if og_desc:
            parts.append(og_desc.get("content", ""))
        elif meta_desc:
            parts.append(meta_desc.get("content", ""))

        for tag in soup(["script", "style", "nav", "footer"]):
            tag.decompose()
        visible = soup.get_text(separator=" ", strip=True)[:1500]
        parts.append(visible)

        result["text"] = "\n".join(filter(None, parts))[:2000]
        result["status"] = "scraped"
        print(f"  [+] Scraped {result['platform']}: {url[:60]}...")
    except Exception as e:
        result["status"] = "error"
        result["error"] = str(e)
        print(f"  [!] Could not scrape {url[:60]}: {e}")
    return result


def scrape_competitors(urls: list) -> list:
    results = []
    for url in urls:
        url = url.strip()
        if url:
            data = scrape_competitor_post(url)
            results.append(data)
            time.sleep(1.0)
    return results


def generate_strategy_with_groq(niche: str, audience: str, competitor_data: list) -> dict:
    """Generate the full 30-day content strategy using Groq AI."""
    if not GROQ_API_KEY:
        print("[!] GROQ_API_KEY not set. Generating placeholder calendar.")
        return _placeholder_strategy(niche, audience)

    client = Groq(api_key=GROQ_API_KEY)

    competitor_context = ""
    for i, c in enumerate(competitor_data[:5]):
        competitor_context += f"\nCompetitor {i+1} ({c.get('platform', 'unknown')}):\n{c.get('text', '')[:400]}\n"

    if not competitor_context:
        competitor_context = "No competitor data provided. Generate strategy based on niche and audience alone."

    prompt = f"""You are a world-class social media content strategist.

BRAND NICHE: {niche}
TARGET AUDIENCE: {audience}
COMPETITOR INTEL:
{competitor_context}

Generate a 30-day content strategy. Return ONLY valid JSON (no markdown, no extra text):

{{
  "strategy_summary": "2-3 sentence overview of the content strategy approach",
  "content_gaps": ["gap1", "gap2", "gap3"],
  "winning_formats": ["format1", "format2", "format3"],
  "format_mix": {{"Reels/Short Video": 35, "Carousel": 25, "Single Image": 20, "Story": 10, "Long-form Video": 10}},
  "content_pillars": [
    {{"pillar": "pillar name", "description": "what this pillar covers", "percentage": 30}},
    {{"pillar": "pillar name", "description": "what this pillar covers", "percentage": 25}},
    {{"pillar": "pillar name", "description": "what this pillar covers", "percentage": 25}},
    {{"pillar": "pillar name", "description": "what this pillar covers", "percentage": 20}}
  ],
  "calendar": [
    {{
      "day": 1,
      "date_label": "Day 1",
      "format": "Reels/Short Video",
      "pillar": "pillar name",
      "hook": "Attention-grabbing opening hook (1 sentence)",
      "caption_angle": "Emotional/persuasive angle for the caption",
      "post_type": "Educational|Entertaining|Promotional|Community|Inspirational",
      "cta": "Specific call to action",
      "platform": "Instagram|TikTok|LinkedIn|YouTube"
    }}
  ]
}}

IMPORTANT: The "calendar" array MUST contain exactly 30 entries, one for each day.
Vary the formats, post types, and platforms throughout the month.
Make hooks specific and scroll-stopping for the "{audience}" audience in the "{niche}" niche.
Ensure format_mix values sum to 100."""

    print("[*] Generating 30-day content strategy with Groq AI...")
    try:
        chat = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=[{"role": "user", "content": prompt}],
            temperature=0.6,
            max_tokens=4000,
        )
        raw = chat.choices[0].message.content.strip()
        raw = re.sub(r"^```(?:json)?\s*", "", raw)
        raw = re.sub(r"\s*```$", "", raw)

        # Handle truncation gracefully — find the last complete calendar entry
        try:
            strategy = json.loads(raw)
        except json.JSONDecodeError:
            # Try to recover truncated JSON
            last_bracket = raw.rfind("}]}")
            if last_bracket != -1:
                raw_fixed = raw[: last_bracket + 3]
                strategy = json.loads(raw_fixed)
            else:
                raise

        # Ensure we have exactly 30 days; pad if AI returned fewer
        calendar = strategy.get("calendar", [])
        while len(calendar) < DAYS_IN_CALENDAR:
            day_num = len(calendar) + 1
            calendar.append({
                "day": day_num,
                "date_label": f"Day {day_num}",
                "format": "Single Image",
                "pillar": strategy.get("content_pillars", [{}])[day_num % len(strategy.get("content_pillars", [{}]))].get("pillar", "Value"),
                "hook": f"Scroll-stopping hook for day {day_num}",
                "caption_angle": "Inspirational + value-driven",
                "post_type": "Educational",
                "cta": "Save this for later!",
                "platform": "Instagram",
            })
        strategy["calendar"] = calendar[:DAYS_IN_CALENDAR]

        print(f"[+] Strategy generated: {len(strategy['calendar'])} days in calendar.")
        return strategy

    except Exception as e:
        print(f"[!] Groq strategy generation error: {e}")
        return _placeholder_strategy(niche, audience)


def _placeholder_strategy(niche: str, audience: str) -> dict:
    formats = ["Reels/Short Video", "Carousel", "Single Image", "Story", "Long-form Video"]
    post_types = ["Educational", "Entertaining", "Promotional", "Community", "Inspirational"]
    platforms = ["Instagram", "TikTok", "LinkedIn", "Instagram", "Instagram"]
    hooks = [
        f"Nobody talks about this {niche} secret...",
        f"The {niche} mistake 90% of {audience} make...",
        f"I tried this for 30 days and here's what happened...",
        f"Your {niche} routine is missing THIS one thing...",
        f"Stop doing this if you want {niche} results fast...",
    ]
    calendar = []
    for i in range(DAYS_IN_CALENDAR):
        calendar.append({
            "day": i + 1,
            "date_label": f"Day {i+1}",
            "format": formats[i % len(formats)],
            "pillar": "Value / Education",
            "hook": hooks[i % len(hooks)],
            "caption_angle": "Value-driven + relatable",
            "post_type": post_types[i % len(post_types)],
            "cta": "Save + Share" if i % 3 == 0 else "Comment below!",
            "platform": platforms[i % len(platforms)],
        })
    return {
        "strategy_summary": f"Set GROQ_API_KEY in .env for AI-generated strategy. This is a placeholder 30-day calendar for {niche} targeting {audience}.",
        "content_gaps": ["Add GROQ_API_KEY to unlock real gap analysis"],
        "winning_formats": ["Reels", "Carousels", "Behind-the-scenes"],
        "format_mix": {"Reels/Short Video": 35, "Carousel": 25, "Single Image": 20, "Story": 10, "Long-form Video": 10},
        "content_pillars": [
            {"pillar": "Education", "description": "Teach your audience something valuable", "percentage": 30},
            {"pillar": "Entertainment", "description": "Keep them coming back for more", "percentage": 25},
            {"pillar": "Inspiration", "description": "Motivate and connect emotionally", "percentage": 25},
            {"pillar": "Promotion", "description": "Convert followers to customers", "percentage": 20},
        ],
        "calendar": calendar,
    }


def export_notion_csv(strategy: dict, niche: str, filename: str, start_date: datetime):
    """Export the 30-day calendar as a Notion-ready CSV."""
    rows = []
    for entry in strategy.get("calendar", []):
        day_num = entry.get("day", 1)
        post_date = start_date + timedelta(days=day_num - 1)
        rows.append({
            "Day": day_num,
            "Date": post_date.strftime("%Y-%m-%d"),
            "Platform": entry.get("platform", ""),
            "Format": entry.get("format", ""),
            "Content Pillar": entry.get("pillar", ""),
            "Post Type": entry.get("post_type", ""),
            "Hook": entry.get("hook", ""),
            "Caption Angle": entry.get("caption_angle", ""),
            "CTA": entry.get("cta", ""),
            "Status": "Not Started",
            "Notes": "",
        })

    with open(filename, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"[+] Notion CSV exported: {filename}")


def build_html_report(strategy: dict, niche: str, audience: str, start_date: datetime) -> str:
    timestamp = datetime.now().strftime("%B %d, %Y at %I:%M %p")
    calendar = strategy.get("calendar", [])
    pillars = strategy.get("content_pillars", [])
    fmt_mix = strategy.get("format_mix", {})
    gaps = strategy.get("content_gaps", [])
    winning_formats = strategy.get("winning_formats", [])
    summary = strategy.get("strategy_summary", "")

    # Build calendar table rows
    format_colors = {
        "Reels/Short Video": "#6c63ff",
        "Carousel": "#f59e0b",
        "Single Image": "#10b981",
        "Story": "#06b6d4",
        "Long-form Video": "#ef4444",
        "Blog Post": "#8b5cf6",
        "Podcast Clip": "#ec4899",
    }
    post_type_colors = {
        "Educational": "#3b82f6",
        "Entertaining": "#f59e0b",
        "Promotional": "#ef4444",
        "Community": "#10b981",
        "Inspirational": "#8b5cf6",
    }
    platform_icons = {
        "Instagram": "📸",
        "TikTok": "🎵",
        "LinkedIn": "💼",
        "YouTube": "▶️",
        "Facebook": "👤",
    }

    calendar_rows = ""
    for entry in calendar:
        day_num = entry.get("day", 1)
        post_date = start_date + timedelta(days=day_num - 1)
        date_str = post_date.strftime("%b %d")
        fmt = entry.get("format", "Single Image")
        fmt_color = format_colors.get(fmt, "#6c63ff")
        post_type = entry.get("post_type", "Educational")
        pt_color = post_type_colors.get(post_type, "#6b7280")
        platform = entry.get("platform", "Instagram")
        plat_icon = platform_icons.get(platform, "🌐")
        hook = entry.get("hook", "")
        caption_angle = entry.get("caption_angle", "")
        cta = entry.get("cta", "")
        pillar = entry.get("pillar", "")

        # Alternate row shade
        row_bg = "#12151f" if day_num % 2 == 0 else ""

        calendar_rows += f"""
        <tr style="{'background:'+row_bg+';' if row_bg else ''}">
          <td style="font-weight:700; color:#fff; white-space:nowrap;">{date_str}<br/><span style="color:var(--muted); font-size:0.75rem; font-weight:400;">Day {day_num}</span></td>
          <td>{plat_icon} {platform}</td>
          <td><span style="background:{fmt_color}22; color:{fmt_color}; border:1px solid {fmt_color}; padding:3px 8px; border-radius:10px; font-size:0.78rem; white-space:nowrap;">{fmt}</span></td>
          <td style="color:#c4b5fd; font-size:0.85rem;">{pillar}</td>
          <td><span style="background:{pt_color}22; color:{pt_color}; border:1px solid {pt_color}; padding:3px 8px; border-radius:10px; font-size:0.78rem;">{post_type}</span></td>
          <td style="font-style:italic; color:#e2e8f0; font-size:0.88rem; max-width:220px;">"{hook}"</td>
          <td style="color:var(--muted); font-size:0.85rem; max-width:180px;">{caption_angle}</td>
          <td style="color:var(--accent3); font-size:0.85rem;">{cta}</td>
        </tr>"""

    # Pillars section
    pillar_cards = ""
    pillar_colors_list = ["#6c63ff", "#ff6584", "#43e97b", "#f59e0b", "#06b6d4"]
    for i, p in enumerate(pillars):
        color = pillar_colors_list[i % len(pillar_colors_list)]
        pillar_cards += f"""
        <div class="pillar-card" style="border-left: 4px solid {color};">
          <div class="pillar-name" style="color:{color};">{p.get('pillar', 'Pillar')}</div>
          <div class="pillar-pct" style="color:{color};">{p.get('percentage', 0)}%</div>
          <div class="pillar-desc">{p.get('description', '')}</div>
        </div>"""

    gaps_html = "".join(f"<li>{g}</li>" for g in gaps)
    winning_html = "".join(f'<span class="win-pill">{w}</span>' for w in winning_formats)

    # Chart data
    fmt_labels = json.dumps(list(fmt_mix.keys()))
    fmt_values = json.dumps(list(fmt_mix.values()))

    # Format distribution for secondary chart (post types)
    post_type_counts = {}
    for entry in calendar:
        pt = entry.get("post_type", "Other")
        post_type_counts[pt] = post_type_counts.get(pt, 0) + 1
    pt_labels = json.dumps(list(post_type_counts.keys()))
    pt_values = json.dumps(list(post_type_counts.values()))
    pt_colors = json.dumps([post_type_colors.get(k, "#6b7280") for k in post_type_counts.keys()])

    html = f"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1.0"/>
<title>30-Day Content Strategy — {niche}</title>
<script src="https://cdn.jsdelivr.net/npm/chart.js@4.4.0/dist/chart.umd.min.js"></script>
<style>
  :root {{
    --bg: #0f1117; --card: #1a1d27; --accent: #6c63ff;
    --accent2: #ff6584; --accent3: #43e97b;
    --text: #e2e8f0; --muted: #94a3b8; --border: #2d3148;
  }}
  * {{ box-sizing: border-box; margin: 0; padding: 0; }}
  body {{ background: var(--bg); color: var(--text); font-family: 'Segoe UI', system-ui, sans-serif; }}
  .header {{ background: linear-gradient(135deg, #1a1d27 0%, #0a2d1a 100%); border-bottom: 2px solid var(--accent3); padding: 36px 48px; }}
  .header h1 {{ font-size: 2rem; font-weight: 700; color: #fff; }}
  .header .subtitle {{ color: var(--muted); margin-top: 8px; }}
  .header-tags {{ display: flex; gap: 12px; margin-top: 16px; flex-wrap: wrap; }}
  .tag {{ background: #1e2333; border: 1px solid var(--border); color: var(--text); padding: 5px 14px; border-radius: 20px; font-size: 0.83rem; }}
  .container {{ max-width: 1400px; margin: 0 auto; padding: 40px 24px; }}
  .section-title {{ font-size: 1.1rem; font-weight: 600; color: var(--accent); text-transform: uppercase; letter-spacing: 0.05em; margin-bottom: 20px; }}
  .card {{ background: var(--card); border: 1px solid var(--border); border-radius: 12px; padding: 28px; margin-bottom: 24px; }}
  .grid-3 {{ display: grid; grid-template-columns: 1fr 1fr 1fr; gap: 24px; margin-bottom: 24px; }}
  @media (max-width: 900px) {{ .grid-3 {{ grid-template-columns: 1fr; }} }}
  .chart-wrap {{ position: relative; height: 260px; }}
  .pillars-grid {{ display: grid; grid-template-columns: repeat(auto-fill, minmax(220px, 1fr)); gap: 16px; margin-bottom: 24px; }}
  .pillar-card {{ background: #12151f; border-radius: 10px; padding: 18px; border: 1px solid var(--border); }}
  .pillar-name {{ font-size: 1rem; font-weight: 700; margin-bottom: 4px; }}
  .pillar-pct {{ font-size: 1.4rem; font-weight: 800; margin-bottom: 8px; }}
  .pillar-desc {{ color: var(--muted); font-size: 0.85rem; line-height: 1.5; }}
  .win-pill {{ background: #1e2333; border: 1px solid var(--accent3); color: #86efac; padding: 5px 12px; border-radius: 20px; font-size: 0.82rem; margin: 4px; display: inline-block; }}
  ul.gap-list {{ list-style: none; }}
  ul.gap-list li {{ padding: 10px 0; border-bottom: 1px solid var(--border); color: var(--text); font-size: 0.9rem; }}
  ul.gap-list li::before {{ content: "💡 "; }}
  ul.gap-list li:last-child {{ border-bottom: none; }}
  .summary-text {{ color: var(--text); line-height: 1.7; font-size: 0.95rem; }}
  /* Calendar table */
  .table-wrap {{ overflow-x: auto; }}
  table.calendar {{ width: 100%; border-collapse: collapse; font-size: 0.85rem; min-width: 900px; }}
  table.calendar th {{ color: var(--muted); font-weight: 600; text-transform: uppercase; font-size: 0.72rem; padding: 10px 12px; border-bottom: 2px solid var(--border); text-align: left; white-space: nowrap; background: #12151f; }}
  table.calendar td {{ padding: 11px 12px; border-bottom: 1px solid #1e2333; vertical-align: top; line-height: 1.4; }}
  table.calendar tr:hover td {{ background: #1a1d2f !important; }}
  .footer {{ text-align: center; padding: 32px; color: var(--muted); font-size: 0.82rem; border-top: 1px solid var(--border); margin-top: 20px; }}
</style>
</head>
<body>
<div class="header">
  <h1>30-Day Content Strategy Blueprint</h1>
  <div class="subtitle">AI-generated content calendar with gap analysis and format strategy</div>
  <div class="header-tags">
    <span class="tag">🎯 Niche: {niche}</span>
    <span class="tag">👥 Audience: {audience}</span>
    <span class="tag">📅 30 Days</span>
    <span class="tag">Generated: {timestamp}</span>
  </div>
</div>

<div class="container">

  <!-- Strategy Summary -->
  <div class="card">
    <div class="section-title">Strategy Overview</div>
    <p class="summary-text">{summary}</p>
  </div>

  <!-- Charts Row -->
  <div class="grid-3">
    <div class="card">
      <div class="section-title">Format Mix</div>
      <div class="chart-wrap"><canvas id="fmtChart"></canvas></div>
    </div>
    <div class="card">
      <div class="section-title">Post Type Distribution</div>
      <div class="chart-wrap"><canvas id="ptChart"></canvas></div>
    </div>
    <div style="display:flex; flex-direction:column; gap:24px;">
      <div class="card" style="flex:1;">
        <div class="section-title">Winning Formats</div>
        <div>{winning_html}</div>
      </div>
      <div class="card" style="flex:2;">
        <div class="section-title">Content Gaps to Exploit</div>
        <ul class="gap-list">{gaps_html}</ul>
      </div>
    </div>
  </div>

  <!-- Content Pillars -->
  <div class="section-title">Content Pillars</div>
  <div class="pillars-grid">{pillar_cards}</div>

  <!-- 30-Day Calendar -->
  <div class="card">
    <div class="section-title">30-Day Content Calendar</div>
    <div class="table-wrap">
      <table class="calendar">
        <thead>
          <tr>
            <th>Date</th>
            <th>Platform</th>
            <th>Format</th>
            <th>Pillar</th>
            <th>Post Type</th>
            <th>Hook</th>
            <th>Caption Angle</th>
            <th>CTA</th>
          </tr>
        </thead>
        <tbody>
          {calendar_rows}
        </tbody>
      </table>
    </div>
  </div>

</div>

<div class="footer">
  Generated by The Label AI Studios PH — Content Strategy Blueprint Agent &nbsp;|&nbsp; Powered by Groq AI + llama3-70b-8192
</div>

<script>
const fmtColors = ['#6c63ff','#ff6584','#43e97b','#f59e0b','#06b6d4','#ec4899'];
new Chart(document.getElementById('fmtChart'), {{
  type: 'doughnut',
  data: {{
    labels: {fmt_labels},
    datasets: [{{
      data: {fmt_values},
      backgroundColor: fmtColors,
      borderColor: '#0f1117',
      borderWidth: 3,
      hoverOffset: 6,
    }}]
  }},
  options: {{
    responsive: true, maintainAspectRatio: false,
    plugins: {{
      legend: {{ position: 'bottom', labels: {{ color: '#e2e8f0', font: {{ size: 11 }}, padding: 10 }} }}
    }}
  }}
}});

new Chart(document.getElementById('ptChart'), {{
  type: 'doughnut',
  data: {{
    labels: {pt_labels},
    datasets: [{{
      data: {pt_values},
      backgroundColor: {pt_colors},
      borderColor: '#0f1117',
      borderWidth: 3,
      hoverOffset: 6,
    }}]
  }},
  options: {{
    responsive: true, maintainAspectRatio: false,
    plugins: {{
      legend: {{ position: 'bottom', labels: {{ color: '#e2e8f0', font: {{ size: 11 }}, padding: 10 }} }}
    }}
  }}
}});
</script>
</body>
</html>"""
    return html


def main():
    args = parse_args()
    niche = args.niche.strip()
    audience = args.audience.strip()
    competitor_urls = [u.strip() for u in args.competitors.split(",") if u.strip()] if args.competitors else []

    print(f"[*] Building 30-Day Content Strategy Blueprint")
    print(f"    Niche: {niche}")
    print(f"    Audience: {audience}")
    print(f"    Competitor URLs: {len(competitor_urls)}")

    competitor_data = []
    if competitor_urls:
        print("[*] Scraping competitor posts...")
        competitor_data = scrape_competitors(competitor_urls)

    strategy = generate_strategy_with_groq(niche, audience, competitor_data)

    start_date = datetime.now().replace(hour=0, minute=0, second=0, microsecond=0) + timedelta(days=1)
    timestamp_str = datetime.now().strftime("%Y%m%d_%H%M%S")

    html = build_html_report(strategy, niche, audience, start_date)
    html_file = f"content_strategy_blueprint_{timestamp_str}.html"
    with open(html_file, "w", encoding="utf-8") as f:
        f.write(html)

    csv_file = f"content_calendar_notion_{timestamp_str}.csv"
    export_notion_csv(strategy, niche, csv_file, start_date)

    print(f"\n[✓] HTML blueprint: {html_file}")
    print(f"[✓] Notion CSV:     {csv_file}")
    print(f"    Calendar spans: {start_date.strftime('%b %d')} to {(start_date + timedelta(days=29)).strftime('%b %d, %Y')}")


if __name__ == "__main__":
    main()
