#!/usr/bin/env python3
"""
Generates standalone, SEO-friendly HTML files for each page section in
_source.html (a preserved copy of the original SPA shell).

Each page becomes its own directory at /{page-id}/index.html so URLs like
/about-us render a full document (no client-side routing required for the
initial paint). Search engines can crawl and index each page independently.

The generator:
  - Reads _source.html (SPA shell with every page as a <div class="page">)
  - Splits the page sections, keeping only the target section per file
  - Rewrites onclick="navigate('X')" hooks into real /X hrefs
  - Swaps the SPA routing script for a minimal one (kept: reveal, FAQ, calc)
  - Writes per-page HTML plus sitemap.xml, robots.txt, and a basic 404
"""

import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SRC = ROOT / "_source.html"
SITE_URL = "https://cryptisio.com"

PAGES = [
    ("home", "/", "Cryptisio | Premium Digital Asset Strategy",
     "Actionable intelligence for modern business. Leave legacy banking behind and integrate blockchain.",
     "1.0"),
    ("about-us", "/about-us", "Our Ethos | Cryptisio",
     "Discover the Cryptisio mandate: radical efficiency, action over theory, and transparent accounting.",
     "0.9"),
    ("intelligence-archive", "/intelligence-archive", "Intelligence Archive | Cryptisio",
     "Deep-dive playbooks and guides for decentralizing your enterprise.",
     "0.9"),
    ("contact-us", "/contact-us", "Secure Contact | Cryptisio",
     "Reach out for treasury consulting, PR pitches, or API integration partnerships.",
     "0.8"),
    ("terms-and-privacy", "/terms-and-privacy", "Terms & Privacy | Cryptisio",
     "Read our legal protocols and terms of service regarding digital asset strategy.",
     "0.3"),
    ("crypto-payments-checkout", "/crypto-payments-checkout",
     "Stop Losing International Sales: Crypto Payments | Cryptisio",
     "How to bypass legacy gateways and implement crypto checkouts.",
     "0.8"),
    ("web3-pr-strategy", "/web3-pr-strategy",
     "Cutting Through Web3 Noise: Effective PR | Cryptisio",
     "Strategic PR for crypto and Web3 projects.",
     "0.8"),
    ("ai-treasury-trading", "/ai-treasury-trading",
     "AI in Crypto Trading for Treasuries | Cryptisio",
     "Automating treasury risk management with AI algorithms.",
     "0.8"),
    ("stablecoin-payroll", "/stablecoin-payroll",
     "The Stablecoin Payroll Revolution | Cryptisio",
     "Fund international contractor payroll instantly with stablecoins.",
     "0.8"),
    ("corporate-crypto-tax", "/corporate-crypto-tax",
     "Navigating Corporate Crypto Tax | Cryptisio",
     "Sub-ledger solutions for precise cost-basis tracking.",
     "0.8"),
]

PAGE_ID_TO_PATH = {pid: path for (pid, path, *_rest) in PAGES}


def path_for(page_id: str) -> str:
    return PAGE_ID_TO_PATH.get(page_id, "/" + page_id)


def read_source() -> str:
    return SRC.read_text(encoding="utf-8")


def find_page_sections(html: str):
    """Locate every <div id=... class="page ..."> block.

    The page divs sit at a consistent indentation (4 spaces). Each is
    terminated by the first subsequent "\n    </div>" — the matching close
    at that same indentation.
    """
    pattern = re.compile(r'<div id="([a-z0-9\-]+)" class="page(?: [^"]*)?">')
    results = []
    for match in pattern.finditer(html):
        page_id = match.group(1)
        start = match.start()
        close_idx = html.find("\n    </div>", match.end())
        if close_idx == -1:
            raise RuntimeError(f"Could not find closing </div> for '{page_id}'")
        end = close_idx + len("\n    </div>")
        results.append((page_id, start, end))
    return results


def rewrite_navigate_hooks(html: str) -> str:
    """Convert onclick="navigate('X')" hooks into real navigation.

    - <a onclick="navigate('X')">       -> <a href="/X">
    - <any other onclick="navigate('X')"> -> <any onclick="location.href='/X'">
    """
    # Anchors — emit a real href so crawlers can follow.
    html = re.sub(
        r'<a onclick="navigate\(\'([a-z0-9\-]+)\'\)"',
        lambda m: f'<a href="{path_for(m.group(1))}"',
        html,
    )
    # Non-anchor elements — keep click-to-navigate, but via location.href.
    html = re.sub(
        r'onclick="navigate\(\'([a-z0-9\-]+)\'\)"',
        lambda m: f'onclick="location.href=\'{path_for(m.group(1))}\'"',
        html,
    )
    return html


def per_page_head(title: str, description: str, canonical: str) -> str:
    return (
        f'<title>{title}</title>\n'
        f'<meta name="description" content="{description}">\n'
        f'<link rel="canonical" href="{SITE_URL}{canonical}">\n'
        f'<meta property="og:title" content="{title}">\n'
        f'<meta property="og:description" content="{description}">\n'
        f'<meta property="og:url" content="{SITE_URL}{canonical}">\n'
        f'<meta property="og:type" content="website">\n'
        f'<meta name="twitter:card" content="summary_large_image">\n'
        f'<meta name="twitter:title" content="{title}">\n'
        f'<meta name="twitter:description" content="{description}">\n'
        f'<link rel="icon" href="https://cdn-icons-png.flaticon.com/512/1490/1490847.png" type="image/png">\n'
    )


MINIMAL_SCRIPT = """<script>
function toggleFaq(el){el.classList.toggle('active');}
function updateCalc(){
    var s=document.getElementById('volume-slider');
    if(!s)return;
    var vol=s.value;
    document.getElementById('vol-display').innerText="$"+Number(vol).toLocaleString();
    var legacy=vol*0.03; var savings=(legacy-0.05)*12;
    document.getElementById('legacy-fee').innerText="$"+legacy.toLocaleString(undefined,{minimumFractionDigits:0,maximumFractionDigits:0});
    document.getElementById('annual-savings').innerText="$"+savings.toLocaleString(undefined,{minimumFractionDigits:0,maximumFractionDigits:0});
}
function handleScroll(){
    var reveals=document.querySelectorAll('.reveal');
    var wh=window.innerHeight;
    reveals.forEach(function(r){
        if(r.getBoundingClientRect().top<wh-100)r.classList.add('active');
    });
}
window.addEventListener('scroll',handleScroll);
window.addEventListener('load',handleScroll);
handleScroll();
</script>
"""


def generate_pages():
    src_html = read_source()
    sections = find_page_sections(src_html)
    section_by_id = {pid: (s, e) for (pid, s, e) in sections}
    first_start = min(s for (_, s, _) in sections)
    last_end = max(e for (_, _, e) in sections)

    header = src_html[:first_start]
    tail = src_html[last_end:]

    # Drop the global title/description/favicon — we inject per-page versions.
    header = re.sub(r"<title>.*?</title>", "", header, flags=re.S)
    header = re.sub(r'<meta name="description"[^>]*>', "", header)
    header = re.sub(r'<link rel="icon"[^>]*>', "", header)

    # Replace the original <script>...</script> with the minimal helper script.
    tail = re.sub(
        r"<script>.*?</script>",
        MINIMAL_SCRIPT.rstrip(),
        tail,
        count=1,
        flags=re.S,
    )

    # Rewrite navigation hooks in header, tail, and every section.
    header = rewrite_navigate_hooks(header)
    tail = rewrite_navigate_hooks(tail)

    for (page_id, page_path, title, description, _priority) in PAGES:
        if page_id not in section_by_id:
            raise RuntimeError(f"Page section missing from source: {page_id}")
        s, e = section_by_id[page_id]
        section_html = rewrite_navigate_hooks(src_html[s:e])

        # Strip any embedded <script> blocks inside the page section — the
        # minimal script at the tail already covers their behaviors.
        section_html = re.sub(r"<script>.*?</script>", "", section_html, flags=re.S)

        # Force the rendered section to be the active one.
        section_html = re.sub(
            r'(<div id="' + re.escape(page_id) + r'" class="page)(?: ([^"]*))?"',
            lambda m: (
                f'{m.group(1)} active"'
                if not m.group(2)
                else (
                    f'{m.group(1)} {m.group(2)}"'
                    if " active" in (" " + m.group(2))
                    else f'{m.group(1)} {m.group(2)} active"'
                )
            ),
            section_html,
            count=1,
        )

        head_extras = per_page_head(title, description, page_path)
        out_html = (
            header.replace("</head>", head_extras + "</head>", 1)
            + section_html
            + tail
        )

        if page_id == "home":
            out_path = ROOT / "index.html"
        else:
            out_dir = ROOT / page_id
            out_dir.mkdir(parents=True, exist_ok=True)
            out_path = out_dir / "index.html"

        out_path.write_text(out_html, encoding="utf-8")
        print(f"wrote {out_path.relative_to(ROOT)}")


def generate_sitemap():
    lastmod = "2026-04-18"
    entries = []
    for (_pid, path, _title, _desc, priority) in PAGES:
        entries.append(
            "  <url>\n"
            f"    <loc>{SITE_URL}{path}</loc>\n"
            f"    <lastmod>{lastmod}</lastmod>\n"
            f"    <changefreq>monthly</changefreq>\n"
            f"    <priority>{priority}</priority>\n"
            "  </url>"
        )
    xml = (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        + "\n".join(entries)
        + "\n</urlset>\n"
    )
    (ROOT / "sitemap.xml").write_text(xml, encoding="utf-8")
    print("wrote sitemap.xml")


def generate_robots():
    content = (
        "User-agent: *\n"
        "Allow: /\n"
        f"Sitemap: {SITE_URL}/sitemap.xml\n"
    )
    (ROOT / "robots.txt").write_text(content, encoding="utf-8")
    print("wrote robots.txt")


def generate_404():
    html = (
        '<!DOCTYPE html><html lang="en"><head><meta charset="UTF-8">'
        '<title>Not Found | Cryptisio</title>'
        '<meta name="robots" content="noindex">'
        '<meta http-equiv="refresh" content="0; url=/">'
        f'<link rel="canonical" href="{SITE_URL}/">'
        '</head><body>'
        '<p>Page not found. Redirecting to <a href="/">Cryptisio</a>.</p>'
        '</body></html>\n'
    )
    (ROOT / "404.html").write_text(html, encoding="utf-8")
    print("wrote 404.html")


if __name__ == "__main__":
    generate_pages()
    generate_sitemap()
    generate_robots()
    generate_404()
