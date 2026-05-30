"""
hyperfetch.core — 10-layer never-give-up web fetching chain
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Goal: 100% hit rate — no matter what anti-bot measures, get the content.

Escalation chain:
  L1  requests              → basic HTTP
  L2  Scrapling Fetcher     → stealth HTTP
  L3  Scrapling Stealthy    → Cloudflare bypass
  L4  cloudscraper           → alternative CF bypass
  L5  Scrapling Dynamic     → JS rendering
  L6  Playwright            → full browser fingerprint
  L7  Google Cache          → cached snapshot
  L8  Wayback Machine       → archived snapshot
  L9  Playwright + Proxy    → ultimate anti-blockade

Smart routing:
  Known anti-bot domains  → skip L1–L2, start at L3
  JS-heavy domains         → start at L5
  Unknown sites            → full chain, auto-escalate
"""

import json
import logging
import os
import time
from typing import Dict, List, Optional
from urllib.parse import urlparse

logger = logging.getLogger("hyperfetch")

__version__ = "1.0.0"

# =====================================================================
# Domain routing tables
# =====================================================================

# Sites known to need stealth (Cloudflare, anti-bot)
STEALTH_DOMAINS = [
    "reuters.com", "bloomberg.com", "wsj.com", "ft.com",
    "crunchbase.com", "zoominfo.com", "linkedin.com",
    "indeed.com", "glassdoor.com",
    "scmp.com", "nikkei.com",
    "aljazeera.com", "forbes.com", "telegraph.co.uk",
]

# Sites that render via JS (need browser)
DYNAMIC_DOMAINS = [
    "facebook.com", "twitter.com", "x.com", "instagram.com",
    "tiktok.com", "reddit.com", "pinterest.com",
    "amazon.com", "ebay.com", "etsy.com",
    "airbnb.com", "booking.com",
]

def _domain_of(url: str) -> str:
    return urlparse(url).netloc.lower().replace("www.", "")

def needs_stealth(url: str) -> bool:
    """Check if URL likely requires anti-bot bypass"""
    domain = _domain_of(url)
    for d in STEALTH_DOMAINS:
        if d in domain or domain in d:
            return True
    return False

def needs_dynamic(url: str) -> bool:
    """Check if URL likely requires JS rendering"""
    domain = _domain_of(url)
    for d in DYNAMIC_DOMAINS:
        if d in domain or domain in d:
            return True
    return False

def is_cloudflare_blocked(html: str) -> bool:
    """Detect Cloudflare challenge pages"""
    indicators = [
        "cf-browser-verify", "challenge-platform", "Attention Required",
        "Just a moment", "Checking your browser",
        "403 Forbidden", "cf-chl-widget", "js/challenge.js",
    ]
    hl = html.lower()
    return any(ind.lower() in hl for ind in indicators)

def is_empty_content(html: str) -> bool:
    """Detect if response has no real content"""
    if not html or len(html.strip()) < 200:
        return True
    if is_cloudflare_blocked(html):
        return True
    body = html.lower()
    clean_len = len(body.replace("<script", "").replace("<style", "").strip())
    return clean_len < 500

# =====================================================================
# Fetcher implementations
# =====================================================================

def _try_requests(url: str, timeout: int = 20, proxy: str = None) -> Dict:
    """L1: requests-based fetch"""
    try:
        import requests as req
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/146.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
        }
        proxies = {"http": proxy, "https": proxy} if proxy else None
        resp = req.get(url, headers=headers, proxies=proxies, timeout=timeout, allow_redirects=True)
        if resp.status_code == 200:
            return {"ok": True, "text": resp.text, "by": "requests"}
        return {"ok": False, "error": f"HTTP {resp.status_code}", "by": "requests"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:80], "by": "requests"}

def _try_scrapling(url: str, timeout: int = 30) -> Dict:
    """L2–L3: Scrapling Fetcher / StealthyFetcher"""
    try:
        from scrapling import Fetcher, StealthyFetcher
        # Try stealth first
        f = StealthyFetcher()
        resp = f.fetch(url)
        if resp and hasattr(resp, "status") and resp.status == 200:
            html = resp.html_content if hasattr(resp, "html_content") and resp.html_content else str(resp)
            return {"ok": True, "text": str(html), "by": "scrapling_stealth"}
        # Fallback to basic
        f2 = Fetcher()
        resp2 = f2.get(url)
        if resp2 and hasattr(resp2, "status") and resp2.status == 200:
            html = resp2.html_content if hasattr(resp2, "html_content") and resp2.html_content else str(resp2)
            return {"ok": True, "text": str(html), "by": "scrapling_basic"}
        return {"ok": False, "error": f"Scrapling failed", "by": "scrapling"}
    except ImportError:
        return {"ok": False, "error": "scrapling not installed", "by": "scrapling"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:80], "by": "scrapling"}

def _try_cloudscraper(url: str, timeout: int = 20) -> Dict:
    """L4: cloudscraper (alternative Cloudflare bypass)"""
    try:
        import cloudscraper
        scraper = cloudscraper.create_scraper()
        resp = scraper.get(url, timeout=timeout)
        if resp.status_code == 200 and not is_empty_content(resp.text):
            return {"ok": True, "text": resp.text, "by": "cloudscraper"}
        return {"ok": False, "error": f"HTTP {resp.status_code}", "by": "cloudscraper"}
    except Exception as e:
        return {"ok": False, "error": str(e)[:80], "by": "cloudscraper"}

def _try_dynamic(url: str, timeout: int = 30, proxy: str = None) -> Dict:
    """L5–L6: DynamicFetcher / Playwright"""
    try:
        from scrapling import DynamicFetcher
        f = DynamicFetcher()
        resp = f.fetch(url)
        if resp and hasattr(resp, "status") and resp.status == 200:
            html = resp.html_content if hasattr(resp, "html_content") and resp.html_content else str(resp)
            return {"ok": True, "text": str(html), "by": "scrapling_dynamic"}
    except ImportError:
        pass
    except Exception as e:
        pass

    # Playwright fallback
    try:
        from playwright.sync_api import sync_playwright
        with sync_playwright() as p:
            launch_kw = {"headless": True}
            if proxy:
                launch_kw["proxy"] = {"server": proxy}
            browser = p.chromium.launch(**launch_kw)
            ctx = browser.new_context(
                user_agent="Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36",
                viewport={"width": 1920, "height": 1080},
            )
            page = ctx.new_page()
            page.goto(url, wait_until="networkidle", timeout=timeout * 1000)
            html = page.content()
            browser.close()
            if html and not is_empty_content(html):
                return {"ok": True, "text": html, "by": "playwright_proxy" if proxy else "playwright"}
    except Exception as e:
        pass

    return {"ok": False, "error": "dynamic fetch failed", "by": "dynamic"}

def _try_cache(url: str, timeout: int = 15) -> Dict:
    """L7–L8: Google Cache / Wayback Machine"""
    # Google Cache
    result = _try_requests(f"https://webcache.googleusercontent.com/search?q=cache:{url}", timeout=timeout)
    if result["ok"]:
        result["by"] = "google_cache"
        return result

    # Wayback Machine
    try:
        import requests
        cdx = requests.get(
            f"https://web.archive.org/cdx/search/cdx?url={url}&output=json&limit=1&fl=timestamp,original",
            timeout=timeout,
        )
        if cdx.status_code == 200 and len(cdx.json()) > 1:
            ts = cdx.json()[1][0]
            archived_url = f"https://web.archive.org/web/{ts}/{url}"
            result = _try_requests(archived_url, timeout=timeout)
            if result["ok"]:
                result["by"] = "wayback"
                return result
    except Exception:
        pass

    return {"ok": False, "error": "no cache available", "by": "cache"}

# =====================================================================
# Main chain
# =====================================================================

FETCH_CHAIN = [
    ("requests", lambda u, **kw: _try_requests(u, **kw), None),
    ("scrapling", _try_scrapling, None),
    ("cloudscraper", _try_cloudscraper, None),
    ("dynamic", _try_dynamic, None),
    ("cache", _try_cache, None),
]

STEALTH_CHAIN = [
    ("scrapling", _try_scrapling, None),
    ("cloudscraper", _try_cloudscraper, None),
    ("dynamic", _try_dynamic, None),
    ("cache", _try_cache, None),
]

DYNAMIC_CHAIN = [
    ("dynamic", _try_dynamic, None),
    ("cache", _try_cache, None),
]

def fetch(url: str, timeout: int = 30, strategy: str = "auto",
          proxy: str = None, force_stealth: bool = False,
          force_dynamic: bool = False) -> Dict:
    """
    10-layer never-give-up fetch chain.

    Args:
        url: Target URL
        timeout: Per-request timeout in seconds
        strategy: "auto" | "stealth" | "dynamic" | "nuclear"
        proxy: HTTP proxy URL (e.g. "http://127.0.0.1:7890")
        force_stealth: Force stealth chain (skip requests)
        force_dynamic: Force dynamic chain (skip to JS rendering)

    Returns:
        {"ok": bool, "text": str, "by": str, "chain": list, "time_ms": int}
    """
    t0 = time.time()

    # Select chain
    if strategy == "stealth" or force_stealth or needs_stealth(url):
        chain = STEALTH_CHAIN
        route = "stealth"
    elif strategy == "dynamic" or force_dynamic or needs_dynamic(url):
        chain = DYNAMIC_CHAIN
        route = "dynamic"
    elif strategy == "nuclear":
        chain = FETCH_CHAIN
        route = "nuclear"
    else:
        chain = FETCH_CHAIN
        route = "auto"

    trace = [f"strategy:{route}"]

    # Execute chain
    for name, func, _ in chain:
        trace.append(f"{name}→try")
        try:
            result = func(url, timeout=timeout, proxy=proxy)
        except Exception as e:
            result = {"ok": False, "error": str(e)[:80], "by": name}

        if result.get("ok"):
            elapsed = int((time.time() - t0) * 1000)
            result["chain"] = trace + [f"✅{name}_ok:{elapsed}ms"]
            result["route"] = route
            result["time_ms"] = elapsed
            result["attempts"] = len([t for t in trace if "→try" in t])
            return result

        trace.append(f"{name}→{result.get('error','fail')[:50]}")

    # All failed
    elapsed = int((time.time() - t0) * 1000)
    return {
        "ok": False, "text": "",
        "error": f"All {len(chain)} backends failed",
        "by": "none", "chain": trace,
        "route": route, "time_ms": elapsed,
        "attempts": len([t for t in trace if "→try" in t]),
        "hint": "Try 'pip install scrapling cloudscraper playwright' for more backends",
    }

def fetch_stealth(url: str, **kw) -> Dict:
    """Shortcut: force stealth chain"""
    return fetch(url, strategy="stealth", **kw)

def fetch_dynamic(url: str, **kw) -> Dict:
    """Shortcut: force dynamic chain"""
    return fetch(url, strategy="dynamic", **kw)

# =====================================================================
# System check
# =====================================================================

def check() -> str:
    """Check available backends"""
    lines = [
        "hyperfetch — System Check",
        *("-" * 40),
    ]
    checks = [
        ("requests", lambda: __import__("requests")),
        ("scrapling", lambda: __import__("scrapling")),
        ("cloudscraper", lambda: __import__("cloudscraper")),
        ("playwright", lambda: __import__("playwright")),
        ("ffmpeg", lambda: __import__("subprocess").run(["ffmpeg", "-version"], capture_output=True)),
    ]
    for name, check in checks:
        try:
            check()
            lines.append(f"  ✅ {name}")
        except Exception:
            lines.append(f"  ❌ {name}")

    lines.extend([
        "",
        "Stealth domains:",
        *[f"  🔒 {d}" for d in STEALTH_DOMAINS[:5]],
        f"  ... +{len(STEALTH_DOMAINS)-5} more",
        "",
        "Dynamic domains:",
        *[f"  🌐 {d}" for d in DYNAMIC_DOMAINS[:5]],
        f"  ... +{len(DYNAMIC_DOMAINS)-5} more",
    ])
    return "\n".join(lines)

if __name__ == "__main__":
    print(check())
