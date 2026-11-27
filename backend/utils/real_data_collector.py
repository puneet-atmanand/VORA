"""
Real-World Data Collection Module for VORA
==========================================
Uses multiple free/open public APIs to gather real market intelligence:

1. DuckDuckGo Search (no key)
2. Wikipedia API (no key)
3. World Bank Open Data API (no key)
4. NewsAPI.org (free tier - optional)
5. CountriesNow API (no key)
6. Tavily (paid, graceful fallback)
7. Hacker News Algolia Search (no key)

Key Architecture Guarantees:
- Deterministic Country Resolution: Uses `resolve_country` with ISO standards and aliases.
  Never silently defaults to India.
- Evidence Preservation: Retains unique evidence ID, original URLs, titles, excerpts,
  publishers, dates, and retrieval timestamps.
"""
import asyncio
import json
import logging
import httpx
import re
from typing import Any, Dict, List, Optional, Tuple
from datetime import datetime
from urllib.parse import quote, urlparse
import shortuuid

from utils.cache import cached
from utils.country_resolver import resolve_country, CountryResolutionResult

logger = logging.getLogger(__name__)


def _extract_publisher(url: Optional[str], default: str = "Web") -> str:
    """Extract domain name as publisher from URL."""
    if not url:
        return default
    try:
        parsed = urlparse(url)
        netloc = parsed.netloc or ""
        netloc = re.sub(r"^www\.", "", netloc)
        return netloc or default
    except Exception:
        return default


def _evidence_signature(ev: Dict[str, Any]) -> Tuple[str, str]:
    """Generate normalized content signature for evidence deduplication."""
    u = (ev.get("url") or "").strip().lower()
    ex = (ev.get("excerpt") or ev.get("snippet") or ev.get("title") or "").strip().lower()
    ex_norm = re.sub(r"\s+", " ", ex)
    return (u, ex_norm[:120])


def _normalize_collector_evidence(item: Dict[str, Any]) -> Dict[str, Any]:
    """
    Ensure evidence item metadata is preserved without fabricating geography.
    Task 3:
    - Preserve source-provided country when available.
    - If missing, conservatively check snippet/title via _detect_geography.
    - Do NOT default or fabricate the startup's target country for generic snippets.
    - Preserve unknown geography as None.
    """
    item_copy = dict(item)
    if not item_copy.get("target_country"):
        from utils.financial_validator import _detect_geography
        text_to_check = f"{item_copy.get('title', '')} {item_copy.get('snippet', '')} {item_copy.get('excerpt', '')}"
        detected = _detect_geography(text_to_check)
        if detected:
            item_copy["target_country"] = detected
        else:
            item_copy["target_country"] = None
    return item_copy


class CollectorResult(str):
    """
    A string subclass containing formatted_text, with .evidence and .sources attributes,
    and iterable as (text, evidence) so it supports both:
      text = await gather_...()  # treated as str
    AND
      text, evidence = await gather_...()  # unpacked as 2-tuple
    """
    def __new__(cls, text: str, evidence: Optional[List[Dict[str, Any]]] = None):
        obj = super().__new__(cls, text)
        obj._evidence = list(evidence or [])
        return obj

    @property
    def text(self) -> str:
        return str(self)

    @property
    def evidence(self) -> List[Dict[str, Any]]:
        return self._evidence

    @property
    def sources(self) -> List[str]:
        return [e["url"] for e in self._evidence if isinstance(e, dict) and e.get("url")]

    def __iter__(self):
        return iter((str(self), self._evidence))

    def __getitem__(self, item):
        return str(self)[item]


# ──────────────────────────────────────────────────────────────────────────────
# DuckDuckGo Search (via ddgs / duckduckgo-search — no API key required)
# ──────────────────────────────────────────────────────────────────────────────
def _ddg_search_sync(query: str, max_results: int = 5) -> List[Dict]:
    """Synchronous DuckDuckGo web search preserving full source metadata."""
    now_iso = datetime.utcnow().isoformat()
    try:
        from ddgs import DDGS
        results = []
        with DDGS() as ddgs:
            for r in ddgs.text(query, max_results=max_results):
                href = r.get("href", "")
                results.append({
                    "evidence_id": f"ev_ddg_{shortuuid.uuid()[:8]}",
                    "title": r.get("title", ""),
                    "url": href,
                    "snippet": r.get("body", ""),
                    "publisher": _extract_publisher(href, "DuckDuckGo"),
                    "publication_date": None,
                    "retrieval_timestamp": now_iso,
                    "source_type": "search_result",
                    "source": "DuckDuckGo",
                })
        return results
    except Exception as e:
        logger.warning(f"DuckDuckGo (ddgs) search failed: {e}")
        # Fallback: try duckduckgo_search if ddgs fails
        try:
            from duckduckgo_search import DDGS as DDGS2
            results = []
            with DDGS2() as ddgs2:
                for r in ddgs2.text(query, max_results=max_results):
                    href = r.get("href", "")
                    results.append({
                        "evidence_id": f"ev_ddg_{shortuuid.uuid()[:8]}",
                        "title": r.get("title", ""),
                        "url": href,
                        "snippet": r.get("body", ""),
                        "publisher": _extract_publisher(href, "DuckDuckGo"),
                        "publication_date": None,
                        "retrieval_timestamp": now_iso,
                        "source_type": "search_result",
                        "source": "DuckDuckGo",
                    })
            return results
        except Exception as e2:
            logger.warning(f"DDG fallback also failed: {e2}")
            return []


@cached(ttl=86400, is_user_specific=True)
async def duckduckgo_search(query: str, max_results: int = 5, user_id: str = "global") -> List[Dict]:
    """
    Async DuckDuckGo web search. Preserves URLs and evidence metadata.
    """
    loop = asyncio.get_event_loop()
    try:
        results = await loop.run_in_executor(None, _ddg_search_sync, query, max_results)
        logger.info(f"DuckDuckGo returned {len(results)} results for: {query[:50]}")
        return results
    except Exception as e:
        logger.warning(f"DuckDuckGo async wrapper failed: {e}")
        return []


# ──────────────────────────────────────────────────────────────────────────────
# Wikipedia API (no API key required)
# ──────────────────────────────────────────────────────────────────────────────
@cached(ttl=86400, is_user_specific=False)
async def wikipedia_search_with_metadata(query: str, sentences: int = 5) -> Tuple[str, Optional[Dict[str, Any]]]:
    """
    Fetch a Wikipedia article summary and retain page URL and evidence item.
    """
    now_iso = datetime.utcnow().isoformat()
    try:
        headers = {"User-Agent": "Mozilla/5.0 (compatible; VORA/1.0; +https://vora.app)"}
        async with httpx.AsyncClient(timeout=12.0, headers=headers) as client:
            search_url = "https://en.wikipedia.org/w/api.php"
            search_params = {
                "action": "query",
                "list": "search",
                "srsearch": query,
                "srlimit": 1,
                "format": "json",
            }
            sr = await client.get(search_url, params=search_params)
            search_data = sr.json()
            search_results = search_data.get("query", {}).get("search", [])
            
            if not search_results:
                return "", None
            
            title = search_results[0].get("title", "")
            summary_url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{quote(title)}"
            r = await client.get(summary_url)
            if r.status_code == 200:
                data = r.json()
                extract = data.get("extract", "")
                wiki_url = data.get("content_urls", {}).get("desktop", {}).get("page") or f"https://en.wikipedia.org/wiki/{quote(title.replace(' ', '_'))}"
                summary_text = ""
                if extract:
                    sents = extract.split(". ")[:sentences]
                    summary_text = ". ".join(sents) + ("." if not extract.endswith(".") else "")
                
                evidence = {
                    "evidence_id": f"ev_wiki_{shortuuid.uuid()[:8]}",
                    "url": wiki_url,
                    "title": f"Wikipedia: {title}",
                    "excerpt": summary_text or extract,
                    "publisher": "Wikipedia",
                    "publication_date": None,
                    "retrieval_timestamp": now_iso,
                    "source_type": "encyclopedia",
                    "source": "Wikipedia",
                }
                return summary_text, evidence
    except Exception as e:
        logger.warning(f"Wikipedia search failed for '{query}': {e}")
    return "", None


@cached(ttl=86400, is_user_specific=False)
async def wikipedia_search(query: str, sentences: int = 5) -> str:
    """Backward-compatible Wikipedia summary extractor returning string."""
    text, _ = await wikipedia_search_with_metadata(query, sentences)
    return text


@cached(ttl=86400, is_user_specific=False)
async def wikipedia_search_multi(queries: List[str]) -> Tuple[str, List[Dict[str, Any]]]:
    """Search multiple Wikipedia topics, returning combined text and evidence list."""
    tasks = [wikipedia_search_with_metadata(q) for q in queries]
    results = await asyncio.gather(*tasks, return_exceptions=True)
    combined = []
    evidence_list = []
    for q, r in zip(queries, results):
        if isinstance(r, tuple) and len(r) == 2:
            txt, ev = r
            if txt:
                combined.append(f"[{q}]: {txt}")
            if ev:
                evidence_list.append(ev)
    return "\n\n".join(combined), evidence_list


# ──────────────────────────────────────────────────────────────────────────────
# World Bank Open Data API (no API key required)
# ──────────────────────────────────────────────────────────────────────────────
WORLD_BANK_INDICATORS = {
    "gdp": "NY.GDP.MKTP.CD",
    "gdp_growth": "NY.GDP.MKTP.KD.ZG",
    "internet_users": "IT.NET.USER.ZS",
    "mobile_subscriptions": "IT.CEL.SETS.P2",
    "population": "SP.POP.TOTL",
    "urban_population": "SP.URB.TOTL.IN.ZS",
    "gni_per_capita": "NY.GNP.PCAP.CD",
    "ease_of_business": "IC.BUS.EASE.XQ",
    "fdi_inflows": "BX.KLT.DINV.CD.WD",
    "inflation": "FP.CPI.TOTL.ZG",
}


@cached(ttl=86400, is_user_specific=False)
async def get_world_bank_data(country: str, indicators: Optional[List[str]] = None) -> Dict:
    """
    Fetch country economic data from World Bank Open Data API.
    Deterministic Country Resolution:
    - Resolves country using `resolve_country`
    - Uses World Bank aggregate code "WLD" for Global
    - NEVER falls back to India when country is unknown or invalid.
    - Preserves evidence records with World Bank API URLs.
    """
    if indicators is None:
        indicators = ["gdp", "gdp_growth", "internet_users", "population", "gni_per_capita", "inflation"]

    res: CountryResolutionResult = resolve_country(country)
    if not res.is_valid or not res.wb_code:
        logger.warning(f"World Bank API: country resolution failed for '{country}': {res.error}")
        return {}

    country_code = res.wb_code
    now_iso = datetime.utcnow().isoformat()
    results = {}
    evidence_items = []

    async with httpx.AsyncClient(timeout=15.0, follow_redirects=True) as client:
        for ind_name in indicators:
            ind_code = WORLD_BANK_INDICATORS.get(ind_name)
            if not ind_code:
                continue
            url = f"https://api.worldbank.org/v2/country/{country_code}/indicator/{ind_code}"
            params = {"format": "json", "mrv": 3, "per_page": 3}
            try:
                r = await client.get(url, params=params)
                data = r.json()
                if isinstance(data, list) and len(data) > 1 and data[1]:
                    entries = [e for e in data[1] if e.get("value") is not None]
                    if entries:
                        latest = entries[0]
                        val = latest["value"]
                        year_str = str(latest.get("date", ""))
                        ind_title = latest.get("indicator", {}).get("value", ind_name)
                        results[ind_name] = {
                            "value": val,
                            "year": year_str,
                            "indicator": ind_title,
                        }
                        evidence_items.append({
                            "evidence_id": f"ev_wb_{ind_name}_{country_code}",
                            "url": url,
                            "title": f"World Bank: {ind_title} ({res.standard_name})",
                            "excerpt": f"{ind_title}: {val} (Year: {year_str})",
                            "publisher": "World Bank Open Data",
                            "publication_date": year_str,
                            "retrieval_timestamp": now_iso,
                            "source_type": "government_api",
                            "target_country": res.standard_name,
                            "source": "World Bank",
                        })
            except Exception as e:
                logger.warning(f"World Bank API failed for {ind_name} ({country_code}): {e}")

    logger.info(f"World Bank data for {country_code} ({res.standard_name}): {list(results.keys())}")
    if evidence_items:
        results["_evidence"] = evidence_items
    return results


# ──────────────────────────────────────────────────────────────────────────────
# Country Info (CountriesNow API)
# ──────────────────────────────────────────────────────────────────────────────
@cached(ttl=86400, is_user_specific=False)
async def get_country_info(country: str) -> Dict:
    """
    Fetch country profile data from CountriesNow API.
    Deterministic Country Resolution:
    - Handles Global requests explicitly without fabricating fake statistics.
    - Never falls back to India on unknown or invalid inputs.
    """
    res: CountryResolutionResult = resolve_country(country)
    if not res.is_valid:
        logger.warning(f"CountriesNow: Country resolution failed for '{country}': {res.error}")
        return {}

    if res.is_global:
        return {
            "name": "Global",
            "population": 0,
            "region": "Global",
            "subregion": "Worldwide",
            "currencies": ["USD"],
            "languages": [],
            "capital": "",
            "area_km2": 0,
            "timezone": "UTC",
            "iso2": "WLD",
        }

    # Query CountriesNow API with resolved standard name
    target_name = res.standard_name
    try:
        async with httpx.AsyncClient(timeout=12.0, follow_redirects=True) as client:
            r = await client.post(
                "https://countriesnow.space/api/v0.1/countries/info",
                json={"country": target_name},
                headers={"Content-Type": "application/json"}
            )
            if r.status_code == 200:
                data = r.json()
                if not data.get("error") and data.get("data"):
                    d = data["data"]
                    return {
                        "name": d.get("name", target_name),
                        "population": d.get("population", 0) or 0,
                        "region": d.get("subregion", ""),
                        "subregion": d.get("subregion", ""),
                        "currencies": [d.get("currency", "")] if d.get("currency") else [],
                        "languages": [],
                        "capital": d.get("capital", ""),
                        "area_km2": 0,
                        "timezone": "",
                        "iso2": d.get("iso2", res.alpha2 or ""),
                    }
    except Exception as e:
        logger.warning(f"CountriesNow API failed for '{target_name}': {e}")

    # Fallback: strictly return info from resolved country (never India fallback)
    return {
        "name": res.standard_name,
        "population": 0,
        "region": "",
        "subregion": "",
        "currencies": [],
        "languages": [],
        "capital": "",
        "area_km2": 0,
        "timezone": "",
        "iso2": res.alpha2 or res.wb_code or "",
    }


# ──────────────────────────────────────────────────────────────────────────────
# Tavily Search (paid – graceful fallback)
# ──────────────────────────────────────────────────────────────────────────────
def tavily_search_sync(query: str, max_results: int = 5, api_key: str = "") -> List[Dict]:
    """Synchronous Tavily search with evidence preservation."""
    if not api_key or api_key.startswith("your_"):
        return []
    now_iso = datetime.utcnow().isoformat()
    try:
        from tavily import TavilyClient
        client = TavilyClient(api_key=api_key)
        results = client.search(query=query, max_results=max_results, include_raw_content=False)
        items = []
        for r in results.get("results", []):
            url = r.get("url", "")
            items.append({
                "evidence_id": f"ev_tv_{shortuuid.uuid()[:8]}",
                "title": r.get("title", ""),
                "url": url,
                "snippet": r.get("content", ""),
                "publisher": _extract_publisher(url, "Tavily"),
                "publication_date": None,
                "retrieval_timestamp": now_iso,
                "source_type": "search_result",
                "source": "Tavily",
            })
        return items
    except Exception as e:
        logger.warning(f"Tavily search failed: {e}")
        return []


@cached(ttl=86400, is_user_specific=True)
async def tavily_search_async(query: str, max_results: int = 5, api_key: str = "", user_id: str = "global") -> List[Dict]:
    """Async wrapper for Tavily search."""
    loop = asyncio.get_event_loop()
    return await loop.run_in_executor(None, tavily_search_sync, query, max_results, api_key)


# ──────────────────────────────────────────────────────────────────────────────
# NewsAPI (free tier – optional key)
# ──────────────────────────────────────────────────────────────────────────────
@cached(ttl=86400, is_user_specific=True)
async def news_search(query: str, api_key: str = "", max_results: int = 5, user_id: str = "global") -> List[Dict]:
    """Search latest news via NewsAPI.org preserving source URLs and publishers."""
    if not api_key or api_key.startswith("your_"):
        return []
    now_iso = datetime.utcnow().isoformat()
    try:
        url = "https://newsapi.org/v2/everything"
        params = {
            "q": query,
            "pageSize": max_results,
            "sortBy": "relevancy",
            "language": "en",
            "apiKey": api_key,
        }
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url, params=params)
            data = r.json()
            articles = data.get("articles", [])
            items = []
            for a in articles:
                item_url = a.get("url", "")
                items.append({
                    "evidence_id": f"ev_news_{shortuuid.uuid()[:8]}",
                    "title": a.get("title", ""),
                    "url": item_url,
                    "snippet": a.get("description", "") or (a.get("content", "") or "")[:300],
                    "publisher": a.get("source", {}).get("name") or _extract_publisher(item_url, "NewsAPI"),
                    "publication_date": a.get("publishedAt"),
                    "retrieval_timestamp": now_iso,
                    "source_type": "news",
                    "source": a.get("source", {}).get("name", "NewsAPI"),
                })
            return items
    except Exception as e:
        logger.warning(f"NewsAPI search failed: {e}")
    return []


# ──────────────────────────────────────────────────────────────────────────────
# Hacker News / industry startup funding data (no key)
# ──────────────────────────────────────────────────────────────────────────────
@cached(ttl=86400, is_user_specific=True)
async def get_hn_startup_news(query: str, max_results: int = 5, user_id: str = "global") -> List[Dict]:
    """Search Hacker News Algolia API for startup/funding news with evidence retention."""
    results = []
    now_iso = datetime.utcnow().isoformat()
    try:
        url = "https://hn.algolia.com/api/v1/search"
        params = {"query": query, "tags": "story", "hitsPerPage": max_results}
        async with httpx.AsyncClient(timeout=10.0) as client:
            r = await client.get(url, params=params)
            data = r.json()
            for hit in data.get("hits", []):
                title = hit.get("title", "")
                if title:
                    item_url = hit.get("url") or f"https://news.ycombinator.com/item?id={hit.get('objectID')}"
                    results.append({
                        "evidence_id": f"ev_hn_{hit.get('objectID', shortuuid.uuid()[:8])}",
                        "title": title,
                        "url": item_url,
                        "snippet": f"Points: {hit.get('points', 0)} | Comments: {hit.get('num_comments', 0)}",
                        "publisher": "Hacker News",
                        "publication_date": hit.get("created_at"),
                        "retrieval_timestamp": now_iso,
                        "source_type": "community",
                        "source": "Hacker News",
                        "points": hit.get("points", 0),
                    })
    except Exception as e:
        logger.warning(f"HN search failed: {e}")
    return results


# ──────────────────────────────────────────────────────────────────────────────
# Combined Market Research Aggregator
# ──────────────────────────────────────────────────────────────────────────────
async def gather_market_intelligence(
    startup_name: str,
    industry: str,
    target_country: str,
    idea: str,
    tavily_key: str = "",
    news_api_key: str = "",
    user_id: str = "global",
) -> Dict[str, Any]:
    """
    Aggregate real-world market data from multiple free sources.
    Guarantees:
    - Resolves target country deterministically.
    - Preserves all source evidence items and URLs.
    - Never fabricates statistics or falls back to India.
    """
    country_res = resolve_country(target_country)
    if not country_res.is_valid:
        raise ValueError(f"Cannot gather market intelligence for invalid country '{target_country}': {country_res.error}")
    effective_country = country_res.standard_name

    logger.info(f"Gathering market intelligence for: {startup_name} / {industry} / {effective_country}")

    # Build targeted queries
    queries = {
        "market_size": f"{industry} market size TAM revenue 2024 2025 {effective_country}",
        "growth_rate": f"{industry} industry growth rate CAGR forecast 2024 2025",
        "competitors": f"top startups companies {industry} {effective_country} 2024",
        "trends": f"{industry} technology trends emerging 2024 2025",
        "funding": f"{industry} startup funding investment venture capital 2024",
        "regulations": f"{industry} regulations compliance requirements {effective_country}",
        "startup_specific": f"{startup_name} {idea[:50]} similar startups",
        "news": f"{industry} {effective_country} startup news 2024",
    }

    # Run all searches concurrently
    task_list = []
    keys = []
    for k, q in queries.items():
        keys.append(k)
        task_list.append(duckduckgo_search(q, max_results=4, user_id=user_id))

    # Wikipedia queries
    wiki_queries = [
        industry,
        f"{industry} in {effective_country}",
        f"{industry} market",
    ]

    # Concurrent tasks
    wb_task = get_world_bank_data(target_country)
    country_info_task = get_country_info(target_country)
    wiki_task = wikipedia_search_multi(wiki_queries)
    hn_task = get_hn_startup_news(f"{industry} startup funding", user_id=user_id)

    # Gather everything
    search_results_list = await asyncio.gather(*task_list, return_exceptions=True)
    wb_data, country_info, wiki_result, hn_results = await asyncio.gather(
        wb_task, country_info_task, wiki_task, hn_task, return_exceptions=True
    )

    # Process Wikipedia result
    wiki_text = ""
    wiki_evidence = []
    if isinstance(wiki_result, tuple):
        wiki_text, wiki_evidence = wiki_result
    elif isinstance(wiki_result, str):
        wiki_text = wiki_result

    # Process search results
    all_search_results = {}
    for k, rlist in zip(keys, search_results_list):
        if isinstance(rlist, list):
            all_search_results[k] = rlist
        else:
            all_search_results[k] = []

    # Tavily enhancement (if key available)
    tavily_results = []
    if tavily_key and not tavily_key.startswith("your_"):
        main_query = f"{industry} market size growth {effective_country} 2024 2025"
        tavily_results = await tavily_search_async(main_query, max_results=6, api_key=tavily_key, user_id=user_id)

    # Aggregate Evidence Items
    all_evidence: List[Dict[str, Any]] = []
    seen_signatures = set()
    seen_ids = set()

    def _add_evidence_item(item: Dict[str, Any]):
        if not isinstance(item, dict):
            return
        eid = item.get("evidence_id")
        sig = _evidence_signature(item)
        if eid and eid in seen_ids:
            return
        if sig != ("", "") and sig in seen_signatures:
            return
        if eid:
            seen_ids.add(eid)
        if sig != ("", ""):
            seen_signatures.add(sig)
        item_copy = _normalize_collector_evidence(item)
        all_evidence.append(item_copy)

    for rlist in all_search_results.values():
        for r in rlist:
            _add_evidence_item(r)

    for r in tavily_results:
        _add_evidence_item(r)

    for ev in wiki_evidence:
        _add_evidence_item(ev)

    if isinstance(hn_results, list):
        for h in hn_results:
            _add_evidence_item(h)

    wb_evidence = []
    if isinstance(wb_data, dict) and "_evidence" in wb_data:
        wb_evidence = wb_data.pop("_evidence")
        for ev in wb_evidence:
            _add_evidence_item(ev)

    # Format for LLM consumption with source URLs preserved
    formatted_sections = []

    for category, results in all_search_results.items():
        if results:
            formatted_sections.append(f"\n=== {category.upper().replace('_', ' ')} ===")
            for r in results:
                if r.get("snippet"):
                    url_part = f" [URL: {r.get('url')}]" if r.get("url") else ""
                    formatted_sections.append(
                        f"• [{r.get('source','Web')}]{url_part} {r.get('title','')}:\n  {r.get('snippet','')[:300]}"
                    )

    if tavily_results:
        formatted_sections.append("\n=== PREMIUM SEARCH RESULTS ===")
        for r in tavily_results:
            url_part = f" [URL: {r.get('url')}]" if r.get("url") else ""
            formatted_sections.append(
                f"• [{r.get('source','Tavily')}]{url_part} {r.get('title','')}:\n  {r.get('snippet','')[:400]}"
            )

    if wiki_text:
        formatted_sections.append(f"\n=== WIKIPEDIA CONTEXT ===\n{wiki_text[:1500]}")

    if isinstance(hn_results, list) and hn_results:
        formatted_sections.append("\n=== HACKER NEWS STARTUP ACTIVITY ===")
        for h in hn_results[:3]:
            url_part = f" ({h.get('url')})" if h.get("url") else ""
            formatted_sections.append(f"• {h.get('title','')}{url_part} (Points: {h.get('points',0)})")

    if isinstance(wb_data, dict) and wb_data:
        economic_summary = "\n=== ECONOMIC INDICATORS (World Bank) ===\n"
        for ind, val in wb_data.items():
            if isinstance(val, dict):
                economic_summary += f"• {val.get('indicator', ind)}: {_format_wb_value(val.get('value'), ind)} ({val.get('year','')})\n"
        formatted_sections.append(economic_summary)

    if isinstance(country_info, dict) and country_info:
        country_summary = f"\n=== COUNTRY PROFILE: {country_info.get('name', effective_country).upper()} ===\n"
        country_summary += f"• Population: {country_info.get('population', 0):,}\n"
        country_summary += f"• Region: {country_info.get('region', '')} / {country_info.get('subregion', '')}\n"
        country_summary += f"• Currency: {', '.join(country_info.get('currencies', []))}\n"
        country_summary += f"• Capital: {country_info.get('capital', '')}\n"
        formatted_sections.append(country_summary)

    combined_text = "\n".join(formatted_sections)
    source_urls = [e["url"] for e in all_evidence if e.get("url")]

    return {
        "raw_text": combined_text,
        "search_results": all_search_results,
        "tavily_results": tavily_results,
        "world_bank": wb_data if isinstance(wb_data, dict) else {},
        "country_info": country_info if isinstance(country_info, dict) else {},
        "wikipedia": wiki_text,
        "hn_results": hn_results if isinstance(hn_results, list) else [],
        "queries_used": queries,
        "sources_count": len(all_evidence),
        "data_timestamp": datetime.utcnow().isoformat(),
        "resolved_country": effective_country,
        "country_resolution": {
            "is_valid": country_res.is_valid,
            "standard_name": country_res.standard_name,
            "wb_code": country_res.wb_code,
            "is_global": country_res.is_global,
            "error": country_res.error,
        },
        "evidence": all_evidence,
        "sources": source_urls,
    }


def _format_wb_value(value, indicator: str) -> str:
    """Format World Bank numeric values for display."""
    if value is None:
        return "N/A"
    try:
        value = float(value)
    except (TypeError, ValueError):
        return str(value)
    if indicator in ("internet_users", "mobile_subscriptions", "urban_population", "gdp_growth", "inflation"):
        return f"{value:.1f}%"
    if indicator == "population":
        if value > 1e9:
            return f"{value/1e9:.2f}B"
        if value > 1e6:
            return f"{value/1e6:.1f}M"
    if indicator in ("gdp", "fdi_inflows", "gni_per_capita"):
        if value > 1e12:
            return f"${value/1e12:.2f}T"
        if value > 1e9:
            return f"${value/1e9:.1f}B"
        if value > 1e6:
            return f"${value/1e6:.1f}M"
        return f"${value:,.0f}"
    return f"{value:,.2f}"


# ──────────────────────────────────────────────────────────────────────────────
# Competitor Research
# ──────────────────────────────────────────────────────────────────────────────
async def gather_competitor_intelligence(
    startup_name: str,
    industry: str,
    target_country: str,
    idea: str,
    tavily_key: str = "",
    user_id: str = "global",
) -> CollectorResult:
    """Gather competitor-specific intelligence preserving URLs and structured evidence."""
    country_res = resolve_country(target_country)
    if not country_res.is_valid:
        raise ValueError(f"Cannot gather competitor intelligence for invalid country '{target_country}': {country_res.error}")
    effective_country = country_res.standard_name

    competitor_queries = [
        f"top {industry} startups competitors {effective_country} 2024",
        f"{industry} companies market leaders revenue 2024",
        f"{industry} venture backed startups funding 2024",
        f"alternatives to {startup_name} {industry}",
        f"{industry} SaaS platform competitors pricing",
    ]

    tasks = [duckduckgo_search(q, max_results=4, user_id=user_id) for q in competitor_queries]
    hn_task = get_hn_startup_news(f"{industry} company funding raise", user_id=user_id)

    all_results, hn_data = await asyncio.gather(
        asyncio.gather(*tasks, return_exceptions=True),
        hn_task,
        return_exceptions=True
    )

    tavily_results = []
    if tavily_key and not tavily_key.startswith("your_"):
        tavily_results = await tavily_search_async(
            f"top competitors {industry} startups {effective_country}", max_results=6, api_key=tavily_key, user_id=user_id
        )

    all_evidence: List[Dict[str, Any]] = []
    seen_signatures = set()
    seen_ids = set()

    def _add_ev(item: Dict[str, Any]):
        if not isinstance(item, dict):
            return
        eid = item.get("evidence_id")
        sig = _evidence_signature(item)
        if eid and eid in seen_ids:
            return
        if sig != ("", "") and sig in seen_signatures:
            return
        if eid:
            seen_ids.add(eid)
        if sig != ("", ""):
            seen_signatures.add(sig)
        item_copy = _normalize_collector_evidence(item)
        all_evidence.append(item_copy)

    sections = []
    if isinstance(all_results, (list, tuple)):
        for q, results in zip(competitor_queries, all_results):
            if isinstance(results, list) and results:
                sections.append(f"\n=== {q.upper()} ===")
                for r in results:
                    _add_ev(r)
                    if r.get("snippet"):
                        url_str = f" [URL: {r.get('url')}]" if r.get('url') else ""
                        sections.append(f"• {r.get('title','')}{url_str}:\n  {r.get('snippet','')[:350]}")

    if tavily_results:
        sections.append("\n=== PREMIUM COMPETITOR DATA ===")
        for r in tavily_results:
            _add_ev(r)
            url_str = f" [URL: {r.get('url')}]" if r.get('url') else ""
            sections.append(f"• {r.get('title','')}{url_str}:\n  {r.get('snippet','')[:400]}")

    if isinstance(hn_data, list) and hn_data:
        sections.append("\n=== HACKER NEWS COMPETITOR ACTIVITY ===")
        for h in hn_data[:4]:
            _add_ev(h)
            url_str = f" ({h.get('url')})" if h.get('url') else ""
            sections.append(f"• {h.get('title','')}{url_str}")

    combined_text = "\n".join(sections)
    return CollectorResult(combined_text, all_evidence)


# ──────────────────────────────────────────────────────────────────────────────
# Funding & Investment Data
# ──────────────────────────────────────────────────────────────────────────────
async def gather_funding_intelligence(
    industry: str,
    target_country: str,
    tavily_key: str = "",
    user_id: str = "global",
) -> CollectorResult:
    """Gather VC/funding landscape data with preserved URLs and evidence."""
    country_res = resolve_country(target_country)
    if not country_res.is_valid:
        raise ValueError(f"Cannot gather funding intelligence for invalid country '{target_country}': {country_res.error}")
    effective_country = country_res.standard_name

    funding_queries = [
        f"{industry} venture capital investment 2024 funding rounds",
        f"{industry} startup funding raised billion 2024",
        f"VC investment {industry} sector {effective_country} 2024",
        f"{industry} IPO acquisition exit 2024",
        f"angel investors {industry} seed funding 2024",
    ]

    tasks = [duckduckgo_search(q, max_results=3, user_id=user_id) for q in funding_queries]
    hn_funding = get_hn_startup_news(f"{industry} funding raised million billion", user_id=user_id)

    all_results, hn_data = await asyncio.gather(
        asyncio.gather(*tasks, return_exceptions=True),
        hn_funding,
        return_exceptions=True
    )

    tavily_results = []
    if tavily_key and not tavily_key.startswith("your_"):
        tavily_results = await tavily_search_async(
            f"{industry} startup funding investment trends 2024", max_results=5, api_key=tavily_key, user_id=user_id
        )

    all_evidence: List[Dict[str, Any]] = []
    seen_signatures = set()
    seen_ids = set()

    def _add_ev(item: Dict[str, Any]):
        if not isinstance(item, dict):
            return
        eid = item.get("evidence_id")
        sig = _evidence_signature(item)
        if eid and eid in seen_ids:
            return
        if sig != ("", "") and sig in seen_signatures:
            return
        if eid:
            seen_ids.add(eid)
        if sig != ("", ""):
            seen_signatures.add(sig)
        item_copy = _normalize_collector_evidence(item)
        all_evidence.append(item_copy)

    sections = ["=== FUNDING & INVESTMENT LANDSCAPE ==="]
    if isinstance(all_results, (list, tuple)):
        for q, results in zip(funding_queries, all_results):
            if isinstance(results, list) and results:
                for r in results:
                    _add_ev(r)
                    if r.get("snippet"):
                        url_str = f" [URL: {r.get('url')}]" if r.get('url') else ""
                        sections.append(f"• {r.get('title','')}{url_str}:\n  {r.get('snippet','')[:300]}")

    if tavily_results:
        for r in tavily_results:
            _add_ev(r)
            url_str = f" [URL: {r.get('url')}]" if r.get('url') else ""
            sections.append(f"• [Tavily] {r.get('title','')}{url_str}:\n  {r.get('snippet','')[:350]}")

    if isinstance(hn_data, list) and hn_data:
        sections.append("\nHacker News Funding Activity:")
        for h in hn_data[:5]:
            _add_ev(h)
            url_str = f" ({h.get('url')})" if h.get('url') else ""
            sections.append(f"  • {h.get('title','')}{url_str} (Points: {h.get('points',0)})")

    combined_text = "\n".join(sections)
    return CollectorResult(combined_text, all_evidence)


# ──────────────────────────────────────────────────────────────────────────────
# Regulatory & Legal Research
# ──────────────────────────────────────────────────────────────────────────────
async def gather_regulatory_data(
    industry: str,
    target_country: str,
    tavily_key: str = "",
    user_id: str = "global",
) -> CollectorResult:
    """Gather regulatory and compliance data with preserved URLs and evidence."""
    country_res = resolve_country(target_country)
    if not country_res.is_valid:
        raise ValueError(f"Cannot gather regulatory data for invalid country '{target_country}': {country_res.error}")
    effective_country = country_res.standard_name

    reg_queries = [
        f"{industry} regulations compliance requirements {effective_country} 2024",
        f"{industry} government policy {effective_country}",
        f"{industry} legal framework startup requirements {effective_country}",
        f"data privacy regulations {effective_country} {industry}",
    ]

    tasks = [duckduckgo_search(q, max_results=3, user_id=user_id) for q in reg_queries]
    wiki_task = wikipedia_search_with_metadata(f"Regulation of {industry}", sentences=4)

    all_results, wiki_res = await asyncio.gather(
        asyncio.gather(*tasks, return_exceptions=True),
        wiki_task,
        return_exceptions=True
    )

    tavily_results = []
    if tavily_key and not tavily_key.startswith("your_"):
        tavily_results = await tavily_search_async(
            f"{industry} regulations compliance {effective_country}", max_results=4, api_key=tavily_key, user_id=user_id
        )

    all_evidence: List[Dict[str, Any]] = []
    seen_signatures = set()
    seen_ids = set()

    def _add_ev(item: Dict[str, Any]):
        if not isinstance(item, dict):
            return
        eid = item.get("evidence_id")
        sig = _evidence_signature(item)
        if eid and eid in seen_ids:
            return
        if sig != ("", "") and sig in seen_signatures:
            return
        if eid:
            seen_ids.add(eid)
        if sig != ("", ""):
            seen_signatures.add(sig)
        item_copy = _normalize_collector_evidence(item)
        all_evidence.append(item_copy)

    sections = ["=== REGULATORY & LEGAL LANDSCAPE ==="]
    if isinstance(wiki_res, tuple) and len(wiki_res) == 2:
        wiki_text, wiki_ev = wiki_res
        if wiki_text:
            sections.append(f"Background: {wiki_text}")
        if wiki_ev:
            _add_ev(wiki_ev)
    elif isinstance(wiki_res, str) and wiki_res:
        sections.append(f"Background: {wiki_res}")

    if isinstance(all_results, (list, tuple)):
        for q, results in zip(reg_queries, all_results):
            if isinstance(results, list) and results:
                for r in results:
                    if isinstance(r, dict):
                        _add_ev(r)
                        if r.get("snippet"):
                            url_str = f" [URL: {r.get('url')}]" if r.get('url') else ""
                            sections.append(f"• {r.get('title','')}{url_str}:\n  {r.get('snippet','')[:300]}")

    if tavily_results:
        for r in tavily_results:
            _add_ev(r)
            url_str = f" [URL: {r.get('url')}]" if r.get('url') else ""
            sections.append(f"• [Tavily] {r.get('title','')}{url_str}:\n  {r.get('snippet','')[:350]}")

    combined_text = "\n".join(sections)
    return CollectorResult(combined_text, all_evidence)
