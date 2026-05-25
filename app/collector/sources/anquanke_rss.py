"""先知社区 RSS 源 — 阿里云安全技术社区"""
from app.collector.sources.generic_rss import BaseRSSSource


class AnquankeRSSSource(BaseRSSSource):
    name = "先知社区"
    base_url = "https://xz.aliyun.com"
    feed_url = "https://xz.aliyun.com/feed"
