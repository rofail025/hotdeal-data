# hotdeal-data

[핫딜통](https://hotdealtong.vercel.app) 이 보여 주는 핫딜 데이터를 모으는 저장소입니다.

- `crawler/` — 각 커뮤니티(클리앙·뽐뿌·어미새·아카라이브 등)에서 핫딜을 수집하는 크롤러
- `data/deals.json`, `data/status.json` — 크롤러가 갱신하는 실제 데이터 (사이트가 GitHub Raw 로 직접 읽어 갑니다)
- `.github/workflows/crawl.yml` — 5분마다 크롤러를 돌리고 바뀐 데이터를 커밋합니다

보관 기준은 개수만 봅니다 — 최신순 최대 1,500개까지 남기고, 오래됐다는 이유로 지우지는 않습니다.

사이트 코드는 [rofail025/hotdeal-moa](https://github.com/rofail025/hotdeal-moa) 에 있습니다.
