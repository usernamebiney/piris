"use client";

import React, { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import { listRecentScans, startScan } from "@/lib/api";
import {
  BarcodeSvg,
  CircularStamp,
  CornerRollBadge,
  CrosshairRule,
  TopNav,
} from "@/components/InspectionMotifs";

const INVESTIGATION_LAYERS = [
  {
    code: "[01]",
    title: "Privacy Policy AI Extraction",
    tag: "BEAUTIFULSOUP / GEMINI",
    ref: "REF PIRIS-L1",
    summary:
      "Discovers the target site's privacy policy (HTML or PDF), extracts declared data collection, third-party sharing, retention, and user rights, and cites verbatim policy excerpts.",
  },
  {
    code: "[02]",
    title: "Isolated Browser & Storage Audit",
    tag: "PLAYWRIGHT / CHROMIUM",
    ref: "REF PIRIS-L2",
    summary:
      "Opens the URL in a clean, isolated headless Chromium context to inspect cookies (persistence, HttpOnly, SameSite, 3rd-party), localStorage, and sessionStorage.",
  },
  {
    code: "[03]",
    title: "Third-Party Trackers & Fingerprinting",
    tag: "TRACKER RADAR / API HOOKS",
    ref: "REF PIRIS-L3",
    summary:
      "Monitors live network requests against public tracker-domain datasets and detects Canvas, WebGL, AudioContext, and navigator hardware fingerprinting indicators.",
  },
  {
    code: "[04]",
    title: "Consent Behaviour (Reject vs Accept)",
    tag: "CMP / PRE-CONSENT CHECK",
    ref: "REF PIRIS-L4",
    summary:
      "Detects interactive cookie banners where present and compares cookies and tracking requests before consent, after Reject, and after Accept in separate contexts.",
  },
  {
    code: "[05]",
    title: "Evidence Correlation & Risk Scoring",
    tag: "DETERMINISTIC / 0-100",
    ref: "REF PIRIS-L5",
    summary:
      "Cross-checks declared policy claims against observed browser telemetry to flag agreements, discrepancies, missing disclosures, and inconclusive server-side unknowns.",
  },
];

export default function HomePage() {
  const router = useRouter();
  const [url, setUrl] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [activeLayerIdx, setActiveLayerIdx] = useState(0);
  const [recentScans, setRecentScans] = useState<
    {
      scan_id: string;
      target_url: string;
      status: string;
      overall_risk_score?: number;
      risk_rating?: string;
    }[]
  >([]);

  useEffect(() => {
    listRecentScans().then(setRecentScans);
  }, []);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!url.trim()) {
      setError("Enter a public website URL (e.g. nytimes.com or wikipedia.org).");
      return;
    }
    setLoading(true);
    try {
      const scan = await startScan(url.trim());
      router.push(`/scan/${scan.scan_id}`);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to start investigation.");
      setLoading(false);
    }
  }

  const activeLayer = INVESTIGATION_LAYERS[activeLayerIdx];

  return (
    <div className="min-h-screen flex flex-col">
      <TopNav />

      {/* Section 1: Marking Sheet Hero & URL Investigation Ticket */}
      <main id="investigate" className="max-w-6xl w-full mx-auto px-4 sm:px-8 pt-8 pb-16">
        <CrosshairRule className="mb-10" />

        <div className="grid grid-cols-1 lg:grid-cols-12 gap-10 items-start">
          {/* Left: Editorial Headline + Marking Sheet */}
          <div className="lg:col-span-6 space-y-6">
            <div className="text-[11px] tracking-[0.16em] uppercase">
              PRIVACY INVESTIGATION &amp; RISK INTELLIGENCE SYSTEM
            </div>
            <h1 className="font-display text-4xl sm:text-5xl font-medium tracking-tight leading-[1.08]">
              Know what happens to your data.
            </h1>
            <p className="text-xs sm:text-[13px] leading-relaxed opacity-90 max-w-xl">
              PIRIS investigates any public website through two independent layers:
              live automated browser telemetry (Playwright) and AI-assisted privacy
              policy auditing (Gemini). Every score is derived from observable evidence—never
              hardcoded or guessed.
            </p>

            {/* Seifrinat Marking Sheet Card */}
            <div className="relative border border-[#C8261B] bg-[#F3F2ED] p-5 max-w-md">
              <div className="space-y-1.5 text-[11px] tracking-[0.12em] uppercase">
                <div className="flex justify-between">
                  <span className="opacity-70">REF</span>
                  <span className="flex-1 mx-3 text-left">PIRIS-2026 · DOSSIER</span>
                  <span>OK</span>
                </div>
                <div className="flex justify-between">
                  <span className="opacity-70">LAYERS</span>
                  <span className="flex-1 mx-3 text-left">POLICY AI + PLAYWRIGHT</span>
                  <span>OK</span>
                </div>
                <div className="flex justify-between">
                  <span className="opacity-70">SAFETY</span>
                  <span className="flex-1 mx-3 text-left">SSRF GUARD · ISOLATED</span>
                  <span>OK</span>
                </div>
                <div className="flex justify-between">
                  <span className="opacity-70">SCORING</span>
                  <span className="flex-1 mx-3 text-left">0–100 EVIDENCE BASED</span>
                  <span>OK</span>
                </div>
              </div>

              <div className="mt-4 mb-2">
                <BarcodeSvg />
              </div>

              <div className="flex justify-between text-[10px] tracking-[0.14em] uppercase opacity-80">
                <span>PRINTED 100%</span>
                <span>*PIRIS-SYS*</span>
              </div>

              <div className="hidden sm:block absolute -bottom-7 -right-7">
                <CircularStamp label="READY" sublabel="PIRIS-2026" />
              </div>
            </div>
          </div>

          {/* Right: Order-Form Style Investigation Input */}
          <div className="lg:col-span-6">
            <form
              onSubmit={handleSubmit}
              className="border border-[#C8261B] bg-[#F3F2ED] p-6 sm:p-8 space-y-6"
            >
              <div className="flex items-center justify-between text-[11px] tracking-[0.14em] uppercase border-b border-dashed border-[#C8261B]/60 pb-3">
                <span>INVESTIGATION REQUEST · RS-01</span>
                <span>LIVE AUDIT ~30–60S</span>
              </div>

              <div className="space-y-2">
                <label
                  htmlFor="target-url"
                  className="block text-[11px] tracking-[0.14em] uppercase font-bold"
                >
                  Target Website URL
                </label>
                <input
                  id="target-url"
                  type="text"
                  value={url}
                  onChange={(e) => setUrl(e.target.value)}
                  placeholder="https://example.com"
                  disabled={loading}
                  className="w-full bg-transparent border-b border-[#C8261B] py-3 text-sm sm:text-base font-mono text-[#C8261B] placeholder:text-[#C8261B]/45 focus:outline-none focus:border-b-2"
                />
              </div>

              <div className="space-y-2">
                <div className="text-[10px] tracking-[0.14em] uppercase opacity-75">
                  Quick Sample Targets
                </div>
                <div className="flex flex-wrap gap-2">
                  {["wikipedia.org", "github.com", "bbc.com", "nytimes.com"].map((sample) => (
                    <button
                      key={sample}
                      type="button"
                      onClick={() => setUrl(sample)}
                      className="border border-[#C8261B] px-2.5 py-1 text-[10px] tracking-[0.12em] uppercase hover:bg-[#C8261B] hover:text-[#ECEBE6] transition-colors cursor-pointer"
                    >
                      ⊕ {sample}
                    </button>
                  ))}
                </div>
              </div>

              {error && (
                <div className="border border-[#C8261B] bg-[#C8261B]/10 p-3 text-xs">
                  [ERROR] {error}
                </div>
              )}

              <div className="pt-2 flex flex-col sm:flex-row gap-3">
                <button
                  type="submit"
                  disabled={loading}
                  className="flex-1 bg-[#C8261B] text-[#ECEBE6] border border-[#C8261B] py-3.5 px-6 text-xs tracking-[0.16em] uppercase font-bold hover:bg-[#B51F15] disabled:opacity-60 transition-colors cursor-pointer"
                >
                  {loading ? "INITIALIZING SESSION..." : "INVESTIGATE WEBSITE"}
                </button>
              </div>

              <div className="text-[10px] leading-relaxed opacity-80 border-t border-dashed border-[#C8261B]/50 pt-3">
                SSRF protection blocks localhost, private IPs, and non-HTTP schemes. Scans run in
                isolated read-only sessions without logging in or submitting personal data.
              </div>
            </form>
          </div>
        </div>
      </main>

      {/* Section 2: Full-Bleed Inverted Crimson Inspection Matrix (Screenshot 3 style) */}
      <section id="layers" className="bg-[#C8261B] text-[#ECEBE6] py-14 border-y border-[#C8261B]">
        <div className="max-w-6xl mx-auto px-4 sm:px-8">
          <div className="flex items-center justify-between text-[11px] tracking-[0.16em] uppercase mb-8">
            <span>02 // INVESTIGATION PIPELINE</span>
            <span>QC POINT · 5 STAGES</span>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-12 gap-8 items-start">
            <div className="lg:col-span-7 divide-y divide-[#ECEBE6]/35 border-y border-[#ECEBE6]/35">
              {INVESTIGATION_LAYERS.map((layer, idx) => {
                const isSelected = idx === activeLayerIdx;
                return (
                  <button
                    key={layer.code}
                    type="button"
                    onClick={() => setActiveLayerIdx(idx)}
                    onMouseEnter={() => setActiveLayerIdx(idx)}
                    className={`w-full text-left py-3.5 px-3 flex items-center justify-between gap-4 transition-colors cursor-pointer ${
                      isSelected ? "bg-[#ECEBE6] text-[#C8261B]" : "hover:bg-[#ECEBE6]/10"
                    }`}
                  >
                    <div className="flex items-center gap-4">
                      <span className="text-xs font-bold">{layer.code}</span>
                      <span className="font-display text-sm sm:text-base font-medium">
                        {layer.title}
                      </span>
                    </div>
                    <span className="text-[10px] tracking-[0.12em] uppercase hidden sm:inline">
                      {layer.tag}
                    </span>
                  </button>
                );
              })}
            </div>

            {/* Paper Preview Card on Crimson Background */}
            <div className="lg:col-span-5 border border-[#ECEBE6] bg-[#ECEBE6] text-[#C8261B] p-6 space-y-4">
              <div className="flex items-center justify-between text-[10px] tracking-[0.14em] uppercase border-b border-[#C8261B]/30 pb-2">
                <span>{activeLayer.ref}</span>
                <span>⊕ ACTIVE MODULE</span>
              </div>
              <div className="py-4 border border-[#C8261B]/30 bg-[#F3F2ED] px-4">
                <div className="text-xs font-bold tracking-[0.12em] uppercase mb-2">
                  {activeLayer.code} {activeLayer.title}
                </div>
                <p className="text-xs leading-relaxed opacity-90">{activeLayer.summary}</p>
              </div>
              <div className="flex justify-between text-[10px] tracking-[0.14em] uppercase opacity-75">
                <span>{activeLayer.tag}</span>
                <span>PIRIS ENGINE</span>
              </div>
            </div>
          </div>
        </div>
      </section>

      {/* Section 3: Methodology, Limitations & Recent Scans */}
      <section id="methodology" className="max-w-6xl w-full mx-auto px-4 sm:px-8 py-14 space-y-10">
        <div className="grid grid-cols-1 md:grid-cols-2 gap-8">
          <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-3">
            <div className="text-[11px] tracking-[0.14em] uppercase font-bold border-b border-dashed border-[#C8261B]/50 pb-2">
              [A] TRANSPARENT SCORING FORMULA
            </div>
            <ul className="text-xs space-y-2 leading-relaxed">
              <li>
                <strong>Tracking Intensity (0–100):</strong> Weighted from known tracker domains
                (30), third-party surface area (15), persistent &amp; 3rd-party cookies (20),
                fingerprinting APIs (20), and pre-consent ad/replay trackers (15).
              </li>
              <li>
                <strong>Privacy Transparency (0–100):</strong> Policy discoverability (30) plus
                verified disclosures for data collected, third-party sharing, retention, consent,
                and user rights, minus vague/missing penalties.
              </li>
              <li>
                <strong>Overall Risk (0–100):</strong> 50% Tracking Intensity + 30% Transparency
                Deficit + 20% Correlation Discrepancy Penalty.
              </li>
            </ul>
          </div>

          <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-3">
            <div className="text-[11px] tracking-[0.14em] uppercase font-bold border-b border-dashed border-[#C8261B]/50 pb-2">
              [B] SCIENTIFIC LIMITATIONS
            </div>
            <ul className="text-xs space-y-2 leading-relaxed">
              <li>
                • Browser telemetry observes client-side requests, storage, and JS APIs—it{" "}
                <strong>cannot prove</strong> what a company does internally on backend servers.
              </li>
              <li>
                • Results reflect a single automated session and may vary by region, IP, browser,
                or user interaction.
              </li>
              <li>
                • PIRIS never logs in, submits personal data, or bypasses CAPTCHAs/paywalls.
              </li>
            </ul>
          </div>
        </div>

        {recentScans.length > 0 && (
          <div className="border border-[#C8261B] bg-[#F3F2ED] p-6 space-y-4">
            <div className="text-[11px] tracking-[0.14em] uppercase font-bold">
              RECENTLY FILED DOSSIERS
            </div>
            <div className="divide-y divide-[#C8261B]/25">
              {recentScans.map((s) => (
                <Link
                  key={s.scan_id}
                  href={`/scan/${s.scan_id}`}
                  className="py-2.5 flex items-center justify-between text-xs hover:bg-[#C8261B]/5 px-2 transition-colors"
                >
                  <span className="font-bold truncate max-w-md">
                    [{s.scan_id}] {s.target_url}
                  </span>
                  <span className="uppercase tracking-wider text-[11px]">
                    {s.status === "completed"
                      ? `RISK ${s.overall_risk_score}/100 (${s.risk_rating})`
                      : s.status}
                  </span>
                </Link>
              ))}
            </div>
          </div>
        )}
      </section>

      <CornerRollBadge rightText="ENGINE READY" />
    </div>
  );
}
