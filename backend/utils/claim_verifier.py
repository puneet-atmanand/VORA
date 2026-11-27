"""
Claim Verification Foundation for VORA
======================================
Deterministic, offline claim verification engine implementing strict evidentiary rules:
1. Verification statuses:
   - verified
   - partially_verified
   - contradicted
   - unverified
   - assumption
2. Strict Verification Rules:
   - A claim is NOT verified merely because a number or keyword appears in a source.
   - Numbers, units, currencies, percentages, dates, and geographic scope are distinguished.
   - Evidence must match topic, geography, unit, and metric context.
   - Entity conflicts (e.g. 45 incidents or 45 employees vs $45 billion TAM) prevent verification.
   - Scale conflicts (e.g. $45 million vs $45 billion) produce contradicted status.
   - Metric conflicts (e.g. 15% tax rate vs 15% CAGR) prevent verification.
   - Temporal baseline mismatches (e.g. ancient 2012 report vs 2026 forecast) prevent verification.
   - Geographic mismatches prevent verification.
   - Distinguish source existence from evidence supporting the claim.
   - Never treat LLM confidence score as proof.
   - Never upgrade to verified when evidence is missing or ambiguous.
   - Offline ambiguity defaults to unverified or partially_verified.
   - Hypotheses and estimates marked as assumption.
   - Mathematical validation is NOT represented as factual verification.
"""
from typing import Any, Dict, List, Optional, Tuple
import re
import shortuuid

from utils.country_resolver import resolve_country


VALID_STATUSES = {
    "verified",
    "partially_verified",
    "contradicted",
    "unverified",
    "assumption",
}


def _clean_text(text: Optional[str]) -> str:
    if not text:
        return ""
    return re.sub(r"\s+", " ", str(text).strip().lower())


def _is_estimate_or_hypothesis(text: str) -> bool:
    """Detect if claim wording indicates an AI estimate, hypothesis, or projection."""
    lower = text.lower()
    indicators = [
        "estimate", "estimated", "projected", "forecast", "forecasted",
        "we assume", "assuming", "assumption", "hypothetical", "expected to",
        "potential", "projecting", "extrapolated", "model prediction",
    ]
    return any(ind in lower for ind in indicators)


def _extract_year(text: Optional[str]) -> Optional[int]:
    """Extract a 4-digit year between 1990 and 2040 from text."""
    if not text:
        return None
    matches = re.findall(r"\b(19\d\d|20\d\d)\b", str(text))
    if matches:
        try:
            return int(matches[0])
        except (ValueError, TypeError):
            return None
    return None


def _detect_currency(text: Optional[str]) -> Optional[str]:
    """Extract currency identifier from string if present."""
    if not text or not isinstance(text, str):
        return None
    lower = text.lower()
    # Explicit symbols and word patterns with word boundaries
    if "₹" in text or re.search(r"\b(inr|rupees?|rs\.?)\b", lower):
        return "INR"
    if "$" in text or re.search(r"\b(usd|dollars?)\b", lower):
        return "USD"
    if "€" in text or re.search(r"\b(eur|euros?)\b", lower):
        return "EUR"
    if "£" in text or re.search(r"\b(gbp|pounds?)\b", lower):
        return "GBP"
    if "¥" in text or re.search(r"\b(jpy|cny|yen|yuan)\b", lower):
        return "JPY/CNY"
    return None


def _detect_scale(text: Optional[str]) -> Optional[str]:
    """Detect monetary scale (trillion, billion, million, thousand) from text."""
    if not text or not isinstance(text, str):
        return None
    lower = text.lower()
    if "trillion" in lower or re.search(r"\b\d+(\.\d+)?\s*t\b", lower):
        return "trillion"
    if "billion" in lower or re.search(r"\b\d+(\.\d+)?\s*(b|bn)\b", lower):
        return "billion"
    if "million" in lower or re.search(r"\b\d+(\.\d+)?\s*(m|mn)\b", lower):
        return "million"
    if "thousand" in lower or re.search(r"\b\d+(\.\d+)?\s*k\b", lower):
        return "thousand"
    return None


# Entities that represent non-market count quantities and indicate an entity mismatch
_COUNT_ENTITIES = [
    "incident", "incidents", "accident", "accidents",
    "employee", "employees", "worker", "workers", "staff", "people",
    "fatality", "fatalities", "death", "deaths", "injury", "injuries",
    "day", "days", "hour", "hours", "month", "months", "week", "weeks",
    "complaint", "complaints", "case", "cases", "patient", "patients",
    "hospital", "hospitals", "school", "schools", "device", "devices",
    "download", "downloads", "install", "installs", "app", "apps",
]

# Non-growth rate false-friends for percentage claims
_NON_GROWTH_PERCENTAGES = [
    "tax rate", "taxes", "tariff", "tariffs", "discount", "discounts",
    "commission", "commissions", "margin", "margins", "interest rate",
    "corporate tax", "vat", "sales tax", "income tax",
]


def _has_metric_context(category: str, combined: str) -> bool:
    """Check if combined title and excerpt contain genuine domain metric context."""
    c_lower = combined.lower()
    if category == "market_size":
        market_metrics = [
            "market size", "tam", "sam", "som", "market value", "valued at",
            "market was valued", "worth", "market of", "revenue of", "annual revenue",
            "market volume", "market reach", "market will reach", "market is projected",
            "market reached", "sector size", "sector valuation", "industry valuation",
            "industry revenue", "total addressable market", "market revenue", "market was estimated",
        ]
        return any(m in c_lower for m in market_metrics)
    elif category == "growth_rate":
        growth_metrics = [
            "cagr", "compound annual", "growth rate", "growing at", "growth of",
            "annual growth", "growth forecast", "projected growth", "expansion rate",
            "year-over-year growth", "yoy growth", "drop of", "drop", "decline",
            "declining", "contraction", "contracted", "down from", "decreased",
        ]
        return any(g in c_lower for g in growth_metrics)
    elif category == "macroeconomic":
        macro_metrics = [
            "gdp", "gross domestic product", "population", "inflation",
            "cpi", "internet users", "internet penetration", "economic growth",
            "world bank", "per capita",
        ]
        return any(m in c_lower for m in macro_metrics)
    elif category == "competitor":
        comp_metrics = [
            "competitor", "competitors", "funding", "raised", "startup",
            "valuation", "venture capital", "seed round", "series a", "series b",
        ]
        return any(m in c_lower for m in comp_metrics)
    return True


def _check_entity_and_scale(
    numeric_val: float,
    claim_scale: Optional[str],
    claim_unit: Optional[str],
    category: str,
    combined: str,
    claim_currency: Optional[str] = None,
) -> Tuple[bool, Optional[str], str, Optional[str]]:
    """
    Check if the numeric value in evidence aligns with the claim's scale, entity type, and currency.
    Returns: (is_compatible, status_override, reason, detected_ev_currency)
    """
    c_lower = combined.lower()

    # Format numeric value representations
    num_str_exact = str(numeric_val)
    short_num = str(int(numeric_val)) if float(numeric_val).is_integer() else num_str_exact

    # 1. Check if number appears in text
    pattern = re.compile(rf"(?:\$|€|£|₹)?\b{re.escape(short_num)}(?:\.0+)?\b", re.IGNORECASE)
    match = pattern.search(c_lower)
    if not match:
        if claim_scale == "billion" and f"{short_num},000,000,000" in c_lower:
            return True, None, "numeric_and_scale_matched", _detect_currency(c_lower)
        if claim_scale == "million" and f"{short_num},000,000" in c_lower:
            return True, None, "numeric_and_scale_matched", _detect_currency(c_lower)
        
        # Support unscaled values (e.g. 45000000000 for 45 billion)
        if claim_scale == "billion" and numeric_val >= 1e9:
            scaled = numeric_val / 1e9
            s_short = str(int(scaled)) if float(scaled).is_integer() else str(scaled)
            p_scaled = re.compile(rf"(?:\$|€|£|₹)?\b{re.escape(s_short)}(?:\.0+)?\b", re.IGNORECASE)
            match = p_scaled.search(c_lower)
            if match:
                short_num = s_short
        elif claim_scale == "million" and numeric_val >= 1e6:
            scaled = numeric_val / 1e6
            s_short = str(int(scaled)) if float(scaled).is_integer() else str(scaled)
            p_scaled = re.compile(rf"(?:\$|€|£|₹)?\b{re.escape(s_short)}(?:\.0+)?\b", re.IGNORECASE)
            match = p_scaled.search(c_lower)
            if match:
                short_num = s_short
        elif claim_scale == "trillion" and numeric_val >= 1e12:
            scaled = numeric_val / 1e12
            s_short = str(int(scaled)) if float(scaled).is_integer() else str(scaled)
            p_scaled = re.compile(rf"(?:\$|€|£|₹)?\b{re.escape(s_short)}(?:\.0+)?\b", re.IGNORECASE)
            match = p_scaled.search(c_lower)
            if match:
                short_num = s_short

        if not match:
            return False, None, "number_not_found", None

    # Context window around the number
    start_pos = max(0, match.start() - 60)
    end_pos = min(len(c_lower), match.end() + 60)
    window = c_lower[start_pos:end_pos]

    # Detect currency in relevant window or attached directly to number
    ev_currency = _detect_currency(match.group(0)) or _detect_currency(window)

    # 2. Check for false-friend count entities (incidents, employees, days, etc.)
    for entity in _COUNT_ENTITIES:
        entity_pattern = re.compile(rf"\b{re.escape(short_num)}\s+{re.escape(entity)}\b")
        if entity_pattern.search(window):
            return False, "unverified", f"Number {short_num} describes {entity}, not a {category} metric.", ev_currency

    # 3. Check for growth rate false-friends (tax rate, tariff, discount, etc.)
    if category == "growth_rate" or claim_unit == "%":
        for ff in _NON_GROWTH_PERCENTAGES:
            if ff in window:
                return False, "unverified", f"Percentage figure describes {ff}, not a growth rate / CAGR.", ev_currency

    # 4. Check currency conflict if both claim and evidence explicitly specify currencies
    if claim_currency and ev_currency and claim_currency != ev_currency:
        return (
            False,
            "contradicted",
            f"Currency conflict: claim specifies {claim_currency}, but evidence specifies {ev_currency} ({short_num} {ev_currency} vs {short_num} {claim_currency}).",
            ev_currency,
        )

    # 5. Check scale compatibility for monetary figures
    if category == "market_size" or claim_scale:
        evidence_scale = _detect_scale(window)

        # Scale conflict: Billion ($10^9) vs Million ($10^6)
        if claim_scale == "billion" and evidence_scale == "million":
            return False, "contradicted", f"Scale conflict: claim asserts billion, but evidence specifies million ({short_num} million vs {short_num} billion).", ev_currency
        if claim_scale == "million" and evidence_scale == "billion":
            return False, "contradicted", f"Scale conflict: claim asserts million, but evidence specifies billion ({short_num} billion vs {short_num} million).", ev_currency

        # Missing unit/scale: raw number without scale indicator or currency
        if claim_scale in ("billion", "million", "trillion"):
            if not evidence_scale and "$" not in window and "usd" not in window and "dollar" not in window and "eur" not in window and "₹" not in window and "inr" not in window:
                return False, "unverified", f"Missing unit/scale: evidence contains raw number {short_num} without scale or currency indicators.", ev_currency

        # Explicit scale mismatch
        if claim_scale and evidence_scale and claim_scale != evidence_scale:
            return False, "contradicted", f"Scale mismatch between claim ({claim_scale}) and evidence ({evidence_scale}).", ev_currency

    return True, None, "compatible", ev_currency
def extract_evidence_passage(ev: Dict[str, Any]) -> str:
    """
    Extract passage text from an evidence record using a deterministic precedence rule:
    1. If 'excerpt' is present and non-empty after stripping, use 'excerpt'.
    2. If 'excerpt' is absent or empty, and 'snippet' is present and non-empty after stripping, use 'snippet'.
    3. If both are absent, empty, or whitespace, return empty string ("").

    This provides backward compatibility with legacy 'excerpt' fields while fully
    supporting search collector results providing 'snippet'.
    """
    if not isinstance(ev, dict):
        return ""
    ex = ev.get("excerpt")
    if ex is not None and isinstance(ex, str) and ex.strip():
        return ex.strip()
    sn = ev.get("snippet")
    if sn is not None and isinstance(sn, str) and sn.strip():
        return sn.strip()
    return ""


def evaluate_claim(
    claim: Dict[str, Any],
    evidence_map: Dict[str, Dict[str, Any]],
) -> Dict[str, Any]:
    """
    Deterministically evaluate a single factual claim against available evidence.
    Returns the updated claim dict with verification_status and explanation.
    """
    claim_id = claim.get("claim_id") or f"clm_{shortuuid.uuid()[:8]}"
    claim_text = claim.get("claim_text", "")
    category = claim.get("category", "market_size")
    numeric_val = claim.get("numeric_value")
    geography = claim.get("geography")
    evidence_ids = claim.get("evidence_ids") or []
    is_assumption = claim.get("is_assumption", False) or _is_estimate_or_hypothesis(claim_text)
    claim_unit = claim.get("unit")
    claim_currency = claim.get("currency") or _detect_currency(claim_text)
    claim_scale = _detect_scale(claim_text) or (claim_unit.lower() if claim_unit and claim_unit.lower() in ("billion", "million", "trillion") else None)
    claim_year = _extract_year(claim.get("relevant_date")) or _extract_year(claim_text)

    # Resolve claim geography if present
    claim_geo_res = resolve_country(geography) if geography else None

    # Step 1: No evidence referenced or evidence map empty
    matched_evidence = [evidence_map[eid] for eid in evidence_ids if eid in evidence_map]

    if not matched_evidence:
        if is_assumption:
            return {
                **claim,
                "claim_id": claim_id,
                "verification_status": "assumption",
                "explanation": "Identified as an AI-generated hypothesis or projection; no external grounding evidence cited.",
                "is_assumption": True,
            }
        return {
            **claim,
            "claim_id": claim_id,
            "verification_status": "unverified",
            "explanation": "No supporting evidence provided or referenced for this claim.",
            "is_assumption": is_assumption,
        }

    # Step 2: Evaluate candidate evidence items
    confirmed_items = []
    contradictory_items = []
    partial_items = []
    rejection_reasons = []

    for ev in matched_evidence:
        passage = extract_evidence_passage(ev)
        snippet = _clean_text(passage)
        title = _clean_text(ev.get("title") or "")
        combined = f"{title} {snippet}".strip()
        ev_pub_date = ev.get("publication_date")
        ev_pub_year = _extract_year(ev_pub_date)
        ev_content_year = _extract_year(combined)
        ev_year = ev_content_year or ev_pub_year

        # Check 1: Metric context alignment
        has_metric = _has_metric_context(category, combined)
        if not has_metric:
            rejection_reasons.append(f"Evidence in '{ev.get('title', 'source')}' does not discuss {category} metrics.")
            continue

        # Check 2: Geographic scope compatibility
        ev_target = ev.get("target_country")
        if ev_target:
            ev_geo_res = resolve_country(ev_target)
        else:
            from utils.financial_validator import _detect_geography
            det_geo = _detect_geography(combined)
            ev_geo_res = resolve_country(det_geo) if det_geo else None

        geo_qualifier = "compatible"
        if claim_geo_res and claim_geo_res.is_valid:
            if ev_geo_res and ev_geo_res.is_valid:
                # Both claim and evidence are non-global regional countries
                if not claim_geo_res.is_global and not ev_geo_res.is_global:
                    if claim_geo_res.wb_code != ev_geo_res.wb_code:
                        rejection_reasons.append(
                            f"Geographic scope mismatch: claim asserts '{claim_geo_res.standard_name}', but referenced evidence applies to a different country ('{ev_geo_res.standard_name}')."
                        )
                        continue
                    else:
                        geo_qualifier = "compatible"
                # Claim is regional country (e.g. India), but evidence describes Global market
                elif not claim_geo_res.is_global and ev_geo_res.is_global:
                    geo_qualifier = "global_for_regional"
                # Claim is Global, but evidence only covers regional country
                elif claim_geo_res.is_global and not ev_geo_res.is_global:
                    rejection_reasons.append(
                        f"Geographic scope mismatch: claim asserts Global market scope, but evidence only covers regional '{ev_geo_res.standard_name}'."
                    )
                    continue
                else:
                    # Both Global
                    geo_qualifier = "compatible"
            else:
                # Evidence geography is unstated / unknown
                if not claim_geo_res.is_global:
                    geo_qualifier = "unstated_geo"
                else:
                    geo_qualifier = "compatible"

        # Check 3: Temporal alignment and Freshness Policy
        if claim_year and ev_year:
            # Check 3a: Evidence is too old (e.g. 2012 evidence for 2026 claim)
            if (claim_year - ev_year) > 5:
                rejection_reasons.append(
                    f"Temporal baseline mismatch: evidence from {ev_year} cannot verify target {claim_year} claim."
                )
                continue
            # Check 3b: Future projection/forecast cannot verify earlier / current-year claim (e.g. 2030 projection for 2024 claim)
            if (ev_year - claim_year) > 2:
                rejection_reasons.append(
                    f"Temporal scope conflict: future forecast for {ev_year} cannot verify earlier {claim_year} claim."
                )
                continue
            # Check 3c: Future forecast incorrectly described as present-day observation
            if ev_year > claim_year and any(term in combined for term in ("projected to reach", "forecasted to reach", "forecast to reach", "expected to grow to")):
                if not _is_estimate_or_hypothesis(claim_text):
                    rejection_reasons.append(
                        f"Temporal modality mismatch: evidence describes a future forecast for {ev_year}, not a present-day observation for {claim_year}."
                    )
                    continue

        # Check 4: Numeric presence, unit scale, and entity alignment
        if numeric_val is not None:
            compatible, override_status, reason, ev_currency = _check_entity_and_scale(
                numeric_val=numeric_val,
                claim_scale=claim_scale,
                claim_unit=claim_unit,
                category=category,
                combined=combined,
                claim_currency=claim_currency,
            )

            if override_status == "contradicted":
                contradictory_items.append((ev, reason))
                continue
            elif not compatible:
                if reason == "number_not_found":
                    claim_words = [w for w in _clean_text(claim_text).split() if len(w) > 3 and w not in ("billion", "million", "trillion", "market", "size", "with", "this", "that")]
                    if any(w in combined for w in claim_words):
                        partial_items.append(ev)
                    else:
                        rejection_reasons.append(f"Numeric value {numeric_val} was not found in source excerpt.")
                else:
                    rejection_reasons.append(reason)
                continue

            # Number found AND domain metric context present AND scale/entity compatible
            # Check for conflicting figures or trend reversal
            if any(term in combined for term in ("down from", "decreased to", "declined sharply", "drop of", "contracted by")):
                contradictory_items.append((ev, "Source describes declining or contradictory trend."))
            else:
                confirmed_items.append((ev, ev_year, ev_currency, geo_qualifier))
        else:
            # Qualitative claim: check concept overlap
            claim_clean = _clean_text(claim_text)
            words = [w for w in claim_clean.split() if len(w) > 4]
            matching_words = [w for w in words if w in combined]
            if len(matching_words) >= max(1, len(words) // 2):
                confirmed_items.append((ev, ev_year, None, geo_qualifier))
            else:
                partial_items.append(ev)

    # Step 4: Determine final status
    if contradictory_items:
        first_ev, reason = contradictory_items[0]
        return {
            **claim,
            "claim_id": claim_id,
            "verification_status": "contradicted",
            "explanation": f"Evidence in '{first_ev.get('title', 'source')}' contradicts this claim: {reason}",
            "is_assumption": is_assumption,
        }

    if confirmed_items:
        first_ev, ev_year, ev_currency, geo_qualifier = confirmed_items[0]
        date_note = f" (Publication year: {ev_year})" if ev_year else " (Publication date unstated in source)"
        
        if is_assumption:
            return {
                **claim,
                "claim_id": claim_id,
                "verification_status": "partially_verified",
                "explanation": f"AI hypothesis partially supported by external data from '{first_ev.get('title', 'source')}'.{date_note}",
                "is_assumption": True,
            }

        # Geographic qualifier: Global evidence for regional claim
        if geo_qualifier == "global_for_regional":
            return {
                **claim,
                "claim_id": claim_id,
                "verification_status": "partially_verified",
                "explanation": f"Metric and numeric values found in '{first_ev.get('title', 'source')}', but referenced evidence describes Global market scope; the source's geographic scope does not establish the claim's regional ({geography}) scope.",
                "is_assumption": False,
            }

        # Geographic qualifier: Unstated geography in evidence for country-specific claim
        if geo_qualifier == "unstated_geo":
            return {
                **claim,
                "claim_id": claim_id,
                "verification_status": "partially_verified",
                "explanation": f"Metric and numeric values verified against '{first_ev.get('title', 'source')}', but geographic scope ({geography}) was unstated in source excerpt; source scope does not establish claim's regional scope.",
                "is_assumption": False,
            }

        # If claim asserted a specific future year (e.g. 2026) and source has no date at all, mark partially_verified conservatively
        if claim_year and not ev_year:
            return {
                **claim,
                "claim_id": claim_id,
                "verification_status": "partially_verified",
                "explanation": f"Metric and numeric values verified against '{first_ev.get('title', 'source')}', but target year ({claim_year}) timeframe was unverified in source.",
                "is_assumption": False,
            }

        # If claim explicitly specified currency (e.g. USD) and source excerpt has NO explicit currency, mark partially_verified conservatively
        if claim_currency and not ev_currency:
            return {
                **claim,
                "claim_id": claim_id,
                "verification_status": "partially_verified",
                "explanation": f"Metric and numeric values verified against '{first_ev.get('title', 'source')}', but currency unit ({claim_currency}) was unstated in source excerpt.",
                "is_assumption": False,
            }

        return {
            **claim,
            "claim_id": claim_id,
            "verification_status": "verified",
            "explanation": f"Verified against source '{first_ev.get('title', 'evidence')}' matching metric, numeric value, scale, geography, and context.{date_note}",
            "is_assumption": False,
        }

    if partial_items:
        return {
            **claim,
            "claim_id": claim_id,
            "verification_status": "partially_verified",
            "explanation": f"Referenced source '{partial_items[0].get('title', 'source')}' discusses the topic, but exact numeric figure could not be verified verbatim.",
            "is_assumption": is_assumption,
        }

    # Step 5: Fallback to unverified with informative explanation
    detail = rejection_reasons[0] if rejection_reasons else "Referenced evidence does not contain sufficient factual detail to support the claim offline."
    return {
        **claim,
        "claim_id": claim_id,
        "verification_status": "unverified",
        "explanation": detail,
        "is_assumption": is_assumption,
    }


def verify_all_claims(
    claims: List[Dict[str, Any]],
    evidence_list: List[Dict[str, Any]],
) -> List[Dict[str, Any]]:
    """
    Verify a list of claims against a list of evidence items.
    """
    evidence_map = {ev.get("evidence_id"): ev for ev in evidence_list if ev.get("evidence_id")}
    evaluated_claims = []

    for c in claims:
        res = evaluate_claim(c, evidence_map)
        evaluated_claims.append(res)

    return evaluated_claims


def _get_relevant_evidence_ids(
    evidence_list: Optional[List[Dict[str, Any]]],
    category: str,
    keywords: Optional[List[str]] = None,
) -> List[str]:
    """
    Select all relevant evidence IDs for a claim category rather than arbitrarily truncating at 3 items.
    Prioritizes items that match category keywords while preserving all candidate evidence.
    """
    if not evidence_list:
        return []

    cat_keywords = {
        "market_size": ["market", "tam", "sam", "som", "size", "billion", "million", "valued", "revenue", "worth", "sector", "valuation"],
        "growth_rate": ["cagr", "growth", "growing", "rate", "forecast", "expansion", "annual", "yoy"],
        "macroeconomic": ["gdp", "population", "inflation", "cpi", "internet", "users", "economic", "world bank"],
        "competitor": ["competitor", "funding", "raised", "round", "startup", "valuation"],
    }.get(category, [])

    if keywords:
        cat_keywords = cat_keywords + keywords

    relevant_ids = []
    other_ids = []

    for ev in evidence_list:
        if not isinstance(ev, dict):
            continue
        eid = ev.get("evidence_id")
        if not eid:
            continue
        text = f"{ev.get('title', '')} {ev.get('excerpt', '')} {ev.get('snippet', '')}".lower()
        if any(kw in text for kw in cat_keywords):
            relevant_ids.append(eid)
        else:
            other_ids.append(eid)

    return relevant_ids + other_ids


def extract_claims_from_market_data(
    market_data: Dict[str, Any],
    target_country: str,
    evidence_list: Optional[List[Dict[str, Any]]] = None,
) -> List[Dict[str, Any]]:
    """
    Extract factual claims and hypotheses from MarketData agent output for auditing.
    """
    claims: List[Dict[str, Any]] = []

    # TAM Claim
    tam_text = market_data.get("tam")
    tam_val = market_data.get("tam_value")
    if tam_text or tam_val is not None:
        is_est = _is_estimate_or_hypothesis(str(tam_text or ""))
        scale = _detect_scale(tam_text or "") or "billion"
        currency = market_data.get("tam_currency") or _detect_currency(tam_text or "") or _detect_currency(str(market_data.get("currency") or "")) or "USD"
        target_year = market_data.get("tam_year") or _extract_year(tam_text or "")
        from utils.financial_validator import _detect_geography
        tam_geo = market_data.get("tam_geography") or market_data.get("tam_country") or _detect_geography(str(tam_text or "")) or target_country
        claims.append({
            "claim_id": f"clm_tam_{shortuuid.uuid()[:6]}",
            "claim_text": f"Total Addressable Market (TAM): {tam_text or tam_val}",
            "category": "market_size",
            "numeric_value": float(tam_val) if tam_val is not None else None,
            "unit": scale.capitalize() if scale else "USD",
            "currency": currency,
            "geography": tam_geo,
            "relevant_date": str(target_year) if target_year else None,
            "evidence_ids": _get_relevant_evidence_ids(evidence_list, "market_size"),
            "is_assumption": is_est,
            "verification_status": "unverified",
            "explanation": "",
        })

    # SAM Claim
    sam_text = market_data.get("sam")
    sam_val = market_data.get("sam_value")
    if sam_text or sam_val is not None:
        is_est = _is_estimate_or_hypothesis(str(sam_text or ""))
        scale = _detect_scale(sam_text or "") or "billion"
        currency = market_data.get("sam_currency") or _detect_currency(sam_text or "") or _detect_currency(str(market_data.get("currency") or "")) or "USD"
        target_year = market_data.get("sam_year") or _extract_year(sam_text or "")
        from utils.financial_validator import _detect_geography
        sam_geo = market_data.get("sam_geography") or market_data.get("sam_country") or _detect_geography(str(sam_text or "")) or target_country
        claims.append({
            "claim_id": f"clm_sam_{shortuuid.uuid()[:6]}",
            "claim_text": f"Serviceable Addressable Market (SAM): {sam_text or sam_val}",
            "category": "market_size",
            "numeric_value": float(sam_val) if sam_val is not None else None,
            "unit": scale.capitalize() if scale else "USD",
            "currency": currency,
            "geography": sam_geo,
            "relevant_date": str(target_year) if target_year else None,
            "evidence_ids": _get_relevant_evidence_ids(evidence_list, "market_size"),
            "is_assumption": is_est,
            "verification_status": "unverified",
            "explanation": "",
        })

    # Growth Rate Claim
    growth_rate = market_data.get("growth_rate")
    ind_growth = market_data.get("industry_growth")
    if growth_rate is not None or ind_growth:
        target_year = _extract_year(ind_growth or "")
        claims.append({
            "claim_id": f"clm_cagr_{shortuuid.uuid()[:6]}",
            "claim_text": f"Industry Growth Rate: {ind_growth or f'{growth_rate}% CAGR'}",
            "category": "growth_rate",
            "numeric_value": float(growth_rate) if growth_rate is not None else None,
            "unit": "%",
            "geography": target_country,
            "relevant_date": str(target_year) if target_year else None,
            "evidence_ids": _get_relevant_evidence_ids(evidence_list, "growth_rate"),
            "is_assumption": False,
            "verification_status": "unverified",
            "explanation": "",
        })

    # GDP context claim
    gdp_text = market_data.get("gdp_context")
    if gdp_text:
        target_year = _extract_year(gdp_text or "")
        macro_ids = _get_relevant_evidence_ids(evidence_list, "macroeconomic")
        claims.append({
            "claim_id": f"clm_gdp_{shortuuid.uuid()[:6]}",
            "claim_text": f"Macroeconomic GDP context: {gdp_text}",
            "category": "macroeconomic",
            "geography": target_country,
            "relevant_date": str(target_year) if target_year else None,
            "evidence_ids": [eid for eid in macro_ids if "wb" in eid] or macro_ids,
            "is_assumption": False,
            "verification_status": "unverified",
            "explanation": "",
        })

    # Internet penetration claim
    inet_text = market_data.get("internet_penetration")
    if inet_text:
        target_year = _extract_year(inet_text or "")
        macro_ids = _get_relevant_evidence_ids(evidence_list, "macroeconomic")
        claims.append({
            "claim_id": f"clm_inet_{shortuuid.uuid()[:6]}",
            "claim_text": f"Internet penetration: {inet_text}",
            "category": "macroeconomic",
            "geography": target_country,
            "relevant_date": str(target_year) if target_year else None,
            "evidence_ids": [eid for eid in macro_ids if "wb" in eid] or macro_ids,
            "is_assumption": False,
            "verification_status": "unverified",
            "explanation": "",
        })

    # SOM (often an internal assumption / capture target)
    som_text = market_data.get("som")
    som_val = market_data.get("som_value")
    if som_text or som_val is not None:
        scale = _detect_scale(som_text or "") or "million"
        currency = _detect_currency(som_text or "") or "USD"
        target_year = _extract_year(som_text or "")
        claims.append({
            "claim_id": f"clm_som_{shortuuid.uuid()[:6]}",
            "claim_text": f"Serviceable Obtainable Market (SOM): {som_text or som_val}",
            "category": "market_size",
            "numeric_value": float(som_val) if som_val is not None else None,
            "unit": scale.capitalize() if scale else "USD",
            "currency": currency,
            "geography": target_country,
            "relevant_date": str(target_year) if target_year else None,
            "evidence_ids": [],
            "is_assumption": True,
            "verification_status": "assumption",
            "explanation": "SOM is an internal startup capture target hypothesis.",
        })

    return claims
