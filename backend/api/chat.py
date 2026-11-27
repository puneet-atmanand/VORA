import logging
import json
from fastapi import APIRouter, HTTPException, Depends
from pydantic import BaseModel
import google.generativeai as genai
from google.api_core.exceptions import ResourceExhausted, ServiceUnavailable

from config import settings
from database.mongodb_client import reports_col
from api.auth import get_current_user

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/api/reports", tags=["chat"])

class ChatRequest(BaseModel):
    message: str

class ChatResponse(BaseModel):
    reply: str

def _configure_gemini():
    """Ensure Gemini is configured."""
    genai.configure(api_key=settings.google_api_key)

@router.post("/{report_id}/chat", response_model=ChatResponse)
async def ask_vora_chatbot(
    report_id: str,
    data: ChatRequest,
    current_user: dict = Depends(get_current_user)
):
    """
    Session-only chat endpoint. Uses the report data as context to answer user queries.
    Each question is completely independent (no memory of past questions in backend).
    """
    try:
        if not settings.google_api_key or settings.google_api_key.startswith("your_"):
            raise HTTPException(status_code=500, detail="Gemini API key not configured")

        rep_col = reports_col()
        report = await rep_col.find_one({"id": report_id})
        
        if not report:
            raise HTTPException(status_code=404, detail="Report not found")
        
        # Verify ownership (assuming only creator can chat, or perhaps allow shared? We'll match get_report logic)
        # get_report requires user_id == current_user["sub"]
        if report.get("user_id") != current_user["sub"]:
            raise HTTPException(status_code=403, detail="Not authorized to chat with this report")

        # Prepare context by removing noisy/internal fields to save tokens
        clean_report = {**report}
        clean_report.pop("_id", None)
        clean_report.pop("user_id", None)
        clean_report.pop("project_id", None)
        
        report_json = json.dumps(clean_report, indent=2)
        
        # Prompt structure
        prompt = f"""
You are VORA, an expert AI startup advisor.
You are chatting with a founder about their startup validation report.
Use the following report data as your ONLY context to answer their question.
Keep your answer clear, actionable, concise, and professional. Use markdown for formatting. 
Be encouraging but realistic.

--- STARTUP REPORT DATA ---
{report_json[:20000]}

--- USER QUESTION ---
{data.message}
"""
        
        _configure_gemini()
        model = genai.GenerativeModel(
            model_name=settings.gemini_model,
            system_instruction="You are VORA, a professional AI startup analyst and advisor.",
            generation_config=genai.GenerationConfig(temperature=0.7)
        )

        response = await model.generate_content_async(prompt)
        
        return ChatResponse(reply=response.text)

    except (ResourceExhausted, ServiceUnavailable) as e:
        logger.error(f"Chat error: {type(e).__name__} API limitations.")
        raise HTTPException(status_code=429, detail="AI service quota exceeded. Please try again later.")
    except Exception as e:
        logger.error(f"Chat error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail="Failed to generate answer")
