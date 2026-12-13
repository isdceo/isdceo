# 2026-12-14(월) 라운드 — dalio (지침 v2)

자료 확보 시각(공통): 2026-12-14T07:09:56+09:00 (모든 출처는 이 시각 이전 확보, 08:30 KST 이전 공개분만 사용)
snapshot.json sha256 9ceeaa0b... 확인 일치.

## 0. 국면 판단 (원칙 1: 기계가 어디에 있는지부터)
- 인플레이션 ↑: 미국 11월 CPI 전년비 3.7%(머니투데이 보도, 12/11 KST), 근원 2.9%(KB 환율 데일리 12/11). 연준은 12/9(현지) 25bp 인상, 추가 인상 시사(AP/La Nación, Korea Times). 미 10년물 12/11 종가 4.883%(research.py macro).
- 성장 ↓ 위험: AI 데이터센터 자금 조달 차질(Nscale 웨스트버지니아 공사 중단) → 12/10(현지) S&P500 -2.91%, 나스닥 -3.03%.
- 판정: "인플레 ↑ × 성장 둔화" 긴축 국면(스태그플레이션 쪽 사분면). 다만 12/11(현지) 브렌트 -6.0%($84.77), WTI -5.75%($77.20) — 이란 관련 긴장 완화 보도로 **인플레 충격이 일시 완화**되는 방향의 거시 충격이 발생. 이것이 이번 평가 구간의 핵심 거시 변수다.
- 12/11(현지) 미국: S&P500 +0.28%(7,066.17), 나스닥 +1.09%, SOX +4.24%, 마이크론 +6.62%, 항공주 +7~11%, 에너지주 -5%대(YTN 12/12 07:35, Korea Times 12/12).

## 1. KR — SK하이닉스(000660)
- 구간: 기준 12/11 종가 1,165,000원(research.py close) → 평가 12/14 15:30. 지수 KOSPI 12/11 종가 5,064.32(-5.36%, research.py macro / MTN 마감시황).
- 일정 점검: 실적 발표 구간 밖(확인 못함, 통상 1월 말). 마이크론 실적은 12/17(현지) 장후 — 구간 밖. 배당락 확인 못함. DART(snapshot): 12/10 자기주식처분결정(장외, 성과보상 성격, 소규모로 보도됨) → 중립. research.py dart는 DART_API_KEY 없음으로 조회 불가. 한국 거시(금통위·수출) 12/14 일정 확인 못함.
- 바깥 관점(일반론): 해외 원인으로 급락한 다음 거래일, 원인 시장(미국 반도체)이 먼저 크게 반등했으면 한국 고베타 반도체주는 시가부터 지수보다 크게 되돌리는 경향이 있다. 숫자 근거 없음(일반론).
- 안쪽 관점: 12/11 한국장은 미국 12/10 급락만 반영(KOSPI -5.36%, 하이닉스 -8.12%, 외국인 코스피 2.69조 순매도). 그 뒤 미국 12/11 세션의 SOX +4.24%, 마이크론 +6.62%는 한국 가격에 아직 미반영 → 호재(12/12 07:35 KST 보도). 하이닉스는 1년 변동성 93.8%(stock_data.py), 12/11 낙폭이 지수의 약 1.5배 → 반등 국면 베타가 지수보다 큼. 유가 -6%는 원화(원유 수입국) 강세 요인 → 외국인 매도 완화 가능(참고 신호).
- 리스크 패리티 관점: 하이닉스는 KOSPI 내 비중이 커 지수와 상관이 매우 높다. 초과수익은 사실상 '반도체 베타 × 지수 방향'에 걸린 베팅이므로 지수가 하락하면 초과도 음(-)이 된다. 확신을 낮춰 표기.
- 반대 시나리오(약 40%): 주말 사이 AI 인프라 자금 조달 악재 추가, 또는 월요일 아시아 시간 미 선물 약세 → 반등 실패 시 고베타로 지수 하회.
- p_beat 0.57, exp_excess +1.0%p.

## 2. US — 관망(WATCH)
- 구간: 기준 12/11 종가 → 평가 12/14 종가. SPY 기준 종가는 research.py에서 429로 "기준 종가 확인 못함".
- 일정: 12/14(월) 미국 경제지표 없음(Finviz/Schaeffer's 12/10 주간 일정: 월요일은 리사 쿡 이사 관련 백악관 조사위 회의만), PPI 12/15, 소매판매·PMI 12/16, 마이크론 12/17 장후 — 핵심 거시 촉매는 모두 구간 밖.
- 판단: 거시 렌즈의 동인(유가 하락·금리)은 12/11에 이미 가격화(항공 +7~11%, SOX +4.24%). 월요일 유가 방향은 주말 지정학 뉴스에 달려 있고 확인하지 못했다. 거시 근거 없는 개별 종목 선택은 원칙 위반 → 관망. 남은 개장일 4일로 관망 가능.
- 관망 점수 = -SPY 수익률. SPY 하루 기대수익 소폭 양(+)으로 보아 p_beat 0.47, exp_excess -0.05%p(추정).

## 출처
- research.py macro/close (Yahoo) KOSPI·^TNX·000660 12/11 종가, 확보 2026-12-14T07:07~07:09
- https://news.mtn.co.kr/article/2026121115522360181 (as_of 2026-12-11)
- https://www.ytn.co.kr/_ln/0104_202612120735215571 (as_of 2026-12-11)
- https://koreatimes.co.kr/world/20261212/wall-st-bounces-back-as-oil-price-slump-powers-ai-recovery (as_of 2026-12-11)
- https://www.lanacion.com.ar/usa/how-major-us-stock-indexes-fared-friday-12112026-nid11122026/ (as_of 2026-12-11)
- https://www.lanacion.com.ar/usa/how-major-us-stock-indexes-fared-thursday-12102026-nid10122026/ (as_of 2026-12-10)
- https://www.lanacion.com.ar/usa/how-major-us-stock-indexes-fared-wednesday-1292026-nid09122026/ (as_of 2026-12-09)
- https://kbthink.com/investment/fx/daily/261211.html (as_of 2026-12-11)
- https://finviz.com/news/432447/the-week-ahead-inflation-data-final-triple-witching-of-2026 (as_of 2026-12-10)
- https://finviz.com/news/425476/micron-technology-to-report-fiscal-first-quarter-results-on-december-17-2026 (as_of 확인 못함)
- https://dart.fss.or.kr/dsaf001/main.do?rcpNo=20261210000762 (as_of 2026-12-10)
