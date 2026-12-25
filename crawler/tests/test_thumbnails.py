"""썸네일 보충 테스트 — run with:  python crawler/tests/test_thumbnails.py

디시인사이드·루리웹처럼 목록에 사진이 없는 글의 본문에서 대표 이미지를 찾고,
이미 확인한 글(thumb_checked)은 다시 열지 않으며, 회차당 상한(budget)을 지키는지
네트워크 없이 확인합니다.
"""
from __future__ import annotations

import sys
from datetime import datetime, timedelta
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hotdeal_crawler.models import Deal  # noqa: E402
from hotdeal_crawler.runner import backfill_thumbnails, merge_with_previous  # noqa: E402
from hotdeal_crawler.sources.dcinside import DcinsideSource  # noqa: E402
from hotdeal_crawler.sources.ruliweb import (  # noqa: E402
    RuliwebSource, detail_thumbnail as ruliweb_thumb, image_from_detail,
)

RULIWEB_MD = """Title: [로지텍코리아] G560 스피커

Markdown Content:
[![루리웹](https://img.ruliweb.com/img/2016/common/ruliweb_bi.png)](https://www.ruliweb.com/)
![프로필](https://i1.ruliweb.com/profile/E/505800044C4375002E)
![상품 사진](https://i2.ruliweb.com/img/26/12/25/1a2ad0bb79a3f628.webp)
![상품 사진 2](https://i2.ruliweb.com/img/26/12/25/1a2ad0bfc693f628.webp)
"""

DC_VIEW = """<html><body><div class="writing_view_box">
  <img class="og-img" src="https://example.com/og.png"/>
  <img src="https://dcimg7.dcinside.co.kr/viewimage.php?id=post&amp;no=bb"/>
</div></body></html>"""


class FakeResult:
    def __init__(self, ok: bool, text: str = ""):
        self.ok = ok
        self.text = text


class FakeFetcher:
    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    def get(self, url: str, headers=None, referer=None, **kwargs):
        self.calls.append(("get", url))
        return FakeResult(True, DC_VIEW)

    def get_markdown(self, url: str, **kwargs):
        self.calls.append(("md", url))
        return FakeResult(True, RULIWEB_MD)


def deal(source: str, native_id: str, posted: datetime, thumbnail=None, checked=False) -> Deal:
    return Deal(
        source=source,
        source_label=source,
        native_id=native_id,
        title="테스트 딜 1,000원",
        url=f"https://example.com/{source}/{native_id}",
        posted_at=posted,
        thumbnail=thumbnail,
        mall="",
        category="",
        thumb_checked=checked,
    )


def main() -> int:
    checks = []

    # 루리웹 상세 마크다운에서 본문 첫 사진만 고르고, 로고·프로필은 건너뜁니다.
    got = image_from_detail(RULIWEB_MD)
    checks.append(("루리웹 본문 첫 이미지 추출",
                   got == "https://i2.ruliweb.com/img/26/12/25/1a2ad0bb79a3f628.webp", str(got)))
    checks.append(("로고·프로필은 이미지로 안 취급",
                   image_from_detail("![로고](https://img.ruliweb.com/img/2016/common/ruliweb_bi.png) "
                                     "![p](https://i1.ruliweb.com/profile/E/5058)") is None, "None"))
    checks.append(("루리웹은 처음부터 리더 프록시 사용", RuliwebSource.force_jina is True, "force_jina"))

    # 디시인사이드: 말머리에 사진 표시가 없으면 이미 확인한 글로 표시됩니다.
    src = DcinsideSource()
    html = """
<table><tbody>
<tr class="ub-content us-post" data-no="1" data-type="icon_txt">
  <td class="gall_num">1</td><td class="gall_subject">일반</td>
  <td class="gall_tit"><a href="/m/1">글 제목 1,000원</a></td>
  <td class="gall_date" title="2026-12-25 10:00:00">10:00</td>
</tr>
<tr class="ub-content us-post" data-no="2" data-type="icon_pic">
  <td class="gall_num">2</td><td class="gall_subject">일반</td>
  <td class="gall_tit"><a href="/m/2">사진 글 제목 2,000원</a></td>
  <td class="gall_date" title="2026-12-25 10:01:00">10:01</td>
</tr>
</tbody></table>"""
    parsed = {d.native_id: d for d in src.parse(html, "https://gall.dcinside.com/mgallery/board/lists/?id=hotdeal1&page=1")}
    checks.append(("디시 텍스트 글은 확인완료 표시",
                   parsed["hotdeal1-1"].thumb_checked is True, str(parsed["hotdeal1-1"].thumb_checked)))
    checks.append(("디시 사진 글은 아직 확인 전",
                   parsed["hotdeal1-2"].thumb_checked is False, str(parsed["hotdeal1-2"].thumb_checked)))

    # backfill: 이월된 글의 본문을 열어 채우고, 확인된 글은 건너뜁니다.
    t0 = datetime(2026, 12, 25, 12, 0)
    deals = [
        deal("dcinside", "hotdeal1-11", t0, checked=False),
        deal("dcinside", "hotdeal1-12", t0, checked=True),     # 사진 없는 걸로 확인됨 → 건너뜀
        deal("ruliweb", "110198", t0, checked=False),
        deal("ruliweb", "110199", t0, thumbnail="https://i2.ruliweb.com/img/26/12/25/x.webp"),
    ]
    fetcher = FakeFetcher()
    filled = backfill_thumbnails(deals, budgets={"dcinside": 5, "ruliweb": 5}, fetcher=fetcher)
    checks.append(("backfill 로 채운 수", filled == 2, str(filled)))
    checks.append(("디시 본문에서 썸네일 채움",
                   deals[0].thumbnail == "https://dcimg7.dcinside.co.kr/viewimage.php?id=post&no=bb",
                   str(deals[0].thumbnail)))
    checks.append(("디시 확인완료 표시", deals[0].thumb_checked is True, str(deals[0].thumb_checked)))
    checks.append(("확인된 글은 다시 안 엶",
                   all(u != "https://example.com/dcinside/hotdeal1-12" for _, u in fetcher.calls),
                   str(fetcher.calls)))
    checks.append(("루리웹 썸네일 채움",
                   deals[2].thumbnail == "https://i2.ruliweb.com/img/26/12/25/1a2ad0bb79a3f628.webp",
                   str(deals[2].thumbnail)))
    checks.append(("썸네일 있는 글은 요청 안 함",
                   len(fetcher.calls) == 2, str(fetcher.calls)))

    # 예산을 넘지 않습니다.
    many = [deal("ruliweb", str(i), t0 - timedelta(minutes=i), checked=False)
            for i in range(5)]
    f2 = FakeFetcher()
    backfill_thumbnails(many, budgets={"ruliweb": 2, "dcinside": 0}, fetcher=f2)
    checks.append(("회차당 상한 지킴", len(f2.calls) == 2, str(f2.calls)))

    # 실패한 요청은 확인완료로 표시하지 않아 다음 회차에 다시 시도합니다.
    class FailFetcher(FakeFetcher):
        def get_markdown(self, url, **kwargs):
            self.calls.append(("md", url))
            return FakeResult(False, "")

    fail_deal = deal("ruliweb", "999", t0, checked=False)
    backfill_thumbnails([fail_deal], budgets={"ruliweb": 1, "dcinside": 0}, fetcher=FailFetcher())
    checks.append(("실패한 글은 다음 회차에 재시도",
                   fail_deal.thumb_checked is False and fail_deal.thumbnail is None,
                   f"checked={fail_deal.thumb_checked}, thumb={fail_deal.thumbnail}"))

    # merge가 thumb_checked 를 이월합니다.
    previous = [{"id": "ruliweb-110198", "source": "ruliweb", "source_label": "루리웹",
                 "title": "이월 글", "url": "https://bbs.ruliweb.com/read/110198",
                 "posted_at": "2026-12-25T10:00:00+09:00", "thumb_checked": True}]
    merged = merge_with_previous([], previous)
    checks.append(("thumb_checked 이월", merged and merged[0].thumb_checked is True,
                   str(merged[0].thumb_checked) if merged else "없음"))

    # 목록에서 다시 긁힌(new) 글도 지난 회차 썸네일·확인표시를 잇습니다.
    fresh = deal("ruliweb", "110198", t0, thumbnail=None, checked=False)
    prev_with_thumb = [{"id": "ruliweb-110198", "source": "ruliweb", "source_label": "루리웹",
                        "title": "이월 글", "url": "https://example.com/ruliweb/110198",
                        "thumbnail": "https://i2.ruliweb.com/img/26/12/25/x.webp",
                        "thumb_checked": True, "raw_category": "음식",
                        "posted_at": "2026-12-25T10:00:00+09:00"}]
    merged2 = merge_with_previous([fresh], prev_with_thumb)
    checks.append(("다시 긁힌 글도 썸네일 유지",
                   merged2[0].thumbnail == "https://i2.ruliweb.com/img/26/12/25/x.webp"
                   and merged2[0].thumb_checked is True and merged2[0].raw_category == "음식",
                   f"{merged2[0].thumbnail} / {merged2[0].thumb_checked} / {merged2[0].raw_category}"))

    failed = 0
    for label, ok, detail in checks:
        failed += 0 if ok else 1
        print(f"{'✅' if ok else '❌'} {label}: {detail}")
    print(f"\n{len(checks) - failed}/{len(checks)} 통과")
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
