"""Concurrency probe for CouponRepository (Task 9 bottleneck evidence).

Mirrors what Flask's threaded server does for coupon orders: several threads
call ``exists()`` and ``mark_used()`` on one shared repository. Run with:

    $env:PYTHONPATH = "src"
    .venv/Scripts/python.exe perf/coupon_contention.py

A healthy repository reports 0 errors, 0 missing rows and all usage rows stored.
"""

import argparse
import threading

from campusshop.coupons import CouponRepository


def main() -> int:
    parser = argparse.ArgumentParser()
    parser.add_argument("--threads", type=int, default=8)
    parser.add_argument("--iterations", type=int, default=400)
    args = parser.parse_args()

    repo = CouponRepository()
    errors: list[str] = []
    missing: list[tuple[int, int]] = []
    lock = threading.Lock()

    def worker(index: int) -> None:
        for iteration in range(args.iterations):
            try:
                if not repo.exists("WELCOME5"):
                    with lock:
                        missing.append((index, iteration))
                repo.mark_used(f"c{index}", "WELCOME5")
            except Exception as exc:
                with lock:
                    errors.append(f"{type(exc).__name__}: {exc}")

    threads = [threading.Thread(target=worker, args=(i,))
               for i in range(args.threads)]
    for thread in threads:
        thread.start()
    for thread in threads:
        thread.join()

    expected = args.threads * args.iterations
    rows = repo._db.execute("SELECT COUNT(*) FROM coupon_usage").fetchone()[0]
    print(f"threads={args.threads} iterations={args.iterations} "
          f"expected_rows={expected}")
    print(f"errors={len(errors)} missing_exists={len(missing)} usage_rows={rows} "
          f"success_rate={rows / expected:.1%}")
    for error in errors[:5]:
        print("ERR", error)
    for item in missing[:5]:
        print("MISS", item)
    return 0 if not errors and not missing and rows == expected else 1


if __name__ == "__main__":
    raise SystemExit(main())
