import hashlib
import logging

logger = logging.getLogger(__name__)

# SimHash comparison only activates when content exceeds this length.
SIMHASH_MIN_CONTENT_LENGTH = 200


def _string_hash(s: str) -> int:
    h = hashlib.sha256(s.encode()).digest()[:8]
    return int.from_bytes(h, "little")


def simhash(text: str, n_bits: int = 64) -> int:
    weights = [0] * n_bits
    for word in text.split():
        h = _string_hash(word)
        for i in range(n_bits):
            if (h >> i) & 1:
                weights[i] += 1
            else:
                weights[i] -= 1
    result = 0
    for i in range(n_bits):
        if weights[i] > 0:
            result |= (1 << i)
    return result


def hamming_distance(a: int, b: int) -> int:
    return (a ^ b).bit_count()


class Deduplicator:
    def __init__(self, threshold: int = 3):
        self._seen_urls: set[str] = set()
        self._seen_hashes: dict[int, str] = {}
        self._threshold = threshold

    def is_duplicate(self, url: str, content: str) -> tuple[bool, str]:
        url_hash = hashlib.md5(url.encode()).hexdigest()
        if url_hash in self._seen_urls:
            return True, "url_dup"
        self._seen_urls.add(url_hash)

        if len(content) > SIMHASH_MIN_CONTENT_LENGTH:
            sh = simhash(content)
            for existing_sh in self._seen_hashes:
                if hamming_distance(sh, existing_sh) <= self._threshold:
                    return True, "simhash_dup"
            self._seen_hashes[sh] = url_hash

        return False, ""


def compute_uid(title: str, content: str, source_url: str) -> str:
    return hashlib.sha256(
        f"{title}|{content[:500]}|{source_url}".encode()
    ).hexdigest()[:16]
