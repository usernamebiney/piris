export type ScanStatus = "queued" | "running" | "completed" | "failed";

export interface CookieRecord {
  name: string;
  domain: string;
  path: string;
  secure: boolean;
  http_only: boolean;
  same_site?: string | null;
  expires?: number | null;
  is_persistent: boolean;
  is_third_party: boolean;
  category: string;
}

export interface ThirdPartyRequestRecord {
  url: string;
  domain: string;
  resource_type: string;
  initiator?: string | null;
  tracker_name?: string | null;
  tracker_category?: string | null;
  has_query_params: boolean;
  query_param_keys: string[];
  sent_cookie_header: boolean;
}

export interface FingerprintingIndicator {
  technique: string;
  api: string;
  count: number;
  severity: string;
  explanation: string;
}

export interface ConsentComparison {
  banner_detected: boolean;
  banner_provider_or_text?: string | null;
  reject_tested: boolean;
  accept_tested: boolean;
  pre_consent_cookies: number;
  pre_consent_trackers: number;
  post_reject_cookies?: number | null;
  post_reject_trackers?: number | null;
  post_accept_cookies?: number | null;
  post_accept_trackers?: number | null;
  notes: string;
}

export interface TechnicalObservation {
  final_url: string;
  page_title: string;
  cookies: CookieRecord[];
  local_storage_keys: string[];
  session_storage_keys: string[];
  third_party_requests: ThirdPartyRequestRecord[];
  third_party_domains: string[];
  tracking_domains: string[];
  detected_services: { name: string; category: string }[];
  fingerprinting_indicators: FingerprintingIndicator[];
  consent_comparison: ConsentComparison;
  scan_warnings: string[];
}

export interface PolicyExcerpt {
  topic: string;
  finding: string;
  excerpt: string;
  concern_level: string;
}

export interface PolicyAnalysis {
  policy_found: boolean;
  policy_url?: string | null;
  extraction_method?: string | null;
  ai_used: boolean;
  ai_note?: string | null;
  declared_data_collected: string[];
  declared_tracking_tech: string[];
  declared_third_party_sharing: string[];
  declared_retention?: string | null;
  declared_consent_practices?: string | null;
  declared_user_rights: string[];
  vague_or_missing_disclosures: string[];
  concerning_clauses: string[];
  excerpts: PolicyExcerpt[];
}

export interface CorrelatedFinding {
  id: string;
  category: "agreement" | "discrepancy" | "missing_disclosure" | "inconclusive";
  title: string;
  evidence: string;
  explanation: string;
  confidence: "High" | "Medium" | "Low";
}

export interface ScoreBreakdown {
  overall_risk_score: number;
  risk_rating: "Low" | "Moderate" | "High" | "Very High";
  tracking_intensity_score: number;
  privacy_transparency_score: number;
  methodology_notes: string[];
}

export interface InvestigationReport {
  scan_id: string;
  target_url: string;
  scanned_at: string;
  duration_seconds: number;
  scores: ScoreBreakdown;
  technical: TechnicalObservation;
  policy: PolicyAnalysis;
  correlations: CorrelatedFinding[];
  key_concerns: string[];
  positive_findings: string[];
  limitations: string[];
}

export interface ScanStateResponse {
  scan_id: string;
  target_url: string;
  status: ScanStatus;
  progress_pct: number;
  current_step: string;
  steps_completed: string[];
  error?: string | null;
  report?: InvestigationReport | null;
}
