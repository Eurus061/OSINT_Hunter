from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    deepseek_api_key: str = ""
    deepseek_base_url: str = "https://api.deepseek.com/v1"
    llm_model: str = "deepseekv4-pro"
    llm_temperature: float = 0.1
    llm_max_tokens: int = 4096
    llm_max_concurrency: int = 3  # 针对 pro 版本的并发控制
    llm_retry_attempts: int = 3
    llm_cache_enabled: bool = True

    database_url: str = "sqlite+aiosqlite:///data/osint.db"
    cache_dir: str = "data/cache"

    crawl_concurrency: int = 5
    crawl_timeout: int = 30
    crawl_proxy: str = ""
    crawl_user_agent: str = (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0.0.0 Safari/537.36"
    )

    auto_crawl_enabled: bool = True
    auto_crawl_interval_minutes: int = 60

    sources_enabled: list[str] = []
    sources_priority: dict[str, str] = {}

    feishu_webhook_url: str = ""
    feishu_secret: str = ""
    daily_briefing_time: str = "09:00"

    report_dir: str = "data/reports"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
