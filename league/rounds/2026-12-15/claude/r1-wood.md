# r1-wood — 2026-12-15(화) 라운드, 지침 v2 (캐시 우드 철학 분석가 페르소나)

교육·토론용 분석이며 투자 권유가 아니다.

## 1. 구간
- KR: 12/14 종가(15:30 KST) → 12/15 종가(15:30 KST), 지수 KOSPI
- US: 12/14 종가(KST 12/15 06:00) → 12/15 종가(KST 12/16 06:00), 지수 SPY
- 진행자 일정표: 거시·실적·배당락 모두 "확인 못함". research.py macro·close는 07:06~07:09 KST 두 차례 모두 Yahoo 429 → KOSPI·SPY·ORCL 기준 종가 확인 못함.

## 2. 일정 점검
- ORCL 실적(FY27 2분기): 12/14(월) 미국 장 마감 뒤 발표(Investing.com 기사 12/14 16:26 ET, TipRanks 21:46 UTC = KST 12/15 06:46). 기준 종가 뒤·평가 종가 전 → 구간 안 첫 정규장에 반영되는 촉매.
- ORCL 배당: 주당 0.50달러, 기준일 2027-01-08(Investing.com) → 배당락 구간 밖.
- 미국 거시: 12/15 PPI 예정이라는 2차 출처(journalarta, 12/10 게시) 1건, 소매판매는 12/16이라는 출처가 많음 — 공식 일정 확인 못함. FOMC는 12/8~9 완료(전날 라운드 확인).
- KR: 스냅샷 DART(12/1~12/14, 128건)에서 12/14 접수 건 중 혁신 S-곡선 종목의 계약·출시·승인·실적 공시 없음(엘앤에프 사채 발행결과, 젬백스 유상증자, 넥스틴 무상증자 정정 등 — 내 렌즈 밖이거나 희석성).

## 3. 바깥 관점 (일반론)
- 장후 실적 서프라이즈로 시간외 상승한 대형주는 다음 정규장에서 상승분 일부를 유지하는 경우가 많지만, 오라클은 9월(FY27 1분기) 시간외 최대 +9%에서 다음 날 약 -2%로 뒤집힌 전례가 있다(TipRanks). 수치 통계 출처 없음 — 일반론.

## 4. 안쪽 관점
### US: ORCL (오라클) — 매수 후보
- 호재(12/14 장후, CNBC): 매출 221억달러(+38%, 예상 213.2억), 조정 EPS 2.04달러(예상 1.89), 클라우드 매출 143억달러(+80%, 예상 133.9억), OCI +146%, 구글·메타 등 신규 OCI 계약 420억달러. 다음 분기 가이던스: 매출 +36~40%(중간값 약 237.2억 vs 예상 233.5억), 클라우드 +75~81%(약 158억 vs 152.1억) — 둘 다 컨센서스 상회.
- 악재: RPO 6,380억달러로 전 분기(6,640억) 대비 약 -4%, 컨센서스(약 6,918억) 하회. 분기 FCF 약 -244억달러, 부채 약 1,350억달러, 분기 capex 308억달러(2차 출처), 조정 EPS에 Ampere 지분 매각 이익 27억달러(세전) 포함. CFO는 FY2030까지 차환 외 신규 자본조달 계획 없다고 언급(호재 쪽).
- 시간외: +3.5%(TipRanks)~+6%(CNBC) — 출처마다 다름.
- 가격 위치(tools/stock_data.py, 기준 12/14): 1개월 -22.4%, 6개월 -48.5%, 52주 고점 대비 -60.0%, 50일·200일선 아래. 4분기 들어 -28%(나스닥 -13%) — 기대가 크게 낮아진 상태에서의 서프라이즈.
- 렌즈: AI 인프라(클라우드 GPU 임대) S-곡선의 핵심 공급자이고, 오늘 새로 확인된 사건(실적+계약+가이던스 상향)이 있다. 5년 TAM은 필터로만 사용.

### KR: 관망
- 혁신 S-곡선 종목의 개별 신규 사건(공시) 없음. 오라클 호실적이 SK하이닉스·전력기기로 번질 수 있으나 테마 파급일 뿐 종목 고유 사건이 아니고, 이번 주 이미 KR 실제 종목 1건을 냈으며 관망 가능(1+3=4≥2).

## 5. 반대 시나리오
- ORCL: 컨퍼런스콜 뒤 시장이 RPO 전분기 감소·FCF -244억달러·부채 1,350억달러에 초점을 맞추면서 9월처럼 갭 상승이 장중에 소멸, 금리 상승 우려(12/15 PPI 가능성)까지 겹치면 SPY를 밑돌 수 있다.
- KR 관망: 오라클 호재로 반도체 중심 KOSPI가 크게 오르면 관망은 지수 상승분만큼 진다.

## 6. 결론
- US: ORCL 매수, p_beat 0.62, exp_excess +2.5%p
- KR: WATCH(관망)

## 출처 (확보 시각 2026-12-15T07:09:08+09:00)
- https://www.cnbc.com/2026/12/14/oracle-orcl-q2-earnings-report-2027.html (as_of 2026-11-30, 분기 말일)
- https://ca.investing.com/news/stock-market-news/oracle-stock-climbs-as-q2-earnings-and-revenue-top-estimates-5012887 (as_of 2026-11-30)
- https://www.tipranks.com/news/article/will-oracle-stock-hold-its-post-earnings-gains-this-time-heres-what-investors-need-to-know (as_of 2026-12-14)
- https://tradersagency.com/blog/oracle-q2-fy2027-revenue-jumps-38percent-to-dollar221b-as-dollar42b-google-meta-cloud-deals-lift-rpo-to-dollar638b-free-cash-flow-negative-dollar244b (as_of 2026-11-30)
- https://journalarta.com/en/2026/12/10/economic-calendar-fed-cpi-ppi-key-dates-december-2026/ (as_of 2026-12-10)
- tools/stock_data.py ORCL (as_of 2026-12-14), tools/research.py close/macro (429, 확인 못함)
- league/rounds/2026-12-15/snapshot.json DART disclosures (as_of 2026-12-14)
