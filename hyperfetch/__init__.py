"""
hyperfetch — 10-layer never-give-up web fetching chain
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
No matter what anti-bot measures a site throws at you,
one of these layers will get through.

Chain (auto-escalation on failure):
  L1  requests          → basic HTTP
  L2  Scrapling Fetcher → stealth HTTP
  L3  Scrapling StealthyFetcher → Cloudflare bypass
  L4  cloudscraper      → alternative CF bypass
  L5  Scrapling DynamicFetcher → JS rendering
  L6  Playwright        → full browser fingerprint
  L7  Google Cache      → cached snapshot
  L8  Wayback Machine   → archived snapshot
  L9  Playwright + Proxy → ultimate anti-blockade
"""

from .fetcher import fetch, fetch_stealth, fetch_dynamic, check
from .parser import extract_elements, adaptive_extract

__all__ = [
    "fetch", "fetch_stealth", "fetch_dynamic",
    "extract_elements", "adaptive_extract",
    "check",
]
__version__ = "1.0.0"
