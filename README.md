# label-ai-content-strategy-blueprint

An AI agent that analyzes competitor content and outputs a 30-day content calendar with hooks, caption frameworks, and format recommendations — delivered as an HTML report and a Notion-ready CSV.

## What It Does

Provide your brand niche, target audience, and (optionally) competitor post or profile URLs. The agent scrapes publicly visible content signals from each competitor URL, then uses Groq AI to build a complete 30-day content strategy: a strategy summary, content pillars with percentages, identified content gaps, winning formats, and a day-by-day calendar with platform, format, content pillar, post type, scroll-stopping hook, caption angle, and CTA for each post. The HTML report includes doughnut charts for format mix and post type distribution. The CSV is formatted for direct import into Notion.

## Who Buys This and at What Price

Social media managers, content strategists, and marketing agencies onboarding new clients or planning quarterly campaigns. Sold as a standalone deliverable at $500–$1,500 per 30-day blueprint, or included in a content strategy package at $2,000–$5,000. High-value for agencies because it's repeatable and customizable per client niche.

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env
# Edit .env and fill in your GROQ_API_KEY
```

### Required Environment Variables

| Variable | Description |
|----------|-------------|
| `GROQ_API_KEY` | Your Groq API key from [console.groq.com](https://console.groq.com) |

## Usage

```bash
python agent5_content_strategy_blueprint.py \
  --niche "fitness coaching" \
  --audience "women 25-45" \
  --competitors "https://www.instagram.com/kayla_itsines,https://www.tiktok.com/@blogilates"
```

The `--competitors` argument is optional but recommended for richer gap analysis. You can pass Instagram profiles, TikTok profiles, LinkedIn posts, YouTube videos, or any public URL.

### Arguments

| Argument | Required | Description |
|----------|----------|-------------|
| `--niche` | Yes | Your brand niche (e.g. `"fitness coaching"`, `"skincare"`, `"B2B SaaS"`) |
| `--audience` | Yes | Target audience description (e.g. `"women 25-45"`, `"startup founders"`) |
| `--competitors` | No | Comma-separated list of competitor URLs to analyze |

## Output

Two timestamped files are saved in the current directory:

```
content_strategy_blueprint_20260601_143022.html
content_calendar_notion_20260601_143022.csv
```

The HTML blueprint includes:
- Strategy overview summary
- Format mix doughnut chart
- Post type distribution chart
- Winning formats and content gaps to exploit
- Content pillar cards with percentages
- Full 30-day calendar table with date, platform, format, pillar, post type, hook, caption angle, and CTA

The Notion CSV includes columns: Day, Date, Platform, Format, Content Pillar, Post Type, Hook, Caption Angle, CTA, Status, Notes — ready to import as a Notion database.

---

Built by [The Label AI Studios PH](https://instagram.com/thelabelaistudios.ph)
