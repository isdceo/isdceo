# r1-wood — 2026-12-16(수) 라운드 (지침 v2)

확보 시각(공통): 2026-12-16T07:11:07+09:00 (TZ=Asia/Seoul date -Iseconds, 자료 수집 직후 측정)
snapshot.json sha256 확인: d3674d6e271c87b9a5ad8ac9f0bf86da31c6b79af463bc819407e6ae4d127cee (일치)
research.py: macro, close(011070, TRMB) 모두 Yahoo HTTP 429 → 기준 종가 확인 못함. dart 서브명령은 DART_API_KEY 없음(not_configured) → 공시는 snapshot과 기사로 확인.

## KR — 011070 LG이노텍 (매수 후보)

1. 구간: 기준 12/15 종가(15:30) → 평가 12/16 종가(15:30), 지수 KOSPI.
2. 일정 점검: 구간 안 실적 발표 없음(4분기 실적은 2027년 1월 예상, 추정). 배당락 확인 못함. 보호예수·대주주 매도 공시는 snapshot(12/15까지)에서 해당 없음. 국내 거시(금통위) 확인 못함.
3. 바깥 관점(일반론): 대형 시설투자 공시 다음 날에는 '수요 확신 신호'와 '현금흐름 부담'이 엇갈린다. 고객 계약이 동반되지 않은 증설은 반응이 둘로 갈리는 편이다. AI 서버 테마로 해석되면 첫날 강세가 나오는 경향이 있다(일반론, 수치 출처 없음).
4. 안쪽 관점(호재, 12/15 장 마감 뒤): 12/15 이사회에서 반도체 기판(FC-BGA)에 사상 최대인 약 3조원 투자를 결의했다. 국내 신공장 1조492억원(자기자본의 18.2%), 베트남 법인 1조2194억원(연결 총자산의 10.2%), 기존 공장 설비 고도화 약 7000억원(2030년까지). 기사 게재는 한경 12/15 18:06, 파이낸셜뉴스 12/15 18:19, 서울파이낸스 '16일 개장 전 주요 공시' 12/16 07:00. 한경 보도로는 AI 서버용 FC-BGA를 두고 글로벌 빅테크와 LTA를 논의 중이고, 이번 투자는 계약을 앞둔 선제 증설이다. 다만 LTA 체결은 확인되지 않았다(파이낸셜뉴스 기사에는 LTA 언급 없음). 내 렌즈로 보면, 카메라모듈 단일 고객 의존 기업이 AI 가속기 기판 S-곡선으로 옮겨 가는 전환 신호다. 회사 목표는 2028년 하이엔드 진입, 2030년 패키지솔루션 매출 3조원이다. 공시 원문은 DART API 미설정으로 직접 열지 못했고, 기사 인용 공시 수치 기준이다(snapshot disclosures는 12/15 장중분까지만 있어 이 건은 없음 → '공시 미확인, 기사 기준').
5. 반대 시나리오: 시가총액 대비 큰 투자(규모 비율은 확인 못함)를 LTA 없는 '자금 부담'으로 읽어 매도세가 나올 수 있다. 미국 장에서 NVDA가 52주 신저가를 내는 등 AI 하드웨어 심리가 약하다(Yahoo 라이브 블로그 기준 12/15 마감 120달러 하회). 이 경우 AI 테마 해석이 막힌다.
- 참고: tools/stock_data.py 011070.KS 결과에 52주 고가 등 이상치로 보이는 값이 있어 가격·추세 숫자는 쓰지 않는다. research.py 기준 종가는 확인 못함.
- p_beat 0.55, exp_excess +0.8%p

## US — TRMB Trimble (매수 후보)

1. 구간: 기준 12/15 종가 → 평가 12/16 정규장 종가(KST 12/17 06:00), 지수 SPY.
2. 일정 점검: TRMB 실적 발표는 구간 밖(다음 분기 실적 2027년 2월 예상, 추정). 배당 없음(확인 못함). 거시: 미국 11월 소매판매가 12/16 08:30 ET로 잡혀 있다는 자료(stockhub 주간 캘린더)가 있지만, TD 표와 엇갈려 '잠정'이다. FOMC는 구간 밖. 시장 배경으로 12/15 S&P500 -1.30%, VIX 25.4(Yahoo 라이브 블로그, 12/15 마감)라 변동성이 크다.
3. 바깥 관점(일반론): 사업부 매각과 시가총액 대비 큰 자사주 매입을 함께 발표하면, 다음 정규장에서 시간외 상승의 상당 부분이 유지되는 편이다. 하락장에서는 일부 반납된다(일반론, 수치 출처 없음).
4. 안쪽 관점(호재, 12/15 장 마감 뒤): CNBC 라이브(12/15 16:44 EST 갱신)와 Investing.com·Newsquawk 보도에 따르면 Trimble은 운송·물류(T&L) 부문을 두 건의 현금 거래로 총 22억 달러에 판다. Transporeon·Enterprise·Forestry는 Advent·Generation에, Maps는 WCAS에 6억 달러에 넘긴다. 이는 LTM EBITDA 약 1.39억 달러의 15.8배이고, 세후 순현금은 약 21억 달러로 예상된다. 함께 최대 17억 달러 신규 자사주 매입을 승인했고, 이는 남은 잔액 2.66억 달러의 기존 프로그램을 대체한다. 시간외 약 +2%. 내 렌즈로 보면, 저성장 물류 소프트웨어를 떼고 건설 기술(위치정밀·기계 자동화·연결 건설 소프트웨어)에 집중하는 구조 전환이다. 건설 자동화·자율 기계 S-곡선 위에 있는 기업으로 분류하지만, 순수 파괴적 혁신 기업은 아니라는 한계를 인정한다. stock_data.py 기준 1개월 -7.26%, 52주 고점 대비 -37%로 며칠 오른 테마가 아니다(research.py 기준 종가는 429로 확인 못함). 17억 달러는 시가총액 대비 두 자릿수 %로 추정(발행주식수 확인 못함).
5. 반대 시나리오: 소매판매 지표나 AI 하드웨어 매도로 시장 전반이 위험회피로 흐르면 시간외 상승이 정규장에서 지워진다. 또 '매각가가 2023년 Transporeon 인수가(약 20억 달러)를 겨우 회수한 수준'이라는 해석이 퍼질 수 있다.
- p_beat 0.55, exp_excess +0.7%p

## 출처
- https://www.hankyung.com/article/2026121519811 (as_of 2026-12-15, 게재 12/15 18:06)
- https://www.fnnews.com/news/202612151819486250 (as_of 2026-12-15, 게재 12/15 18:19)
- https://www.seoulfn.com/news/articleView.html?idxno=645905 (as_of 2026-12-15, 게재 12/16 07:00)
- https://www.cnbc.com/2026/12/15/stocks-moving-the-most-today-live-updates.html (as_of 2026-12-15, 갱신 12/15 16:44 EST)
- https://www.investing.com/news/company-news/trimble-sells-tl-segment-for-22b-in-two-separate-deals-93CH-5088269 (as_of 2026-12-15)
- https://newsquawk.com/headlines/trimble-trmb-to-sell-its-transportation--logistics-segment-for-usd-22bln (as_of 2026-12-15)
- https://finance.yahoo.com/markets/live/stock-market-today-dow-slips-sp-500-and-nasdaq-pare-gains-as-oracle-stock-rises-bitcoin-drops-154553516.html (as_of 2026-12-15)
- https://stockhub.kr/en/insights/macro-weekly-20261214 (as_of 2026-12-14, 검색 요약으로만 확인)
