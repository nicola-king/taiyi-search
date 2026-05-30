"""
hyperfetch.backends — HTML parsing & element extraction backends
────────────────────────────────────────────────────────────────
Uses Scrapling's adaptive Selector for smart element location.
"""

from typing import Dict, List, Optional


def extract_elements(html: str, css_selector: str = None, xpath: str = None,
                     text_only: bool = True, max_items: int = 20) -> Dict:
    """
    Extract elements from HTML using CSS/XPath selectors.

    Args:
        html: Raw HTML string
        css_selector: CSS selector (e.g. "article h2")
        xpath: XPath selector
        text_only: Extract text only (vs raw HTML)
        max_items: Max items to return

    Returns:
        {"ok": bool, "items": [...], "count": int}
    """
    try:
        from scrapling import Selector
        sel = Selector(html) if isinstance(html, str) else Selector(content=html)
    except Exception as e:
        return {"ok": False, "error": str(e)}

    items = []
    try:
        if css_selector:
            elements = sel.css(css_selector)
        elif xpath:
            elements = sel.xpath(xpath)
        else:
            elements = sel

        if hasattr(elements, "__iter__"):
            for i, el in enumerate(elements):
                if i >= max_items:
                    break
                item = {}
                if text_only:
                    item["text"] = (
                        el.get_all_text(strip=True)[:2000]
                        if hasattr(el, "get_all_text") else str(el)[:500]
                    )
                else:
                    item["html"] = el.html_content[:2000] if hasattr(el, "html_content") else ""
                if hasattr(el, "attrib"):
                    if "href" in el.attrib:
                        item["href"] = el.attrib["href"]
                    if "src" in el.attrib:
                        item["src"] = el.attrib["src"]
                items.append(item)
    except Exception as e:
        return {"ok": False, "error": str(e)}

    return {"ok": True, "items": items, "count": len(items)}


def adaptive_extract(html: str, target_text: str = None) -> Dict:
    """
    Auto-locate elements by text content + generate CSS selector.

    Args:
        html: Raw HTML string
        target_text: Text to find (auto-generates selector)

    Returns:
        {"ok": bool, "text": str, "css_selector": str}
    """
    try:
        from scrapling import Selector
        sel = Selector(html) if isinstance(html, str) else Selector(content=html)

        if target_text:
            results = sel.find_by_text(target_text)
            if results:
                css = results.generate_css_selector
                return {
                    "ok": True,
                    "text": str(results.extract_first())[:5000] if hasattr(results, "extract_first") else str(results)[:5000],
                    "css_selector": str(css) if css else None,
                }
        return {"ok": True, "text": sel.get_all_text(strip=True)[:10000]}
    except Exception as e:
        return {"ok": False, "error": str(e)}
