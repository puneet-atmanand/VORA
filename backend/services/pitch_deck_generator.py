"""
Pitch Deck PPTX generator using python-pptx.
Generates a landscape investor-ready pitch deck from Agent 10 data.
"""
import logging
import io
import re
from datetime import datetime
from typing import Dict, Any

from pptx import Presentation
from pptx.util import Inches, Pt
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.enum.chart import XL_CHART_TYPE
from pptx.chart.data import CategoryChartData
from pptx.enum.chart import XL_TICK_MARK, XL_TICK_LABEL_POSITION
from pptx.enum.chart import XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_SHAPE

from services.doc_theme import (
    CATEGORY_MAXES, 
    ThemeColors, 
    hex_to_rgb, 
    get_verdict_color_hex,
    extract_numeric,
    extract_market_value_and_year
)

logger = logging.getLogger(__name__)

def _hex_to_rgbcolor(hex_str: str) -> RGBColor:
    r, g, b = hex_to_rgb(hex_str)
    return RGBColor(r, g, b)

VORA_PURPLE = _hex_to_rgbcolor(ThemeColors.PRIMARY)
VORA_GRAY = _hex_to_rgbcolor(ThemeColors.MUTED)
VORA_BLUE = _hex_to_rgbcolor(ThemeColors.BLUE)
VORA_GREEN = _hex_to_rgbcolor(ThemeColors.EMERALD)
VORA_RED = _hex_to_rgbcolor(ThemeColors.CORAL)
VORA_ORANGE = _hex_to_rgbcolor(ThemeColors.AMBER)

def generate_pitch_deck_pptx(report: Dict[str, Any]) -> bytes:
    """Generate a landscape PPTX pitch deck and return as bytes."""
    prs = Presentation()
    
    # Define slide layouts
    title_slide_layout = prs.slide_layouts[0]
    title_content_layout = prs.slide_layouts[1]
    blank_layout = prs.slide_layouts[6]

    # --- 1. COVER SLIDE ---
    slide = prs.slides.add_slide(title_slide_layout)
    title = slide.shapes.title
    subtitle = slide.placeholders[1]

    title.text = report.get("startup_name", "Startup")
    if title.text_frame.paragraphs:
        title.text_frame.paragraphs[0].font.name = "Calibri"
        title.text_frame.paragraphs[0].font.color.rgb = VORA_PURPLE
        title.text_frame.paragraphs[0].font.size = Pt(44)
        title.text_frame.paragraphs[0].font.bold = True

    industry = report.get("industry") or "Industry"
    score = report.get("overall_score") or 0
    verdict = report.get("verdict") or "Potential"
    verdict_hex = get_verdict_color_hex(verdict)
    verdict_color = _hex_to_rgbcolor(verdict_hex)
    subtitle.text = f"{industry}\nScore: {score}/100 • Verdict: {verdict.upper()}"
    if subtitle.text_frame.paragraphs:
        subtitle.text_frame.paragraphs[0].font.name = "Calibri"
        subtitle.text_frame.paragraphs[0].font.size = Pt(20)

    # --- GENERATE SLIDES FROM pitch_deck_data ---
    slides_data = report.get("pitch_deck_data") or []
    
    if not slides_data:
        slide = prs.slides.add_slide(title_content_layout)
        slide.shapes.title.text = "Pitch Deck Not Available"
        slide.placeholders[1].text = "This report was generated before the Pitch Deck feature was available."
        
    for slide_data in slides_data:
        s_title = slide_data.get("title", "Slide")
        content = slide_data.get("content", "")
        
        slide = prs.slides.add_slide(title_content_layout)
        title_shape = slide.shapes.title
        title_shape.text = s_title
        if title_shape.text_frame.paragraphs:
            title_shape.text_frame.paragraphs[0].font.name = "Calibri"
            title_shape.text_frame.paragraphs[0].font.color.rgb = VORA_PURPLE

        body_shape = slide.placeholders[1]
        tf = body_shape.text_frame
        tf.clear()
        
        lower_title = s_title.lower()
        needs_chart = None
        if "market" in lower_title or "tam" in lower_title:
            needs_chart = "market"
        elif "competit" in lower_title:
            needs_chart = "competitor"
        elif "fund" in lower_title or "raise" in lower_title:
            needs_chart = "funding"
        elif "score" in lower_title or "validation" in lower_title or "verdict" in lower_title:
            needs_chart = "score"
            
        if needs_chart:
            # Resize text frame to leave room for chart on the right
            body_shape.width = Inches(4.5)
            
        for line in content.split('\n'):
            line = line.strip()
            if line:
                p = tf.add_paragraph()
                p.text = line
                p.font.name = "Calibri"
                p.font.size = Pt(16)
                
        # --- Add Charts ---
        if needs_chart == "market":
            market = report.get("market_data") or {}
            tam_v, tam_yr = extract_market_value_and_year(market.get("tam", ""))
            sam_v, sam_yr = extract_market_value_and_year(market.get("sam", ""))
            som_v, som_yr = extract_market_value_and_year(market.get("som", ""))
            
            # Draw concentric circles to match PDF proportions
            cx, cy = Inches(7.5), Inches(4)
            r_tam = Inches(1.5)
            r_sam = r_tam * 0.65
            r_som = r_tam * 0.35
            
            def fmt_val(v):
                if not v: return "N/A"
                if v >= 1e12: return f"${v/1e12:.2f}T"
                if v >= 1e9: return f"${v/1e9:.1f}B"
                if v >= 1e6: return f"${v/1e6:.1f}M"
                return f"${v:,.0f}"
                
            def add_circle(r, color_rgb, label, val, yr, is_som=False):
                if is_som:
                    y_off = cy - (r_tam - r)
                else:
                    y_off = cy + r_tam - r * 2 if r == r_tam else cy - (r_tam - r) - r
                    
                shape = slide.shapes.add_shape(MSO_SHAPE.OVAL, cx - r, cy - (r_tam - r) - r, r*2, r*2)
                shape.fill.solid()
                shape.fill.fore_color.rgb = color_rgb
                shape.line.color.rgb = VORA_PURPLE
                shape.line.width = Pt(1)
                
                # Add text box for label
                tb = slide.shapes.add_textbox(cx + r_tam + Inches(0.1), cy - (r_tam - r) - r, Inches(2), Inches(0.5))
                p = tb.text_frame.add_paragraph()
                yr_str = f" ({yr})" if yr else ""
                p.text = f"{label}: {fmt_val(val)}{yr_str}"
                p.font.name = "Calibri"
                p.font.size = Pt(12)
                p.font.bold = True
            
            # Bottom align them
            add_circle(r_tam, RGBColor(230, 230, 250), "TAM", tam_v, tam_yr)
            add_circle(r_sam, RGBColor(200, 200, 240), "SAM", sam_v, sam_yr)
            add_circle(r_som, VORA_BLUE, "SOM", som_v, som_yr, True)
            
            # Note about "not to scale"
            tb = slide.shapes.add_textbox(cx - Inches(1.5), cy + Inches(0.5), Inches(3), Inches(0.5))
            tb.text_frame.text = "(Note: circle sizes are illustrative)"
            tb.text_frame.paragraphs[0].font.size = Pt(10)
            tb.text_frame.paragraphs[0].font.italic = True
            
        elif needs_chart == "competitor":
            comp_data = report.get("competitor_data") or {}
            competitors = comp_data.get("competitors") or []
            
            funding_names = []
            funding_vals = []
            for comp in competitors[:4]:
                fv = extract_numeric(comp.get("funding", ""))
                if fv and len(fv) > 0:
                    midpoint = sum(fv) / len(fv)
                    funding_names.append(comp.get("name", "Unknown"))
                    funding_vals.append(midpoint)
            
            if len(funding_vals) >= 2:
                chart_data = CategoryChartData()
                chart_data.categories = funding_names
                chart_data.add_series('Funding', funding_vals)
                
                x, y, cx, cy = Inches(5), Inches(1.5), Inches(4.5), Inches(4)
                chart = slide.shapes.add_chart(
                    XL_CHART_TYPE.COLUMN_CLUSTERED, x, y, cx, cy, chart_data
                ).chart
                chart.has_legend = False
                
                # Format axes
                val_axis = chart.value_axis
                val_axis.has_major_gridlines = True
                
                # Note about midpoint
                tb = slide.shapes.add_textbox(x, y + cy, cx, Inches(0.5))
                tb.text_frame.text = "(Note: Ranges are plotted using their midpoint)"
                tb.text_frame.paragraphs[0].font.size = Pt(10)
                tb.text_frame.paragraphs[0].font.italic = True
                
        elif needs_chart == "funding":
            funding_data = report.get("funding_data") or {}
            uof = funding_data.get("use_of_funds") or []
            
            uof_labels = []
            uof_vals = []
            for item in uof:
                num = extract_numeric(item)
                if num and len(num) > 0:
                    midpoint = sum(num) / len(num)
                    if midpoint <= 100:
                        label_clean = re.sub(r'\([0-9\.]+\s*%\)', '', item).strip()
                        if not label_clean:
                            label_clean = f"{midpoint}%"
                        uof_labels.append(label_clean)
                        uof_vals.append(midpoint)
                        
            if uof_vals and sum(uof_vals) > 0:
                assert 90 <= sum(uof_vals) <= 110, f"Use of Funds percentages must sum to ~100, got {sum(uof_vals)}"
                
                chart_data = CategoryChartData()
                chart_data.categories = uof_labels
                chart_data.add_series('Use of Funds', uof_vals)
                
                x, y, cx, cy = Inches(5), Inches(1.5), Inches(4.5), Inches(4)
                chart = slide.shapes.add_chart(
                    XL_CHART_TYPE.DOUGHNUT, x, y, cx, cy, chart_data
                ).chart
                chart.has_legend = True
                chart.legend.position = XL_LEGEND_POSITION.BOTTOM
                chart.legend.font.name = "Calibri"
                chart.legend.font.size = Pt(10)
                
                # Note about midpoint
                tb = slide.shapes.add_textbox(x, y + cy, cx, Inches(0.5))
                tb.text_frame.text = "(Note: Ranges are plotted using their midpoint)"
                tb.text_frame.paragraphs[0].font.size = Pt(10)
                tb.text_frame.paragraphs[0].font.italic = True
                
        elif needs_chart == "score":
            breakdown = report.get("score_breakdown") or {}
            cats = []
            vals = []
            for k, max_v in CATEGORY_MAXES.items():
                if k in breakdown:
                    cats.append(k.replace('_', ' ').title())
                    vals.append(breakdown[k])
            
            if cats:
                chart_data = CategoryChartData()
                chart_data.categories = cats
                chart_data.add_series('Score Breakdown', vals)
                
                x, y, cx, cy = Inches(5), Inches(1.5), Inches(4.5), Inches(4)
                chart = slide.shapes.add_chart(
                    XL_CHART_TYPE.BAR_CLUSTERED, x, y, cx, cy, chart_data
                ).chart
                chart.has_legend = False

    buffer = io.BytesIO()
    prs.save(buffer)
    return buffer.getvalue()
