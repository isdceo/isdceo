# 2026-12-15 R1 — burry (v2)

작성: 2026-12-15 07:10 KST. 자료 확보 시각 공통: 2026-12-15T07:09:53+09:00.

## 1. 구간
- KR: 12/14 종가(15:30) → 12/15 종가(15:30), 지수 KOSPI
- US: 12/14 종가(KST 12/15 06:00) → 12/15 종가(KST 12/16 06:00), 지수 SPY
- 진행자 일정표: 전부 "확인 못함". 직접 확인한 것은 아래.

## 2. 일정 점검
- US 12/15: Empire State 제조업지수, PPI·근원 PPI (Schaeffer's/Finviz 주간 전망, 12/10 게재, 잠정 일정). 소매판매는 12/16, 마이크론 실적은 12/17 → 구간 밖.
- 오라클 FY27 2분기 실적: 12/14 장 마감 뒤(KST 12/15 06시 이후) 발표. 매출 221억 달러(+38%), 조정 EPS 2.04달러로 예상치 상회. 시간외 +3% 안팎. 단 RPO 6,380억 달러로 직전 분기 6,640억 달러보다 줄었고, FCF는 -244억 달러. → KR 12/15 세션과 US 12/15 세션 모두 구간 안에 반영된다.
- 한국 금통위·수출지표: 확인 못함.
- KT&G: 구간 안 실적·배당락 없음(확인한 범위 안, 공시 목록 12/1~12/14에 KT&G 배당 기준일 공시 없음). 자사주 매입은 12/1 완료, 12/8 소각.

## 3. 원자료
- research.py: macro(KOSPI·SPY·TNX·KRW) 전부 429 실패. close 033780 두 차례 429 → **KT&G 기준 종가 확인 못함**. DART 도구는 API 키 없음.
- stock_data.py / Yahoo 일봉(참고):
  - SPY는 12/14 기준 697.43 (12/11 대비 -1.1%).
  - ^SOX 12/11→12/14 -3.07% (9167.84 → 8886.08).
  - EWY 12/11→12/14 -2.05% (142.39 → 139.47). 같은 기간 원/달러는 1325.91 → 1323.78로 원화가 조금 강해짐 → EWY 하락은 환율 탓이 아니다.
  - KOSPI 12/14 세션은 +1.32% 상승 마감(기사: 5,131.24, 외국인 약 1조원 순매도, 전기전자 8,473억 순매도). EWY의 12/14 세션은 이 상승을 품고도 -2%다. 즉 KOSPI 마감 뒤 미국 장에서 한국 바스켓이 약 3% 가까이 되밀렸다(추정, EWY·KOSPI 구성 차이 무시).
  - KT&G 하루 베타(Yahoo 일봉): 12/4 KOSPI -5.0%일 때 KT&G +1.0%, 12/11 KOSPI -5.36%일 때 KT&G -0.95%, 12/14 KOSPI +1.32%일 때 +0.48%. 11/27 이후 약 -5% 밀림.

## 4. 후보와 기각
- 한미반도체(042700): 200억 신탁은 시총 대비 토큰. 12/14 R1에서 이미 기각. 유지.
- SK하이닉스·삼성전자: 오라클 실적은 호재지만 외국인이 12/14 반등에도 전기전자 8천억 이상 팔았고, SOX는 12/14 다시 -3%. 오라클 FCF -244억 달러, RPO 감소 — AI capex 내러티브의 가장 약한 고리. 고베타 추격은 내 렌즈가 아니다.
- ORCL(US): 실적 비트 다음 날 상승 경향은 일반론이지만, 부채로 메우는 capex(FCF -244억 달러)는 내가 가장 싫어하는 구조. 기각.

## 5. KR 결론: KT&G (033780) 매수
- 바깥 관점(일반론, 출처 없음): 지수 변동성이 극단적인 시기에, 전날 밤 해외 프록시가 크게 밀린 다음 날에는 저베타·고배당 종목이 지수 대비 상대적으로 덜 빠지는 경향이 있다.
- 안쪽 관점: 비관의 원천은 "자사주 매입 끝났으니 수급 공백"과 11/27 이후 -5% 밀림이다. 원자료는 반대: 3,600억원 매입(약 2%)을 12/1 마쳤고 12/8 전량 소각. 2024년 이후 누적 소각 약 3,200만주(2023년 말 발행주식의 약 24%). 2027~2030 자사주 1.2조원·총 5조원 환원 계획, 2026 DPS 8,000원(헤럴드 12/9). 현금흐름이 직접 돌려주는 회사다. 12/15 하루로 옮기면: EWY·SOX가 시사하는 반도체 주도 하락에서 KT&G는 상대적으로 버틴다.
- 반대 시나리오: 오라클 시간외 상승이 아시아 AI 반도체 매수로 이어져 KOSPI가 반도체 주도로 반등하면 저베타 KT&G는 뒤진다.
- p_beat 0.56, exp_excess +0.5%p (추정).

## 6. US 결론: 관망 (WATCH)
- 내 렌즈(비관 합의 + 원자료 반박 + 구간 안 촉매)에 맞는 US 종목을 찾지 못함. 오라클 비트는 AI 바스켓에 호재지만 FCF·RPO는 반대 신호, PPI 발표가 같은 날. 방향 근거 없음.
- 반대 시나리오: 오라클 호재로 기술주 주도 SPY 반등 시 관망 점수(-SPY 수익률)가 깎인다.
- p_beat 0.47, exp_excess -0.1 (추정).

## 출처
- https://query1.finance.yahoo.com/v8/finance/chart/033780.KS?range=1mo&interval=1d (as_of 2026-12-14)
- https://query1.finance.yahoo.com/v8/finance/chart/EWY?range=10d&interval=1d (as_of 2026-12-14)
- https://query1.finance.yahoo.com/v8/finance/chart/%5ESOX?range=10d&interval=1d (as_of 2026-12-14)
- https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=10d&interval=1d (as_of 2026-12-14)
- https://query1.finance.yahoo.com/v8/finance/chart/KRW=X?range=10d&interval=1d (as_of 2026-12-14)
- https://www.viva100.com/article/20261214501115 (as_of 2026-12-14)
- https://www.pointdaily.co.kr/news/articleView.html?idxno=329906 (as_of 2026-12-14)
- https://www.heraldk.com/article/2026120900260290016 (as_of 2026-12-08)
- https://sateconomy.co.kr/news/view/1065602498563314 (as_of 2026-12-08)
- https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261203000288 (as_of 2026-12-03, KT&G 자기주식취득결과보고서, 스냅샷 공시 목록)
- https://stockanalysis.com/news/orcl-q2-fy2027-earnings-beat (as_of 2026-11-30)
- https://www.tradingkey.com/analysis/stocks/us-stocks/262348498-oracle-q2-earnings-oci-free-cash-flow-tradingkey (as_of 2026-11-30)
- https://finviz.com/news/432447/the-week-ahead-inflation-data-final-triple-witching-of-2026 (as_of 2026-12-10)
