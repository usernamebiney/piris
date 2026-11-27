from __future__ import annotations

import time
from urllib.parse import parse_qs, urlparse
from playwright.async_api import async_playwright, Browser, BrowserContext, Page

from .config import settings
from .models import (
    ConsentComparison,
    CookieRecord,
    FingerprintingIndicator,
    TechnicalObservation,
    ThirdPartyRequestRecord,
)
from .security import is_safe_subrequest_url
from .trackers import get_base_domain, match_tracker

FINGERPRINT_INIT_SCRIPT = """
(() => {
  const fp = {
    canvas_toDataURL: 0,
    canvas_getImageData: 0,
    webgl_getParameter: 0,
    audio_context: 0,
    navigator_hardware: 0,
    navigator_plugins: 0
  };
  window.__piris_fp = fp;

  try {
    const origToDataURL = HTMLCanvasElement.prototype.toDataURL;
    HTMLCanvasElement.prototype.toDataURL = function(...args) {
      fp.canvas_toDataURL++;
      return origToDataURL.apply(this, args);
    };
  } catch (_) {}

  try {
    const origGetImageData = CanvasRenderingContext2D.prototype.getImageData;
    CanvasRenderingContext2D.prototype.getImageData = function(...args) {
      fp.canvas_getImageData++;
      return origGetImageData.apply(this, args);
    };
  } catch (_) {}

  try {
    const origGetParam = WebGLRenderingContext.prototype.getParameter;
    WebGLRenderingContext.prototype.getParameter = function(param) {
      if (param === 37445 || param === 37446 || param === 7936 || param === 7937) {
        fp.webgl_getParameter++;
      }
      return origGetParam.apply(this, arguments);
    };
  } catch (_) {}

  try {
    const OrigAudio = window.AudioContext || window.webkitAudioContext;
    if (OrigAudio) {
      const ProxyAudio = function(...args) {
        fp.audio_context++;
        return new OrigAudio(...args);
      };
      ProxyAudio.prototype = OrigAudio.prototype;
      window.AudioContext = ProxyAudio;
    }
  } catch (_) {}

  try {
    const origDesc = Object.getOwnPropertyDescriptor(Navigator.prototype, 'hardwareConcurrency');
    if (origDesc && origDesc.get) {
      Object.defineProperty(Navigator.prototype, 'hardwareConcurrency', {
        get() { fp.navigator_hardware++; return origDesc.get.call(this); }
      });
    }
  } catch (_) {}

  try {
    const origPlug = Object.getOwnPropertyDescriptor(Navigator.prototype, 'plugins');
    if (origPlug && origPlug.get) {
      Object.defineProperty(Navigator.prototype, 'plugins', {
        get() { fp.navigator_plugins++; return origPlug.get.call(this); }
      });
    }
  } catch (_) {}
})();
"""

REJECT_SELECTORS = [
    "#onetrust-reject-all-handler",
    "button#CybotCookiebotDialogBodyButtonDecline",
    "#didomi-notice-disagree-button",
    "button:has-text('Reject All')",
    "button:has-text('Reject all')",
    "button:has-text('Decline All')",
    "button:has-text('Decline')",
    "button:has-text('Only necessary')",
    "button:has-text('Essential only')",
]

ACCEPT_SELECTORS = [
    "#onetrust-accept-btn-handler",
    "button#CybotCookiebotDialogBodyLevelButtonLevelOptinAllowAll",
    "#didomi-notice-agree-button",
    "button:has-text('Accept All')",
    "button:has-text('Accept all')",
    "button:has-text('Allow All')",
    "button:has-text('Allow all')",
    "button:has-text('I Accept')",
    "button:has-text('Agree')",
]


async def _collect_session_data(
    browser: Browser,
    target_url: str,
    consent_action: str | None = None,
) -> dict:
    context: BrowserContext = await browser.new_context(
        viewport={"width": 1280, "height": 800},
        user_agent=(
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) "
            "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/131.0.0.0 Safari/537.36"
        ),
        ignore_https_errors=False,
    )
    await context.add_init_script(FINGERPRINT_INIT_SCRIPT)
    page: Page = await context.new_page()

    # SSRF route guard on every request
    async def handle_route(route):
        if not is_safe_subrequest_url(route.request.url):
            await route.abort()
        else:
            await route.continue_()

    await page.route("**/*", handle_route)

    captured_requests: list[dict] = []

    def on_request(req):
        captured_requests.append(
            {
                "url": req.url,
                "resource_type": req.resource_type,
                "headers": req.headers,
            }
        )

    page.on("request", on_request)

    warnings: list[str] = []
    try:
        await page.goto(target_url, wait_until="domcontentloaded", timeout=settings.PAGE_TIMEOUT_MS)
        try:
            await page.wait_for_load_state("networkidle", timeout=8000)
        except Exception:
            pass
        await page.wait_for_timeout(1500)
    except Exception as exc:
        warnings.append(f"Page load warning ({consent_action or 'initial'}): {str(exc)[:180]}")

    clicked_banner = False
    banner_text = None
    if consent_action in ("reject", "accept"):
        selectors = REJECT_SELECTORS if consent_action == "reject" else ACCEPT_SELECTORS
        for sel in selectors:
            try:
                loc = page.locator(sel).first
                if await loc.is_visible(timeout=600):
                    banner_text = (await loc.inner_text() or sel).strip()[:80]
                    await loc.click(timeout=2000)
                    clicked_banner = True
                    await page.wait_for_timeout(2000)
                    break
            except Exception:
                continue

    final_url = page.url
    try:
        page_title = await page.title()
    except Exception:
        page_title = ""

    # Storage & fingerprinting metrics
    storage_and_fp = {"local": [], "session": [], "fp": {}}
    try:
        storage_and_fp = await page.evaluate(
            """() => ({
                local: Object.keys(window.localStorage || {}),
                session: Object.keys(window.sessionStorage || {}),
                fp: window.__piris_fp || {}
            })"""
        )
    except Exception:
        pass

    raw_cookies = await context.cookies()
    await context.close()

    return {
        "final_url": final_url,
        "page_title": page_title,
        "requests": captured_requests,
        "cookies": raw_cookies,
        "local_storage_keys": storage_and_fp.get("local", []),
        "session_storage_keys": storage_and_fp.get("session", []),
        "fp": storage_and_fp.get("fp", {}),
        "clicked_banner": clicked_banner,
        "banner_text": banner_text,
        "warnings": warnings,
    }


def _analyze_requests_and_cookies(raw: dict, target_base_domain: str) -> tuple[
    list[CookieRecord],
    list[ThirdPartyRequestRecord],
    list[str],
    list[str],
    list[dict[str, str]],
]:
    now = time.time()
    cookies: list[CookieRecord] = []
    for c in raw["cookies"]:
        c_domain = c.get("domain", "").lstrip(".").lower()
        c_base = get_base_domain(c_domain) if c_domain else target_base_domain
        is_third = c_base != target_base_domain
        expires = c.get("expires", -1)
        is_persistent = bool(expires and expires > now + 60)
        tracker_info = match_tracker(c_domain) if c_domain else None
        cookies.append(
            CookieRecord(
                name=c.get("name", ""),
                domain=c.get("domain", ""),
                path=c.get("path", "/"),
                secure=bool(c.get("secure", False)),
                http_only=bool(c.get("httpOnly", False)),
                same_site=c.get("sameSite"),
                expires=expires if expires and expires > 0 else None,
                is_persistent=is_persistent,
                is_third_party=is_third,
                category=tracker_info["category"] if tracker_info else ("Third-Party" if is_third else "First-Party"),
            )
        )

    tp_requests: list[ThirdPartyRequestRecord] = []
    tp_domains_set: set[str] = set()
    tracking_domains_set: set[str] = set()
    services_map: dict[str, str] = {}

    for req in raw["requests"]:
        parsed = urlparse(req["url"])
        if parsed.scheme not in ("http", "https") or not parsed.hostname:
            continue
        req_host = parsed.hostname.lower()
        req_base = get_base_domain(req_host)
        if req_base == target_base_domain:
            continue

        tp_domains_set.add(req_host)
        tracker = match_tracker(req_host)
        if tracker:
            tracking_domains_set.add(req_host)
            services_map[tracker["name"]] = tracker["category"]

        qs = parse_qs(parsed.query)
        headers = {k.lower(): v for k, v in (req.get("headers") or {}).items()}
        tp_requests.append(
            ThirdPartyRequestRecord(
                url=req["url"][:280],
                domain=req_host,
                resource_type=req.get("resource_type", "other"),
                initiator=headers.get("referer"),
                tracker_name=tracker["name"] if tracker else None,
                tracker_category=tracker["category"] if tracker else None,
                has_query_params=bool(qs),
                query_param_keys=list(qs.keys())[:12],
                sent_cookie_header="cookie" in headers,
            )
        )

    detected_services = [{"name": k, "category": v} for k, v in sorted(services_map.items())]
    return (
        cookies,
        tp_requests[:200],
        sorted(tp_domains_set),
        sorted(tracking_domains_set),
        detected_services,
    )


def _build_fp_indicators(fp: dict) -> list[FingerprintingIndicator]:
    indicators: list[FingerprintingIndicator] = []
    if fp.get("canvas_toDataURL", 0) > 0 or fp.get("canvas_getImageData", 0) > 0:
        count = fp.get("canvas_toDataURL", 0) + fp.get("canvas_getImageData", 0)
        indicators.append(
            FingerprintingIndicator(
                technique="Canvas Fingerprinting",
                api="HTMLCanvasElement.toDataURL / getImageData",
                count=count,
                severity="High",
                explanation="Scripts read pixel data from an HTML5 Canvas, a common technique to derive a device-specific graphics hash.",
            )
        )
    if fp.get("webgl_getParameter", 0) > 0:
        indicators.append(
            FingerprintingIndicator(
                technique="WebGL GPU Enumeration",
                api="WebGLRenderingContext.getParameter",
                count=fp["webgl_getParameter"],
                severity="Medium",
                explanation="Scripts queried WebGL renderer/vendor strings, which can be used to fingerprint GPU hardware.",
            )
        )
    if fp.get("audio_context", 0) > 0:
        indicators.append(
            FingerprintingIndicator(
                technique="AudioContext Fingerprinting",
                api="AudioContext / webkitAudioContext",
                count=fp["audio_context"],
                severity="Medium",
                explanation="AudioContext was initialized during page load, which can be used for audio-stack fingerprinting.",
            )
        )
    if fp.get("navigator_hardware", 0) > 0 or fp.get("navigator_plugins", 0) > 0:
        count = fp.get("navigator_hardware", 0) + fp.get("navigator_plugins", 0)
        indicators.append(
            FingerprintingIndicator(
                technique="Hardware & Plugin Enumeration",
                api="navigator.hardwareConcurrency / navigator.plugins",
                count=count,
                severity="Low",
                explanation="Scripts accessed CPU core count or browser plugin lists, often collected for telemetry or device profiling.",
            )
        )
    return indicators


async def run_technical_scan(target_url: str, on_progress=None) -> TechnicalObservation:
    parsed = urlparse(target_url)
    target_base = get_base_domain(parsed.hostname or "")

    async with async_playwright() as p:
        browser = await p.chromium.launch(
            headless=True,
            args=[
                "--no-sandbox",
                "--disable-dev-shm-usage",
                "--disable-gpu",
                "--disable-setuid-sandbox",
            ],
        )
        try:
            if on_progress:
                await on_progress("Launching isolated browser & inspecting pre-consent behaviour...", 25)
            initial_raw = await _collect_session_data(browser, target_url, consent_action=None)

            # Recompute base domain after redirects
            final_host = urlparse(initial_raw["final_url"]).hostname or parsed.hostname or ""
            target_base = get_base_domain(final_host)

            cookies, tp_reqs, tp_domains, tracking_domains, services = _analyze_requests_and_cookies(
                initial_raw, target_base
            )
            fp_indicators = _build_fp_indicators(initial_raw.get("fp", {}))

            # Consent testing (Reject vs Accept) in clean isolated contexts
            if on_progress:
                await on_progress("Testing cookie consent banner (Reject vs Accept)...", 48)

            reject_raw = await _collect_session_data(browser, target_url, consent_action="reject")
            accept_raw = await _collect_session_data(browser, target_url, consent_action="accept")

            banner_detected = reject_raw["clicked_banner"] or accept_raw["clicked_banner"]
            banner_label = reject_raw["banner_text"] or accept_raw["banner_text"]

            _, _, _, rej_trackers, _ = _analyze_requests_and_cookies(reject_raw, target_base)
            _, _, _, acc_trackers, _ = _analyze_requests_and_cookies(accept_raw, target_base)

            if banner_detected:
                notes = "Interactive consent controls were detected and tested in separate isolated sessions."
            else:
                notes = (
                    "No standard interactive Reject/Accept consent banner was detected on initial load "
                    "(may vary by region/IP or use a non-standard CMP)."
                )

            consent = ConsentComparison(
                banner_detected=banner_detected,
                banner_provider_or_text=banner_label,
                reject_tested=reject_raw["clicked_banner"],
                accept_tested=accept_raw["clicked_banner"],
                pre_consent_cookies=len(cookies),
                pre_consent_trackers=len(tracking_domains),
                post_reject_cookies=len(reject_raw["cookies"]) if reject_raw["clicked_banner"] else None,
                post_reject_trackers=len(rej_trackers) if reject_raw["clicked_banner"] else None,
                post_accept_cookies=len(accept_raw["cookies"]) if accept_raw["clicked_banner"] else None,
                post_accept_trackers=len(acc_trackers) if accept_raw["clicked_banner"] else None,
                notes=notes,
            )

            return TechnicalObservation(
                final_url=initial_raw["final_url"],
                page_title=initial_raw["page_title"],
                cookies=cookies,
                local_storage_keys=initial_raw["local_storage_keys"][:60],
                session_storage_keys=initial_raw["session_storage_keys"][:60],
                third_party_requests=tp_reqs,
                third_party_domains=tp_domains,
                tracking_domains=tracking_domains,
                detected_services=services,
                fingerprinting_indicators=fp_indicators,
                consent_comparison=consent,
                scan_warnings=initial_raw["warnings"],
            )
        finally:
            await browser.close()
