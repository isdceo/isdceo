# r1-wood — 2026-12-08(화) 라운드, 지침 v2 (캐시 우드 철학 분석가 페르소나)

자료 확보 시각(공통): 2026-12-08T07:11:22+09:00 (확보 직후 `date -Iseconds` 실측). 08:30 KST 이후 정보 미사용.
공통 자료: snapshot.json sha256 e611ac3e…3897 확인. 진행자 일정표 확인(거시·실적·배당락 모두 "확인 못함").

## KR — 373220 LG에너지솔루션 (매수 카드)

1. 구간: 기준 12/07 종가 302,000원(research.py close, 12/07 세션) → 평가 12/08 15:30 종가. 지수 KOSPI 12/07 종가 5,223.94(research.py macro).
2. 일정 점검: 구간 안 실적 발표 없음(확인 못함 수준 — 공시 목록에 실적 예고 없음). 배당락 확인 못함(스냅샷 공시에 해당 없음). 보호예수·대주주 매도 공시: 스냅샷 공시 목록에 없음. 한국 거시(금통위·수출) 구간 안 일정 확인 못함. 미국: FOMC 12/09(수), CPI 12/10(목) — 구간 밖(CNBC 12/07 라이브 블로그 기준).
   - 스냅샷 DART 공시에 LG엔솔 관련 건은 12/01 "[기재정정]유상증자결정(종속회사의주요경영사항)"뿐. 12/07 생산중단 관련 공시는 Korea Times가 "regulatory filing Monday"라고 보도했으나 스냅샷(카테고리 제한)에는 없어 **공시 미확인**.
3. 바깥 관점(일반론): 운영 사고(사이버공격·화재 등)로 하루 급락한 종목은 복구 진행이 확인되면 다음 거래일 일부 되돌림이 나오는 경향이 있다는 것이 일반론이다(숫자 출처 없음).
4. 안쪽 관점:
   - 12/06(일) 새벽 사이버공격 감지 → 15개 글로벌 공장 전부 선제 가동중단(Korea Times 12/07 11:04 KST). 12/07 장중 저가 293,500원, 종가 302,000원(전일 310,500원 대비 -2.7%). 같은 날 KOSPI는 5,241.55→5,223.94(-0.34%)라 약 2.4%p 언더퍼폼.
   - **장 마감 뒤 새 사건(호재)**: 12/07 15:00 KST 7/15 공장 재가동 → 12/07 22:00 KST 기준 10/15 공장 "시스템 복구 완료·생산 재개"(BleepingComputer 인용 회사 성명). 즉 KR 장 마감(15:30) 이후 확인된 복구 진척이 아직 가격에 반영되지 않았다.
   - UBS: 미국 공장 중단 비용은 하루 약 260만 달러 수준의 세액공제 손실로 추정, 조기 재개 시 EV 배터리 출하 영향 제한적(finscans 12/07). 재고가 단기 공급 차질을 완충할 것이라는 보도.
   - 렌즈: 에너지 저장(ESS·EV 배터리)은 라이트의 법칙이 가장 선명한 S-곡선 플랫폼. 가격은 1개월 -10.5%, 52주 고점 대비 -30%(stock_data.py, 12/07 기준)로 "이미 며칠 오른 테마"가 아니다. 장기 TAM 논리는 혁신 기업 필터로만 쓰고, 오늘 점수 근거는 '복구 진척'이라는 새 사건이다.
   - 시장 배경: 미국 12/07 나스닥 -1.49%, 엔비디아 -5%, 마이크론 하향·브로드컴·AMD 급락(CNBC 12/07). KOSPI는 반도체 비중이 커 하방 압력 가능 → 반도체와 무관한 복구 반등 종목이 상대적으로 유리할 수 있다.
5. 반대 시나리오: 테슬라가 12/07 SpaceX 합병 결렬로 -10% 넘게 급락했고 미국 AI 전력·에너지(블룸에너지 등)도 약세 — 2차전지 섹터 심리가 같이 눌리면 복구 뉴스가 묻히고 지수보다 더 빠질 수 있다. 또는 나머지 5개 공장 지연·데이터 유출 협박 등 추가 악재.

판단: p_beat 0.55, exp_excess +0.4%p.

## US — 관망(WATCH)

- 구간: 기준 12/07 종가 → 평가 12/08 종가(KST 12/09 06:00). SPY 기준 종가는 research.py에서 HTTP 429로 **확인 못함**.
- 내 렌즈(S-곡선 위 + 평가 구간 직전 새로 확인된 사건)에 맞는 유니버스 종목을 찾지 못했다.
  - 12/07 장 마감 후 실적: NAVN·BRZE·AVAV(StockTitan 캘린더) — 모두 유니버스 밖.
  - 테슬라: SpaceX 합병 결렬은 12/07 프리마켓(06:14 ET 경) 사건이라 이미 -10% 반영 — 구간 안 새 사건 없음.
  - 엔비디아: 10-Q 지연·지배구조 조사, 헌 CEO 목요일 비공개 청문 — 악재 지속, 새 호재 없음.
  - 삼성전자의 모덱서스(구 Modine, MOD) 150억 달러 인수 협상: 12/04 보도, MOD는 유니버스 밖.
  - 비트코인 반등(약 46,000달러대)은 기업 사건이 아님; MSTR은 장후 -5.2%로 신호 혼재.
- 거시: FOMC 12/09 25bp 인상 기대(CME 약 94.6%), CPI 12/10 — 구간 밖이지만 구간 안에서는 이벤트 대기 + AI 인프라 매도 연장 가능성. 방향 근거 없음 → 관망.
- 규칙 확인: 이번 주 실제 종목 0건 + 남은 개장일 3일 = 3 ≥ 2 → 관망 가능.

## 출처
- KR 기준 종가·KOSPI: tools/research.py close/macro (Yahoo), as_of 2026-12-07
- https://www.koreatimes.co.kr/business/tech-science/20261207/lg-energy-solution-suspends-global-production-operations-after-cyberattack (as_of 2026-12-07)
- https://www.bleepingcomputer.com/news/security/lg-energy-solution-cyberattack-disrupts-global-production/ (as_of 2026-12-07, 22:00 KST 업데이트 포함)
- https://finscans.com/news/2026/12/07/lg-energy-solution-shares-slip-55-after-cyberattack-halts (as_of 2026-12-07)
- https://finance.yahoo.com/markets/stocks/articles/lg-energy-solution-shares-hit-023724675.html (as_of 2026-12-07)
- https://www.cnbc.com/2026/12/06/stock-market-today-live-updates.html (as_of 2026-12-07)
- https://finance.yahoo.com/markets/stocks/articles/dow-p-500-futures-nasdaq-035227776.html (as_of 2026-12-06)
- https://www.stocktitan.net/articles/earnings-calendar-week-of-december-7-2026 (as_of 2026-12-04)
- https://dealroom.co/news/179082-samsung-nears-15b-cash-deal-for-data-centre-cooling-maker-modexus-its-bi/ (as_of 2026-12-04)

교육·토론용 분석이며 투자 권유가 아님.
