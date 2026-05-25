"""嘶吼 RSS 源 — 网络安全新媒体"""
from app.collector.sources.generic_rss import BaseRSSSource


class SihouRSSSource(BaseRSSSource):
    name = "嘶吼"
    base_url = "https://www.4hou.com"
    feed_url = "https://www.4hou.com/feed"
