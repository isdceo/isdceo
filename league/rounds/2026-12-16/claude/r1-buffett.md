# 2026-12-16 라운드 R1 — buffett (US)

작성: 2026-12-16 07:10 KST 무렵. 교육·토론용 분석이며 투자 권유가 아니다.

## 1. 구간
- US: 기준 12/15 세션 종가(KST 12/16 06:00) → 평가 12/16 세션 종가(KST 12/17 06:00), 지수 SPY.
- 진행자 일정표: 거시·실적·배당락 모두 "확인 못함". 아래는 내가 직접 확인한 것.

## 2. 일정 점검
- 거시(구간 안, 12/16 미 동부 장전): 소매판매, 산업생산·가동률, S&P 플래시 PMI, NAHB 주택지수, 기업재고 (finviz 주간 프리뷰, 잠정 일정). FOMC는 구간 안 아님(확인한 일정표에 없음).
- AZO 실적: FY27 1분기 실적은 12/8 장전에 이미 발표됨 → 구간 안 실적 없음. 다음 실적은 2027년 3월 예정(정확한 날짜 확인 못함).
- AZO 연례 주주총회 12/16 예정(기사 기준) — 통상 가격 촉매가 아닌 정례 행사로 본다.
- 배당락: AZO는 현금배당을 하지 않는다(자사주로 환원) → 해당 없음.
- 지수 변경·보호예수·대주주 매도: 확인 못함.

## 3. 바깥 관점 (일반론, 숫자 없음)
- 회사 고유 뉴스 없이 업종 전체가 하루 크게 빠진 다음 거래일에는, 질 좋은 대형주의 일부 되돌림이 나오는 경향이 있다는 게 일반론이다. 다만 하락 이유가 뒤늦게 드러나면 이어서 빠지기도 한다.

## 4. 안쪽 관점 — AutoZone (AZO)
- 가격(도구 계산, tools/stock_data.py, 12/15 세션 기준): 12/15 하루 -5.70%(SPY -1.27%), 5거래일 -2.15%, 1개월 -9.37%, 52주 고점 대비 -23.9%, 200일선 아래. 12/15 거래량은 약 25.7만 주로 12/11(약 49.8만 주)보다 적었다. research.py 기준 종가 조회는 Yahoo 429로 실패 → 기준 종가 확인 못함(절대 가격은 근거에 쓰지 않음).
- 12/15 하락 원인: gurufocus(12/15 13:45 ET 기준)는 Dorman -4.8%, AutoZone -4.4%, O'Reilly -3.7%, Genuine Parts -1.6%로 자동차부품 업종 동반 하락을 전하면서 "회사 고유 뉴스 없음"이라고 썼다. 같은 날 O'Reilly도 -4.60%로 마감(도구 계산). Advance Auto Parts는 52주 신저가(investing.com). 원인 확인 못함 → 업종 수급성 하락으로 판단(중립~약한 악재).
- 직전 장 마감 뒤 ~ 08:30 KST 회사 뉴스: 새 뉴스 찾지 못함 → 중립.
- 해자: 미국 최대 DIY 자동차부품 소매망(전 세계 매장 8,081개), 부품 재고 밀도·당일 배송망이 원가·가용성 우위. 차량 평균 연식 고령화는 장기 수요 기반. 경기 방어적 성격.
- 숫자(FY27 1Q, 2026-11 분기 말, 12/8 발표): 매출 49.6억 달러 +7.2%(컨센 49.4억), 희석 EPS 37.51달러 +21%(컨센 약 35.2~35.5), 국내 동일점 +3.5%, 국내 커머셜 +8.4%. 다만 총이익률 개선 170bp 중 약 167bp가 LIFO 비현금 효과(질 낮은 비트) — 그래서 12/8 발표 당일에도 주가가 크게 빠졌다.
- 자본배분: 분기 자사주 약 8.8억 달러 매입(평균 약 3,136달러), 잔여 승인 7.3억 달러. 주식 수를 꾸준히 줄여 온 대표적 자사주 기업.
- 약점(버핏 렌즈의 감점): 자사주를 부채로 돌려 자본총계 마이너스, 순부채 수준은 이번에 확인 못함. CFO 사임(11/25 효력). 관세·DIY 객수 둔화.
- 애널리스트: 실적 뒤 목표가 조정(웰스파고 3,650 상향, BofA 3,600·TD Cowen 3,650 하향, Truist 3,593, Stifel 3,375 Hold, Mizuho 3,045 Neutral) — 대체로 매수 의견 유지.

## 5. 반대 시나리오
- 12/15 업종 급락의 숨은 원인(예: 대형 유통사의 부품 시장 진입, 관세 관련 소식)이 뒤늦게 드러나 업종 매도가 이어지는 경우. 또는 소매판매가 강하게 나와 금리 우려 속에서도 경기민감·기술주 위주로 SPY가 반등하고 방어주 AZO는 뒤처지는 경우.

## 결론
- 해자와 이익 성장이 확인된 회사가 회사 고유 뉴스 없이 업종 동반으로 하루 5.7% 빠졌고, 구간 안 회사 고유 악재 일정(실적·배당락)은 없다. 하방이 제한되는 이유(경기 방어 수요, 꾸준한 EPS 증가, 지속적 자사주)는 있으나, 원인 미확인 하락은 이어질 수도 있고 레버리지는 감점이다. 확인된 구간 안 촉매가 없어 p_beat 0.53, exp_excess +0.25%p.
- 관망도 검토했다(관망 가능). 이번 주 두 번 낸 OTIS는 12/15 SPY와 비슷하게 빠져 "과하게 빠진" 조건이 약해졌다고 보고 교체했다.

## 출처 (retrieved_at 2026-12-16T07:09:04+09:00, 공통)
- tools/stock_data.py AZO/ORLY/SPY (as_of 2026-12-15)
- https://gurufocus.com/news/9257788/dorman-dorm-stock-falls-48-today-as-auto-parts-peers-slide (as_of 2026-12-15)
- https://investing.com/news/company-news/advance-auto-parts-stock-hits-52week-low-at-3775-93CH-5087740 (as_of 확인 못함)
- https://stocktwits.com/news-articles/markets/equity/auto-zone-q1-revenue-beats-estimates-ceo-touts-improving-diy-transactions-growth-across-businesses/cN50qsrR9HQ (as_of 2026-11, FY27 1Q 분기 말 — 정확한 날짜 확인 못함)
- https://www.benzinga.com/analyst-stock-ratings/price-target/26/12/63988942/autozone-analysts-revise-their-forecasts-following-q1-results (as_of 2026-12)
- https://www.marketbeat.com/instant-alerts/transcript-autozone-q1-earnings-call-highlights-2026-12-08/ (as_of 2026-12-08)
- https://finviz.com/news/432447/the-week-ahead-inflation-data-final-triple-witching-of-2026 (as_of 2026-12-10)
- research.py close/macro 조회 실패(429) 기록: league/rounds/2026-12-16/claude/research-buffett.jsonl
