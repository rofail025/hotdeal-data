"""보관 상한(cap) 테스트 — run with:  python crawler/tests/test_cap.py

사이트가 GitHub Raw 에서 그대로 읽어 가는 data/deals.json 의 보관 상한이
3,000개(DEFAULT_CAP)로 늘어난 뒤에도

  · 새로 긁은 글이 먼저 남고, 모자란 만큼만 이월분이 채우는지
  · 상한을 넘는 이월분은 최신순으로 잘리는지
  · write_outputs 가 기본값으로 3,000개까지 쓰는지

를 네트워크 없이 확인합니다.
"""
from __future__ import annotations

import sys
import tempfile
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hotdeal_crawler.models import Deal  # noqa: E402
from hotdeal_crawler.base import SourceResult  # noqa: E402
from hotdeal_crawler.runner import (  # noqa: E402
    DEFAULT_CAP, merge_with_previous, write_outputs,
)

NOW = datetime(2026, 12, 15, 22, 0)


def new_deal(n: int) -> Deal:
    return Deal(
        source="ppomppu",
        source_label="뽐뿌",
        native_id=f"new{n}",
        title=f"새로 긁은 딜 {n} (9,900원/무료)",
        url=f"https://www.ppomppu.co.kr/zboard/view.php?id=ppomppu&no=9{n:05d}",
        mall="",
        category="",
        posted_at=NOW - timedelta(minutes=n),
    )


def old_row(n: int) -> dict:
    posted = NOW - timedelta(hours=1, minutes=n)
    return {
        "id": f"ppomppu-8{n:05d}",
        "source": "ppomppu",
        "source_label": "뽐뿌",
        "title": f"이월된 딜 {n} (8,900원/무료)",
        "url": f"https://www.ppomppu.co.kr/zboard/view.php?id=ppomppu&no=8{n:05d}",
        "price_text": "8,900원",
        "price_num": 8900,
        "posted_at": posted.isoformat(),
        "crawled_at": posted.isoformat(),
    }


def main() -> int:
    checks = []
    checks.append(("기본 상한 3,000개", DEFAULT_CAP == 3000, str(DEFAULT_CAP)))

    # 새 글 40개 + 이월 후보 4,000개 → 3,000개까지만 남고, 새 글이 먼저.
    fresh = [new_deal(i) for i in range(40)]
    previous = [old_row(i) for i in range(4000)]
    merged = merge_with_previous(fresh, previous)
    kept_new = sum(1 for d in merged if d.url in {f.url for f in fresh})
    checks.append(("상한까지만 남김", len(merged) == DEFAULT_CAP, f"{len(merged)}개"))
    checks.append(("새로 긁은 글 먼저", kept_new == 40, f"{kept_new}개"))
    carried = [d for d in merged if d.url in {row["url"] for row in previous}]
    dropped_oldest = {row["url"] for row in previous[DEFAULT_CAP - 40:]}
    checks.append((
        "이월분은 최신순으로 채움(오래된 것부터 잘림)",
        len(carried) == DEFAULT_CAP - 40 and not (dropped_oldest & {d.url for d in carried}),
        f"이월 {len(carried)}개 · 가장 오래된 이월 {carried[-1].posted_at if carried else '없음'}",
    ))
    checks.append((
        "최신순 정렬 유지",
        all(
            (merged[i].posted_at or datetime.min) >= (merged[i + 1].posted_at or datetime.min)
            for i in range(len(merged) - 1)
        ),
        "정렬 이상 없음",
    ))

    # 상한을 직접 지정하면 그 값이 우선한다(테스트·수동 조절용).
    small = merge_with_previous([], previous[:50], cap=20)
    checks.append(("cap 직접 지정", len(small) == 20, f"{len(small)}개"))

    # write_outputs 기본값으로도 파일에 3,000개가 넘지 않게 쓴다.
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        import json
        (out / "deals.json").write_text(
            json.dumps({"deals": previous}, ensure_ascii=False), encoding="utf-8")
        payload = write_outputs([SourceResult(name="ppomppu", label="뽐뿌", status="ok")],
                                out, merge=True)
        written = json.loads((out / "deals.json").read_text(encoding="utf-8"))
        checks.append(("write_outputs 기본 상한", payload["count"] <= DEFAULT_CAP,
                       f"{payload['count']}개"))
        checks.append(("저장 파일 개수 일치", len(written["deals"]) == payload["count"],
                       f"{len(written['deals'])}개"))

    failed = 0
    for label, ok, detail in checks:
        failed += 0 if ok else 1
        print(f"{'✅' if ok else '❌'} {label}: {detail}")
    print(f"\n{len(checks) - failed}/{len(checks)} 통과")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
