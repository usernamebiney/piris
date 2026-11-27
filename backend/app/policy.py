from __future__ import annotations

import io
import json
import re
from urllib.parse import urljoin, urlparse
import httpx
from bs4 import BeautifulSoup
from pypdf import PdfReader
from google import genai
from google.genai import types

from .config import settings
from .models import PolicyAnalysis, PolicyExcerpt
from .security import is_safe_subrequest_url

COMMON_POLICY_PATHS = [
    "/privacy-policy",
    "/privacy",
    "/legal/privacy-policy",
    "/legal/privacy",
    "/policies/privacy-policy",
    "/privacy-notice",
]

HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/pdf;q=0.9,*/*;q=0.8",
}


async def _fetch_url(client: httpx.AsyncClient, url: str) -> httpx.Response | None:
    if not is_safe_subrequest_url(url):
        return None
    try:
        resp = await client.get(url, follow_redirects=True, timeout=15.0)
        if resp.status_code == 200 and is_safe_subrequest_url(str(resp.url)):
            return resp
    except Exception:
        return None
    return None


def _extract_text_from_html(html: str) -> str:
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg", "nav", "footer"]):
        tag.decompose()
    text = soup.get_text(separator="\n")
    lines = [re.sub(r"\s+", " ", line).strip() for line in text.splitlines()]
    cleaned = "\n".join(line for line in lines if len(line) > 20)
    return cleaned[:28000]


def _extract_text_from_pdf(content: bytes) -> str:
    reader = PdfReader(io.BytesIO(content))
    pages = [page.extract_text() or "" for page in reader.pages[:15]]
    return "\n".join(pages)[:28000]


async def discover_and_extract_policy(target_url: str) -> tuple[str | None, str | None, str]:
    """Return (policy_url, extraction_method, policy_text)."""
    async with httpx.AsyncClient(headers=HEADERS) as client:
        # 1. Inspect homepage links for 'privacy'
        home_resp = await _fetch_url(client, target_url)
        candidate_urls: list[str] = []
        if home_resp and "text/html" in home_resp.headers.get("content-type", ""):
            soup = BeautifulSoup(home_resp.text, "lxml")
            for a in soup.find_all("a", href=True):
                href = a["href"].strip()
                label = (a.get_text() or "").lower()
                if "privacy" in href.lower() or "privacy" in label:
                    abs_url = urljoin(str(home_resp.url), href)
                    if abs_url not in candidate_urls:
                        candidate_urls.append(abs_url)

        parsed = urlparse(target_url)
        base = f"{parsed.scheme}://{parsed.netloc}"
        for path in COMMON_POLICY_PATHS:
            u = urljoin(base, path)
            if u not in candidate_urls:
                candidate_urls.append(u)

        for cand in candidate_urls[:8]:
            resp = await _fetch_url(client, cand)
            if not resp:
                continue
            ctype = resp.headers.get("content-type", "").lower()
            if "application/pdf" in ctype or str(resp.url).lower().endswith(".pdf"):
                text = _extract_text_from_pdf(resp.content)
                if len(text) > 300:
                    return str(resp.url), "PDF (pypdf)", text
            elif "text/html" in ctype or "text/plain" in ctype:
                text = _extract_text_from_html(resp.text)
                if len(text) > 300 and ("privacy" in text.lower() or "data" in text.lower() or "cookie" in text.lower()):
                    return str(resp.url), "HTML (BeautifulSoup)", text

    return None, None, ""


def _heuristic_policy_fallback(policy_url: str, method: str, text: str, note: str) -> PolicyAnalysis:
    lower = text.lower()
    collected = []
    for kw, label in [
        ("ip address", "IP address / network metadata"),
        ("cookie", "Cookies and browser identifiers"),
        ("email", "Email address / contact details"),
        ("device", "Device & browser characteristics"),
        ("location", "Location / geolocation data"),
    ]:
        if kw in lower:
            collected.append(label)

    rights = []
    for kw, label in [
        ("delete", "Right to deletion"),
        ("opt out", "Right to opt-out"),
        ("access", "Right to access"),
        ("gdpr", "GDPR rights referenced"),
        ("ccpa", "CCPA/CPRA rights referenced"),
    ]:
        if kw in lower:
            rights.append(label)

    missing = []
    if "retention" not in lower and "how long" not in lower:
        missing.append("Data retention period is not clearly stated.")
    if "third part" not in lower and "partners" not in lower:
        missing.append("Third-party sharing details were not clearly detected.")

    return PolicyAnalysis(
        policy_found=True,
        policy_url=policy_url,
        extraction_method=method,
        ai_used=False,
        ai_note=note,
        declared_data_collected=collected,
        declared_tracking_tech=["Cookies / similar technologies"] if "cookie" in lower else [],
        declared_third_party_sharing=["Third-party partners / service providers"] if "third part" in lower else [],
        declared_retention="Mentioned in policy text" if "retention" in lower or "how long" in lower else None,
        declared_consent_practices="Consent / cookie preferences mentioned" if "consent" in lower else None,
        declared_user_rights=rights,
        vague_or_missing_disclosures=missing,
        excerpts=[
            PolicyExcerpt(
                topic="Policy Text Sample",
                finding="Extracted policy text (keyword fallback used).",
                excerpt=text[:400].strip() + "...",
                concern_level="info",
            )
        ],
    )


async def analyze_privacy_policy(target_url: str) -> PolicyAnalysis:
    policy_url, method, text = await discover_and_extract_policy(target_url)
    if not policy_url or not text:
        return PolicyAnalysis(
            policy_found=False,
            ai_used=False,
            ai_note="No accessible privacy policy page was discovered on standard paths or homepage links.",
            vague_or_missing_disclosures=[
                "Privacy policy could not be located automatically on the homepage or standard /privacy paths."
            ],
        )

    if not settings.GEMINI_API_KEY:
        return _heuristic_policy_fallback(
            policy_url, method or "HTML", text, "GEMINI_API_KEY not configured; used keyword fallback."
        )

    prompt = f"""You are a privacy compliance analyst for PIRIS (Privacy Investigation & Risk Intelligence System).
Analyze ONLY the following privacy policy text extracted from {policy_url}.
Do NOT invent facts not present in the text. Every excerpt MUST be a verbatim quote from the text (1-2 sentences).

Return strict JSON matching this schema:
{{
  "declared_data_collected": ["string"],
  "declared_tracking_tech": ["string"],
  "declared_third_party_sharing": ["string"],
  "declared_retention": "string or null",
  "declared_consent_practices": "string or null",
  "declared_user_rights": ["string"],
  "vague_or_missing_disclosures": ["string"],
  "concerning_clauses": ["string"],
  "excerpts": [
    {{
      "topic": "Data Collection | Tracking | Third-Party Sharing | Retention | Consent | User Rights",
      "finding": "concise plain-English takeaway",
      "excerpt": "verbatim quote from policy text",
      "concern_level": "info | positive | warning | high"
    }}
  ]
}}

PRIVACY POLICY TEXT:
{text[:22000]}
"""

    try:
        client = genai.Client(api_key=settings.GEMINI_API_KEY)
        response = client.models.generate_content(
            model=settings.GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
                temperature=0.1,
            ),
        )
        data = json.loads(response.text)
        excerpts = [PolicyExcerpt(**ex) for ex in data.get("excerpts", [])[:8]]
        return PolicyAnalysis(
            policy_found=True,
            policy_url=policy_url,
            extraction_method=method,
            ai_used=True,
            declared_data_collected=data.get("declared_data_collected", [])[:12],
            declared_tracking_tech=data.get("declared_tracking_tech", [])[:10],
            declared_third_party_sharing=data.get("declared_third_party_sharing", [])[:10],
            declared_retention=data.get("declared_retention"),
            declared_consent_practices=data.get("declared_consent_practices"),
            declared_user_rights=data.get("declared_user_rights", [])[:10],
            vague_or_missing_disclosures=data.get("vague_or_missing_disclosures", [])[:8],
            concerning_clauses=data.get("concerning_clauses", [])[:8],
            excerpts=excerpts,
        )
    except Exception as exc:
        return _heuristic_policy_fallback(
            policy_url,
            method or "HTML",
            text,
            f"Gemini API call failed ({str(exc)[:140]}); used keyword fallback.",
        )
