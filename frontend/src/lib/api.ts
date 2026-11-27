import { ScanStateResponse } from "./types";

const API_BASE =
  process.env.NEXT_PUBLIC_API_URL?.replace(/\/$/, "") || "http://localhost:8000";

export async function startScan(url: string): Promise<ScanStateResponse> {
  const res = await fetch(`${API_BASE}/api/scans`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Failed to start investigation (${res.status})`);
  }
  return res.json();
}

export async function getScan(scanId: string): Promise<ScanStateResponse> {
  const res = await fetch(`${API_BASE}/api/scans/${encodeURIComponent(scanId)}`, {
    cache: "no-store",
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.detail || `Failed to fetch scan (${res.status})`);
  }
  return res.json();
}

export async function listRecentScans(): Promise<
  {
    scan_id: string;
    target_url: string;
    status: string;
    overall_risk_score?: number;
    risk_rating?: string;
  }[]
> {
  try {
    const res = await fetch(`${API_BASE}/api/scans`, { cache: "no-store" });
    if (!res.ok) return [];
    const data = await res.json();
    return data.scans || [];
  } catch {
    return [];
  }
}
