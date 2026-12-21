# 2026-12-22 라운드 r1 — wood (캐시 우드 철학 분석가 페르소나, 지침 v2)

교육·토론용 분석이며 투자 권유가 아니다.

## 0. 공통 자료 점검
- snapshot.json sha256 0c3ea2f5...c1d2 일치 확인. DART disclosures 오류(0건), corporate_actions_upcoming 없음.
- 진행자 일정표: 거시·실적·배당락 모두 "확인 못함".
- research.py: KOSPI 12/21 기준 5290.34, SPY 12/21 기준 731.48, 미 10년물 5.01, 원/달러 1333.04 (retrieved 07:06:12+09:00).
- research.py dart: DART_API_KEY 없음으로 조회 불가 → 한국 공시는 모두 "공시 미확인".

## 1. US — SPCX (Space Exploration Technologies Corp.)

### 구간
기준 12/21 정규장 종가(KST 12/22 06:00) → 평가 12/22 정규장 종가(KST 12/23 06:00). 기준 종가 151.77달러(research.py, 12/21 종가).

### 일정 점검
- 실적: 구간 안 SPCX 실적 없음(확인한 일정 자료에 없음). 12/22 실적은 Paychex 장전, KB Home 장후(Investing.com 주간 프리뷰, 12/20 게재).
- 거시: 11월 PCE·Q3 GDP 3차는 12/23(구간 밖). 12/22 주요 지표 확인 못함.
- 배당락·지수변경·보호예수: 확인 못함.
- 구간 안 이벤트: Starship Flight 16 상단(Ship 43) 타워 캐치 예정 — 발사 21:14:56 UTC + 약 22시간 32분 = 12/22 약 19:47 UTC(미 동부 약 14:47), 즉 평가 장중. 놓치면 같은 날 16:00~17:15 ET 예비창(장 마감 뒤), 그 뒤는 1/4로 미룸.

### 바깥 관점 (일반론)
장 마감 직후 나온 확인된 호재는 다음 날 개장 갭으로 일부 반영되고, 장중 이벤트를 앞둔 고변동 종목은 결과에 따라 양방향으로 크게 움직인다는 것이 일반론이다(출처 없음, 숫자 없음).

### 안쪽 관점
- 12/21 16:14 ET 발사, 16:25 ET 무렵 Super Heavy 부스터(B23) 타워 캐치 성공(Space.com 라이브, Seeking Alpha 12/21 16:26 ET, Wikipedia). 기준 종가(16:00 ET) 이후 사건 → 기준가에 미반영. 판정: 호재. 15차(11/14)는 상단 캐치 성공·부스터 손실이었으므로 이번엔 남은 반쪽(부스터) 확인.
- 상단은 궤도 진입 후 Starlink V3 24기 배포 시작(Space.com 21:56 UTC). 판정: 호재.
- 기준일 장중 -1.45%(금요일 154.00 → 151.77): 발사 전 위험 축소로 보이며, 1개월 +9.64%, 52주 고점 대비 -28.2%, 50일선(141.81) 위(stock_data.py, 12/21 기준).
- 렌즈: 완전 재사용은 발사 단가를 라이트의 법칙 곡선 아래로 끌어내리는 핵심 사건 — 우주 S-곡선 위의 '오늘 새로 확인된 사건'. (5년 TAM 논리는 혁신 기업 여부 필터로만 사용.)

### 반대 시나리오
상단 재진입·캐치가 실패(기체 손실)하면 장중 14:47 ET 전후로 급락; 혹은 부스터 캐치가 개장 갭에 다 반영된 뒤 "뉴스에 판다"로 밀림.

### 숫자
p_beat 0.60, exp_excess +1.2%p (추정).

## 2. KR — 관망(WATCH)

### 구간
기준 12/21 15:30 종가 → 평가 12/22 15:30 종가, 지수 KOSPI(12/21 기준 5290.34).

### 근거
- 12/21 장 마감 뒤~12/22 개장 전 공시 기사(서울파이낸스 12/22 07:00, 세이프머니 12/21 17:00)를 훑었으나 유니버스 안에서 혁신 플랫폼(AI·로봇·에너지저장·유전체) 위의 '새로 확인된 사건'이 뚜렷한 종목이 없다.
  - 리가켐바이오: LCB43 FDA IND '신청'(승인 아님) — 촉매 약함. 공시 미확인.
  - 현대건설: 새만금 AI 데이터센터 출자 555.5억원 — 시공사 출자, 혁신 노출 간접, 같은 날 중대재해 보고. 공시 미확인.
  - 한화에어로스페이스: 방사청 8,611억원 대공포 등 공급계약(세이프머니) — 방산 정기 계약 성격, 내 렌즈 밖. 공시 미확인.
- 우주 테마(쎄트렉아이 1개월 +51.7%, 인텔리안테크 +61.3%, 한화시스템 +53.3%, stock_data.py 12/21 기준)는 스타십 부스터 캐치라는 해외 사건이 있으나 직접 계약·실적이 아니고 이미 크게 오른 테마 → v2 렌즈상 제외.
- 미국 12/21 장중 반도체 장비주(KLAC·AMAT·LRCX) 약 -5%(TheStreet 12:25 ET, 대중 장비 수출 제한 법안 하원 표결 앞두고), 표결 결과 확인 못함 → 한국 반도체 하루 방향 판단 근거 부족.
- 관망 가능 조건 충족(0건 + 남은 개장일 2일 = 2).

### 반대 시나리오
KOSPI가 상승 마감하면 관망 초과수익은 -지수수익률로 손해.

## 출처 (retrieved_at 공통: 2026-12-22T07:09:29+09:00, research.py 행은 기록 시각)
- research.py close SPCX (Yahoo chart) as_of 2026-12-21, retrieved 2026-12-22T07:08:04+09:00
- research.py macro (KOSPI/SPY) as_of 2026-12-21, retrieved 2026-12-22T07:06:12+09:00
- https://www.space.com/news/live/spacex-starship-flight-16-live-updates-december-21-2026-starship-launch-double-landing-attempt (as_of 2026-12-21)
- https://seekingalpha.com/news/4685507-spacex-catches-starship-booster-on-flight-16-advancing-fully-reusable-rocket-ambitions (as_of 2026-12-21)
- https://en.wikipedia.org/wiki/Starship_flight_16 (as_of 2026-12-21, 22:02 UTC 편집)
- https://www.investing.com/news/stock-market-news/investingcoms-stocks-to-watch-in-the-week-ahead-december-2125-2026-5097170 (as_of 2026-12-20)
- https://financefeeds.com/spacex-spcx-stock-154-monday-starship-flight-16-second-attempt-after-fuel-leak-scrub-bull-172-bear-141/ (as_of 2026-12-21)
- https://pro.thestreet.com/stock-market-today/2026-12-21 (as_of 2026-12-21)
- https://www.seoulfn.com/news/articleView.html?idxno=646412 (as_of 2026-12-21, 게재 12/22 07:00)
- https://www.safemoney.co.kr/news/articleView.html?idxno=31870 (as_of 2026-12-21, 게재 12/21 17:00)
