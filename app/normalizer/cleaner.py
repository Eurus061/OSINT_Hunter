import re

_HTML_RE = re.compile(r'<[^>]+>')
_MULTI_SPACE_RE = re.compile(r'\s+')
_CTRL_CHAR_RE = re.compile(r'[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]')


def clean_html(text: str) -> str:
    return _HTML_RE.sub(' ', text)


def normalize_text(text: str) -> str:
    text = _CTRL_CHAR_RE.sub('', text)
    text = _MULTI_SPACE_RE.sub(' ', text)
    return text.strip()
