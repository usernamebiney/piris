import pytest
from app.security import SSRFError, normalize_and_validate_url, is_safe_subrequest_url
from app.trackers import get_base_domain, match_tracker
from app.correlation import compute_scores, correlate_evidence
from app.models import (
    ConsentComparison,
    CookieRecord,
    FingerprintingIndicator,
    PolicyAnalysis,
    TechnicalObservation,
)


def test_ssrf_blocks_private_and_local():
    for bad in [
        "http://localhost:8000",
        "http://127.0.0.1/admin",
        "http://169.254.169.254/latest/meta-data",
        "http://10.0.0.1",
        "http://192.168.1.1",
        "http://[64:ff9b::7f00:1]",
        "file:///etc/passwd",
        "ftp://example.com",
    ]:
        with pytest.raises(SSRFError):
            normalize_and_validate_url(bad)

    assert normalize_and_validate_url("https://[64:ff9b::87eb:9590]") == "https://[64:ff9b::87eb:9590]"
    assert not is_safe_subrequest_url("http://127.0.0.1:8080/secret")
    assert not is_safe_subrequest_url("file:///etc/passwd")
    assert is_safe_subrequest_url("https://www.google-analytics.com/g/collect")


def test_tracker_matching_and_base_domain():
    assert get_base_domain("sub.example.co.uk") == "example.co.uk"
    assert get_base_domain("www.nytimes.com") == "nytimes.com"
    hit = match_tracker("www.google-analytics.com")
    assert hit is not None
    assert hit["name"] == "Google Analytics"
    assert match_tracker("example.org") is None


def test_scoring_is_deterministic_and_bounded():
    tech = TechnicalObservation(
        final_url="https://example.com",
        cookies=[
            CookieRecord(name="_ga", domain=".example.com", is_persistent=True, is_third_party=False),
            CookieRecord(name="IDE", domain=".doubleclick.net", is_persistent=True, is_third_party=True),
        ],
        third_party_domains=["doubleclick.net", "google-analytics.com"],
        tracking_domains=["doubleclick.net", "google-analytics.com"],
        detected_services=[
            {"name": "Google DoubleClick", "category": "Advertising"},
            {"name": "Google Analytics", "category": "Analytics"},
        ],
        fingerprinting_indicators=[
            FingerprintingIndicator(
                technique="Canvas Fingerprinting",
                api="HTMLCanvasElement.toDataURL",
                count=1,
                severity="High",
                explanation="Canvas read",
            )
        ],
        consent_comparison=ConsentComparison(pre_consent_cookies=2, pre_consent_trackers=2),
    )
    policy = PolicyAnalysis(policy_found=False)
    corrs, _, _, _ = correlate_evidence(tech, policy)
    scores = compute_scores(tech, policy, corrs)

    assert 0 <= scores.overall_risk_score <= 100
    assert scores.privacy_transparency_score == 0
    assert scores.tracking_intensity_score > 0
    assert scores.risk_rating in ("Low", "Moderate", "High", "Very High")
