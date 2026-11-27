from __future__ import annotations

from .models import (
    CorrelatedFinding,
    PolicyAnalysis,
    ScoreBreakdown,
    TechnicalObservation,
)


def correlate_evidence(
    technical: TechnicalObservation,
    policy: PolicyAnalysis,
) -> tuple[list[CorrelatedFinding], list[str], list[str], list[str]]:
    findings: list[CorrelatedFinding] = []
    concerns: list[str] = []
    positives: list[str] = []

    ad_or_replay = [
        s for s in technical.detected_services
        if s["category"] in ("Advertising", "Session Replay", "Fingerprinting")
    ]
    analytics = [s for s in technical.detected_services if s["category"] == "Analytics"]
    third_party_cookies = [c for c in technical.cookies if c.is_third_party]
    persistent_cookies = [c for c in technical.cookies if c.is_persistent]

    # 1. Policy existence
    if not policy.policy_found:
        findings.append(
            CorrelatedFinding(
                id="CORR-01",
                category="missing_disclosure",
                title="No accessible privacy policy located",
                evidence=f"Checked homepage links and common /privacy paths on {technical.final_url}.",
                explanation="Without an accessible privacy policy, users cannot verify what data is collected, shared, or retained.",
                confidence="High",
            )
        )
        concerns.append("No accessible privacy policy was found automatically.")
    else:
        positives.append(f"Privacy policy located at {policy.policy_url}.")

    # 2. Observed trackers vs declared tracking/sharing
    if technical.tracking_domains:
        svc_names = ", ".join(s["name"] for s in technical.detected_services[:6]) or ", ".join(technical.tracking_domains[:5])
        if not policy.policy_found:
            findings.append(
                CorrelatedFinding(
                    id="CORR-02",
                    category="discrepancy",
                    title="Active tracking observed without an accessible privacy policy",
                    evidence=f"Observed {len(technical.tracking_domains)} tracking domain(s): {svc_names}.",
                    explanation="Third-party tracking requests fired during page load, but no privacy policy was found to disclose them.",
                    confidence="High",
                )
            )
            concerns.append(f"Detected {len(technical.tracking_domains)} tracking domain(s) ({svc_names}) with no located policy.")
        elif policy.declared_third_party_sharing or policy.declared_tracking_tech:
            findings.append(
                CorrelatedFinding(
                    id="CORR-02",
                    category="agreement",
                    title="Observed third-party tracking aligns with policy disclosures",
                    evidence=f"Observed {len(technical.tracking_domains)} tracking domain(s) ({svc_names}); policy references third-party/tracking technologies.",
                    explanation="Both the privacy policy and network telemetry indicate third-party analytics or tracking.",
                    confidence="Medium",
                )
            )
        else:
            findings.append(
                CorrelatedFinding(
                    id="CORR-02",
                    category="missing_disclosure",
                    title="Observed trackers not clearly matched in policy disclosures",
                    evidence=f"Observed {len(technical.tracking_domains)} tracking domain(s) ({svc_names}), but third-party sharing/tracking was not clearly extracted.",
                    explanation="Network telemetry showed third-party trackers that appear under-disclosed or absent in the extracted policy.",
                    confidence="Medium",
                )
            )
            concerns.append(f"Third-party trackers ({svc_names}) observed without clear policy disclosure.")
    else:
        positives.append("No known third-party tracking domains from the PIRIS dataset were detected on initial load.")
        findings.append(
            CorrelatedFinding(
                id="CORR-02",
                category="agreement",
                title="Minimal third-party tracking footprint observed",
                evidence=f"0 known tracking domains matched across {len(technical.third_party_domains)} third-party domain(s).",
                explanation="The initial page load did not trigger requests to known advertising or analytics trackers in the PIRIS dataset.",
                confidence="High",
            )
        )

    # 3. Pre-consent tracking & consent banner behaviour
    consent = technical.consent_comparison
    if ad_or_replay and consent.pre_consent_trackers > 0:
        names = ", ".join(s["name"] for s in ad_or_replay[:4])
        findings.append(
            CorrelatedFinding(
                id="CORR-03",
                category="discrepancy" if policy.declared_consent_practices else "missing_disclosure",
                title="Advertising / session-replay trackers fired before user consent",
                evidence=f"{names} executed during initial load before any consent banner interaction.",
                explanation="Non-essential advertising or session-replay scripts loaded prior to user opt-in.",
                confidence="High",
            )
        )
        concerns.append(f"Pre-consent advertising/session-replay activity detected ({names}).")

    if consent.banner_detected and consent.reject_tested:
        if (consent.post_reject_trackers or 0) <= consent.pre_consent_trackers and (consent.post_reject_cookies or 0) <= consent.pre_consent_cookies:
            findings.append(
                CorrelatedFinding(
                    id="CORR-04",
                    category="agreement",
                    title="Reject-all consent action did not increase tracking",
                    evidence=(
                        f"Pre-consent: {consent.pre_consent_cookies} cookies / {consent.pre_consent_trackers} trackers. "
                        f"Post-Reject: {consent.post_reject_cookies} cookies / {consent.post_reject_trackers} trackers."
                    ),
                    explanation="Clicking the reject control did not add additional cookies or trackers during the test window.",
                    confidence="Medium",
                )
            )
            positives.append("Interactive cookie consent rejection control was found and tested.")
        else:
            findings.append(
                CorrelatedFinding(
                    id="CORR-04",
                    category="discrepancy",
                    title="Tracking persisted or increased after clicking Reject",
                    evidence=(
                        f"Pre-consent: {consent.pre_consent_cookies} cookies / {consent.pre_consent_trackers} trackers; "
                        f"Post-Reject: {consent.post_reject_cookies} cookies / {consent.post_reject_trackers} trackers."
                    ),
                    explanation="Rejecting cookies did not reduce observed cookies or tracking requests in the test session.",
                    confidence="Medium",
                )
            )
            concerns.append("Trackers or cookies persisted after clicking the consent Reject button.")
    else:
        findings.append(
            CorrelatedFinding(
                id="CORR-04",
                category="inconclusive",
                title="Consent banner Reject/Accept comparison inconclusive",
                evidence=consent.notes,
                explanation="Consent banners often depend on visitor IP geolocation or custom UI controls not matched by standard selectors.",
                confidence="Low",
            )
        )

    # 4. Fingerprinting indicators
    if technical.fingerprinting_indicators:
        apis = ", ".join(i.technique for i in technical.fingerprinting_indicators)
        findings.append(
            CorrelatedFinding(
                id="CORR-05",
                category="missing_disclosure",
                title="Browser fingerprinting-related API calls observed",
                evidence=f"Detected {len(technical.fingerprinting_indicators)} indicator(s): {apis}.",
                explanation="Scripts accessed Canvas, WebGL, AudioContext, or hardware properties. Note: some telemetry/anti-bot tools also use these APIs legitimately.",
                confidence="Medium",
            )
        )
        concerns.append(f"Fingerprinting-related browser APIs accessed ({apis}).")

    # 5. Cookies & persistence
    if third_party_cookies:
        concerns.append(f"{len(third_party_cookies)} third-party cookie(s) set on initial load.")
    if persistent_cookies:
        concerns.append(f"{len(persistent_cookies)} persistent cookie(s) stored beyond the current browser session.")
    if not technical.cookies:
        positives.append("Zero cookies were set during the initial unauthenticated visit.")

    # 6. Policy completeness & internal processing caveat
    if policy.policy_found and policy.declared_user_rights:
        positives.append(f"Policy outlines {len(policy.declared_user_rights)} user privacy right(s).")
    for v in policy.vague_or_missing_disclosures[:3]:
        concerns.append(f"Policy gap: {v}")

    findings.append(
        CorrelatedFinding(
            id="CORR-06",
            category="inconclusive",
            title="Internal server-side data handling cannot be verified externally",
            evidence="Client-side browser inspection only observes network traffic, storage, and DOM/JS APIs.",
            explanation="PIRIS cannot prove how a company stores, deletes, or shares data internally on its backend servers.",
            confidence="High",
        )
    )

    limitations = [
        "Findings reflect a single automated browser session from the server's network location and may vary by region, browser, or user actions.",
        "Client-side inspection cannot verify internal server-side data retention, encryption at rest, or backend data sharing.",
        "Some consent banners only appear in specific jurisdictions (e.g., EU/UK) or use custom shadow-DOM controls.",
        "Tracker identification relies on the PIRIS public tracker-domain dataset; unknown or first-party CNAME trackers may not be flagged.",
    ]

    return findings, concerns[:8], positives[:8], limitations


def compute_scores(
    technical: TechnicalObservation,
    policy: PolicyAnalysis,
    correlations: list[CorrelatedFinding],
) -> ScoreBreakdown:
    # 1. Tracking Intensity Score (0 - 100)
    tracker_pts = min(30, len(technical.tracking_domains) * 5)
    tp_domain_pts = min(15, int(len(technical.third_party_domains) * 1.5))
    persistent_cookies = sum(1 for c in technical.cookies if c.is_persistent)
    third_party_cookies = sum(1 for c in technical.cookies if c.is_third_party)
    cookie_pts = min(20, persistent_cookies * 2 + third_party_cookies * 3)
    fp_pts = min(
        20,
        sum(10 if i.severity == "High" else 6 if i.severity == "Medium" else 3 for i in technical.fingerprinting_indicators),
    )
    ad_pre_consent = any(
        s["category"] in ("Advertising", "Session Replay", "Fingerprinting")
        for s in technical.detected_services
    )
    pre_consent_pts = 15 if ad_pre_consent else 0
    tracking_intensity = min(100, tracker_pts + tp_domain_pts + cookie_pts + fp_pts + pre_consent_pts)

    # 2. Privacy Transparency Score (0 - 100)
    if not policy.policy_found:
        transparency = 0
    else:
        transparency = 30  # Policy discovered
        if policy.declared_data_collected:
            transparency += 15
        if policy.declared_third_party_sharing:
            transparency += 15
        if policy.declared_retention:
            transparency += 10
        if policy.declared_consent_practices:
            transparency += 15
        if policy.declared_user_rights:
            transparency += 15
        transparency -= min(30, len(policy.vague_or_missing_disclosures) * 6)
        transparency = max(0, min(100, transparency))

    # 3. Overall Privacy Risk Score (0 - 100)
    discrepancies = sum(1 for c in correlations if c.category == "discrepancy")
    missing = sum(1 for c in correlations if c.category == "missing_disclosure")
    corr_penalty = min(100, discrepancies * 25 + missing * 15)

    overall_risk = int(round(0.50 * tracking_intensity + 0.30 * (100 - transparency) + 0.20 * corr_penalty))
    overall_risk = max(0, min(100, overall_risk))

    if overall_risk < 25:
        rating = "Low"
    elif overall_risk < 50:
        rating = "Moderate"
    elif overall_risk < 75:
        rating = "High"
    else:
        rating = "Very High"

    methodology_notes = [
        f"Tracking Intensity ({tracking_intensity}/100) = Trackers ({tracker_pts}/30) + 3rd-Party Domains ({tp_domain_pts}/15) + Cookies ({cookie_pts}/20) + Fingerprinting ({fp_pts}/20) + Pre-Consent Ad/Replay ({pre_consent_pts}/15).",
        f"Privacy Transparency ({transparency}/100) = Policy Discovery + Coverage of Data/Sharing/Retention/Consent/Rights minus Vague/Missing Penalties.",
        f"Overall Risk ({overall_risk}/100, {rating}) = 50% Tracking Intensity + 30% Transparency Deficit + 20% Correlation Discrepancy Penalty.",
    ]

    return ScoreBreakdown(
        overall_risk_score=overall_risk,
        risk_rating=rating,
        tracking_intensity_score=tracking_intensity,
        privacy_transparency_score=transparency,
        methodology_notes=methodology_notes,
    )
