"""时钟拦截器 — 录制/冻结 datetime.now"""

import logging
from datetime import datetime, timezone
from typing import Optional

logger = logging.getLogger(__name__)


class FrozenClock:
    """冻结时间 — 使 datetime.now() 返回固定值"""

    def __init__(self, frozen_at: Optional[datetime] = None):
        self._frozen_at = frozen_at or datetime(2026, 5, 17, 10, 0, 0, tzinfo=timezone.utc)
        self._original_now = None

    def now(self, tz=None):
        if tz:
            return self._frozen_at.astimezone(tz)
        return self._frozen_at

    def utcnow(self):
        return self._frozen_at

    def __enter__(self):
        import datetime as dt
        self._original_now = dt.datetime.now
        dt.datetime.now = self.now
        dt.datetime.utcnow = self.utcnow
        return self

    def __exit__(self, *args):
        import datetime as dt
        if self._original_now:
            dt.datetime.now = self._original_now
            dt.datetime.utcnow = dt.datetime.utcnow
        self._original_now = None


def freeze_clock(iso_time: str = "2026-05-17T10:00:00Z"):
    """上下文管理器: 冻结时间为指定值"""
    frozen_dt = datetime.fromisoformat(iso_time.replace("Z", "+00:00"))
    return FrozenClock(frozen_dt)
