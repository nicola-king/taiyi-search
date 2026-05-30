# 🕸️ hyperfetch

**10-layer never-give-up web fetching chain.** No matter what anti-bot measures a site throws at you, one of these layers will get through.

```bash
pip install hyperfetch
# With optional backends:
pip install "hyperfetch[full]"  # scrapling + cloudscraper + playwright
```

## Quickstart

```python
from hyperfetch import fetch

result = fetch("https://example.com")
print(result["text"][:500])
```

```bash
# CLI
hyperfetch fetch https://example.com
hyperfetch fetch https://reuters.com/technology --strategy stealth
hyperfetch fetch https://crunchbase.com --strategy nuclear --json
hyperfetch check
```

## The 10-Layer Chain

| Layer | Backend | Bypasses | Cost |
|-------|---------|----------|------|
| L1 | **requests** | Basic HTTP | 🟢 |
| L2 | **Scrapling Fetcher** | Simple anti-bot | 🟢 |
| L3 | **Scrapling StealthyFetcher** | Cloudflare Turnstile | 🟡 |
| L4 | **cloudscraper** | Alternative CF bypass | 🟡 |
| L5 | **Scrapling DynamicFetcher** | JS rendering | 🟡 |
| L6 | **Playwright** | Full browser fingerprint | 🔴 |
| L7 | **Google Cache** | Site down / blocked | 🟢 |
| L8 | **Wayback Machine** | Site removed | 🟢 |
| L9 | **Playwright + Proxy** | IP-blocked sites | 🔴 |
<!-- L10 reserved for future nuclear options -->

**Smart routing** — known anti-bot sites skip straight to the right layer:

```
reuters.com / bloomberg.com / wsj.com / ft.com
  → auto-routed to L3 (StealthyFetcher)

facebook.com / amazon.com / tiktok.com
  → auto-routed to L5 (JS rendering)

Unknown sites → L1 → fail → L2 → fail → ... → L9
```

## Strategies

| Strategy | Chain | Use case |
|----------|-------|----------|
| `auto` (default) | Smart routing | Unknown sites |
| `stealth` | L3 → L4 → L5 → L6 → ... | Known anti-bot sites |
| `dynamic` | L5 → L6 → L9 → L7 → L8 | JS-heavy sites |
| `nuclear` | L1 → L2 → ... → L9 | Must get, no matter what |

## Element Extraction

```python
from hyperfetch import fetch, extract_elements, adaptive_extract

result = fetch("https://example.com")
if result["ok"]:
    # CSS selector
    links = extract_elements(result["text"], css_selector="a")
    
    # Adaptive (find element by text, auto-generate selector)
    found = adaptive_extract(result["text"], target_text="Pricing")
```

## Python API

```python
def fetch(
    url: str,
    timeout: int = 30,
    strategy: str = "auto",
    proxy: str = None,
) -> Dict:
    """Returns {"ok": bool, "text": str, "by": str, "chain": [...], "time_ms": int}"""

def fetch_stealth(url: str, **kw) -> Dict:
    """Force stealth chain"""

def fetch_dynamic(url: str, **kw) -> Dict:
    """Force dynamic chain"""

def check() -> str:
    """Check available backends"""
```

## Install

```bash
# Core (requests only)
pip install hyperfetch

# Full (all backends)
pip install "hyperfetch[full]"
playwright install chromium

# Or from source
git clone https://github.com/YOUR_USERNAME/hyperfetch
cd hyperfetch && pip install -e ".[full]"
```

## Requirements

- Python 3.10+
- Optional: `scrapling`, `cloudscraper`, `playwright` (for higher layers)

## License

Apache 2.0
