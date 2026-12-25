"""루리웹 (bbs.ruliweb.com) 유저 핫딜/예판 게시판.

목록의 `구분` 칸(`td.divsn`)이 말머리입니다 — 음식, 상품권, 게임S/W, PC/하드웨어,
취미용품 … .  같은 글이 위 "BEST" 블록과 아래 일반 목록에 두 번 나오는데 앞의 것은
구분이 BEST 라서, 나중 복사본에서 말머리를 채워 넣습니다(base._fill_missing).
"""
from __future__ import annotations

import re

from ..base import BaseSource, abs_url, clean, native_from, soup_of
from ..models import Deal
from ..normalize import parse_when

# 본문 이미지 주소.  루리웹 본문 사진은 i2.ruliweb.com/img/26/12/25/<hash>.webp 모양이고,
# 로고(img.ruliweb.com/img/2016/common/...)·프로필(i1.ruliweb.com/profile/...)은 숫자 폴더가
# 아니라 걸리지 않습니다.
_DETAIL_IMG = re.compile(
    r"https?://i\d*\.ruliweb\.com/img/\d{2,4}/\d{1,2}/\d{1,2}/[^\s\)\]\"'<>]+",
    re.IGNORECASE,
)


def image_from_detail(text: str) -> str | None:
    """상세 페이지(또는 리더 프록시 마크다운)에서 본문 첫 이미지 주소."""
    m = _DETAIL_IMG.search(text or "")
    return m.group(0) if m else None


def detail_thumbnail(fetcher, deal: Deal) -> tuple[str | None, bool]:
    """이월된 글의 상세 페이지를 읽어 대표 이미지를 찾습니다.  (썸네일, 확인완료 여부)"""
    res = fetcher.get_markdown(deal.url)
    if not res.ok:
        return None, False
    return image_from_detail(res.text), True


class RuliwebSource(BaseSource):
    key = "ruliweb"
    label = "루리웹"
    list_urls = ("https://bbs.ruliweb.com/market/board/1020",)
    # 게시판이 직접 운영하는 "베스트" 탭 (목록 상단 BEST 블록과 같은 글).
    popular_urls = ("https://bbs.ruliweb.com/market/board/1020?view_best=1",)
    use_jina = True          # the site drops packets from outside Korea
    force_jina = True        # 직접 요청은 50초 타임아웃만 버리므로 바로 프록시
    native_patterns = (r"/read/(\d+)",)

    def parse(self, html: str, url: str) -> list[Deal]:
        s = soup_of(html)
        deals: list[Deal] = []
        for row in s.select("table.board_list_table tr.table_body"):
            classes = " ".join(row.get("class") or [])
            if "notice" in classes or "daewon_ad" in classes:
                continue
            subject = row.select_one("td.subject a.subject_link")
            if not subject:
                continue
            title = clean(subject.get_text(" "))
            href = abs_url(url, subject.get("href")).rstrip("?")
            if not title or "통합 공지" in title or "이용 규칙" in title:
                continue
            time_cell = row.select_one("td.time")
            posted = parse_when(clean(time_cell.get_text()) if time_cell else None)
            divsn = row.select_one("td.divsn")
            raw_cate = clean(divsn.get_text(" ")) if divsn else ""
            if raw_cate in ("공지", "AD", "BEST", ""):
                raw_cate = None
            deals.append(
                Deal(
                    source=self.key,
                    source_label=self.label,
                    native_id=native_from(href, self.native_patterns),
                    title=title,
                    url=href,
                    thumbnail=None,
                    posted_at=posted,
                    raw_category=raw_cate,
                    mall="",
                    category="",
                )
            )
        return deals
