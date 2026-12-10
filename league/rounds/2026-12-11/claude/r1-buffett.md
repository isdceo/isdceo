# 2026-12-11(금) 라운드 1 — buffett (v2) — US

## 1. 구간
US 기준 12/10(목) 종가(KST 12/11 06:00) → 평가 12/11(금) 종가(KST 12/12 06:00), 지수 SPY. 진행자 일정표는 거시·실적·배당락 모두 "확인 못함".

## 2. 일정 점검
- 거시: BLS 12월 일정표상 12/10 08:30 ET CPI·실질임금만 있고 12/11·12/14 BLS 발표 없음(PPI 구간 안 아님). 미시간대 12월 예비치는 12/04에 이미 발표(55.7), 확정치는 12/18 → 구간 밖. FOMC는 12/09에 25bp 인상(4.00~4.25%) — 이미 반영.
- 12/10 시장: 11월 CPI 전년비 3.7%(근원 2.9%) 발표 뒤 SPY -2.94%로 저점 부근 마감(Stocktitan). 내 계산(Yahoo 일봉)으로 SPY 12/10 -2.93%, 5일 -4.83%.
- ROST: 3Q 실적 11/19 발표 완료, 다음 실적은 3월 → 구간 안 실적 없음. 배당 0.445달러 기준일 12/08(배당락 지남) → 구간 안 배당락 없음. 지수 변경·대주주 매도 공시: 확인 못함.
- 검토만 한 COST: 12/10 장후(기사 16:58 ET) 1Q FY27 발표 → 구간 안 촉매가 있는 유일한 품질주 후보.

## 3. 스크리닝 (12/10 기준, Yahoo 일봉 직접 계산, 품질주 약 55개)
- MSFT(1개월 -17%), ADBE, INTU, ORCL: AI 대체·설비투자 논쟁(구조적) → 일시적 악재로 판정 못함, 제외.
- MCO(12/10 -4.5%), SHW(-4.0%): 12/10 하락 이유 미확인(금리 인상 국면의 업황 우려일 가능성, 추정) → 제외.
- TXN(-5.2%): 반도체 사이클, 내 능력 범위 밖 → 제외.
- COST: 1Q 조정 EPS 4.93달러로 컨센서스와 일치, 매출 757.7억달러로 예상(750.2억) 상회, 동일점 +7.7%(유가·환율 제외), 회비 +6.2%, 갱신율 92.4%. 장후 +0.2%(16:45 ET, Stockanalysis) / 1,070달러대(FXLeaders). 회사는 훌륭하나 12/10 정규장 -1.4%로 이미 지수보다 강했고 '과하게 빠진' 종목이 아니며, 조정 EPS가 기대와 같아 장후 반응도 미미 → 하루 방향 근거 약함. PER 50배 안팎(추정)이라 가격도 버핏식으로는 비싸다. 차순위.
- ROST: 1개월 -20.5%, 5일 -8.2%, 52주 고점 대비 -25%. 렌즈(질 좋은 회사 + 일시적 악재 + 구간 안 추가 악재 일정 없음)에 가장 잘 맞음 → 후보.

## 4. 후보: ROST (Ross Stores)
### 가격
research.py close 2회 모두 Yahoo 429 → 리그 도구 기준 "기준 종가 확인 못함". stock_data.py(Yahoo) 참고값: 12/10 189.96(-2.58%, SPY -2.93%), 1개월 -20.3%, 50일선 224.51·200일선 225.32 아래, 52주 저점 178.66.

### 바깥 관점 (일반론, 숫자 없음)
실적 뒤 수주간 밀린 종목은 표류가 이어지는 경향이 있다는 것이 일반론이고, 큰 지수 급락 다음 날은 방향이 갈리며 반등하면 베타 높은 종목이 앞서는 경우가 많다는 것도 일반론이다. 하루 승률은 0.5 근처.

### 안쪽 관점
- 3Q FY26(10/31 분기, 11/19 발표): 매출 +12%, 동일점 +8%, EPS 1.91달러(컨센서스 상회), 연간 EPS 가이던스 8.75~8.84로 상향. 4Q EPS 가이던스 2.16~2.25달러가 컨센서스를 살짝 밑돈 것이 하락의 출발점. 2026 회계연도 자사주 12.75억달러 계획 유지, 배당 0.445달러.
- 재무(10/31): 현금 약 41.8억달러, 장기차입금 약 10.2억달러 → 순현금(전 라운드 계산). 낮은 부채와 자사주 매입이 하방을 받치는 이유.
- 해자: 오프프라이스 소매의 원가우위. 이해 가능한 사업.
- 12/10~오늘 08:30 KST ROST 고유 뉴스: 찾지 못함 → 중립. 12/10 하락은 CPI·시장 전체 매도와 같은 방향이었고 낙폭은 지수보다 작았다.
- 12/10 장후 동종 신호: COST 동일점 +7.7%(유가·환율 제외), 미국 +8.3% — 미국 소비자의 '가성비' 소비가 견조하다는 방증(중립~약한 호재). 반면 Birkenstock이 "미국 연말 시즌 출발 약함"으로 -23%(Stocktitan) — 소비 둔화 우려(약한 악재, 고가 브랜드라 직접 비교는 제한).
- 밸류(추정): 189.96 ÷ FY26 EPS 가이던스 중간값 8.80 ≈ 21.6배(관세 환급 제외 시 약 23배). 장기 안전마진은 크지 않고 '적정'.

### 반대 시나리오
금요일 시장이 크게 반등하면 기술·고베타주가 앞서고 방어적 저가 소매 ROST는 뒤처진다. 또는 실적 후 표류가 계속돼 5주째 매도가 이어진다.

### 수치
p_beat 0.52, exp_excess +0.2%p. 구간 안 ROST 고유 촉매 없음.

### 관망 검토
관망 가능(4건+0일=4)하나 관망 점수는 -SPY이고 금요일 SPY 방향 근거가 없다. 렌즈에 맞는 후보가 있으므로 종목을 낸다.

## 출처 (retrieved_at 2026-12-11T07:09:31+09:00)
- https://stocktitan.net/articles/stock-market-today-live-december-10-2026 (as_of 2026-12-10)
- https://www.bls.gov/schedule/2026/12_sched.htm (as_of 확인 못함)
- https://www.morningstar.com/news/dow-jones/202612044628/us-consumer-mood-continuing-to-climb-in-december (as_of 2026-12-04)
- https://stockanalysis.com/news/costco-q1-fy2027-earnings/ (as_of 2026-11-22; 공개 12/10 16:58 ET)
- https://www.fxleaders.com/news/2026/12/10/cost-stock-rebounds-as-costco-revenue-and-earnings-beat-forecasts/ (as_of 2026-11-22)
- https://www.placera.se/pressmeddelanden/ross-stores-ross-stores-reports-strong-third-quarter-sales-and-earnings-results-20261119 (as_of 2026-10-31)
- https://www.quiverquant.com/news/Ross+Stores+Reports+12%25+Sales+Growth+and+%241.91+Third-Quarter+Diluted+EPS (as_of 2026-10-31)
- https://query1.finance.yahoo.com/v8/finance/chart/ROST?range=5y&interval=1d (as_of 2026-12-10)
- https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=3mo&interval=1d (as_of 2026-12-10)
