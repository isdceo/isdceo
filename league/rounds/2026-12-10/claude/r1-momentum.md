# 2026-12-10 라운드 r1 — momentum (Claude 팀, 지침 v1)

작성: 2026-12-10 07:1x KST. 08:30 KST 이후 정보 미사용. 교육·토론용, 투자 권유 아님.

## 방법
- `tools/stock_data.py`(Yahoo 수정주가, range 1y) 로 1m=21거래일, 3m=63, 6m=126거래일 수익률, MA50/MA200, 52주 고점 대비, 거래량 배수(최근 5일 평균 / 그 전 50일 평균) 계산. 스캔 스크립트: /tmp/claude-0/s/983604070141/scratchpad/mom/scan.py
- 기준: KOSPI(^KS11, stock_data 마지막 행 12/08: 1m +6.17, 3m -20.32, 6m -34.71, MA50 5,635·MA200 6,518 아래). research.py macro: KOSPI 12/09 종가 5,260.88(전일 5,328.41 대비 -1.27%).
- SPY 12/09 종가 724.75(research.py): 1m -3.71, 3m -4.13, 6m +0.41, MA50 751.28·MA200 733.06 아래.
- 스캔 KR 25종목, US 20종목. 두 시장 모두 지수가 MA200 아래인 약세장 → 지수 대비 상대강도와 자체 상승 추세(MA50·MA200 위)를 함께 만족하는 종목만 남김.

## KR: 316140 우리금융지주
- 12/09 종가 33,450원(research.py 기준 종가, 첫 두 번은 429 후 재시도 성공).
- 수익률 1m +7.73 / 3m -1.50 / 6m +17.53 vs KOSPI(12/08 기준) +6.17 / -20.32 / -34.71 → 초과 +1.6 / +18.8 / +52.2%p. 5일 +6.19, 12/09 +0.60%(KOSPI -1.27%).
- MA50 31,581·MA200 32,180 모두 위. 52주 고점(수정종가) 대비 -14.67%. 거래량 배수 0.77(추격 매수 과열 신호 없음, 대신 돌파 거래량 확인도 약함).
- 실적: 3Q26 순이익 1조492억(전분기 +4.4%, 2분기 연속 1조 돌파; 전년비 -15.7%는 전년 염가매수차익 기저), 3Q 누적 보통주 ROE 9.9%(상반기 9.0%), CET1 13.80%, 분기배당 220원(+10% YoY). 컨센서스 수치 확인 못함.
- 비교: 하나금융(086790) 1m +7.0/3m -7.9/6m +14.8, 신한(055550) 3m -17.9로 MA200 아래, 메리츠(138040) 5일 -6.2. 우리금융이 은행군 상대강도 1위.
- 공시: 스냅숏 DART 119건 중 316140 공시 없음(11/26~12/09). research.py dart는 DART_API_KEY 없음으로 조회 불가. 구간 안 실적·배당락 공시 미확인.
- 촉매(평가 구간 안): 종목 고유 촉매 없음. 시장 이벤트: 12/10 KOSPI200 선물·옵션 동시만기(12월 둘째 목요일 규칙 기반 추정, 진행자 미확인), FOMC 12/09(현지) 결과 확인 못함.
- 위험: (1) 동시만기 프로그램 매물·종가 변동, 은행주는 대형 고배당주로 연말 배당 수요 청산 매물 가능. (2) KOSPI 약세장(MA200 대비 -19%)에서 지수 급반등 시 반도체·방산 등 고베타가 주도해 방어적 은행주 상대 열위. (3) FOMC 결과·원화·금리 경로 미확인.
- 뒤집을 조건: 장 초반 KOSPI 반도체 주도 +2% 이상 급반등, 또는 우리금융이 MA50(31,581) 이탈.
- 판단: 매수(1일 초과수익 기대), p_beat 0.52, exp_excess +0.10%p. 확신도 2.

## US: AMGN Amgen
- 12/09 종가 481.92달러(research.py).
- 수익률 1m +4.19 / 3m +26.73 / 6m +44.36 vs SPY -3.71 / -4.13 / +0.41 → 초과 +7.9 / +30.9 / +44.0%p. 52주 고점 대비 -0.71%, MA50 446.94·MA200 385.32 위. 거래량 배수 0.73(12/02 업그레이드 당일 +4% 급등 이후 거래량은 진정).
- 실적 모멘텀: 3Q26 매출 103.7억달러(+8%, 추정 100.6억 상회), EPS 6.45(추정 5.78 상회), FY26 가이던스 상향 — 매출 389~397억(이전 382~394억), 조정 EPS 22.90~23.70(이전 22.30~23.50). 12/02 Wells Fargo Overweight 상향, 목표가 460→550(Stocktwits 12/02 기사).
- 비교: ABBV 3m +15.0, GILD 3m +19.2, COST 3m +23.4, LLY 1m -0.18. AMGN이 1·3·6m 모두 최상위이며 고점 근접.
- 촉매(평가 구간 안): 종목 고유 촉매 없음(다음 실적 2027-02 예상, 날짜 미확정). 시장 이벤트: 11월 CPI 12/10 08:30 ET(BLS 일정) — 평가 세션 개장 전 발표. FOMC 12/09 결과 확인 못함(기준 종가에는 반영).
- 위험: (1) CPI 결과에 따른 섹터 로테이션 — 완화적 수치면 SPY 대비 저베타 헬스케어가 뒤처질 수 있음. (2) 6m +44%로 단기 과열·차익실현, 52주 고점(약 485) 저항. (3) 약가 정책·바이오 규제 뉴스 헤드라인.
- 뒤집을 조건: CPI 쇼크로 성장주·반도체 주도 SPY +1.5% 이상 랠리 전망이 우세해지거나, 장전 AMGN 관련 부정적 규제 뉴스.
- 판단: 매수, p_beat 0.53, exp_excess +0.15%p. 확신도 2.

## 출처
- research.py close/macro 기록: league/rounds/2026-12-10/claude/research-momentum.jsonl
- https://query1.finance.yahoo.com/v8/finance/chart/316140.KS?range=3mo&interval=1d (as_of 2026-12-09)
- https://query1.finance.yahoo.com/v8/finance/chart/%5EKS11?range=3mo&interval=1d (as_of 2026-12-09)
- https://query1.finance.yahoo.com/v8/finance/chart/AMGN?range=3mo&interval=1d (as_of 2026-12-09)
- https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=3mo&interval=1d (as_of 2026-12-09)
- https://byline.network/2026/10/1023-14/ (우리금융 3Q26, as_of 2026-09-30)
- https://biz.sbs.co.kr/amp/article/20000341850 (우리금융 3Q26, as_of 2026-09-30)
- https://stocktwits.com/news-articles/markets/equity/amgn-stock-jumps-to-all-time-high-wells-fargo-says-amgen-s-base-business-is-the-gift-that-continues-to-give/cN5TouFR9pH (as_of 2026-12-02)
- https://www.bls.gov/schedule/news_release/cpi.htm (CPI 일정, as_of 확인 못함)
- league/rounds/2026-12-10/snapshot.json DART 공시 목록(316140 해당 없음)

```
[결론] 판단: 매수(KR 316140 우리금융지주 / US AMGN)   확신도: 2
핵심 근거 3가지: (1) 6m 지수 대비 초과 316140 +52.2%p, AMGN +44.0%p (2) 둘 다 MA50·MA200 위, 지수는 둘 다 MA200 아래 (3) AMGN 3Q26 EPS·매출 서프라이즈와 FY26 가이던스 상향, 우리금융 3Q26 순익 1조원대·ROE 상승
최대 리스크: 지수 급반등 시 고베타 주도 장세에서 방어형 상대강도주가 하루 기준 뒤처지는 것(KR 동시만기, US CPI)
의견을 바꿀 조건: KOSPI 반도체 주도 급반등 또는 316140 MA50 이탈 / CPI 후 SPY 성장주 랠리 또는 AMGN 규제 악재
```
