import re
from dataclasses import dataclass, field
from urllib.parse import urlparse

from app.normalizer.benign_domains import BENIGN_DOMAINS

# ASCII-only word-boundary anchors: Python 3 \b treats CJK as word characters.
# Using explicit ASCII classes preserves \b semantics for English text
# while correctly creating boundaries adjacent to CJK.
_W = r'[a-zA-Z0-9_]'  # ASCII word characters (\w without Unicode)

IP_RE = re.compile(rf'(?<!{_W})(?:\d{{1,3}}\.){{3}}\d{{1,3}}(?!{_W})')
DOMAIN_RE = re.compile(
    rf'(?<!{_W})(?:[a-zA-Z0-9](?:[a-zA-Z0-9-]{{0,61}}[a-zA-Z0-9])?\.)+[a-zA-Z]{{2,}}(?!{_W})'
)
URL_RE = re.compile(r'https?://[^\s<>"\'\]\[\),;{}]+')
SHA256_RE = re.compile(rf'(?<!{_W})[a-fA-F0-9]{{64}}(?!{_W})')
MD5_RE = re.compile(rf'(?<!{_W})[a-fA-F0-9]{{32}}(?!{_W})')
SHA1_RE = re.compile(rf'(?<!{_W})[a-fA-F0-9]{{40}}(?!{_W})')
EMAIL_RE = re.compile(
    rf'(?<!{_W})[a-zA-Z0-9.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9.-]*[a-zA-Z0-9-](?!{_W})'
)
CVE_RE = re.compile(rf'(?<!{_W})CVE-\d{{4}}-\d{{4,7}}(?!{_W})', re.IGNORECASE)


def _is_public_ip(ip: str) -> bool:
    try:
        parts = [int(p) for p in ip.split('.')]
        if len(parts) != 4:
            return False
        if any(p < 0 or p > 255 for p in parts):
            return False
        if parts[0] == 10:
            return False
        if parts[0] == 127:
            return False
        if parts[0] == 172 and 16 <= parts[1] <= 31:
            return False
        if parts[0] == 192 and parts[1] == 168:
            return False
        return True
    except (ValueError, IndexError):
        return False


def _url_is_benign(url: str) -> bool:
    """Check if URL belongs to a known benign platform that should not be an IOC.

    Matches the domain and all parent domains against the BENIGN_DOMAINS set.
    E.g., en.wikipedia.org matches wikipedia.org; www.baidu.com matches baidu.com.
    """
    try:
        parsed = urlparse(url)
        domain = parsed.netloc.lower()
        if ':' in domain:
            domain = domain.rsplit(':', 1)[0]
        # Strip leading www.
        domain = domain[4:] if domain.startswith('www.') else domain
        parts = domain.split('.')
        # Check the domain and each parent suffix
        for i in range(len(parts) - 1):
            candidate = '.'.join(parts[i:])
            if candidate in BENIGN_DOMAINS:
                return True
        return False
    except Exception:
        return False


@dataclass
class ExtractedEntities:
    ips: list[str] = field(default_factory=list)
    domains: list[str] = field(default_factory=list)
    urls: list[str] = field(default_factory=list)
    filtered_urls: list[str] = field(default_factory=list)
    hash_sha256: list[str] = field(default_factory=list)
    hash_md5: list[str] = field(default_factory=list)
    hash_sha1: list[str] = field(default_factory=list)
    emails: list[str] = field(default_factory=list)
    cves: list[str] = field(default_factory=list)


def extract_entities(text: str) -> ExtractedEntities:
    e = ExtractedEntities()
    e.ips = list({ip for ip in IP_RE.findall(text) if _is_public_ip(ip)})
    e.domains = list(set(DOMAIN_RE.findall(text)))
    all_urls = set(URL_RE.findall(text))
    e.filtered_urls = sorted([u for u in all_urls if _url_is_benign(u)])
    e.urls = list(all_urls - set(e.filtered_urls))
    e.hash_sha256 = list(set(SHA256_RE.findall(text)))
    e.hash_md5 = list(set(MD5_RE.findall(text)))
    sha256_set = set(e.hash_sha256)
    e.hash_sha1 = [h for h in set(SHA1_RE.findall(text)) if h not in sha256_set]
    e.emails = list(set(EMAIL_RE.findall(text)))
    e.cves = list(set(CVE_RE.findall(text)))
    return e
