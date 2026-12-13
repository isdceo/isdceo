# 2026-12-14 라운드 — buffett (v2) 분석 원문

시장: US만 제출. 기준 12/11 종가(KST 12/12 06:00), 평가 12/14 종가(KST 12/15 06:00). 지수 SPY(12/11 종가 705.29, research.py macro).
스냅샷 sha256 9ceeaa0b...0a08 확인. 진행자 일정표는 전 항목 "확인 못함" → 후보 종목만 직접 확인.

## 후보: OTIS (Otis Worldwide)

### 1. 구간
- 기준 12/11(금) 종가 70.95 (research.py close, 12/11 세션) → 평가 12/14(월) 정규장 종가.

### 2. 일정 점검
- 실적: 다음 실적(4Q26)은 2027년 1월 예정(Trefis 12/9) → 구간 밖.
- 배당락: 0.44달러 배당 기준일 11/13, 지급 12/11 → 구간 안 배당락 없음.
- 지수 변경·보호예수·대주주 매도: 확인 못함.
- 거시: FOMC는 12/9에 끝났고(금리 인상, Trefis 12/11 사이드바 "The Day After A Fed Hike") 12/14(월)에는 경제지표가 없다. 일정에는 리사 쿡 연준 이사 관련 백악관 조사위 회의만 있다. PPI는 12/15, 소매판매는 12/16(Finviz/Schaeffer's 12/10, 날짜는 잠정).

### 3. 바깥 관점 (일반론, 숫자 없음)
- 대형 우량주가 기업 고유 뉴스로 며칠 연속 빠진 뒤 새 악재가 없으면 다음 거래일에 일부 되돌림이 나오는 경우가 많다(단기 반전).
- 다만 시장 전체 급락 직후 주간에는 변동성이 커서 신호가 약하다.

### 4. 안쪽 관점
- 가격 흐름(stock_data.py): 12/4 79.24 → 12/7 77.75 → 12/8 73.54(-5.4%) → 12/9 73.76 → 12/10 71.72 → 12/11 70.95. 4거래일 동안 약 -10.5%. 같은 기간 S&P 500은 주간 -3.2%(TheStreet 12/11)다.
- 12/8 급락 당시 S&P 500은 +0.5%였고, 동종 업계 중앙값은 -0.3%였다. 실적이나 지수 변경은 없었다(Trefis 12/9).
- 같은 날 아침 번스타인 컨퍼런스 내용(Quartr 요약, 12/8):
  - 이사회가 CEO 후임을 찾고 있다. 주디 마크스는 2027-07-31까지 남는다.
  - 신규설비 수주가 9분기 연속 늘었다. 북미 데이터센터·병원 수요가 좋다.
  - 중국 신규 건설은 5년 연속 감소했다.
  - 가이던스를 바꿨다는 언급은 없다.
- 해석: 급락의 원인은 경영진 교체에 따른 불확실성(일시적 악재)으로 본다. 사업의 엔진인 서비스 포트폴리오에는 변화가 없다.
- 해자: 250만 대 유지보수 포트폴리오, 그중 110만 대가 원격 연결돼 있다. 서비스가 2025년 영업이익의 약 90%를 냈다(Trefis). 엘리베이터는 한 번 설치되면 수십 년 유지보수 매출이 따라오는 통행료형 사업이다.
- 숫자(3Q26 보도자료, 기준 2026-09-30):
  - 매출 +6%, 서비스 +8%
  - 올해 조정 EPS 가이던스 4.01~4.05달러 유지
  - 조정 FCF 약 15억 달러(소폭 하향)
  - 연초 이후 자사주 매입 약 8억 달러, 배당 약 5억 달러
- 밸류에이션(추정): 70.95/4.03 ≈ PER 17.6배. 주식 수를 확인하지 못해 FCF 수익률은 계산하지 않았다.
- 부채: 분사 때 떠안은 부채로 자본이 마이너스다. 정확한 순부채는 확인 못함. 낮은 부채라는 버핏 기준에는 못 미친다.
- 주말(12/12~12/14 08:30 KST) 신규 뉴스: 검색으로는 찾지 못했다 → 중립.
- 판정
  - 12/8 컨퍼런스: 악재(CEO 교체), 이미 4일간 반영됐다.
  - 주말 뉴스: 중립.

### 5. 반대 시나리오
- 금리 인상 뒤 경기민감·산업재 매도가 월요일에도 이어지는 경우.
- 후임 CEO 관련 추가 보도나 애널리스트 하향이 나와 하락이 5일째 이어지는 경우.

### 결론
- p_beat 0.53, exp_excess +0.2%p.
- 구간 안에 확인된 촉매가 없어서 기준 확률을 조금 넘는 수준으로만 잡았다.
- 관망도 검토했다. 다만 회사 질(서비스 해자)이 확인되고, 악재가 일정 리스크가 아닌 경영진 교체이며, 구간 안에 실적·배당락이 없어 실제 종목을 낸다.

### 출처 (retrieved_at 2026-12-14T07:09:21+09:00, 종가는 07:09:19)
- https://query1.finance.yahoo.com/v8/finance/chart/OTIS?range=3mo&interval=1d (as_of 2026-12-11)
- https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=3mo&interval=1d (as_of 2026-12-11)
- https://www.trefis.com/stock/otis/articles/632558/why-is-otis-stock-falling/2026-12-09 (as_of 2026-12-08)
- https://quartr.com/events/otis-worldwide-corporation-otis-bernstein-insights-5th-annual-industrials-energy-forum_332PcdAD (as_of 2026-12-08)
- https://stockanalysis.com/news/pr/265366-otis-reports-third-quarter-2026-results/ (as_of 2026-09-30)
- https://www.morningstar.com/news/pr-newswire/20261029ne84682/otis-declares-quarterly-dividend-of-044-per-share (as_of 2026-10-29)
- https://pro.thestreet.com/market-commentary/a-tech-bounce-and-an-oil-plunge-stabilize-indexes-but-cant-rescue-a-rough-week-for-stocks (as_of 2026-12-11)
- https://finviz.com/news/432447/the-week-ahead-inflation-data-final-triple-witching-of-2026 (as_of 2026-12-10)
- https://www.trefis.com/stock/spy/articles/633954/sp-500-movers-winners-skyd-cprt-azo-losers-cien-uri-amat/2026-12-11 (as_of 2026-12-10)

검토 후 제외한 종목:
- AZO: 12/8 -6.7% 뒤 이미 3,165까지 되돌림.
- PFG, HBAN: 사이버 사고 조사가 진행 중이라 구간 안에 추가 악재가 나올 수 있다.
- XOM: 유가 방향에 달려 있어 내 렌즈 밖이다.
