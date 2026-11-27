"""
LangGraph multi-agent orchestration graph for VORA startup validation.

9-Agent Pipeline (all use REAL WORLD DATA):
  orchestrator
    → Phase 1 (parallel): market_agent, competitor_agent
    → Phase 2 (parallel): swot_agent, persona_agent, revenue_agent
    → Phase 3 (parallel): risk_agent, refinement_agent, funding_agent  ← NEW
    → scoring_agent  (Agent 9)
    → END
"""
import asyncio
import logging
import re
from langgraph.graph import StateGraph, END

from models.state import AgentState
from agents.agents import (
    market_agent,
    competitor_agent,
    swot_agent,
    persona_agent,
    revenue_agent,
    risk_agent,
    refinement_agent,
    funding_agent,   # NEW – Agent 8
    scoring_agent,
    pitch_deck_agent
)
from utils.streaming import stream_agent_event

logger = logging.getLogger(__name__)

async def staggered_gather(*coros, delay: float = 1.0):
    """Run coroutines concurrently but start them with a staggered offset to prevent rate limit bursts."""
    async def _stagger(c, d):
        if d > 0:
            await asyncio.sleep(d)
        return await c
    
    tasks = [_stagger(c, i * delay) for i, c in enumerate(coros)]
    return await asyncio.gather(*tasks, return_exceptions=True)


from utils.country_resolver import resolve_country

def _merge_state_result(new_state: dict, result: dict, initial_state: dict):
    """Merge agent output dictionary into new_state preserving list fields without duplication."""
    for k, v in result.items():
        if k in ("completed_agents", "errors", "messages") and isinstance(v, list):
            existing = new_state.get(k, []) or []
            new_state[k] = existing + v
        elif k == "sources" and isinstance(v, list):
            existing = new_state.get(k, []) or []
            seen = set(existing)
            merged = list(existing)
            for item in v:
                if item and item not in seen:
                    seen.add(item)
                    merged.append(item)
            new_state[k] = merged
        elif k == "evidence" and isinstance(v, list):
            existing = new_state.get(k, []) or []
            seen_ids = set()
            seen_signatures = set()
            merged = []

            def _evidence_signature(ev: dict) -> tuple:
                u = (ev.get("url") or "").strip()
                ex = (ev.get("excerpt") or ev.get("snippet") or ev.get("title") or "").strip().lower()
                ex_norm = re.sub(r"\s+", " ", ex)
                return (u, ex_norm[:120])

            for e in existing:
                if isinstance(e, dict):
                    eid = e.get("evidence_id")
                    if eid:
                        seen_ids.add(eid)
                    sig = _evidence_signature(e)
                    if sig != ("", ""):
                        seen_signatures.add(sig)
                    merged.append(e)

            for item in v:
                if isinstance(item, dict):
                    eid = item.get("evidence_id")
                    sig = _evidence_signature(item)
                    # Deduplicate: if evidence_id already seen, skip duplicate
                    if eid and eid in seen_ids:
                        continue
                    # If content signature is non-empty and already seen, skip identical content
                    if sig != ("", "") and sig in seen_signatures:
                        continue
                    if eid:
                        seen_ids.add(eid)
                    if sig != ("", ""):
                        seen_signatures.add(sig)
                    merged.append(item)
            new_state[k] = merged
        elif k == "claims" and isinstance(v, list):
            existing = new_state.get(k, []) or []
            seen_cids = {c.get("claim_id") for c in existing if isinstance(c, dict) and c.get("claim_id")}
            merged = list(existing)
            for item in v:
                if isinstance(item, dict):
                    cid = item.get("claim_id")
                    if cid and cid in seen_cids:
                        continue
                    if cid:
                        seen_cids.add(cid)
                    merged.append(item)
            new_state[k] = merged
        else:
            if v is not None and v != initial_state.get(k):
                new_state[k] = v


async def orchestrator_node(state: AgentState) -> AgentState:
    """Orchestrator: validates inputs and initialises the pipeline state."""
    project_id = state["project_id"]
    country_res = resolve_country(state.get("target_country"))
    if not country_res.is_valid:
        error_msg = f"Cannot orchestrate pipeline with invalid country '{state.get('target_country')}': {country_res.error}"
        logger.error(error_msg)
        await stream_agent_event(project_id, "Orchestrator", "failed", f"❌ {error_msg}")
        return {
            **state,
            "target_country": "Unknown",
            "messages": [f"Validation aborted: {error_msg}"],
            "completed_agents": [],
            "errors": [error_msg],
            "funding_data": None,
            "sources": [],
            "evidence": [],
            "claims": [],
            "financial_validation": None,
        }

    resolved_country = country_res.standard_name
    await stream_agent_event(
        project_id, "Orchestrator", "running",
        f"🚀 Launching 9-agent validation for '{state['startup_name']}' in {resolved_country}..."
    )
    return {
        **state,
        "target_country": resolved_country,
        "messages": [f"Validation started for {state['startup_name']}"],
        "completed_agents": [],
        "errors": [],
        "funding_data": None,
        "sources": state.get("sources") or [],
        "evidence": state.get("evidence") or [],
        "claims": state.get("claims") or [],
        "financial_validation": None,
    }


async def parallel_phase1(state: AgentState) -> AgentState:
    """Phase 1 (parallel): Agent 1 – Market Intelligence + Agent 2 – Competitor Intelligence."""
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Orchestrator", "running",
                             "🔄 Phase 1: Fetching real market & competitor data...")

    results = await staggered_gather(
        market_agent(state),
        competitor_agent(state),
        delay=1.5
    )

    new_state = dict(state)
    for result in results:
        if isinstance(result, Exception):
            new_state.setdefault("errors", []).append(str(result))
            logger.error(f"Phase 1 agent exception: {result}")
        elif isinstance(result, dict):
            _merge_state_result(new_state, result, state)
    return new_state


async def parallel_phase2(state: AgentState) -> AgentState:
    """Phase 2 (parallel): Agent 3 – SWOT + Agent 4 – Personas + Agent 5 – Revenue."""
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Orchestrator", "running",
                             "🔄 Phase 2: SWOT, Customer Personas & Revenue Models...")

    results = await staggered_gather(
        swot_agent(state),
        persona_agent(state),
        revenue_agent(state),
        delay=1.5
    )

    new_state = dict(state)
    for result in results:
        if isinstance(result, Exception):
            new_state.setdefault("errors", []).append(str(result))
            logger.error(f"Phase 2 agent exception: {result}")
        elif isinstance(result, dict):
            _merge_state_result(new_state, result, state)
    return new_state


async def parallel_phase3(state: AgentState) -> AgentState:
    """Phase 3 (parallel): Agent 6 – Risk + Agent 7 – Refinement + Agent 8 – Funding."""
    project_id = state["project_id"]
    await stream_agent_event(project_id, "Orchestrator", "running",
                             "🔄 Phase 3: Risk Assessment, Idea Refinement & Funding Landscape...")

    results = await staggered_gather(
        risk_agent(state),
        refinement_agent(state),
        funding_agent(state),   # NEW Agent 8
        delay=1.5
    )

    new_state = dict(state)
    for result in results:
        if isinstance(result, Exception):
            new_state.setdefault("errors", []).append(str(result))
            logger.error(f"Phase 3 agent exception: {result}")
        elif isinstance(result, dict):
            _merge_state_result(new_state, result, state)
    return new_state


def build_validation_graph() -> StateGraph:
    """Build and compile the 9-agent LangGraph validation pipeline."""
    graph = StateGraph(AgentState)

    graph.add_node("orchestrator", orchestrator_node)
    graph.add_node("phase1", parallel_phase1)    # Agents 1 & 2
    graph.add_node("phase2", parallel_phase2)    # Agents 3, 4 & 5
    graph.add_node("phase3", parallel_phase3)    # Agents 6, 7 & 8
    graph.add_node("scoring", scoring_agent)     # Agent 9
    graph.add_node("pitch_deck_generator", pitch_deck_agent) # Agent 10

    graph.set_entry_point("orchestrator")
    
    def _route_after_orchestrator(state: AgentState):
        if state.get("errors") and any("invalid" in str(e).lower() for e in state["errors"]):
            return END
        return "phase1"

    graph.add_conditional_edges(
        "orchestrator",
        _route_after_orchestrator,
        {"phase1": "phase1", END: END}
    )
    graph.add_edge("phase1", "phase2")
    graph.add_edge("phase2", "phase3")
    graph.add_edge("phase3", "scoring")
    graph.add_edge("scoring", "pitch_deck_generator")
    graph.add_edge("pitch_deck_generator", END)

    logger.info("✅ 9-agent validation graph built successfully")
    return graph.compile()


# Singleton compiled graph
_graph = None


def get_validation_graph():
    global _graph
    if _graph is None:
        _graph = build_validation_graph()
    return _graph
