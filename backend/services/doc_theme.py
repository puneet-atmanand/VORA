from typing import Dict, TypedDict

class CategoryMeta(TypedDict):
    key: str
    label: str
    max: int

# SINGLE SOURCE OF TRUTH for Score Breakdown
CATEGORY_MAXES = [
    {"key": "market_size", "label": "Market Size", "max": 25},
    {"key": "competition", "label": "Competition", "max": 20},
    {"key": "revenue_model", "label": "Revenue Model", "max": 15},
    {"key": "risk_profile", "label": "Risk Profile", "max": 15},
    {"key": "funding_readiness", "label": "Funding Readiness", "max": 10},
    {"key": "idea_clarity", "label": "Idea Clarity", "max": 10},
    {"key": "differentiation", "label": "Differentiation", "max": 5},
]

# Quick lookup by key
CATEGORY_MAX_DICT = {cat["key"]: cat["max"] for cat in CATEGORY_MAXES}

# VORA Brand Colors
class ThemeColors:
    # Primary & Secondary
    PRIMARY = "#5B47D6"  # Deep violet
    SECONDARY = "#8B7AF0"
    
    # Chart accents
    TEAL = "#14B8A6"
    AMBER = "#F59E0B"
    CORAL = "#F43F5E"
    BLUE = "#3B82F6"
    EMERALD = "#10B981"
    
    # Neutrals
    INK = "#111318"
    MUTED = "#6B7280"
    LIGHT_BG = "#F4F5F7"
    WHITE = "#FFFFFF"

# Semantic Colors
def get_verdict_color_hex(verdict: str) -> str:
    colors = {
        "Exceptional": ThemeColors.EMERALD,
        "Strong": ThemeColors.BLUE,
        "Potential": ThemeColors.AMBER,
        "Weak": ThemeColors.CORAL,
    }
    return colors.get(verdict, ThemeColors.MUTED)

def get_severity_color_hex(severity: str) -> str:
    colors = {
        "Critical": ThemeColors.CORAL,
        "Moderate": ThemeColors.AMBER,
        "Watch": ThemeColors.BLUE,
    }
    return colors.get(severity, ThemeColors.MUTED)

# Fonts
PDF_FONT = "Helvetica"
DECK_FONT = "Calibri"

def hex_to_rgb(hex_str: str) -> tuple[int, int, int]:
    """Convert hex string (e.g. #F43F5E) to RGB tuple."""
    h = hex_str.lstrip('#')
    return tuple(int(h[i:i+2], 16) for i in (0, 2, 4))

from typing import List, Optional

# Parse numbers from free text (e.g. '$1.5M', '$200k', '2,000,000')
def extract_numeric(text: str) -> Optional[List[float]]:
    if not text or not isinstance(text, str):
        return None
    
    lower_text = text.lower()
    if "not disclosed" in lower_text or "not found" in lower_text or "publicly traded" in lower_text:
        return None
        
    import re
    parts = re.split(r'\s*(?:-|to)\s*', text)
    results = []
    
    for p in parts:
        match = re.search(r'(?<![a-zA-Z])([0-9\.,]+)\s*(k|m|b|million|billion|trillion|%)?(?![a-zA-Z])', p.lower())
        if not match:
            continue
        val_str, suffix = match.groups()
        val_str = val_str.replace(',', '')
        try:
            val = float(val_str)
            if suffix:
                if suffix == 'k': val *= 1000
                elif suffix in ['m', 'million']: val *= 1_000_000
                elif suffix in ['b', 'billion']: val *= 1_000_000_000
                elif suffix == 'trillion': val *= 1_000_000_000_000
            results.append(val)
        except ValueError:
            pass
            
    if not results:
        return None
    return results

def extract_market_value_and_year(text: str) -> tuple[float, str]:
    """Extracts the largest/most recent market value and its year from text."""
    if not text:
        return 0.0, ""
    
    # Try to find all years (e.g., 2023, 2026)
    import re
    years = re.findall(r'\b(20[2-3][0-9])\b', text)
    year = max(years) if years else ""
    
    # Extract numeric values
    nums = extract_numeric(text)
    if nums:
        return max(nums), year
    return 0.0, year

# Startup Assertion (Part 3.2)
def verify_theme_invariants():
    total = sum(cat["max"] for cat in CATEGORY_MAXES)
    if total != 100:
        raise ValueError(f"CATEGORY_MAXES sum must be 100, got {total}")

verify_theme_invariants()
