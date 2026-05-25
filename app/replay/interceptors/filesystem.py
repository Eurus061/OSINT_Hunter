"""文件系统拦截器 — 报告写入的路径重定向"""

import logging
from pathlib import Path
from typing import Optional

logger = logging.getLogger(__name__)


class TempReportDir:
    """临时报告目录 — 重定向 settings.report_dir 到临时路径"""

    def __init__(self, tmp_dir: Path):
        self._tmp_dir = Path(tmp_dir)
        self._original_dir: Optional[str] = None

    def __enter__(self):
        from app.config import settings
        self._original_dir = settings.report_dir
        self._tmp_dir.mkdir(parents=True, exist_ok=True)
        settings.report_dir = str(self._tmp_dir)
        return self

    def __exit__(self, *args):
        from app.config import settings
        if self._original_dir is not None:
            settings.report_dir = self._original_dir
        # 清理临时文件
        for f in self._tmp_dir.glob("*"):
            f.unlink(missing_ok=True)
        self._tmp_dir.rmdir()


def temp_report_dir(tmp_path: Path):
    """上下文管理器: 重定向报告输出到临时目录"""
    return TempReportDir(tmp_path)
