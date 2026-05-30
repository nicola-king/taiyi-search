"""
hyperfetch CLI — fetch, extract, check from the terminal
"""
import argparse
import json
import sys

from . import fetch, fetch_stealth, fetch_dynamic, extract_elements, check, __version__


def main():
    parser = argparse.ArgumentParser(
        prog="hyperfetch",
        description="10-layer never-give-up web fetching chain",
    )
    parser.add_argument("-V", "--version", action="version", version=__version__)

    sub = parser.add_subparsers(dest="cmd")

    # fetch
    p_fetch = sub.add_parser("fetch", help="Fetch a URL")
    p_fetch.add_argument("url")
    p_fetch.add_argument("--strategy", choices=["auto", "stealth", "dynamic", "nuclear"], default="auto")
    p_fetch.add_argument("--timeout", type=int, default=30)
    p_fetch.add_argument("--proxy", help="HTTP proxy URL")
    p_fetch.add_argument("--json", action="store_true", help="Output as JSON")
    p_fetch.add_argument("--preview", type=int, default=600, help="Preview chars")

    # check
    sub.add_parser("check", help="Check available backends")

    # extract
    p_extract = sub.add_parser("extract", help="Extract elements from HTML")
    p_extract.add_argument("url")
    p_extract.add_argument("--css", help="CSS selector")
    p_extract.add_argument("--preview", type=int, default=300)

    args = parser.parse_args()

    if args.cmd == "check":
        print(check())

    elif args.cmd == "fetch":
        result = fetch(args.url, strategy=args.strategy, timeout=args.timeout, proxy=args.proxy)
        if args.json:
            # Clean text for JSON output
            out = {k: v for k, v in result.items() if k != "text"}
            out["text_length"] = len(result.get("text", ""))
            out["text_preview"] = result.get("text", "")[:args.preview]
            print(json.dumps(out, indent=2, ensure_ascii=False))
        else:
            print(f"URL:    {args.url}")
            print(f"Status: {'✅' if result.get('ok') else '❌'} via {result.get('by','?')}")
            print(f"Route:  {result.get('route','?')} ({result.get('attempts',0)} backends tried)")
            print(f"Time:   {result.get('time_ms',0)}ms")
            print(f"Chain:  {[s for s in result.get('chain',[]) if '→' in s][-3:]}")
            if result.get("ok"):
                text = result.get("text", "")
                print(f"\n📄 {len(text)} chars\n")
                print(text[:args.preview])
                if len(text) > args.preview:
                    print(f"\n... ({len(text) - args.preview} more chars)")
            else:
                print(f"\n❌ {result.get('error','Unknown error')}")
                if "hint" in result:
                    print(f"💡 {result['hint']}")

    elif args.cmd == "extract":
        result = fetch(args.url)
        if result.get("ok"):
            elems = extract_elements(result["text"], css_selector=args.css)
            print(f"Extracted {elems.get('count',0)} elements:")
            for item in elems.get("items", [])[:10]:
                print(f"  • {item.get('text','')[:args.preview]}")
        else:
            print(f"❌ Fetch failed: {result.get('error','?')}")

    else:
        parser.print_help()
        sys.exit(1)


if __name__ == "__main__":
    main()
