import ipaddress
import socket
from urllib.parse import urlparse


class SSRFError(ValueError):
    """Raised when a URL fails SSRF or scheme validation."""


BLOCKED_HOSTNAMES = {
    "localhost",
    "localhost.localdomain",
    "metadata.google.internal",
    "metadata.goog",
    "169.254.169.254",
}


NAT64_PREFIX = ipaddress.IPv6Network("64:ff9b::/96")


def _is_forbidden_ip_obj(ip: ipaddress.IPv4Address | ipaddress.IPv6Address) -> bool:
    if isinstance(ip, ipaddress.IPv6Address):
        if ip.ipv4_mapped is not None:
            return _is_forbidden_ip_obj(ip.ipv4_mapped)
        if ip in NAT64_PREFIX:
            embedded_v4 = ipaddress.IPv4Address(int(ip) & 0xFFFFFFFF)
            return _is_forbidden_ip_obj(embedded_v4)

    return (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
        or not ip.is_global
    )


def _is_forbidden_ip(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    return _is_forbidden_ip_obj(ip)


def normalize_and_validate_url(raw_url: str) -> str:
    """Validate scheme, hostname, and resolved IPs to prevent SSRF."""
    url = raw_url.strip()
    if not url:
        raise SSRFError("Please enter a website URL.")

    if "://" not in url:
        url = f"https://{url}"

    parsed = urlparse(url)
    if parsed.scheme not in ("http", "https"):
        raise SSRFError(f"Unsupported URL scheme '{parsed.scheme}'. Only http and https are allowed.")

    if not parsed.netloc or not parsed.hostname:
        raise SSRFError("Invalid URL: missing hostname.")

    if parsed.username or parsed.password:
        raise SSRFError("URLs containing credentials are not permitted.")

    hostname = parsed.hostname.lower().rstrip(".")
    if hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
        raise SSRFError(f"Access to internal or reserved host '{hostname}' is blocked.")

    # Direct IP literal check
    try:
        ipaddress.ip_address(hostname)
        if _is_forbidden_ip(hostname):
            raise SSRFError(f"Access to private/non-public IP '{hostname}' is blocked.")
        return url
    except ValueError:
        pass

    # DNS resolution check
    try:
        addr_info = socket.getaddrinfo(hostname, parsed.port or (443 if parsed.scheme == "https" else 80), type=socket.SOCK_STREAM)
    except socket.gaierror as exc:
        raise SSRFError(f"Could not resolve domain '{hostname}': {exc}") from exc

    if not addr_info:
        raise SSRFError(f"No DNS records found for '{hostname}'.")

    for entry in addr_info:
        resolved_ip = entry[4][0]
        # Strip IPv6 zone id if present
        resolved_ip = resolved_ip.split("%")[0]
        if _is_forbidden_ip(resolved_ip):
            raise SSRFError(
                f"Blocked: '{hostname}' resolves to non-public IP address ({resolved_ip})."
            )

    return url


def is_safe_subrequest_url(url: str) -> bool:
    """Lightweight check for Playwright route interception to block internal subrequests."""
    try:
        parsed = urlparse(url)
        if parsed.scheme in ("data", "blob", "about"):
            return True
        if parsed.scheme not in ("http", "https"):
            return False
        hostname = (parsed.hostname or "").lower().rstrip(".")
        if not hostname or hostname in BLOCKED_HOSTNAMES or hostname.endswith(".local") or hostname.endswith(".internal"):
            return False
        try:
            ipaddress.ip_address(hostname)
            return not _is_forbidden_ip(hostname)
        except ValueError:
            return True
    except Exception:
        return False
