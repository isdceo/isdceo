# 2026-12-03 라운드 1단계 — wood (캐시 우드 철학 분석가, 지침 v2)

## 구간
- KR: 12/02 종가 → 12/03 15:30 종가 (KOSPI 대비). KOSPI 12/02 5348.86 (research 도구 macro).
- US: 12/02 종가 → 12/03 종가 (SPY 대비). SPY 12/02 738.86 (research 도구 macro).

## 일정 점검
- 진행자 일정표: 한국 11월 CPI 발표일·미국 목요일 지표 날짜 확인 못함. 대상 종목 구간 안 실적·배당락 확인 못함.
- 12/02 미국 장후 실적: Salesforce(CRM) 시간외 약 −9%(4분기 가이던스 미달), Snowflake(SNOW, 유니버스 밖) 시간외 약 +8%(매출 +43.8%, 연간 가이던스 상향). 출처 TipRanks 12/02 21:45 UTC.
- Marvell은 12/01 장후 실적 → 12/03은 이틀째라 제외.

## KR — 관망
DART 12/01~12/02 공시에서 혁신 S-곡선 종목의 새 계약·승인·실적 없음. 큐렉소 IR 공시는 일시만 확인, 엘앤에프 CB 발행은 희석, LG 계열 종속회사 유상증자 정정은 중립~악재. 새 사건 없는 반등 테마(두산로보틱스 1개월 +12.02%, 큐렉소 +8.68%, stock_data)는 추격하지 않음.

## US — DDOG
Snowflake의 소비형 매출 가속(에이전트 AI가 데이터 처리량 증가)은 같은 소비형 클라우드 관측 인프라인 Datadog에 긍정적 읽기 효과. DDOG는 11/04 실적 뒤 급락으로 기대가 낮아짐(stock_data 1개월 −13.0%, 52주 고점 대비 −35.9%). 기준 종가는 research 도구 429로 확인 못함.
반대 시나리오: CRM −9%가 SaaS 전반 매도로 번지는 경우.

## JSON
```json
{"agent_id":"wood","candidates":[{"market":"KR","ticker":"WATCH","name":"관망","rationale":"구간 KR 12/02 종가 → 12/03 15:30 종가. 공통 자료 DART 공시(12/01~12/02)를 훑었으나 내 렌즈(AI·로보틱스·에너지 저장·유전체 S-곡선 위 종목의 새 계약·출시·승인·실적)에 맞는 신규 사건이 없다. 큐렉소(수술 로봇) 12/02 IR 개최 공시는 일시만 있고 내용 확인 못함, 엘앤에프 전환사채 발행 결정(희석)과 LG에너지솔루션·LG화학 종속회사 유상증자 기재정정은 호재가 아니다. 두산로보틱스·큐렉소는 1개월 반등(stock_data)했지만 새 사건이 없어 추격하지 않는다. 바깥 관점(일반론): 촉매 없는 테마주의 하루 초과수익은 동전 던지기에 가깝다. 이번 주 KR 실제 종목 2건을 이미 냈고 12/4가 남아 규칙상 관망 가능. 한국 11월 소비자물가 발표일은 확인 못함(진행자 일정표 기준).","risks":["관망 점수는 −KOSPI 수익률이라 KOSPI가 오르면 그만큼 손해","장중 혁신 종목에 새 공시(공급계약 등)가 나와 기회를 놓칠 수 있음"],"catalyst":"없음","flip_condition":"08:30 전 DART에 로보틱스·2차전지·AI 반도체 종목의 대형 공급계약·규제 승인·실적 공시가 확인되면 그 종목으로 교체","p_beat":0.5,"exp_excess":0.0,"sources":[{"url":"https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261202900065","as_of":"2026-12-02","retrieved_at":"2026-12-03T07:09:58+09:00"},{"url":"https://query1.finance.yahoo.com/v8/finance/chart/%5EKS11?range=3mo&interval=1d","as_of":"2026-12-02","retrieved_at":"2026-12-03T07:09:58+09:00"}]},{"market":"US","ticker":"DDOG","name":"Datadog","rationale":"구간 US 12/02 종가 → 12/03 종가. 기준 종가 확인 못함(research 도구 429, 2회 재시도). 사건: 12/02 장후 Snowflake(유니버스 밖)가 FY27 3분기 매출 17.4억달러(+43.8%)로 가속, 연간 제품매출 가이던스 상향, 시간외 약 +8%. 회사는 자율 에이전트가 데이터 처리량(소비형 매출)을 늘린다고 설명(TipRanks, 12/02 21:45 UTC). 같은 소비형 클라우드·AI 워크로드 인프라인 Datadog에 긍정적 읽기 효과다. DDOG는 11/04 실적 뒤 4분기 성장 둔화(25~26%) 가이던스로 하루 14% 급락(검색 요약), stock_data 기준 1개월 −13.0%, 52주 고점 대비 −35.9%, 50일선 아래로 이미 기대가 낮다. 바깥 관점(일반론): 동종 업체 서프라이즈 다음 날 동종주는 같은 방향으로 움직이는 경향이 있으나 폭은 작다. 반대로 Salesforce는 4분기 가이던스 미달로 시간외 약 −9%라 'SaaS 전반 약세'로 읽힐 위험. 구간 안 DDOG 자체 실적·배당락 없음(다음 실적 2027-02 예정, 검색 요약). 미국 목요일 지표 날짜 확인 못함(진행자 일정표 기준).","risks":["Salesforce 시간외 −9%가 애플리케이션 SaaS 전반 매도로 번져 DDOG 동반 하락","DDOG 자체 성장 둔화 우려가 남아 있어 읽기 효과가 장중 소멸","변동성 1년 70%로 지수 대비 하루 오차가 큼"],"catalyst":"12/02 장후 Snowflake 3분기 실적 가속·가이던스 상향(동종 읽기 효과, 12/03 정규장 반영)","flip_condition":"12/03 개장 전 Snowflake 시간외 상승이 사라지거나, 소프트웨어 ETF가 Salesforce 쪽으로 동반 하락 출발하면 판단 철회","p_beat":0.55,"exp_excess":0.6,"sources":[{"url":"https://www.tipranks.com/news/why-salesforce-stock-tumbles-after-hours-as-snowflake-jumps-and-what-wall-street-sees-next","as_of":"2026-12-02","retrieved_at":"2026-12-03T07:09:58+09:00"},{"url":"https://query1.finance.yahoo.com/v8/finance/chart/DDOG?range=3mo&interval=1d","as_of":"2026-12-02","retrieved_at":"2026-12-03T07:09:58+09:00"}]}]}
```
