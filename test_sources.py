"""Quick test: run each intelligence source and report results."""
import asyncio
import sys
from app.collector.engine import ScraplingEngine
from app.collector.base import CrawlRequest


async def test_source(cls):
    name = getattr(cls, "name", cls.__name__)
    request = CrawlRequest(
        keywords=["vulnerability", "exploit", "ransomware", "CVE", "malware", "APT", "零日", "漏洞"],
        time_range="7d",
        max_items_per_source=10,
        crawl_timeout=60,
    )
    source = cls(request)
    items = []
    try:
        async for item in source.search():
            items.append(item)
    except Exception as e:
        return name, 0, str(e)[:120]
    return name, len(items), None


async def main():
    classes = ScraplingEngine.get_default_source_classes()
    print(f"Testing {len(classes)} sources...\n")

    # Run sources sequentially with a timeout
    results = []
    for cls in classes:
        name = getattr(cls, "name", cls.__name__)
        print(f"  [{name}] fetching...", end=" ", flush=True)
        try:
            name, count, err = await asyncio.wait_for(test_source(cls), timeout=90)
            if err:
                print(f"ERROR: {err}")
            else:
                print(f"OK ({count} items)")
            results.append((name, count, err))
        except asyncio.TimeoutError:
            print(f"TIMEOUT")
            results.append((name, 0, "Timeout (90s)"))

    print(f"\n{'='*60}")
    print(f"Summary:")
    total_items = 0
    ok_count = 0
    for name, count, err in results:
        status = "OK" if err is None else f"FAIL: {err}"
        print(f"  {name}: {count} items — {status}")
        if err is None and count > 0:
            ok_count += 1
        total_items += count
    print(f"\nTotal: {total_items} items from {ok_count}/{len(results)} working sources")

    # Also test the full engine
    print(f"\n{'='*60}")
    print(f"Testing full ScraplingEngine integration...")
    engine = ScraplingEngine(source_classes=classes, concurrency=4)
    request = CrawlRequest(
        keywords=["vulnerability", "exploit", "CVE"],
        time_range="7d",
        max_items_per_source=5,
        crawl_timeout=120,
    )
    engine_items = []
    try:
        async for item in engine.collect(request):
            engine_items.append(item)
        print(f"Engine collected {len(engine_items)} items total")
        for stat in engine.stats:
            print(f"  {stat.name}: {stat.items} items {'(error: ' + stat.error + ')' if stat.error else ''}")
    except Exception as e:
        print(f"Engine test failed: {e}")

    print(f"\nDone.")


if __name__ == "__main__":
    asyncio.run(main())
