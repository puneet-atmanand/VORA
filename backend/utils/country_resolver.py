"""
Country Resolution Module for VORA
==================================
Deterministic, standard country resolution supporting:
- Common country aliases (e.g. US, USA, United States, United States of America)
- Standard country lookup by English name, ISO 3166-1 alpha-2, and alpha-3 codes
- Explicit Global / Worldwide market handling (World Bank aggregate code "WLD")
- Strict non-fallback: invalid/unrecognized countries fail explicitly with validation error,
  never silently defaulting to India or any other country.
"""
from dataclasses import dataclass
from typing import Optional, Dict
import re


@dataclass(frozen=True)
class CountryResolutionResult:
    is_valid: bool
    input_name: str
    standard_name: Optional[str]
    alpha2: Optional[str]
    alpha3: Optional[str]
    wb_code: Optional[str]  # Code recognized by World Bank API
    is_global: bool
    error: Optional[str] = None


# Canonical ISO country registry: (standard_name, alpha2, alpha3, wb_code)
_STANDARD_COUNTRIES = [
    ("United States", "US", "USA", "US"),
    ("India", "IN", "IND", "IN"),
    ("United Kingdom", "GB", "GBR", "GB"),
    ("Germany", "DE", "DEU", "DE"),
    ("France", "FR", "FRA", "FR"),
    ("Canada", "CA", "CAN", "CA"),
    ("Australia", "AU", "AUS", "AU"),
    ("Japan", "JP", "JPN", "JP"),
    ("China", "CN", "CHN", "CN"),
    ("Brazil", "BR", "BRA", "BR"),
    ("Singapore", "SG", "SGP", "SG"),
    ("Indonesia", "ID", "IDN", "ID"),
    ("Nigeria", "NG", "NGA", "NG"),
    ("Kenya", "KE", "KEN", "KE"),
    ("South Africa", "ZA", "ZAF", "ZA"),
    ("Mexico", "MX", "MEX", "MX"),
    ("Russia", "RU", "RUS", "RU"),
    ("Italy", "IT", "ITA", "IT"),
    ("Spain", "ES", "ESP", "ES"),
    ("South Korea", "KR", "KOR", "KR"),
    ("Netherlands", "NL", "NLD", "NL"),
    ("Sweden", "SE", "SWE", "SE"),
    ("Switzerland", "CH", "CHE", "CH"),
    ("United Arab Emirates", "AE", "ARE", "AE"),
    ("Saudi Arabia", "SA", "SAU", "SA"),
    ("Israel", "IL", "ISR", "IL"),
    ("Poland", "PL", "POL", "PL"),
    ("Turkey", "TR", "TUR", "TR"),
    ("Egypt", "EG", "EGY", "EG"),
    ("Argentina", "AR", "ARG", "AR"),
    ("Vietnam", "VN", "VNM", "VN"),
    ("Thailand", "TH", "THA", "TH"),
    ("Malaysia", "MY", "MYS", "MY"),
    ("New Zealand", "NZ", "NZL", "NZ"),
    ("Ireland", "IE", "IRL", "IE"),
    ("Norway", "NO", "NOR", "NO"),
    ("Denmark", "DK", "DNK", "DK"),
    ("Finland", "FI", "FIN", "FI"),
    ("Belgium", "BE", "BEL", "BE"),
    ("Austria", "AT", "AUT", "AT"),
    ("Portugal", "PT", "PRT", "PT"),
    ("Greece", "GR", "GRC", "GR"),
    ("Philippines", "PH", "PHL", "PH"),
    ("Pakistan", "PK", "PAK", "PK"),
    ("Bangladesh", "BD", "BGD", "BD"),
    ("Chile", "CL", "CHL", "CL"),
    ("Colombia", "CO", "COL", "CO"),
]

# Aliases mapped to (standard_name, alpha2, alpha3, wb_code)
_ALIASES: Dict[str, tuple] = {
    # US aliases
    "us": ("United States", "US", "USA", "US"),
    "usa": ("United States", "US", "USA", "US"),
    "u.s.": ("United States", "US", "USA", "US"),
    "u.s.a.": ("United States", "US", "USA", "US"),
    "united states": ("United States", "US", "USA", "US"),
    "united states of america": ("United States", "US", "USA", "US"),
    "america": ("United States", "US", "USA", "US"),

    # India aliases
    "in": ("India", "IN", "IND", "IN"),
    "ind": ("India", "IN", "IND", "IN"),
    "india": ("India", "IN", "IND", "IN"),
    "bharat": ("India", "IN", "IND", "IN"),
    "republic of india": ("India", "IN", "IND", "IN"),

    # UK aliases
    "uk": ("United Kingdom", "GB", "GBR", "GB"),
    "u.k.": ("United Kingdom", "GB", "GBR", "GB"),
    "gb": ("United Kingdom", "GB", "GBR", "GB"),
    "gbr": ("United Kingdom", "GB", "GBR", "GB"),
    "united kingdom": ("United Kingdom", "GB", "GBR", "GB"),
    "great britain": ("United Kingdom", "GB", "GBR", "GB"),
    "britain": ("United Kingdom", "GB", "GBR", "GB"),
    "england": ("United Kingdom", "GB", "GBR", "GB"),

    # South Korea
    "korea": ("South Korea", "KR", "KOR", "KR"),
    "republic of korea": ("South Korea", "KR", "KOR", "KR"),

    # Russia
    "russian federation": ("Russia", "RU", "RUS", "RU"),

    # UAE
    "uae": ("United Arab Emirates", "AE", "ARE", "AE"),
    "u.a.e.": ("United Arab Emirates", "AE", "ARE", "AE"),
    "emirates": ("United Arab Emirates", "AE", "ARE", "AE"),

    # Netherlands
    "holland": ("Netherlands", "NL", "NLD", "NL"),

    # China
    "prc": ("China", "CN", "CHN", "CN"),
    "people's republic of china": ("China", "CN", "CHN", "CN"),
}

# Build primary fast-lookup table
LOOKUP: Dict[str, tuple] = {}

for std_name, a2, a3, wb in _STANDARD_COUNTRIES:
    LOOKUP[std_name.lower()] = (std_name, a2, a3, wb)
    LOOKUP[a2.lower()] = (std_name, a2, a3, wb)
    LOOKUP[a3.lower()] = (std_name, a2, a3, wb)

for alias, target in _ALIASES.items():
    clean_alias = alias.lower().strip()
    LOOKUP[clean_alias] = target
    # Also without dots
    no_dots = clean_alias.replace(".", "")
    if no_dots:
        LOOKUP[no_dots] = target

# Global / Worldwide aliases
_GLOBAL_ALIASES = {"global", "worldwide", "world", "international", "wld", "all"}


def _normalize(name: str) -> str:
    """Normalize input string: trim, lower, collapse whitespaces and remove non-alphanumeric except dots/hyphens."""
    if not name:
        return ""
    text = name.strip().lower()
    # Replace multiple spaces with single space
    text = re.sub(r"\s+", " ", text)
    return text


def resolve_country(country_input: Optional[str]) -> CountryResolutionResult:
    """
    Resolve a country string into a validated CountryResolutionResult.

    Rules:
    - Recognizes common aliases (US, USA, U.S., United States, Bharat, India, etc.)
    - Recognizes ISO alpha-2 and alpha-3 codes
    - Recognizes Global / Worldwide requests and assigns World Bank aggregate code "WLD"
    - Never falls back to India when country is unknown or invalid
    - Returns is_valid=False with a clear error on failure
    """
    if not country_input or not isinstance(country_input, str):
        return CountryResolutionResult(
            is_valid=False,
            input_name=str(country_input) if country_input is not None else "",
            standard_name=None,
            alpha2=None,
            alpha3=None,
            wb_code=None,
            is_global=False,
            error="Country name is required and cannot be empty.",
        )

    raw_input = country_input.strip()
    norm = _normalize(raw_input)

    if not norm:
        return CountryResolutionResult(
            is_valid=False,
            input_name=raw_input,
            standard_name=None,
            alpha2=None,
            alpha3=None,
            wb_code=None,
            is_global=False,
            error="Country name is empty.",
        )

    # 1. Check Global / Worldwide
    if norm in _GLOBAL_ALIASES or norm.replace(".", "") in _GLOBAL_ALIASES:
        return CountryResolutionResult(
            is_valid=True,
            input_name=raw_input,
            standard_name="Global",
            alpha2=None,
            alpha3="WLD",
            wb_code="WLD",
            is_global=True,
            error=None,
        )

    # 2. Check direct lookup
    if norm in LOOKUP:
        std_name, a2, a3, wb = LOOKUP[norm]
        return CountryResolutionResult(
            is_valid=True,
            input_name=raw_input,
            standard_name=std_name,
            alpha2=a2,
            alpha3=a3,
            wb_code=wb,
            is_global=False,
            error=None,
        )

    # 3. Check lookup after removing dots and hyphens
    no_punct = norm.replace(".", "").replace("-", " ").strip()
    no_punct = re.sub(r"\s+", " ", no_punct)
    if no_punct in LOOKUP:
        std_name, a2, a3, wb = LOOKUP[no_punct]
        return CountryResolutionResult(
            is_valid=True,
            input_name=raw_input,
            standard_name=std_name,
            alpha2=a2,
            alpha3=a3,
            wb_code=wb,
            is_global=False,
            error=None,
        )

    # 4. Unknown country — NEVER default to India!
    return CountryResolutionResult(
        is_valid=False,
        input_name=raw_input,
        standard_name=None,
        alpha2=None,
        alpha3=None,
        wb_code=None,
        is_global=False,
        error=f"Unrecognized country or market: '{raw_input}'. Please specify a recognized country or 'Global'.",
    )
