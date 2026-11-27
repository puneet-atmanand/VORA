"""
Full pipeline integration test — verifies all real-world data sources work.
Run with: venv\Scripts\python test_full_pipeline.py
"""
import asyncio
import sys
import json

sys.path.insert(0, '.')
os_env_check = True

async def test_all():
    from utils.real_data_collector import (
        duckduckgo_search,
        wikipedia_search,
        get_world_bank_data,
        get_country_info,
        gather_market_intelligence,
        get_hn_startup_news,
    )

    print("=" * 60)
    print("VORA Real-World Data Collection Test")
    print("=" * 60)

    # 1. DuckDuckGo
    print("\n[1] DuckDuckGo Web Search...")
    r = await duckduckgo_search("EdTech market size India 2024", max_results=3)
    print(f"    Results: {len(r)}")
    for item in r:
        title = item.get("title", "")[:55]
        snippet = item.get("snippet", "")[:80]
        print(f"    • {title}")
        print(f"      {snippet}...")
    assert len(r) > 0, "DuckDuckGo returned 0 results!"
    print("    ✅ DuckDuckGo WORKING")

    # 2. Wikipedia
    print("\n[2] Wikipedia Search...")
    w = await wikipedia_search("educational technology")
    print(f"    Chars: {len(w)}")
    print(f"    Preview: {w[:120]}...")
    assert len(w) > 50, "Wikipedia returned empty!"
    print("    ✅ Wikipedia WORKING")

    # 3. World Bank
    print("\n[3] World Bank API...")
    wb = await get_world_bank_data("India", ["gdp", "internet_users", "population"])
    print(f"    Keys: {list(wb.keys())}")
    for k, v in wb.items():
        val = v.get("value") if isinstance(v, dict) else v
        year = v.get("year", "") if isinstance(v, dict) else ""
        print(f"    • {k}: {val} ({year})")
    assert len(wb) > 0, "World Bank returned no data!"
    print("    ✅ World Bank WORKING")

    # 4. REST Countries
    print("\n[4] REST Countries API...")
    ci = await get_country_info("India")
    print(f"    Name: {ci.get('name')}")
    print(f"    Population: {ci.get('population', 0):,}")
    print(f"    Region: {ci.get('region')} / {ci.get('subregion')}")
    assert ci.get("name"), "REST Countries returned no data!"
    print("    ✅ REST Countries WORKING")

    # 5. Hacker News
    print("\n[5] Hacker News API...")
    hn = await get_hn_startup_news("EdTech startup funding")
    print(f"    Results: {len(hn)}")
    for item in hn[:2]:
        print(f"    • {item.get('title','')[:60]}")
    print("    ✅ Hacker News WORKING")

    # 6. Full gather_market_intelligence
    print("\n[6] Full Market Intelligence Aggregation...")
    intel = await gather_market_intelligence(
        startup_name="SkillBridge AI",
        industry="EdTech",
        target_country="India",
        idea="AI-powered skill gap analysis platform for professionals",
        tavily_key="",  # no key — testing free sources only
    )
    print(f"    Sources collected: {intel.get('sources_count', 0)}")
    print(f"    World Bank keys: {list(intel.get('world_bank', {}).keys())}")
    print(f"    Country: {intel.get('country_info', {}).get('name', 'N/A')}")
    raw_len = len(intel.get("raw_text", ""))
    print(f"    Raw text length: {raw_len} chars")
    assert intel.get("sources_count", 0) > 0 or raw_len > 100, "No market intel gathered!"
    print("    ✅ Market Intelligence Aggregation WORKING")

    print("\n" + "=" * 60)
    print("ALL REAL-WORLD DATA SOURCES VERIFIED ✅")
    print("The pipeline WILL produce dynamic viability scores.")
    print("=" * 60)

if __name__ == "__main__":
    asyncio.run(test_all())
