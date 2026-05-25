"""P2: 调度器 — 作业注册/移除"""

import json
from unittest.mock import MagicMock

import pytest


class TestSchedulerJobs:
    """调度器作业管理"""

    def test_add_crawl_job(self, monkeypatch):
        """添加爬取作业"""
        mock_scheduler = MagicMock()
        monkeypatch.setattr("app.scheduler.scheduler", mock_scheduler)

        from app.scheduler import add_crawl_job
        from app.database.models import CrawlSchedule

        sched = CrawlSchedule(
            id="test-sched-001",
            name="Test Crawl",
            enabled=True,
            keywords_json=json.dumps(["test", "CVE"]),
            time_range="24h",
            target_type="all",
            interval_minutes=60,
        )

        add_crawl_job(sched)
        mock_scheduler.add_job.assert_called_once()

    def test_disabled_schedule_not_added(self, monkeypatch):
        """禁用的调度不注册作业"""
        mock_scheduler = MagicMock()
        monkeypatch.setattr("app.scheduler.scheduler", mock_scheduler)

        from app.scheduler import add_crawl_job
        from app.database.models import CrawlSchedule

        sched = CrawlSchedule(
            id="test-sched-disabled",
            name="Disabled",
            enabled=False,
            keywords_json=json.dumps(["test"]),
            time_range="6h",
            target_type="all",
            interval_minutes=120,
        )

        add_crawl_job(sched)
        mock_scheduler.add_job.assert_not_called()

    def test_remove_crawl_job(self, monkeypatch):
        """移除爬取作业"""
        mock_scheduler = MagicMock()
        monkeypatch.setattr("app.scheduler.scheduler", mock_scheduler)

        from app.scheduler import remove_crawl_job
        remove_crawl_job("test-sched-001")
        mock_scheduler.remove_job.assert_called_once_with("crawl_test-sched-001")

    def test_remove_nonexistent_job(self, monkeypatch):
        """移除不存在的作业不应报错"""
        mock_scheduler = MagicMock()
        mock_scheduler.remove_job.side_effect = Exception("Job not found")
        monkeypatch.setattr("app.scheduler.scheduler", mock_scheduler)

        from app.scheduler import remove_crawl_job
        remove_crawl_job("nonexistent")  # 不应抛异常

    def test_add_briefing_job_no_webhook(self, monkeypatch):
        """无 webhook URL 时跳过注册"""
        mock_scheduler = MagicMock()
        monkeypatch.setattr("app.scheduler.scheduler", mock_scheduler)
        monkeypatch.setattr("app.config.settings.feishu_webhook_url", "")

        from app.scheduler import add_briefing_job
        from app.database.models import BriefingSchedule

        sched = BriefingSchedule(
            id="brief-test",
            name="Test Briefing",
            enabled=True,
            push_time="09:00",
            feishu_webhook_url=None,
        )

        add_briefing_job(sched)
        mock_scheduler.add_job.assert_not_called()

    def test_remove_briefing_job(self, monkeypatch):
        mock_scheduler = MagicMock()
        monkeypatch.setattr("app.scheduler.scheduler", mock_scheduler)

        from app.scheduler import remove_briefing_job
        remove_briefing_job("brief-test")
        mock_scheduler.remove_job.assert_called_once_with("briefing_brief-test")
