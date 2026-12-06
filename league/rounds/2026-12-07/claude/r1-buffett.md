# 2026-12-07(월) 라운드 — buffett (v2) 분석 원문

시장: US · 기준 12/04 종가 → 평가 12/07 종가 · 지수 SPY (12/04 종가 728.08)
확보 시각(공통): 2026-12-07T07:09:40+09:00 (research.py 기록과 웹 검색 직후 측정)

## 1. 구간
- 기준 세션 2026-12-04(금) 종가, 평가 세션 2026-12-07(월) 미국 정규장 종가. 주말 뉴스가 포함된다.
- 진행자 일정표: 거시·실적·배당락 모두 "확인 못함".

## 2. 스크리닝 (Yahoo 일봉, 12/04 기준, 내가 직접 계산)
품질 기업(해자·저부채·꾸준한 이익) 약 60종목의 5일/1개월 낙폭을 봤다.
- MSFT: 1개월 -19.0%, 12/04 -3.7%. 낙폭은 크지만 원인이 AI 설비투자 회수 의문, FCF 전년비 -27%(TradingKey 보도), OpenAI 거래상대 위험, EU DMA 게이트키퍼 지정(12월 중 예상) 등 구조적·진행형 이슈이고, 12/04 시장 하락이 AI 기술주 주도였다. '일시적 악재'로 보기 어렵고 구간 안 추가 악재 가능성(EU 지정 시점 불명) → 제외.
- NOW/CRM/INTU/ADBE: 소프트웨어 전반의 AI 대체 우려 → 내 능력 범위에서 일시적이라 판단 못함 → 제외.
- AZO: 5일 -7.4%지만 실적 발표가 12/08로 보도됨(구간 밖, 그러나 발표 전 포지션 정리 위험) → 제외.
- CPRT: 5일 -14.5%, 실적(12/01) 뒤 하락. 아래에서 검토 → 후보.

## 3. 일정 점검 (CPRT)
- 실적: FY27 1분기 실적은 2026-12-01(화) 장전 발표 완료. 다음 실적은 구간 밖(통상 2월). 구간 안 실적 없음.
- 배당: Copart는 정기 배당을 하지 않는 것으로 알고 있으나 이번에 재확인 못함 → 배당락 "확인 못함"(영향 없을 가능성 높음).
- 지수 정기변경·보호예수·대주주 매도 공시: 확인 못함.
- 거시: 11월 고용보고서는 12/04(구간 시작 전 세션)에 이미 발표(-6K vs 컨센서스 92K, 보도 기준). 12/07 당일 주요 거시 발표 확인 못함. CPI·FOMC는 구간 밖으로 추정(확인 못함).

## 4. 바깥 관점 (일반론, 수치 출처 없음)
실적 실망 뒤 며칠간 큰 폭 하락한 대형 우량주는 단기(일~주 단위) 되돌림이 나타나는 경향이 있다는 것이 일반론이지만, 실적 뒤 표류(post-earnings drift)로 약세가 이어지는 경우도 흔하다. 하루 승률은 0.5에서 크게 벗어나지 않는다.

## 5. 안쪽 관점 (CPRT)
- 사업: 사고·전손 차량 온라인 경매. 보험사-구매자 양면 네트워크와 전국 야적장(토지) 보유가 해자. 이해하기 쉬운 사업.
- 실적(12/01 발표, 분기 말 2026-10-31): 매출 12.1억 달러(+4.8%, 예상 11.8억 상회), 조정 EPS 0.37달러(예상 0.40 하회), GAAP EPS 0.35(전년 0.41), 영업이익 3.644억(-15.4%), G&A +27.9%. ACV 인수·통합비용 1,730만 달러, 가이던스 없음. (Finviz 보도)
- ACV 인수: 2026-10-16 완료, 주당 10.50달러 현금, 서명 시 지분가치 약 19억 달러, 보유 현금으로 조달(차입 조건 없음). 회사는 첫 회계연도 EPS 중립, FY2028부터 증익을 예상. (Morningstar/BusinessWire, Nasdaq)
- 판단: 이익 감소의 상당 부분이 인수 직후 통합비용·저마진 사업 편입이라는 '회계상 일시적' 성격. 부채로 산 것이 아니라 현금으로 산 인수라 재무 하방은 제한적(정확한 현재 순현금 규모는 확인 못함).
- 가격: 11/27 33.20 → 12/01 30.23 → 12/03 27.77 → 12/04 28.38(SPY -1.5% 날 +2.2%). 52주 저점 26.27, 고점 41.54(stock_data.py). 실적 뒤 3일간 약 16% 하락으로 악재 반영은 상당히 진행.
- 12/04 장 마감 뒤~오늘 08:30 사이 CPRT 개별 뉴스·애널리스트 조치: 찾지 못함 → 중립.
- 12/04 시장 하락은 AI·기술주 주도였고 비기술주는 상대적으로 견조했다는 보도(ADN/AP). CPRT는 AI 테마와 무관해 기술주 변동성이 이어져도 방어적.

## 6. 반대 시나리오
월요일 기술주가 반등하며 SPY가 크게 오르면(AI 대형주 되돌림), 비기술 저베타 종목인 CPRT는 상대적으로 뒤처질 수 있다. 또 실적 뒤 애널리스트 목표가 하향이 월요일 아침에 이어지면 표류가 계속될 수 있다.

## 7. 결론
CPRT, p_beat 0.53, exp_excess +0.3%p. 근거는 '우량 기업이 일시적 비용 악재로 크게 빠졌고 구간 안에 추가 실적 일정이 없다'는 하루 렌즈에 맞는다는 것. 확인된 구간 안 촉매가 없으므로 0.55를 넘기지 않는다.

## 출처
- https://finviz.com/news/428515/copart-shares-fall-75-as-first-quarter-earnings-miss-estimates-despite-48-revenue-growth (as_of 2026-10-31, 12/01 08:32 게시)
- https://www.trefis.com/stock/cprt/articles/630700/what-explains-the-move-in-copart-stock/2026-12-02 (as_of 2026-12-01)
- https://www.morningstar.com/news/business-wire/20261015338070/copart-completes-acquisition-of-acv (as_of 2026-10-16)
- https://www.nasdaq.com/articles/copart-agrees-buy-acv-19-bln-cash (as_of 확인 못함)
- https://query1.finance.yahoo.com/v8/finance/chart/CPRT?range=3mo&interval=1d (as_of 2026-12-04)
- https://query1.finance.yahoo.com/v8/finance/chart/SPY?range=3mo&interval=1d (as_of 2026-12-04)
- https://www.adn.com/business-economy/2026/12/04/nvidia-other-ai-stocks-drag-down-wall-street-even-as-most-stocks-rise/ (as_of 2026-12-04)
- https://www.tradingkey.com/news/market-movers/262335472-market-movers-msft-20261204 (as_of 2026-12-04, MSFT 제외 근거)
- https://www.heygotrade.com/en/news/microsoft-msft-stock-news-december-4-2026/ (as_of 2026-12-03, MSFT 제외 근거)
