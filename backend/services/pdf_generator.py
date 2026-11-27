"""
PDF report generator using ReportLab.
Generates investor-ready branded PDF reports.
"""
import logging
import io
import re
from datetime import datetime
from typing import Dict, Any, List

from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import mm
from reportlab.lib.colors import HexColor, white, black
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle,
    HRFlowable, PageBreak, KeepTogether
)
from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
from reportlab.graphics.shapes import Drawing
from reportlab.graphics.charts.spider import SpiderChart
from reportlab.graphics.charts.barcharts import VerticalBarChart
from reportlab.graphics.charts.piecharts import Pie

from services.doc_theme import (
    ThemeColors, get_verdict_color_hex, get_severity_color_hex, CATEGORY_MAXES, extract_numeric, extract_market_value_and_year
)

logger = logging.getLogger(__name__)

# VORA Brand Colors mapped to ThemeColors
VORA_PURPLE = HexColor(ThemeColors.PRIMARY)
VORA_DARK = HexColor(ThemeColors.INK)
VORA_GRAY = HexColor(ThemeColors.MUTED)
VORA_LIGHT = HexColor(ThemeColors.LIGHT_BG)
VORA_GREEN = HexColor(ThemeColors.EMERALD)
VORA_RED = HexColor(ThemeColors.CORAL)
VORA_ORANGE = HexColor(ThemeColors.AMBER)
VORA_BLUE = HexColor(ThemeColors.BLUE)

def get_verdict_color(verdict: str) -> HexColor:
    return HexColor(get_verdict_color_hex(verdict))

def get_severity_color(severity: str) -> HexColor:
    return HexColor(get_severity_color_hex(severity))


def generate_pdf_report(report: Dict[str, Any]) -> bytes:
    """Generate a full PDF report and return as bytes."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=20 * mm,
        leftMargin=20 * mm,
        topMargin=20 * mm,
        bottomMargin=20 * mm,
    )

    styles = getSampleStyleSheet()
    elements = []

    # --- COVER PAGE ---
    # We will use onFirstPage to draw the violet background
    # Helper styles for cover (White text)
    cover_title = ParagraphStyle("cover_title", fontSize=36, leading=42, fontName="Helvetica-Bold", textColor=white, alignment=TA_CENTER)
    cover_subtitle = ParagraphStyle("cover_subtitle", fontSize=16, leading=20, textColor=white, alignment=TA_CENTER)
    cover_date = ParagraphStyle("cover_date", fontSize=12, leading=14, textColor=white, alignment=TA_CENTER)

    elements.append(Spacer(1, 70 * mm))
    elements.append(Paragraph(report.get("startup_name", "Startup"), cover_title))
    elements.append(Spacer(1, 10 * mm))
    elements.append(Paragraph(f"{report.get('industry', '')} · {report.get('target_country', '')}", cover_subtitle))
    elements.append(Spacer(1, 15 * mm))

    # Score Doughnut
    score = report.get("overall_score", 0)
    verdict = report.get("verdict", "Potential")
    verdict_color = get_verdict_color(verdict)

    d_cover = Drawing(400, 200)
    # Background ring
    pie_bg = Pie()
    pie_bg.x = 120
    pie_bg.y = 20
    pie_bg.width = 160
    pie_bg.height = 160
    pie_bg.data = [100]
    from reportlab.lib.colors import Color
    pie_bg.slices[0].fillColor = Color(1, 1, 1, alpha=0.1) # Transparent white
    pie_bg.slices[0].strokeColor = None
    
    # Foreground ring
    pie_fg = Pie()
    pie_fg.x = 120
    pie_fg.y = 20
    pie_fg.width = 160
    pie_fg.height = 160
    pie_fg.data = [score, 100 - score]
    pie_fg.slices[0].fillColor = verdict_color
    pie_fg.slices[1].fillColor = None  # Transparent
    pie_fg.slices[0].strokeColor = None
    pie_fg.slices[1].strokeColor = None

    # Inner hole to make it a doughnut
    from reportlab.graphics.shapes import Circle, String, Group, Rect
    hole = Circle(200, 100, 65)
    hole.fillColor = VORA_PURPLE
    hole.strokeColor = None

    # Score text
    score_text = String(200, 105, f"{score}/100", fontSize=28, fontName="Helvetica-Bold", fillColor=white, textAnchor="middle")
    
    # Verdict pill
    pill_w = 90
    pill_h = 24
    pill = Rect(200 - pill_w/2, 60, pill_w, pill_h, rx=12, ry=12, fillColor=white, strokeColor=None)
    verdict_text = String(200, 67, verdict.upper(), fontSize=11, fontName="Helvetica-Bold", fillColor=verdict_color, textAnchor="middle")

    d_cover.add(pie_bg)
    d_cover.add(pie_fg)
    d_cover.add(hole)
    d_cover.add(score_text)
    d_cover.add(pill)
    d_cover.add(verdict_text)
    
    elements.append(d_cover)
    elements.append(Spacer(1, 30 * mm))
    
    # 3 Key Stats in lower third
    from services.doc_theme import extract_market_value_and_year
    market = report.get("market_data") or {}
    funding = report.get("funding_data") or {}
    risks = report.get("risk_flags") or []
    
    som_val, som_yr = extract_market_value_and_year(market.get("som", ""))
    def fmt_val(v):
        if v >= 1e12: return f"${v/1e12:.2f}T"
        if v >= 1e9: return f"${v/1e9:.1f}B"
        if v >= 1e6: return f"${v/1e6:.1f}M"
        return f"${v:,.0f}" if v else "N/A"
    
    stat1 = fmt_val(som_val)
    # Extract just the dollar amount/range for stat2 to prevent huge text wrap
    stat2_raw = funding.get("recommended_raise") or "N/A"
    stat2 = stat2_raw.split(' (')[0] if ' (' in stat2_raw else stat2_raw
    if len(stat2) > 18:
        stat2 = stat2[:15] + "..."
    
    stat3 = risks[0].get("severity", "N/A").upper() if risks else "N/A"
    
    stat_val_style = ParagraphStyle("stat_val", fontSize=16, fontName="Helvetica-Bold", textColor=white, alignment=TA_CENTER)
    stat_lbl_style = ParagraphStyle("stat_lbl", fontSize=9, textColor=white, alignment=TA_CENTER)
    
    stats_tbl = Table([
        [Paragraph(f"<b>{stat1}</b>", stat_val_style), Paragraph(f"<b>{stat2}</b>", stat_val_style), Paragraph(f"<b>{stat3}</b>", stat_val_style)],
        [Paragraph("SOM", stat_lbl_style), Paragraph("Recommended Raise", stat_lbl_style), Paragraph("Top Risk Level", stat_lbl_style)]
    ], colWidths=[55*mm, 55*mm, 55*mm])
    stats_tbl.setStyle(TableStyle([
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("LINEAFTER", (0, 0), (1, -1), 0.5, HexColor("#8B7AF0")),
    ]))
    
    elements.append(stats_tbl)
    elements.append(Spacer(1, 15 * mm))
    
    elements.append(Paragraph(f"Generated: {datetime.now().strftime('%B %d, %Y')}", cover_date))
    elements.append(PageBreak())

    # Helper styles
    h1 = ParagraphStyle("h1", fontSize=18, fontName="Helvetica-Bold", textColor=VORA_PURPLE, spaceAfter=6)
    h2 = ParagraphStyle("h2", fontSize=13, fontName="Helvetica-Bold", textColor=HexColor("#111827"), spaceAfter=4)
    body = ParagraphStyle("body", fontSize=10, textColor=HexColor("#374151"), spaceAfter=4, leading=16)
    bullet = ParagraphStyle("bullet", fontSize=10, textColor=HexColor("#374151"), leftIndent=15, spaceAfter=3)
    label_gray = ParagraphStyle("label", fontSize=9, textColor=VORA_GRAY)

    h1_white = ParagraphStyle("h1_white", fontSize=14, fontName="Helvetica-Bold", textColor=white, alignment=TA_LEFT)
    def section_header(title: str):
        elements.append(Spacer(1, 6 * mm))
        bar = Table([[Paragraph(f"<b>{title.upper()}</b>", h1_white)]], colWidths=[170*mm])
        bar.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), VORA_PURPLE),
            ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
            ("TOPPADDING", (0, 0), (-1, -1), 6),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ("ROUNDEDCORNERS", [4]),
        ]))
        elements.append(bar)
        elements.append(Spacer(1, 4 * mm))

    # --- EXECUTIVE SUMMARY ---
    section_header("Executive Summary")
    elements.append(Paragraph(report.get("executive_summary", ""), body))

    # --- SCORE BREAKDOWN ---
    section_header("Viability Score Breakdown")
    breakdown = report.get("score_breakdown") or {}
    score_rows = [
        [Paragraph("<b>Category</b>", h2), Paragraph("<b>Score</b>", h2), Paragraph("<b>Max</b>", h2)]
    ]
    for cat in CATEGORY_MAXES:
        score_rows.append([cat["label"], str(breakdown.get(cat["key"], 0)), str(cat["max"])])
    
    score_rows.append([Paragraph(f"<b>TOTAL</b>", h2), Paragraph(f"<b>{score}</b>", h2), Paragraph("<b>100</b>", h2)])
    score_tbl = Table(score_rows, colWidths=[90 * mm, 40 * mm, 40 * mm])
    score_tbl.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), VORA_PURPLE),
        ("TEXTCOLOR", (0, 0), (-1, 0), white),
        ("BACKGROUND", (0, -1), (-1, -1), VORA_LIGHT),
        ("ROWBACKGROUNDS", (0, 1), (-1, -2), [white, HexColor("#f9fafb")]),
        ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#e5e7eb")),
        ("FONTSIZE", (0, 0), (-1, -1), 10),
        ("TOPPADDING", (0, 0), (-1, -1), 6),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
    ]))
    elements.append(score_tbl)
    elements.append(Spacer(1, 10 * mm))

    elements.append(Paragraph("<i>(Note: Scores shown as % of each category's maximum)</i>", label_gray))
    
    # --- RADAR CHART ---
    d = Drawing(460, 240)
    spider = SpiderChart()
    spider.x = 130
    spider.y = 40
    spider.width = 200
    spider.height = 160
    spider.labels = [cat["label"].replace(' ', '\n') for cat in CATEGORY_MAXES]
    
    # We should normalize data so large categories (e.g. 25) don't dwarf small ones (e.g. 5) visually
    # Grid rings at 25, 50, 75, 100
    grid_25 = [25] * len(CATEGORY_MAXES)
    grid_50 = [50] * len(CATEGORY_MAXES)
    grid_75 = [75] * len(CATEGORY_MAXES)
    grid_100 = [100] * len(CATEGORY_MAXES)
    actual_data = [(breakdown.get(cat["key"], 0) / cat["max"]) * 100 for cat in CATEGORY_MAXES]
    
    spider.data = [grid_25, grid_50, grid_75, grid_100, actual_data]
    
    # Configure axes
    spider.strands[0].strokeColor = HexColor("#e5e7eb")
    spider.strands[0].fillColor = None
    spider.strands[1].strokeColor = HexColor("#e5e7eb")
    spider.strands[1].fillColor = None
    spider.strands[2].strokeColor = HexColor("#e5e7eb")
    spider.strands[2].fillColor = None
    spider.strands[3].strokeColor = HexColor("#d1d5db")
    spider.strands[3].fillColor = None
    
    spider.strands[4].strokeColor = VORA_PURPLE
    spider.strands[4].fillColor = VORA_LIGHT
    spider.strands[4].strokeWidth = 2
    
    for i, cat in enumerate(CATEGORY_MAXES):
        spider.spokes[i].strokeDashArray = (2, 2)
        spider.spokes[i].strokeColor = HexColor("#e5e7eb")
        
    elements.append(d)
    d.add(spider)

    elements.append(PageBreak())

    # --- MARKET ANALYSIS ---
    market = report.get("market_data") or {}
    if market:
        section_header("Market Analysis")

        claims_list = report.get("claims") or []
        has_claims = bool(claims_list)

        def _resolve_market_metric_status(metric_key: str) -> dict:
            key = metric_key.lower().strip()
            if not has_claims:
                return {
                    "status": "legacy",
                    "badge_text": "[UNVERIFIED LEGACY]",
                    "color_hex": "#6B7280",
                }

            matched = []
            for c in claims_list:
                if not isinstance(c, dict):
                    continue
                cid = (c.get("claim_id") or "").lower()
                ctext = (c.get("claim_text") or "").lower()
                if cid.startswith(f"clm_{key}"):
                    matched.append(c)
                    continue
                if key == "tam" and re.search(r"\b(tam|total addressable market)\b", ctext):
                    matched.append(c)
                elif key == "sam" and re.search(r"\b(sam|serviceable addressable market)\b", ctext):
                    matched.append(c)
                elif key == "som" and re.search(r"\b(som|serviceable obtainable market)\b", ctext):
                    matched.append(c)

            if not matched:
                return {
                    "status": "unverified",
                    "badge_text": "[UNVERIFIED ESTIMATE]",
                    "color_hex": "#F59E0B",
                }

            st = (matched[0].get("verification_status") or "unverified").lower()
            for m in matched:
                mst = (m.get("verification_status") or "unverified").lower()
                if mst == "contradicted":
                    st = "contradicted"
                    break
                elif mst == "partially_verified" and st not in ("contradicted",):
                    st = "partially_verified"

            if st == "verified":
                return {"status": "verified", "badge_text": "[VERIFIED]", "color_hex": "#10B981"}
            elif st == "partially_verified":
                return {"status": "partially_verified", "badge_text": "[PARTIALLY VERIFIED]", "color_hex": "#3B82F6"}
            elif st == "contradicted":
                return {"status": "contradicted", "badge_text": "[CONTRADICTED]", "color_hex": "#F43F5E"}
            elif st == "assumption":
                return {"status": "assumption", "badge_text": "[ASSUMPTION]", "color_hex": "#6B7280"}
            else:
                return {"status": "unverified", "badge_text": "[UNVERIFIED ESTIMATE]", "color_hex": "#F59E0B"}

        tam_info = _resolve_market_metric_status("tam")
        sam_info = _resolve_market_metric_status("sam")
        som_info = _resolve_market_metric_status("som")

        tam_badge = f"<font color='{tam_info['color_hex']}' size='8'><b>{tam_info['badge_text']}</b></font>"
        sam_badge = f"<font color='{sam_info['color_hex']}' size='8'><b>{sam_info['badge_text']}</b></font>"
        som_badge = f"<font color='{som_info['color_hex']}' size='8'><b>{som_info['badge_text']}</b></font>"

        tam_data = [
            [Paragraph("<b>TAM</b>", h2), Paragraph("<b>SAM</b>", h2), Paragraph("<b>SOM</b>", h2)],
            [Paragraph(market.get("tam", "N/A"), body), 
             Paragraph(market.get("sam", "N/A"), body), 
             Paragraph(market.get("som", "N/A"), body)],
            [Paragraph(tam_badge, body),
             Paragraph(sam_badge, body),
             Paragraph(som_badge, body)],
        ]
        tam_tbl = Table(tam_data, colWidths=[56 * mm, 56 * mm, 56 * mm])
        tam_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), VORA_PURPLE),
            ("TEXTCOLOR", (0, 0), (-1, 0), white),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("BOX", (0, 0), (-1, -1), 1, VORA_PURPLE),
            ("INNERGRID", (0, 0), (-1, -1), 0.5, VORA_PURPLE)
        ]))
        elements.append(tam_tbl)
        elements.append(Spacer(1, 4 * mm))

        # --- TAM/SAM/SOM Concentric Circles ---
        tam_val, tam_yr = extract_market_value_and_year(market.get("tam", ""))
        sam_val, sam_yr = extract_market_value_and_year(market.get("sam", ""))
        som_val, som_yr = extract_market_value_and_year(market.get("som", ""))
        if tam_val and sam_val and som_val:
            elements.append(Paragraph("<i>(Note: Circle sizes are illustrative, not to scale)</i>", label_gray))
            elements.append(Spacer(1, 4 * mm))
            d2 = Drawing(460, 200)
            from reportlab.graphics.shapes import Circle, String, Line
            
            r_tam = 90
            r_sam = 90 * 0.65
            r_som = 90 * 0.35
            
            cx, cy = 160, 100
            
            c_tam = Circle(cx, cy, r_tam, fillColor=HexColor("#dbeafe"), strokeColor=VORA_PURPLE)
            c_sam = Circle(cx, cy - (r_tam - r_sam), r_sam, fillColor=HexColor("#bfdbfe"), strokeColor=VORA_PURPLE)
            c_som = Circle(cx, cy - (r_tam - r_som), r_som, fillColor=VORA_BLUE, strokeColor=VORA_PURPLE)
            
            d2.add(c_tam)
            d2.add(c_sam)
            d2.add(c_som)
            
            def fmt_val(v):
                if v >= 1e12: return f"${v/1e12:.2f}T"
                if v >= 1e9: return f"${v/1e9:.1f}B"
                if v >= 1e6: return f"${v/1e6:.1f}M"
                return f"${v:,.0f}"

            pointer_end_x = cx + 85
            label_x = cx + 90

            y_tam = cy + r_tam
            d2.add(Line(cx, y_tam, pointer_end_x, y_tam, strokeColor=VORA_GRAY))
            d2.add(String(label_x, y_tam - 3, f"TAM: {fmt_val(tam_val)} {'('+tam_yr+')' if tam_yr else ''}  {tam_info['badge_text']}", fontName="Helvetica-Bold", fontSize=8, fillColor=HexColor(tam_info['color_hex'])))

            y_sam = cy - (r_tam - r_sam)
            d2.add(Line(cx + r_sam, y_sam, pointer_end_x, y_sam, strokeColor=VORA_GRAY))
            d2.add(String(label_x, y_sam - 3, f"SAM: {fmt_val(sam_val)} {'('+sam_yr+')' if sam_yr else ''}  {sam_info['badge_text']}", fontName="Helvetica-Bold", fontSize=8, fillColor=HexColor(sam_info['color_hex'])))

            y_som = cy - (r_tam - r_som)
            d2.add(Line(cx + r_som, y_som, pointer_end_x, y_som, strokeColor=VORA_GRAY))
            d2.add(String(label_x, y_som - 3, f"SOM: {fmt_val(som_val)} {'('+som_yr+')' if som_yr else ''}  {som_info['badge_text']}", fontName="Helvetica-Bold", fontSize=8, fillColor=HexColor(som_info['color_hex'])))

            elements.append(d2)
            elements.append(Spacer(1, 4 * mm))

        if market.get("trends"):
            elements.append(Paragraph("<b>Key Market Trends</b>", h2))
            for t in market["trends"]:
                elements.append(Paragraph(f"• {t}", bullet))

    # --- COMPETITOR ANALYSIS ---
    comp_data = report.get("competitor_data") or {}
    competitors = comp_data.get("competitors") or []
    if competitors:
        for i, comp in enumerate(competitors[:4]):
            comp_elements = []
            if i == 0:
                # Add header with first card to prevent orphaned headers
                comp_elements.append(Spacer(1, 6 * mm))
                bar = Table([[Paragraph(f"<b>COMPETITOR ANALYSIS</b>", h1_white)]], colWidths=[170*mm])
                bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), VORA_PURPLE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("ROUNDEDCORNERS", [4])]))
                comp_elements.append(bar)
                comp_elements.append(Spacer(1, 4 * mm))
                
            comp_elements.append(Paragraph(f"<b>{comp.get('name', '')}</b> — {comp.get('type', 'direct').capitalize()}", h2))
            comp_elements.append(Paragraph(comp.get("description", ""), body))
            pricing = Paragraph(comp.get("pricing") or "N/A", body)
            funding = Paragraph(comp.get("funding") or "N/A", body)
            target = Paragraph(comp.get("target_audience") or "N/A", body)
            revenue = Paragraph(comp.get("revenue_model") or "N/A", body)
            
            comp_info = [
                [Paragraph("<b>Pricing</b>", body), pricing, Paragraph("<b>Funding</b>", body), funding],
                [Paragraph("<b>Target</b>", body), target, Paragraph("<b>Revenue</b>", body), revenue],
            ]
            ct = Table(comp_info, colWidths=[20*mm, 65*mm, 20*mm, 65*mm])
            ct.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("BACKGROUND", (0, 0), (-1, -1), VORA_LIGHT),
            ]))
            comp_elements.append(ct)
            comp_elements.append(Spacer(1, 3 * mm))
            elements.append(KeepTogether(comp_elements))

        # --- Competitor Funding Chart ---
        funding_names = []
        funding_vals = []
        for comp in competitors[:4]:
            fv = extract_numeric(comp.get("funding", ""))
            if fv and len(fv) > 0:
                midpoint = sum(fv) / len(fv)
                funding_names.append(comp.get("name", "Unknown"))
                funding_vals.append(midpoint)
                
        if len(funding_vals) >= 2:
            elements.append(Paragraph("<b>Competitor Funding Comparison</b>", h2))
            elements.append(Paragraph("<i>(Note: Ranges are plotted using their midpoint)</i>", label_gray))
            d3 = Drawing(400, 160)
            bc2 = VerticalBarChart()
            bc2.x = 60
            bc2.y = 30
            bc2.height = 100
            bc2.width = 300
            bc2.data = [funding_vals]
            bc2.categoryAxis.categoryNames = funding_names
            bc2.bars[0].fillColor = VORA_BLUE
            bc2.valueAxis.valueMin = 0
            
            def format_money(val):
                if val >= 1e9: return f"${val/1e9:.1f}B"
                elif val >= 1e6: return f"${val/1e6:.1f}M"
                return f"${val:,.0f}"
                
            bc2.valueAxis.labelTextFormat = format_money
            d3.add(bc2)
            
            from reportlab.graphics.shapes import String
            d3.add(String(20, 80, "Funding Raised", textAnchor="middle", angle=90, fontName="Helvetica-Bold", fontSize=10))
            elements.append(d3)
            elements.append(Spacer(1, 4 * mm))
        elif competitors:
            elements.append(Spacer(1, 2 * mm))
            top_comp = competitors[0].get("name", "Leading competitor")
            top_fund = competitors[0].get("funding", "undisclosed amount")
            elements.append(Paragraph(f"<b>Market Note:</b> {top_comp} has raised {top_fund}, while other competitors have not disclosed their funding.", body))
            elements.append(Spacer(1, 4 * mm))

        if comp_data.get("differentiation_gap"):
            elements.append(Paragraph(f"<b>Differentiation Gap:</b> {comp_data['differentiation_gap']}", body))

    swot = report.get("swot_data") or {}
    if swot:
        swot_elements = []
        swot_elements.append(Spacer(1, 6 * mm))
        bar = Table([[Paragraph(f"<b>SWOT ANALYSIS</b>", h1_white)]], colWidths=[170*mm])
        bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), VORA_PURPLE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("ROUNDEDCORNERS", [4])]))
        swot_elements.append(bar)
        swot_elements.append(Spacer(1, 4 * mm))
        
        def make_swot_cell(title, items, fg):
            content = [Paragraph(f"<b>{title}</b>", ParagraphStyle("shead", fontSize=11, fontName="Helvetica-Bold", textColor=fg, spaceAfter=4))]
            for it in items:
                content.append(Paragraph(f"• {it}", ParagraphStyle("sitem", fontSize=9, textColor=HexColor("#374151"), leftIndent=8, spaceAfter=2)))
            return content
            
        cell_s = make_swot_cell("Strengths", swot.get("strengths", []), HexColor("#065f46"))
        cell_w = make_swot_cell("Weaknesses", swot.get("weaknesses", []), HexColor("#991b1b"))
        cell_o = make_swot_cell("Opportunities", swot.get("opportunities", []), HexColor("#1e40af"))
        cell_t = make_swot_cell("Threats", swot.get("threats", []), HexColor("#92400e"))
        
        swot_tbl = Table([[cell_s, cell_w], [cell_o, cell_t]], colWidths=[84*mm, 84*mm])
        swot_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (0, 0), HexColor("#d1fae5")),
            ("BACKGROUND", (1, 0), (1, 0), HexColor("#fee2e2")),
            ("BACKGROUND", (0, 1), (0, 1), HexColor("#dbeafe")),
            ("BACKGROUND", (1, 1), (1, 1), HexColor("#fef3c7")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("BOX", (0, 0), (-1, -1), 2, white),
            ("INNERGRID", (0, 0), (-1, -1), 2, white),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ("RIGHTPADDING", (0, 0), (-1, -1), 8),
        ]))
        swot_elements.append(swot_tbl)
        swot_elements.append(Spacer(1, 4 * mm))
        elements.append(KeepTogether(swot_elements))

    # --- RISK FLAGS ---
    risks = report.get("risk_flags") or []
    if risks:
        section_header("Risk Assessment")
        for risk in risks:
            sev = risk.get("severity", "Watch")
            sev_color = get_severity_color(sev)
            # Create a table for the badge + title
            badge = Paragraph(f"<b>{sev.upper()}</b>", ParagraphStyle("badge", fontSize=8, textColor=white, alignment=TA_CENTER))
            badge_tbl = Table([[badge, Paragraph(f"<b>{risk.get('title', '')}</b>", h2)]], colWidths=[24*mm, 144*mm])
            badge_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, 0), sev_color),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
                ("ROUNDEDCORNERS", [4]),
                ("TOPPADDING", (0, 0), (0, 0), 4),
                ("BOTTOMPADDING", (0, 0), (0, 0), 4),
            ]))
            elements.append(badge_tbl)
            elements.append(Spacer(1, 2 * mm))
            elements.append(Paragraph(risk.get("description", ""), body))
            elements.append(Paragraph(f"<b>Mitigation:</b> {risk.get('mitigation', '')}", bullet))
            elements.append(Spacer(1, 4 * mm))

    # --- PERSONAS ---
    personas = report.get("personas") or []
    if personas:
        for i, p in enumerate(personas):
            p_elements = []
            if i == 0:
                p_elements.append(Spacer(1, 6 * mm))
                bar = Table([[Paragraph(f"<b>CUSTOMER PERSONAS</b>", h1_white)]], colWidths=[170*mm])
                bar.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, -1), VORA_PURPLE), ("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LEFTPADDING", (0, 0), (-1, -1), 8), ("RIGHTPADDING", (0, 0), (-1, -1), 8), ("TOPPADDING", (0, 0), (-1, -1), 6), ("BOTTOMPADDING", (0, 0), (-1, -1), 6), ("ROUNDEDCORNERS", [4])]))
                p_elements.append(bar)
                p_elements.append(Spacer(1, 4 * mm))
            
            initials = p.get('avatar_initials', 'NA')
            avatar = Paragraph(f"<b>{initials}</b>", ParagraphStyle("av", fontSize=14, textColor=white, alignment=TA_CENTER))
            color_tag = p.get('color_tag', '#4f46e5')
            
            av_tbl = Table([[avatar]], colWidths=[12*mm], rowHeights=[12*mm])
            av_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (0, 0), HexColor(color_tag)),
                ("ALIGN", (0, 0), (0, 0), "CENTER"),
                ("VALIGN", (0, 0), (0, 0), "MIDDLE"),
                ("ROUNDEDCORNERS", [6]),
            ]))
            
            p_data = [
                [av_tbl, Paragraph(f"<b>{p.get('name', '')}</b>", h2)],
                ["", Paragraph(f"{p.get('age', '')} • {p.get('profession', '')} • {p.get('income', '')}", label_gray)],
            ]
            header_tbl = Table(p_data, colWidths=[15*mm, 150*mm])
            header_tbl.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE")]))
            
            card_data = [
                [header_tbl],
                [Paragraph(f"<b>Pain Points:</b> {', '.join(p.get('pain_points', []))}", body)],
                [Paragraph(f"<b>Goals:</b> {', '.join(p.get('goals', []))}", body)],
                [Paragraph(f"<b>WTP:</b> {p.get('willingness_to_pay', 'N/A')}", body)]
            ]
            p_tbl = Table(card_data, colWidths=[168 * mm])
            p_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, -1), VORA_LIGHT),
                ("BOX", (0, 0), (-1, -1), 0.5, HexColor("#e5e7eb")),
                ("ROUNDEDCORNERS", [8]),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
            ]))
            p_elements.append(p_tbl)
            p_elements.append(Spacer(1, 4 * mm))
            elements.append(KeepTogether(p_elements))

    # --- REVENUE MODELS ---
    revenue_models = report.get("revenue_models") or []
    if revenue_models:
        section_header("Revenue Model")
        
        # Horizontal bar chart of fit scores
        rm_names = [rm.get("type", "Model") for rm in revenue_models]
        rm_scores = [rm.get("fit_score", 0) for rm in revenue_models]
        if rm_scores:
            d_rm = Drawing(400, max(100, len(rm_scores)*30))
            from reportlab.graphics.charts.barcharts import HorizontalBarChart
            hbc = HorizontalBarChart()
            hbc.x = 80
            hbc.y = 10
            hbc.height = d_rm.height - 20
            hbc.width = 300
            hbc.data = [rm_scores]
            hbc.categoryAxis.categoryNames = rm_names
            hbc.bars[0].fillColor = VORA_BLUE
            hbc.valueAxis.valueMin = 0
            hbc.valueAxis.valueMax = 10
            hbc.valueAxis.valueStep = 2
            d_rm.add(hbc)
            elements.append(d_rm)
            elements.append(Spacer(1, 4 * mm))

        for i, rm in enumerate(revenue_models):
            if i < 3: # Full detail for top 3
                elements.append(Paragraph(f"<b>{rm.get('type', 'Revenue Model')}</b> (Fit Score: {rm.get('fit_score', 'N/A')}/10)", h2))
                if rm.get("suggested_price_range"):
                    elements.append(Paragraph(f"<b>Pricing:</b> {rm.get('suggested_price_range')}", body))
                if rm.get("market_precedent"):
                    elements.append(Paragraph(f"<b>Precedent:</b> {rm.get('market_precedent')}", body))
                elements.append(Paragraph("<b>Advantages:</b> " + ", ".join(rm.get("advantages", [])), body))
                elements.append(Paragraph("<b>Reasoning:</b> " + rm.get("reasoning", ""), body))
                elements.append(Spacer(1, 3 * mm))
            else: # Single line for the rest
                elements.append(Paragraph(f"<b>{rm.get('type', 'Model')}</b> ({rm.get('fit_score', '0')}/10) — Pricing: {rm.get('suggested_price_range', 'N/A')} — {rm.get('reasoning', '')}", body))
                elements.append(Spacer(1, 1 * mm))

    # --- FUNDING DATA ---
    funding_data = report.get("funding_data") or {}
    if funding_data:
        section_header("Funding & Investment Landscape")
        
        # Funding heading split into a large callout
        raise_amt = funding_data.get("recommended_raise")
        stage = funding_data.get("recommended_stage")
        if raise_amt or stage:
            elements.append(Spacer(1, 2 * mm))
            callout = Paragraph(f"<b>{raise_amt} · {stage}</b>", ParagraphStyle("callout", fontSize=18, fontName="Helvetica-Bold", textColor=VORA_PURPLE, alignment=TA_CENTER))
            elements.append(callout)
            elements.append(Spacer(1, 4 * mm))
            
            # rationale is in funding_landscape, but wait, maybe the recommended_raise is all we have. The rationale is the landscape text itself.
            
        uof = funding_data.get("use_of_funds")
        if uof:
            elements.append(Paragraph("<b>Use of Funds Breakdown:</b>", h2))
            elements.append(Paragraph("<i>(Note: Ranges are plotted using their midpoint)</i>", label_gray))
            elements.append(Spacer(1, 2 * mm))
            # Pie Chart for Use of Funds
            uof_labels = []
            uof_vals = []
            for item in uof:
                num = extract_numeric(item)
                if num and len(num) > 0:
                    midpoint = sum(num) / len(num)
                    if midpoint <= 100:  # Assuming percentage
                        uof_vals.append(midpoint)
                        
                        # Fix label: remove the (40%) part
                        label_clean = re.sub(r'\([0-9\.]+\s*%\)', '', item).strip()
                        if not label_clean:
                            label_clean = f"{midpoint}%"
                        
                        # Full names without truncation for legend
                        label_clean = re.sub(r'\([0-9\.]+\s*%\)', '', item).strip()
                        if not label_clean:
                            label_clean = f"{midpoint}%"
                        uof_labels.append(label_clean)
            
            if uof_vals and sum(uof_vals) > 0:
                assert 90 <= sum(uof_vals) <= 110, f"Use of Funds percentages must sum to ~100, got {sum(uof_vals)}"
                d4 = Drawing(400, 160)
                pie = Pie()
                pie.x = 20
                pie.y = 30
                pie.width = 100
                pie.height = 100
                pie.data = uof_vals
                
                colors = [VORA_PURPLE, VORA_BLUE, VORA_GREEN, VORA_ORANGE, VORA_RED]
                for i in range(len(uof_vals)):
                    pie.slices[i].fillColor = colors[i % len(colors)]
                    
                d4.add(pie)
                
                # Doughnut hole
                from reportlab.graphics.shapes import Circle
                hole = Circle(70, 80, 25)
                hole.fillColor = white
                hole.strokeColor = None
                d4.add(hole)
                
                # Legend
                from reportlab.graphics.charts.legends import Legend
                legend = Legend()
                legend.x = 140
                legend.y = 110
                legend.dx = 10
                legend.dy = 10
                legend.fontName = "Helvetica"
                legend.fontSize = 9
                legend.colorNamePairs = [(colors[i % len(colors)], f"{uof_labels[i]} ({uof_vals[i]:.0f}%)") for i in range(len(uof_vals))]
                d4.add(legend)
                
                elements.append(d4)
                elements.append(Spacer(1, 4 * mm))

        if funding_data.get("funding_landscape"):
            elements.append(Paragraph(funding_data.get("funding_landscape", ""), body))
        if funding_data.get("top_investors"):
            elements.append(Spacer(1, 2 * mm))
            elements.append(Paragraph("<b>Top Investors to Target:</b>", h2))
            for inv in funding_data.get("top_investors", []):
                elements.append(Paragraph(f"• <b>{inv.get('name', 'Investor')}</b>: {inv.get('focus', '')}", bullet))
        elements.append(Spacer(1, 3 * mm))

    # --- ACTION PLAN ---
    action_plan = report.get("action_plan") or []
    if action_plan:
        section_header("Action Plan")
        ap_elements = []
        for i, step in enumerate(action_plan, 1):
            clean_step = re.sub(r'^Step\s*\d+\s*:\s*', '', step, flags=re.IGNORECASE)
            dot = Paragraph("●", ParagraphStyle("dot", fontSize=14, textColor=VORA_PURPLE, alignment=TA_CENTER))
            step_tbl = Table([[dot, Paragraph(f"<b>Step {i}:</b> {clean_step}", body)]], colWidths=[10*mm, 158*mm])
            step_tbl.setStyle(TableStyle([
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("LINEBEFORE", (1, 0), (1, -1), 1, VORA_PURPLE),
                ("LEFTPADDING", (1, 0), (1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ]))
            ap_elements.append(step_tbl)
        elements.append(KeepTogether(ap_elements))

    # --- DATA PROVENANCE & CLAIMS VERIFICATION ---
    claims = report.get("claims") or []
    evidence = report.get("evidence") or []
    fin_val = report.get("financial_validation") or {}

    section_header("Data Provenance & Claims Verification")

    if not claims and not evidence and not fin_val:
        # Legacy report without structured verification data
        notice_tbl = Table([
            [Paragraph("<b>DATA PROVENANCE LIMITATION NOTICE</b>", h2)],
            [Paragraph(
                "This validation report was generated without structured data provenance or claim verification metadata. "
                "All market sizing metrics, financial projections, and competitor claims in this document represent unverified model estimates "
                "and should be corroborated with independent empirical research before making capital allocation decisions.",
                body
            )]
        ], colWidths=[170 * mm])
        notice_tbl.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, -1), HexColor("#FEF3C7")),
            ("BOX", (0, 0), (-1, -1), 1, VORA_ORANGE),
            ("TOPPADDING", (0, 0), (-1, -1), 8),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
            ("LEFTPADDING", (0, 0), (-1, -1), 10),
            ("RIGHTPADDING", (0, 0), (-1, -1), 10),
        ]))
        elements.append(notice_tbl)
        elements.append(Spacer(1, 4 * mm))
    else:
        # 1. Financial Validation & Mathematical Integrity
        if fin_val:
            is_math = fin_val.get("mathematically_valid", fin_val.get("is_valid", True))
            is_fact = fin_val.get("factually_verified", False)
            warnings = fin_val.get("warnings", [])

            math_txt = "<font color='#10B981'><b>Mathematically Valid</b> (TAM ≥ SAM ≥ SOM Ordering Consistent)</font>" if is_math else "<font color='#F43F5E'><b>Mathematically Inconsistent</b> (Ordering or Calculation Discrepancy)</font>"
            fact_txt = "<font color='#10B981'><b>Empirically Verified</b> (Supported by Primary Sources)</font>" if is_fact else "<font color='#F59E0B'><b>Factually Unverified</b> (Market Projections / Model Estimates)</font>"

            fin_rows = [
                [Paragraph("<b>Financial & Market Sizing Validation</b>", h2), Paragraph("", body)],
                [Paragraph("<b>Mathematical Ordering:</b>", body), Paragraph(math_txt, body)],
                [Paragraph("<b>Empirical Verification:</b>", body), Paragraph(fact_txt, body)],
            ]
            if warnings:
                warn_bullets = "<br/>".join([f"• <font color='#F43F5E'><b>{w}</b></font>" for w in warnings])
                fin_rows.append([Paragraph("<b>Validation Warnings:</b>", body), Paragraph(warn_bullets, body)])
            else:
                fin_rows.append([Paragraph("<b>Validation Warnings:</b>", body), Paragraph("<font color='#10B981'>None. Sizing metrics satisfy internal mathematical ordering constraints.</font>", body)])

            fin_tbl = Table(fin_rows, colWidths=[60 * mm, 110 * mm])
            fin_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#F3F4F6")),
                ("SPAN", (0, 0), (1, 0)),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E5E7EB")),
                ("TOPPADDING", (0, 0), (-1, -1), 5),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 5),
                ("LEFTPADDING", (0, 0), (-1, -1), 6),
                ("RIGHTPADDING", (0, 0), (-1, -1), 6),
            ]))
            elements.append(fin_tbl)
            elements.append(Spacer(1, 5 * mm))

        # 2. Key Empirical Claims Audit
        if claims:
            elements.append(Paragraph("<b>Empirical Claims Verification Status</b>", h2))
            claim_header = [
                Paragraph("<b>Claim / Metric</b>", h2),
                Paragraph("<b>Status</b>", h2),
                Paragraph("<b>Scope & Date</b>", h2),
                Paragraph("<b>Evidence & Notes</b>", h2),
            ]
            claim_rows = [claim_header]
            for c in claims[:12]:
                if not isinstance(c, dict):
                    continue
                st = (c.get("verification_status") or "unverified").lower()
                if st == "verified":
                    st_badge = "<font color='#10B981'><b>[VERIFIED]</b></font>"
                elif st == "partially_verified":
                    st_badge = "<font color='#3B82F6'><b>[PARTIALLY VERIFIED]</b></font>"
                elif st == "contradicted":
                    st_badge = "<font color='#F43F5E'><b>[CONTRADICTED]</b></font>"
                elif st == "assumption":
                    st_badge = "<font color='#6B7280'><b>[ASSUMPTION]</b></font>"
                else:
                    st_badge = "<font color='#F59E0B'><b>[UNVERIFIED]</b></font>"

                geo = c.get("geography") or "Unknown"
                dt = c.get("relevant_date") or "Unknown"
                scope_str = f"Geo: {geo}<br/>Year: {dt}"

                exp = c.get("explanation") or ""
                if not exp and c.get("evidence_ids"):
                    exp = f"Cited IDs: {', '.join(c.get('evidence_ids', []))}"
                elif not exp:
                    exp = "No supporting evidence found."

                claim_rows.append([
                    Paragraph(c.get("claim_text", "")[:120], body),
                    Paragraph(st_badge, body),
                    Paragraph(scope_str, body),
                    Paragraph(exp[:150], body),
                ])

            claims_tbl = Table(claim_rows, colWidths=[50 * mm, 42 * mm, 28 * mm, 50 * mm])
            claims_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#F3F4F6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E5E7EB")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]))
            elements.append(claims_tbl)
            elements.append(Spacer(1, 5 * mm))

        # 3. Sources & Cited Evidence Registry
        if evidence:
            elements.append(Paragraph("<b>Empirical Evidence & Sources Registry</b>", h2))
            ev_header = [
                Paragraph("<b>ID</b>", h2),
                Paragraph("<b>Source / Publisher</b>", h2),
                Paragraph("<b>Scope</b>", h2),
                Paragraph("<b>Title & URL</b>", h2),
            ]
            ev_rows = [ev_header]
            for ev in evidence[:10]:
                if not isinstance(ev, dict):
                    continue
                eid = ev.get("evidence_id") or "N/A"
                pub = ev.get("publisher") or ev.get("source") or "Web"
                scope = ev.get("target_country") or "Unknown"
                title_url = f"{ev.get('title', '')}<br/><font color='#6B7280' size='8'>{ev.get('url', '')[:50]}</font>"
                ev_rows.append([
                    Paragraph(f"<b>{eid}</b>", body),
                    Paragraph(pub, body),
                    Paragraph(scope, body),
                    Paragraph(title_url, body),
                ])
            ev_tbl = Table(ev_rows, colWidths=[30 * mm, 40 * mm, 30 * mm, 70 * mm])
            ev_tbl.setStyle(TableStyle([
                ("BACKGROUND", (0, 0), (-1, 0), HexColor("#F3F4F6")),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
                ("GRID", (0, 0), (-1, -1), 0.5, HexColor("#E5E7EB")),
                ("TOPPADDING", (0, 0), (-1, -1), 4),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
                ("LEFTPADDING", (0, 0), (-1, -1), 5),
                ("RIGHTPADDING", (0, 0), (-1, -1), 5),
            ]))
            elements.append(ev_tbl)
            elements.append(Spacer(1, 4 * mm))
        elif claims or fin_val:
            elements.append(Paragraph("<i>No external empirical evidence items were collected for this report.</i>", label_gray))
            elements.append(Spacer(1, 4 * mm))

    # --- NO FOOTER PAGE ---
    # We remove the End of Report page as requested
    
    def on_first_page(canvas, doc):
        canvas.saveState()
        canvas.setFillColor(VORA_PURPLE)
        canvas.rect(0, 0, doc.pagesize[0], doc.pagesize[1], fill=1, stroke=0)
        # Add VORA logo text in white
        canvas.setFillColor(white)
        canvas.setFont("Helvetica-Bold", 40)
        canvas.drawCentredString(doc.pagesize[0]/2, doc.pagesize[1] - 40*mm, "VORA")
        canvas.setFont("Helvetica", 14)
        canvas.drawCentredString(doc.pagesize[0]/2, doc.pagesize[1] - 50*mm, "AI Powered Startup Validation Report")
        canvas.restoreState()

    def on_later_pages(canvas, doc):
        canvas.saveState()
        # Footer
        canvas.setFillColor(VORA_GRAY)
        canvas.setFont("Helvetica", 9)
        canvas.drawString(20*mm, 15*mm, f"VORA Validation Report | {datetime.now().strftime('%b %Y')}")
        canvas.drawRightString(doc.pagesize[0] - 20*mm, 15*mm, f"Page {doc.page}")
        # Header (Thin purple bar)
        canvas.setFillColor(VORA_PURPLE)
        canvas.rect(0, doc.pagesize[1] - 5*mm, doc.pagesize[0], 5*mm, fill=1, stroke=0)
        canvas.restoreState()

    doc.build(elements, onFirstPage=on_first_page, onLaterPages=on_later_pages)
    return buffer.getvalue()
