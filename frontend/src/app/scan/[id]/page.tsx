"use client";

import React, { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import Link from "next/link";
import { getScan } from "@/lib/api";
import { ScanStateResponse } from "@/lib/types";
import {
  BarcodeSvg,
  CircularStamp,
  CornerRollBadge,
  CrosshairRule,
  TopNav,
} from "@/components/InspectionMotifs";

export default function ScanReportPage() {
  const params = useParams<{ id: string }>();
  const scanId = params?.id || "";
  const [scan, setScan] = useState<ScanStateResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [selectedTrackerIdx, setSelectedTrackerIdx] = useState(0);

  useEffect(() => {
    if (!scanId) return;
    let active = true;
    let timer: ReturnType<typeof setTimeout>;

    async function poll() {
      try {
        const data = await getScan(scanId);
        if (!active) return;
        setScan(data);
        if (data.status === "queued" || data.status === "running") {
          timer = setTimeout(poll, 1800);
        }
      } catch (err) {
        if (!active) return;
        setError(err instanceof Error ? err.message : "Failed to load scan.");
      }
    }

    poll();
    return () => {
      active = false;
      clearTimeout(timer);
    };
  }, [scanId]);

  function downloadJsonReport() {
    if (!scan?.report) return;
    const blob = new Blob([JSON.stringify(scan.report, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `PIRIS-Report-${scan.scan_id}.json`;
    a.click();
    URL.revokeObjectURL(url);
  }

  if (error) {
    return (
      <div className="min-h-screen">
        <TopNav />
        <div className="max-w-3xl mx-auto px-4 py-16">
          <div className="border border-[#C8261B] bg-[#F3F2ED] p-8 space-y-4">
            <div className="text-xs font-bold uppercase tracking-widest">[ERROR]</div>
            <p className="text-sm">{error}</p>
            <Link
              href="/"
              className="inline-block border border-[#C8261B] px-4 py-2 text-xs uppercase tracking-widest hover:bg-[#C8261B] hover:text-[#ECEBE6]"
            >
              ← Return to PIRIS
            </Link>
          </div>
        </div>
      </div>
    );
  }

  if (!scan || scan.status === "queued" || scan.status === "running") {
    return (
      <div className="min-h-screen">
        <TopNav />
        <main className="max-w-2xl mx-auto px-4 py-16">
          <CrosshairRule className="mb-10" />
          <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 sm:p-8 space-y-6">
            <div className="flex justify-between text-[11px] tracking-[0.14em] uppercase border-b border-dashed border-[#C8261B]/60 pb-3">
              <span>INVESTIGATION IN PROGRESS</span>
              <span>ID: {scanId}</span>
            </div>

            <div>
              <div className="text-[10px] tracking-[0.14em] uppercase opacity-70 mb-1">
                TARGET URL
              </div>
              <div className="text-sm font-bold break-all">{scan?.target_url || "Loading..."}</div>
            </div>

            <div className="space-y-2">
              <div className="flex justify-between text-xs uppercase">
                <span>{scan?.current_step || "Initializing..."}</span>
                <span className="font-bold">{scan?.progress_pct ?? 5}%</span>
              </div>
              <div className="w-full h-3 border border-[#C8261B] bg-[#ECEBE6]">
                <div
                  className="h-full bg-[#C8261B] transition-all duration-500"
                  style={{ width: `${scan?.progress_pct ?? 5}%` }}
                />
              </div>
            </div>

            {scan?.steps_completed && scan.steps_completed.length > 0 && (
              <div className="space-y-1.5 border-t border-dashed border-[#C8261B]/40 pt-4 text-xs">
                {scan.steps_completed.map((step, i) => (
                  <div key={i} className="flex items-center gap-2">
                    <span>[OK]</span>
                    <span>{step}</span>
                  </div>
                ))}
              </div>
            )}

            <BarcodeSvg />
          </div>
        </main>
      </div>
    );
  }

  if (scan.status === "failed" || !scan.report) {
    return (
      <div className="min-h-screen">
        <TopNav />
        <main className="max-w-2xl mx-auto px-4 py-16">
          <div className="border border-[#C8261B] bg-[#F3F2ED] p-8 space-y-4">
            <div className="text-xs font-bold uppercase tracking-widest">
              INVESTIGATION FAILED · {scan.scan_id}
            </div>
            <p className="text-sm">{scan.error || "Unknown error occurred."}</p>
            <Link
              href="/"
              className="inline-block bg-[#C8261B] text-[#ECEBE6] px-5 py-2.5 text-xs uppercase tracking-widest"
            >
              Try Another URL
            </Link>
          </div>
        </main>
      </div>
    );
  }

  const r = scan.report;
  const { scores, technical, policy } = r;
  const services = technical.detected_services;
  const selectedService = services[selectedTrackerIdx] || null;

  return (
    <div className="min-h-screen pb-20">
      <TopNav />

      {/* Dossier Header & Scores */}
      <section className="max-w-6xl mx-auto px-4 sm:px-8 pt-8 pb-12 space-y-8">
        <CrosshairRule />

        <div className="flex flex-col md:flex-row md:items-end justify-between gap-6">
          <div className="space-y-2">
            <div className="text-[11px] tracking-[0.16em] uppercase">
              PIRIS INVESTIGATION DOSSIER · REF {r.scan_id} · {r.duration_seconds}S
            </div>
            <h1 className="font-display text-3xl sm:text-4xl font-medium break-all">
              {technical.final_url}
            </h1>
            {technical.page_title && (
              <div className="text-xs opacity-80">PAGE TITLE: {technical.page_title}</div>
            )}
          </div>

          <div className="flex flex-wrap gap-3 no-print">
            <button
              onClick={downloadJsonReport}
              className="bg-[#C8261B] text-[#ECEBE6] px-4 py-2.5 text-[11px] tracking-[0.14em] uppercase font-bold hover:bg-[#B51F15] cursor-pointer"
            >
              Download JSON Report
            </button>
            <button
              onClick={() => window.print()}
              className="border border-[#C8261B] px-4 py-2.5 text-[11px] tracking-[0.14em] uppercase hover:bg-[#C8261B] hover:text-[#ECEBE6] cursor-pointer"
            >
              Print / Save PDF
            </button>
            <Link
              href="/"
              className="border border-[#C8261B] px-4 py-2.5 text-[11px] tracking-[0.14em] uppercase hover:bg-[#C8261B] hover:text-[#ECEBE6]"
            >
              New Scan
            </Link>
          </div>
        </div>

        {/* Score Cards + Stamp */}
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-5 border border-[#C8261B] bg-[#F3F2ED] p-6 relative flex flex-col justify-between">
            <div className="flex justify-between text-[10px] tracking-[0.14em] uppercase opacity-75">
              <span>OVERALL PRIVACY RISK</span>
              <span>0–100 SCALE</span>
            </div>
            <div className="my-4 flex items-baseline gap-4">
              <span className="font-display text-6xl font-bold">{scores.overall_risk_score}</span>
              <span className="text-sm uppercase tracking-widest font-bold">
                / 100 · {scores.risk_rating} RISK
              </span>
            </div>
            <BarcodeSvg />
            <div className="hidden sm:block absolute -top-5 -right-5">
              <CircularStamp label={`${scores.risk_rating}`} sublabel="RISK RATING" />
            </div>
          </div>

          <div className="lg:col-span-7 grid grid-cols-2 sm:grid-cols-3 gap-4">
            <div className="border border-[#C8261B] bg-[#F3F2ED] p-4 flex flex-col justify-between">
              <span className="text-[10px] uppercase tracking-wider opacity-75">
                Tracking Intensity
              </span>
              <span className="font-display text-3xl font-bold my-2">
                {scores.tracking_intensity_score}/100
              </span>
              <div className="w-full h-1.5 bg-[#ECEBE6] border border-[#C8261B]">
                <div
                  className="h-full bg-[#C8261B]"
                  style={{ width: `${scores.tracking_intensity_score}%` }}
                />
              </div>
            </div>

            <div className="border border-[#C8261B] bg-[#F3F2ED] p-4 flex flex-col justify-between">
              <span className="text-[10px] uppercase tracking-wider opacity-75">
                Transparency Score
              </span>
              <span className="font-display text-3xl font-bold my-2">
                {scores.privacy_transparency_score}/100
              </span>
              <div className="w-full h-1.5 bg-[#ECEBE6] border border-[#C8261B]">
                <div
                  className="h-full bg-[#C8261B]"
                  style={{ width: `${scores.privacy_transparency_score}%` }}
                />
              </div>
            </div>

            <div className="border border-[#C8261B] bg-[#F3F2ED] p-4 flex flex-col justify-between">
              <span className="text-[10px] uppercase tracking-wider opacity-75">
                Cookies Detected
              </span>
              <span className="font-display text-3xl font-bold my-2">
                {technical.cookies.length}
              </span>
              <span className="text-[10px] uppercase">
                {technical.cookies.filter((c) => c.is_third_party).length} 3rd-party
              </span>
            </div>

            <div className="border border-[#C8261B] bg-[#F3F2ED] p-4 flex flex-col justify-between">
              <span className="text-[10px] uppercase tracking-wider opacity-75">
                3rd-Party Requests
              </span>
              <span className="font-display text-3xl font-bold my-2">
                {technical.third_party_requests.length}
              </span>
              <span className="text-[10px] uppercase">
                {technical.third_party_domains.length} unique domains
              </span>
            </div>

            <div className="border border-[#C8261B] bg-[#F3F2ED] p-4 flex flex-col justify-between">
              <span className="text-[10px] uppercase tracking-wider opacity-75">
                Tracking Domains
              </span>
              <span className="font-display text-3xl font-bold my-2">
                {technical.tracking_domains.length}
              </span>
              <span className="text-[10px] uppercase">{services.length} named services</span>
            </div>

            <div className="border border-[#C8261B] bg-[#F3F2ED] p-4 flex flex-col justify-between">
              <span className="text-[10px] uppercase tracking-wider opacity-75">
                Fingerprinting APIs
              </span>
              <span className="font-display text-3xl font-bold my-2">
                {technical.fingerprinting_indicators.length}
              </span>
              <span className="text-[10px] uppercase">
                {technical.local_storage_keys.length} localStorage keys
              </span>
            </div>
          </div>
        </div>

        {/* Key Concerns & Positive Findings */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="border border-[#C8261B] bg-[#F3F2ED] p-5 space-y-2.5">
            <div className="text-[11px] font-bold uppercase tracking-widest border-b border-dashed border-[#C8261B]/50 pb-2">
              KEY CONCERNS ({r.key_concerns.length})
            </div>
            {r.key_concerns.length === 0 ? (
              <p className="text-xs opacity-75">No major privacy concerns flagged.</p>
            ) : (
              <ul className="text-xs space-y-1.5 leading-relaxed">
                {r.key_concerns.map((c, i) => (
                  <li key={i}>[!] {c}</li>
                ))}
              </ul>
            )}
          </div>

          <div className="border border-[#C8261B] bg-[#F3F2ED] p-5 space-y-2.5">
            <div className="text-[11px] font-bold uppercase tracking-widest border-b border-dashed border-[#C8261B]/50 pb-2">
              POSITIVE FINDINGS ({r.positive_findings.length})
            </div>
            {r.positive_findings.length === 0 ? (
              <p className="text-xs opacity-75">No notable positive privacy signals observed.</p>
            ) : (
              <ul className="text-xs space-y-1.5 leading-relaxed">
                {r.positive_findings.map((p, i) => (
                  <li key={i}>[+] {p}</li>
                ))}
              </ul>
            )}
          </div>
        </div>
      </section>

      {/* Inverted Crimson Section: Detected Services & Trackers (Screenshot 3 style) */}
      <section className="bg-[#C8261B] text-[#ECEBE6] py-12">
        <div className="max-w-6xl mx-auto px-4 sm:px-8 space-y-6">
          <div className="flex justify-between text-[11px] tracking-[0.16em] uppercase">
            <span>DETECTED TRACKING &amp; ANALYTICS SERVICES</span>
            <span>COUNT: {services.length}</span>
          </div>

          {services.length === 0 ? (
            <div className="border border-[#ECEBE6] p-6 text-xs">
              Zero known advertising, analytics, or session-replay services from the PIRIS tracker
              dataset were triggered during this session.
            </div>
          ) : (
            <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
              <div className="lg:col-span-7 divide-y divide-[#ECEBE6]/35 border-y border-[#ECEBE6]/35">
                {services.map((svc, idx) => {
                  const active = idx === selectedTrackerIdx;
                  return (
                    <button
                      key={svc.name}
                      type="button"
                      onClick={() => setSelectedTrackerIdx(idx)}
                      onMouseEnter={() => setSelectedTrackerIdx(idx)}
                      className={`w-full text-left py-3 px-3 flex items-center justify-between text-xs cursor-pointer ${
                        active ? "bg-[#ECEBE6] text-[#C8261B] font-bold" : "hover:bg-[#ECEBE6]/10"
                      }`}
                    >
                      <span>
                        [{String(idx + 1).padStart(2, "0")}] {svc.name}
                      </span>
                      <span className="uppercase tracking-wider text-[10px]">{svc.category}</span>
                    </button>
                  );
                })}
              </div>

              {selectedService && (
                <div className="lg:col-span-5 border border-[#ECEBE6] bg-[#ECEBE6] text-[#C8261B] p-6 space-y-3">
                  <div className="text-[10px] uppercase tracking-widest border-b border-[#C8261B]/30 pb-2">
                    SERVICE DOSSIER
                  </div>
                  <div className="font-display text-2xl font-bold">{selectedService.name}</div>
                  <div className="text-xs uppercase tracking-wider">
                    CATEGORY: {selectedService.category}
                  </div>
                  <div className="text-xs leading-relaxed opacity-90 pt-2 border-t border-dashed border-[#C8261B]/40">
                    Matched against live third-party network requests using the PIRIS tracker-domain
                    dataset.
                  </div>
                </div>
              )}
            </div>
          )}
        </div>
      </section>

      {/* Evidence Correlation, Consent & Policy Excerpts */}
      <section className="max-w-6xl mx-auto px-4 sm:px-8 py-12 space-y-10">
        {/* Evidence Correlation */}
        <div className="space-y-4">
          <div className="text-xs font-bold uppercase tracking-[0.16em]">
            EVIDENCE CORRELATION (DECLARED POLICY VS OBSERVED BEHAVIOUR)
          </div>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            {r.correlations.map((corr) => (
              <div
                key={corr.id}
                className="border border-[#C8261B] bg-[#F3F2ED] p-5 space-y-2"
              >
                <div className="flex items-center justify-between text-[10px] uppercase tracking-widest">
                  <span className="bg-[#C8261B] text-[#ECEBE6] px-2 py-0.5 font-bold">
                    {corr.category.replace("_", " ")}
                  </span>
                  <span>CONFIDENCE: {corr.confidence}</span>
                </div>
                <div className="font-display text-base font-bold pt-1">{corr.title}</div>
                <p className="text-xs leading-relaxed opacity-90">{corr.explanation}</p>
                <div className="text-[11px] border-t border-dashed border-[#C8261B]/40 pt-2 opacity-80">
                  <strong>Evidence:</strong> {corr.evidence}
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Consent Comparison & Fingerprinting */}
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-3">
            <div className="text-xs font-bold uppercase tracking-widest border-b border-dashed border-[#C8261B]/50 pb-2">
              CONSENT BEHAVIOUR (BEFORE VS AFTER)
            </div>
            <div className="text-xs space-y-1.5">
              <div>
                <strong>Banner Detected:</strong>{" "}
                {technical.consent_comparison.banner_detected
                  ? `Yes (${technical.consent_comparison.banner_provider_or_text})`
                  : "No standard CMP banner detected"}
              </div>
              <div>
                <strong>Pre-Consent:</strong> {technical.consent_comparison.pre_consent_cookies}{" "}
                cookies / {technical.consent_comparison.pre_consent_trackers} tracking domains
              </div>
              {technical.consent_comparison.reject_tested && (
                <div>
                  <strong>Post-Reject:</strong> {technical.consent_comparison.post_reject_cookies}{" "}
                  cookies / {technical.consent_comparison.post_reject_trackers} tracking domains
                </div>
              )}
              {technical.consent_comparison.accept_tested && (
                <div>
                  <strong>Post-Accept:</strong> {technical.consent_comparison.post_accept_cookies}{" "}
                  cookies / {technical.consent_comparison.post_accept_trackers} tracking domains
                </div>
              )}
              <p className="opacity-80 pt-1">{technical.consent_comparison.notes}</p>
            </div>
          </div>

          <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-3">
            <div className="text-xs font-bold uppercase tracking-widest border-b border-dashed border-[#C8261B]/50 pb-2">
              FINGERPRINTING INDICATORS ({technical.fingerprinting_indicators.length})
            </div>
            {technical.fingerprinting_indicators.length === 0 ? (
              <p className="text-xs opacity-80">
                No Canvas, WebGL, AudioContext, or hardware enumeration fingerprinting calls were
                detected during page load.
              </p>
            ) : (
              <div className="space-y-2.5 text-xs">
                {technical.fingerprinting_indicators.map((fp, i) => (
                  <div key={i} className="border-b border-[#C8261B]/20 pb-2 last:border-0">
                    <div className="font-bold">
                      {fp.technique} ({fp.severity} · {fp.count}x)
                    </div>
                    <div className="opacity-80 text-[11px]">{fp.explanation}</div>
                  </div>
                ))}
              </div>
            )}
          </div>
        </div>

        {/* Privacy Policy AI Analysis & Excerpts */}
        <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2 border-b border-dashed border-[#C8261B]/50 pb-3">
            <div className="text-xs font-bold uppercase tracking-widest">
              PRIVACY POLICY ANALYSIS ({policy.ai_used ? "GEMINI AI" : "EXTRACTION / FALLBACK"})
            </div>
            {policy.policy_url && (
              <a
                href={policy.policy_url}
                target="_blank"
                rel="noreferrer"
                className="text-[11px] underline break-all"
              >
                {policy.policy_url}
              </a>
            )}
          </div>

          {policy.ai_note && (
            <div className="text-xs border border-[#C8261B]/50 p-2.5 bg-[#ECEBE6]">
              Note: {policy.ai_note}
            </div>
          )}

          {policy.policy_found && (
            <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-xs">
              <div>
                <div className="font-bold uppercase text-[10px] mb-1">Declared Data Collected</div>
                <ul className="space-y-1 opacity-90">
                  {policy.declared_data_collected.map((d, i) => (
                    <li key={i}>• {d}</li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="font-bold uppercase text-[10px] mb-1">Third-Party Sharing</div>
                <ul className="space-y-1 opacity-90">
                  {policy.declared_third_party_sharing.map((d, i) => (
                    <li key={i}>• {d}</li>
                  ))}
                </ul>
              </div>
              <div>
                <div className="font-bold uppercase text-[10px] mb-1">User Rights &amp; Retention</div>
                <ul className="space-y-1 opacity-90">
                  {policy.declared_retention && <li>• Retention: {policy.declared_retention}</li>}
                  {policy.declared_user_rights.map((d, i) => (
                    <li key={i}>• {d}</li>
                  ))}
                </ul>
              </div>
            </div>
          )}

          {policy.excerpts.length > 0 && (
            <div className="space-y-3 pt-2">
              <div className="text-[11px] font-bold uppercase tracking-wider">
                SUPPORTING POLICY EXCERPTS
              </div>
              {policy.excerpts.map((ex, i) => (
                <div key={i} className="border-l-2 border-[#C8261B] pl-3 py-1 text-xs space-y-1">
                  <div className="font-bold uppercase text-[10px]">
                    [{ex.topic}] — {ex.finding}
                  </div>
                  <blockquote className="italic opacity-85">&ldquo;{ex.excerpt}&rdquo;</blockquote>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Cookies Table */}
        <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-4">
          <div className="text-xs font-bold uppercase tracking-widest">
            OBSERVED COOKIES ({technical.cookies.length})
          </div>
          {technical.cookies.length === 0 ? (
            <p className="text-xs opacity-75">No cookies were set during the initial visit.</p>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs border-collapse">
                <thead>
                  <tr className="border-b border-[#C8261B] text-[10px] uppercase">
                    <th className="py-2 pr-4">Name</th>
                    <th className="py-2 pr-4">Domain</th>
                    <th className="py-2 pr-4">Scope</th>
                    <th className="py-2 pr-4">Persistence</th>
                    <th className="py-2 pr-4">Flags</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#C8261B]/20">
                  {technical.cookies.slice(0, 40).map((c, idx) => (
                    <tr key={idx}>
                      <td className="py-2 pr-4 font-bold">{c.name}</td>
                      <td className="py-2 pr-4">{c.domain}</td>
                      <td className="py-2 pr-4">{c.is_third_party ? "3rd-Party" : "1st-Party"}</td>
                      <td className="py-2 pr-4">{c.is_persistent ? "Persistent" : "Session"}</td>
                      <td className="py-2 pr-4 text-[10px]">
                        {[
                          c.secure ? "Secure" : null,
                          c.http_only ? "HttpOnly" : null,
                          c.same_site || null,
                        ]
                          .filter(Boolean)
                          .join(" · ") || "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Methodology & Limitations */}
        <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-3 text-xs">
          <div className="font-bold uppercase tracking-widest">
            METHODOLOGY &amp; SESSION LIMITATIONS
          </div>
          <ul className="space-y-1 opacity-90">
            {scores.methodology_notes.map((n, i) => (
              <li key={i}>• {n}</li>
            ))}
          </ul>
          <div className="border-t border-dashed border-[#C8261B]/40 pt-3 space-y-1 opacity-80">
            {r.limitations.map((l, i) => (
              <div key={i}>— {l}</div>
            ))}
          </div>
        </div>
      </section>

      <CornerRollBadge rightText={`SCORE ${scores.overall_risk_score}/100`} />
    </div>
  );
}
