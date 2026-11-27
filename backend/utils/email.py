"""
VORA Email Notifications — powered by Resend SDK.

Two email types:
  1. send_report_ready_email  → triggered when the 9-agent pipeline finishes
  2. send_welcome_email       → triggered on new user registration
"""
import logging
from typing import Optional

logger = logging.getLogger(__name__)


def _get_resend():
    """Lazy-import resend so the backend still boots if the package is missing."""
    try:
        import resend  # type: ignore
        return resend
    except ImportError:
        logger.warning("resend package not installed — email notifications disabled.")
        return None


def _get_api_key() -> Optional[str]:
    from config import settings
    key = getattr(settings, "resend_api_key", "")
    return key if key and key != "your_resend_api_key" else None


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

_BRAND_COLOR = "#6366f1"   # VORA indigo
_BG_COLOR = "#0f0f23"
_CARD_BG = "#1a1a3e"
_TEXT = "#e2e8f0"
_MUTED = "#94a3b8"


def _verdict_badge(verdict: str) -> str:
    colors = {
        "Strong": ("#10b981", "#052e16"),
        "Promising": ("#6366f1", "#1e1b4b"),
        "Potential": ("#f59e0b", "#451a03"),
        "Weak": ("#ef4444", "#450a0a"),
    }
    fg, bg = colors.get(verdict, ("#6366f1", "#1e1b4b"))
    return (
        f'<span style="background:{bg};color:{fg};padding:4px 14px;'
        f'border-radius:9999px;font-size:13px;font-weight:700;'
        f'border:1px solid {fg};">{verdict}</span>'
    )


def _score_bar(score: int) -> str:
    pct = min(max(score, 0), 100)
    color = "#10b981" if pct >= 70 else "#f59e0b" if pct >= 45 else "#ef4444"
    return f"""
    <div style="background:#1e293b;border-radius:9999px;height:12px;width:100%;margin:8px 0;">
      <div style="background:linear-gradient(90deg,{color},{color}cc);
                  height:12px;border-radius:9999px;width:{pct}%;
                  transition:width 0.4s ease;"></div>
    </div>
    <p style="margin:0;font-size:13px;color:{_MUTED};">{pct} / 100</p>
    """


def _base_html(title: str, body: str) -> str:
    return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width,initial-scale=1.0"/>
  <title>{title}</title>
</head>
<body style="margin:0;padding:0;background:{_BG_COLOR};font-family:'Segoe UI',Arial,sans-serif;">
  <table width="100%" cellpadding="0" cellspacing="0"
         style="background:{_BG_COLOR};padding:40px 0;">
    <tr><td align="center">
      <table width="600" cellpadding="0" cellspacing="0"
             style="max-width:600px;width:100%;">

        <!-- HEADER -->
        <tr>
          <td style="background:linear-gradient(135deg,#1e1b4b 0%,#0f0f23 100%);
                     padding:32px 40px;border-radius:16px 16px 0 0;
                     border-bottom:2px solid {_BRAND_COLOR};">
            <table width="100%" cellpadding="0" cellspacing="0">
              <tr>
                <td>
                  <span style="font-size:26px;font-weight:800;
                               background:linear-gradient(135deg,#a5b4fc,{_BRAND_COLOR});
                               -webkit-background-clip:text;color:{_BRAND_COLOR};">
                    ⚡ VORA
                  </span>
                  <span style="font-size:11px;color:{_MUTED};
                               margin-left:10px;letter-spacing:2px;text-transform:uppercase;">
                    AI Validation Platform
                  </span>
                </td>
              </tr>
            </table>
          </td>
        </tr>

        <!-- BODY -->
        <tr>
          <td style="background:{_CARD_BG};padding:36px 40px;">
            {body}
          </td>
        </tr>

        <!-- FOOTER -->
        <tr>
          <td style="background:#0a0a1a;padding:20px 40px;
                     border-radius:0 0 16px 16px;text-align:center;">
            <p style="margin:0;font-size:12px;color:{_MUTED};">
              © 2025 VORA AI Platform &nbsp;·&nbsp;
              <a href="#" style="color:{_BRAND_COLOR};text-decoration:none;">Unsubscribe</a>
            </p>
          </td>
        </tr>

      </table>
    </td></tr>
  </table>
</body>
</html>"""


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

async def send_report_ready_email(
    to_email: str,
    user_name: str,
    startup_name: str,
    score: int,
    verdict: str,
    report_url: str,
) -> bool:
    """
    Send a 'Your VORA report is ready' email after the pipeline completes.
    Returns True on success, False on any failure (never raises).
    """
    resend = _get_resend()
    api_key = _get_api_key()
    if not resend or not api_key:
        logger.info("Email skipped — Resend not configured.")
        return False

    resend.api_key = api_key
    greeting = user_name.split()[0] if user_name else "Founder"

    body = f"""
    <h1 style="margin:0 0 8px;font-size:24px;font-weight:700;color:{_TEXT};">
      Your report is ready 🎉
    </h1>
    <p style="margin:0 0 28px;font-size:15px;color:{_MUTED};">
      Hi {greeting}, VORA has finished analysing <strong style="color:{_TEXT};">{startup_name}</strong>.
      Here's a quick snapshot:
    </p>

    <!-- Score card -->
    <div style="background:#0f172a;border:1px solid #334155;border-radius:12px;padding:24px;margin-bottom:28px;">
      <table width="100%" cellpadding="0" cellspacing="0">
        <tr>
          <td>
            <p style="margin:0 0 4px;font-size:12px;color:{_MUTED};text-transform:uppercase;letter-spacing:1px;">
              Overall Score
            </p>
            {_score_bar(score)}
          </td>
          <td align="right" style="vertical-align:top;">
            {_verdict_badge(verdict)}
          </td>
        </tr>
      </table>
    </div>

    <!-- CTA -->
    <div style="text-align:center;margin-bottom:28px;">
      <a href="{report_url}"
         style="display:inline-block;background:linear-gradient(135deg,{_BRAND_COLOR},{_BRAND_COLOR}cc);
                color:#fff;text-decoration:none;font-weight:700;font-size:15px;
                padding:14px 36px;border-radius:10px;letter-spacing:0.5px;">
        View Full Report →
      </a>
    </div>

    <hr style="border:none;border-top:1px solid #1e293b;margin:0 0 20px;"/>
    <p style="margin:0;font-size:13px;color:{_MUTED};">
      Your report includes a market analysis, competitor radar, SWOT breakdown,
      revenue models, risk flags, and an investor-grade PDF — all powered by VORA's
      9-agent AI pipeline.
    </p>
    """

    try:
        params = {
            "from": "VORA AI <onboarding@resend.dev>",
            "to": [to_email],
            "subject": f"✅ Your VORA report for {startup_name} is ready!",
            "html": _base_html(f"VORA Report — {startup_name}", body),
        }
        resend.Emails.send(params)
        logger.info(f"Report-ready email sent to {to_email} for {startup_name}")
        return True
    except Exception as e:
        logger.error(f"Failed to send report-ready email to {to_email}: {e}")
        return False


async def send_welcome_email(
    to_email: str,
    user_name: str,
) -> bool:
    """
    Send a welcome email immediately after registration.
    Returns True on success, False on any failure (never raises).
    """
    resend = _get_resend()
    api_key = _get_api_key()
    if not resend or not api_key:
        logger.info("Email skipped — Resend not configured.")
        return False

    resend.api_key = api_key
    greeting = user_name.split()[0] if user_name else "Founder"

    body = f"""
    <h1 style="margin:0 0 8px;font-size:24px;font-weight:700;color:{_TEXT};">
      Welcome to VORA ⚡
    </h1>
    <p style="margin:0 0 24px;font-size:15px;color:{_MUTED};">
      Hi {greeting}! You're all set. VORA's 9-agent AI pipeline is ready to
      validate your startup idea in minutes — with real market data, competitor
      intelligence, SWOT analysis, and an investor-grade report.
    </p>

    <!-- Feature grid -->
    <table width="100%" cellpadding="0" cellspacing="0" style="margin-bottom:28px;">
      <tr>
        <td width="50%" style="padding:0 8px 12px 0;vertical-align:top;">
          <div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:16px;">
            <p style="margin:0 0 6px;font-size:18px;">🌐</p>
            <p style="margin:0 0 4px;font-size:13px;font-weight:700;color:{_TEXT};">Live Market Data</p>
            <p style="margin:0;font-size:12px;color:{_MUTED};">Real TAM/SAM/SOM pulled from the web</p>
          </div>
        </td>
        <td width="50%" style="padding:0 0 12px 8px;vertical-align:top;">
          <div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:16px;">
            <p style="margin:0 0 6px;font-size:18px;">🏆</p>
            <p style="margin:0 0 4px;font-size:13px;font-weight:700;color:{_TEXT};">Competitor Radar</p>
            <p style="margin:0;font-size:12px;color:{_MUTED};">AI-mapped competitive landscape</p>
          </div>
        </td>
      </tr>
      <tr>
        <td width="50%" style="padding:0 8px 0 0;vertical-align:top;">
          <div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:16px;">
            <p style="margin:0 0 6px;font-size:18px;">📊</p>
            <p style="margin:0 0 4px;font-size:13px;font-weight:700;color:{_TEXT};">Investor-Grade PDF</p>
            <p style="margin:0;font-size:12px;color:{_MUTED};">Download & share instantly</p>
          </div>
        </td>
        <td width="50%" style="padding:0 0 0 8px;vertical-align:top;">
          <div style="background:#0f172a;border:1px solid #1e293b;border-radius:10px;padding:16px;">
            <p style="margin:0 0 6px;font-size:18px;">💡</p>
            <p style="margin:0 0 4px;font-size:13px;font-weight:700;color:{_TEXT};">Score Explainability</p>
            <p style="margin:0;font-size:12px;color:{_MUTED};">AI reasoning behind every dimension</p>
          </div>
        </td>
      </tr>
    </table>

    <!-- CTA -->
    <div style="text-align:center;margin-bottom:28px;">
      <a href="http://localhost:3001/dashboard/validate"
         style="display:inline-block;background:linear-gradient(135deg,{_BRAND_COLOR},{_BRAND_COLOR}cc);
                color:#fff;text-decoration:none;font-weight:700;font-size:15px;
                padding:14px 36px;border-radius:10px;letter-spacing:0.5px;">
        Validate Your First Idea →
      </a>
    </div>

    <hr style="border:none;border-top:1px solid #1e293b;margin:0 0 20px;"/>
    <p style="margin:0;font-size:13px;color:{_MUTED};">
      Have questions? Reply to this email — we read everything.
    </p>
    """

    try:
        params = {
            "from": "VORA AI <onboarding@resend.dev>",
            "to": [to_email],
            "subject": "⚡ Welcome to VORA — your AI startup co-pilot",
            "html": _base_html("Welcome to VORA", body),
        }
        resend.Emails.send(params)
        logger.info(f"Welcome email sent to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send welcome email to {to_email}: {e}")
        return False


async def send_password_reset_email(to_email: str, reset_link: str) -> bool:
    """
    Send a password reset email with a secure token link.
    """
    resend = _get_resend()
    api_key = _get_api_key()
    if not resend or not api_key:
        logger.info("Email skipped — Resend not configured.")
        return False

    resend.api_key = api_key

    body = f"""
    <h1 style="margin:0 0 8px;font-size:24px;font-weight:700;color:{_TEXT};">
      Reset your password
    </h1>
    <p style="margin:0 0 24px;font-size:15px;color:{_MUTED};">
      Someone recently requested a password change for your VORA account. 
      If this was you, you can set a new password here:
    </p>

    <div style="text-align:center;margin-bottom:28px;">
      <a href="{reset_link}"
         style="display:inline-block;background:linear-gradient(135deg,{_BRAND_COLOR},{_BRAND_COLOR}cc);
                color:#fff;text-decoration:none;font-weight:700;font-size:15px;
                padding:14px 36px;border-radius:10px;letter-spacing:0.5px;">
        Reset Password
      </a>
    </div>

    <hr style="border:none;border-top:1px solid #1e293b;margin:0 0 20px;"/>
    <p style="margin:0;font-size:13px;color:{_MUTED};">
      If you did not request this password reset, please ignore this email or contact support if you have concerns. This link will expire in 15 minutes.
    </p>
    """

    try:
        params = {
            "from": "VORA Security <onboarding@resend.dev>",
            "to": [to_email],
            "subject": "🔒 VORA Password Reset Request",
            "html": _base_html("Password Reset Request", body),
        }
        resend.Emails.send(params)
        logger.info(f"Password reset email sent to {to_email}")
        return True
    except Exception as e:
        logger.error(f"Failed to send password reset email to {to_email}: {e}")
        return False
