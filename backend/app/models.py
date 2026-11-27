from __future__ import annotations
from enum import Enum
from typing import Any, Optional
from pydantic import BaseModel, Field


class ScanStatus(str, Enum):
    QUEUED = "queued"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class ScanCreateRequest(BaseModel):
    url: str = Field(..., min_length=3, max_length=2048)


class CookieRecord(BaseModel):
    name: str
    domain: str
    path: str = "/"
    secure: bool = False
    http_only: bool = False
    same_site: Optional[str] = None
    expires: Optional[float] = None
    is_persistent: bool = False
    is_third_party: bool = False
    category: str = "Unknown"


class ThirdPartyRequestRecord(BaseModel):
    url: str
    domain: str
    resource_type: str
    initiator: Optional[str] = None
    tracker_name: Optional[str] = None
    tracker_category: Optional[str] = None
    has_query_params: bool = False
    query_param_keys: list[str] = Field(default_factory=list)
    sent_cookie_header: bool = False


class FingerprintingIndicator(BaseModel):
    technique: str
    api: str
    count: int
    severity: str
    explanation: str


class ConsentComparison(BaseModel):
    banner_detected: bool = False
    banner_provider_or_text: Optional[str] = None
    reject_tested: bool = False
    accept_tested: bool = False
    pre_consent_cookies: int = 0
    pre_consent_trackers: int = 0
    post_reject_cookies: Optional[int] = None
    post_reject_trackers: Optional[int] = None
    post_accept_cookies: Optional[int] = None
    post_accept_trackers: Optional[int] = None
    notes: str = ""


class TechnicalObservation(BaseModel):
    final_url: str
    page_title: str = ""
    cookies: list[CookieRecord] = Field(default_factory=list)
    local_storage_keys: list[str] = Field(default_factory=list)
    session_storage_keys: list[str] = Field(default_factory=list)
    third_party_requests: list[ThirdPartyRequestRecord] = Field(default_factory=list)
    third_party_domains: list[str] = Field(default_factory=list)
    tracking_domains: list[str] = Field(default_factory=list)
    detected_services: list[dict[str, str]] = Field(default_factory=list)
    fingerprinting_indicators: list[FingerprintingIndicator] = Field(default_factory=list)
    consent_comparison: ConsentComparison = Field(default_factory=ConsentComparison)
    scan_warnings: list[str] = Field(default_factory=list)


class PolicyExcerpt(BaseModel):
    topic: str
    finding: str
    excerpt: str
    concern_level: str = "info"  # info | positive | warning | high


class PolicyAnalysis(BaseModel):
    policy_found: bool = False
    policy_url: Optional[str] = None
    extraction_method: Optional[str] = None
    ai_used: bool = False
    ai_note: Optional[str] = None
    declared_data_collected: list[str] = Field(default_factory=list)
    declared_tracking_tech: list[str] = Field(default_factory=list)
    declared_third_party_sharing: list[str] = Field(default_factory=list)
    declared_retention: Optional[str] = None
    declared_consent_practices: Optional[str] = None
    declared_user_rights: list[str] = Field(default_factory=list)
    vague_or_missing_disclosures: list[str] = Field(default_factory=list)
    concerning_clauses: list[str] = Field(default_factory=list)
    excerpts: list[PolicyExcerpt] = Field(default_factory=list)


class CorrelatedFinding(BaseModel):
    id: str
    category: str  # agreement | discrepancy | missing_disclosure | inconclusive
    title: str
    evidence: str
    explanation: str
    confidence: str  # High | Medium | Low


class ScoreBreakdown(BaseModel):
    overall_risk_score: int
    risk_rating: str  # Low | Moderate | High | Very High
    tracking_intensity_score: int
    privacy_transparency_score: int
    methodology_notes: list[str] = Field(default_factory=list)


class InvestigationReport(BaseModel):
    scan_id: str
    target_url: str
    scanned_at: str
    duration_seconds: float
    scores: ScoreBreakdown
    technical: TechnicalObservation
    policy: PolicyAnalysis
    correlations: list[CorrelatedFinding] = Field(default_factory=list)
    key_concerns: list[str] = Field(default_factory=list)
    positive_findings: list[str] = Field(default_factory=list)
    limitations: list[str] = Field(default_factory=list)


class ScanStateResponse(BaseModel):
    scan_id: str
    target_url: str
    status: ScanStatus
    progress_pct: int = 0
    current_step: str = "Queued"
    steps_completed: list[str] = Field(default_factory=list)
    error: Optional[str] = None
    report: Optional[InvestigationReport] = None
