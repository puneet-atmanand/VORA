"""
Quick smoke-test for VORA email notifications.
Run from backend/ directory:  python test_email.py
"""
import sys, asyncio
from pathlib import Path

# Make sure imports resolve from backend/
sys.path.insert(0, str(Path(__file__).parent))

async def main():
    from config import settings
    print(f"[config] RESEND_API_KEY loaded: {bool(settings.resend_api_key and settings.resend_api_key != 'your_resend_api_key')}")
    print(f"[config] Key prefix: {settings.resend_api_key[:8]}...")

    from utils.email import send_report_ready_email, send_welcome_email

    # ── Resend free tier only allows sending to the account owner's email ──
    # Change this to YOUR email address registered on resend.com
    TEST_EMAIL = "atmananditi50@gmail.com"   # ← update if different
    print("\nSending test emails to: " + TEST_EMAIL)

    print("\n[1/2] Sending welcome email...")
    ok = await send_welcome_email(
        to_email=TEST_EMAIL,
        user_name="Puneet Atmanand",
    )
    print("  -> " + ("OK: Sent!" if ok else "FAIL (check logs above)"))

    print("\n[2/2] Sending report-ready email...")
    ok = await send_report_ready_email(
        to_email=TEST_EMAIL,
        user_name="Puneet Atmanand",
        startup_name="EduLens AI",
        score=78,
        verdict="Strong",
        report_url="http://localhost:3001/dashboard/reports/test-123",
    )
    print("  -> " + ("OK: Sent!" if ok else "FAIL (check logs above)"))

    print("\nDone. Check your inbox (and spam folder).")

if __name__ == "__main__":
    asyncio.run(main())
