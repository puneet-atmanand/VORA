"""
Knowledge base ingestion — stores market intelligence documents as JSON.
No C++ dependencies needed.
"""
import json
import logging
import os
from pathlib import Path

logger = logging.getLogger(__name__)

STORE_PATH = Path(os.getenv("CHROMA_PERSIST_PATH", "./faiss_db")) / "knowledge_docs.json"

KNOWLEDGE_DOCUMENTS = [
    {
        "id": "saas_market",
        "text": "The global SaaS market size was valued at $273.55 billion in 2023 and is expected to grow at a CAGR of 13.7% from 2024 to 2030. North America dominates with 50% market share. Key drivers: digital transformation, remote work adoption, AI integration.",
    },
    {
        "id": "india_startup",
        "text": "India's startup ecosystem ranks 3rd globally with 100+ unicorns. Bengaluru, Mumbai, Delhi-NCR are top hubs. FinTech, EdTech, HealthTech are top sectors. DPIIT registered 100,000+ startups. Government Startup India initiative provides tax benefits.",
    },
    {
        "id": "edtech_market",
        "text": "Global EdTech market size: $142.37 billion in 2023, projected CAGR of 13.4% to 2030. Key trends: AI tutoring, microlearning, upskilling platforms. India EdTech market valued at $7.5 billion in 2023. BYJU's, Unacademy, Vedantu are major players.",
    },
    {
        "id": "fintech_market",
        "text": "Global FinTech market valued at $340 billion in 2024, CAGR 16.5%. India UPI transactions hit 13.8 billion/month. Buy Now Pay Later growing 25% YoY. Embedded finance and open banking are major trends. Regulatory sandbox supports innovation.",
    },
    {
        "id": "healthtech_market",
        "text": "Digital health market: $330 billion by 2025, CAGR 18%. Telemedicine grew 38x during COVID. AI diagnostics, wearables, and mental health apps dominate. India digital health mission creating infrastructure for 1.4 billion patients.",
    },
    {
        "id": "ecommerce_market",
        "text": "Global e-commerce market: $6.3 trillion in 2024. India e-commerce reaching $200 billion by 2026. Quick commerce growing 40% YoY. D2C brands growing rapidly. Social commerce emerging with Instagram/YouTube shopping integrations.",
    },
    {
        "id": "ai_market",
        "text": "Generative AI market projected at $1.3 trillion by 2032. Enterprise AI adoption: 77% of companies using or exploring AI. LLM API costs dropping 10x per year. AI-first SaaS commanding 40-60% premium valuations. China and US leading in AI patent filings.",
    },
    {
        "id": "cleantech_market",
        "text": "CleanTech market: $2.5 trillion by 2030. India solar capacity target: 500 GW by 2030. EV market CAGR 45% in India. Carbon credit market growing. Government PLI schemes support manufacturing. ESG investing driving corporate CleanTech adoption.",
    },
    {
        "id": "startup_funding",
        "text": "Global VC funding: $285 billion in 2023 (down 38% from peak). Seed stage: $500K-$2M typical. Series A: $5-20M for traction. Indian startups raised $9.6 billion in 2023. AI/ML, DeepTech command premium valuations. B2B SaaS 8-12x ARR multiples.",
    },
    {
        "id": "revenue_models",
        "text": "Top SaaS revenue models: Subscription (85% of SaaS), Usage-based (30% growth), Freemium (average 2-5% conversion). Marketplace: 5-20% take rate. Enterprise annual contracts average $50K-$500K. Product-led growth reduces CAC by 40%.",
    },
    {
        "id": "competitive_landscape",
        "text": "Competitive moats: Network effects (strongest), Switching costs, Data flywheel, Brand, Cost advantages. Average startup faces 5-10 direct competitors. First-mover advantage lasts 12-24 months in software. Winner-takes-most in marketplace models.",
    },
    {
        "id": "risk_factors",
        "text": "Top startup failure reasons: No market need (42%), Ran out of cash (29%), Wrong team (23%), Competition (19%), Pricing issues (18%). Regulatory risk highest in FinTech, HealthTech. Data privacy (GDPR, PDPB India) affects 80% of startups.",
    },
]


def seed_knowledge_base():
    """Seed the knowledge base with industry documents."""
    try:
        if STORE_PATH.exists():
            logger.info("Knowledge base already seeded.")
            return

        STORE_PATH.parent.mkdir(parents=True, exist_ok=True)

        with open(STORE_PATH, "w", encoding="utf-8") as f:
            json.dump(KNOWLEDGE_DOCUMENTS, f, ensure_ascii=False, indent=2)

        logger.info(f"✅ Seeded {len(KNOWLEDGE_DOCUMENTS)} documents to knowledge base at {STORE_PATH}")
    except Exception as e:
        logger.warning(f"Knowledge base seeding failed (non-critical): {e}")


if __name__ == "__main__":
    seed_knowledge_base()
    print(f"Seeded {len(KNOWLEDGE_DOCUMENTS)} knowledge documents.")
