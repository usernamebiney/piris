from __future__ import annotations

import asyncio
import time
import uuid
from datetime import datetime, timezone

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from .config import settings
from .correlation import compute_scores, correlate_evidence
from .models import (
    InvestigationReport,
    ScanCreateRequest,
    ScanStateResponse,
    ScanStatus,
)
from .policy import analyze_privacy_policy
from .scanner import run_technical_scan
from .security import SSRFError, normalize_and_validate_url
from .storage import ScanStore

app = FastAPI(
    title="PIRIS — Privacy Investigation & Risk Intelligence System",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS if settings.CORS_ORIGINS != ["*"] else ["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

store = ScanStore()
scan_semaphore = asyncio.Semaphore(settings.MAX_CONCURRENT_SCANS)


async def _execute_scan(scan_id: str, normalized_url: str) -> None:
    started = time.monotonic()
    state = store.get(scan_id)
    if not state:
        return

    async def update_progress(step: str, pct: int, completed: str | None = None) -> None:
        state.status = ScanStatus.RUNNING
        state.current_step = step
        state.progress_pct = pct
        if completed and completed not in state.steps_completed:
            state.steps_completed.append(completed)
        store.save(state)

    try:
        async with scan_semaphore:
            await update_progress("Validating target & launching isolated Chromium...", 15, "URL & SSRF security check passed")

            async def run_pipeline():
                tech_task = asyncio.create_task(run_technical_scan(normalized_url, update_progress))
                policy_task = asyncio.create_task(analyze_privacy_policy(normalized_url))
                technical = await tech_task
                await update_progress("Extracting & analyzing privacy policy with AI...", 72, "Browser behaviour & consent inspection complete")
                policy = await policy_task
                await update_progress("Correlating evidence & computing risk scores...", 90, "Privacy policy analysis complete")
                return technical, policy

            technical, policy = await asyncio.wait_for(
                run_pipeline(), timeout=settings.SCAN_TIMEOUT_SEC
            )

            correlations, concerns, positives, limitations = correlate_evidence(technical, policy)
            scores = compute_scores(technical, policy, correlations)
            duration = round(time.monotonic() - started, 2)

            report = InvestigationReport(
                scan_id=scan_id,
                target_url=normalized_url,
                scanned_at=datetime.now(timezone.utc).isoformat(),
                duration_seconds=duration,
                scores=scores,
                technical=technical,
                policy=policy,
                correlations=correlations,
                key_concerns=concerns,
                positive_findings=positives,
                limitations=limitations,
            )

            state.status = ScanStatus.COMPLETED
            state.progress_pct = 100
            state.current_step = "Investigation complete"
            if "Evidence correlation & scoring complete" not in state.steps_completed:
                state.steps_completed.append("Evidence correlation & scoring complete")
            state.report = report
            store.save(state)
    except asyncio.TimeoutError:
        state.status = ScanStatus.FAILED
        state.error = f"Investigation timed out after {settings.SCAN_TIMEOUT_SEC}s."
        state.current_step = "Timed out"
        store.save(state)
    except Exception as exc:
        state.status = ScanStatus.FAILED
        state.error = f"Investigation failed: {str(exc)[:240]}"
        state.current_step = "Failed"
        store.save(state)


@app.get("/api/health")
async def health():
    return {
        "status": "ok",
        "service": "PIRIS Backend",
        "gemini_configured": bool(settings.GEMINI_API_KEY),
    }


@app.post("/api/scans", response_model=ScanStateResponse)
async def create_scan(req: ScanCreateRequest):
    try:
        normalized_url = normalize_and_validate_url(req.url)
    except SSRFError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    scan_id = uuid.uuid4().hex[:12].upper()
    state = ScanStateResponse(
        scan_id=scan_id,
        target_url=normalized_url,
        status=ScanStatus.QUEUED,
        progress_pct=5,
        current_step="Queued for isolated browser investigation...",
    )
    store.save(state)
    asyncio.create_task(_execute_scan(scan_id, normalized_url))
    return state


@app.get("/api/scans/{scan_id}", response_model=ScanStateResponse)
async def get_scan(scan_id: str):
    state = store.get(scan_id.upper())
    if not state:
        raise HTTPException(status_code=404, detail="Scan ID not found.")
    return state


@app.get("/api/scans")
async def list_scans():
    return {"scans": store.list_recent(limit=10)}
