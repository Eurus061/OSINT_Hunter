"""NSFOCUS 博客 RSS 源 — 绿盟科技安全研究"""
from app.collector.sources.generic_rss import BaseRSSSource


class NSFOCUSRSSSource(BaseRSSSource):
    name = "NSFOCUS"
    base_url = "https://blog.nsfocus.net"
    feed_url = "https://blog.nsfocus.net/feed/"
