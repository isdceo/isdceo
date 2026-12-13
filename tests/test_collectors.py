"""수집기·공유판·공통 자료 테스트.  실행: python3 -m unittest discover -s tests -v"""
import json, re, shutil, sys, tempfile, unittest
from datetime import date, datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import league as L  # noqa: E402
import collectors as C  # noqa: E402
from test_league import new_league, pick, price, checked  # noqa: E402


def mock(market, rows):
    return C.MockProvider({market: rows})


class Collect(unittest.TestCase):
    def test_wrong_trade_date_is_failure_not_recorded(self):
        d = new_league()
        r = C.collect(d, mock("US", [{"ticker": "AAPL", "session": "2026-11-09", "close": 200.0}]),
                      "US", ["AAPL"], date(2026, 11, 10), "provisional")
        self.assertEqual(r["recorded"], [])
        self.assertIn("응답 거래일 2026-11-09", r["failed"][0]["reason"])
        self.assertEqual(L.read_ledger(d, "prices"), [])

    def test_missing_ticker_and_bad_close_fail(self):
        d = new_league()
        r = C.collect(d, mock("KR", [{"ticker": "005930", "session": "2026-11-10", "close": 0}]),
                      "KR", ["005930", "000660"], date(2026, 11, 10), "provisional")
        self.assertEqual(sorted(f["ticker"] for f in r["failed"]), ["000660", "005930"])

    def test_provisional_not_written_after_final(self):
        d = new_league()
        C.collect(d, mock("US", [{"ticker": "AAPL", "session": "2026-11-10", "close": 201.0}]), "US", ["AAPL"], date(2026, 11, 10), "final")
        r = C.collect(d, mock("US", [{"ticker": "AAPL", "session": "2026-11-10", "close": 200.5}]), "US", ["AAPL"], date(2026, 11, 10), "provisional")
        self.assertEqual(r["skipped"][0]["reason"], "이미 확정 값 있음")
        self.assertEqual(L.price_index(d)[("US", "AAPL", "2026-11-10")]["close"], 201.0)

    def test_final_differs_from_provisional_records_discrepancy(self):
        d = new_league()
        C.collect(d, mock("US", [{"ticker": "AAPL", "session": "2026-11-10", "close": 200.0}]), "US", ["AAPL"], date(2026, 11, 10), "provisional")
        r = C.collect(d, mock("US", [{"ticker": "AAPL", "session": "2026-11-10", "close": 201.0}]), "US", ["AAPL"], date(2026, 11, 10), "final")
        self.assertEqual(r["discrepancies"][0]["diff_pct"], 0.5)
        self.assertEqual(L.read_ledger(d, "price_checks")[0]["previous_status"], "provisional")
        self.assertEqual(L.price_index(d)[("US", "AAPL", "2026-11-10")]["status"], "final")
        self.assertEqual(L.verify(d), [])

    def test_final_collection_writes_corporate_actions_and_check(self):
        d = new_league()
        C.collect(d, mock("US", [{"ticker": "KO", "session": "2026-11-10", "close": 70.0,
                                  "dividends": [{"ex_date": "2026-11-10", "amount": 0.51, "currency": "USD"}]}]),
                  "US", ["KO"], date(2026, 11, 10), "final")
        types = [c["type"] for c in L.read_ledger(d, "corporate_actions")]
        self.assertEqual(types, ["dividend", "checked"])

    def test_end_to_end_mock_scoring_over_weekend(self):
        # 월요일 라운드: 기준 금요일(11/13) → 평가 월요일(11/16). 확인 기록은 거래일(11/16)만 있으면 됨
        d = new_league()
        pick(d, "buffett", "2026-11-16", "US", "AAPL")
        C.collect(d, mock("US", [{"ticker": "AAPL", "session": "2026-11-13", "close": 200.0}]), "US", ["AAPL"], date(2026, 11, 13), "final")
        C.collect(d, mock("US", [{"ticker": "AAPL", "session": "2026-11-16", "close": 203.0}]), "US", ["AAPL"], date(2026, 11, 16), "final")
        w = L.run_scoring(d, today=date(2026, 11, 17))[0]
        self.assertEqual((w["status"], w["score"]), ("final", 1.5))

    def test_unconfigured_providers_raise(self):
        for name in ("krx_openapi", "tiingo", "alphavantage", "alpaca", "kis"):
            with self.assertRaises(C.NotConfigured):
                C.PROVIDERS[name]()


class AlphaVantageProvider(unittest.TestCase):
    """Alpha Vantage 응답 해석 (네트워크 없이 _get을 바꿔 끼움)."""
    DAILY = {"Time Series (Daily)": {"2026-11-13": {"4. close": "100.00"}, "2026-11-16": {"4. close": "101.50"},
                                     "2026-11-17": {"4. close": "50.40"}}}
    DIVS = {"symbol": "X", "data": [{"ex_dividend_date": "2026-11-16", "amount": "0.25", "payment_date": "2026-12-01"},
                                    {"ex_dividend_date": "2026-08-14", "amount": "0.25"}]}
    SPLITS = {"symbol": "X", "data": [{"effective_date": "2026-11-17", "split_factor": "2.0000"}]}

    def provider(self, answers):
        import os
        os.environ["ALPHAVANTAGE_API_KEY"] = "test-key"
        os.environ["AV_PACE_SEC"] = "0"
        C.AlphaVantage._cache.clear()
        self._nq = getattr(self, "_nq", C.nasdaq_dividends)
        C.nasdaq_dividends = lambda s: getattr(self, "nasdaq", {})      # 네트워크 없이 Nasdaq 배당 일정
        p = C.AlphaVantage()
        calls = []
        def fake(url, headers=None):
            fn = re.search(r"function=([A-Z_]+)", url).group(1)
            calls.append(fn)
            return answers[fn]
        p._get = fake
        return p, calls

    def tearDown(self):
        import os
        os.environ.pop("ALPHAVANTAGE_API_KEY", None); os.environ.pop("AV_PACE_SEC", None)
        C.AlphaVantage._cache.clear()
        if hasattr(self, "_nq"):
            C.nasdaq_dividends = self._nq

    def test_nasdaq_dividend_cross_check(self):
        """Nasdaq 일정에 배당이 있는데 Alpha Vantage에 없거나 금액이 다르면 '확인 완료'를 남기지 않아 채점이 보류된다."""
        no_div = {"symbol": "X", "data": []}
        cases = [({"X": 0.94}, no_div, True),                 # FER 사례: Alpha Vantage 누락
                 ({"X": 0.30}, self.DIVS, True),              # 금액 불일치(0.25 vs 0.30)
                 ({"X": 0.25}, self.DIVS, False),             # 일치
                 ({}, self.DIVS, False),                      # Nasdaq에 없음 → Alpha Vantage 값 그대로
                 ({}, no_div, False)]                         # 둘 다 없음
        for nq, divs, held in cases:
            self.nasdaq = nq
            p, _ = self.provider({"TIME_SERIES_DAILY": self.DAILY, "DIVIDENDS": divs, "SPLITS": self.SPLITS})
            d = new_league()
            r = C.collect(d, p, "US", ["X"], date(2026, 11, 16), "final")
            self.assertEqual(r["recorded"], ["X"])                                        # 종가는 기록
            cas = L.read_ledger(d, "corporate_actions")
            self.assertEqual(bool(r["dividend_holds"]), held, (nq, divs))
            self.assertEqual(any(c["type"] == "checked" for c in cas), not held, (nq, divs))
            ok, amt, *_ = L.ca_for(cas, "US", "X", date(2026, 11, 13), date(2026, 11, 16))
            self.assertEqual(ok, not held)
        # 보류 해소: 운영자가 공식 발표로 확인해 기록
        C.manual_dividend(d, "US", "X", date(2026, 11, 16), 0.0, "test: 회사 발표 확인 — 배당 없음")
        self.assertTrue(L.ca_for(L.read_ledger(d, "corporate_actions"), "US", "X", date(2026, 11, 13), date(2026, 11, 16))[0])
        with self.assertRaises(ValueError):
            C.manual_dividend(d, "US", "X", date(2026, 11, 16), 0.5, "  ")

    def test_nasdaq_unavailable_warns_and_keeps_alpha_vantage(self):
        self.nasdaq = None
        p, _ = self.provider({"TIME_SERIES_DAILY": self.DAILY, "DIVIDENDS": self.DIVS, "SPLITS": self.SPLITS})
        d = new_league()
        r = C.collect(d, p, "US", ["X"], date(2026, 11, 16), "final")
        self.assertTrue(r["warnings"] and not r["dividend_holds"])
        self.assertTrue(any(c["type"] == "checked" for c in L.read_ledger(d, "corporate_actions")))

    def test_pacing_spans_instances_and_price_only_skips_dividends(self):
        """세션마다 새 인스턴스를 만들어도 호출 간격을 지키고(초당 제한), 비교 지수는 배당을 부르지 않는다."""
        import os
        os.environ["ALPHAVANTAGE_API_KEY"] = "test-key"; os.environ["AV_PACE_SEC"] = "13"
        C.AlphaVantage._cache.clear(); C.AlphaVantage._last_call = 0.0
        slept, t = [], [1000.0]
        real_sleep, real_mono = C.time.sleep, C.time.monotonic
        C.time.sleep = lambda x: (slept.append(round(x, 1)), t.__setitem__(0, t[0] + x))
        C.time.monotonic = lambda: t[0]
        try:
            calls = []
            def mk():
                p = C.AlphaVantage()
                p._get = lambda url, headers=None: (calls.append(re.search(r"function=([A-Z_]+).*symbol=([A-Z-]+)", url).groups()),
                                                     {"TIME_SERIES_DAILY": self.DAILY, "DIVIDENDS": self.DIVS}[calls[-1][0]])[1]
                return p
            a = mk(); a.price_only = {"SPY"}
            a.fetch("US", ["SPY"], date(2026, 11, 16))                         # 일봉만
            b = mk(); b.fetch("US", ["X"], date(2026, 11, 16))                 # 새 인스턴스: 그래도 13초 쉼
            self.assertEqual(calls, [("TIME_SERIES_DAILY", "SPY"), ("TIME_SERIES_DAILY", "X"), ("DIVIDENDS", "X")])
            self.assertEqual(slept, [13.0, 13.0])
        finally:
            C.time.sleep, C.time.monotonic = real_sleep, real_mono
            C.AlphaVantage._last_call = 0.0

    def test_deferred_base_session(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "US", "AAPL")                          # 기준 11/9, 평가 11/10 (미국 장 마감 11/11 06:00 KST)
        # 11/10 10:30: 평가 전이면 미국 기준 종가는 아직 받지 않는다(다음 날 평가와 함께)
        self.assertNotIn(("US", "2026-11-09"), C.due_sessions(d, date(2026, 11, 10), {"US"}))
        self.assertIn(("US", "2026-11-09"), C.due_sessions(d, date(2026, 11, 10)))   # 미루지 않으면 받음(예전 동작)
        due = C.due_sessions(d, date(2026, 11, 11), {"US"})
        self.assertIn("AAPL", due[("US", "2026-11-09")]); self.assertIn("AAPL", due[("US", "2026-11-10")])

    def test_nasdaq_rows_parsing(self):
        import io
        body = {"data": {"calendar": {"rows": [
            {"symbol": "FER", "dividend_Ex_Date": "11/06/2026", "dividend_Rate": 0.941378},
            {"symbol": "BRK/B", "dividend_Ex_Date": "11/06/2026", "dividend_Rate": "1.5"},
            {"symbol": "OLD", "dividend_Ex_Date": "11/05/2026", "dividend_Rate": 1}]}}}
        real = C.urllib.request.urlopen
        C.urllib.request.urlopen = lambda req, timeout=30: io.BytesIO(json.dumps(body).encode())
        try:
            fn = self._nq if hasattr(self, "_nq") else C.nasdaq_dividends
            self.assertEqual(fn(date(2026, 11, 6)), {"FER": 0.941378, "BRK.B": 1.5})
        finally:
            C.urllib.request.urlopen = real

    def test_close_and_dividend_on_ex_date(self):
        p, calls = self.provider({"TIME_SERIES_DAILY": self.DAILY, "DIVIDENDS": self.DIVS, "SPLITS": self.SPLITS})
        q = p.fetch("US", ["BRK.B"], date(2026, 11, 16))[0]
        self.assertEqual((q.ticker, q.session, q.close), ("BRK.B", "2026-11-16", 101.5))
        self.assertEqual(q.dividends, [{"ex_date": "2026-11-16", "amount": 0.25, "currency": "USD", "pay_date": "2026-12-01"}])
        self.assertEqual(q.splits, [])
        self.assertEqual(calls, ["TIME_SERIES_DAILY", "DIVIDENDS"])          # 분할 조회는 하지 않음
        p.fetch("US", ["BRK.B"], date(2026, 11, 13))                          # 같은 실행의 다른 세션은 다시 부르지 않음
        self.assertEqual(calls, ["TIME_SERIES_DAILY", "DIVIDENDS"])

    def test_big_move_checks_splits(self):
        p, calls = self.provider({"TIME_SERIES_DAILY": self.DAILY, "DIVIDENDS": self.DIVS, "SPLITS": self.SPLITS})
        q = p.fetch("US", ["X"], date(2026, 11, 17))[0]
        self.assertEqual(q.splits, [{"ex_date": "2026-11-17", "ratio": 2.0}])
        self.assertIn("SPLITS", calls)

    def test_rate_limit_note_is_error_and_not_recorded(self):
        note = {"Information": "Our standard API rate limit is 25 requests per day."}
        p, _ = self.provider({"TIME_SERIES_DAILY": self.DAILY, "DIVIDENDS": note, "SPLITS": self.SPLITS})
        self.assertEqual(p.fetch("US", ["X"], date(2026, 11, 16)), [])        # 배당을 확인 못 하면 기록하지 않음
        self.assertTrue(any("rate limit" in e.get("body", "") for e in p.errors))
        d = new_league()
        r = C.collect(d, p, "US", ["X"], date(2026, 11, 16), "final")
        self.assertEqual(r["recorded"], [])
        self.assertFalse([x for x in L.corporate_actions(d) if x.get("ticker") == "X"])


class MakeCsv(unittest.TestCase):
    def test_round_trip_through_import(self):
        d = new_league()
        picks = [{"agent_id": "buffett", "agent_version": 1, "market": m, "ticker": t, "name": n,
                  "locked_at": "2026-11-10T08:15:00+09:00", "rationale": "근거, 쉼표와 \"따옴표\" 포함\n줄바꿈",
                  "risks": ["위험1", "위험2"], "sources": [{"url": "https://x", "as_of": "2026-11-09",
                                                         "retrieved_at": "2026-11-10T07:10:00+09:00"}]}
                 for m, t, n in (("KR", "005930", "삼성전자"), ("US", "AAPL", "Apple"))]
        out = L.make_csv(picks, "2026-11-10", d / "x.csv")
        ok, bad = L.import_csv(d, out, "claude", dry_run=True)
        self.assertEqual(bad, [])
        self.assertEqual(ok[0]["sources"][0]["retrieved_at"], "2026-11-10T07:10:00+09:00")
        self.assertEqual(ok[0]["risks"], ["위험1", "위험2"])


class WeeklyCloseAndDue(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()) / "sample"
        L.make_sample(self.d, close_week=False)        # W46 예시: 마감 전 상태
        from test_league import use_mode
        use_mode(self.d)                                # 예전 통합 방식(v1.8) 시험

    def test_close_fixes_decision_and_updates_roster(self):
        before = L.weekly(self.d, "2026-W46", "claude")["decision"]
        recs = L.weekly_close(self.d, "2026-W46", now="2026-11-16T06:30:00+09:00")
        self.assertEqual({r["team"] for r in recs}, {"claude", "shushu"})
        c = next(r for r in recs if r["team"] == "claude")
        self.assertEqual((c["eliminate"], c["replacement"], c["effective_week"]),
                         (before["eliminate"], before["replacement"], "2026-W47"))
        r = L.load_roster(self.d)
        out = next(a for a in r["claude"] if a["id"] == before["eliminate"])
        new = next(a for a in r["claude"] if a["id"] == before["replacement"])
        self.assertEqual((out["status"], out["eliminated_week"]), ("eliminated", "2026-W46"))
        self.assertEqual((new["status"], new["joined_week"]), ("active", "2026-W47"))
        self.assertNotIn(before["replacement"], [b["id"] for b in r["bench"]])
        # 마감한 주의 순위표에는 탈락자가 남고 신규 합류자는 없다
        ids = [x["agent_id"] for x in L.weekly(self.d, "2026-W46", "claude")["ranking"]]
        self.assertIn(before["eliminate"], ids)
        self.assertNotIn(before["replacement"], ids)
        # 마감 후 다시 계산해도 결정은 기록된 값 그대로
        self.assertEqual(L.weekly(self.d, "2026-W46", "claude")["decision"]["replacement"], before["replacement"])
        # 다시 마감해도 중복 기록 없음
        self.assertEqual(L.weekly_close(self.d, "2026-W46"), [])
        self.assertEqual(L.verify(self.d), [])

    def test_due_sessions_lists_only_missing_finals(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        due = C.due_sessions(d, date(2026, 11, 11))
        self.assertEqual(due, {("KR", "2026-11-09"): ["KOSPI"], ("KR", "2026-11-10"): ["005930", "KOSPI"]})
        self.assertEqual(C.due_sessions(d, date(2026, 11, 10)), {("KR", "2026-11-09"): ["KOSPI"]})

    def test_collect_due_skips_without_keys(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "US", "AAPL")
        rep = C.collect_due(d, date(2026, 11, 11))
        self.assertTrue(rep["skipped"])
        self.assertTrue(all("환경변수" in x["reason"] for x in rep["skipped"]))
        self.assertEqual(rep["collected"], [])


class Guidelines(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp())
        self.d = new_league()
        for aid in ("buffett", "lynch", "dalio", "wood", "burry"):
            cur, arch = L.guideline_paths(aid, 1, self.root)
            cur.parent.mkdir(parents=True, exist_ok=True); arch.parent.mkdir(parents=True, exist_ok=True)
            cur.write_text(f"{aid} v1"); arch.write_text(f"{aid} v1")

    def test_register_then_ok(self):
        r = L.guideline_check(self.d, date(2026, 11, 9), root=self.root)
        self.assertTrue(all(x["status"] == "registered" for x in r))
        self.assertTrue(all(x["status"] == "ok" for x in L.guideline_check(self.d, date(2026, 11, 10), root=self.root)))

    def test_unapproved_edit_detected(self):
        L.guideline_check(self.d, date(2026, 11, 9), root=self.root)
        (self.root / ".claude" / "agents" / "wood.md").write_text("wood v1 + 몰래 수정")
        r = {x["agent_id"]: x["status"] for x in L.guideline_check(self.d, date(2026, 11, 10), root=self.root)}
        self.assertEqual(r["wood"], "unapproved_edit")

    def test_approved_new_version_registered_with_effective_round(self):
        L.guideline_check(self.d, date(2026, 11, 9), root=self.root)
        # 승인(PR 머지) 결과: v2 보관본 + 현재 파일 교체 + roster 버전 2
        cur, arch = L.guideline_paths("lynch", 2, self.root)
        arch.write_text("lynch v2"); cur.write_text("lynch v2")
        r = json.loads((self.d / "agents" / "roster.json").read_text())
        next(a for a in r["claude"] if a["id"] == "lynch")["version"] = 2
        (self.d / "agents" / "roster.json").write_text(json.dumps(r, ensure_ascii=False))
        res = {x["agent_id"]: x for x in L.guideline_check(self.d, date(2026, 11, 16), root=self.root)}
        self.assertEqual(res["lynch"]["status"], "registered")
        g = [x for x in L.read_ledger(self.d, "guidelines") if x["agent_id"] == "lynch"]
        self.assertEqual([(x["version"], x["effective_round"]) for x in g], [(1, "2026-11-09"), (2, "2026-11-16")])


class RosterValidation(unittest.TestCase):
    def test_version_and_membership_checked(self):
        d = new_league()
        cfg = L.load_config(d)
        mk = lambda agent, ver: L.make_pick("claude", agent, ver, "2026-11-10", "KR", "005930", "삼성전자",
                                            "2026-11-10T08:00:00+09:00", "근거", ["위험"], [{"url": "x", "as_of": "2026-11-09"}], cfg)
        self.assertEqual(L.validate_pick(mk("buffett", 1), d, cfg, []), [])
        self.assertTrue(any("버전 불일치" in e for e in L.validate_pick(mk("buffett", 2), d, cfg, [])))
        self.assertTrue(any("명단에 없음" in e for e in L.validate_pick(mk("nobody", 1), d, cfg, [])))
        # 대기 후보는 승격 전에는 제출 불가
        self.assertTrue(any("명단에 없음" in e for e in L.validate_pick(mk("momentum", 1), d, cfg, [])))


class Readiness(unittest.TestCase):
    def test_reports_known_gaps(self):
        items = {i["item"]: i for i in L.readiness(L.ROOT / "league")}
        self.assertEqual(items["미국 S&P 500 + NASDAQ-100"]["status"], "done")
        on = L.load_config(L.ROOT / "league").get("automation_enabled")
        self.assertEqual(items["자동화 스위치 (automation_enabled)"]["status"], "done" if on else "todo")
        self.assertIn(items["한국 KOSPI200 + KOSDAQ150"]["status"], ("done", "todo"))


class SandboxRouting(unittest.TestCase):
    def test_sandbox_prefixed_teams_use_sandbox_ledger(self):
        self.assertEqual(L.ledger_dir_for("sandbox").name, "sandbox")
        self.assertEqual(L.ledger_dir_for("sandbox-claude").name, "sandbox")
        self.assertEqual(L.ledger_dir_for("claude").name, "league")


class Outages(unittest.TestCase):
    def test_outage_counts_as_missed_with_reason(self):
        d = new_league()
        cfg = L.load_config(d)
        for m, t in (("KR", "005930"), ("US", "AAPL")):
            L.append(d, "picks", L.make_pick("claude", "buffett", 1, "2026-11-09", m, t, t, "2026-11-09T08:00:00+09:00", "", [], [], cfg))
        L.record_outage(d, "claude", "2026-11-10", "Claude 사용 한도 도달로 라운드 미실행", now="2026-11-10T08:31:00+09:00")
        r = [x for x in L.weekly(d, "2026-W46")["ranking"] if x["agent_id"] == "buffett"][0]
        self.assertEqual((r["picks"], r["expected"], r["missed"]), (2, 10, 8))       # 장애일도 미제출로 집계
        self.assertEqual(r["outage_rounds"], ["2026-11-10"])
        self.assertIn("사용 한도", r["outage_reasons"][0])
        with self.assertRaises(ValueError):
            L.record_outage(d, "nobody", "2026-11-10", "x")


class Safeguards(unittest.TestCase):
    def test_extreme_move_held(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        price(d, "KR", "005930", "2026-11-10", 50000)        # −50%: 분할 누락 의심
        w = L.run_scoring(d, today=date(2026, 11, 11))[0]
        self.assertEqual(w["status"], "held")
        self.assertIn("±30%", w["reason"])


class PublicAndSnapshot(unittest.TestCase):
    def setUp(self):
        self.d = Path(tempfile.mkdtemp()) / "sample"
        L.make_sample(self.d)

    def test_public_export_has_no_raw_prices(self):
        out = self.d / "pub.js"
        L.export(self.d, out, public=True)
        txt = out.read_text()
        self.assertNotRegex(txt, r'"(base_close|eval_close|close)"\s*:')
        self.assertIn('"public": true', txt)
        self.assertIn('"score"', txt)

    def test_private_export_keeps_prices(self):
        out = self.d / "priv.js"
        L.export(self.d, out)
        self.assertIn('"base_close"', out.read_text())

    def test_build_site_contains_only_public_data(self):
        out = Path(tempfile.mkdtemp()) / "site"
        files = L.build_site(self.d, out, now=datetime.fromisoformat("2026-11-16T09:00:00+09:00"))   # 예시 원장(가격 포함)으로 실제 빌드
        self.assertEqual([f for f in files if not f.startswith(("av/", "fonts/"))], ["data/table.js", "index.html"])      # 지인에게는 게임 화면만
        self.assertTrue(all(f.endswith(".webp") for f in files if f.startswith("av/")))                     # 캐릭터 그림
        self.assertTrue(all(f.endswith((".woff2", ".css")) for f in files if f.startswith("fonts/")))       # 화면 글꼴(로컬)
        self.assertEqual([f for f in files if not f.startswith(("av/", "fonts/", "data/")) and f != "index.html"], [])
        data = (out / "data" / "table.js").read_text()
        self.assertIn('"picks"', data)
        self.assertIn("2026-11-13", data)                              # 임시 원장의 종목이 실제로 실렸다
        with self.assertRaises(RuntimeError):                          # 마감 전 시각이면 만들지 않는다
            L.build_site(self.d, Path(tempfile.mkdtemp()) / "early", now=datetime.fromisoformat("2026-11-13T08:00:00+09:00"))
        for f in out.rglob("*.js"):
            self.assertNotRegex(f.read_text(), r'"(base_close|eval_close|close)"\s*:')

    def test_price_free_snapshot(self):
        snap, body = L.snapshot(self.d, date(2026, 11, 10), "price-free", now="2026-11-10T07:00:00+09:00")
        self.assertNotIn('"close"', body)
        self.assertEqual(snap["corporate_actions_upcoming"], [])            # SAMPLE 출처는 공개 이용 출처 아님
        self.assertEqual(snap["markets"]["KR"]["base_session"], "2026-11-09")

    def test_with_prices_snapshot_and_hash_file(self):
        p, sha = L.write_snapshot(self.d, date(2026, 11, 10), "with-prices", now="2026-11-10T07:00:00+09:00")
        body = p.read_text()
        self.assertIn('"base_closes"', body)
        import hashlib
        self.assertEqual(hashlib.sha256(body.encode()).hexdigest(), sha)
        self.assertTrue((p.parent / (p.name + ".sha256")).read_text().startswith(sha))

    def test_snapshot_deterministic(self):
        a = L.snapshot(self.d, date(2026, 11, 10), "price-free", now="2026-11-10T07:00:00+09:00")[1]
        b = L.snapshot(self.d, date(2026, 11, 10), "price-free", now="2026-11-10T07:00:00+09:00")[1]
        self.assertEqual(a, b)

class GetRetry(unittest.TestCase):
    """2026-12-12 토요일 KRX 시간 초과: 시간 초과·연결 오류는 한 번 더 시도, HTTP 오류는 바로 올린다."""
    def test_timeout_then_success(self):
        import io, urllib.error
        from unittest import mock
        seq = [TimeoutError("timed out"), {"ok": 1}]
        calls = []

        def fake(req, timeout=30):
            calls.append(1)
            e = seq[len(calls) - 1]
            if isinstance(e, BaseException):
                raise e
            return io.BytesIO(json.dumps(e).encode())
        p = C.Provider(); p.RETRIES = 1; p.RETRY_WAIT = 0
        with mock.patch("urllib.request.urlopen", side_effect=fake):
            self.assertEqual(p._get("https://example.invalid/x"), {"ok": 1})
        self.assertEqual(len(calls), 2)

    def test_two_timeouts_raise_and_http_error_not_retried(self):
        import urllib.error
        from unittest import mock
        p = C.Provider(); p.RETRIES = 1; p.RETRY_WAIT = 0
        with mock.patch("urllib.request.urlopen", side_effect=[TimeoutError("t"), TimeoutError("t")]) as m:
            with self.assertRaises(TimeoutError):
                p._get("https://example.invalid/x")
            self.assertEqual(m.call_count, 2)
        err = urllib.error.HTTPError("https://example.invalid/x", 403, "Forbidden", {}, None)
        with mock.patch("urllib.request.urlopen", side_effect=[err]) as m:
            with self.assertRaises(urllib.error.HTTPError):
                p._get("https://example.invalid/x")
            self.assertEqual(m.call_count, 1)


    def test_retry_only_where_enabled(self):
        from unittest import mock
        self.assertEqual((C.Provider.RETRIES, C.KRXOpenAPI.RETRIES, C.AlphaVantage.RETRIES), (0, 1, 0))
        p = C.Provider()
        with mock.patch("urllib.request.urlopen", side_effect=[TimeoutError("t")]) as m:
            with self.assertRaises(TimeoutError):
                p._get("https://example.invalid/x")
            self.assertEqual(m.call_count, 1)


class WorkflowSchedules(unittest.TestCase):
    """예약(cron)마다 작업 선택(case)에 같은 줄이 있어야 한다 — 없으면 빈 작업으로 끝난다(2026-12-13 재검수 H1)."""
    def test_every_cron_has_a_task(self):
        y = (Path(__file__).resolve().parent.parent / ".github/workflows/league-daily.yml").read_text()
        crons = re.findall(r"- cron: '([^']+)'", y)
        self.assertTrue(crons)
        for c in crons:
            self.assertRegex(y, re.escape(f"'{c}')") + r"\s+T=\w+", c)


if __name__ == "__main__":
    unittest.main()
