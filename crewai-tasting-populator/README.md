# Tasting Populator

Deterministic, provider-agnostic pipeline that turns a tasting theme into a Tasting Partner template
JSON, then renders a static Cloudflare Pages catalog with a human-readable HTML
page, the raw JSON the app consumes, a manifest, and SEO/LLM discovery files.

## What it produces

For every approved tasting:

- `tastings/<slug>.json` — the template definition consumed by the app
- `<locale>/tastings/<slug>.html` — a reviewable, crawlable page
- `index.html`, `manifest.json`, `sitemap.xml`, `robots.txt`, `llms.txt`

Commerce links are provider-agnostic: `{ "provider": "awin", "url": "…" }` on a
product and an optional tasting-level basket link with the same shape. Awin is
the first provider; Amazon or others are added as new provider adapters without
changing the tasting schema.

## CrewAI (optional)

The default CLI and pipeline are deterministic and do not require CrewAI or an
LLM key. `providers/agents.py` exposes an optional provider search tool and
agent builder behind the `crew` extra for interactive, agent-based research; the
`generate` command does not use it.

## Setup

```bash
cd crewai-tasting-populator
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
# optional, for running the CrewAI agents:
pip install -e ".[crew]"
```

## Configuration

The CLI loads a local `.env` file automatically. Copy the template and fill in
the Awin values; `.env` is gitignored and must never be committed.

```bash
cp .env.example .env
```

Secrets should live only in `.env` for local runs and in your CI/deploy
provider's secret store; commit `.env.example` with placeholders instead.

`generate` needs a product feed: set `AWIN_PRODUCT_FEEDS` (JSON array of
`{ "url", "market" }` entries) or the legacy `AWIN_PRODUCT_FEED_URL`. The
current Awin adapter expects JSON with a `products` list (or a top-level list);
CSV/XML datafeeds need a parser first.

| Variable | Required | Purpose |
| --- | --- | --- |
| `AWIN_PUBLISHER_ID` | Awin | Awin publisher id |
| `AWIN_ACCESS_TOKEN` | Awin | Awin API token |
| `AWIN_ADVERTISER_ID` | no | Optional fallback; advertiser/program ids are read per product from the feed |
| `AWIN_PRODUCT_FEEDS` | generate | JSON array of `{ "url", "market" }` feeds; supports multiple markets/advertisers |
| `AWIN_PRODUCT_FEED_URL` | generate | Legacy single feed used for all markets when `AWIN_PRODUCT_FEEDS` is unset |
| `AWIN_MARKETS` | no | Comma-separated markets searched together, default `es` (legacy `AWIN_MARKET` also accepted) |
| `AWIN_API_BASE` | no | Awin API base, default `https://api.awin.com` |
| `PROVIDER` | no | Provider id, default `awin` |
| `TASTING_LOCALES` | no | Comma-separated locales, default `en,es` |
| `MIN_MATCH_CONFIDENCE` | no | Review threshold, default `0.75` |
| `CATALOG_CONTACT` | no | Contact line, default `hello@tasting.party` |
| `PUBLISH` | no | Set `true` to deploy after building, default `false` |
| `CATALOG_SITE_URL` | publish | Public catalog base URL |
| `CLOUDFLARE_PAGES_PROJECT` | publish | Pages project name |
| `TASTING_APPROVED` | publish | `true` only for reviewed drafts |
| `OUTPUT_DIR` | no | Build output directory, default `output` |

## Usage

```bash
# list providers
tasting-populator providers

# generate a draft (writes <templateId>.json and .draft.json)
tasting-populator generate --request examples/theme-request.json --output-dir output/templates

# render the catalog locally
tasting-populator catalog --templates output/templates \
  --site-url https://tastings.example.com --output output/site

# build and deploy with Cloudflare Pages Direct Upload (wrangler)
tasting-populator publish --templates output/templates \
  --site-url https://tastings.example.com --output output/site \
  --project tasting-catalog --approved
```

Publishing without `--approved` fails unless `--staging` is passed; staging
builds are `noindex` and are never deployed. A failed build or deploy leaves the
previously published files untouched.

## Theme request format

```json
{
  "templateId": "olive-oil-jaen",
  "query": "aceite de oliva virgen extra Jaén",
  "markets": ["es", "fr"],
  "names": { "en": "Jaén extra virgin olive oils", "es": "Aceites de oliva virgen extra de Jaén" },
  "descriptions": { "en": "…", "es": "…" },
  "sourceUrls": {
    "en": { "Product name": ["https://example.com/review"] },
    "es": { "Product name": ["https://example.es/articulo"] }
  }
}
```

`markets` can list several countries at once; each is searched and results are
merged with duplicates (same barcode, or same name/brand) removed. A single
`market` string is still accepted. When both are absent, `AWIN_MARKETS` from the
environment is used.

## Deploy mechanism

The selected mechanism is **Cloudflare Pages Direct Upload** via
`npx wrangler pages deploy`. Direct Upload keeps the catalog independent of the
app repo. A Git-backed Pages project can replace it later without changing the
generated files. See `docs/PROVIDERS.md` for adding providers and
`docs/AFFILIATE.md` for terms and disclosure.

## Debugging

`.vscode/launch.json` at the repository root has ready-to-run configurations:

- **list providers** — no credentials needed.
- **generate tasting** — reads `examples/theme-request.json` and needs the Awin
  values in `.env`.
- **build sample catalog** — renders `examples/templates` into `output/site`.

In VS Code, open the repository root, select
`crewai-tasting-populator/.venv/bin/python` as the interpreter
(`Python: Select Interpreter`), then run a configuration from the Run and Debug
panel (`Ctrl+Shift+D`). Each configuration loads `crewai-tasting-populator/.env`
and sets `PYTHONPATH` to the package `src` directory.
