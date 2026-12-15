# hotdeal-data

[핫딜통](https://hotdealtong.vercel.app) 이 보여 주는 핫딜 데이터를 모으는 저장소입니다.

- `crawler/` — 각 커뮤니티(클리앙·뽐뿌·어미새·아카라이브 등)에서 핫딜을 수집하는 크롤러
- `data/deals.json`, `data/status.json` — 크롤러가 갱신하는 실제 데이터 (사이트가 GitHub Raw 로 직접 읽어 갑니다)
- `.github/workflows/crawl.yml` — 5분마다 크롤러를 돌리고 바뀐 데이터를 커밋합니다
- `crawler/notify_push.py` — 사이트에서 등록한 키워드에 맞는 새 딜을 웹 푸시로 보냅니다
  (Supabase `push_subscriptions` · `push_sent_deals` 사용, 환경변수가 없으면 조용히 건너뜀)

보관 기준은 개수만 봅니다 — 최신순 최대 3,000개(`DEFAULT_CAP`)까지 남기고, 오래됐다는 이유로 지우지는 않습니다.

분류는 `식품` · `디지털/PC` · `가전제품` · `의류` · `신발/잡화` · `뷰티/미용` ·
`생활/주방` · `도서/티켓` · `유아동/반려` · `기타` 10개이고, 사이트의 `인기`
탭은 게시판이 직접 고른 인기글·베스트 피드에서 온 글(`is_popular`)을 모아 보여 줍니다.
기존 데이터의 카테고리를 다시 매길 때는 `python crawler/migrate_categories.py` 를 씁니다.

사이트 코드는 [rofail025/hotdeal-moa](https://github.com/rofail025/hotdeal-moa) 에 있습니다.

## 키워드 푸시 알림

`crawler/notify_push.py` 는 크롤러가 데이터를 커밋한 **뒤에** 따로 실행합니다.
필요한 Secrets 는 `SUPABASE_URL`, `SUPABASE_SECRET_KEY`, `VAPID_PUBLIC_KEY`, `VAPID_PRIVATE_KEY`
(선택: `VAPID_SUBJECT`) 이고, 하나라도 없으면 아무 것도 하지 않고 끝나므로 크롤러 실행에는 영향이 없습니다.

```bash
python crawler/notify_push.py                # 실제 발송
python crawler/notify_push.py --dry-run      # 누구에게 무엇을 보낼지 미리보기
python crawler/tests/test_notify_push.py     # 발송 로직 테스트 (네트워크 없이)
```

같은 딜을 두 번 보내지 않도록 `push_sent_deals` 에 기록하고, 만료된 구독(`410`/`404`)은 자동으로 지웁니다.
