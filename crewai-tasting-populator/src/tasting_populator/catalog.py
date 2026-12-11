from __future__ import annotations

import hashlib
import html
import json
import re
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Sequence
from xml.sax.saxutils import escape as xml_escape

from tasting_populator.models import CommerceLink, ShareProduct, TastingDraft
from tasting_populator.pipeline import to_template_definition
from tasting_populator.validation import ValidationError, validate_template

MANIFEST_VERSION = 1
AFFILIATE_DISCLOSURE = (
    "Some product links are affiliate links. If you buy through them, "
    "Tasting Partner may earn a commission at no extra cost to you."
)


def slugify(value: str) -> str:
    normalized = unicodedata.normalize("NFKD", value)
    ascii_value = normalized.encode("ascii", "ignore").decode("ascii").lower()
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_value).strip("-")
    return slug or hashlib.sha1(value.encode("utf-8")).hexdigest()[:12]


def _url(site_url: str, path: str) -> str:
    return f"{site_url.rstrip('/')}/{path.lstrip('/')}"


def _rel_link(link: CommerceLink) -> str:
    return str(link.url)


def _description(product: ShareProduct) -> str:
    parts = [product.brand or "", product.quantity or ""]
    return " · ".join(part for part in parts if part)


def _structured_data(
    *,
    name: str,
    description: str,
    locale: str,
    canonical: str,
    updated_at: str,
    products: Sequence[ShareProduct],
) -> dict[str, Any]:
    items: list[dict[str, Any]] = []
    for position, product in enumerate(products, start=1):
        node: dict[str, Any] = {
            "@type": "Product",
            "name": product.name,
        }
        if product.brand:
            node["brand"] = {"@type": "Brand", "name": product.brand}
        if product.barcode:
            key = "gtin13" if len(product.barcode) == 13 else "gtin"
            node[key] = product.barcode
        if product.link:
            node["offers"] = {
                "@type": "Offer",
                "url": _rel_link(product.link),
                "availability": "https://schema.org/InStock",
            }
        items.append(
            {
                "@type": "ListItem",
                "position": position,
                "item": node,
            }
        )
    return {
        "@context": "https://schema.org",
        "@graph": [
            {
                "@type": "WebPage",
                "name": name,
                "description": description,
                "inLanguage": locale,
                "url": canonical,
                "dateModified": updated_at,
            },
            {
                "@type": "ItemList",
                "name": name,
                "numberOfItems": len(items),
                "itemListElement": items,
            },
        ],
    }


def _render_page(
    *,
    draft: TastingDraft,
    locale: str,
    slug: str,
    site_url: str,
    noindex: bool,
) -> str:
    envelope = draft.locales[locale]
    payload = envelope.payload
    locales = list(draft.locales.keys())
    path = f"{locale}/tastings/{slug}.html"
    canonical = _url(site_url, path)
    raw_url = _url(site_url, f"tastings/{slug}.json")
    name = payload.name
    description = payload.description or (
        f"{name}: a curated tasting with {len(payload.products)} products."
    )
    updated_at = draft.updatedAt
    product_sources = draft.sources.get(locale, {})

    alternate_links = "\n".join(
        f'    <link rel="alternate" hreflang="{alt}" href="{html.escape(_url(site_url, f"{alt}/tastings/{slug}.html"))}">'
        for alt in locales
    )
    default_href = html.escape(_url(site_url, f"{locales[0]}/tastings/{slug}.html"))
    alternate_links += f'\n    <link rel="alternate" hreflang="x-default" href="{default_href}">'

    robots = "noindex, nofollow" if noindex else "index, follow"

    product_html: list[str] = []
    for product in payload.products:
        details = _description(product)
        parts = [f"<li><h3>{html.escape(product.name)}</h3>"]
        if details:
            parts.append(f'<p class="meta">{html.escape(details)}</p>')
        if product.barcode:
            parts.append(f'<p class="barcode">Barcode: {html.escape(product.barcode)}</p>')
        if product.note:
            parts.append(f'<p class="note">{html.escape(product.note)}</p>')
        notes = product_sources.get(product.name, [])
        if notes:
            links = " ".join(
                f'<a href="{html.escape(str(note.sourceUrl))}" rel="noopener">{html.escape(note.sourceTitle or str(note.sourceUrl))}</a>'
                for note in notes
            )
            parts.append(f'<p class="sources">Sources: {links}</p>')
        if product.link:
            parts.append(
                f'<p><a class="buy" rel="sponsored nofollow noopener" '
                f'href="{html.escape(_rel_link(product.link))}">Buy via {html.escape(product.link.provider)}</a></p>'
            )
        parts.append("</li>")
        product_html.append("".join(parts))

    basket_html = ""
    if payload.basket:
        basket_html = (
            f'<p class="basket"><a rel="sponsored nofollow noopener" '
            f'href="{html.escape(_rel_link(payload.basket))}">Open the basket</a></p>'
        )

    structured = _structured_data(
        name=name,
        description=description,
        locale=locale,
        canonical=canonical,
        updated_at=updated_at,
        products=payload.products,
    )
    structured_json = json.dumps(structured, ensure_ascii=False).replace("</", "<\\/")
    title = f"{name} · Tasting Partner"

    return f"""<!doctype html>
<html lang="{html.escape(locale)}">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>{html.escape(title)}</title>
    <meta name="description" content="{html.escape(description)}">
    <meta name="robots" content="{robots}">
    <link rel="canonical" href="{html.escape(canonical)}">
{alternate_links}
    <meta property="og:type" content="article">
    <meta property="og:title" content="{html.escape(name)}">
    <meta property="og:description" content="{html.escape(description)}">
    <meta property="og:url" content="{html.escape(canonical)}">
    <meta property="og:locale" content="{html.escape(locale)}">
    <meta name="twitter:card" content="summary">
    <meta name="twitter:title" content="{html.escape(name)}">
    <meta name="twitter:description" content="{html.escape(description)}">
    <script type="application/ld+json">{structured_json}</script>
  </head>
  <body>
    <header><nav><a href="{html.escape(_url(site_url, "index.html"))}">Tasting Partner tastings</a></nav></header>
    <main>
      <article>
        <h1>{html.escape(name)}</h1>
        <p class="updated">Last updated: {html.escape(updated_at)}</p>
        <p class="description">{html.escape(payload.description or "")}</p>
        <section>
          <h2>Products</h2>
          <ol class="products">
            {"".join(product_html)}
          </ol>
        </section>
        {basket_html}
        <p class="raw"><a href="{html.escape(raw_url)}">View the raw JSON used by the app</a></p>
        <p class="disclosure">{html.escape(AFFILIATE_DISCLOSURE)}</p>
      </article>
    </main>
  </body>
</html>
"""


def _render_index(entries: Sequence[dict[str, Any]], site_url: str, updated_at: str) -> str:
    items = []
    for entry in entries:
        href = entry["htmlUrls"][entry["locales"][0]]
        items.append(
            f'<li><a href="{html.escape(href)}">{html.escape(entry["name"])}</a> '
            f'<span class="updated">({html.escape(entry["updatedAt"])})</span></li>'
        )
    return f"""<!doctype html>
<html lang="en">
  <head>
    <meta charset="utf-8">
    <meta name="viewport" content="width=device-width, initial-scale=1">
    <title>Tasting Partner tastings</title>
    <meta name="description" content="Published tasting templates from Tasting Partner.">
    <link rel="canonical" href="{html.escape(_url(site_url, "index.html"))}">
    <meta name="robots" content="index, follow">
  </head>
  <body>
    <main>
      <h1>Tasting Partner tastings</h1>
      <p>Last updated: {html.escape(updated_at)}</p>
      <p>Curated tasting templates you can add to the Tasting Partner app.</p>
      <ul class="tastings">
        {"".join(items)}
      </ul>
      <p><a href="{html.escape(_url(site_url, "manifest.json"))}">Catalog manifest (JSON)</a></p>
    </main>
  </body>
</html>
"""


def _render_sitemap(urls: Sequence[str]) -> str:
    body = "\n".join(f"  <url><loc>{xml_escape(url)}</loc></url>" for url in urls)
    return (
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n'
        f"{body}\n</urlset>\n"
    )


def _render_llms(entries: Sequence[dict[str, Any]], site_url: str) -> str:
    lines = [
        "# Tasting Partner tastings",
        "",
        "> Published, human-readable tasting templates from Tasting Partner, "
        "with links to the raw JSON used by the app.",
        "",
        "## Tastings",
    ]
    for entry in entries:
        for locale in entry["locales"]:
            lines.append(
                f"- [{entry['name']} ({locale})]({entry['htmlUrls'][locale]})"
            )
    lines += [
        "",
        "## Raw data",
        f"- [Catalog manifest]({_url(site_url, 'manifest.json')})",
        f"- [Sitemap]({_url(site_url, 'sitemap.xml')})",
        "",
    ]
    return "\n".join(lines)


def _write(path: Path, content: str) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content, encoding="utf-8")


def build_catalog(
    drafts: Sequence[TastingDraft],
    site_url: str,
    output_dir: Path,
    *,
    staging: bool = False,
) -> Path:
    """Render the static catalog from validated drafts.

    One draft list feeds every output (HTML, JSON, manifest, sitemap, llms.txt),
    so the surfaces cannot drift. Unless ``staging`` is set, every draft must be
    approved and free of review flags.
    """
    updated_at = datetime.now(timezone.utc).replace(microsecond=0).isoformat()
    entries: list[dict[str, Any]] = []
    sitemap_urls = [_url(site_url, "index.html")]

    for draft in drafts:
        if draft.reviewRequired:
            if not staging:
                raise ValidationError(
                    f"draft {draft.templateId!r} requires review before publication"
                )
        definition = to_template_definition(draft)
        validate_template(definition)
        slug = slugify(draft.templateId)
        data = definition.model_dump(mode="json", exclude_none=True)
        raw = (json.dumps(data, ensure_ascii=False, indent=2) + "\n").encode("utf-8")
        digest = hashlib.sha256(raw).hexdigest()
        _write(output_dir / "tastings" / f"{slug}.json", raw.decode("utf-8"))

        locales = list(draft.locales.keys())
        html_urls: dict[str, str] = {}
        for locale in locales:
            page = _render_page(
                draft=draft,
                locale=locale,
                slug=slug,
                site_url=site_url,
                noindex=staging or draft.reviewRequired,
            )
            path = f"{locale}/tastings/{slug}.html"
            _write(output_dir / path, page)
            html_urls[locale] = _url(site_url, path)
            sitemap_urls.append(_url(site_url, path))

        entries.append(
            {
                "templateId": draft.templateId,
                "name": draft.locales[locales[0]].payload.name,
                "updatedAt": draft.updatedAt,
                "locales": locales,
                "htmlUrls": html_urls,
                "htmlUrl": html_urls[locales[0]],
                "jsonUrl": _url(site_url, f"tastings/{slug}.json"),
                "hash": f"sha256:{digest}",
                "approved": not draft.reviewRequired,
            }
        )

    manifest = {
        "version": MANIFEST_VERSION,
        "updatedAt": updated_at,
        "siteUrl": site_url.rstrip("/"),
        "tastings": entries,
    }
    _write(
        output_dir / "manifest.json",
        json.dumps(manifest, ensure_ascii=False, indent=2) + "\n",
    )
    _write(output_dir / "index.html", _render_index(entries, site_url, updated_at))
    _write(output_dir / "sitemap.xml", _render_sitemap(sitemap_urls))
    _write(
        output_dir / "robots.txt",
        f"User-agent: *\nAllow: /\nSitemap: {_url(site_url, 'sitemap.xml')}\n",
    )
    _write(output_dir / "llms.txt", _render_llms(entries, site_url))
    return output_dir
