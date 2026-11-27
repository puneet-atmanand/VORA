"""
Deterministic Market and Financial Validation for VORA
======================================================
Implements deterministic, offline mathematical validation for:
1. TAM, SAM, SOM ordering (TAM ≥ SAM ≥ SOM).
2. Detection of negative, zero, non-numeric, or missing market inputs.
3. CAGR vs year-by-year 5-year projection consistency.
4. Currency and unit mismatches across metrics.
5. Auditing preservation: retains all original generated values without silent alteration.
6. Explicit distinction between mathematical validity and factual verification.
"""
from typing import Any, Dict, List, Optional, Tuple
import math
import re


def _detect_currency(text: Optional[str]) -> Optional[str]:
    """Extract currency identifier from string if present."""
    if not text or not isinstance(text, str):
        return None
    lower = text.lower()
    if "$" in text or "usd" in lower or "dollar" in lower:
        return "USD"
    if "€" in text or "eur" in lower or "euro" in lower:
        return "EUR"
    if "£" in text or "gbp" in lower or "pound" in lower:
        return "GBP"
    if "₹" in text or "inr" in lower or "rupee" in lower:
        return "INR"
    if "¥" in text or "jpy" in lower or "cny" in lower or "yen" in lower or "yuan" in lower:
        return "JPY/CNY"
    return None


def _detect_unit_scale(text: Optional[str]) -> Optional[float]:
    """Detect if text explicitly mentions trillion, billion, million, thousand."""
    if not text or not isinstance(text, str):
        return None
    lower = text.lower()
    if "trillion" in lower or re.search(r"\b\d+(\.\d+)?\s*t\b", lower):
        return 1e12
    if "billion" in lower or re.search(r"\b\d+(\.\d+)?\s*b\b", lower):
        return 1e9
    if "million" in lower or re.search(r"\b\d+(\.\d+)?\s*m\b", lower):
        return 1e6
    if "thousand" in lower or re.search(r"\b\d+(\.\d+)?\s*k\b", lower):
        return 1e3
    return None


def _extract_year(text: Optional[str]) -> Optional[int]:
    """Extract 4-digit year between 1990 and 2040 from text."""
    if not text:
        return None
    matches = re.findall(r"\b(19\d\d|20\d\d)\b", str(text))
    if matches:
        try:
            return int(matches[0])
        except (ValueError, TypeError):
            return None
    return None


def _detect_geography(text: Optional[str]) -> Optional[str]:
    """
    Extract standardized geographic scope from market text without inventing metadata.
    Returns standard country name, 'Global', or None if unstated/unknown.
    """
    if not text or not isinstance(text, str):
        return None
    lower = text.lower()
    
    # 1. Check Global / Worldwide first
    if any(re.search(rf"\b{re.escape(g)}\b", lower) for g in ("global", "worldwide", "world", "international")):
        return "Global"
    
    # 2. Check standard countries and aliases via resolve_country
    from utils.country_resolver import resolve_country
    words = re.findall(r"[a-zA-Z\.\-]+", lower)
    # Check 2-word combinations then 1-word
    for i in range(len(words)):
        if i + 1 < len(words):
            two_word = f"{words[i]} {words[i+1]}"
            res = resolve_country(two_word)
            if res.is_valid:
                return res.standard_name
        word = words[i]
        res = resolve_country(word)
        if res.is_valid and not res.is_global:
            if (len(word) > 2 and word != "in") or word in ("us", "uk", "de", "fr"):
                return res.standard_name
    return None


def _to_float(val: Any) -> Optional[float]:
    """Safely cast numeric value to float."""
    if val is None:
        return None
    try:
        f = float(val)
        if math.isnan(f) or math.isinf(f):
            return None
        return f
    except (ValueError, TypeError):
        return None


def validate_tam_sam_som(
    tam_value: Any,
    sam_value: Any,
    som_value: Any,
    tam_text: Optional[str] = None,
    sam_text: Optional[str] = None,
    som_text: Optional[str] = None,
) -> Dict[str, Any]:
    """
    Deterministically validate TAM, SAM, and SOM figures.
    Rules:
    - TAM ≥ SAM ≥ SOM
    - All positive (> 0)
    - Detect currency and unit mismatches
    - Return explicit unable-to-validate status if required inputs are missing
    - Provide advisory warnings on scope mismatches (year / geography) without false mathematical rejection
    """
    flags: List[str] = []
    warnings: List[str] = []

    f_tam = _to_float(tam_value)
    f_sam = _to_float(sam_value)
    f_som = _to_float(som_value)

    # Check for missing values
    missing = []
    if f_tam is None:
        missing.append("tam_value")
    if f_sam is None:
        missing.append("sam_value")
    if f_som is None:
        missing.append("som_value")

    if missing:
        return {
            "valid": False,
            "status": "unable_to_validate",
            "flags": [f"Missing or non-numeric required market input(s): {', '.join(missing)}"],
            "warnings": warnings,
            "computed_metrics": {},
        }

    # Check non-positive / negative values
    if f_tam <= 0:
        flags.append(f"Invalid non-positive TAM value: {f_tam}. Must be > 0.")
    if f_sam <= 0:
        flags.append(f"Invalid non-positive SAM value: {f_sam}. Must be > 0.")
    if f_som <= 0:
        flags.append(f"Invalid non-positive SOM value: {f_som}. Must be > 0.")

    if flags:
        return {
            "valid": False,
            "status": "invalid",
            "flags": flags,
            "warnings": warnings,
            "computed_metrics": {},
        }

    # Deterministic ordering checks: TAM >= SAM >= SOM
    ordering_valid = True
    if f_tam < f_sam:
        flags.append(
            f"TAM ordering violation: TAM ({f_tam:,.0f}) is strictly less than SAM ({f_sam:,.0f}). TAM must be ≥ SAM."
        )
        ordering_valid = False

    if f_sam < f_som:
        flags.append(
            f"SAM ordering violation: SAM ({f_sam:,.0f}) is strictly less than SOM ({f_som:,.0f}). SAM must be ≥ SOM."
        )
        ordering_valid = False

    if f_som > f_tam:
        flags.append(
            f"SOM ordering violation: SOM ({f_som:,.0f}) exceeds total addressable market TAM ({f_tam:,.0f})."
        )
        ordering_valid = False

    # Currency consistency check
    currencies = {
        "tam": _detect_currency(tam_text),
        "sam": _detect_currency(sam_text),
        "som": _detect_currency(som_text),
    }
    present_currencies = {k: v for k, v in currencies.items() if v is not None}
    unique_currencies = set(present_currencies.values())
    if len(unique_currencies) > 1:
        flags.append(
            f"Currency mismatch detected across market figures: {present_currencies}. Values must use a unified currency basis."
        )
        ordering_valid = False

    # Unit scale sanity check between text and numeric value
    for name, text, val in [("TAM", tam_text, f_tam), ("SAM", sam_text, f_sam), ("SOM", som_text, f_som)]:
        scale = _detect_unit_scale(text)
        if scale:
            # If text says billion (1e9) but val is < 1e6, likely raw unit error (e.g. 45 instead of 45,000,000,000)
            if val < (scale / 1000):
                warnings.append(
                    f"Possible unit mismatch for {name}: description mentions '{text[:30]}' but numeric value is {val:,.0f}."
                )

    # Scope consistency check: target years and geographic scopes
    years = {
        "tam": _extract_year(tam_text),
        "sam": _extract_year(sam_text),
        "som": _extract_year(som_text),
    }
    present_years = {k: v for k, v in years.items() if v is not None}
    unique_years = set(present_years.values())
    if len(unique_years) > 1:
        warnings.append(
            f"Target year mismatch across market scopes: {present_years}. Figures appear to reference different time horizons."
        )

    geos = {
        "tam": _detect_geography(tam_text),
        "sam": _detect_geography(sam_text),
        "som": _detect_geography(som_text),
    }
    present_geos = {k: v for k, v in geos.items() if v is not None}
    unique_geos = set(present_geos.values())
    if len(unique_geos) > 1:
        if "Global" in unique_geos:
            other_geos = [g for g in unique_geos if g != "Global"]
            warnings.append(
                f"Geographic scope variation: TAM/SAM/SOM combines Global with regional scope ({', '.join(other_geos)}). Verify that regional figures represent intended subsets."
            )
        else:
            warnings.append(
                f"Geographic scope conflict across market figures: {present_geos}. Figures appear to reference disjoint jurisdictions."
            )

    computed_metrics = {
        "tam_sam_ratio": round(f_tam / f_sam, 2) if f_sam > 0 else None,
        "sam_som_ratio": round(f_sam / f_som, 2) if f_som > 0 else None,
        "som_tam_share_pct": round((f_som / f_tam) * 100, 4) if f_tam > 0 else None,
        "scope_metadata": {
            "years": {k: v if v is not None else "unknown" for k, v in years.items()},
            "geographies": {k: v if v is not None else "unknown" for k, v in geos.items()},
        },
    }

    return {
        "valid": ordering_valid and len(flags) == 0,
        "status": "valid" if (ordering_valid and len(flags) == 0) else "inconsistent",
        "flags": flags,
        "warnings": warnings,
        "computed_metrics": computed_metrics,
    }


def validate_projections_and_cagr(
    projections: Optional[List[Dict[str, Any]]],
    growth_rate: Any,
) -> Dict[str, Any]:
    """
    Deterministically validate consistency between stated CAGR and 5-year projections.
    """
    flags: List[str] = []
    warnings: List[str] = []

    f_growth = _to_float(growth_rate)

    if not projections or not isinstance(projections, list):
        return {
            "valid": True,
            "status": "unable_to_validate",
            "flags": ["No multi-year projections provided to validate."],
            "warnings": warnings,
            "computed_metrics": {},
        }

    # Extract valid projection points
    points: List[Tuple[int, float]] = []
    for item in projections:
        if not isinstance(item, dict):
            continue
        yr = item.get("year")
        val = _to_float(item.get("value"))
        try:
            yr_int = int(yr) if yr is not None else None
        except (ValueError, TypeError):
            yr_int = None

        if yr_int is not None and val is not None:
            if val <= 0:
                flags.append(f"Projection value for year {yr_int} must be positive, got {val}.")
            points.append((yr_int, val))

    if len(points) < 2:
        return {
            "valid": len(flags) == 0,
            "status": "unable_to_validate",
            "flags": flags or ["Insufficient projection data points (at least 2 required to compute growth)."],
            "warnings": warnings,
            "computed_metrics": {},
        }

    # Sort by year
    points.sort(key=lambda x: x[0])
    first_year, first_val = points[0]
    last_year, last_val = points[-1]
    years_diff = last_year - first_year

    if years_diff <= 0:
        flags.append(f"Invalid projection year span: {first_year} to {last_year}.")
        return {
            "valid": False,
            "status": "invalid",
            "flags": flags,
            "warnings": warnings,
            "computed_metrics": {},
        }

    # Compute implied CAGR
    if first_val <= 0 or last_val <= 0:
        flags.append("Projection values must be positive to compute compound annual growth rate.")
        return {
            "valid": False,
            "status": "invalid",
            "flags": flags,
            "warnings": warnings,
            "computed_metrics": {},
        }

    implied_cagr = (last_val / first_val) ** (1.0 / years_diff) - 1.0
    implied_cagr_pct = round(implied_cagr * 100.0, 2)

    computed_metrics = {
        "start_year": first_year,
        "end_year": last_year,
        "implied_cagr_pct": implied_cagr_pct,
        "stated_growth_rate_pct": f_growth,
    }

    # Check for abrupt unit jumps between consecutive years (e.g. 100x jump)
    for i in range(len(points) - 1):
        y1, v1 = points[i]
        y2, v2 = points[i + 1]
        if v1 > 0 and v2 > 0:
            ratio = v2 / v1
            if ratio > 10.0 or ratio < 0.1:
                warnings.append(
                    f"Erratic year-over-year jump between {y1} ({v1:,.0f}) and {y2} ({v2:,.0f}): ratio of {ratio:.2f}x."
                )

    # Compare with stated growth_rate if available
    if f_growth is not None:
        diff = abs(implied_cagr_pct - f_growth)
        # Tolerance: allow up to 3.0 percentage points difference for rounding in projection estimates
        if diff > 3.0:
            flags.append(
                f"Projection inconsistency: stated CAGR is {f_growth:.1f}%, but projections imply {implied_cagr_pct:.1f}% "
                f"from {first_year} ({first_val:,.0f}) to {last_year} ({last_val:,.0f}) (discrepancy of {diff:.1f}% points)."
            )
        elif diff > 1.0:
            warnings.append(
                f"Minor variance between stated CAGR ({f_growth:.1f}%) and projection CAGR ({implied_cagr_pct:.1f}%)."
            )

    return {
        "valid": len(flags) == 0,
        "status": "valid" if len(flags) == 0 else "inconsistent",
        "flags": flags,
        "warnings": warnings,
        "computed_metrics": computed_metrics,
    }


def validate_market_data(market_data: Optional[Dict[str, Any]]) -> Dict[str, Any]:
    """
    Run full deterministic validation on MarketData.
    Audits inputs, checks TAM/SAM/SOM ordering and projections CAGR consistency.
    Never mutates original values.
    """
    if not market_data or not isinstance(market_data, dict):
        return {
            "is_valid": False,
            "status": "unable_to_validate",
            "tam_sam_som_valid": None,
            "projections_valid": None,
            "mathematically_valid": False,
            "factually_verified": False,
            "flags": ["No market data available to validate."],
            "warnings": [],
            "original_values": {},
            "computed_metrics": {},
        }

    # Preserve original inputs for auditing
    original_values = {
        "tam": market_data.get("tam"),
        "sam": market_data.get("sam"),
        "som": market_data.get("som"),
        "tam_value": market_data.get("tam_value"),
        "sam_value": market_data.get("sam_value"),
        "som_value": market_data.get("som_value"),
        "growth_rate": market_data.get("growth_rate"),
        "five_year_projections": market_data.get("five_year_projections"),
    }

    # 1. Validate TAM / SAM / SOM
    tam_res = validate_tam_sam_som(
        tam_value=market_data.get("tam_value"),
        sam_value=market_data.get("sam_value"),
        som_value=market_data.get("som_value"),
        tam_text=market_data.get("tam"),
        sam_text=market_data.get("sam"),
        som_text=market_data.get("som"),
    )

    # 2. Validate Projections & CAGR
    proj_res = validate_projections_and_cagr(
        projections=market_data.get("five_year_projections"),
        growth_rate=market_data.get("growth_rate"),
    )

    all_flags = tam_res["flags"] + proj_res["flags"]
    all_warnings = tam_res["warnings"] + proj_res["warnings"]

    combined_metrics = {**tam_res["computed_metrics"], **proj_res["computed_metrics"]}

    # Overall mathematical status
    if tam_res["status"] == "unable_to_validate" and proj_res["status"] == "unable_to_validate":
        overall_status = "unable_to_validate"
    elif tam_res["status"] == "invalid" or proj_res["status"] == "invalid":
        overall_status = "invalid"
    elif tam_res["status"] == "inconsistent" or proj_res["status"] == "inconsistent":
        overall_status = "inconsistent"
    else:
        overall_status = "valid"

    is_math_valid = overall_status == "valid"

    return {
        "is_valid": is_math_valid,
        "status": overall_status,
        "tam_sam_som_valid": tam_res["valid"],
        "projections_valid": proj_res["valid"],
        "mathematically_valid": is_math_valid,
        "factually_verified": False,  # Explicitly distinguished!
        "flags": all_flags,
        "warnings": all_warnings,
        "original_values": original_values,
        "computed_metrics": combined_metrics,
    }
