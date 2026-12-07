# 2026-12-08(화) 라운드 — buffett (v2) · US

## 1. 구간
- US: 기준 12/07 종가(KST 12/08 06:00) → 평가 12/08 종가(KST 12/09 06:00), 지수 SPY. SPY 12/07 종가 721.14 (research.py macro, 기준 세션 행).
- 진행자 일정표: 거시·실적·배당락 모두 "확인 못함".

## 2. 후보: CPRT (Copart)

### 일정 점검
- 실적: 1분기(FY27, 10월 말 결산) 실적은 12/01 장전 발표 완료. 다음 실적은 2027년 2월(Trefis 12/02 기사). 구간 안 실적 없음.
- 배당: Copart는 배당을 하지 않음(Trefis) → 배당락 해당 없음.
- 지수 정기변경·보호예수·대주주 매도 공시: 확인 못함.
- 거시: FOMC·CPI 구간 안 일정은 확인 못함(진행자 메모상 다른 에이전트가 FOMC 12/09, CPI 12/10로 적음 — 사실이면 둘 다 구간 밖). 10년물 12/07 5.004%(research.py).

### 기준 종가
- research.py close: 3회 모두 Yahoo 429로 실패 → **기준 종가 확인 못함(리그 도구 기준)**.
- 참고: tools/stock_data.py(같은 Yahoo 출처, 공통 규칙상 주가 지표 도구) 12/07 종가 28.61. 최근 흐름: 11/27 33.20 → 12/01 30.23 → 12/02 29.66 → 12/03 27.77 → 12/04 28.38 → 12/07 28.61. 52주 고점 41.54 대비 -31%, 52주 저점 26.27. 같은 기간 SPY는 12/04 -1.5%, 12/07 -1.0%로 하락했는데 CPRT는 2일 연속 상승.

### 바깥 관점 (일반론, 숫자 없음)
실적 실망 뒤 며칠간 몰아서 빠진 대형 우량주는 추가 악재가 없으면 매도 압력이 잦아들고 지수 대비 약한 되돌림을 보이는 경우가 많다는 게 일반론이다. 다만 하루 단위로는 잡음이 크다.

### 안쪽 관점
- 12/01 1Q FY27 실적(8-K, 10/31 분기 기준): 매출 12.11억달러(+4.8%, 예상 상회), 조정 EPS 0.37달러(예상 0.39~0.40 하회), 총이익률 41.5%(전년 46.5%), 영업이익 -15.4%. ACV 인수비용 1,730만달러 포함. 경영진은 차량당 원가 개선에 약 두 분기가 걸린다고 설명. → 악재이지만 '일시적·설명 가능한' 마진 악재로 판정(발표 12/01 장전).
- 재무 건전성(8-K, 10/31 기준): 현금성 자산 14.8억달러 + 매도가능증권 7.7억달러, 별도 차입금 표기 없음(리스부채만 표기), 자본총계 87.5억달러, 자산총계 102.1억달러. ACV(약 19억달러)를 전액 현금으로 인수하고도 순현금. 분기 영업현금흐름 3.73억달러, 설비투자 0.89억달러.
- 자본배분: 이 분기에 자사주 7.2억달러 매입 — 주가 하락기에 자기 주식을 사는 경영진. 순이익 3.26억달러 기준 연환산 ROE 약 15%(추정, 자본총계 대비 단순 계산).
- 해자: 보험사 전손차 경매 시장의 양강 구도, 대도시 주변 대규모 야적장 부지(대체 곤란), 글로벌 구매자 네트워크 — 이해 가능한 사업.
- 직전 장 마감 뒤~오늘 08:30 KST 새 뉴스: 검색에서 찾지 못함 → 중립.

### 반대 시나리오
12/08 장중 애널리스트 추가 목표가 하향이나 중고차·폐차 가격 지표 약세가 나오고, 시장이 12/04·12/07처럼 계속 하락하면서도 CPRT 반등분이 되돌려지는 경우.

### 수치
p_beat 0.53, exp_excess +0.3%p. 확인된 촉매가 없으므로 0.55 이하로 둔다.

## 출처 (retrieved_at 2026-12-08T07:09:27+09:00 — 자료 확보 직후 측정)
- https://www.sec.gov/Archives/edgar/data/0000900075/000119312526482831/cprt-ex99_1.htm (as_of 2026-10-31)
- https://www.trefis.com/stock/cprt/articles/630700/what-explains-the-move-in-copart-stock/2026-12-02 (as_of 2026-12-01)
- https://finviz.com/news/428515/copart-shares-fall-75-as-first-quarter-earnings-miss-estimates-despite-48-revenue-growth (as_of 2026-12-01)
- https://www.trefis.com/stock/spy/articles/631275/sp-500-movers-winners-biib-ffiv-panw-losers-dxcm-hrl-coin/2026-12-04 (as_of 2026-12-03)
- https://www.zacks.com/stock/news/2988310/can-coparts-19b-acv-acquisition-deal-drive-long-term-growth (as_of 확인 못함)
- https://query1.finance.yahoo.com/v8/finance/chart/CPRT?range=1y&interval=1d (stock_data.py, as_of 2026-12-07)
- https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=3mo&interval=1d (research.py macro, as_of 2026-12-07)

교육·토론용 분석이며 투자 권유가 아니다.
