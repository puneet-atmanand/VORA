"""
PDF download routes — now using MongoDB (Motor) instead of Supabase.
"""
import logging
from fastapi import APIRouter, HTTPException, Depends
from fastapi.responses import Response
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

from database.mongodb_client import reports_col, share_links_col
from services.pdf_generator import generate_pdf_report
from services.pitch_deck_generator import generate_pitch_deck_pptx
from utils.jwt_utils import decode_token

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api", tags=["pdf"])
security = HTTPBearer()


def get_current_user(credentials: HTTPAuthorizationCredentials = Depends(security)):
    payload = decode_token(credentials.credentials)
    if not payload or payload.get("type") != "access":
        raise HTTPException(status_code=401, detail="Unauthorized")
    return payload


@router.get("/reports/{report_id}/pdf")
async def download_pdf(report_id: str, current_user: dict = Depends(get_current_user)):
    """Generate and download a PDF report for the authenticated user."""
    try:
        rep_col = reports_col()
        row = await rep_col.find_one({"id": report_id, "user_id": current_user["sub"]})
        if not row:
            raise HTTPException(status_code=404, detail="Report not found")

        row.pop("_id", None)  # Remove MongoDB internal field

        pdf_bytes = generate_pdf_report(row)
        filename = f"VORA_Report_{row.get('startup_name', 'report').replace(' ', '_')}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"PDF generation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate PDF")


@router.get("/reports/{report_id}/pitch-deck")
async def download_pitch_deck(report_id: str, current_user: dict = Depends(get_current_user)):
    """Generate and download a PDF Pitch Deck for the authenticated user."""
    try:
        rep_col = reports_col()
        row = await rep_col.find_one({"id": report_id, "user_id": current_user["sub"]})
        if not row:
            raise HTTPException(status_code=404, detail="Report not found")

        row.pop("_id", None)  # Remove MongoDB internal field
        
        if not row.get("pitch_deck_data"):
             raise HTTPException(status_code=404, detail="Pitch Deck not generated for this report.")

        pdf_bytes = generate_pitch_deck_pptx(row)
        filename = f"VORA_Pitch_Deck_{row.get('startup_name', 'startup').replace(' ', '_')}.pptx"

        return Response(
            content=pdf_bytes,
            media_type="application/vnd.openxmlformats-officedocument.presentationml.presentation",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Pitch Deck generation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate Pitch Deck")



@router.get("/share/{slug}/pdf")
async def download_shared_pdf(slug: str):
    """Download PDF for a publicly shared report (no auth required)."""
    try:
        sl_col = share_links_col()
        rep_col = reports_col()

        link = await sl_col.find_one({"slug": slug, "is_public": True})
        if not link:
            raise HTTPException(status_code=404, detail="Share link not found or expired")

        report_id = link["report_id"]
        row = await rep_col.find_one({"id": report_id})
        if not row:
            raise HTTPException(status_code=404, detail="Report not found")

        row.pop("_id", None)

        pdf_bytes = generate_pdf_report(row)
        filename = f"VORA_Report_{row.get('startup_name', 'report').replace(' ', '_')}.pdf"

        return Response(
            content=pdf_bytes,
            media_type="application/pdf",
            headers={"Content-Disposition": f'attachment; filename="{filename}"'}
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Shared PDF generation error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate PDF")
