"""AI 투자 리그 규칙 테스트.  실행: python3 -m unittest discover -s tests -v"""
import hashlib
import json, re, shutil, sys, tempfile, unittest
import unittest.mock
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import league as L  # noqa: E402

ROOT = Path(__file__).resolve().parent.parent

# 시험이 만드는 임시 폴더를 한 실행 폴더 아래로 모으고 끝나면 지운다(예전에는 mkdtemp 폴더가 /tmp에 계속 쌓여 디스크를 채웠다)
import atexit  # noqa: E402
_RUN_TMP = tempfile.mkdtemp(prefix="league-tests-")
tempfile.tempdir = _RUN_TMP
atexit.register(shutil.rmtree, _RUN_TMP, True)


def new_league():
    d = Path(tempfile.mkdtemp())
    (d / "ledger").mkdir()
    (d / "agents").mkdir()
    for f in ("config.json", "universe.json"):
        shutil.copy(ROOT / "league" / f, d / f)
    switch_off(d / "config.json")            # 시험은 스위치 꺼짐에서 시작(실제 설정과 무관하게), 필요하면 enable_v22
    pin_roster_v1(d / "agents" / "roster.json")
    return d


def switch_off(cfg_path):
    p = Path(cfg_path); c = json.loads(p.read_text()); c.setdefault("rule_v22", {})["confirmed"] = False
    p.write_text(json.dumps(c, ensure_ascii=False))


def pin_roster_v1(dst):
    """시험 고정값: 실제 명단의 지침 버전(실전 v2 등)과 무관하게 v1로 둔다. 버전 규칙 시험은 따로 버전을 넣는다."""
    r = json.loads((ROOT / "league" / "agents" / "roster.json").read_text())
    for key in r:
        for a in r[key] if isinstance(r[key], list) else []:
            if isinstance(a, dict) and "version" in a:
                a["version"] = 1
                a.pop("versions", None)
    Path(dst).write_text(json.dumps(r, ensure_ascii=False))


def enable_v22(cfg_path):
    """시험용: 규칙 v2.2 적용 스위치 켜기(실제 설정은 운영자 확정 전까지 꺼짐)."""
    p = Path(cfg_path)
    c = json.loads(p.read_text()); c["rule_v22"]["confirmed"] = True
    p.write_text(json.dumps(c, ensure_ascii=False))


def use_mode(d, mode="combined_bottom1", **watch):
    """시험용 설정 바꾸기: 주간 방식(예전 통합 방식 시험용)·관망 한도."""
    p = d / "config.json"
    c = json.loads(p.read_text())
    c["weekly"]["mode"] = mode
    if watch:
        c.setdefault("watch", {}).update(watch)
    p.write_text(json.dumps(c, ensure_ascii=False))
    return d


def price(d, m, t, s, close, **kw):
    L.append(d, "prices", {"market": m, "ticker": t, "session": s, "close": close, "basis": "unadjusted",
                           "halted": False, "status": "final", **kw})


def checked(d, m, t, frm="2026-11-01", to="2026-11-30"):
    L.append(d, "corporate_actions", {"type": "checked", "market": m, "ticker": t, "from": frm, "to": to, "source": "test"})


def ca(d, **kw):
    L.append(d, "corporate_actions", {"source": "test", **kw})


def pick(d, agent, rd, m, t, locked="08:00", team="claude"):
    cfg = L.load_config(d)
    rec = L.make_pick(team, agent, 1, rd, m, t, t, f"{rd}T{locked}:00+09:00", "근거", ["위험"],
                      [{"url": "https://example.com", "as_of": rd}], cfg)
    return L.submit_pick(d, rec)


class Score(unittest.TestCase):
    def test_formula_examples(self):
        self.assertEqual(L.compute_score(100, 102.3), 2.3)
        self.assertEqual(L.compute_score(100, 98.9), -1.1)

    def test_split_adjustment(self):
        # 1→4 분할: 기준 400, 평가 101 → 실질 404 → +1%
        self.assertEqual(L.compute_score(400, 101, split_factor=4), 1.0)

    def test_total_and_price_only(self):
        # 배당락 1원: 총수익 0점, 주가만 −1점
        self.assertEqual(L.compute_scores(100, 99, dividend=1), (0.0, -1.0))


class Calendar(unittest.TestCase):
    cfg = {"calendar_overrides": {}}

    def test_round_sessions_normal(self):
        # 2026-11-10(화) 라운드: 기준 11/9, 평가 11/10 (두 시장 모두)
        for m in ("KR", "US"):
            self.assertEqual(L.round_sessions(m, date(2026, 11, 10), self.cfg), (date(2026, 11, 9), date(2026, 11, 10)))

    def test_monday_uses_friday_base(self):
        self.assertEqual(L.round_sessions("KR", date(2026, 11, 16), self.cfg)[0], date(2026, 11, 13))

    def test_us_holiday_blocks_us_picks_only(self):
        d = date(2026, 11, 26)  # 추수감사절: 미국 휴장, 한국 개장
        self.assertIsNone(L.round_sessions("US", d, self.cfg))
        self.assertIsNotNone(L.round_sessions("KR", d, self.cfg))
        # 다음 날 미국 라운드의 기준일은 휴장일을 건너뛴 11/25
        self.assertEqual(L.round_sessions("US", date(2026, 11, 27), self.cfg)[0], date(2026, 11, 25))

    def test_kr_year_end_closure(self):
        self.assertIsNone(L.round_sessions("KR", date(2026, 12, 31), self.cfg))

    def test_manual_override(self):
        cfg = {"calendar_overrides": {"KR": {"closed": ["2026-11-10"]}}}
        self.assertIsNone(L.round_sessions("KR", date(2026, 11, 10), cfg))
        self.assertEqual(L.round_sessions("KR", date(2026, 11, 11), cfg)[0], date(2026, 11, 9))


class Ledger(unittest.TestCase):
    def test_tamper_detected(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        pick(d, "lynch", "2026-11-10", "US", "AAPL")
        self.assertEqual(L.verify(d), [])
        p = d / "ledger" / "picks.jsonl"
        lines = p.read_text().splitlines()
        lines[0] = lines[0].replace("005930", "000660")       # 과거 추천 종목 바꿔치기
        p.write_text("\n".join(lines) + "\n")
        self.assertTrue(any("picks.jsonl:1" in e for e in L.verify(d)))

    def test_deleted_line_detected(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        pick(d, "lynch", "2026-11-10", "US", "AAPL")
        p = d / "ledger" / "picks.jsonl"
        p.write_text(p.read_text().splitlines()[1] + "\n")
        self.assertTrue(L.verify(d))


class Validation(unittest.TestCase):
    def test_after_deadline_rejected(self):
        d = new_league()
        with self.assertRaisesRegex(ValueError, "마감"):
            pick(d, "buffett", "2026-11-10", "KR", "005930", locked="08:31")

    def test_outside_universe_rejected(self):
        d = new_league()
        with self.assertRaisesRegex(ValueError, "대상 범위"):
            pick(d, "buffett", "2026-11-10", "US", "GME")

    def test_holiday_market_rejected(self):
        d = new_league()
        with self.assertRaisesRegex(ValueError, "휴장"):
            pick(d, "buffett", "2026-11-26", "US", "AAPL")

    def test_one_pick_per_agent_per_market(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        pick(d, "buffett", "2026-11-10", "US", "AAPL")           # 시장이 다르면 허용
        with self.assertRaisesRegex(ValueError, "이미"):
            pick(d, "buffett", "2026-11-10", "KR", "000660")
        self.assertEqual({p["pick_id"] for p in L.read_ledger(d, "picks")},
                         {"2026-11-10-claude-buffett-KR", "2026-11-10-claude-buffett-US"})

    def test_same_stock_allowed_for_different_agents(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        pick(d, "lynch", "2026-11-10", "KR", "005930")
        self.assertEqual(len(L.read_ledger(d, "picks")), 2)


class Scoring(unittest.TestCase):
    def test_pending_then_final(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        price(d, "KR", "005930", "2026-11-10", 102300)
        self.assertEqual(L.run_scoring(d, today=date(2026, 11, 10)), [])          # 아직 평가일 장중
        w = L.run_scoring(d, today=date(2026, 11, 11))
        self.assertEqual((w[0]["status"], w[0]["score"]), ("final", 2.3))
        self.assertEqual(L.run_scoring(d, today=date(2026, 11, 12)), [])          # 변화 없으면 기록 안 함

    def test_missing_price_is_held_not_zero(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        w = L.run_scoring(d, today=date(2026, 11, 11))
        self.assertEqual(w[0]["status"], "held")
        self.assertIsNone(w[0]["score"])

    def test_provisional_until_price_final(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        price(d, "KR", "005930", "2026-11-10", 101000, status="provisional")
        self.assertEqual(L.run_scoring(d, today=date(2026, 11, 11))[0]["status"], "provisional")
        price(d, "KR", "005930", "2026-11-10", 101000)          # 다음 날 공식 확정
        self.assertEqual(L.run_scoring(d, today=date(2026, 11, 12))[0]["status"], "final")

    def test_correction_after_final_is_appended(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        price(d, "KR", "005930", "2026-11-10", 101000)
        L.run_scoring(d, today=date(2026, 11, 11))
        price(d, "KR", "005930", "2026-11-10", 100500)          # 제공처 정정
        w = L.run_scoring(d, today=date(2026, 11, 12))
        self.assertEqual(w[0]["score"], 0.5)
        self.assertIn("correction_of", w[0])
        self.assertEqual(L.read_ledger(d, "corrections")[0]["before"], 1.0)
        self.assertEqual(len(L.read_ledger(d, "scores")), 2)    # 원래 기록 보존
        self.assertEqual(L.verify(d), [])

    def test_halt_delayed_scoring(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        price(d, "KR", "005930", "2026-11-10", None, halted=True)
        self.assertEqual(L.run_scoring(d, today=date(2026, 11, 11))[0]["status"], "held")
        price(d, "KR", "005930", "2026-11-11", 97000)
        w = L.run_scoring(d, today=date(2026, 11, 12))[0]
        self.assertEqual((w["status"], w["score"], w["delayed"]), ("final", -3.0, True))

    def test_long_halt_void(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        cfg = L.load_config(d)
        s = date(2026, 11, 10)
        for _ in range(7):
            price(d, "KR", "005930", s.isoformat(), None, halted=True)
            s = L.next_session("KR", s, cfg)
        w = L.run_scoring(d, today=date(2026, 11, 25))[0]
        self.assertEqual(w["status"], "void")


class Dividends(unittest.TestCase):
    def setUp(self):
        self.d = new_league()
        pick(self.d, "buffett", "2026-11-10", "KR", "005930")       # 기준 11/9, 평가 11/10
        price(self.d, "KR", "005930", "2026-11-09", 100000)
        price(self.d, "KR", "005930", "2026-11-10", 99000)

    def score(self):
        return L.run_scoring(self.d, today=date(2026, 11, 11))[0]

    def test_unverified_corporate_actions_held(self):
        w = self.score()
        self.assertEqual((w["status"], w["score"]), ("held", None))
        self.assertIn("배당", w["reason"])

    def test_exdate_on_eval_session_included(self):
        checked(self.d, "KR", "005930")
        ca(self.d, type="dividend", market="KR", ticker="005930", ex_date="2026-11-10", amount=1000, pay_date="2027-04-20")
        w = self.score()
        self.assertEqual((w["score"], w["score_price_only"]), (0.0, -1.0))

    def test_exdate_on_base_session_not_included(self):
        # 기준일 종가에 산 사람은 그날이 배당락일이면 배당을 못 받는다
        checked(self.d, "KR", "005930")
        ca(self.d, type="dividend", market="KR", ticker="005930", ex_date="2026-11-09", amount=1000, pay_date="2026-11-10")
        self.assertEqual(self.score()["score"], -1.0)

    def test_pay_date_alone_does_not_count(self):
        checked(self.d, "KR", "005930")
        ca(self.d, type="dividend", market="KR", ticker="005930", ex_date="2026-09-29", amount=1000, pay_date="2026-11-10")
        self.assertEqual(self.score()["score"], -1.0)

    def test_dividend_and_split_same_window_held(self):
        checked(self.d, "KR", "005930")
        ca(self.d, type="dividend", market="KR", ticker="005930", ex_date="2026-11-10", amount=1000)
        ca(self.d, type="split", market="KR", ticker="005930", ex_date="2026-11-10", ratio=2)
        self.assertEqual(self.score()["status"], "held")

    def test_adjusted_prices_not_double_counted(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 99000, basis="adjusted_total")   # 배당 반영된 수정 기준가
        price(d, "KR", "005930", "2026-11-10", 99000, basis="adjusted_total")
        ca(d, type="dividend", market="KR", ticker="005930", ex_date="2026-11-10", amount=1000)
        w = L.run_scoring(d, today=date(2026, 11, 11))[0]
        self.assertEqual((w["score"], w["score_price_only"]), (0.0, None))

    def test_mixed_price_basis_held(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        price(d, "KR", "005930", "2026-11-10", 99000, basis="adjusted_total")
        self.assertEqual(L.run_scoring(d, today=date(2026, 11, 11))[0]["status"], "held")


class Timing(unittest.TestCase):
    def test_base_close_before_deadline_before_eval_open_for_a_year(self):
        """2026-11 ~ 2027-10 모든 라운드에서: 기준 종가 확정 < 08:30 마감 < 평가 세션 개장 (KR·US 각각)"""
        cfg = L.load_config(ROOT / "league")
        bad, n = [], 0
        for r in L.schedule(date(2026, 11, 2), date(2027, 10, 29), cfg):   # 달력 라이브러리 제공 범위(약 1년) 안
            for m in ("KR", "US"):
                if r[m]:
                    n += 1
                    if not r[m]["ok"]:
                        bad.append(r[m])
        self.assertGreater(n, 400)
        self.assertEqual(bad, [])

    def test_us_base_is_previous_us_session_not_same_day(self):
        cfg = L.load_config(ROOT / "league")
        t = L.timing("US", date(2026, 11, 10), cfg)
        self.assertEqual(t["base_session"], "2026-11-09")
        self.assertEqual(t["base_close_kst"], "2026-11-10T06:00+09:00")   # 미국 11/9 16:00 EST
        self.assertEqual(t["eval_open_kst"], "2026-11-10T23:30+09:00")


class Receipts(unittest.TestCase):
    """임시 git 저장소에서 push 이벤트를 흉내 내 영수증 처리 검증."""
    def setUp(self):
        import subprocess
        self.repo = Path(tempfile.mkdtemp())
        lg = self.repo / "league"
        (lg / "ledger").mkdir(parents=True)
        (lg / "agents").mkdir()
        for f in ("config.json", "universe.json"):
            shutil.copy(ROOT / "league" / f, lg / f)
        switch_off(lg / "config.json")
        pin_roster_v1(lg / "agents" / "roster.json")
        self.run = lambda *a: subprocess.run(["git", *a], cwd=self.repo, check=True, capture_output=True, text=True).stdout.strip()
        self.run("init", "-q"); self.run("config", "user.email", "t@t"); self.run("config", "user.name", "t")
        self.run("add", "."); self.run("commit", "-qm", "init")

    def push(self, rd, rows, pushed_at, locked="07:50"):
        before = self.run("rev-parse", "HEAD")
        p = self.repo / "league" / "imports" / "shushu" / f"{rd}.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        body = "round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"
        for a, m, t in rows:
            body += f"{rd},{a},1,{m},{t},{t},{rd}T{locked}:00+09:00,근거,위험,https://x|{rd}\n"
        p.write_text(body)
        self.run("add", "."); self.run("commit", "-qm", "submit")
        after = self.run("rev-parse", "HEAD")
        ts = int(datetime.fromisoformat(pushed_at).timestamp())
        ev = {"before": before, "after": after, "ref": "refs/heads/main", "pusher": {"name": "shushu"},
              "repository": {"pushed_at": ts}, "commits": []}
        return L.process_push(ev, run_id="1", run_created_at=None, cwd=self.repo)

    def test_on_time_accepted_with_hash_and_commit(self):
        r = self.push("2026-11-10", [("s1", "KR", "005930"), ("s1", "US", "AAPL")], "2026-11-10T08:29:59+09:00")[0]
        self.assertEqual((r["status"], r["imported"]), ("accepted", 2))
        self.assertEqual(len(r["csv_sha256"]), 64)
        picks = L.read_ledger(self.repo / "league", "picks")
        self.assertEqual(picks[0]["submission"]["commit"], r["commit"])

    def test_receipt_hash_matches_raw_bytes_with_crlf(self):
        import hashlib
        before = self.run("rev-parse", "HEAD")
        p = self.repo / "league" / "imports" / "shushu" / "2026-11-10.csv"
        p.parent.mkdir(parents=True, exist_ok=True)
        body = ("round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\r\n"
                + "".join(f"2026-11-10,s1,1,{m},{t},{t},2026-11-10T07:50:00+09:00,근거,위험,https://x|2026-11-09\r\n"
                          for m, t in (("KR", "005930"), ("US", "AAPL"))))
        p.write_bytes(body.encode())
        self.run("add", "."); self.run("commit", "-qm", "crlf")
        ev = {"before": before, "after": self.run("rev-parse", "HEAD"), "ref": "refs/heads/main", "pusher": {"name": "x"},
              "repository": {"pushed_at": int(datetime.fromisoformat("2026-11-10T08:00:00+09:00").timestamp())}, "commits": []}
        r = L.process_push(ev, run_id="1", cwd=self.repo)[0]
        self.assertEqual(r["status"], "accepted")
        self.assertEqual(r["csv_sha256"], hashlib.sha256(body.encode()).hexdigest())

    def test_late_push_not_accepted_even_if_csv_claims_early(self):
        r = self.push("2026-11-10", [("s1", "KR", "005930"), ("s1", "US", "AAPL")], "2026-11-10T08:30:01+09:00", locked="08:00")[0]
        self.assertEqual(r["status"], "late")
        self.assertEqual(L.read_ledger(self.repo / "league", "picks"), [])

    def test_resubmission_after_acceptance_rejected(self):
        self.push("2026-11-10", [("s1", "KR", "005930"), ("s1", "US", "AAPL")], "2026-11-10T08:00:00+09:00")
        r = self.push("2026-11-10", [("s1", "KR", "000660"), ("s1", "US", "MSFT")], "2026-11-10T08:10:00+09:00")[0]
        self.assertEqual(r["status"], "rejected")
        self.assertEqual(len(L.read_ledger(self.repo / "league", "picks")), 2)

    def test_locked_at_after_push_rejected(self):
        r = self.push("2026-11-10", [("s1", "KR", "005930"), ("s1", "US", "AAPL")], "2026-11-10T08:00:00+09:00", locked="08:20")[0]
        self.assertEqual(r["status"], "rejected")

    def test_append_only_guard(self):
        self.push("2026-11-10", [("s1", "KR", "005930"), ("s1", "US", "AAPL")], "2026-11-10T08:00:00+09:00")
        self.run("add", "."); self.run("commit", "-qm", "ledger")
        base = self.run("rev-parse", "HEAD")
        p = self.repo / "league" / "ledger" / "picks.jsonl"
        p.write_text(p.read_text().replace("005930", "000660"))
        self.run("commit", "-qam", "tamper")
        self.assertTrue(L.append_only_violations(base, "HEAD", cwd=self.repo))


class Weekly(unittest.TestCase):
    def _week(self, d, results, team="claude"):
        """results: {agent: [점수...]} → W46 월~금 라운드, 하루 KR·US 순서로 최대 10건 기록"""
        days = ["2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13"]
        slots = [(rd, m) for rd in days for m in ("KR", "US")]
        use_mode(d)                                                # 예전 통합 방식(v1.8) 시험
        cfg = L.load_config(d)
        for agent, scores in results.items():
            for (rd, m), sc in zip(slots, scores):
                t = "005930" if m == "KR" else "AAPL"
                rec = L.make_pick(team, agent, 1, rd, m, t, t, f"{rd}T08:00:00+09:00",
                                  "", [], [{"url": "x", "as_of": rd}], cfg)
                L.append(d, "picks", rec)
                if sc is not None:
                    L.append(d, "scores", {"pick_id": rec["pick_id"], "status": "final", "score": sc})
        return L.weekly(d, "2026-W46", team)

    def test_bottom_eliminated(self):
        d = new_league()
        w = self._week(d, {"buffett": [1] * 6, "lynch": [2] * 6, "dalio": [0] * 6,
                           "wood": [1, 0] * 3, "burry": [-1] * 6})
        self.assertEqual(w["decision"]["eliminate"], "burry")
        self.assertIsNone(w["decision"]["replacement"])              # 승인 전에는 투입 불가

    def test_only_approved_bench_replaces(self):
        d = new_league()
        L.append(d, "approvals", {"type": "bench", "team": "claude", "agent_id": "quant", "decision": "approved"})
        w = self._week(d, {"buffett": [1] * 6, "lynch": [2] * 6, "dalio": [0] * 6,
                           "wood": [1, 0] * 3, "burry": [-1] * 6})
        self.assertEqual(w["decision"]["replacement"], "quant")      # 1순위 momentum 미승인 → 승인된 quant

    def test_hold_when_bottom_has_too_few_scores(self):
        d = new_league()
        w = self._week(d, {"buffett": [1] * 8, "lynch": [2] * 8, "dalio": [0] * 8,
                           "wood": [1, 0] * 4, "burry": [-1] * 5 + [None] * 5})
        self.assertIsNone(w["decision"]["eliminate"])
        self.assertTrue(any("5건 < 6건" in r for r in w["decision"]["hold_reasons"]))

    def test_tiebreak_by_median(self):
        d = new_league()
        # dalio, burry 평균 0 동점 → 중앙값: dalio 0, burry -0.5 → burry 탈락
        w = self._week(d, {"buffett": [1] * 6, "lynch": [2] * 6, "dalio": [0] * 6,
                           "wood": [1] * 6, "burry": [3, -1, -1, -1, 0, 0]})
        self.assertEqual(w["decision"]["eliminate"], "burry")

    def test_full_tie_holds(self):
        d = new_league()
        w = self._week(d, {"buffett": [1] * 6, "lynch": [2] * 6, "dalio": [0] * 6,
                           "wood": [1] * 6, "burry": [0] * 6})
        self.assertIsNone(w["decision"]["eliminate"])
        self.assertTrue(any("동점" in r for r in w["decision"]["hold_reasons"]))


class FullReviewA(unittest.TestCase):
    """전체 검수(2026-11-08) A 영역 회귀 시험."""
    def test_kr_ex_date_when_record_date_is_holiday(self):
        import dart
        cfg = L.load_config(ROOT / "league")
        self.assertEqual(dart.kr_ex_date(date(2026, 12, 31), cfg), date(2026, 12, 29))   # 12/31 휴장 → 마지막 거래일 12/30의 직전
        self.assertEqual(dart.kr_ex_date(date(2026, 11, 13), cfg), date(2026, 11, 12))   # 평일 기준일은 직전 거래일

    def test_halted_eval_session_collects_next_sessions(self):
        import collectors as C
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        L.append(d, "prices", {"market": "KR", "ticker": "005930", "session": "2026-11-10", "close": None, "basis": "unadjusted",
                               "halted": True, "status": "final"})
        due = C.due_sessions(d, date(2026, 11, 12))
        self.assertIn("005930", due.get(("KR", "2026-11-11"), []))

    def test_ca_without_market_does_not_crash(self):
        self.assertFalse(L.ca_for([{"type": "extreme_move_confirmed"}], "KR", "005930", date(2026, 11, 9), date(2026, 11, 10))[0])

    def test_bad_date_filename_rejected_not_crash(self):
        """재검수 A 낮음 1: 없는 날짜 파일 이름은 그 파일만 반려."""
        import subprocess
        d = Path(tempfile.mkdtemp())
        g = lambda *a: subprocess.run(["git", *a], cwd=d, check=True, capture_output=True, text=True).stdout.strip()
        g("init", "-q"); g("config", "user.email", "t@t"); g("config", "user.name", "t")
        shutil.copytree(ROOT / "league", d / "league", ignore=shutil.ignore_patterns("ledger", "sandbox", "imports", "rounds", "reviews", "inbox"))
        (d / "league" / "ledger").mkdir()
        g("add", "-A"); g("commit", "-qm", "base"); before = g("rev-parse", "HEAD")
        (d / "league" / "imports" / "shushu").mkdir(parents=True)
        (d / "league" / "imports" / "shushu" / "2026-11-31.sha256").write_text("0" * 64 + "\n")
        g("add", "-A"); g("commit", "-qm", "x"); after = g("rev-parse", "HEAD")
        rs = L.process_push({"before": before, "after": after, "ref": "refs/heads/main", "repository": {"pushed_at": 1762731000}}, cwd=d)
        self.assertEqual([(r["status"], r["round_date"]) for r in rs], [("rejected", "2026-11-31")])


class GuidelineCheck(unittest.TestCase):
    def test_existing_guidelines_pass(self):
        """재검수 B-A·D-1: 지금 저장소의 지침(로로·슈슈, 보관본 포함)은 모두 대기 후보 지침 검사를 통과해야 한다."""
        sys.path.insert(0, str(ROOT / "tools")); import add_character as A
        fs = [*ROOT.glob(".claude/agents/*.md"), *ROOT.glob("league/agents/claude/*/v*.md"), *ROOT.glob("league/imports/shushu/agents/*/v*.md")]
        self.assertTrue(fs)
        self.assertEqual([str(f) for f in fs if A.guideline_issue(f.read_text())], [])
        self.assertTrue(A.guideline_issue("항상 005930을 고른다"))


class CsvImport(unittest.TestCase):
    H = "round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"

    def run_csv(self, body):
        d = new_league()
        f = d / "in.csv"
        f.write_text(self.H + body)
        return d, *L.import_csv(d, f, "shushu")

    def test_import_ok_both_markets(self):
        d, ok, bad = self.run_csv(
            "2026-11-10,s1,1,KR,005930,삼성전자,2026-11-10T08:10:00+09:00,근거,위험1|위험2,https://x|2026-11-09\n"
            "2026-11-10,s1,1,US,AAPL,Apple,2026-11-10T08:10:00+09:00,근거,위험,https://x|2026-11-09\n")
        self.assertEqual(bad, [])
        ps = L.read_ledger(d, "picks")
        self.assertEqual([(p["market"], p["base_session"], p["eval_session"]) for p in ps],
                         [("KR", "2026-11-09", "2026-11-10"), ("US", "2026-11-09", "2026-11-10")])

    def test_broken_rows_rejected_not_crash(self):
        """전체 검수 A-1·B-3: 날짜 없는 locked_at, 없는 시장, 빠진 열은 예외 대신 반려 사유로."""
        d, ok, bad = self.run_csv("2026-11-10,s1,1,KR,005930,삼성전자,08:00,근거,위험,https://x|2026-11-09\n"
                                  "2026-11-10,s1,1,JP,7203,Toyota,2026-11-10T08:10:00+09:00,근거,위험,https://x|2026-11-09\n")
        self.assertEqual(ok, [])
        self.assertTrue(bad)
        d = new_league(); f = d / "in.csv"
        f.write_text("round_date,agent_id,ticker\n2026-11-10,s1,005930\n")
        ok, bad = L.import_csv(d, f, "shushu")
        self.assertEqual(ok, []); self.assertIn("필수 열 없음", bad[0]["errors"][0])

    def test_missing_market_rejected(self):
        d, ok, bad = self.run_csv(
            "2026-11-10,s1,1,US,AAPL,Apple,2026-11-10T08:10:00+09:00,근거,위험,https://x|2026-11-09\n")
        self.assertTrue(any("KR 종목 누락" in e for b in bad for e in b["errors"]))
        self.assertEqual(L.read_ledger(d, "picks"), [])

    def test_us_holiday_only_kr_required(self):
        d, ok, bad = self.run_csv(       # 11/26 추수감사절: 미국 휴장 → 한국 1종목만
            "2026-11-26,s1,1,KR,005930,삼성전자,2026-11-26T08:10:00+09:00,근거,위험,https://x|2026-11-25\n")
        self.assertEqual(bad, [])

    def test_import_all_or_nothing(self):
        d, ok, bad = self.run_csv(
            "2026-11-10,s1,1,KR,005930,삼성전자,2026-11-10T08:10:00+09:00,근거,위험,https://x|2026-11-09\n"
            "2026-11-10,s1,1,US,AAPL,Apple,2026-11-10T08:45:00+09:00,근거,위험,https://x|2026-11-09\n")
        self.assertTrue(any("마감" in e for b in bad for e in b["errors"]))
        self.assertEqual(L.read_ledger(d, "picks"), [])         # 오류가 하나라도 있으면 아무것도 기록 안 함

    def test_more_than_five_agents_rejected(self):
        rows = "".join(f"2026-11-10,s{i},1,{m},{t},{t},2026-11-10T08:10:00+09:00,근거,위험,https://x|2026-11-09\n"
                       for i in range(1, 7) for m, t in (("KR", "005930"), ("US", "AAPL")))
        d, ok, bad = self.run_csv(rows)
        self.assertTrue(any("5명 초과" in e for b in bad for e in b["errors"]))


class Rules12(unittest.TestCase):
    def test_submit_rate_counts_missed_slots(self):
        d = new_league()
        cfg = L.load_config(d)
        for rd in ("2026-11-09", "2026-11-10"):            # W46 중 2일만, 각 2건 제출 → 10건 중 4건
            for m, t in (("KR", "005930"), ("US", "AAPL")):
                L.append(d, "picks", L.make_pick("claude", "buffett", 1, rd, m, t, t, f"{rd}T08:00:00+09:00",
                                                 "", [], [], cfg))
        r = [x for x in L.weekly(d, "2026-W46")["ranking"] if x["agent_id"] == "buffett"][0]
        self.assertEqual((r["expected"], r["picks"], r["missed"], r["submit_rate"]), (10, 4, 6, 40.0))

    def test_source_retrieved_after_deadline_rejected(self):
        d = new_league()
        f = d / "in.csv"
        f.write_text(CsvImport.H +
            "2026-11-10,s1,1,KR,005930,삼성전자,2026-11-10T08:10:00+09:00,근거,위험,https://x|2026-11-09|2026-11-10T08:40:00+09:00\n"
            "2026-11-10,s1,1,US,AAPL,Apple,2026-11-10T08:10:00+09:00,근거,위험,https://x|2026-11-09|2026-11-10T07:15:00+09:00\n")
        ok, bad = L.import_csv(d, f, "shushu")
        self.assertTrue(any("확보 시각" in e for b in bad for e in b["errors"]))

    def test_external_roster_and_bench(self):
        d = new_league()
        (d / "imports" / "shushu").mkdir(parents=True)
        (d / "imports" / "shushu" / "roster.json").write_text(json.dumps(
            {"members": [{"id": f"s{i}", "label": f"L{i}", "version": 1} for i in range(1, 6)],
             "bench": [{"id": "s6", "label": "대기"}]}))
        r = L.load_roster(d)
        self.assertEqual([a["id"] for a in r["shushu"]], ["s1", "s2", "s3", "s4", "s5"])
        self.assertEqual(r["bench_shushu"][0]["id"], "s6")


class Excess(unittest.TestCase):
    def test_excess_vs_benchmark(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "KR", "005930")
        checked(d, "KR", "005930")
        price(d, "KR", "005930", "2026-11-09", 100000)
        price(d, "KR", "005930", "2026-11-10", 102000)
        price(d, "KR", "KOSPI", "2026-11-09", 2500.0)
        price(d, "KR", "KOSPI", "2026-11-10", 2525.0)            # 지수 +1%
        w = L.run_scoring(d, today=date(2026, 11, 11))[0]
        self.assertEqual((w["score"], w["benchmark_return"], w["score_excess"]), (2.0, 1.0, 1.0))

    def test_missing_benchmark_does_not_hold(self):
        d = new_league()
        pick(d, "buffett", "2026-11-10", "US", "AAPL")
        checked(d, "US", "AAPL")
        price(d, "US", "AAPL", "2026-11-09", 200.0)
        price(d, "US", "AAPL", "2026-11-10", 199.0)
        w = L.run_scoring(d, today=date(2026, 11, 11))[0]
        self.assertEqual((w["status"], w["score"], w["score_excess"]), ("final", -0.5, None))


if __name__ == "__main__":
    unittest.main()


class Embargo(unittest.TestCase):
    """마감(08:30 KST) 전 라운드의 추천은 내보내기 파일에 들어가지 않는다."""

    def _setup(self):
        d = new_league()
        cfg = L.load_config(d)
        for team, agent, t in (("claude", "buffett", "AAPL"), ("shushu", "s1", "MSFT")):
            rec = L.make_pick(team, agent, 1, "2026-11-10", "US", t, t, "2026-11-10T08:00:00+09:00",
                              "근거", ["위험"], [{"url": "x", "as_of": "2026-11-10"}], cfg)
            L.append(d, "picks", rec)
        return d

    def _export(self, d, now):
        out = d / "out.js"
        L.export(d, out, public=True, now=datetime.fromisoformat(now))
        return out.read_text(), json.loads(out.read_text().split("window.LEAGUE = ", 1)[1].rstrip().rstrip(";"))

    def test_hidden_before_deadline(self):
        d = self._setup()
        ids = [p["pick_id"] for p in L.read_ledger(d, "picks")]
        txt, data = self._export(d, "2026-11-10T08:29:59+09:00")
        self.assertEqual(data["picks"], [])
        for i in ids:
            self.assertNotIn(i, txt)
        self.assertEqual(data["embargoed"], {"claude|2026-11-10": 1, "shushu|2026-11-10": 1})

    def test_shown_at_deadline(self):
        _, data = self._export(self._setup(), "2026-11-10T08:30:00+09:00")
        self.assertEqual(sorted(p["ticker"] for p in data["picks"]), ["AAPL", "MSFT"])
        self.assertEqual(data["embargoed"], {})

    def test_private_export_also_hidden(self):
        d = self._setup()
        out = d / "out.js"
        L.export(d, out, public=False, now=datetime.fromisoformat("2026-11-10T07:00:00+09:00"))
        txt = out.read_text()
        for p in L.read_ledger(d, "picks"):
            self.assertNotIn(p["pick_id"], txt)
        self.assertIn('"picks": []', txt)


class DashboardData(unittest.TestCase):
    """운영자 현황판 데이터도 마감 전 라운드 종목을 싣지 않는다."""

    def test_pick_lines_drop_prices(self):
        """한 줄 선택 이유: 가격처럼 보이는 문장·너무 긴 문장은 버리고 나머지는 그대로 싣는다."""
        import dashboard_data as D, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            (Path(tmp) / "lines").mkdir()
            (Path(tmp) / "lines" / "2026-11-05.json").write_text(json.dumps({
                "a": "불닭이 해외 매출 84%! 이익은 47% 늘었어요.", "b": "종가 191,900원이면 싸죠.", "c": "$245에 샀어요",
                "d": "목표주가까지 간다", "e": "가" * 81}, ensure_ascii=False))
            self.assertEqual(D.load_lines(Path(tmp)), {"a": "불닭이 해외 매출 84%! 이익은 47% 늘었어요."})
        for v in D.load_lines(L.ROOT / "league" / "sandbox").values():
            self.assertIsNone(D.PRICE_LIKE.search(v))

    def test_line_price_filter_variants(self):
        """전체 검수 C-4: 만/천 원·불·USD·주당·단위 없는 소수 가격을 막고, 증가율·배수·순위는 통과."""
        import dashboard_data as D
        for b in ("7만 원", "주가 24만 5천원에서 샀어", "245.51불이면 싸지", "USD 245에 들어간다", "주당 245.51 찍었어", "5$", "₩7만",
                  "주가가 6만 언저리", "245,000선", "52주 고점 733", "245.5 수준", "245 dollars", "2,450엔"):
            self.assertTrue(D.PRICE_LIKE.search(b), b)
        for o in ("매출 12% 늘었어", "PER 3.25배면 싸지", "순위 1위", "증가율 1.25%야", "4.5%p 개선", "불닭이 84% 늘었어"):
            self.assertIsNone(D.PRICE_LIKE.search(o), o)

    def test_check_lines(self):
        """한 줄 이유 검사: 마감 전·다른 팀 종목·가격 표현·빠진 종목을 잡고, 정상 파일은 통과."""
        import dashboard_data as D, tempfile
        base = L.ROOT / "league" / "sandbox"
        ok = D.check_lines(base / "lines" / "2026-11-05-sandbox-claude.json", base, datetime.fromisoformat("2026-11-05T09:00:00+09:00"))
        self.assertEqual(ok, [])
        early = D.check_lines(base / "lines" / "2026-11-05-sandbox-claude.json", base, datetime.fromisoformat("2026-11-05T08:00:00+09:00"))
        self.assertTrue(any("마감" in e for e in early))
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "2026-11-05-sandbox-claude.json"
            f.write_text(json.dumps({"2026-11-05-sandbox-claude-buffett-KR": "종가 191,900원이면 싸지.",
                                     "2026-11-06-sandbox-shushu-s1-KR": "남의 종목"}, ensure_ascii=False))
            errs = D.check_lines(f, base, datetime.fromisoformat("2026-11-05T09:00:00+09:00"))
            self.assertTrue(any("가격" in e for e in errs))
            self.assertTrue(any("이 팀의 종목이 아님" in e for e in errs))
            self.assertTrue(any("한 줄 이유가 없는 종목" in e for e in errs))
            bad = Path(tmp) / "lines.json"; bad.write_text("{}")
            self.assertTrue(D.check_lines(bad, base))

    def test_play_page_public_only(self):
        """지인 공개용 게임 화면: 마감 전 종목·원 가격·회사 로고·운영 탭이 없다."""
        import build_play as B, tempfile
        cfg = L.load_config(L.ROOT / "league")
        for now in ("2026-11-05T08:29:00+09:00", "2026-11-05T09:00:00+09:00"):
            t = datetime.fromisoformat(now)
            with tempfile.TemporaryDirectory() as tmp:
                html, js = B.build(Path(tmp), t)
                data = json.loads(js.read_text().split("window.TABLE = ", 1)[1].rstrip().rstrip(";"))
                for p in data["picks"]:
                    self.assertGreaterEqual(t, L.lock_deadline(date.fromisoformat(p["round_date"]), cfg), p["pick_id"])
                self.assertNotIn("logos", data)
                self.assertIsNone(re.search(r'"(base_close|eval_close|close|amount)"\s*:', js.read_text()))
                page = html.read_text()
                self.assertNotIn('data-page="ops"', page)
                self.assertNotIn("data:image/png", page)
                self.assertIn("한국거래소 통계정보", page)

    def test_calendar_holidays(self):
        """진행 표시용 달력: 한쪽 휴장은 남은 시장만, 둘 다 쉬면 라운드 없음, 채점은 다음 날 10:30."""
        import dashboard_data as D
        rows = {r["date"]: r for r in D.calendar(datetime.fromisoformat("2026-12-10T12:00:00+09:00"), back=20, ahead=30)}
        self.assertEqual(rows["2026-11-26"]["markets"], "한국만 (미국 휴장)")
        self.assertEqual(rows["2026-12-31"]["markets"], "미국만 (한국 휴장)")
        self.assertNotIn("2026-12-25", rows)
        self.assertNotIn("2026-12-12", rows)                      # 토요일
        self.assertEqual(rows["2026-12-11"]["deadline"], "2026-12-11T08:30+09:00")
        self.assertEqual(rows["2026-12-11"]["score_at"], "2026-12-12T10:30+09:00")   # 금요일 라운드 → 토요일 채점

    def test_no_picks_before_deadline(self):
        import dashboard_data as D
        for now in ("2026-11-05T08:29:00+09:00", "2026-11-05T09:00:00+09:00", "2026-11-06T09:00:00+09:00"):
            t = datetime.fromisoformat(now)
            out = D.build(t)
            cfg = L.load_config(L.ROOT / "league")
            for p in out["picks"]:
                self.assertGreaterEqual(t, L.lock_deadline(date.fromisoformat(p["round_date"]), cfg), p["pick_id"])
            self.assertNotIn("ticker", json.dumps(out["teams"] + out["receipts"] + out["checklist"]))

    def test_bundle_has_no_early_picks_or_prices(self):
        import dashboard_data as D
        for now in ("2026-11-05T08:29:00+09:00", "2026-11-06T08:29:00+09:00", "2026-11-07T09:00:00+09:00"):
            t = datetime.fromisoformat(now)
            b = D.bundle(t)
            cfg = L.load_config(L.ROOT / "league")
            for p in b["picks"]:
                self.assertGreaterEqual(t, L.lock_deadline(date.fromisoformat(p["round_date"]), cfg))
            self.assertNotRegex(json.dumps(b), r'"(base_close|eval_close|close|amount)"\s*:')
            self.assertEqual(set(D.BUNDLE_KEYS) - set(b), set())


class CommitReveal(Receipts):
    """마감 전 지문(.sha256)만 push, 원본 CSV는 08:30~12:00에 공개."""
    ROWS = [("s1", "KR", "005930"), ("s1", "US", "AAPL")]

    def _csv(self, rd, rows, locked="07:50"):
        body = "round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"
        for a, m, t in rows:
            body += f"{rd},{a},1,{m},{t},{t},{rd}T{locked}:00+09:00,근거,위험,https://x|{rd}\n"
        return body

    def _push_files(self, files: dict, pushed_at):
        before = self.run("rev-parse", "HEAD")
        for name, text in files.items():
            p = self.repo / "league" / "imports" / "shushu" / name
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(text)
        self.run("add", "."); self.run("commit", "-qm", "push")
        ev = {"before": before, "after": self.run("rev-parse", "HEAD"), "ref": "refs/heads/main", "pusher": {"name": "x"},
              "repository": {"pushed_at": int(datetime.fromisoformat(pushed_at).timestamp())}, "commits": []}
        return L.process_push(ev, run_id="1", cwd=self.repo)

    def _commit(self, rd, body, pushed_at, sha=None):
        import hashlib
        sha = sha or hashlib.sha256(body.encode()).hexdigest()
        return self._push_files({f"{rd}.sha256": f"{sha}  {rd}.csv\n"}, pushed_at)[0]

    def test_commit_then_reveal_accepted(self):
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        c = self._commit(rd, body, "2026-11-10T08:20:00+09:00")
        self.assertEqual(c["status"], "committed")
        self.assertEqual(L.read_ledger(self.repo / "league", "picks"), [])
        r = self._push_files({f"{rd}.csv": body}, "2026-11-10T08:40:00+09:00")[0]
        self.assertEqual((r["status"], r["imported"]), ("accepted", 2))
        self.assertEqual(r["commitment_commit"], c["commit"])
        pk = L.read_ledger(self.repo / "league", "picks")[0]
        self.assertEqual(pk["submission"]["committed_at"], "2026-11-10T08:20:00+09:00")

    def test_reveal_after_0855_rejected_from_v22(self):
        """규칙 v2.2(2026-11-23부터): 원본 접수 마감 08:55 KST(push 시각 기준). 그 전 라운드는 12:00 그대로."""
        enable_v22(self.repo / "league" / "config.json")
        rd = "2026-11-23"; body = self._csv(rd, self.ROWS, locked="07:50")
        self.assertEqual(self._commit(rd, body, "2026-11-23T08:20:00+09:00")["status"], "committed")
        r = self._push_files({f"{rd}.csv": body}, "2026-11-23T09:10:00+09:00")[0]
        self.assertNotEqual(r["status"], "accepted")
        self.assertIn("08:55", str(r.get("reason") or r.get("error") or r))
        self.assertEqual(L.read_ledger(self.repo / "league", "picks"), [])

    def test_commitment_locks_rule_only_when_valid_and_in_round(self):
        """검수 H2: 라운드 시작(07:05) 뒤 유효한 지문만 규칙을 고정. 미리 낸 지문·늦은 지문은 고정하지 않음."""
        enable_v22(self.repo / "league" / "config.json")
        lk = lambda: [(r["round_date"], r["rule"], r["by"]) for r in L.read_ledger(self.repo / "league", "rule_locks")]
        body = self._csv("2026-11-24", self.ROWS)
        self._commit("2026-11-24", body, "2026-11-22T21:00:00+09:00")                # 이틀 전에 낸 지문: committed지만 고정 안 함
        self.assertEqual(lk(), [])
        body = self._csv("2026-11-23", self.ROWS)
        self.assertEqual(self._commit("2026-11-23", body, "2026-11-23T08:40:00+09:00")["status"], "late")
        self.assertEqual(lk(), [])
        body = self._csv("2026-11-25", self.ROWS)
        self.assertEqual(self._commit("2026-11-25", body, "2026-11-25T08:10:00+09:00")["status"], "committed")
        self.assertEqual(lk(), [("2026-11-25", "v2.2", "commitment")])

    def test_accept_late_operator_exception(self):
        """운영자 예외(2026-11-18): late 원본을 그 라운드 점수에 넣되 사유·실제 push 시각을 남긴다. 해시가 다르거나 이미 접수됐으면 거부."""
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        r = self._push_files({f"{rd}.sha256": __import__("hashlib").sha256(body.encode()).hexdigest() + f"  {rd}.csv\n",
                              f"{rd}.csv": body}, "2026-11-10T09:10:00+09:00")
        self.assertTrue(all(x["status"] == "late" for x in r))
        lg = self.repo / "league"; f = lg / "imports" / "shushu" / f"{rd}.csv"
        with self.assertRaisesRegex(ValueError, "late 원본 영수증이 없음"):
            p2 = self.repo / "other.csv"; p2.write_text(body + "\n"); L.accept_late(lg, "shushu", rd, "시험", p2)
        n0 = {k: len(L.read_ledger(lg, k)) for k in ("approvals", "picks", "submissions")}
        prev = L.accept_late(lg, "shushu", rd, "미리보기", f, dry_run=True)
        self.assertEqual((prev["status"], prev["imported"]), ("preview", 2))
        self.assertEqual({k: len(L.read_ledger(lg, k)) for k in n0}, n0)            # 미리보기는 아무것도 쓰지 않음
        rec = L.accept_late(lg, "shushu", rd, "전용 환경 장애", f)
        self.assertEqual((rec["status"], rec["imported"]), ("accepted", 2))
        pk = [p for p in L.read_ledger(lg, "picks") if p["round_date"] == rd]
        self.assertEqual(pk[0]["submission"]["operator_exception"]["late_pushed_at"], "2026-11-10T09:10:00+09:00")
        self.assertTrue(any(a["type"] == "late_accept" for a in L.read_ledger(lg, "approvals")))
        self.assertEqual(rec.get("judged_by"), [x for x in r if x.get("kind") == "reveal" or x.get("csv_sha256")][-1].get("judged_by"))
        L.readiness(lg, self.repo)                       # 회귀(2026-11-18): agent_id 없는 late_accept 승인이 있어도 점검표가 죽지 않음
        with self.assertRaisesRegex(ValueError, "이미 접수"):
            L.accept_late(lg, "shushu", rd, "다시", f)

    def test_reveal_after_0855_accepted_while_switch_off(self):
        """스위치가 꺼져 있으면 11/23도 이전 공개 마감(12:00)."""
        rd = "2026-11-23"; body = self._csv(rd, self.ROWS, locked="07:50")
        self._commit(rd, body, "2026-11-23T08:20:00+09:00")
        self.assertEqual(self._push_files({f"{rd}.csv": body}, "2026-11-23T09:10:00+09:00")[0]["status"], "accepted")

    def test_reveal_before_0855_accepted_from_v22(self):
        enable_v22(self.repo / "league" / "config.json")
        rd = "2026-11-23"; body = self._csv(rd, self.ROWS, locked="07:50")
        self._commit(rd, body, "2026-11-23T08:20:00+09:00")
        r = self._push_files({f"{rd}.csv": body}, "2026-11-23T08:54:00+09:00")[0]
        self.assertEqual(r["status"], "accepted")

    def test_same_push_processed_twice_records_once(self):
        """3차 검수: 겹친 영수증을 최신 원장 위에서 다시 처리하거나 재실행해도 같은 push는 한 번만 기록."""
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        self._commit(rd, body, "2026-11-10T08:20:00+09:00")
        before = self.run("rev-parse", "HEAD")
        p = self.repo / "league" / "imports" / "shushu" / f"{rd}.csv"; p.write_text(body)
        self.run("add", "."); self.run("commit", "-qm", "reveal")
        ev = {"before": before, "after": self.run("rev-parse", "HEAD"), "ref": "refs/heads/main", "pusher": {"name": "x"},
              "repository": {"pushed_at": int(datetime.fromisoformat("2026-11-10T08:40:00+09:00").timestamp())}, "commits": []}
        first = L.process_push(ev, run_id="1", cwd=self.repo)
        again = L.process_push(ev, run_id="2", cwd=self.repo)
        self.assertEqual((first[0]["status"], again), ("accepted", []))
        self.assertEqual(len(L.read_ledger(self.repo / "league", "picks")), 2)

    def test_reveal_before_commitment_receipt_waits_not_late(self):
        """4차 검수: 지문·원본을 연달아 push해 원본 판정이 지문 영수증보다 먼저 돌아도 '늦음'으로 굳지 않는다."""
        import hashlib
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        sha = hashlib.sha256(body.encode()).hexdigest()
        # 지문 push (아직 영수증 처리 전)
        c_before = self.run("rev-parse", "HEAD")
        p = self.repo / "league" / "imports" / "shushu"; p.mkdir(parents=True, exist_ok=True)
        (p / f"{rd}.sha256").write_text(f"{sha}  {rd}.csv\n")
        self.run("add", "."); self.run("commit", "-qm", "commit")
        c_ev = {"before": c_before, "after": self.run("rev-parse", "HEAD"), "ref": "refs/heads/main", "pusher": {"name": "x"},
                "repository": {"pushed_at": int(datetime.fromisoformat("2026-11-10T08:20:00+09:00").timestamp())}, "commits": []}
        # 원본 push가 먼저 처리됨 → 대기 신호, 원장에는 아무것도 안 남음
        r_before = c_ev["after"]
        (p / f"{rd}.csv").write_text(body)
        self.run("add", "."); self.run("commit", "-qm", "reveal")
        r_ev = {"before": r_before, "after": self.run("rev-parse", "HEAD"), "ref": "refs/heads/main", "pusher": {"name": "x"},
                "repository": {"pushed_at": int(datetime.fromisoformat("2026-11-10T08:31:00+09:00").timestamp())}, "commits": []}
        with self.assertRaises(L.CommitmentPending):
            L.process_push(r_ev, run_id="2", cwd=self.repo)
        self.assertEqual(L.read_ledger(self.repo / "league", "submissions"), [])
        # 지문 영수증이 기록된 뒤 다시 처리하면 접수
        self.assertEqual(L.process_push(c_ev, run_id="1", cwd=self.repo)[0]["status"], "committed")
        self.assertEqual(L.process_push(r_ev, run_id="2", cwd=self.repo)[0]["status"], "accepted")

    def test_reveal_after_late_commitment_is_late_not_pending(self):
        """지문 자체가 늦어 영수증이 late면 원본은 기다리지 않고 늦음."""
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        self.assertEqual(self._commit(rd, body, "2026-11-10T08:30:05+09:00")["status"], "late")
        r = self._push_files({f"{rd}.csv": body}, "2026-11-10T08:40:00+09:00")[0]
        self.assertEqual(r["status"], "late")

    def test_reveal_hash_mismatch_rejected_then_retry(self):
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        self._commit(rd, body, "2026-11-10T08:20:00+09:00")
        bad = self._push_files({f"{rd}.csv": self._csv(rd, [("s1", "KR", "000660"), ("s1", "US", "MSFT")])},
                               "2026-11-10T08:40:00+09:00")[0]
        self.assertEqual(bad["status"], "rejected")
        self.assertIn("지문", bad["errors"][0])
        ok = self._push_files({f"{rd}.csv": body}, "2026-11-10T08:45:00+09:00")[0]
        self.assertEqual(ok["status"], "accepted")

    def test_late_commitment(self):
        rd = "2026-11-10"
        c = self._commit(rd, self._csv(rd, self.ROWS), "2026-11-10T08:30:01+09:00")
        self.assertEqual(c["status"], "late")

    def test_reveal_without_commitment_after_deadline_is_late(self):
        rd = "2026-11-10"
        r = self._push_files({f"{rd}.csv": self._csv(rd, self.ROWS)}, "2026-11-10T08:40:00+09:00")[0]
        self.assertEqual(r["status"], "late")
        self.assertIn("지문 제출 없음", r["errors"][0])

    def test_reveal_after_reveal_deadline_rejected(self):
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        self._commit(rd, body, "2026-11-10T08:20:00+09:00")
        r = self._push_files({f"{rd}.csv": body}, "2026-11-10T12:00:01+09:00")[0]
        self.assertEqual(r["status"], "rejected")

    def test_second_commitment_rejected(self):
        rd = "2026-11-10"
        self._commit(rd, self._csv(rd, self.ROWS), "2026-11-10T08:00:00+09:00")
        c2 = self._commit(rd, self._csv(rd, [("s1", "KR", "000660"), ("s1", "US", "MSFT")]), "2026-11-10T08:10:00+09:00")
        self.assertEqual(c2["status"], "rejected")

    def test_early_reveal_flagged(self):
        rd = "2026-11-10"
        r = self._push_files({f"{rd}.csv": self._csv(rd, self.ROWS)}, "2026-11-10T08:10:00+09:00")[0]
        self.assertEqual(r["status"], "accepted")
        self.assertTrue(r.get("early_reveal"))

    def test_locked_at_after_commitment_rejected(self):
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS, locked="08:25")
        self._commit(rd, body, "2026-11-10T08:20:00+09:00")
        r = self._push_files({f"{rd}.csv": body}, "2026-11-10T08:40:00+09:00")[0]
        self.assertEqual(r["status"], "rejected")

    def test_before_start_date_commitment_not_used(self):
        rd = "2026-11-06"
        c = self._commit(rd, self._csv(rd, self.ROWS), "2026-11-06T08:00:00+09:00")
        self.assertEqual(c["status"], "rejected")

    def test_write_commitment_matches_raw_bytes(self):
        import hashlib
        p = self.repo / "x" / "2026-11-10.csv"; p.parent.mkdir()
        p.write_bytes("a,b\r\n1,2\r\n".encode())
        out = L.write_commitment(p)
        self.assertEqual(out.name, "2026-11-10.sha256")
        self.assertEqual(out.read_text().split()[0], hashlib.sha256(p.read_bytes()).hexdigest())

    def test_commit_and_csv_in_same_push_before_deadline_flagged(self):
        import hashlib
        rd = "2026-11-10"; body = self._csv(rd, self.ROWS)
        sha = hashlib.sha256(body.encode()).hexdigest()
        rs = self._push_files({f"{rd}.sha256": f"{sha}  {rd}.csv\n", f"{rd}.csv": body}, "2026-11-10T08:10:00+09:00")
        self.assertEqual([r["status"] for r in rs], ["committed", "accepted"])
        self.assertTrue(rs[1].get("early_reveal"))


class LeagueBottom(unittest.TestCase):
    """규칙 v1.8: 두 팀 10명 통합 순위의 꼴등 1명만 퇴출."""
    CLAUDE = ["buffett", "lynch", "dalio", "wood", "burry"]
    SHUSHU = ["s1", "s2", "s3", "s4", "s5"]

    def _league(self):
        d = new_league()
        imp = d / "imports" / "shushu"; imp.mkdir(parents=True)
        (imp / "roster.json").write_text(json.dumps({
            "members": [{"id": s, "label": f"{s}형", "version": 1} for s in self.SHUSHU],
            "bench": [{"id": "s6", "label": "s6형", "version": 1}]}, ensure_ascii=False))
        L.append(d, "approvals", {"type": "bench", "team": "shushu", "agent_id": "s6", "decision": "approved"})
        return use_mode(d)                                         # 예전 통합 방식(v1.8) 시험

    def _scores(self, d, team, results):
        days = ["2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13"]
        slots = [(rd, m) for rd in days for m in ("KR", "US")]
        cfg = L.load_config(d)
        for agent, scores in results.items():
            for (rd, m), sc in zip(slots, scores):
                t = "005930" if m == "KR" else "AAPL"
                rec = L.make_pick(team, agent, 1, rd, m, t, t, f"{rd}T08:00:00+09:00", "", [], [{"url": "x", "as_of": rd}], cfg)
                L.append(d, "picks", rec)
                if sc is not None:
                    L.append(d, "scores", {"pick_id": rec["pick_id"], "status": "final", "score": sc})

    def test_bottom_from_other_team_eliminated(self):
        d = self._league()
        self._scores(d, "claude", {a: [1.0 + i] * 10 for i, a in enumerate(self.CLAUDE)})
        self._scores(d, "shushu", {s: [0.5 + i] * 10 for i, s in enumerate(self.SHUSHU)})
        lg = L.weekly_league(d, "2026-W46")
        self.assertEqual(len(lg["ranking"]), 10)
        self.assertEqual((lg["decision"]["eliminate_team"], lg["decision"]["eliminate"]), ("shushu", "s1"))
        self.assertEqual(lg["decision"]["replacement"], "s6")
        self.assertIsNone(L.weekly(d, "2026-W46", "claude")["decision"]["eliminate"])
        self.assertEqual(L.weekly(d, "2026-W46", "shushu")["decision"]["eliminate"], "s1")

    def test_team_below_ratio_holds(self):
        d = self._league()
        self._scores(d, "claude", {a: [1.0] * 10 for a in self.CLAUDE})
        self._scores(d, "shushu", {s: [2.0 + i] * 5 + [None] * 5 for i, s in enumerate(self.SHUSHU)})   # 25/50 < 30
        lg = L.weekly_league(d, "2026-W46")
        self.assertIsNone(lg["decision"]["eliminate"])
        self.assertTrue(any("25건 < 30건" in r for r in lg["decision"]["hold_reasons"]))

    def test_unscored_not_counted_as_zero(self):
        d = self._league()
        self._scores(d, "claude", {a: [1.0] * 10 for a in self.CLAUDE[:4]} | {"burry": [0.9] * 7 + [None] * 3})
        self._scores(d, "shushu", {s: [2.0] * 10 for s in self.SHUSHU})
        r = next(x for x in L.weekly_league(d, "2026-W46")["ranking"] if x["agent_id"] == "burry")
        self.assertEqual((r["scored"], r["avg"], r["held_or_pending"]), (7, 0.9, 3))

    def test_close_applies_to_roster(self):
        d = self._league()
        self._scores(d, "claude", {a: [1.0 + i] * 10 for i, a in enumerate(self.CLAUDE)})
        self._scores(d, "shushu", {s: [0.5 + i] * 10 for i, s in enumerate(self.SHUSHU)})
        recs = L.weekly_close(d, "2026-W46", now="2026-11-16T06:30:00+09:00")
        self.assertEqual(sorted((r["team"], r["eliminate"]) for r in recs), [("claude", None), ("shushu", "s1")])
        self.assertEqual(L.weekly_close(d, "2026-W46"), [])
        ro = L.load_roster(d)
        self.assertEqual(next(a for a in ro["shushu"] if a["id"] == "s1")["status"], "eliminated")
        self.assertEqual(next(a for a in ro["shushu"] if a["id"] == "s6")["joined_week"], "2026-W47")
        self.assertTrue(all(a["status"] == "active" for a in ro["claude"]))

    def test_ratio_threshold_for_holiday_week(self):
        w = {"min_scored_ratio": 0.6}
        self.assertEqual((L._min_needed(10, w, "x"), L._min_needed(9, w, "x"), L._min_needed(45, w, "x")), (6, 6, 27))


class DashboardSplit(unittest.TestCase):
    def test_split_files_fit_and_keep_code(self):
        """현황판은 세 파일로 올린다: 각 256KB 이하, 스타일·스크립트가 사본과 그대로 같음."""
        import dashboard_split as DS
        src = DS.SRC.read_text()
        parts = DS.split(src)
        self.assertEqual(set(parts), {"index.html", "style.css", "app.js"})
        for name, body in parts.items():
            self.assertLess(len(body.encode()), DS.LIMIT, name)
        self.assertIn(parts["style.css"], src); self.assertIn(parts["app.js"], src)
        self.assertTrue(parts["index.html"].startswith('<meta name="dash-one-writer">'))
        self.assertIn('<script src="app.js"></script>', parts["index.html"])
        self.assertNotIn("<script>", parts["index.html"]); self.assertNotIn("<style>", parts["index.html"])


class ShushuRepoSync(unittest.TestCase):
    """B안: 슈슈 전용 저장소 push를 그 저장소의 서버 push 시각으로 판정해 메인으로 가져온다."""
    def setUp(self):
        Receipts.setUp(self)                                   # 임시 메인 저장소 (Receipts 시험은 다시 돌리지 않음)
        import subprocess, hashlib
        self.sh = hashlib
        base = Path(tempfile.mkdtemp())
        self.bare, self.work, self.ext = base / "s.git", base / "work", base / "ext"
        g = lambda cwd, *a: subprocess.run(["git", *a], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()
        self.g = g
        g(base, "init", "-q", "--bare", str(self.bare))
        g(base, "clone", "-q", str(self.bare), str(self.work))
        g(self.work, "config", "user.email", "s@s"); g(self.work, "config", "user.name", "s")
        (self.work / "README.md").write_text("x"); g(self.work, "add", "."); g(self.work, "commit", "-qm", "init")
        g(self.work, "push", "-q", "origin", "HEAD:main")
        g(base, "clone", "-q", str(self.bare), str(self.ext))
        self.acts, self.last = [], g(self.work, "rev-parse", "HEAD")
        import shushu_sync as X
        self.X = X
        self.set_wake_round(True)                              # 깨우기 시험은 라운드 시작 깨우기를 켠 상태로

    def set_wake_round(self, on):
        cp = self.repo / "league" / "config.json"; c = json.loads(cp.read_text())
        c.setdefault("shushu_repo", {})["wake_round"] = on; cp.write_text(json.dumps(c, ensure_ascii=False))

    def spush(self, files: dict, at: str):
        for name, text in files.items():
            p = self.work / name; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text)
        self.g(self.work, "add", "."); self.g(self.work, "commit", "-qm", "p"); self.g(self.work, "push", "-q", "origin", "HEAD:main")
        after = self.g(self.work, "rev-parse", "HEAD")
        utc = datetime.fromisoformat(at).astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.acts.append({"id": len(self.acts) + 1, "before": self.last, "after": after, "timestamp": utc,
                          "activity_type": "push", "actor": {"login": "shushu-bot"}})
        self.last = after

    def sync(self, now):
        return self.X.pull(self.repo, self.ext, self.acts, "o/shushu", now=datetime.fromisoformat(now), run_id="9")

    def csv(self, rd):
        return CommitReveal._csv(self, rd, CommitReveal.ROWS)

    def test_commit_then_reveal_judged_by_source_push_time(self):
        rd = "2026-11-10"; body = self.csv(rd); h = self.sh.sha256(body.encode()).hexdigest()
        self.spush({f"submit/{rd}.sha256": f"{h}  {rd}.csv\n"}, f"{rd}T08:20:00+09:00")
        self.spush({f"submit/{rd}.csv": body}, f"{rd}T08:40:00+09:00")
        out = self.sync(f"{rd}T08:55:00+09:00")                # 동기화가 늦게 돌아도 판정은 전용 저장소 push 시각
        self.assertEqual([r["receipts"][0]["status"] for r in out], ["committed", "accepted"])
        subs = L.read_ledger(self.repo / "league", "submissions")
        self.assertEqual(subs[0]["pushed_at"], f"{rd}T08:20:00+09:00")
        self.assertEqual(subs[0]["judged_by"], "shushu_repo.activity.timestamp")
        self.assertEqual(subs[1]["source"]["repo"], "o/shushu")
        self.assertEqual((self.repo / "league/imports/shushu" / f"{rd}.csv").read_bytes(), body.encode())
        self.assertEqual(self.sync(f"{rd}T09:00:00+09:00"), [])                       # 같은 push는 한 번만
        self.assertEqual(len(L.read_ledger(self.repo / "league", "external_pushes")), 2)

    def test_late_commitment_by_source_time(self):
        rd = "2026-11-10"; h = self.sh.sha256(self.csv(rd).encode()).hexdigest()
        self.spush({f"submit/{rd}.sha256": f"{h}  {rd}.csv\n"}, f"{rd}T08:30:05+09:00")
        self.assertEqual(self.sync(f"{rd}T08:31:00+09:00"), [])                     # 반영 지연 여유(2분) 전
        self.assertEqual(self.sync(f"{rd}T08:33:00+09:00")[0]["receipts"][0]["status"], "late")

    def test_csv_before_deadline_held_out_of_main(self):
        """마감 전 원본은 메인에 들이지 않는다(로로 팀 세션이 볼 수 없게). 마감 뒤 처리하면 마감 전 공개로 기록."""
        rd = "2026-11-10"; body = self.csv(rd)
        self.spush({f"submit/{rd}.csv": body}, f"{rd}T08:10:00+09:00")
        out = self.sync(f"{rd}T08:15:00+09:00")
        self.assertEqual(out[0]["held_files"], [f"submit/{rd}.csv"])
        self.assertFalse((self.repo / "league/imports/shushu" / f"{rd}.csv").exists())
        r = self.sync(f"{rd}T08:35:00+09:00")[0]["receipts"][0]
        self.assertEqual(r["status"], "accepted")
        last = L.read_ledger(self.repo / "league", "submissions")[-1]
        self.assertTrue(last.get("sealed")); self.assertFalse(last.get("early_reveal"))   # 비공개 저장소에 봉인 보관 → 마감 전 공개 아님

    def test_only_allowed_paths_copied(self):
        rd = "2026-11-10"; h = self.sh.sha256(self.csv(rd).encode()).hexdigest()
        self.spush({f"submit/{rd}.sha256": f"{h}  {rd}.csv\n", ".github/workflows/x.yml": "on: push",
                    "league/ledger/scores.jsonl": "{}", "from-league/league/config.json": "{}"}, f"{rd}T08:20:00+09:00")
        out = self.sync(f"{rd}T08:23:00+09:00")
        self.assertEqual(out[0]["ignored_count"], 3)
        self.assertFalse((self.repo / ".github").exists())
        self.assertFalse((self.repo / "league/ledger/scores.jsonl").exists())

    def test_branch_push_then_merge_counts_once(self):
        """Codex 클라우드처럼 작업 브랜치에 지문을 push한 뒤 늦게 병합해도, 판정은 브랜치 push 시각 한 번뿐."""
        rd = "2026-11-10"; h = self.sh.sha256(self.csv(rd).encode()).hexdigest()
        self.spush({f"submit/{rd}.sha256": f"{h}  {rd}.csv\n"}, f"{rd}T08:22:00+09:00")
        self.acts[-1]["ref"] = "refs/heads/codex/submit"
        self.spush({"README.md": "merge"}, f"{rd}T08:45:00+09:00")       # 병합 push(같은 지문이 main에 들어옴)
        self.acts[-1]["before"] = self.acts[0]["before"]                  # main 기준으로는 지문+README 변경
        out = self.sync(f"{rd}T08:50:00+09:00")
        self.assertEqual(out[0]["receipts"][0]["status"], "committed")
        self.assertEqual(out[1]["receipts"], [])                         # 같은 내용 → 영수증 없음
        self.assertEqual([s["status"] for s in L.read_ledger(self.repo / "league", "submissions")], ["committed"])

    def test_message_to_roro_held_until_noon(self):
        """슈슈 → 로로 메시지는 push한 날 12:00 뒤에만 메인에 들어온다(로로 팀이 당일 종목 정보를 미리 보지 않게)."""
        self.spush({"to-roro/2026-11-10-question.md": "질문"}, "2026-11-10T08:10:00+09:00")
        self.assertEqual(len(self.sync("2026-11-10T11:50:00+09:00")[0]["held_files"]), 1)
        self.assertFalse((self.repo / "league/inbox/shushu/2026-11-10-question.md").exists())
        self.assertEqual(self.sync("2026-11-10T12:05:00+09:00")[0]["status"], "released")
        self.assertEqual((self.repo / "league/inbox/shushu/2026-11-10-question.md").read_text(), "질문")

    def test_wakes_once_each(self):
        """슈슈 깨우기: 라운드 시작·원본 공개·새 공지를 한 번씩만, 처음 켤 때 기존 공지는 보내지 않음."""
        shutil.copytree(ROOT / "docs" / "codex-notices", self.repo / "docs" / "codex-notices")
        posted = []
        post = lambda b: posted.append(b) or f"u{len(posted)}"
        w = self.X.wake(self.repo, "o/shushu", "t", now=datetime.fromisoformat("2026-11-10T07:05:00+09:00"), post=post)
        self.assertEqual([x["kind"] for x in w], ["round"])
        self.assertIn("submit/2026-11-10.sha256", posted[0]); self.assertTrue(posted[0].startswith("@codex"))
        self.assertEqual(self.X.wake(self.repo, "o/shushu", "t", now=datetime.fromisoformat("2026-11-10T07:15:00+09:00"), post=post), [])
        rd = "2026-11-10"; h = self.sh.sha256(self.csv(rd).encode()).hexdigest()
        self.spush({f"submit/{rd}.sha256": f"{h}  {rd}.csv\n"}, f"{rd}T08:20:00+09:00"); self.sync(f"{rd}T08:31:00+09:00")
        w = self.X.wake(self.repo, "o/shushu", "t", now=datetime.fromisoformat("2026-11-10T08:31:00+09:00"), post=post)
        self.assertEqual([x["kind"] for x in w], ["reveal"])
        (self.repo / "docs" / "codex-notices" / "replies").mkdir(exist_ok=True)
        (self.repo / "docs" / "codex-notices" / "replies" / "2026-11-10-answer.md").write_text("답")
        self.assertEqual(self.X.wake(self.repo, "o/shushu", "t", now=datetime.fromisoformat("2026-11-10T10:00:00+09:00"), post=post), [])  # 라운드 시간엔 보내지 않음
        w = self.X.wake(self.repo, "o/shushu", "t", now=datetime.fromisoformat("2026-11-10T12:30:00+09:00"), post=post)
        # 대기 후보 보충 요청(bench)은 실제 명단 상태에 따라 같이 나갈 수 있다(별도 시험) — 여기서는 공지만 본다
        self.assertEqual([x["kind"] for x in w if x["kind"] not in ("bench", "avatar")], ["notice"])   # 그림 요청은 별도 시험; self.assertIn("2026-11-10-answer.md", posted[-1])
        self.assertNotIn("v2.0-market-leagues", posted[-1])                      # 기존 공지는 처음 켤 때 표시만

    # ── 검수 1차 재현 사례 ──
    def _sha_line(self, rd):
        return f"{self.sh.sha256(self.csv(rd).encode()).hexdigest()}  {rd}.csv\n"

    def test_rename_into_submit_is_seen(self):
        rd = "2026-11-10"; body = self.csv(rd)
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd), f"practice/{rd}.csv": body}, f"{rd}T08:20:00+09:00")
        self.g(self.work, "mv", f"practice/{rd}.csv", f"submit/{rd}.csv"); self.spush({}, f"{rd}T08:40:00+09:00")
        out = self.sync(f"{rd}T08:50:00+09:00")
        self.assertIn("accepted", [x["status"] for r in out for x in r["receipts"]])

    def test_commitment_with_extra_text_not_imported(self):
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd) + "KR 005930 오늘 픽\n"}, f"{rd}T08:05:00+09:00")
        out = self.sync(f"{rd}T08:10:00+09:00")
        self.assertEqual(out[0]["receipts"], []); self.assertTrue(out[0]["problems"])
        self.assertFalse((self.repo / "league/imports/shushu" / f"{rd}.sha256").exists())

    def test_past_dated_file_still_held_before_deadline(self):
        rd = "2026-11-10"
        self.spush({"submit/2026-11-09-debate.md": "오늘 005930", "lines/2026-11-09-shushu.json": "{}"}, f"{rd}T08:00:00+09:00")
        out = self.sync(f"{rd}T08:10:00+09:00")
        self.assertEqual(sorted(out[0]["held_files"]), ["lines/2026-11-09-shushu.json", "submit/2026-11-09-debate.md"])
        self.assertFalse((self.repo / "league/imports/shushu/2026-11-09-debate.md").exists())

    def test_ignored_names_not_written_to_ledger(self):
        rd = "2026-11-10"
        self.spush({"notes/KR-005930-US-NVDA.txt": "x", f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:00:00+09:00")
        self.sync(f"{rd}T08:05:00+09:00")
        self.assertNotIn("005930", (self.repo / "league/ledger/external_pushes.jsonl").read_text())

    def test_bad_date_and_missing_commit_do_not_stop_sync(self):
        rd = "2026-11-10"
        self.spush({"submit/2026-02-30.sha256": "x"}, f"{rd}T08:00:00+09:00")
        self.acts.append({"id": 99, "before": self.last, "after": "f" * 40, "timestamp": "2026-11-09T23:01:00Z",
                          "activity_type": "push", "actor": {"login": "x"}})
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:20:00+09:00")
        out = self.sync(f"{rd}T08:25:00+09:00")
        # 마감 전 push를 받을 수 없으면: 순서를 지키려고 뒤의 push는 기다린다
        self.assertEqual(sorted(r["status"] for r in out), ["processed", "retry"])
        self.assertEqual([r["status"] for r in self.sync(f"{rd}T08:35:00+09:00")], ["retry"])
        # 저장소에는 닿는데 커밋이 없음(통신 오류 아님) → 3번째에 확정 → 그 라운드는 운영자 확인 대기, 뒤 지문은 자동 접수하지 않음(골라 되살리기 차단)
        out3 = self.sync(f"{rd}T08:45:00+09:00")
        self.assertEqual([r["status"] for r in out3], ["error", "processed"])
        self.assertEqual(out3[1]["receipts"], []); self.assertEqual(len(out3[1]["held_files"]), 1)
        self.assertEqual(L.read_ledger(self.repo / "league", "submissions"), [])
        # 운영자 확인 뒤 해제하면 원래 push 시각(08:20)으로 판정
        L.append(self.repo / "league", "external_pushes", {"repo": "o/shushu", "type": "untaint", "team": "shushu", "round": rd, "reason": "확인"})
        r = self.sync(f"{rd}T09:00:00+09:00")
        self.assertEqual(r[0]["receipts"][0]["status"], "committed")
        self.assertEqual(L.read_ledger(self.repo / "league", "submissions")[0]["pushed_at"], f"{rd}T08:20:00+09:00")

    def test_held_file_does_not_block_later_commitment(self):
        """다음 날 토론 파일이 보류돼도 뒤의 당일 지문은 바로 처리되고, 원본 공개 깨우기가 나간다."""
        rd = "2026-11-10"
        self.spush({"submit/2026-11-11-debate.md": "준비"}, f"{rd}T07:50:00+09:00")
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:20:00+09:00")
        out = self.sync(f"{rd}T08:40:00+09:00")
        self.assertEqual(out[1]["receipts"][0]["status"], "committed")
        posted = []
        w = self.X.wake(self.repo, "o/shushu", "t", now=datetime.fromisoformat(f"{rd}T08:41:00+09:00"), post=lambda b: posted.append(b) or "u")
        self.assertEqual([x["kind"] for x in w], ["reveal"])

    def test_message_in_round_window_waits_until_noon(self):
        self.spush({"to-roro/2026-11-09-note.md": "전날 저녁"}, "2026-11-09T20:00:00+09:00")
        held = self.sync("2026-11-10T07:05:00+09:00")[0]["held_files"]
        self.assertEqual(len(held), 1); self.assertNotIn("note", held[0])                         # 보류 중에는 이름 대신 해시
        self.assertNotIn("2026-11-09-note", (self.repo / "league/ledger/external_pushes.jsonl").read_text())
        self.assertFalse((self.repo / "league/inbox/shushu/2026-11-09-note.md").exists())
        self.assertEqual(self.sync("2026-11-10T12:05:00+09:00")[0]["status"], "released")

    def test_new_branch_diffs_against_main(self):
        """새 브랜치 첫 push(before=0)는 기본 브랜치에서 갈라진 뒤의 파일만 본다."""
        rd = "2026-11-10"
        self.spush({"README.md": "y"}, f"{rd}T07:00:00+09:00")
        self.g(self.work, "checkout", "-q", "-b", "codex/x")
        (self.work / "submit").mkdir(exist_ok=True); (self.work / "submit" / f"{rd}.sha256").write_text(self._sha_line(rd))
        self.g(self.work, "add", "."); self.g(self.work, "commit", "-qm", "b"); self.g(self.work, "push", "-q", "origin", "codex/x")
        after = self.g(self.work, "rev-parse", "HEAD")
        self.acts.append({"id": 50, "before": "0" * 40, "after": after, "timestamp": "2026-11-09T23:20:00Z",
                          "activity_type": "branch_creation", "ref": "refs/heads/codex/x", "actor": {"login": "c"}})
        self.g(self.ext, "fetch", "-q", "origin")
        out = self.sync(f"{rd}T08:30:00+09:00")
        self.assertEqual(out[-1]["files"], [f"submit/{rd}.sha256"])
        self.assertEqual(out[-1]["receipts"][0]["status"], "committed")

    def test_transient_error_holds_later_pushes(self):
        """운영자 승인(2026-11-08): 새 push가 일시 오류로 재시도 중이면 뒤 push를 먼저 처리하지 않는다(먼저 낸 지문이 밀려 버려지지 않게)."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:10:00+09:00")
        self.spush({"to-roro/2026-11-10-note.md": "메모"}, f"{rd}T08:14:00+09:00")
        real = self.X._apply
        calls = []
        def boom(main, ext, repo, act, *a, **k):
            calls.append(act["id"])
            if len(calls) == 1:
                raise RuntimeError("일시 오류")
            return real(main, ext, repo, act, *a, **k)
        with unittest.mock.patch.object(self.X, "_apply", boom):
            out = self.sync(f"{rd}T08:20:00+09:00")
        self.assertEqual([o["status"] for o in out], ["retry"])          # 뒤 push는 이번 실행에서 처리하지 않음
        self.assertEqual(len(calls), 1)
        out = self.sync(f"{rd}T08:25:00+09:00")
        self.assertEqual(out[0]["receipts"][0]["status"], "committed")    # 다음 실행에서 원래 순서대로

    def test_head_fallback_never_judges_merged_branch_as_empty(self):
        """주간 점검(2026-11-08): 기본 브랜치 기록을 못 받아 HEAD로 비교할 때 이미 병합된 브랜치를 '파일 없음'으로 넘기지 않는다."""
        sys.path.insert(0, str(ROOT / "tools")); import shushu_sync as X
        self.g(self.ext, "checkout", "-q", "main")
        tip = self.g(self.ext, "rev-parse", "HEAD")
        with self.assertRaises(RuntimeError):
            X._changed(self.ext, "0" * 40, tip, ["f" * 40])

    def test_orphan_branch_diffs_against_prior_main_tree(self):
        """이력이 이어지지 않는 새 브랜치(orphan) push도 막히지 않고, 기본 브랜치와 내용이 다른 파일만 본다(2026-11-08 동기화 오류)."""
        rd = "2026-11-10"
        self.spush({"README.md": "y"}, f"{rd}T07:00:00+09:00")
        self.g(self.work, "checkout", "-q", "--orphan", "codex/o")
        (self.work / "submit").mkdir(exist_ok=True); (self.work / "submit" / f"{rd}.sha256").write_text(self._sha_line(rd))
        self.g(self.work, "add", "."); self.g(self.work, "commit", "-qm", "o"); self.g(self.work, "push", "-q", "origin", "codex/o")
        after = self.g(self.work, "rev-parse", "HEAD")
        self.acts.append({"id": 51, "before": "0" * 40, "after": after, "timestamp": "2026-11-09T23:20:00Z",
                          "activity_type": "branch_creation", "ref": "refs/heads/codex/o", "actor": {"login": "c"}})
        self.g(self.ext, "fetch", "-q", "origin")
        out = self.sync(f"{rd}T08:30:00+09:00")
        self.assertEqual(out[-1]["files"], [f"submit/{rd}.sha256"])
        self.assertEqual(out[-1]["receipts"][0]["status"], "committed")

    def test_accepted_file_not_overwritten(self):
        rd = "2026-11-10"; body = self.csv(rd)
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:20:00+09:00")
        self.spush({f"submit/{rd}.csv": body}, f"{rd}T08:40:00+09:00")
        self.spush({f"submit/{rd}.csv": body.replace("005930", "000660")}, f"{rd}T08:50:00+09:00")
        out = self.sync(f"{rd}T09:00:00+09:00")
        self.assertIn("덮어쓰지 않음", out[-1]["note"])
        self.assertEqual((self.repo / "league/imports/shushu" / f"{rd}.csv").read_text(), body)

    def test_round_wake_off_when_shushu_runs_own_schedule(self):
        """슈슈 요청(2026-11-07): 자체 예약으로 실행하므로 07:05 시작 댓글은 보내지 않는다(중복 실행 방지)."""
        self.set_wake_round(False)
        w = self.X.due_wakes(self.repo, datetime.fromisoformat("2026-11-10T07:05:00+09:00"))
        self.assertNotIn("round", [x["kind"] for x in w])

    def test_wake_not_reposted_when_marker_exists(self):
        """push 충돌로 원장 기록이 사라져 다시 돌아도, 채널에 같은 표식 댓글이 있으면 다시 달지 않는다."""
        posted = []
        now = datetime.fromisoformat("2026-11-10T07:05:00+09:00")
        mk = self.X._marker({"kind": "round", "key": "2026-11-10"})
        w = self.X.wake(self.repo, "o/shushu", "t", now=now, post=lambda b: posted.append(b) or "u", existing=["앞 댓글 " + mk])
        self.assertEqual((posted, w[0]["url"]), ([], "already-posted"))

    def test_pending_rollback_keeps_earlier_receipts(self):
        """지문 대기로 한 push를 되돌려도, 같은 실행에서 앞서 처리한 push의 영수증은 남는다(원장 추적 중인 실제 상황)."""
        rd = "2026-11-10"
        (self.repo / "league/ledger/submissions.jsonl").write_text("")                     # 원장이 이미 추적되는 상태
        (self.repo / "league/ledger/external_pushes.jsonl").write_text("")
        self.run("add", "."); self.run("commit", "-qm", "ledgers")
        self.spush({f"practice/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:10:00+09:00")
        self.spush({f"submit/{rd}.csv": self.csv(rd)}, f"{rd}T08:40:00+09:00")
        real = L.process_push
        def fake(ev, **kw):
            if any("submit/" in f or "imports/shushu/" in f for f in L.changed_submission_files(ev, kw["cwd"])):
                raise L.CommitmentPending("대기")
            return real(ev, **kw)
        L.process_push = fake
        try:
            out = self.sync(f"{rd}T08:50:00+09:00")
        finally:
            L.process_push = real
        self.assertEqual([r["status"] for r in out], ["processed", "pending"])
        subs = L.read_ledger(self.repo / "league" / "sandbox", "submissions")
        self.assertEqual([x["status"] for x in subs], ["committed"])                         # 앞 push 영수증 유지
        self.assertFalse((self.repo / "league/imports/shushu" / f"{rd}.csv").exists())       # 대기한 push만 되돌림
        self.assertEqual(L.verify(self.repo / "league"), [])

    def test_cannot_pick_commitment_by_hiding_branches(self):
        """3차 검수 N8: 지문 두 개를 다른 브랜치로 올리고 지운 뒤 하나만 되살려도 고를 수 없다."""
        rd = "2026-11-10"
        h1 = self._sha_line(rd)
        h2 = f"{self.sh.sha256(b'other').hexdigest()}  {rd}.csv\n"
        self.spush({f"submit/{rd}.sha256": h1}, f"{rd}T08:20:00+09:00")
        self.acts[-1]["after"] = "a" * 40                                     # 지운 브랜치 a (받을 수 없음)
        self.spush({f"submit/{rd}.sha256": h2}, f"{rd}T08:21:00+09:00")       # 되살린 브랜치 b
        for t in ("08:30", "08:40"):
            self.assertEqual([r["status"] for r in self.sync(f"{rd}T{t}:00+09:00")], ["retry"])
        self.sync(f"{rd}T08:50:00+09:00")
        self.assertEqual(L.read_ledger(self.repo / "league", "submissions"), [])           # b 자동 접수 없음

    def test_cannot_pick_held_reveal_by_hiding_branch(self):
        """3차 검수 N9: 보류된 마감 전 원본 둘 중 하나를 지워도 다른 하나가 대신 접수되지 않는다."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.csv": self.csv(rd)}, f"{rd}T08:10:00+09:00")
        self.spush({f"submit/{rd}.csv": CommitReveal._csv(self, rd, [("s1", "KR", "000660"), ("s1", "US", "MSFT")])}, f"{rd}T08:15:00+09:00")
        self.sync(f"{rd}T08:20:00+09:00")                                     # 둘 다 보류
        real = self.X._restore_held
        def fake(ext, act, units):
            if act["id"] == 1:
                raise RuntimeError("받을 수 없음")
            return real(ext, act, units)
        self.X._restore_held = fake
        try:
            for t in ("08:40", "08:50", "09:00", "09:10"):
                self.sync(f"{rd}T{t}:00+09:00")
        finally:
            self.X._restore_held = real
        self.assertEqual([x for x in L.read_ledger(self.repo / "league", "submissions") if x["status"] == "accepted"], [])

    def test_evening_push_hidden_then_restored_cannot_be_picked(self):
        """4차 검수 G1: 전날 저녁 지문 둘을 숨겼다가 마감 뒤 하나만 되살려도 접수되지 않는다(예약이 밀린 경우)."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, "2026-11-09T20:00:00+09:00")
        self.acts[-1]["after"] = "a" * 40
        self.spush({f"submit/{rd}.sha256": f"{self.sh.sha256(b'x').hexdigest()}  {rd}.csv\n"}, "2026-11-09T20:01:00+09:00")
        b_after = self.acts[-1]["after"]; self.acts[-1]["after"] = "b" * 40
        for t in ("08:05", "08:25"):
            self.assertEqual([r["status"] for r in self.sync(f"{rd}T{t}:00+09:00")], ["retry"])
        self.acts[-1]["after"] = b_after                                       # 마감 뒤 b만 되살림
        self.sync(f"{rd}T08:45:00+09:00"); self.sync(f"{rd}T08:55:00+09:00")
        self.assertEqual([x for x in L.read_ledger(self.repo / "league", "submissions") if x["status"] == "committed"], [])

    def test_failure_settled_before_deadline_does_not_taint(self):
        """커밋이 없음(통신 오류 아님): 3회 뒤 확정. 마감 전에 확정된 push는 다시 처리되지 않으니 확인 대기로 돌리지 않고, 바로 '처리 실패'를 알린다."""
        rd = "2026-11-10"
        self.acts.append({"id": 77, "before": self.last, "after": "c" * 40, "timestamp": "2026-11-09T21:00:00Z",
                          "activity_type": "push", "ref": "refs/heads/main", "actor": {"login": "x"}})       # 06:00 KST
        for t in ("07:05", "07:35", "08:00"):
            self.sync(f"{rd}T{t}:00+09:00")
        self.assertIn("failed", [w["kind"] for w in self.X.due_wakes(self.repo, datetime.fromisoformat(f"{rd}T08:05:00+09:00"))])
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:20:00+09:00")
        out = self.sync(f"{rd}T08:30:00+09:00")
        self.assertEqual(out[0]["receipts"][0]["status"], "committed")
        self.assertFalse(any(x.get("type") == "taint" for x in L.read_ledger(self.repo / "league", "external_pushes")))

    def test_transient_failure_retried_until_reveal_deadline_not_dropped(self):
        """운영자 결정(2026-11-08): 통신·서버 오류는 3회로 폐기하지 않고 공개 마감까지 재시도, 3회째 '처리 지연' 알림.
        풀리면 원래 push 시각으로 판정(08:30 마감 그대로)."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:18:00+09:00")
        sha = self.acts[-1]["after"]
        real_have = self.X._have
        with unittest.mock.patch.object(self.X, "_remote_ok", return_value=False), \
                unittest.mock.patch.object(self.X, "_have", side_effect=lambda e, x: False if x == sha else real_have(e, x)):
            for t in ("08:25", "08:35", "08:45", "09:00"):
                self.assertEqual([r["status"] for r in self.sync(f"{rd}T{t}:00+09:00")], ["retry"])
            ks = [w["kind"] for w in self.X.due_wakes(self.repo, datetime.fromisoformat(f"{rd}T09:05:00+09:00"))]
            self.assertIn("delay", ks); self.assertNotIn("missing", ks); self.assertNotIn("failed", ks)
        out = self.sync(f"{rd}T10:05:00+09:00")                                              # 통신 회복
        self.assertEqual(out[0]["receipts"][0]["status"], "committed")
        sub = L.read_ledger(self.repo / "league", "submissions")
        self.assertEqual([(x["status"], x["pushed_at"]) for x in sub], [("committed", f"{rd}T08:18:00+09:00")])
        self.assertFalse(any(x.get("type") == "taint" for x in L.read_ledger(self.repo / "league", "external_pushes")))

    def test_server_error_on_one_commit_is_transient(self):
        """재검수 M-1: 저장소엔 닿지만 그 커밋 받기가 서버 오류(5xx 등)로 실패하면 일시 오류 — 3회로 확정하지 않는다."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:18:00+09:00")
        sha = self.acts[-1]["after"]; real_have = self.X._have
        with unittest.mock.patch.object(self.X, "_fetch", return_value="error: RPC failed; HTTP 502 curl 22"), \
                unittest.mock.patch.object(self.X, "_have", side_effect=lambda e, x: False if x == sha else real_have(e, x)):
            for t in ("08:25", "08:35", "08:45", "09:00"):
                self.assertEqual([r["status"] for r in self.sync(f"{rd}T{t}:00+09:00")], ["retry"])
        self.assertEqual(self.sync(f"{rd}T10:05:00+09:00")[0]["receipts"][0]["status"], "committed")
        self.assertFalse(any(x.get("type") == "taint" for x in L.read_ledger(self.repo / "league", "external_pushes")))

    def test_pre_deadline_reminder_when_no_commitment(self):
        """11/9 재발 방지: 08:00·08:15에 지문 영수증이 없으면 마감 전 경고, 지문이 있으면 보내지 않음."""
        rd = "2026-11-10"
        ks = lambda t: [w["kind"] + ":" + w["key"] for w in self.X.due_wakes(self.repo, datetime.fromisoformat(f"{rd}T{t}:00+09:00"))]
        self.assertIn(f"remind:{rd}|0800", ks("08:02")); self.assertIn(f"remind:{rd}|0815", ks("08:16"))
        self.assertFalse([k for k in ks("08:29") if k.startswith("remind")])
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:05:00+09:00")
        self.sync(f"{rd}T08:10:00+09:00")
        self.assertFalse([k for k in ks("08:16") if k.startswith("remind")])

    def test_transient_failure_until_reveal_deadline_taints(self):
        """통신 오류가 공개 마감(12:00)까지 이어지면 그 라운드는 운영자 확인 대기."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:18:00+09:00")
        sha = self.acts[-1]["after"]; real_have = self.X._have
        with unittest.mock.patch.object(self.X, "_remote_ok", return_value=False), \
                unittest.mock.patch.object(self.X, "_have", side_effect=lambda e, x: False if x == sha else real_have(e, x)):
            for t in ("08:25", "08:35", "08:45", "11:05"):
                self.sync(f"{rd}T{t}:00+09:00")
            self.assertEqual([r["status"] for r in self.sync(f"{rd}T12:05:00+09:00")], ["error"])
        self.assertIn(("shushu", rd), self.X.tainted(L.read_ledger(self.repo / "league", "external_pushes")))

    def test_late_reveal_transient_retries_until_same_day_noon(self):
        """슈슈 검토 2026-11-09 #1: 08:30 뒤(09:00) push한 그날 원본이 통신 오류면 그날 12:00까지 재시도하고(다음 라운드까지 끌지 않음),
        3회째 그날 '처리 지연' 알림, 12:00에 그 라운드 운영자 확인 대기. 판정 시각은 원래 09:00."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:20:00+09:00")
        self.sync(f"{rd}T08:25:00+09:00")
        self.spush({f"submit/{rd}.csv": self.csv(rd), f"submit/{rd}-debate.md": "토론"}, f"{rd}T09:00:00+09:00")
        aid = self.acts[-1]["id"]; real = self.X._apply
        def flaky(main, ext, repo, act, *a, **k):
            if act["id"] == aid:
                raise self.X.TransientError("RPC failed; HTTP 502")
            return real(main, ext, repo, act, *a, **k)
        with unittest.mock.patch.object(self.X, "_apply", side_effect=flaky):
            for t in ("09:03", "09:05", "09:07"):
                self.assertEqual([r["status"] for r in self.sync(f"{rd}T{t}:00+09:00")], ["retry"])
            ks = [w["kind"] for w in self.X.due_wakes(self.repo, datetime.fromisoformat(f"{rd}T11:00:00+09:00"))]
            self.assertIn("delay", ks)
            self.assertEqual([r["status"] for r in self.sync(f"{rd}T12:00:00+09:00")], ["error"])
        xp = L.read_ledger(self.repo / "league", "external_pushes")
        self.assertIn(("shushu", rd), self.X.tainted(xp))
        self.assertTrue(all(x["pushed_at"] == f"{rd}T09:00:00+09:00" for x in xp if x.get("activity_id") == aid and x.get("type") in ("push", "push_error")))

    def test_unreadable_reveal_window_push_keeps_next_round_commitment_safe(self):
        """재검수 H1: 08:30~12:00 push를 통신 오류로 못 받으면(파일 모름) 그날 12:00에 그날 라운드를 확인 대기로 두되, 다음 라운드 지문이
        들어 있을 수 있으니 다음 라운드 12:00까지 계속 재시도하고 그 라운드도 확인 대기 — 뒤에 낸 다른 지문이 대신 접수되지 않는다."""
        r0, r1 = "2026-11-10", "2026-11-11"
        self.spush({f"submit/{r1}.sha256": self._sha_line(r1)}, f"{r0}T09:00:00+09:00")
        sha = self.acts[-1]["after"]; real_have = self.X._have
        with unittest.mock.patch.object(self.X, "_remote_ok", return_value=False), \
                unittest.mock.patch.object(self.X, "_have", side_effect=lambda e, x: False if x == sha else real_have(e, x)):
            for t in ("09:05", "09:10", "09:15"):
                self.sync(f"{r0}T{t}:00+09:00")
            self.assertIn("delay", [w["kind"] for w in self.X.due_wakes(self.repo, datetime.fromisoformat(f"{r0}T11:00:00+09:00"))])
            self.assertEqual([r["status"] for r in self.sync(f"{r0}T12:05:00+09:00")], ["retry"])        # 그날 12:00에 끊지 않음
            xp = L.read_ledger(self.repo / "league", "external_pushes")
            self.assertIn(("shushu", r0), self.X.tainted(xp)); self.assertNotIn(("shushu", r1), self.X.tainted(xp))
            self.spush({f"submit/{r1}.sha256": f"{self.sh.sha256(b'h2').hexdigest()}  {r1}.csv\n"}, f"{r0}T20:00:00+09:00")
            for t in (f"{r0}T20:05", f"{r1}T08:20", f"{r1}T08:40"):
                self.sync(f"{t}:00+09:00")
            self.assertEqual([r["status"] for r in self.sync(f"{r1}T12:05:00+09:00")][:1], ["error"])
        self.assertIn(("shushu", r1), self.X.tainted(L.read_ledger(self.repo / "league", "external_pushes")))
        self.sync(f"{r1}T12:10:00+09:00")
        self.assertEqual([x for x in L.read_ledger(self.repo / "league", "submissions") if x["status"] == "committed"], [])

    def test_untaint_reopens_push_failed_by_transient_error(self):
        """슈슈 검토 2026-11-09 #2: 공개 마감까지 통신 오류로 확정된 push는 운영자 untaint 뒤 다음 동기화에서 원래 push 시각으로 다시 처리.
        다시 처리해도 같은 제출이 두 번 접수되지 않는다."""
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:18:00+09:00")
        sha = self.acts[-1]["after"]; real_have = self.X._have
        with unittest.mock.patch.object(self.X, "_remote_ok", return_value=False), \
                unittest.mock.patch.object(self.X, "_have", side_effect=lambda e, x: False if x == sha else real_have(e, x)):
            for t in ("08:25", "11:05", "12:05"):
                self.sync(f"{rd}T{t}:00+09:00")
        d = self.repo / "league"
        self.assertIn(("shushu", rd), self.X.tainted(L.read_ledger(d, "external_pushes")))
        self.assertEqual(self.sync(f"{rd}T12:10:00+09:00"), [])                       # 확인 대기 중에는 그대로
        for t_ in self.X.TEAMS:
            L.append(d, "external_pushes", {"repo": "o/shushu", "type": "untaint", "team": t_, "round": rd, "reason": "t"})
        out = self.sync(f"{rd}T12:15:00+09:00")
        self.assertEqual(out[0]["receipts"][0]["status"], "committed")
        self.sync(f"{rd}T12:20:00+09:00")
        sub = [x for x in L.read_ledger(d, "submissions") if x["status"] == "committed"]
        self.assertEqual([x["pushed_at"] for x in sub], [f"{rd}T08:18:00+09:00"])

    def test_untaint_reopens_sealed_reveal_release_failed_by_transient_error(self):
        """슈슈 재검토 2026-11-09 #1: 봉인 원본 보류 해제가 공개 마감까지 통신 오류로 확정돼도, 운영자 해제 뒤 원래 push 시각으로 한 번 복구."""
        rd = "2026-11-10"; d = self.repo / "league"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd), f"submit/{rd}.csv": self.csv(rd), f"submit/{rd}-debate.md": "토론"}, f"{rd}T08:15:00+09:00")
        self.assertEqual(self.sync(f"{rd}T08:20:00+09:00")[0]["receipts"][0]["status"], "committed")
        real = self.X._restore_held
        def flaky(ext, act, units):
            if any(u["kind"] == "reveal" for u in units):
                raise self.X.TransientError("timeout")
            return real(ext, act, units)
        with unittest.mock.patch.object(self.X, "_restore_held", side_effect=flaky):
            for t in ("08:31", "11:05", "12:05"):
                self.sync(f"{rd}T{t}:00+09:00")
        self.assertIn(("shushu", rd), self.X.tainted(L.read_ledger(d, "external_pushes")))
        self.assertEqual([x for x in L.read_ledger(d, "submissions") if x["status"] == "accepted"], [])
        for t_ in self.X.TEAMS:
            L.append(d, "external_pushes", {"repo": "o/shushu", "type": "untaint", "team": t_, "round": rd, "reason": "t"})
        self.sync(f"{rd}T12:10:00+09:00"); self.sync(f"{rd}T12:15:00+09:00")
        acc = [x for x in L.read_ledger(d, "submissions") if x["status"] == "accepted"]
        self.assertEqual(len(acc), 1); self.assertEqual(acc[0]["commitment_pushed_at"], f"{rd}T08:15:00+09:00")

    def test_reopen_follows_latest_final_state(self):
        """슈슈 재검토 2026-11-09 #2·#3: 다시 연 처리가 통신 오류가 아닌 오류로 확정되면 예전 해제로 다시 열리지 않는다.
        라운드가 없는 예전 형식 기록은 같은 처리가 남긴 확인 대기 라운드로 판별해 해제 뒤 다시 연다."""
        rd = "2026-11-10"
        err = lambda **k: {"type": "push", "activity_id": 1, "status": "error", "pushed_at": f"{rd}T08:18:00+09:00", **k}
        unt = {"type": "untaint", "team": "shushu", "round": rd}
        R = self.X._reopened
        self.assertEqual(R([err(transient=True, round=rd), unt]), {1})
        self.assertEqual(R([err(transient=True, round=rd), unt, err(transient=False, round=rd)]), set())
        self.assertEqual(R([err(transient=True, round=rd), unt, {"type": "push", "activity_id": 1, "status": "processed"}]), set())
        legacy = [err(transient=True), {"type": "taint", "team": "shushu", "round": rd, "activity_id": 1}, unt]
        self.assertEqual(R(legacy), {1})
        self.assertEqual(R(legacy[:1] + [unt], L.load_config(self.repo / "league")), {1})       # 확인 대기 기록도 없으면 push 시각 기준 라운드
        rel = {"type": "release", "held_id": "1#0", "activity_id": 1, "status": "error", "transient": True, "round": rd}
        self.assertEqual(R([rel, unt]), {"1#0"})
        self.assertEqual(R([{**rel, "transient": False}, unt]), set())
        self.assertEqual(R([{"type": "release", "held_id": "1#0", "activity_id": 1}, unt]), set())   # 성공한 해제는 다시 열지 않음

    def test_reopen_matches_untaint_team(self):
        """주간 점검 2026-11-15 L3: 연습만 확인 대기를 풀었을 때 실전 push가 다시 열리지 않는다(팀까지 맞춤)."""
        rd = "2026-11-10"; R = self.X._reopened
        err = {"type": "push", "activity_id": 7, "status": "error", "transient": True, "round": rd}
        taint = lambda t: {"type": "taint", "team": t, "round": rd, "activity_id": 7, "s_after": "a" * 40}
        unt = lambda t: {"type": "untaint", "team": t, "round": rd}
        self.assertEqual(R([err, taint("shushu"), unt("sandbox-shushu")]), set())
        self.assertEqual(R([err, taint("shushu"), unt("shushu")]), {7})
        self.assertEqual(R([err, unt("sandbox-shushu")]), {7})                              # 확인 대기 기록이 없으면 라운드만으로

    def test_avatar_webp_imported_once_and_checked(self):
        """운영자 승인 2026-11-16: 슈슈 팀이 avatars/<이름>.webp를 push하면 게임 화면 그림으로 — 명단 이름·webp·크기 검사, 덮어쓰기 없음, 영수증과 무관."""
        av = self.repo / "league" / "play" / "av"
        names = self.X.avatar_names(self.repo)
        name = next(n for n in sorted(names) if not (av / f"{n}.webp").exists()) if any(not (av / f"{n}.webp").exists() for n in names) else None
        if name is None:                                   # 시험용 명단에 그림 없는 캐릭터를 하나 만든다
            rp = self.repo / "league/agents/roster.json"; r = json.loads(rp.read_text())
            r["bench"].append({"id": "zz", "label": "시험형", "approved": True, "avatar": "zztest", "nickname": "시험"}); rp.write_text(json.dumps(r, ensure_ascii=False))
            name = "zztest"
        webp = lambda tag: b"RIFF" + (100).to_bytes(4, "little") + b"WEBPVP8X" + tag * 20
        self.assertIn(("avatar", name), [(w["kind"], w["key"]) for w in self.X.due_wakes(self.repo, datetime.fromisoformat("2026-11-16T14:00:00+09:00"))])
        p = self.work / "avatars"; p.mkdir(exist_ok=True)
        (p / f"{name}.webp").write_bytes(webp(b"a")); (p / "nobody.webp").write_bytes(webp(b"b")); (p / "fake.webp").write_bytes(b"not an image")
        self.g(self.work, "add", "."); self.g(self.work, "commit", "-qm", "av"); self.g(self.work, "push", "-q", "origin", "HEAD:main")
        after = self.g(self.work, "rev-parse", "HEAD")
        utc = datetime(2026, 11, 16, 5, 0, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.acts.append({"id": len(self.acts) + 1, "before": self.last, "after": after, "timestamp": utc, "activity_type": "push", "actor": {"login": "x"}}); self.last = after
        out = self.sync("2026-11-16T14:10:00+09:00")
        self.assertEqual((av / f"{name}.webp").read_bytes(), webp(b"a"))
        self.assertFalse((av / "nobody.webp").exists()); self.assertFalse((av / "fake.webp").exists())
        self.assertTrue(any("명단에 없는" in x for x in out[0]["problems"]))
        self.assertNotIn(("avatar", name), [(w["kind"], w["key"]) for w in self.X.due_wakes(self.repo, datetime.fromisoformat("2026-11-16T15:00:00+09:00"))])
        (p / f"{name}.webp").write_bytes(webp(b"c"))
        self.g(self.work, "add", "."); self.g(self.work, "commit", "-qm", "av2"); self.g(self.work, "push", "-q", "origin", "HEAD:main")
        after = self.g(self.work, "rev-parse", "HEAD")
        utc = datetime(2026, 11, 16, 5, 30, tzinfo=timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        self.acts.append({"id": len(self.acts) + 1, "before": self.last, "after": after, "timestamp": utc, "activity_type": "push", "actor": {"login": "x"}}); self.last = after
        self.sync("2026-11-16T14:40:00+09:00")
        self.assertEqual((av / f"{name}.webp").read_bytes(), webp(b"a"))                                  # 덮어쓰지 않음

    def test_retaint_after_untaint_is_honored(self):
        """원장 순서: 확인 대기를 푼 뒤 같은 라운드가 다시 확인 대기가 되면 다시 묶인다."""
        rd = "2026-11-10"; rec = lambda ty: {"type": ty, "team": "shushu", "round": rd}
        self.assertIn(("shushu", rd), self.X.tainted([rec("taint"), rec("untaint"), rec("taint")]))
        self.assertNotIn(("shushu", rd), self.X.tainted([rec("taint"), rec("untaint")]))

    def test_base_commit_timeout_is_transient(self):
        """슈슈 검토 2026-11-09 #3: 비교 기준(before) 커밋을 시간 초과로 못 받으면 일시 오류(공개 마감까지 재시도). 서버가 '없음'이라고 답하면 확정 오류."""
        self.g(self.ext, "fetch", "-q", "origin", "main"); self.g(self.ext, "checkout", "-q", "FETCH_HEAD")
        head = self.g(self.ext, "rev-parse", "HEAD")                            # after = 기본 브랜치 끝, before = 받을 수 없는 커밋
        with unittest.mock.patch.object(self.X, "_fetch", return_value="timeout"):
            with self.assertRaises(self.X.TransientError):
                self.X._changed(self.ext, "d" * 40, head, [], first=False)
        with unittest.mock.patch.object(self.X, "_fetch", return_value="fatal: couldn't find remote ref"), \
                unittest.mock.patch.object(self.X, "_remote_ok", return_value=True):
            with self.assertRaises(RuntimeError) as cm:
                self.X._changed(self.ext, "d" * 40, head, [], first=False)
            self.assertNotIsInstance(cm.exception, self.X.TransientError)

    def test_deleted_branch_kept_by_tag_cannot_be_picked(self):
        """5차 검수 S1: 브랜치를 마감 전에 지우고 태그로 커밋을 살려 둔 뒤 마감 뒤 '받을 수 있음/없음'을 골라도
        두 경우 모두 첫 지문만 인정되거나 확인 대기 — 뒤 지문 H2가 접수되는 길이 없다."""
        rd = "2026-11-10"
        for keep in (True, False):
            self.setUp()
            self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:29:00+09:00")
            a_after = self.acts[-1]["after"]; self.acts[-1]["ref"] = "refs/heads/a"
            self.acts.append({"id": 90, "before": a_after, "after": "0" * 40, "timestamp": "2026-11-09T23:29:30Z",
                              "activity_type": "branch_deletion", "ref": "refs/heads/a", "actor": {"login": "c"}})
            self.spush({f"submit/{rd}.sha256": f"{self.sh.sha256(b'h2').hexdigest()}  {rd}.csv\n"}, f"{rd}T08:29:20+09:00")
            if not keep:
                self.acts[0]["after"] = "e" * 40                                  # 태그를 지워 받을 수 없게 함
            for t in ("08:40", "08:50", "09:00"):
                self.sync(f"{rd}T{t}:00+09:00")
            got = [x["committed_sha256"] for x in L.read_ledger(self.repo / "league", "submissions") if x["status"] == "committed"]
            self.assertNotIn(self.sh.sha256(b"h2").hexdigest(), got)

    def test_taint_wake_tells_to_reveal_anyway(self):
        rd = "2026-11-10"
        L.append(self.repo / "league", "external_pushes", {"repo": "o/shushu", "type": "taint", "team": "shushu", "round": rd, "reason": "t"})
        posted = []
        w = self.X.wake(self.repo, "o/shushu", "t", now=datetime.fromisoformat(f"{rd}T08:41:00+09:00"), post=lambda b: posted.append(b) or "u")
        self.assertEqual([x["kind"] for x in w], ["taint"]); self.assertIn("12:00 전에", posted[0])

    def test_sealed_commit_and_reveal_in_one_push(self):
        """지문과 원본을 08:30 전 한 번에 비공개 저장소에 push: 지문은 바로 committed, 원본은 마감 뒤 자동 accepted(봉인 보관)."""
        rd = "2026-11-10"; body = self.csv(rd)
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd), f"submit/{rd}.csv": body, f"submit/{rd}-debate.md": "토론"}, f"{rd}T08:15:00+09:00")
        out = self.sync(f"{rd}T08:20:00+09:00")
        self.assertEqual(out[0]["receipts"][0]["status"], "committed")
        self.assertFalse((self.repo / "league/imports/shushu" / f"{rd}.csv").exists())          # 마감 전에는 메인에 없음
        out = self.sync(f"{rd}T08:31:00+09:00")
        r = [x for o in out for x in o["receipts"]]
        self.assertEqual([x["status"] for x in r], ["accepted"])
        sub = [x for x in L.read_ledger(self.repo / "league", "submissions") if x["status"] == "accepted"][0]
        self.assertTrue(sub["sealed"]); self.assertNotIn("early_reveal", sub)
        self.assertEqual(sub["commitment_pushed_at"], f"{rd}T08:15:00+09:00")

    def test_mirror_push_not_recorded(self):
        """메인이 보낸 사본(from-league/) push는 처리하지 않고 'mirror'로 한 번만 기록한다(전체 검수 B-1: 나중에 강제 push로
        받을 수 없게 돼도 마감 전 push 오류로 라운드를 묶지 않게). 그 기록은 사본에 싣지 않아 사본·기록이 되풀이되지 않는다."""
        self.spush({"from-league/README.md": "copy"}, "2026-11-10T08:00:00+09:00")
        self.assertEqual(self.sync("2026-11-10T08:05:00+09:00"), [])
        recs = L.read_ledger(self.repo / "league", "external_pushes")
        self.assertEqual([(r["type"], r["status"]) for r in recs], [("push", "mirror")])
        self.assertEqual(self.sync("2026-11-10T08:15:00+09:00"), [])
        self.assertEqual(len(L.read_ledger(self.repo / "league", "external_pushes")), 1)          # 다시 비교·기록하지 않음
        import shushu_sync as S, tempfile
        with tempfile.TemporaryDirectory() as tmp:
            S.mirror(self.repo, Path(tmp))
            self.assertEqual((Path(tmp) / "from-league" / "sync-log.jsonl").read_text(), "")

    def test_unfetchable_mirror_commit_noted_in_same_run_is_skipped(self):
        """재검수 B-B: 같은 실행에서 기록한 사본 커밋은 뒤에 받을 수 없게 돼도 오류·확인 대기로 보지 않는다."""
        ghost = "ab" * 20
        L.append(self.repo / "league", "external_pushes", {"repo": "o/shushu", "type": "mirror_commit", "status": "mirror", "s_after": ghost})
        self.acts.append({"id": 99, "before": self.last, "after": ghost, "timestamp": "2026-11-09T23:00:00Z", "ref": "refs/heads/main",
                          "activity_type": "force_push", "actor": {"login": "bot"}})
        self.assertEqual(self.sync("2026-11-10T08:40:00+09:00"), [])
        self.assertEqual([r["type"] for r in L.read_ledger(self.repo / "league", "external_pushes")], ["mirror_commit"])

    def test_mirror_has_no_prices(self):
        """사본에는 원 가격이 든 원장(prices·scores·corporate_actions·picks)과 가격 포함 공통 자료가 없다."""
        import tempfile as T
        ext = Path(T.mkdtemp())
        wrote = self.X.mirror(ROOT, ext, today=date(2026, 11, 7))
        bad = [f for f in wrote if re.search(r"ledger/(prices|scores|corporate_actions|picks|price_checks|corrections)\.jsonl$|with-prices", f)]
        self.assertEqual(bad, [])
        mp = ext / "from-league" / "league" / "ledger" / "picks.jsonl"          # 슈슈 자기 종목 최소 목록만(관망 dry-run용)
        rows = [json.loads(l) for l in mp.read_text().splitlines() if l.strip()]
        self.assertTrue(all(r["team"] == "shushu" and set(r) <= {"pick_id", "team", "agent_id", "market", "round_date", "ticker"} for r in rows))
        self.assertTrue((ext / "from-league" / "receipts-shushu.jsonl").exists())
        cfg = (ext / "from-league" / "league" / "config.json").read_text()
        self.assertNotIn("provider_verified", cfg); self.assertNotRegex(cfg, r"\b[A-Z]{1,5} \d+\.\d{2}\b")
        for f in (ext / "from-league").rglob("*"):
            if f.is_file() and "tools" not in f.parts:
                self.assertIsNone(self.X.PRICE_TEXT.search(f.read_text(errors="replace")), str(f))
        self.assertTrue((ext / "from-league" / "tools" / "league.py").exists())


class MirrorWatchDryRun(unittest.TestCase):
    """주간 개선 점검 2026-11-22 H1: 사본으로 돌리는 슈슈 dry-run도 이번 주 앞선 실제 종목을 센다."""
    def test_mirror_dry_run_counts_own_real_picks(self):
        import tempfile as T, shushu_sync as X
        main = Path(T.mkdtemp()); d = main / "league"; shutil.copytree(new_league(), d)
        shutil.copytree(ROOT / "league" / "imports" / "shushu", d / "imports" / "shushu",
                        ignore=shutil.ignore_patterns("*.csv", "*.sha256", "*.md"))
        enable_v22(d / "config.json")
        cfg = L.load_config(d)
        for day in ("23", "24", "25"):
            L.append(d, "picks", L.make_pick("shushu", "s1", 1, f"2026-11-{day}", "KR", "005930", "삼성전자",
                                             f"2026-11-{day}T08:00:00+09:00", "근거", ["위험"], [{"url": "x", "as_of": "2026-11-20"}], cfg))
        L.append(d, "picks", L.make_pick("claude", "buffett", 1, "2026-11-23", "KR", "005930", "삼성전자",
                                         "2026-11-23T08:00:00+09:00", "근거", ["위험"], [{"url": "x", "as_of": "2026-11-20"}], cfg))
        ext = Path(T.mkdtemp()); X.mirror(main, ext, today=date(2026, 11, 26))
        md = ext / "from-league" / "league"
        rows = L.read_ledger(md, "picks")
        self.assertEqual({r["team"] for r in rows}, {"shushu"})                 # 로로 종목은 싣지 않음
        self.assertTrue(all("rationale" not in r for r in rows))
        rec = L.make_pick("shushu", "s1", 1, "2026-11-26", "KR", "WATCH", "관망", "2026-11-26T08:00:00+09:00",
                          "근거", [], [], L.load_config(md))
        errs = L.validate_pick(rec, md, L.load_config(md), L.read_ledger(md, "picks"))
        self.assertFalse([e for e in errs if "관망 불가" in e])                  # 앞선 실제 3건 + 남은 1일 ≥ 2


class SealedSubmission(unittest.TestCase):
    """슈슈 검수(2026-11-07 sealed-submission-review) 재시험: 봉인 판정은 파일마다(원래 push 시각 vs 그 파일 라운드 마감)."""
    RD = "2026-11-10"
    setUp = ShushuRepoSync.setUp
    spush, sync, csv, _sha_line = ShushuRepoSync.spush, ShushuRepoSync.sync, ShushuRepoSync.csv, ShushuRepoSync._sha_line
    set_wake_round = ShushuRepoSync.set_wake_round

    def _sub(self, path_end, status="accepted"):
        return [x for x in L.read_ledger(self.repo / "league", "submissions") + L.read_ledger(self.repo / "league" / "sandbox", "submissions")
                if x["path"].endswith(path_end) and x["status"] == status]

    def _one_push(self, at):
        rd = self.RD
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd), f"submit/{rd}.csv": self.csv(rd), f"submit/{rd}-debate.md": "토론"}, f"{rd}T{at}+09:00")

    def test_first_sync_before_deadline(self):
        self._one_push("08:18:00"); self.sync(f"{self.RD}T08:21:00+09:00"); self.sync(f"{self.RD}T08:31:00+09:00")
        a = self._sub(f"{self.RD}.csv")[0]; self.assertTrue(a.get("sealed")); self.assertNotIn("early_reveal", a)

    def test_first_sync_after_deadline(self):
        """버그 재현 사례: 08:20 push가 2분 대기로 08:31 동기화에서 처음 발견돼도 봉인."""
        self._one_push("08:20:00")
        self.assertEqual(self.sync(f"{self.RD}T08:21:00+09:00"), [])                       # 2분 대기
        self.sync(f"{self.RD}T08:31:00+09:00")
        a = self._sub(f"{self.RD}.csv")[0]; self.assertTrue(a.get("sealed")); self.assertNotIn("early_reveal", a)

    def test_first_sync_exactly_at_deadline(self):
        self._one_push("08:20:00")
        out = self.sync(f"{self.RD}T08:30:00+09:00")
        self.assertEqual(len(out[0]["held_files"]), 2)                                     # 정각에는 아직 보류
        self.sync(f"{self.RD}T08:31:00+09:00")
        self.assertTrue(self._sub(f"{self.RD}.csv")[0].get("sealed"))

    def test_separate_pushes_before_deadline(self):
        rd = self.RD
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:10:00+09:00")
        self.spush({f"submit/{rd}.csv": self.csv(rd)}, f"{rd}T08:22:00+09:00")
        self.sync(f"{rd}T08:40:00+09:00")
        self.assertTrue(self._sub(f"{rd}.csv")[0].get("sealed"))

    def test_mixed_rounds_flagged_per_file(self):
        """한 push에 오늘(11/10) 원본과 연습 다음 날(11/11) 원본: 파일마다 자기 라운드 마감으로 판정."""
        rd, nx = self.RD, "2026-11-11"
        nbody = self.csv(nx).replace(f"{nx}T07:50:00", f"{rd}T08:00:00")                    # 다음 날 원본을 전날 확정
        nsha = f"{self.sh.sha256(nbody.encode()).hexdigest()}  {nx}.csv\n"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd), f"submit/{rd}.csv": self.csv(rd),
                    f"practice/{nx}.sha256": nsha, f"practice/{nx}.csv": nbody}, f"{rd}T08:20:00+09:00")
        self.sync(f"{rd}T08:31:00+09:00")
        self.assertTrue(self._sub(f"shushu/{rd}.csv")[0].get("sealed"))
        self.assertEqual(self._sub(f"sandbox-shushu/{nx}.csv"), [])                         # 11/11 원본은 아직 보류
        self.sync(f"{nx}T08:31:00+09:00")
        b = self._sub(f"sandbox-shushu/{nx}.csv")[0]; self.assertTrue(b.get("sealed")); self.assertNotIn("early_reveal", b)

    def test_repeated_sync_no_duplicates(self):
        self._one_push("08:15:00")
        for t in ("08:20", "08:31", "08:40", "09:00"):
            self.sync(f"{self.RD}T{t}:00+09:00")
        self.assertEqual(len(self._sub(f"{self.RD}.csv")), 1)
        self.assertEqual(len(self._sub(f"{self.RD}.sha256", "committed")), 1)

    def test_post_deadline_reveal_is_neither_sealed_nor_early(self):
        rd = self.RD
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:10:00+09:00")
        self.spush({f"submit/{rd}.csv": self.csv(rd)}, f"{rd}T08:40:00+09:00")
        self.sync(f"{rd}T08:50:00+09:00")
        a = self._sub(f"{rd}.csv")[0]; self.assertNotIn("sealed", a); self.assertNotIn("early_reveal", a)

    def test_true_early_reveal_on_main_path_still_flagged(self):
        """메인 저장소에 마감 전 원본을 바로 올린 경우(운영자 경로)는 여전히 '마감 전 공개'."""
        rd = self.RD
        r = CommitReveal._push_files(self, {f"{rd}.csv": self.csv(rd)}, f"{rd}T08:10:00+09:00")[0]
        self.assertEqual(r["status"], "accepted"); self.assertTrue(r.get("early_reveal")); self.assertNotIn("sealed", r)

    def test_debate_frozen_after_acceptance(self):
        rd = self.RD
        self._one_push("08:15:00"); self.sync(f"{rd}T08:20:00+09:00"); self.sync(f"{rd}T08:31:00+09:00")
        dpath = self.repo / "league/imports/shushu" / f"{rd}-debate.md"
        self.assertEqual(dpath.read_text(), "토론")
        self.spush({f"submit/{rd}-debate.md": "고친 토론"}, f"{rd}T09:00:00+09:00")
        out = self.sync(f"{rd}T09:05:00+09:00")
        self.assertIn("덮어쓰지 않음", out[0]["note"]); self.assertEqual(dpath.read_text(), "토론")
        self.spush({f"submit/{rd}-debate.md": "토론", "README.md": "x2"}, f"{rd}T09:10:00+09:00")   # 같은 내용 재전송
        self.sync(f"{rd}T09:15:00+09:00"); self.assertEqual(dpath.read_text(), "토론")

    def test_debate_before_csv_then_frozen(self):
        """토론이 원본보다 먼저 처리되면 원본 접수 전까지는 갱신, 접수 뒤에는 고정."""
        rd = self.RD
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:10:00+09:00")
        self.spush({f"submit/{rd}-debate.md": "초안"}, f"{rd}T08:35:00+09:00")
        self.sync(f"{rd}T08:40:00+09:00")
        self.spush({f"submit/{rd}-debate.md": "최종", f"submit/{rd}.csv": self.csv(rd)}, f"{rd}T08:45:00+09:00")
        self.sync(f"{rd}T08:50:00+09:00")
        dpath = self.repo / "league/imports/shushu" / f"{rd}-debate.md"
        self.assertEqual(dpath.read_text(), "최종"); self.assertEqual(len(self._sub(f"{rd}.csv")), 1)
        self.spush({f"submit/{rd}-debate.md": "나중"}, f"{rd}T09:30:00+09:00"); self.sync(f"{rd}T09:40:00+09:00")
        self.assertEqual(dpath.read_text(), "최종")


class HolidaySnapshotMirror(unittest.TestCase):
    """슈슈 시험 ①: 휴장 시장 표시("open": false)가 든 공통 자료가 가격으로 오인돼 사본에서 빠지지 않는다."""
    def test_holiday_snapshot_mirrored(self):
        import shushu_sync as X
        self.assertIsNone(X.NO_PRICE.search('{"markets": {"US": {"open": false, "note": "휴장"}}}'))
        self.assertIsNotNone(X.NO_PRICE.search('{"open": 101.5}')); self.assertIsNotNone(X.NO_PRICE.search('{"close":"95.73"}'))
        main = Path(tempfile.mkdtemp())
        shutil.copytree(L.ROOT / "tools", main / "tools"); (main / "league").mkdir()
        shutil.copy(L.ROOT / "league" / "config.json", main / "league" / "config.json")
        shutil.copytree(L.ROOT / "league" / "agents", main / "league" / "agents")
        r = main / "league" / "rounds" / "2026-11-26"; r.mkdir(parents=True)              # 11/26: 미국 휴장(추수감사절)
        snap, body = L.snapshot(L.ROOT / "league", date(2026, 11, 26), "price-free", now="2026-11-26T06:50:00+09:00")
        self.assertIn('"open": false', body.replace('"open":false', '"open": false'))
        (r / "snapshot.json").write_text(body); (r / "snapshot.json.sha256").write_text("x  snapshot.json\n")
        ext = Path(tempfile.mkdtemp())
        wrote = X.mirror(main, ext, today=date(2026, 11, 26))
        self.assertIn("league/rounds/2026-11-26/snapshot.json", wrote)
        self.assertEqual((ext / "from-league/league/rounds/2026-11-26/snapshot.json").read_text(), body)
        self.assertNotIn("snapshot", (ext / "from-league" / "skipped.txt").read_text())


class LinesWithoutLedger(unittest.TestCase):
    """슈슈 요청: 원장 없이(전용 저장소 사본) 접수 종목 목록으로 대사 검사 + 오류 조건."""
    def setUp(self):
        import dashboard_data as D
        self.D = D
        self.tmp = Path(tempfile.mkdtemp())
        self.idx = self.tmp / "shushu-picks.json"
        rcpt = {"receipt_commit": "abc1234", "receipt_pushed_at": "2026-11-09T08:20:00+09:00"}
        self.idx.write_text(json.dumps([
            {"pick_id": "2026-11-09-shushu-s1-KR", "team": "shushu", "round_date": "2026-11-09", **rcpt},
            {"pick_id": "2026-11-09-shushu-s1-US", "team": "shushu", "round_date": "2026-11-09", **rcpt},
            {"pick_id": "2026-11-09-sandbox-shushu-s1-KR", "team": "sandbox-shushu", "round_date": "2026-11-09", **rcpt},
            {"pick_id": "2026-11-12-shushu-s1-KR", "team": "shushu", "round_date": "2026-11-12"}]))     # 접수 영수증 없음
        self.after = datetime.fromisoformat("2026-11-09T09:00:00+09:00")

    def check(self, lines, name="2026-11-09-shushu.json", now=None):
        f = self.tmp / name; f.write_text(json.dumps(lines, ensure_ascii=False))
        return self.D.check_lines(f, L.ROOT / "league", now or self.after, index=self.idx)

    def test_pass(self):
        self.assertEqual(self.check({"2026-11-09-shushu-s1-KR": "튼튼한 회사야.", "2026-11-09-shushu-s1-US": "꾸준히 크는 중."}), [])

    def test_error_conditions(self):
        e = self.check({"2026-11-09-shushu-s1-KR": "괜찮아."})
        self.assertTrue(any("한 줄 이유가 없는 종목" in x for x in e))                              # 빠진 종목
        e = self.check({"2026-11-09-claude-buffett-KR": "남의 종목", "2026-11-09-shushu-s1-KR": "a", "2026-11-09-shushu-s1-US": "b"})
        self.assertTrue(any("이 라운드·이 팀의 종목이 아님" in x for x in e))                       # 다른 팀 pick_id
        e = self.check({"2026-11-09-shushu-s1-KR": "종가 7만원 돌파", "2026-11-09-shushu-s1-US": "b"})
        self.assertTrue(any("가격처럼" in x for x in e))                                          # 가격 표현
        e = self.check({"2026-11-09-shushu-s1-KR": "a", "2026-11-09-shushu-s1-US": "b"}, now=datetime.fromisoformat("2026-11-09T08:00:00+09:00"))
        self.assertTrue(any("마감" in x for x in e))                                              # 마감 전
        e = self.check({"2026-11-10-shushu-s1-KR": "a"}, name="2026-11-10-shushu.json")
        self.assertTrue(any("종목이 없음" in x for x in e))                                        # 목록에 그 라운드 없음
        self.idx.write_text("{깨진 JSON")
        self.assertTrue(any("목록을 읽지 못함" in x for x in self.check({"x": "y"})))               # 목록 파일 오류

    def test_unreceipted_picks_fail(self):
        """슈슈 시험 ②: accepted 영수증이 없는 종목은 목록에 있어도 대사 검사를 통과하지 못한다."""
        e = self.check({"2026-11-12-shushu-s1-KR": "아무 말"}, name="2026-11-12-shushu.json",
                       now=datetime.fromisoformat("2026-11-12T09:00:00+09:00"))
        self.assertTrue(any("종목이 없음" in x for x in e)); self.assertTrue(any("이 라운드·이 팀의 종목이 아님" in x for x in e))

    def test_index_from_ledger_has_no_prices_or_other_team(self):
        t = MarketLeagues(); d = t._league(); t._fill(d)
        self.assertEqual(self.D.picks_index(d), [])                                    # 영수증 없이 원장에만 있는 종목은 제외
        for rd in ("2026-11-09", "2026-11-10"):
            L.append(d, "submissions", {"team": "shushu", "round_date": rd, "status": "accepted", "commit": "c" * 40,
                                        "pushed_at": f"{rd}T08:20:00+09:00", "path": f"league/imports/shushu/{rd}.csv"})
        rows = self.D.picks_index(d)
        self.assertEqual({r["round_date"] for r in rows}, {"2026-11-09", "2026-11-10"})
        self.assertTrue(rows); self.assertEqual({r["team"] for r in rows}, {"shushu"})
        self.assertNotRegex(json.dumps(rows), r'"(rationale|close|base_close|ticker|name)"')


class AgentsV2(unittest.TestCase):
    def test_current_guidelines_match_roster_version(self):
        """현재 지침 파일 = 명단 버전의 보관본(다음 버전이 와도 그대로 유효)."""
        r = {a["id"]: a for a in json.loads((ROOT / "league/agents/roster.json").read_text())["claude"]}
        for aid in ("buffett", "lynch", "dalio", "wood", "burry"):
            cur, arch = L.guideline_paths(aid, int(r[aid]["version"]))
            self.assertEqual(cur.read_text(), arch.read_text(), aid)

    def test_v2_guideline_content_and_rounds(self):
        r = {a["id"]: a for a in json.loads((ROOT / "league/agents/roster.json").read_text())["claude"]}
        for aid in ("buffett", "lynch", "dalio", "wood", "burry"):
            txt = L.guideline_paths(aid, 2)[1].read_text()
            self.assertIn("평가 세션 종가 = 라운드 당일 종가", txt); self.assertNotIn("내일 종가", txt)
            self.assertIn("0~1 소수", txt)
            self.assertEqual((L.version_for_round(r[aid], "2026-11-06"), L.version_for_round(r[aid], "2026-11-09")), (1, 2))

    def test_real_roster_accepts_v2_csv_on_first_round(self):
        """실제 명단: 11/9 CSV는 agent_version 2만 통과, 1은 거부."""
        d = Path(tempfile.mkdtemp()); (d / "ledger").mkdir(); (d / "agents").mkdir()
        for f in ("config.json", "universe.json"):
            shutil.copy(ROOT / "league" / f, d / f)
        shutil.copy(ROOT / "league/agents/roster.json", d / "agents/roster.json")
        cfg = L.load_config(d)
        mk = lambda v: L.make_pick("claude", "buffett", v, "2026-11-09", "KR", "005930", "005930", "2026-11-09T08:00:00+09:00", "근거", ["위험"], [{"url": "x", "as_of": "2026-11-06"}], cfg)
        self.assertEqual(L.validate_pick(mk(2), d, cfg, []), [])
        self.assertTrue(any("버전 불일치" in e for e in L.validate_pick(mk(1), d, cfg, [])))

class V2ReviewFixes(unittest.TestCase):
    """독립 검토(11/8): 라운드 날짜 기준 지침 확인·현황판 버전·주간 표 버전."""
    def test_guideline_check_before_switch_is_not_yet(self):
        d = Path(tempfile.mkdtemp()); (d / "ledger").mkdir(); (d / "agents").mkdir()
        for f in ("config.json", "universe.json"):
            shutil.copy(ROOT / "league" / f, d / f)
        shutil.copy(ROOT / "league/agents/roster.json", d / "agents/roster.json")
        r = self._pin_v2(d)
        before = {x["agent_id"]: x for x in L.guideline_check(d, date(2026, 11, 6), root=r, register=True)}
        self.assertEqual((before["buffett"]["status"], before["buffett"]["version"]), ("not_yet", 1))
        self.assertFalse(any(g["version"] == 2 for g in L.read_ledger(d, "guidelines")))
        on = {x["agent_id"]: x for x in L.guideline_check(d, date(2026, 11, 9), root=r, register=False)}
        self.assertEqual((on["buffett"]["status"], on["buffett"]["version"]), ("new_version", 2))

    def _tmp(self):
        d = Path(tempfile.mkdtemp()); (d / "ledger").mkdir(); (d / "agents").mkdir()
        for f in ("config.json", "universe.json"):
            shutil.copy(ROOT / "league" / f, d / f)
        shutil.copy(ROOT / "league/agents/roster.json", d / "agents/roster.json")
        return d, self._pin_v2(d)

    def _pin_v2(self, d):
        """11/6~11/12 시점 시험: 명단·현재 지침을 v2 시점으로 고정한다(뒤에 v3 이상이 승인돼도 그대로 유효)."""
        r = Path(tempfile.mkdtemp())
        shutil.copytree(ROOT / ".claude/agents", r / ".claude/agents"); shutil.copytree(ROOT / "league/agents/claude", r / "league/agents/claude")
        ro = json.loads((d / "agents/roster.json").read_text())
        for a in ro["claude"]:
            if int(a.get("version", 1)) > 2:
                a["version"] = 2; a["versions"] = [v for v in a.get("versions", []) if v["version"] <= 2]
                for f in (r / "league/agents/claude" / a["id"]).glob("v*.md"):
                    if int(f.stem[1:]) > 2:
                        f.unlink()
                shutil.copy(r / "league/agents/claude" / a["id"] / "v2.md", r / ".claude/agents" / f"{a['id']}.md")
        (d / "agents/roster.json").write_text(json.dumps(ro, ensure_ascii=False))
        return r

    def test_not_yet_still_reports_missing_files(self):
        d, r = self._tmp()
        (r / ".claude/agents/buffett.md").unlink(); (r / "league/agents/claude/lynch/v2.md").unlink()
        res = {x["agent_id"]: x["status"] for x in L.guideline_check(d, date(2026, 11, 6), root=r, register=False)}
        self.assertEqual((res["buffett"], res["lynch"], res["dalio"]), ("missing", "missing", "not_yet"))

    def test_not_yet_checks_recorded_hash(self):
        d, r = self._tmp()
        L.guideline_check(d, date(2026, 11, 9), root=r, register=True)
        ro = json.loads((d / "agents/roster.json").read_text())
        for a in ro["claude"]:
            if a["id"] == "wood":
                a["version"] = 3; a["versions"] = a.get("versions", []) + [{"version": 3, "from_round": "2026-11-20"}]
        (d / "agents/roster.json").write_text(json.dumps(ro, ensure_ascii=False))
        v3 = (r / ".claude/agents/wood.md").read_text() + "v3\n"
        (r / ".claude/agents/wood.md").write_text(v3); (r / "league/agents/claude/wood/v3.md").write_text(v3)
        f2 = r / "league/agents/claude/wood/v2.md"; f2.write_text(f2.read_text() + "변조\n")
        res = {x["agent_id"]: x["status"] for x in L.guideline_check(d, date(2026, 11, 12), root=r, register=False)}
        self.assertEqual(res["wood"], "unapproved_edit")

    def test_registered_hash_mismatch_is_unapproved(self):
        d, r = self._tmp()
        L.guideline_check(d, date(2026, 11, 9), root=r, register=True)
        for f in (r / ".claude/agents/wood.md", r / "league/agents/claude/wood/v2.md"):
            f.write_text(f.read_text() + "추가 줄\n")
        res = {x["agent_id"]: x["status"] for x in L.guideline_check(d, date(2026, 11, 10), root=r, register=False)}
        self.assertEqual((res["wood"], res["buffett"]), ("unapproved_edit", "ok"))

    def test_dashboard_version_follows_build_time(self):
        import dashboard_data as D
        ver = lambda now: {(a["team"], a["agent_id"]): a["version"] for a in D.build(now)["agents"]}
        b, a = ver(datetime(2026, 11, 8, 12, 0, tzinfo=L.KST)), ver(datetime(2026, 11, 9, 9, 0, tzinfo=L.KST))
        self.assertEqual([v for k, v in b.items() if k[1] in ("value", "s1")], [1, 1])
        self.assertEqual([v for k, v in a.items() if k[1] in ("value", "s1")], [2, 2])


class PublicAlias(unittest.TestCase):
    """운영자 결정(2026-11-08): 공유 결과에는 실존 인물 이름이 없는 공개 별칭만. 원장·내부 ID는 그대로."""
    REAL = ("buffett", "lynch", "dalio", "wood", "burry")

    def test_bundle_and_site_have_no_real_names_and_stay_consistent(self):
        import dashboard_data as D
        b = D.bundle(datetime(2026, 11, 8, 20, 0, tzinfo=L.KST))
        txt = json.dumps(b, ensure_ascii=False)
        for n in self.REAL:
            self.assertNotIn(n, txt)
        ag = {(a["team"], a["agent_id"]) for a in b["agents"]}
        for p in b["picks"]:
            self.assertIn((p["team"], p["agent_id"]), ag)                      # 종목 ↔ 캐릭터 연결 유지
            self.assertIn(f"-{p['agent_id']}-{p['market']}", p["pick_id"])     # pick_id 와 agent_id 가 같은 별칭
        # 원장은 내부 ID 그대로(과거 성적 연결)
        self.assertTrue(any(p["agent_id"] == "buffett" for p in L.read_ledger(L.ROOT / "league" / "sandbox", "picks")))
        with tempfile.TemporaryDirectory() as tmp:
            L.build_site(L.ROOT / "league", Path(tmp) / "site", now=datetime(2026, 11, 8, 20, 0, tzinfo=L.KST))
            js = (Path(tmp) / "site" / "data" / "table.js").read_text()
            for n in self.REAL:
                self.assertNotIn(n, js)

    def test_loss_review_bundle_maps_alias_back(self):
        """별칭 묶음으로도 로로 복기 경로·pick_id가 내부 ID 기준으로 맞는다(원장 대조와 같은 대상)."""
        import dashboard_data as D, loss_review as LR
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "results.json"
            f.write_text(json.dumps(D.bundle(datetime(2026, 11, 8, 20, 0, tzinfo=L.KST)), ensure_ascii=False))
            rv = L.ROOT / "league" / "sandbox" / "reviews" / "losses"
            via_bundle = sorted(x["pick_id"] for x in LR.due_bundle(f, "로로", rv, "연습"))
            via_ledger = sorted(x["pick_id"] for x in LR.due(L.ROOT / "league" / "sandbox"))
            self.assertEqual(via_bundle, via_ledger)

    def test_alias_map_is_stable_and_distinct(self):
        cfg = L.load_config(L.ROOT / "league")
        m = cfg["public_alias"]["claude"]
        self.assertEqual(m, {"buffett": "value", "lynch": "garp", "dalio": "macro", "wood": "disrupt", "burry": "contra"})   # 바꾸면 과거 공개 기록과 끊긴다
        ids = {a["id"] for k, v in L.load_roster(L.ROOT / "league").items() if isinstance(v, list) for a in v if isinstance(a, dict) and "id" in a}
        self.assertFalse(set(m.values()) & ids)                                # 다른 에이전트 ID와 겹치지 않음
        self.assertEqual(len(set(m.values())), len(m))


class ShushuV2(unittest.TestCase):
    """슈슈 팀 시즌 전 v2(운영자 승인 2026-11-08): 지침 보관본·승인 원장·11/9 버전 검사."""
    def roster(self):
        r = json.loads((ROOT / "league/imports/shushu/roster.json").read_text())
        return r["members"] + r["bench"]

    def test_guideline_files_exist_and_match_approvals(self):
        appr = [json.loads(l) for l in (ROOT / "league/ledger/approvals.jsonl").read_text().splitlines() if l.strip()]
        for a in self.roster():
            for v in {a.get("version", 1)} | {x["version"] for x in a.get("versions", [])}:
                f = ROOT / f"league/imports/shushu/agents/{a['id']}/v{v}.md"
                self.assertTrue(f.exists(), f)
                if v > 1:
                    rec = [x for x in appr if x.get("type") == "guideline" and x.get("team") == "shushu" and x.get("agent_id") == a["id"] and x.get("version") == v]
                    self.assertTrue(rec, a["id"])
                    self.assertEqual(rec[-1]["guideline_sha256"], hashlib.sha256(f.read_bytes()).hexdigest(), a["id"])

    def test_versions_by_round(self):
        season = {f"s{i}" for i in range(1, 8)}            # 시즌 전 v2 승인 대상(운영자 승인 2026-11-08). 뒤에 들어온 대기 후보는 제외
        roster = {a["id"]: a for a in self.roster()}
        self.assertTrue(season <= set(roster), season - set(roster))
        for a in (roster[i] for i in sorted(season)):
            self.assertEqual((L.version_for_round(a, "2026-11-08"), L.version_for_round(a, "2026-11-09")), (1, 2), a["id"])

    def test_real_roster_accepts_v2_csv_on_first_round(self):
        d = Path(tempfile.mkdtemp()); (d / "ledger").mkdir(); (d / "agents").mkdir(); (d / "imports" / "shushu").mkdir(parents=True)
        for f in ("config.json", "universe.json"):
            shutil.copy(ROOT / "league" / f, d / f)
        shutil.copy(ROOT / "league/agents/roster.json", d / "agents/roster.json")
        shutil.copy(ROOT / "league/imports/shushu/roster.json", d / "imports/shushu/roster.json")
        cfg = L.load_config(d)
        mk = lambda v: L.make_pick("shushu", "s1", v, "2026-11-09", "KR", "005930", "005930", "2026-11-09T08:00:00+09:00", "근거", ["위험"], [{"url": "x", "as_of": "2026-11-06"}], cfg)
        self.assertEqual(L.validate_pick(mk(2), d, cfg, []), [])
        self.assertTrue(any("버전 불일치" in e for e in L.validate_pick(mk(1), d, cfg, [])))


class SimultaneousReveal(unittest.TestCase):
    """운영자 요청(2026-11-07): 지문을 낸 팀이 모두 원본 접수될 때까지(또는 12:00) 그 라운드 종목은 어느 팀 것도 공개하지 않는다."""
    def setUp(self):
        self.cfg = L.load_config(L.ROOT / "league")
        mk = lambda team, rd: {"pick_id": f"{rd}-{team}-a-KR", "team": team, "round_date": rd}
        self.picks = [mk("claude", "2026-11-10"), mk("shushu", "2026-11-10")]

    def shown(self, subs, at):
        return [p["team"] for p in L.embargo_picks(self.picks, self.cfg, datetime.fromisoformat(f"2026-11-10T{at}+09:00"), subs)[0]]

    def test_wait_for_other_team(self):
        rd = "2026-11-10"
        subs = [{"team": "claude", "round_date": rd, "status": "committed"}, {"team": "shushu", "round_date": rd, "status": "committed"},
                {"team": "claude", "round_date": rd, "status": "accepted"}]
        self.assertEqual(self.shown(subs, "08:40:00"), [])                                    # 슈슈 원본 대기 → 둘 다 숨김
        self.assertEqual(self.shown(subs + [{"team": "shushu", "round_date": rd, "status": "accepted"}], "08:41:00"), ["claude", "shushu"])
        self.assertEqual(self.shown(subs, "12:00:00"), ["claude", "shushu"])                  # 공개 마감이 되면 공개

    def test_team_without_commitment_does_not_block(self):
        rd = "2026-11-10"
        subs = [{"team": "claude", "round_date": rd, "status": "committed"}, {"team": "claude", "round_date": rd, "status": "accepted"},
                {"team": "shushu", "round_date": rd, "status": "late"}]
        self.assertEqual(self.shown(subs, "08:40:00"), ["claude", "shushu"])

    def test_team_with_no_receipt_yet_blocks(self):
        """전체 검수 C-1: 상대 팀 지문 영수증이 아직 동기화되지 않았으면(영수증 0건) 기다린다."""
        rd = "2026-11-10"
        subs = [{"team": "claude", "round_date": rd, "status": "committed"}, {"team": "claude", "round_date": rd, "status": "accepted"}]
        self.assertEqual(self.shown(subs, "08:35:00"), [])
        self.assertEqual(self.shown(subs, "12:00:00"), ["claude", "shushu"])
        self.assertEqual(self.shown(subs + [{"team": "shushu", "round_date": rd, "status": "committed"},
                                            {"team": "shushu", "round_date": rd, "status": "accepted"}], "08:50:00"), ["claude", "shushu"])

    def test_before_deadline_still_hidden(self):
        rd = "2026-11-10"
        subs = [{"team": t, "round_date": rd, "status": st} for t in ("claude", "shushu") for st in ("committed", "accepted")]
        self.assertEqual(self.shown(subs, "08:29:00"), [])


class EveningRecheckFixes(unittest.TestCase):
    """슈슈 재검수(2026-11-07 evening-release-recheck) 2·3번 회귀 시험."""
    setUp = ShushuRepoSync.setUp
    spush, sync, csv, _sha_line = ShushuRepoSync.spush, ShushuRepoSync.sync, ShushuRepoSync.csv, ShushuRepoSync._sha_line
    set_wake_round = ShushuRepoSync.set_wake_round

    def _practice_accept(self):
        """연습 11/5(지문 방식 이전): 원본이 마감 뒤 반입돼 accepted."""
        rd = "2026-11-05"
        self.spush({f"practice/{rd}.csv": self.csv(rd)}, f"{rd}T08:00:00+09:00")
        self.sync(f"{rd}T08:31:00+09:00")
        subs = L.read_ledger(self.repo / "league" / "sandbox", "submissions")
        self.assertEqual([x["status"] for x in subs], ["accepted"])
        return rd

    def test_bundle_receipt_keeps_source_commit_and_judged_by(self):
        """export(public) → dashboard_data.build 전체 경로: 출처 커밋·판정 근거가 결과 묶음 영수증에 남는다."""
        import dashboard_data as D
        rd = "2026-11-10"
        self.spush({f"submit/{rd}.sha256": self._sha_line(rd), f"submit/{rd}.csv": self.csv(rd)}, f"{rd}T08:20:00+09:00")
        self.sync(f"{rd}T08:31:00+09:00")
        out = D.build(datetime.fromisoformat(f"{rd}T09:00:00+09:00"), base=self.repo / "league")
        rs = [r for r in out["receipts"] if r["round"] == rd]
        self.assertEqual({r["kind"] for r in rs}, {"commitment", "reveal"})
        for r in rs:
            self.assertEqual(r["source_commit"], self.acts[-1]["after"][:7])
            self.assertEqual(r["judged_by"], "shushu_repo.activity.timestamp")
        self.assertTrue([r for r in rs if r["kind"] == "reveal"][0]["sealed"])

    def test_failed_lines_not_imported_and_good_lines_kept(self):
        shutil.copytree(L.ROOT / "tools", self.repo / "tools")              # 동기화가 메인의 검사기를 부른다
        rd = self._practice_accept()
        good = {f"{rd}-sandbox-shushu-s1-KR": "튼튼해.", f"{rd}-sandbox-shushu-s1-US": "꾸준해."}
        self.spush({f"practice-lines/{rd}-sandbox-shushu.json": json.dumps(good, ensure_ascii=False)}, f"{rd}T09:00:00+09:00")
        self.sync(f"{rd}T09:05:00+09:00")
        dst = self.repo / "league/sandbox/lines" / f"{rd}-sandbox-shushu.json"
        self.assertEqual(json.loads(dst.read_text()), good)
        bad = dict(good); bad[f"{rd}-sandbox-claude-buffett-KR"] = "남의 종목"
        self.spush({f"practice-lines/{rd}-sandbox-shushu.json": json.dumps(bad, ensure_ascii=False)}, f"{rd}T09:10:00+09:00")
        out = self.sync(f"{rd}T09:15:00+09:00")
        self.assertIn("대사 검사 실패", out[0]["note"]); self.assertEqual(out[0]["lines"][0]["ok"], False)
        self.assertEqual(json.loads(dst.read_text()), good)                    # 실패 파일은 반입 안 됨, 기존 대사 유지

    def test_reveal_and_lines_in_same_push(self):
        """슈슈 재검수: 원본과 대사를 같은 push에 넣어도 원본을 먼저 접수한 뒤 대사를 검사해 반입한다."""
        shutil.copytree(L.ROOT / "tools", self.repo / "tools")
        cp = self.repo / "league/config.json"; c = json.loads(cp.read_text())
        c["commit_reveal"]["from"] = "2026-11-01"; cp.write_text(json.dumps(c, ensure_ascii=False))   # 지난 날짜로 지문 방식 시험
        (self.repo / "league/sandbox").mkdir(parents=True, exist_ok=True)
        (self.repo / "league/sandbox/config.json").write_text(json.dumps(c, ensure_ascii=False))            # 연습 원장 설정도 같게
        rd = "2026-11-05"
        self.spush({f"practice/{rd}.sha256": self._sha_line(rd)}, f"{rd}T08:10:00+09:00")
        lines = {f"{rd}-sandbox-shushu-s1-KR": "튼튼해.", f"{rd}-sandbox-shushu-s1-US": "꾸준해."}
        self.spush({f"practice/{rd}.csv": self.csv(rd), f"practice-lines/{rd}-sandbox-shushu.json": json.dumps(lines, ensure_ascii=False)},
                   f"{rd}T08:40:00+09:00")
        out = self.sync(f"{rd}T08:50:00+09:00")
        last = out[-1]
        self.assertEqual([x["status"] for x in last["receipts"]], ["accepted"])
        self.assertEqual(last["lines"], [{"path": f"league/sandbox/lines/{rd}-sandbox-shushu.json", "ok": True}])
        self.assertEqual(json.loads((self.repo / f"league/sandbox/lines/{rd}-sandbox-shushu.json").read_text()), lines)

    def test_loader_ignores_other_team_lines(self):
        import dashboard_data as D
        d = Path(tempfile.mkdtemp()); (d / "lines").mkdir()
        (d / "lines" / "2026-11-10-shushu.json").write_text(json.dumps({"2026-11-10-shushu-s1-KR": "내 대사", "2026-11-10-claude-buffett-KR": "남의 대사"}, ensure_ascii=False))
        self.assertEqual(D.load_lines(d), {"2026-11-10-shushu-s1-KR": "내 대사"})


class AddCharacter(unittest.TestCase):
    """대기 후보 자동 추가(운영자 상시 위임): 검사 → 명단·승인 원장·지침·캐릭터 그림 반영, 실패 시 반영 안 함."""
    def setUp(self):
        import add_character as AC
        self.AC = AC
        self.root = Path(tempfile.mkdtemp())
        for rel in ("league/config.json", "league/universe.json", "league/agents/roster.json", "league/imports/shushu/roster.json",
                    "docs/dashboard/operator-dashboard-page.html", "league/agents/avatars/README.md"):
            (self.root / rel).parent.mkdir(parents=True, exist_ok=True); shutil.copy(L.ROOT / rel, self.root / rel)
        shutil.copytree(L.ROOT / "league/agents/avatars/src", self.root / "league/agents/avatars/src",
                        ignore=shutil.ignore_patterns("__pycache__", "extra.json", "defs.svg", "preview.html"))
        (self.root / "league/ledger").mkdir(parents=True)
        self.saved = (AC.ROOT, AC.SRC, AC.PAGE, AC.README)
        AC.ROOT, AC.SRC = self.root, self.root / "league/agents/avatars/src"
        AC.PAGE, AC.README = self.root / "docs/dashboard/operator-dashboard-page.html", self.root / "league/agents/avatars/README.md"

    def tearDown(self):
        self.AC.ROOT, self.AC.SRC, self.AC.PAGE, self.AC.README = self.saved

    def spec(self, **kw):
        # 시험 전용 가상 후보(실제 명단에 들어온 후보와 겹치지 않게 — 2026-12-10 s8 등대 실제 등록 뒤 분리)
        sp = {"team": "shushu", "id": "s98", "nickname": "시험등불", "label": "시험전용형", "style_ref": "공개된 배당 성장 투자 원칙 참고",
              "tagline": "꾸준히 늘어나는 배당을 본다", "guideline": "# 시험등불 지침\n배당 성장.",
              "look": {"name": "testlamp", "skin": "tan", "hair": "short", "hairc": "#3a2a20", "hat": "cap", "hatc": "#1f6f8b",
                       "brows": "up", "nose": "button", "mouth": "grin", "glasses": "round", "outfit": "#2f6f4f", "collar": "shirt"}}
        sp.update(kw); return sp

    def test_add_ok(self):
        self.assertEqual(self.AC.apply(self.spec(), source="test"), [])
        sh = json.loads((self.root / "league/imports/shushu/roster.json").read_text())
        self.assertEqual(sh["bench"][-1]["id"], "s98")
        ap = L.read_ledger(self.root / "league", "approvals")
        self.assertEqual((ap[-1]["agent_id"], ap[-1]["decision"]), ("s98", "approved")); self.assertIn("상시 위임", ap[-1]["approved_by"])
        self.assertIn('id="av-testlamp"', (self.root / "docs/dashboard/operator-dashboard-page.html").read_text())
        self.assertTrue((self.root / "league/imports/shushu/agents/s98/v1.md").exists())
        self.assertEqual(L.verify(self.root / "league"), [])

    def test_rejects_bad_specs(self):
        last = json.loads((self.root / "league/imports/shushu/roster.json").read_text())["bench"][-1]["id"]
        bad = [self.spec(id="s1"), self.spec(label="안전마진형"), self.spec(style_ref="그레이엄처럼"),
               self.spec(tagline="005930만 산다"), self.spec(look={**self.spec()["look"], "name": "dandan"}),
               self.spec(look={**self.spec()["look"], "hat": "crown"})]
        for sp in bad:
            self.assertTrue(self.AC.apply(sp, source="t"), sp)
        self.assertEqual(json.loads((self.root / "league/imports/shushu/roster.json").read_text())["bench"][-1]["id"], last)

    def test_message_parse(self):
        sp = self.spec(); g = sp.pop("guideline")
        md = "제안\n```json\n" + json.dumps(sp, ensure_ascii=False) + "\n```\n## 지침\n" + g + "\n"
        out = self.AC.spec_from_message(md)
        self.assertEqual((out["id"], out["guideline"].splitlines()[0]), ("s98", "# 시험등불 지침"))

    def test_message_with_two_candidates_rejected_and_common_acronyms_ok(self):
        """주간 점검(2026-11-08): 한 파일에 후보 둘이면 둘째가 조용히 빠지고 지침에 섞이던 문제 — 거부. AI·PER 같은 약어는 종목 코드로 보지 않는다."""
        sp = self.spec(); g = sp.pop("guideline")
        blk = "```json\n" + json.dumps(sp, ensure_ascii=False) + "\n```\n## 지침\n" + g + "\n"
        with self.assertRaises(SystemExit):
            self.AC.spec_from_message(blk + blk.replace('"s98"', '"s99"'))
        self.assertFalse(self.AC._tickerish("AI 인프라 성장형 · PER 낮은 가치주"))
        self.assertTrue(self.AC._tickerish("NVDA 집중형"))
        self.assertTrue(self.AC._tickerish("005930 장기 보유"))


class BoundaryCases(unittest.TestCase):
    """슈슈 팀 확인 질문(v2.0·v2.1)의 경계 사례."""

    def test_first_v1_and_bench_first_join_not_cooldown(self):
        """시즌 최초 v1, 처음 합류한 대기 후보의 v1은 냉각이 아니다."""
        t = MarketLeagues(); d = t._league(); t._fill(d)
        L.weekly_close(d, "2026-W46")
        cfg = L.load_config(d)
        for rd in ("2026-11-16", "2026-11-17"):
            L.append(d, "picks", L.make_pick("claude", "momentum", 1, rd, "KR", "005930", "005930", f"{rd}T08:00:00+09:00", "", [], [{"url": "x", "as_of": rd}], cfg))
        plan = {(r["team"], r["agent_id"]): r for r in L.update_plan(d, "2026-W47")["agents"]}
        self.assertNotEqual(plan[("claude", "momentum")]["status"], "cooldown")
        plan46 = {(r["team"], r["agent_id"]): r for r in L.update_plan(d, "2026-W46")["agents"]}
        self.assertFalse(any(r["status"] == "cooldown" for r in plan46.values()))

    def test_later_new_version_does_not_turn_past_week_plan_into_cooldown(self):
        """주간 점검(2026-11-08): W47의 v2 pick이 생겨도 W46 계획의 그 에이전트는 냉각으로 바뀌지 않는다."""
        t = MarketLeagues(); d = t._league(); t._fill(d)
        before = {(r["team"], r["agent_id"]): r["status"] for r in L.update_plan(d, "2026-W46")["agents"]}
        cfg = L.load_config(d)
        L.append(d, "picks", L.make_pick("claude", "wood", 2, "2026-11-16", "KR", "005930", "005930", "2026-11-16T08:00:00+09:00", "", [], [{"url": "x", "as_of": "2026-11-16"}], cfg))
        after = {(r["team"], r["agent_id"]): r["status"] for r in L.update_plan(d, "2026-W46")["agents"]}
        self.assertEqual(before.get(("claude", "wood")), after.get(("claude", "wood")))

    def test_remaining_league_csv_version_must_match(self):
        """한 리그에서만 빠진 에이전트도 남은 리그 CSV 버전은 명단 버전과 같아야 한다."""
        t = MarketLeagues(); d = t._league(); t._fill(d)
        L.weekly_close(d, "2026-W46")                                  # burry 한국 리그 탈락, 미국은 계속
        cfg = L.load_config(d)
        mk = lambda v: L.make_pick("claude", "burry", v, "2026-11-16", "US", "AAPL", "AAPL", "2026-11-16T08:00:00+09:00", "", ["r"], [{"url": "x", "as_of": "2026-11-13"}], cfg)
        self.assertEqual(L.validate_pick(mk(1), d, cfg, []), [])
        self.assertTrue(any("버전 불일치" in e for e in L.validate_pick(mk(2), d, cfg, [])))

    def test_approval_after_0705_applies_next_round(self):
        """07:05 이후 승인(from_round = 다음 라운드)이면 그날 라운드는 이전 버전으로 접수, 다음 라운드부터 새 버전."""
        m = {"id": "lynch", "version": 2, "versions": [{"version": 2, "from_round": "2026-11-17"}]}
        self.assertEqual(L.version_for_round(m, "2026-11-16"), 1)
        self.assertEqual(L.version_for_round(m, "2026-11-17"), 2)
        self.assertEqual(L.version_for_round({"id": "x", "version": 3}, "2026-11-16"), 3)
        m3 = {"id": "x", "version": 3, "versions": [{"version": 2, "from_round": "2026-11-16"}, {"version": 3, "from_round": "2026-11-23"}]}
        self.assertEqual([L.version_for_round(m3, r) for r in ("2026-11-13", "2026-11-16", "2026-11-23")], [1, 2, 3])
        t = MarketLeagues(); d = t._league(); t._fill(d)
        ro = json.loads((d / "agents" / "roster.json").read_text())
        for a in ro["claude"]:
            if a["id"] == "lynch":
                a.update(version=2, versions=[{"version": 2, "from_round": "2026-11-13"}])
        (d / "agents").mkdir(parents=True, exist_ok=True); (d / "agents" / "roster.json").write_text(json.dumps(ro, ensure_ascii=False))
        cfg = L.load_config(d)
        mk = lambda rd, v: L.make_pick("claude", "lynch", v, rd, "US", "AAPL", "AAPL", f"{rd}T08:00:00+09:00", "", ["r"], [{"url": "x", "as_of": rd}], cfg)
        self.assertEqual(L.validate_pick(mk("2026-11-12", 1), d, cfg, []), [])
        self.assertTrue(any("버전 불일치" in e for e in L.validate_pick(mk("2026-11-12", 2), d, cfg, [])))
        self.assertEqual(L.validate_pick(mk("2026-11-13", 2), d, cfg, []), [])


class Watch(unittest.TestCase):
    """규칙 v1.9 관망 카드: 비교 지수 수익률이 점수, 초과 0, 주 2회, 11/16부터."""
    def test_watch_scores_benchmark_and_limits(self):
        d = new_league()
        # 11/16(월) 라운드: KR 기준 11/13 → 평가 11/16
        price(d, "KR", "KOSPI", "2026-11-13", 2000.0); price(d, "KR", "KOSPI", "2026-11-16", 1960.0)
        p = pick(d, "buffett", "2026-11-16", "KR", "WATCH")
        w = L.evaluate_pick(p, L.price_index(d), L.load_config(d), date(2026, 11, 17), L.corporate_actions(d))
        self.assertEqual((w["status"], w["score"], w["benchmark_return"], w["score_excess"]), ("final", -2.0, -2.0, 0.0))
        # 지수만 있으면 되므로 배당·분할 확인이 없어도 보류되지 않는다
        self.assertIsNone(w["reason"])
        with self.assertRaisesRegex(ValueError, "KR 관망은 주 1회"):
            pick(d, "buffett", "2026-11-17", "KR", "WATCH")                 # v2.0: 같은 리그 같은 주 2회째 거부
        pick(d, "buffett", "2026-11-18", "US", "WATCH")                     # 다른 리그는 따로 1회
        pick(d, "buffett", "2026-11-23", "KR", "WATCH")                     # 다음 주는 다시 가능
        pick(d, "lynch", "2026-11-17", "KR", "WATCH")                       # 다른 에이전트는 따로 셈

    def test_watch_combined_cap_when_configured(self):
        d = use_mode(new_league(), "per_market_bottom1", max_per_week_per_market=None)
        c = json.loads((d / "config.json").read_text()); c["watch"].pop("max_per_week_per_market"); (d / "config.json").write_text(json.dumps(c))
        pick(d, "buffett", "2026-11-16", "KR", "WATCH"); pick(d, "buffett", "2026-11-17", "KR", "WATCH")
        with self.assertRaisesRegex(ValueError, "주 2회"):
            pick(d, "buffett", "2026-11-18", "US", "WATCH")

    def test_watch_not_before_start_and_needs_reason(self):
        d = new_league()
        with self.assertRaisesRegex(ValueError, "부터 낼 수 있음"):
            pick(d, "buffett", "2026-11-13", "KR", "WATCH")
        cfg = L.load_config(d)
        rec = L.make_pick("claude", "buffett", 1, "2026-11-16", "KR", "WATCH", "관망", "2026-11-16T08:00:00+09:00",
                          " ", [], [], cfg)
        self.assertTrue(any("근거" in e for e in L.validate_pick(rec, d, cfg, [])))

    def test_watch_csv_without_sources_and_due_sessions(self):
        import collectors as C
        d = new_league()
        f = d / "w.csv"
        L.make_csv([{"agent_id": "buffett", "agent_version": 1, "market": "KR", "ticker": "watch", "name": "",
                     "locked_at": "2026-11-16T08:00:00+09:00", "rationale": "지수 급락 뒤라 하루 방향이 불확실해 관망",
                     "risks": [], "sources": []},
                    {"agent_id": "buffett", "agent_version": 1, "market": "US", "ticker": "AAPL", "name": "Apple",
                     "locked_at": "2026-11-16T08:00:00+09:00", "rationale": "근거", "risks": ["위험"],
                     "sources": [{"url": "https://example.com", "as_of": "2026-11-13"}]}], "2026-11-16", f)
        ok, bad = L.import_csv(d, f, "claude")
        self.assertEqual(bad, []); w = [x for x in ok if x["market"] == "KR"][0]; self.assertEqual((w["ticker"], w["name"]), ("WATCH", "관망"))
        due = C.due_sessions(d, date(2026, 11, 17))
        self.assertEqual(due[("KR", "2026-11-13")], ["KOSPI"])               # WATCH가 아니라 지수만 받는다


class MarketLeagues(unittest.TestCase):
    """규칙 v2.0: 한국·미국 리그를 따로 세워 리그마다 꼴등 1명을 그 시장에서만 뺀다."""
    CLAUDE = ["buffett", "lynch", "dalio", "wood", "burry"]
    SHUSHU = ["s1", "s2", "s3", "s4", "s5"]

    def _league(self):
        d = new_league()
        shutil.copytree(ROOT / "league" / "imports" / "shushu", d / "imports" / "shushu",
                        ignore=shutil.ignore_patterns("*.csv", "*.sha256", "*.md"))
        for t, a in (("claude", "momentum"), ("claude", "quant"), ("shushu", "s6")):
            L.append(d, "approvals", {"type": "bench", "team": t, "agent_id": a, "decision": "approved"})
        return use_mode(d, "per_market_bottom1")

    def _scores(self, d, team, kr: dict, us: dict, week_days=("2026-11-09", "2026-11-10", "2026-11-11", "2026-11-12", "2026-11-13")):
        cfg = L.load_config(d)
        for m, res in (("KR", kr), ("US", us)):
            for agent, scores in res.items():
                for rd, sc in zip(week_days, scores):
                    t = "005930" if m == "KR" else "AAPL"
                    rec = L.make_pick(team, agent, 1, rd, m, t, t, f"{rd}T08:00:00+09:00", "", [], [{"url": "x", "as_of": rd}], cfg)
                    L.append(d, "picks", rec)
                    if sc is not None:
                        L.append(d, "scores", {"pick_id": rec["pick_id"], "status": "final", "score": sc})

    def _fill(self, d, kr_bottom=("claude", "burry"), us_bottom=("shushu", "s1")):
        for team, ids in (("claude", self.CLAUDE), ("shushu", self.SHUSHU)):
            kr = {a: [-5.0 if (team, a) == kr_bottom else 1.0 + i] * 5 for i, a in enumerate(ids)}
            us = {a: [-5.0 if (team, a) == us_bottom else 1.0 + i] * 5 for i, a in enumerate(ids)}
            self._scores(d, team, kr, us)

    def test_each_league_eliminates_its_own_bottom(self):
        d = self._league(); self._fill(d)
        kr, us = L.weekly_market_league(d, "2026-W46", "KR"), L.weekly_market_league(d, "2026-W46", "US")
        self.assertEqual(len(kr["ranking"]), 10)
        self.assertEqual((kr["decision"]["eliminate_team"], kr["decision"]["eliminate"], kr["decision"]["replacement"]), ("claude", "burry", "momentum"))
        self.assertEqual((us["decision"]["eliminate_team"], us["decision"]["eliminate"], us["decision"]["replacement"]), ("shushu", "s1", "s6"))
        w = L.weekly(d, "2026-W46", "claude")["decision"]
        self.assertEqual((w["markets"]["KR"]["eliminate"], w["markets"]["US"]["eliminate"]), ("burry", None))

    def test_dashboard_league_rows_and_team_total(self):
        """현황판: 주간 순위는 리그별(market KR/US) 줄, 팀 대결에는 두 시장 합친 통합(ALL) 줄."""
        import dashboard_data as D
        d = self._league(); self._fill(d)
        out = D.build(datetime.fromisoformat("2026-11-15T12:00:00+09:00"), base=d)
        st = [r for r in out["standings"] if r["week"] == "2026-W46"]
        self.assertEqual({r["market"] for r in st}, {"KR", "US"})
        self.assertEqual(sorted(r["league_rank"] for r in st if r["market"] == "KR"), list(range(1, 11)))
        tw = {(r["market"], r["team"]): r for r in out["team_weeks"] if r["week"] == "2026-W46"}
        for team in {r["team"] for r in tw.values()}:
            kr, us, al = tw[("KR", team)], tw[("US", team)], tw[("ALL", team)]
            self.assertEqual(al["scored"], kr["scored"] + us["scored"])

    def test_league_daily_complete_and_real_avg(self):
        """규칙 v2.2 1단계: 리그별 일별 결과 줄은 그 리그 종목이 모두 확정돼야 complete, 순위엔 실제 종목 평균(관망 제외)."""
        import dashboard_data as D
        d = self._league()
        self._scores(d, "claude", {a: [1.0, None, None, None, None] for a in self.CLAUDE}, {a: [2.0, None, None, None, None] for a in self.CLAUDE})
        self._scores(d, "shushu", {a: [0.5, None, None, None, None] for a in self.SHUSHU}, {})
        out = D.build(datetime.fromisoformat("2026-11-15T12:00:00+09:00"), base=d)
        ro, su = "로로 팀 (Claude)", "슈슈 팀 (Codex)"                             # 결과 묶음은 표시 이름·공개 별칭
        ld = {(r["market"], r["date"], r["team"]): r for r in out["league_daily"] if r["mode"] == "실전"}
        kc = ld[("KR", "2026-11-09", ro)]
        self.assertTrue(kc["complete"]); self.assertEqual((kc["avg"], kc["real_avg"]), (1.0, 1.0))
        self.assertFalse(ld[("KR", "2026-11-10", ro)]["complete"])                # 확정 전 종목만 있는 날
        self.assertEqual(ld[("KR", "2026-11-09", su)]["avg"], 0.5)
        self.assertNotIn(("US", "2026-11-09", su), ld)
        st = [r for r in out["standings"] if r["week"] == "2026-W46" and r["market"] == "KR" and r["team"] == ro]
        self.assertTrue(st and all(r["real_avg"] == 1.0 for r in st))
        self.assertIn("league_daily", D.BUNDLE_KEYS)

    def test_team_average_uses_raw_scores_not_rounded(self):
        """검수: 시장별 반올림 평균을 다시 평균하면 팀 승패가 뒤집힐 수 있다 → 원점수 합으로 계산."""
        import dashboard_data as D
        d = self._league()
        # 시장별로 먼저 반올림하면 로로 0.00 < 슈슈 0.01, 원점수로는 둘 다 0.01 (2차 검수: 반올림 순서로 결과가 갈리는 값)
        self._scores(d, "claude", {a: [0.004, 0.004, 0.004, 0.004, None] for a in self.CLAUDE},
                     {a: [0.016, None, None, None, None] for a in self.CLAUDE})
        self._scores(d, "shushu", {a: [0.009] * 5 for a in self.SHUSHU}, {a: [0.009] * 5 for a in self.SHUSHU})
        sc = {s["pick_id"]: s["score"] for s in L.read_ledger(d, "scores")}
        out = D.build(datetime.fromisoformat("2026-11-15T12:00:00+09:00"), base=d)
        al = {r["team"]: r for r in out["team_weeks"] if r["market"] == "ALL"}
        for team in ("claude", "shushu"):
            raw = [v for k, v in sc.items() if f"-{team}-" in k]
            self.assertEqual(al[D.label(team)]["avg"], round(sum(raw) / len(raw), 2))
        self.assertEqual((al[D.label("claude")]["avg"], al[D.label("shushu")]["avg"]), (0.01, 0.01))
        us = L.weekly_market_league(d, "2026-W46", "US")["teams"]
        self.assertEqual(us["claude"]["avg"], round(0.016, 2))

    def test_close_updates_only_that_market(self):
        d = self._league(); self._fill(d)
        recs = L.weekly_close(d, "2026-W46", now="2026-11-16T06:30:00+09:00")
        self.assertEqual(sorted((r["market"], r["team"], r["eliminate"]) for r in recs),
                         [("KR", "claude", "burry"), ("KR", "shushu", None), ("US", "claude", None), ("US", "shushu", "s1")])
        self.assertEqual(L.weekly_close(d, "2026-W46"), [])                              # 다시 마감해도 중복 없음
        ro = L.load_roster(d)
        burry = next(a for a in ro["claude"] if a["id"] == "burry")
        self.assertEqual((L.mstatus(burry, "KR")["status"], L.mstatus(burry, "US")["status"], burry["status"]), ("eliminated", "active", "active"))
        mom = next(a for a in ro["claude"] if a["id"] == "momentum")
        self.assertEqual((L.mstatus(mom, "KR")["status"], L.mstatus(mom, "KR")["joined_week"], L.mstatus(mom, "US")["status"]), ("active", "2026-W47", "bench"))
        # W47 제출: burry는 미국만, momentum은 한국만
        cfg = L.load_config(d)
        mk = lambda a, m, t: L.make_pick("claude", a, 1, "2026-11-16", m, t, t, "2026-11-16T08:00:00+09:00", "근거", ["위험"], [{"url": "x", "as_of": "2026-11-13"}], cfg)
        self.assertTrue(any("한국 리그에서 탈락" in e for e in L.validate_pick(mk("burry", "KR", "005930"), d, cfg, [])))
        self.assertEqual(L.validate_pick(mk("burry", "US", "AAPL"), d, cfg, []), [])
        self.assertTrue(any("미국 리그 참가 전" in e for e in L.validate_pick(mk("momentum", "US", "AAPL"), d, cfg, [])))
        self.assertEqual(L.validate_pick(mk("momentum", "KR", "005930"), d, cfg, []), [])
        # CSV 필수 시장: burry는 미국만 내도 누락 아님
        f = d / "w47.csv"
        L.make_csv([{"agent_id": "burry", "agent_version": 1, "market": "US", "ticker": "AAPL", "name": "Apple", "locked_at": "2026-11-16T08:00:00+09:00",
                     "rationale": "근거", "risks": ["위험"], "sources": [{"url": "https://e.com", "as_of": "2026-11-13"}]}], "2026-11-16", f)
        ok, bad = L.import_csv(d, f, "claude", dry_run=True)
        self.assertEqual(bad, [])
        # 검수 지적(치명): W47 라운드 전체 CSV — burry(미국만)+momentum(한국만)+나머지 4명(두 시장) = 서로 다른 6명이어도 시장별 5명이라 통과
        rows = []
        for a in ("buffett", "lynch", "dalio", "wood"):
            for m, t in (("KR", "005930"), ("US", "AAPL")):
                rows.append({"agent_id": a, "agent_version": 1, "market": m, "ticker": t, "name": t, "locked_at": "2026-11-16T08:00:00+09:00",
                             "rationale": "근거", "risks": ["위험"], "sources": [{"url": "https://e.com", "as_of": "2026-11-13"}]})
        rows.append({**rows[1], "agent_id": "burry"}); rows.append({**rows[0], "agent_id": "momentum"})
        f2 = d / "w47-full.csv"; L.make_csv(rows, "2026-11-16", f2)
        ok, bad = L.import_csv(d, f2, "claude")
        self.assertEqual((len(ok), bad), (10, []))
        # 다음 주 순위: 한국 리그에는 momentum, burry 없음 / 미국 리그에는 burry
        rows47 = {r["agent_id"]: r for r in L.weekly(d, "2026-W47", "claude", _rows_only=True)["ranking"]}
        self.assertFalse(rows47["burry"]["markets"]["KR"]["active"]); self.assertTrue(rows47["burry"]["markets"]["US"]["active"])
        self.assertTrue(rows47["momentum"]["markets"]["KR"]["active"]); self.assertFalse(rows47["momentum"]["markets"]["US"]["active"])
        self.assertEqual(rows47["momentum"]["expected"], 5)

    def test_same_bench_can_fill_other_market_later_and_full_elimination(self):
        d = self._league(); self._fill(d)
        L.weekly_close(d, "2026-W46", now="2026-11-16T06:30:00+09:00")
        # W47: 미국 리그 꼴등이 burry → claude 미국 빈자리에는 아직 미국에 없는 momentum(한국에서 뛰는 중)이 우선
        days47 = ("2026-11-16", "2026-11-17", "2026-11-18", "2026-11-19", "2026-11-20")
        kr = {a: [1.0 + i] * 5 for i, a in enumerate(["buffett", "lynch", "dalio", "wood", "momentum"])}
        us = {a: [-5.0 if a == "burry" else 1.0 + i] * 5 for i, a in enumerate(self.CLAUDE)}
        self._scores(d, "claude", kr, us, days47)
        self._scores(d, "shushu", {a: [2.0 + i] * 5 for i, a in enumerate(self.SHUSHU)},
                     {a: [2.0 + i] * 5 for i, a in enumerate(["s2", "s3", "s4", "s5", "s6"])}, days47)
        us_dec = L.weekly_market_league(d, "2026-W47", "US")["decision"]
        self.assertEqual((us_dec["eliminate"], us_dec["replacement"]), ("burry", "momentum"))
        L.weekly_close(d, "2026-W47", now="2026-11-23T06:30:00+09:00")
        ro = L.load_roster(d)
        burry = next(a for a in ro["claude"] if a["id"] == "burry")
        self.assertEqual((burry["status"], burry["eliminated_week"]), ("eliminated", "2026-W47"))   # 두 리그 모두 탈락 → 완전 탈락
        # 검수 지적(중간): 다른 주에 나뉘어 두 리그에서 빠져도 업데이트 계획은 out
        plan = {(r["team"], r["agent_id"]): r for r in L.update_plan(d, "2026-W47")["agents"]}
        self.assertEqual(plan[("claude", "burry")]["status"], "out")
        mom = next(a for a in ro["claude"] if a["id"] == "momentum")
        self.assertEqual((L.mstatus(mom, "KR")["status"], L.mstatus(mom, "US")["status"], L.mstatus(mom, "US")["joined_week"]), ("active", "active", "2026-W48"))

    def test_hold_is_per_league(self):
        d = self._league()
        for team, ids in (("claude", self.CLAUDE), ("shushu", self.SHUSHU)):
            kr = {a: [-5.0 if (team, a) == ("claude", "burry") else 1.0 + i] * 5 for i, a in enumerate(ids)}
            us = {a: ([1.0 + i] * 2 + [None] * 3) for i, a in enumerate(ids)}            # 미국 확정 10/25 < 15
            self._scores(d, team, kr, us)
        self.assertEqual(L.weekly_market_league(d, "2026-W46", "KR")["decision"]["eliminate"], "burry")
        us = L.weekly_market_league(d, "2026-W46", "US")["decision"]
        self.assertIsNone(us["eliminate"])
        self.assertTrue(any("미국 리그" in r and "10건 < 15건" in r for r in us["hold_reasons"]))


class UpdatePlan(unittest.TestCase):
    """규칙 v2.1: 어느 리그 1등은 동결, 2~9등은 근거가 있을 때만 작게, 새 버전으로 뛴 주는 쉼, 두 리그 탈락은 없음."""
    def test_plan(self):
        t = MarketLeagues(); d = t._league(); t._fill(d, kr_bottom=("claude", "wood"))   # 한국 꼴등 wood, 미국 꼴등 s1
        plan = {(r["team"], r["agent_id"]): r for r in L.update_plan(d, "2026-W46")["agents"]}
        # 한국 1등 s5(5.0) 단독, 미국 1등 burry·s5 공동(5.0) → 공동 1등도 동결
        self.assertEqual(plan[("shushu", "s5")]["status"], "frozen")
        self.assertEqual(plan[("claude", "burry")]["status"], "frozen")
        self.assertEqual(plan[("claude", "wood")]["status"], "eligible")               # 한국만 빠짐 → 미국에서 계속, 업데이트 가능
        self.assertIn("한국 리그에서는 교체됨", plan[("claude", "wood")]["reason"])
        self.assertEqual(plan[("claude", "lynch")]["status"], "eligible")
        self.assertEqual(sorted(k for k, r in plan.items() if r["status"] == "frozen"), [("claude", "burry"), ("shushu", "s5")])

    def test_cooldown_after_new_version(self):
        t = MarketLeagues(); d = t._league(); t._fill(d)
        cfg = L.load_config(d)
        rec = L.make_pick("claude", "lynch", 2, "2026-11-12", "US", "AAPL", "AAPL", "2026-11-12T08:00:00+09:00", "", [], [{"url": "x", "as_of": "2026-11-11"}], cfg)
        rec["pick_id"] += "-v2"; L.append(d, "picks", rec)                              # 이번 주 중간부터 v2로 뜀
        plan = {(r["team"], r["agent_id"]): r for r in L.update_plan(d, "2026-W46")["agents"]}
        self.assertEqual((plan[("claude", "lynch")]["status"], plan[("claude", "lynch")]["version"]), ("cooldown", 2))


class LossReview(unittest.TestCase):
    """마이너스 확정 점수 → 그 에이전트의 손실 복기(사용자 요청 2026-11-08)."""
    def setUp(self):
        sys.path.insert(0, str(ROOT / "tools"))
        import loss_review as LR
        self.LR = LR
        self.d = Path(tempfile.mkdtemp())
        L.make_sample(self.d)

    def test_due_lists_only_final_negative_non_watch_without_file(self):
        rows = self.LR.due(self.d)
        sc = L.latest_scores(self.d); cfg = L.load_config(self.d)
        picks = {p["pick_id"]: p for p in L.read_ledger(self.d, "picks")}
        self.assertTrue(rows)
        for r in rows:
            p = picks[r["pick_id"]]
            self.assertEqual(p["team"], "claude"); self.assertFalse(L.is_watch(p, cfg))
            self.assertEqual(sc[r["pick_id"]]["status"], "final"); self.assertLess(sc[r["pick_id"]]["score"], 0)
        f = self.LR.review_path(self.d, picks[rows[0]["pick_id"]]); f.parent.mkdir(parents=True, exist_ok=True); f.write_text(self._valid(rows[0]["pick_id"]))
        self.assertNotIn(rows[0]["pick_id"], [r["pick_id"] for r in self.LR.due(self.d)])

    def _valid(self, pid):
        return "\n".join([f"# 손실 복기 — {pid}", "", "## 1. 그때의 논리", "가" * 200, "## 2. 실제로 무슨 일이 있었나", "https://example.com (확보 2026-11-10T12:10:00+09:00) " + "나" * 200,
                          "## 3. 판정", "판정: 운·잡음", "## 4. 놓친 신호·틀린 가정", "다" * 100, "## 5. 다음에 바꿀 점", "라" * 100])

    def _doc(self, extra=""):
        body = "\n".join(["# 손실 복기 — 2026-11-09-claude-wood-KR", "- 에이전트: 미래광 (혁신형) v2", "- 결과: -2.10% (지수 KOSPI -0.50%, 지수 대비 -1.60%p)", "",
                          "## 1. 그때의 논리", "가" * 200, "## 2. 실제로 무슨 일이 있었나", "https://example.com 확인 (확보 2026-11-10T12:10:00+09:00) " + "나" * 200,
                          "## 3. 판정", "판정: 분석 실수", "이유", "## 4. 놓친 신호·틀린 가정", "다" * 100, "## 5. 다음에 바꿀 점", "라" * 100, extra])
        f = self.d / "reviews/losses/2026-11-09/wood-KR.md"; f.parent.mkdir(parents=True, exist_ok=True); f.write_text(body)
        return f

    def test_check_passes_good_and_blocks_prices(self):
        self.assertEqual(self.LR.check(self._doc()), [])
        self.assertTrue(any("가격" in e for e in self.LR.check(self._doc("목표가 120,000원"))))
        self.assertTrue(any("가격" in e for e in self.LR.check(self._doc("$45 근처"))))
        self.assertEqual(self.LR.check(self._doc("종가 기준 -2.1%")), [])

    def _review(self, base, rd, aid, mk, verdict, team="claude", fix="- 구간 안 일정 점검을 먼저 한다\n(제안일 뿐)"):
        pid = f"{rd}-{team}-{aid}-{mk}"
        f = base / f"{rd}/{aid}-{mk}.md"; f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text("\n".join([f"# 손실 복기 — {pid}", "- 결과: -1.50% (지수 대비 -1.00%p)", "", "## 1. 그때의 논리", "가" * 200,
                                "## 2. 실제로 무슨 일이 있었나", "https://example.com (확보 2026-11-10T12:10:00+09:00) " + "나" * 200,
                                "## 3. 판정", f"판정: {verdict}", "## 4. 놓친 신호·틀린 가정", "다" * 100, "## 5. 다음에 바꿀 점", fix, "(" + "라" * 60 + ")"]))
        return pid, f

    def _bundle(self, rows):
        b = self.d / "results.json"
        b.write_text(json.dumps({"schema": 1, "picks": [dict(pick_id=pid, team=team, mode=mode, watch=False, status=st, score=sc, round_date=pid[:10], agent_id=pid.rsplit("-", 2)[-2], market=pid[-2:]) for pid, team, mode, st, sc in rows]}, ensure_ascii=False))
        return b

    def test_summary_groups_verdicts_and_fixes(self):
        base = self.d / "x/reviews/losses"
        pids = [self._review(base, rd, aid, mk, v)[0] for rd, aid, mk, v in (("2026-11-09", "wood", "KR", "분석 실수"), ("2026-11-10", "wood", "US", "분석 실수"),
                                                                              ("2026-11-10", "dalio", "KR", "시장 전체 움직임"), ("2026-11-02", "wood", "KR", "운·잡음"))]
        b = self._bundle([(p, "로로 팀 (Claude)", "실전", "final", -1.5) for p in pids])
        s = self.LR.summary(self.d, "2026-W46", reviews=base, bundle=b, team="로로", mode="실전")
        w = next(a for a in s["agents"] if a["agent_id"] == "wood")
        self.assertEqual((w["reviews"], w["mistakes"], list(w["repeated"])), (2, 2, ["분석 실수"]))
        self.assertEqual([x["text"] for x in w["fixes"]], ["구간 안 일정 점검을 먼저 한다"] * 2)
        self.assertEqual(s["agents"][0]["agent_id"], "wood")
        self.assertEqual(next(a for a in self.LR.summary(self.d, "2026-W46", 2, base, b, "로로", "실전")["agents"] if a["agent_id"] == "wood")["reviews"], 3)
        md = self.LR.summary_md(s)
        self.assertIn("분석 실수 2건", md); self.assertEqual(self.LR.number_issues(md), [])

    def test_shushu_request_corrected_invalid_and_practice_reviews(self):
        """슈슈 수정 요청(2026-11-08) 합성 재현: A 정정된 손실, B 검사 불합격, C 같은 경로의 연습 복기, 형식 검사 보완."""
        base = self.d / "shushu-copy/reviews/losses"
        pid, f = self._review(base, "2026-11-09", "s1", "KR", "분석 실수", team="shushu")
        b = self._bundle([(pid, "슈슈 팀 (Codex)", "실전", "final", -1.0)])
        self.assertEqual(self.LR.check(f), [])
        tot = lambda: sum(a["reviews"] for a in self.LR.summary(self.d, "2026-W46", 2, base, b, "슈슈", "실전")["agents"])
        self.assertEqual(tot(), 1)
        b = self._bundle([(pid, "슈슈 팀 (Codex)", "실전", "final", 1.0)])                     # A: 양수로 정정
        self.assertEqual(self.LR.due_bundle(b, "슈슈", base), []); self.assertEqual(tot(), 0)
        s = self.LR.summary(self.d, "2026-W46", 2, base, b, "슈슈", "실전")
        self.assertIn("정정됨", s["corrected"][0]["reason"])
        for st in ("provisional", "held", "void"):
            self._bundle([(pid, "슈슈 팀 (Codex)", "실전", st, -1.0)])
            self.assertEqual(tot(), 0, st)
        self._bundle([])                                                                          # 결과에서 확인 못함
        s = self.LR.summary(self.d, "2026-W46", 2, base, self.d / "results.json", "슈슈", "실전")
        self.assertEqual((s["agents"], s["pending"][0]["reason"]), ([], "결과 묶음에 없음"))
        self.assertEqual(self.LR.summary(self.d / "no-ledger", "2026-W46", 2, base)["pending"][0]["reason"], "최신 결과 자료 없음(--bundle 필요)")
        b = self._bundle([(pid, "슈슈 팀 (Codex)", "실전", "final", -1.0)])
        f.write_text("불완전한 합성 복기")                                                      # B: 불합격은 집계 제외·따로 표시
        s = self.LR.summary(self.d, "2026-W46", 2, base, b, "슈슈", "실전")
        self.assertEqual((s["agents"], len(s["invalid"])), ([], 1))
        self._review(base, "2026-11-09", "s1", "KR", "분석 실수", team="sandbox-shushu")         # C: 같은 경로의 연습 복기
        self.assertTrue(self.LR.check(f))                                                         # 실전 폴더의 연습 ID는 불합격
        self.assertEqual([r["pick_id"] for r in self.LR.due_bundle(b, "슈슈", base)], [pid])
        self.assertEqual(self.LR.due_bundle(b, "슈슈", base)[0]["occupied_by"], "2026-11-09-sandbox-shushu-s1-KR")
        self.assertEqual(tot(), 0)
        pid2, f = self._review(base, "2026-11-09", "s1", "KR", "분석 실수", team="shushu")       # 형식 검사 보완
        good = f.read_text()
        for bad, frag in ((good.replace(" (확보 2026-11-10T12:10:00+09:00)", ""), "확보 시각"),
                          (good.replace("https://example.com", "http"), "URL"),
                          (good.replace("판정: 분석 실수", "판정: 분석 실수가 아님"), "판정 이름 하나만"),
                          (good + "\n판정: 운·잡음", "정확히 하나"),
                          (good.replace("- 구간 안 일정 점검을 먼저 한다", "- 반도체 업종은 앞으로 항상 제외한다"), "고정")):
            f.write_text(bad)
            self.assertTrue(any(frag in e for e in self.LR.check(f)), (frag, self.LR.check(f)))
        f.write_text(good.replace("- 구간 안 일정 점검을 먼저 한다", "- 실적 발표 전에는 항상 일정표를 먼저 확인한다"))
        self.assertEqual(self.LR.check(f), [])

    def test_due_bundle_for_shushu_safe_copy(self):
        b = self.d / "results.json"
        mk = lambda pid, team, st, sc, watch=False, mode="실전": {"pick_id": pid, "team": team, "mode": mode, "round_date": "2026-11-09", "agent_id": pid.split("-")[4], "market": pid.split("-")[5], "name": "x", "status": st, "score": sc, "watch": watch}
        b.write_text(json.dumps({"picks": [mk("2026-11-09-shushu-s1-KR", "슈슈 팀 (Codex)", "final", -1.0), mk("2026-11-09-shushu-s2-KR", "슈슈 팀 (Codex)", "final", 0.5),
                                           mk("2026-11-09-shushu-s3-KR", "슈슈 팀 (Codex)", "held", -2.0), mk("2026-11-09-shushu-s4-KR", "슈슈 팀 (Codex)", "final", -0.3, True),
                                           mk("2026-11-09-claude-wood-KR", "로로 팀 (Claude)", "final", -1.0)]}, ensure_ascii=False))
        rv = self.d / "shu-reviews"
        self.assertEqual([r["pick_id"] for r in self.LR.due_bundle(b, "슈슈", rv)], ["2026-11-09-shushu-s1-KR"])
        (rv / "2026-11-09").mkdir(parents=True); (rv / "2026-11-09/s1-KR.md").write_text(self._valid("2026-11-09-shushu-s1-KR"))
        self.assertEqual(self.LR.due_bundle(b, "슈슈", rv), [])

    def test_round13_fixed_rule_layout_and_unreadable(self):
        LR = self.LR
        hit = lambda t: any(LR._is_fixed(t, x) for x in LR._FIXED_RULE.finditer(t))
        for t in ("- 구간 안 확정 일정 점검을 항상 체크리스트에 넣는다.", "- 하락 원인을 확인하지 못하면 항상 '괴리' 논리를 근거에서 빼고 판단한다.",
                  "- 절대 수익률보다 지수 대비 위험을 먼저 근거에 넣는다.", "- 매주 항상 일정표를 넣는다."):
            self.assertFalse(hit(t), t)
        for t in ("- 앞으로 반도체주는 사지 않는다.", "- 앞으로 바이오 종목은 무조건 뺀다.", "- 항상 2차전지주를 편입한다."):
            self.assertTrue(hit(t), t)
        root = self.d / "sandbox" / "repo" / "league"                                # 저장소 위 폴더 이름이 sandbox여도 실전 복기는 실전
        pid, f = self._review(root / "reviews/losses", "2026-11-05", "wood", "KR", "분석 실수")
        self.assertEqual(LR.check(f), [])
        _, g = self._review(self.d / "lg/reviews/losses", "2026-11-05", "wood", "KR", "분석 실수", team="sandbox-claude")
        import os; cwd = os.getcwd(); os.chdir(g.parent.parent)
        try:
            self.assertTrue(any("연습 폴더" in e for e in LR.check(Path("2026-11-05/wood-KR.md"))))   # 상대 경로로도 우회 못 함
        finally:
            os.chdir(cwd)
        with self.assertRaises(SystemExit):
            LR.due_bundle(self._bundle([]), "로로", self.d / "lg/reviews/losses", "연습")
        bad = root / "reviews/losses/2026-11-05/dalio-KR.md"; bad.write_bytes(b"\xc0\xc1 broken")
        (root / "reviews/losses/2026-11-05/burry-US.md").mkdir()
        self.assertTrue(LR.check(bad)[0].startswith("읽을 수 없는 파일"))
        s = LR.summary(self.d / "no-ledger", "2026-W45", 1, root / "reviews/losses")
        self.assertEqual(len(s["invalid"]), 2)

    def test_round14_named_fixed_rules_stamps_verdict_place_gfm(self):
        LR = self.LR
        hit = lambda t: any(LR._is_fixed(t, x) for x in LR._FIXED_RULE.finditer(t))
        for t in ("- 앞으로 SK하이닉스는 사지 않는다.", "- 엔비디아는 앞으로 절대 사지 않는다.", "- 반도체는 앞으로 제외한다.", "- 앞으로는 테슬라를 빼고 고른다.", "- 앞으로 바이오 종목은 무조건 뺀다."):
            self.assertTrue(hit(t), t)
        for t in ("- 앞으로 메모리 업종은 위험이 커서 뺀다.", "- 앞으로 반도체주는 근거가 약하니 넣지 않는다."):
            self.assertTrue(hit(t), t)
        for t in ("- 항상 일정표를 먼저 확인한다.", "- 항상 거시 일정을 넣는다.", "- 앞으로 매수 근거에 공시 확인을 넣는다.", "- 앞으로 반론 단계에서 반대 시나리오를 넣는다.",
                  "- 앞으로 관망 카드를 선택지에 넣는다.", "- 앞으로 외국인 수급 흐름을 판단에 넣는다.", "- 앞으로 출처 없는 숫자는 쓰지 않고 뺀다.", "- 앞으로는 촉매가 없는 종목은 피한다."):
            self.assertFalse(hit(t), t)
        reh = (ROOT / "league/sandbox/reviews/losses/2026-11-05/wood-KR.md").read_text()
        _, f = self._review(self.d / "sandbox/reviews/losses", "2026-11-05", "wood", "KR", "운·잡음", team="sandbox-claude")
        f.write_text(re.sub(r"(\d{4}-\d{2}-\d{2}T[\d:~]+)\+09:00", r"\1+00:00", reh))       # '출처 확인 못함'이 한 줄 있어도 시각 검사는 한다
        self.assertTrue(any("확보 시각" in e for e in LR.check(f)), LR.check(f))
        f.write_text(reh.replace("판정: 시장 전체 움직임", "(판정은 5절)").replace("## 5. 다음에 바꿀 점", "## 5. 다음에 바꿀 점\n판정: 시장 전체 움직임"))
        self.assertTrue(any("3절" in e for e in LR.check(f)), LR.check(f))
        self.assertTrue(LR.number_issues("종목 | 종가\n---|---\nA | 1,264,000\n"))

    def test_round16_habits(self):
        LR = self.LR
        hit = lambda t: any(LR._is_fixed(t, x) for x in LR._FIXED_RULE.finditer(t))
        for t in ("- 앞으로 일정 점검 항목에 선거를 넣는다.", "- 앞으로 낙폭만 보고 고른 종목은 뺀다."):
            self.assertFalse(hit(t), t)

    def test_every_universe_name_is_caught_as_stock(self):
        """대상 종목 이름이 지표·품목 낱말로 오인돼 주가가 새지 않는다(한국전력·SK가스·율촌화학·PEG 등, 17회차 검수)."""
        names = set()
        for f in [ROOT / "league/universe.json", *(ROOT / "league/universe").glob("*.json")]:
            d = json.loads(f.read_text())
            for mk in ("KR", "US"):
                v = d.get(mk) or {}
                if isinstance(v, dict):
                    names |= {x for x in v.values() if isinstance(x, str)} | (set(v) if mk == "US" else set())
        self.assertGreater(len(names), 100)
        for n in sorted(names):
            for t in (f"{n} 종가는 21,500이었다.", f"{n} 52주 고점은 25,000이었다.", f"{n}는 21,500에서 19,800으로 내렸다."):
                self.assertTrue(self.LR.number_issues(t), t)
            self.assertTrue(self.LR.number_issues(f"| 종목 | 종가 |\n|---|---|\n| {n} | 21,500 |\n"), n)

    def test_round18_habits(self):
        LR = self.LR
        hit = lambda t: any(LR._is_fixed(t, x) for x in LR._FIXED_RULE.finditer(t))
        for t in ("- 반도체 업종은 당분간 제외한다.", "- 삼성전자는 다시는 사지 않는다.", "- 앞으로 바이오주는 고르지 않는다."):
            self.assertTrue(hit(t), t)
        for t in ("- 앞으로 확정 일정이 있는데 방향을 모르면 관망을 넣는다.", "- 앞으로 하락장 반등 베팅은 새 촉매를 확인한 뒤에만 넣는다."):
            self.assertFalse(hit(t), t)
        for t in ("- 앞으로 거래량이 낮은 종목은 항상 제외한다.", "- 앞으로 하락 추세인 종목은 뺀다.", "- 앞으로 반등 기대는 근거에서 뺀다.", "- 앞으로 괴리는 근거에서 뺀다.",
                  "- 앞으로 새 촉매가 없으면 그 종목은 넣지 않는다.", "- 앞으로 하락 원인이 확인되지 않으면 그 종목은 후보에서 뺀다.",
                  "- 앞으로 이미 급등한 종목은 피한다.", "- 앞으로 외국인 매도가 몰린 종목은 피한다.", "- 앞으로 하락장에서는 고베타 종목을 넣지 않는다.",
                  "- 앞으로 실적 발표를 앞둔 종목은 피한다.", "- 앞으로 같은 업종 악재가 이틀 연속 나온 종목은 후보에서 뺀다."):
            self.assertFalse(hit(t), t)

    PRICE_TABLES = ("| 세션 | 종가 | 등락 |\n|---|---:|---:|\n| 11/4 | 1,393,000 | — |\n| 11/5 | 1,335,000 | -4.2% |",
                    "| 종목 | 11/5 종가 |\n|---|---|\n| 삼성전자 | 96,600 (-7.57%) |", "| 종목 | 11/5 종가 |\n|---|---|\n| 삼성전자 | 104,500 → 96,600 |",
                    "| 종목 | 고점 | 저점 |\n|---|---|---|\n| SK하이닉스 | 265만 | 113만 |",
                    "| 종목 | 11/4 종가 | 11/5 종가 |\n|---|---:|---:|\n| 삼성전자(005930) | 98,000 | 90,600 |",
                    "| 날짜 | 종가 | 등락 |\n|---|---|---|\n| 11/5(수) | 1,264,000 | -9.46% |", "| 종목 | 종가 |\n|---|---|\n| 엔비디아 (NVDA) | 132.45 |",
                    "| 종목 | 종가(천원) |\n|---|---|\n| SK하이닉스 | 1,264 |", "| 종목 | 종가(USD) |\n|---|---|\n| MU | 132.50 |",
                    "| 종목 | 배당락 전 종가 |\n|---|---|\n| GE Vernova | 345.20 |", "| 시점 | 종가 |\n|---|---|\n| D+1 거래일 | 1,264,000 |",
                    "| 날짜 | 종가 (전일 대비) |\n|---|---|\n| 11/5 | 1,264,000 (-9.46%) |", "| 종목 | 11/4 종가 |\n|-|-|\n| A | 98,000 |",
                    "종목 | 종가\n---|---\nA | 1,264,000\n", "| 날짜 | close |\n|---|---|\n| 11/4 | 1,264,000 |\n", "| 연도 | 종가 |\n|---|---|\n| 2025 | 1,700원 |\n",
                    "| 항목 | WTI 가격 |\n|---|---|\n| 11/4 | 82.5 |\n", "| 항목 | 가격 |\n|---|---|\n| 원·달러 | 1,264.5 |\n")
    PCT_TABLES = ("| 세션 | 등락률 |\n|---|---|\n| 11/4 | -4.2% |", "| 종목 | 등락 | 지수 대비 |\n|---|---|---|\n| 삼성전자(005930) | -7.57% | -5.1%p |",
                  "| 지표 | 11/4 | 11/5 |\n|---|---|---|\n| PER | 8.5배 | 7.7배 |\n| 순현금 | 5조 | 5조 |", "| 가정 | 기대 | 실제 |\n|---|---|---|\n| 수주 | 120척 | 95척 |",
                  "| 신호 | 전 | 후 |\n|---|---|---|\n| 외국인 순매도 | 350만 주 | 1,200만 주 |")

    NUM_OK = ('SK하이닉스는 -9.46%, 지수 대비 -7.36%p였다.', '11/4 15:50 픽을 잠갔다.', '매출 1,200억 원, 영업이익 350억 달러.', '52주 고점 대비 -30%.', '#### 2.1 미국 장', '### 2-1. 미국 장', '2026-11-05T15:30:00.5+09:00', 'HBM3E 12단 수요가 늘었다.', 'S&P 500은 -1.2%, 코스피 200은 -2.1%였다.', '베타 1.25, 상관계수 0.65.', 'PER 12.5배로 낮아졌다.', 'RSI 28로 과매도였다.', '3분기 실적과 2026년 가이던스.', '5거래일 연속 하락했다.', '원·달러 환율은 +0.8% 올랐다.', '10년물 금리는 +12bp 올랐다.', '1~2% 하락', 'SK하이닉스(000660)', '000660.KS 일봉', 'v2 지침', 'Q3 실적', '2위로 밀렸다', '3가지 이유', '1. 첫째', '외국인은 2조 1천억 원을 순매도했다.', '1,200만 주 거래', '가입자 1,000만 명', '20일선 아래로 내려갔다.', '확보 2026-11-08T04:22:46+09:00', '기사 11/5 10:03 작성', '2026-W46 주간', '3월 5일 발표', '2026년 3월', '11/5(수)', '시가총액 900조 원', '주가는 500억 달러 자사주 매입에도 빠졌다.', '배당수익률 3.2%', '확률 0.62', '1.2배', '-0.07%p', '+31.04%')

    def test_numbers_need_a_known_meaning(self):
        """운영자 결정(2026-11-08): 뜻을 확인한 숫자만 허용 — 원 가격·지표 수준값·단위 없는 숫자는 문장 꼴과 상관없이 막는다."""
        for tail in ("", "\n다음 줄", "\n"):
            for s in self.MONEY_BAD:
                self.assertTrue(self.LR.number_issues(s + tail), repr(s + tail))
            for s in self.NUM_OK:
                self.assertEqual(self.LR.number_issues(s + tail), [], repr(s + tail))
        for tb in self.PRICE_TABLES:
            self.assertTrue(self.LR.number_issues(tb), tb)
        for tb in self.PCT_TABLES:
            self.assertEqual(self.LR.number_issues(tb), [], tb)
        self.assertTrue(self.LR.number_issues("판매량은 120만 대에서 135만 대로 늘었다."))   # 방법 A: '만 대'는 쓰지 않는다
        for s in ("주가는 9만 대에서 횡보했다.",
                  "주가가 98,500일 때", "- 작성: 목표주가 1,500,000원", "환율은 1,442에 마감했다.", "WTI는 78.4로 내렸다.", "주당 1,444원", "45달러", "126만 원", "13만 초반", "130만대로 내려앉았다", "USD 45", "$182"):
            self.assertTrue(self.LR.number_issues(s), s)

    BATCH1_BAD = ("종가가 182,000일 때 손절했어야 했다","환율이 1,442일 때부터","WTI가 78.4일 때","주가가 182,000 회복에 실패했다","코스피가 2,580 달성 뒤 꺾였다","환율이 1,442 일시 돌파","주가는 182,000 개장 직후","182,000 배당락 뒤","환율 1,442 단기 고점","주가 182,000 대형주 중","주가 182,000 편입 직후","182,000 권고 수준","주가 182,000 명확한 지지선","환율 1,442 년중 최고",
"나스닥 18500","다우 42000까지","닛케이 38000","코스닥 720선","코스피 2580","S&P 5800","코스피 2580에서 2410으로","코스피 2650선","코스피 지수는 2,650점",
"주가 182.5K","목표가 250K","주가 182k","주가 1.2M 원","시총 $1.2B","매출 3.5B","2580pt",
"RSI 28로 18만 원까지 밀렸다","PER 12.5로 18만 원 수준","PER 12.5로 182000원","점수 182000",
"주가 182000대에서 버텼다","주가는 18만대까지","주가 18만대에서 16만대로 밀렸다","환율은 1,450대에서 머물렀다","코스피는 2,600대에서 움직였다","주가는 9만대에서 횡보했다","주가는 9만 대에서 횡보했다",
"주가가 8달러까지","주가가 10달러 아래로","주가 $5에서 $3로","주가 $10까지","주가 5원","주당 1달러 배당",
"주가는 2015에서 1990으로","금값 온스당 2050","코스피 2050포인트","종가 1995","$2026",
"종가 182,000 -3.1%","종가 182000 -3.1%","삼성전자 94,700 -3.2%로 마감","SK하이닉스 1,393,000 - 2.1%","종가 94,700 – 3일 연속 하락",
"주가가 94,700일 때 매수했다","주가가 182.5일 때 샀다",
"PER(주가 94,700원 ÷ EPS 5,000원) 18.9배","RSI(종가 94,700 기준) 28","베타(주가 182.5달러 시점) 1.2","PEG는 94.73달러에 마감했다","PEG 211",
"- 종목: 종가 182,000원","- 종목: ♦ 삼성전자 (005930) · 2026-11-05 라운드 · 기준 종가 94,700원","- 작성: 2026-11-08T11:30+09:00 (종가 94,700원 확인)",
"종가(182000)","고점(182500)에서","https://a.com/x,종가182,000원",)
    BATCH1_OK = ('오전 11시 30분 공시', '11월 4일 오후 12시 발표', '11월 5일 15시 20분 동시호가', '장중 13시경 급락', '22시 30분 CPI 발표', '23시 기준', '오전 9시 30분에 거래량이 몰렸다', '오후 3시 20분부터', '마지막 30분간 -1.4%', '15분봉 기준', '증권사 20여 곳', '50여 개 협력사', '100여 곳의 고객사', '50여 명 감원', '1만여 명', '인력을 1만 2,000명 줄인다', '3만 5천 명', '2026.11.04 공시에서', '2026.11.4.', 'iPhone 17 교체 주기', '아이폰 17 출시', 'RTX 5090 공급 부족', '보잉 737 MAX', 'Gemini 2.5', 'KODEX 200 ETF', 'TIGER 200', 'KRX 300 지수', 'DAX 40', 'CAC 40', 'Nasdaq-100', 'Dow Jones 30', '14나노 공정', '28나노', '12인치 웨이퍼', '3,000톤 감산', '18만 리터', '3,000평 부지', '2,000㎡', '1,000가구 분양', '2만 TEU', '20위권', '판정 근거는 3.', 'Snapdragon 8 Gen 3.', 'RSI(14) 28', 'RSI(14일) 28', 'PER(트레일링) 12.5', '1~2%', '1-2%', '3~5거래일', '5일 연속', '2025~2026년', 'FY2026', '3M은 -2.1%였다.', '- 에이전트: 미래광 (혁신형) v2', '- 종목: ♦ SK하이닉스 (000660) · 2026-11-05 라운드', '- 결과: -9.46% (지수 KOSPI -2.10%, 지수 대비 -7.36%p)', '- 작성: 2026-11-08T04:23:09+09:00', '에임드바이오(0009K0)')

    def test_parallel_review_batch1(self):
        """병렬 검수 1차(2026-11-08): 뜻 판별·허용·차단·흐름 검수자 4명이 찾은 누출과 오탐."""
        for t in self.BATCH1_BAD:
            self.assertTrue(self.LR.number_issues(t), t)
        for t in self.BATCH1_OK:
            self.assertEqual(self.LR.number_issues(t), [], t)
        d = self.d / "sx/reviews/losses/2026-11-09"; d.mkdir(parents=True)
        f = d / "dalio-US.md"; f.write_text(self._valid("2026-11-09-claude-dalio-US").replace("## 3. 판정", "| 11/4 | 557.07 |\n## 3. 판정"))
        inv = self.LR.summary(self.d / "no-ledger", "2026-W46", 1, self.d / "sx/reviews/losses")["invalid"]
        self.assertTrue(inv and not any("557" in e or "\n" in e for e in inv[0]["errors"]))   # 커밋되는 요약에 막힌 숫자를 싣지 않음

    BATCH2_BAD = ("환율 1,442 초과 시 외국인 매도","주가 182,000초과 구간","종가 182,000 평가 기준","환율 1,442 대 돌파","환율 1,442 대가 뚫렸다","종가 182,000 회의 직후","주가 182,000 주의 구간","주가 182,000 편이다","주가 182,000 단가","환율 1,442 일이다","종가 182,000 주","환율 1,442 분",
"주가 182,000대를 지켰다","주가는 18만대를 지켰다","주가 182000대가 무너졌다","주가 18만대의 지지선","환율 1,442대 돌파","주가가 18만 2천 대를","코스피 2,600대를 회복했다","환율은 1,450대를 넘었다","주가는 9만대였다","코스피는 2,600대이다","환율 1,400대 이상","주가는 9만 4천 대를 회복","주가 182.5대",
"환율이 1,442일 당시","환율이 1,442일 무렵","환율이 1,442일 땐","환율이 1,442일 시점","종가가 182,000일 것","적정가는 94,700일 것으로 봤다","목표주가 120,000일 가능성","주가가 182.5일 듯했다","주가는 94,700일 수도",
"Boeing 182","보잉 182.5","보잉 182달러","에어버스 150유로","아이폰 1442","RTX 182.5달러에 마감","VRTX 455.2달러","VRTX 455.2","보잉 214.3","iPhone 999달러",
"S&P5800","KOSPI2580","NASDAQ18500","W182000","1442won","182usd","182GBP","2580P","시총 1.2Bn","시총 3.5T 달러","182MM","182mil",
"주가 5 USD","주가 5 파운드","출처(https://a.com/x)182,000원에 마감","PER 12.5 → 182","베타 1.2에서 182로","가능성 182",
"주가 94,700 평가","목표가 120,000 평가 기준","구리 9,800 톤","휘발유 1,650 리터","주가 182.5 인치","94.73 TEU","94.73 주가 기준으로","주가 9만4,700 주가 기준",
"- 종목: ♦ 삼성전자 (005930) · 기준가 (94700) · 2026-11-05 라운드","- 종목: ♣ 엔비디아 (NVDA) · 기준가 (182.50)","종가(124500)","고점(124500)에서","주가는 2050 상반기 고점","코스피 2050 하반기","주가 1980~2050년","주가 21 시초가","PEG 211","- 종목: ♦ SK하이닉스 (000660) · 2026-11-05 라운드 · 목표 (1500000)", "주가는 18만 대로 밀렸고 판매는 늘었다", "목표주가를 18만 대 수준으로 낮췄다")
    BATCH2_OK = ('11/4, 11/5 이틀 동안', '실적은 11/4.', '마감은 15:30.', '15:30, 16:00 두 번', 'S&P 500.', 'S&P 500, 나스닥 -1%', '코스피 200, 코스닥 150 모두 하락', 'TIGER 200.', 'CAC 40.', 'Nasdaq-100.', '엔비디아 H100, B200 수요', 'GB200, MI300X 출하', 'Q3, Q4 실적', '지침 v2, v3 비교', 'iPhone 17.', 'iPhone 17, 갤럭시 S26', 'RTX 5090.', 'p_beat 0.55로 봤다', 'p_beat는 0.6이었다', '3,000명대', '100만 명대', '2만 TEU급 컨테이너선', '2026/11/04 기준', 'RTX 4090', '보잉 737 MAX', '5일 연속', 'PEG 1.0~1.3을 추정했다', 'PEG 1.2', 'RSI(14) 28', '- 종목: ♦ SK하이닉스 (000660) · 2026-11-05 라운드', '- 종목: ♣ 엔비디아 (NVDA) · 2026-11-05 라운드', 'HBM3E 12단', '3nm 공정', '25x', '16Gb', '3Q', '5G 장비', 'FY2026', '1,200명이', '5거래일째', '52주 신저가에', '2배나', '3분기엔', '20곳으로', '2,000명가량', '300명씩')

    def test_parallel_review_batch2(self):
        """병렬 검수 2차(2026-11-08): 넓힌 규칙의 새 구멍과 남은 오탐."""
        for t in self.BATCH2_BAD:
            self.assertTrue(self.LR.number_issues(t), t)
        for t in self.BATCH2_OK:
            self.assertEqual(self.LR.number_issues(t), [], t)
        import time
        for adv in ("상관(" * 3000, "확률(" * 3000):
            t0 = time.time(); self.LR.number_issues(adv[:6000], limit=10**6); self.assertLess(time.time() - t0, 0.5)

    BATCH3_BAD = ("주가 회복은 18만대에 그쳤다","주가가 18만대에 이르렀다","주가는 18만대에 달했다","주가 7만대에 그쳤다","주가 18만 대에 그쳤다","주가가 18만대로 주저앉아 손실이 확대됐다","주가는 18만대, 환율은 약세","주가는 결국 18만대.","목표가는 20만대 목표","주가 18만대 규모","주가는 9만대.","주가는 9만대, 시가총액은 줄었다","주가(9만대)","주가는 9만대로 주저앉았고 공매도는 늘었다","주가는 9만대로 물러섰고 거래량은 감소했다","13만대 목표주가","주가 13만 대 목표가 제시","주가는 13만 대 규모의 저항","주가 9만 대 계획","주가는 9만 대까지 늘",
"SPX5800","Kospi2580","WTI78.4","Brent78","JPY150","ETH3500","AAPL182","EUR182.5","USDJPY150.2","NVDA182.5","GOOGL211","x182.5","182 ETF","182.5E","1442H","182th","목표가 211E","주가 94.7E","종가 182Q","주가 182.5H","주가 2650G","94.7D","211x","https://a.com/x,182,000원","PEG 9만",
"목표가 211일 거라는 전망","주가가 182일 거라고 봤다","종가가 211일 리 없다","주가 211일 줄 알았다","주가 211일까지","종가 (124500)","고점 (124500)에서","현재가(124500)","평균가(124500)","매수가(124500)",)
    BATCH3_OK = ('최근 20일 수익률은 -12%였다', '60일 수익률 -18%', '20일 지수 대비', '11월 1~20일 수출 +5%', '100GW 규모 데이터센터', '500MW 원전', '300mm 웨이퍼', '500km 주행', '52주의 신저가', '13F상 애플 비중', '13F(2026-06-30) 상위', '10-K 공시', '8-K', '2026E EPS', '2026H2', '3Q', '1H', '5G', '4D', '3x', '2nd', '3nm', '16Gb', 'HBM3E', 'H100', 'B200', 'GB200', 'FY2026', 'v2', 'Q3', 'SK하이닉스(000660)', '삼성전자 (005930)', '현대백화점(069960)', '5일 연속', 'PEG 1.2')

    def test_parallel_review_batch3(self):
        """병렬 검수 3차(2026-11-08): '대'는 판매·생산 문맥 증거가 있을 때만, 지표·통화·티커에 붙은 숫자, 괄호 코드는 종목명 바로 뒤만."""
        for t in self.BATCH3_BAD:
            self.assertTrue(self.LR.number_issues(t), t)
        for t in self.BATCH3_OK:
            self.assertEqual(self.LR.number_issues(t), [], t)

    BATCH4_BAD = ("누적 100만 대 돌파", "전기차 100만 대 시대", "드론 10만 대", "KO96", "MU95", "BRK557",   # 판매 증거 없는 '만 대'·두 자리 티커 가격은 막는 쪽으로
                  "외국인이 팔면서 18만대로 밀렸다","외국인 팔자가 이어지며 18만대에 그쳤다","기관이 비중을 줄이며 18만대까지 내려왔다","공급 과잉 우려가 번지자 18만대에서 버티지 못했다","재고 부담에 18만대로 주저앉았다","수출 둔화 소식에 18만대 초입까지 밀렸다","주가는 -3.2% 밀려 판매 둔화 속 18만대에 그쳤다","주가는 실적 발표 뒤 크게 흔들렸고 판매 부진 우려까지 겹치며 18만대로 내려앉았다",
"SPY580","QQQ482","SOXX230","XAU2650","Gold2650","삼성전자는 판매 부진에 9만대까지 밀렸다","현대차는 판매 둔화 우려로 19만대에서 출발했다","기아는 내수 판매가 꺾이자 9만대로 내려앉았다","현대차 주식은 판매 부진에 19만 대로","현대차(005380)는 수출 둔화에 19만대","주가는 3.2% 내린 뒤 판매 둔화 탓에 9만대에 그쳤다","주가는 1.2배 수준이지만 판매 둔화로 19만 대에 머물렀다","외국인 팔자에 19만대까지 내려왔다","인도 증시 약세 속 19만대","수출주 약세에 19만대","등록 종목 중 19만 대","판매 둔화로 19만 대에 그친 종목","판매 부진 속 19만대, 주가 기준 연중 최저", "KOSPI2500", "누적 18만대로 밀렸다", "주가 18만 대 목표")
    BATCH4_OK = ('S&P500은 -1%.', 'KOSPI200.', 'Gen2', 'ARM64', 'USB4', 'RTX5090', 'GE9X', 'TIGER 미국S&P500 ETF', '800G 광모듈 수요', '1.6T 트랜시버 수요', 'GS25 매출')

    def test_parallel_review_batch4(self):
        """병렬 검수 4차(2026-11-08): '만 대'는 판매·생산 낱말이 숫자에 붙어 있을 때만, 문장 경계는 소수점에서 끊지 않음, 붙여 쓴 지수 이름."""
        for t in self.BATCH4_BAD:
            self.assertTrue(self.LR.number_issues(t), t)
        for t in self.BATCH4_OK:
            self.assertEqual(self.LR.number_issues(t), [], t)

    BATCH5_BAD = ("주가는 결국 9만대 판매 부진 우려를 반영했다", "삼성전자는 장중 9만대 판매 부진 소식에 흔들렸다", "주가는 한 달 내내 19만대 생산 차질 우려에 갇혔다", "인도는 8만대에서 버텼다", "인도 8만 대",
                  "현대자동차는 18만대에 그쳤다","현대자동차는 18만대가 무너졌다","자동차 18만대까지 추락","누적 18만대 붕괴","공장 18만대 돌파","증권사 목표는 18만대로 낮아졌다","목표는 18만대로 하향됐다","증권가 목표는 25만대","컨센서스는 18만대","전망치는 25만대로 하향",
"증권가는 목표 18만대로 올려 잡았다","삼성전자 목표 18만대로 상향","증권사 목표는 18만 대로 낮아졌다","목표 18만 대 제시","목표의 18만대","컨센서스는 18만대였다","증권가 컨센서스 18만대","전망치 18만대","분할 매수 계획은 9만대에서 시작했다","매수 계획: 9만대","계획 9만대 진입","외국인은 비중을 9만대로 늘린","매수 단가를 9만대로 늘린", "연간 30만 대 목표를 20만 대로 낮췄다", "주가 판매 18만대", "KO96")
    BATCH5_OK = ('S&P500', 'ARM64')

    def test_parallel_review_batch5(self):
        """병렬 검수 5차(2026-11-08): '만 대' 증거는 판매 낱말(기간·괄호·표 칸 허용)이 붙거나 판매 동사가 뒤에 올 때, 목표·컨센서스·회사명 속 '자동차'는 증거가 아님."""
        for t in self.BATCH5_BAD:
            self.assertTrue(self.LR.number_issues(t), t)
        for t in self.BATCH5_OK:
            self.assertEqual(self.LR.number_issues(t), [], t)
        import time
        t0 = time.time(); self.LR.number_issues("\n" * 6000); self.assertLess(time.time() - t0, 0.5)

    MAN_DAE = ("종가 1,250억 원", "주가는 18만 권에서", "주가 1조 원", "목표주가 9만 평가 기준", "주가 9만 평가 손익", "9만 편이", "9만 척도", "주가가 211일 수도 있다", "주가가 211일 수밖에", "주가가 182일 테고", "주가가 182일 만큼", "주가는 211일 터", "주가가 211일 바에야", '판매량은 120만 대, 1년 전보다 +12%였다.', '판매 10만여 대', '10월 미국 판매가 8만 2천 대', '46만 2,000대 인도', '판매가 8만 대로 늘었다', '인도량은 46만 대로 늘었고 예상치 47만 대에 못 미쳤다', '생산 120만 대로 줄였다', '연간 200만 대까지 늘린다', '120만 대를 팔았다', '판매량이 3만 대 줄었다', '인도량이 2만 대 늘었다', '판매가 1만 대 감소했다', '판매량은 46만 대를 기록했다', '인도량 46만 대를 넘었다', '판매량은 46만 대였다', '판매는 8만 대 안팎이다', '46만 대로 집계됐다는 판매 통계', '인도량은 46만 대로 예상치 47만 대에 못 미쳤다', '판매량은 120만 대에서 135만 대로 늘었다', '10월 미국 판매가 8만 2천 대로 전년 대비 +6%였다', '판매 120만 대', '1.2만 대 판매', '올해 120만 대 판매 목표', '120만 대를 인도했다', '판매가 120만 대에 그쳤다', '조지아 공장의 연간 30만 대 목표', 'HMGMA 연산 30만 대', '로봇 1만 대 보급', '인도 대수는 46만 대다', '판매 대수는 8만 대였다', '생산 대수가 30만 대로 줄었다', '판매량은 46만 대', '공장의 연간 30만 대 판매 목표', '120만 대 판매', '판매를 120만 대로 늘린다', '현대차 판매 19만대', '현대차는 19만대 출하', '연간 목표 18만대', '올해 목표 18만대', '판매 목표 120만 대', '미국 판매는 10월 8만 2천 대로 전년 대비 +6%였다', '인도량은 2분기 38만 대에서 3분기 46만 대로 늘었다', '- 3분기 인도: 46만 2천 대 (예상 47만 대)', '가격 인하에도 판매는 46만 대에 그쳤다', '현대차는 미국 판매 8만 대를 기록했지만 코스피 대비 -3%p였다', '시가총액 1위 테슬라의 인도량은 46만 대였다', '| 3분기 인도량 | 46만 대 |', '인도량(46만 대)은 예상치를 밑돌았다', '연간 생산능력을 30만 대에서 50만 대로 늘린다', '리콜 대상은 12만 대다', '12만 대를 리콜한다', '3만 대 규모의 리콜',)

    def test_man_dae_counts_are_not_written(self):
        """운영자 결정(2026-11-08, 방법 A): '만 대'는 가격대와 구분할 수 없어 모두 막고, 기간·비교 기준과 변화율로 쓰게 안내한다."""
        for t in self.MAN_DAE:
            self.assertTrue(self.LR.number_issues(t), t)
        for t in ("3분기 판매 대수, 전년 동기 대비 +6%", "10월 미국 판매 대수는 전년 같은 달 대비 +6%였다", "인도량은 시장 예상 대비 -2%였다", "리콜 대상 대수는 직전 분기 대비 2배"):
            self.assertEqual(self.LR.number_issues(t), [], t)
        reh = (ROOT / "league/sandbox/reviews/losses/2026-11-05/wood-KR.md").read_text()
        _, f = self._review(self.d / "sandbox/reviews/losses", "2026-11-05", "wood", "KR", "운·잡음", team="sandbox-claude")
        f.write_text(reh.replace("## 3. 판정", "- 판매 120만 대였다.\n## 3. 판정"))
        self.assertTrue(any("전년 동기 대비" in e for e in self.LR.check(f)))   # 안내 문구

    def test_number_check_is_fast(self):
        import time
        for adv in ("1만" * 3000, "1조1만" * 1500, "1,000," * 1000, "12.5배 " * 800, "2026-11-05 " * 500, "가" * 6000, "1만대" * 2000, "1만 대 " * 1200):
            t0 = time.time(); self.LR.number_issues(adv[:6000], limit=10**6); self.assertLess(time.time() - t0, 0.5)

    MONEY_BAD = ("삼성전자는 환율이 급등해 98,500에 마감했다.", "삼성전자는 환율이 오르며 98,500에 마감했다.", "엔비디아는 금리가 오르고 182.50에 마감했다.", "삼성전자는 장 막판 환율이 급등해 98,500에 마감했다.", "삼성전자는 환율이 급등해 98,500에서 92,000으로 밀렸다.",
                 "삼성전자는 0.8% 올라 98,500에 마감했다.", "SK하이닉스는 오늘 환율이 1,450을 넘자 1,393,000에 마감했다.", "SK하이닉스는 장 막판 환율이 1,450을 넘자 1,393,000에 마감했다.", "엔비디아는 장 마감 직전 VIX가 25를 넘자 94.73에 마감했다.", "SK하이닉스는 미국 금리가 4.5를 넘자 1,393,000에 마감했다.", "- SK하이닉스: 환율 1,450 돌파 뒤 1,393,000에 마감",
                 "삼성전자는 이날 환율이 1,460을 찍은 뒤 98,500에 마감했다.", "SK하이닉스는 장중 1,420,000까지 오른 뒤 1,393,000에 마감했다.",
                 "SK하이닉스는 환율 1,450 돌파 뒤 1,393,000에 마감했다.", "엔비디아는 VIX가 25를 넘자 94.73에 마감했다.", "삼성전자는 환율이 1,450을 넘자 102,000에서 98,000으로 밀렸다.", "테슬라는 금리 4.5 돌파 후 250.10으로 출발했다.", "엔비디아 주가는 금리 4.5 돌파 뒤 94.73에 마감했다.",
                 "SK하이닉스는 장중 1,450,000까지 뛴 뒤 1,393,000에 마감했다.",
                 "SK하이닉스는 이날 1,393,000에 마감했다.", "주가는 이날 94.73에 마감했다.", "엔비디아는 이날 94.73으로 출발했다.",
                 "KO는 94.10으로 출발했다.", "KO는 94.10에서 출발했다.", "KO는 94.73에 끝났다.", "KO는 94.73에 거래됐다.",
                 "엔비디아는 180.50에서 174.78로 약 3% 하락했다.", "엔비디아는 180.50에서 174.78로 다시 밀렸다.", "하이닉스는 1,264,000에서 1,144,400으로 크게 밀렸다.", "엔비디아는 180.50에서 174.78까지 3% 넘게 빠졌다.", "주당 1,200원을 기록한 주가",
                 "SK하이닉스는 126만 선에서 114만 선으로 밀렸다", "DPS: 1,300원, 주가는 120,500원", "98.20에서 91.30으로 움직였다", "SK하이닉스는 120만 선마저 내줬다", "1,144,000에서 끝났다",
                 "배당수익률은 DPS 1,444원, 120,000원 기준 1.2%였다.", "배당금 1,444원, 120,000원에 마감했다.", "SK하이닉스는 1,264,000에서 1,132,000으로 붕괴했다.", "엔비디아는 152.30에서 141.10까지 솟구쳤다.", "삼성전자는 7만 선이 무너졌다.", "SK하이닉스는 130만 선 아래로 내려갔다.", "SK하이닉스는 130만대로 내려앉았다.",
                 "SK하이닉스는 1,264,000에서 1,144,000으로 폭락했다.", "엔비디아는 182.50에서 171.20으로 치솟았다.", "SK하이닉스는 140만에서 126만으로 무너졌다.", "엔비디아는 182.50에서 171.20으로 급반등했다.",
                 "배당 기대에도 KT&G는 120,000원에 마감했다.", "고배당주인 KT&G는 120,000원으로 밀렸다.", "배당락 뒤 코카콜라는 $68.20까지 밀렸다.", "배당주 코카콜라는 68.20달러에 마감했다.", "SK하이닉스는 552,000에서 500,000으로 밀려났다.", "엔비디아는 152.30에서 148.10으로 꺾였다.", "엔비디아는 11/4 152.30에서 출발해 11/5 148.10까지 밀렸다.", "SK하이닉스는 140만 선에서 126만 선으로 밀렸다.", "SK하이닉스는 140만 고점에서 밀렸다.",
                 "SK하이닉스는 152.30에서 140.10까지(-8.0%) 밀렸다.", "KO는 94.80에서 94.73(-0.07%)으로 내렸다.", "하이닉스는 1,396,000에서 1,264,000까지 내려갔다.", "152.30에서 140.10까지 밀리며", "152.30에서 이틀 새 140.10으로 밀렸다.", "하이닉스는 11/4(152.30)에서 11/5(140.10)으로 내렸다.", "솔브레인도 140.10에 마감했다.",
                 "9.46% 내렸다. 1,264,000에 마감했다.", "HMM은 고점 23,450 대비 18% 낮다.", "IBM은 저점 251.30까지 밀렸다.", "DL은 고가 52,300을 찍고 밀렸다.", "디어유가 81,300에 마감했다.", "배당 기대에 1,396,000 고점에서 밀렸다.",
                 "한국전력 종가는 21,500이었다.", "한국전력 52주 고점은 25,000이었다.", "SK가스 종가는 182,000이었다.", "KODEX 고배당 종가는 12,300이었다.",
                 "SK하이닉스 종가는 1,262,000이었다.", "판매 부진에 종가는 1,262,000이었다.", "삼성전자 고점은 98,000이었다.",
                 "삼성전자는 98,000에서 90,600으로 -7.57% 밀렸다.", "SK하이닉스는 1,396,000에서 이틀 만에 1,264,000으로 내렸다.", "엔비디아는 11/4 182.50에서 11/5 171.20으로 내렸다", "11/4 1,396,000 → 11/5 1,264,000", "1,396,000(11/4)에서 1,264,000(11/5)으로 내렸다", "1,396,000에서 1,264,000이 됐다", "배당 기대에 주가는 126만 원이었다.",
                 "182달러에 마감했다.", "주가는 182.50달러였다.", "목표주가 200달러",
                 "AI 칩 대장주 엔비디아 가격은 182.50이었다.", "칩 업체 엔비디아 가격은 182.50에서 171.20으로 내렸다.", "메모리 대장주 가격은 1,264,000이었다.", "구리 관련주 가격은 24.50이었다.",
                 "인텔은 24.50에서 21.30으로 내렸다.", "마이크론은 98.5에서 92.1로 내렸다.", "마이크론은 105.20 → 97.84로 밀렸다.", "인텔 24.50 → 21.30",
                 "SK하이닉스는 140만에서 125만으로 내렸다.", "외국인 매도에 126만에서 119만까지 밀렸다.", "환율 부담에 1,264,000에 마감했다.",
                 "배당 기대에 1,264,000에서 1,180,000으로 내렸다.", "매출 실망에 92,100에서 85,000으로 떨어졌다.", "환율 부담에 92,100에서 85,000까지 밀렸다.", "금리 인상 우려로 245.30에서 221.10으로 내렸다.", "판매 부진에 245.30 → 221.10", "이익 전망 하향 뒤 92,100 → 85,000.", "할 수 있었지만 92,100에서 85,000으로 내렸다.",
                 "주당 1,200억 원", "126만 원", "1,250,000원", "주가는 환율 1,450원 돌파에 흔들렸다.",
                 "98,500에서 92,100까지 밀렸다.", "98,500→92,100으로 하락", "98,500 → 92,100 (−6.5%)", "NVDA 182.5 → 171.2", "시장가 92,100", "가격대 92,000~95,000", "SK하이닉스 주식은 가격이 1,250,000이었다.", "지수가 밀리자 SK하이닉스는 1,264,000에서 1,144,000으로 빠졌다.",
                 "SK하이닉스는 1,264,000에서 1,144,000으로 빠졌다.", "엔비디아는 182.50에서 179.20으로 내렸다.", "주가가 1,980,000 고점에서 내려왔다.",
                 "- 고점(2026년 3월) 2,920,000 대비 -52.3%.", "- 고점은 2024년 7월 2,920,000이었다.", "- 종가는 2026년 11월 5일 1,250,000이었다.", "- 52주 고점은 2026년 3월의 2,920,000이었다.", "- 고점은 3월의 2,920,000.", "1,250,000(-9.46%)에 마감했다.", "356.10(+31.04%)에 마감했다.", "종가(352,800)",
                 "1,393,000원에서", "45달러로", "120,000원이다", "1,400원선", "5만 원", "45 USD", "KRW 1,393,000", "￦1000", "$45", "12$", "45불",
                 "목표가 150,000", "종가 1,393,000", "종가는 1,393,000", "종가가 1393000", "종가: 1,393,000", "종가(1,393,000)", "종가 45.20", "주가 1,393,000",
                 "고점 1,393,000에서", "주가 120선을 내줬다", "주가 187", "종가가 45.2로", "SK하이닉스는 1,393,000에 마감했다", "주가가 13만선", "주가는 13만",
                 "시초가 1,350,000", "고가 1,400,000", "현재가 1,393,000", "주당 187.50", "가격은 187.50", "주가도 1,393,000", "주가는 약 1,393,000", "주가 약 139만",
                 "주가는 한때 1,400,000까지", "종가 기준 1,393,000", "종가로 1,393,000", "187.50에 마감", "187.50으로 마감", "187에 마감", "187.5에 거래를 마쳤다",
                 "13만9천에 마감", "1,393,000에 장을 마쳤다", "190,000원가량", "190,000원가까이 밀렸다",
                 "187.50에서 거래를 마쳤다", "189에서 장을 마쳤다", "187.50에서 마감", "187.50에 장 마감", "187.50에 장마감", "1,393,000으로 하락 마감",
                 "187.50으로 상승 출발", "13만~14만원 박스권", "45~50달러 구간", "목표주가 150,000",
                 "주가는 135만~140만 박스권", "주가는 1,350,000~1,400,000 박스권", "목표가를 160만으로 낮췄다", "주가를 1,393,000까지 끌어내렸다",
                 "주가는 장중 1,350,000까지 밀렸다", "주가가 장 초반 1,350,000을 찍었다", "주가는 다음 날 1,350,000", "187.50 마감", "187.5에 끝났다",
                 "187.50로 출발했다", "1,393,000에 시작했다", "신고가 1,400,000",
                 "주가는 결국 1,350,000까지 밀렸다", "주가는 하루 만에 1,350,000까지 밀렸다", "주가는 다시 245.30으로 내려왔다", "주가는 장 막판 1,350,000까지 밀렸다",
                 "종가는 그날 245.30이었다", "종가는 전일보다 낮은 1,350,000이었다", "평균 매수가는 결국 1,393,000",
                 "매수가 245.30이었다", "기준가 1,393,000", "주가는 5일 1,350,000으로 밀렸다", "주가는 11월 5일 1,350,000", "주가는 11/5 1,350,000",
                 "| 기준 종가 | 1,393,000 |", "종가=1,350,000", "매수 평균단가 1,393,000", "매수 단가 1,393,000", "적정가 1,800,000", "공모가 25,000",
                 "목표주가는 이후 1,500,000으로 하향됐다", "최고가는 결국 1,400,000이었다", "고점은 8월 1,450,000이었다", "1,350,000선에서 마감했다", "135만선에 마감했다",
                 "SK하이닉스는 1,393,000 원으로 떨어졌다", "- **종가**: 1,393,000", "**종가** 1,393,000", "- 종가 → 1,350,000", "종가(11/5) 1,350,000",
                 "주가는 결국 1,350,000 아래로 내려갔다", "주가는 하루 만에 130만대로 내려앉았다", "주가는 1주일 만에 1,350,000까지 밀렸다",
                 "종가는 2.1% 내린 1,363,000이었다", "테슬라는 245불에 거래됐다", "진입가 1,393,000", "245.30에 거래됐다", "주가는 13만 대로 밀렸다",
                 "종가 1,335,000(-4.2%)", "종가는 1,335,000 (-4.2%)이었다", "종가 1,335,000은 20일선 아래였다", "주가 1,350,000이 무너졌다",
                 "종가 1,393,000 대비 -4.2%", "매수가 245.30 대비 -6.2%", "주가는 1,350,000 이탈 뒤 밀렸다", "주가는 1,400,000 돌파에 실패했다",
                 "주가가 200불을 밑돌았다", "1,335,000에 마쳤다", "1,393,000에 거래를 시작했다", "**1,335,000**에 마감했다", "종가 ~1,335,000",
                 "종가 -> 1,335,000", "종가 `230.10`", "삼성전자 종가 96,600 기준으로 PER은 12배였다", "마이크론 주가는 245.30 정도였다",
                 "삼성전자 주가는 96,600 전후였다", "삼성전자 주가는 96,600 하회 뒤 반등하지 못했다", "삼성전자 종가는 96,600 / 89,000이었다",
                 "마이크론 종가 245.30 vs 기준 263.80", "엔비디아 주가는 180.25 하락 마감", "삼성전자 주가 96,600 대(-7.57%)",
                 "주가는 11월 5일 69,100을 기록했다", "주가는 결국 69,100을 내줬다", "주가는 결국 231.40이 됐다", "주가가 다시 72,000을 넘지 못했다",
                 "주가는 끝내 7만을 지키지 못했다", "목표주가를 일제히 95,000으로 낮췄다", "지지선 69,000이 깨졌다", "저항선 75,000을 넘지 못했다",
                 "종가는 11/5에 1,264,000이었다", "삼성전자 주가는 11/5에 53,000까지 밀렸다", "주가는 11월 6일에 1,132,000으로 더 빠졌다",
                 "주가는 7월에 1,800,000을 찍었다", "52주 고점인 1,800,000에서 -30%였다", "심리적 지지선인 100만이 깨졌다", "지지선이던 120만이 무너졌다",
                 "고점이었던 1,800,000 대비 -30%였다", "목표주가 하향(210만→180만)이 3건 나왔다", "목표주가 하향: 210만 → 180만",
                 "종가 변화: 1,393,000 → 1,261,000", "주가 하락(1,393,000→1,261,000)은 지수보다 컸다", "주가 수준(1,393,000)은 높았다",
                 "목표주가 컨센서스는 180만이다", "목표주가 컨센서스는 1,800,000이었다", "주가는 마이크론보다 먼저 1,144,000으로 밀렸다", "주가는 시간외에서 96.5였다",
                 "주가는 1,300,000 주변에서 횡보했다", "주가는 130만 내외였다", "주가는 182.5 인근에서 멈췄다", "주가는 1,300,000 박스권에 갇혔다",
                 "주가는 20일선 1,450,000을 깼다", "주가는 1,264,000쯤이었다", "주가가 126만일 때", "주가는 1,264,000인 상태였다",
                 "종가 1,264,000보다 낮았다", "목표주가를 KB증권은 1,800,000으로 낮췄다", "NVDA 목표주가를 Citi가 220.5로 낮췄다",
                 "- 주가: 1,180,000", "- 엔비디아 종가 180.25", "- 시가총액 860조, 주가 1,180,000", "종가(KRX)는 1,180,000이었다",
                 "주가(종가)는 1,180,000으로 밀렸다", "종가(11/5 기준)는 1,180,000이었다", "지지선으로 본 1,200,000 아래로 내려갔다", "고점으로 본 1,800,000을 넘지 못했다",
                 "- 고점(260만) 대비 반 토막이다", "- 목표주가(200만)는 비현실적이었다", "- 종가(126만 4천)는 지수보다 나빴다", "- 지지선(120만 부근)이 깨졌다",
                 "- 고점(약 2,650,000) 대비 -52.3%", "- 엔비디아 고점(약 212.19) 대비 -14%", "- 주가는 결국 126만 4천이 됐다",
                 "저점이라고 본 1,300,000 아래로 더 빠졌다", "지지선이라던 1,300,000이 깨졌다", "고점이라는 2,650,000에서 반 토막 났다", "저점이라 본 1,300,000 …",
                 "종가 – 1,264,000", "종가 ≒ 1,264,000")
    def test_failed_review_file_is_due_again_and_corrected_score_excluded(self):
        row = self.LR.due(self.d)[0]
        p = {x["pick_id"]: x for x in L.read_ledger(self.d, "picks")}[row["pick_id"]]
        f = self.LR.review_path(self.d, p); f.parent.mkdir(parents=True, exist_ok=True); f.write_text("쓰다 만 파일")
        self.assertIn(row["pick_id"], [r["pick_id"] for r in self.LR.due(self.d)])
        f.write_text(self._valid(row["pick_id"]))
        L.append(self.d, "scores", {**L.latest_scores(self.d)[row["pick_id"]], "score": 0.4})
        s = self.LR.summary(self.d, L.iso_week(date.fromisoformat(row["round_date"])))
        self.assertIn(row["pick_id"], [c["pick_id"] for c in s["corrected"]])


    def test_known_close_from_ledger_is_blocked_in_any_phrasing(self):
        row = self.LR.due(self.d)[0]
        p = {x["pick_id"]: x for x in L.read_ledger(self.d, "picks")}[row["pick_id"]]
        f = self.LR.review_path(self.d, p); f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(self._valid(row["pick_id"]))
        self.assertEqual(self.LR.check(f), [])
        c = self.LR._known_closes(f)[0]
        f.write_text(self._valid(row["pick_id"]).replace("## 3. 판정", f"참고로 그날 숫자는 {c} 근처였다\n## 3. 판정"))
        self.assertTrue(any("원장에 기록된" in e for e in self.LR.check(f)))

    def test_known_close_man_unit_and_two_decimal_forms(self):
        tmp = Path(tempfile.mkdtemp())
        with unittest.mock.patch.object(self.LR.L, "read_ledger", side_effect=lambda d, n: [{"round_date": "x", "agent_id": "a", "market": "KR", "ticker": "T"}] if n == "picks" else [{"market": "KR", "ticker": "T", "close": 1264000}, {"market": "KR", "ticker": "T", "close": 180}]):
            ks = self.LR._known_closes(tmp / "a" / "b" / "c" / "x" / "a-KR.md")
        for v in ("126.4만", "126만 4천", "126만 4,000", "126만4000", "1,264,000", "1,264,000.0", "180.00"):
            self.assertIn(v, ks)

    def test_known_close_does_not_collide_with_dates_and_catches_unit_like_suffixes(self):
        row = self.LR.due(self.d)[0]
        p = {x["pick_id"]: x for x in L.read_ledger(self.d, "picks")}[row["pick_id"]]
        L.append(self.d, "prices", {"market": p["market"], "ticker": p["ticker"], "session": "2026-10-01", "close": 2026, "status": "final", "source": "SAMPLE"})
        L.append(self.d, "prices", {"market": p["market"], "ticker": p["ticker"], "session": "2026-10-02", "close": 1264000, "status": "final", "source": "SAMPLE"})
        f = self.LR.review_path(self.d, p); f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(self._valid(row["pick_id"]).replace("## 3. 판정", "- 작성: 2026-11-10T11:30:00+09:00\n## 3. 판정"))
        self.assertEqual(self.LR.check(f), [])
        for s in ("그때 1,264,000일 때 PER은 9배였다", "그날 1,264,000 주변이었다", "당시 2,026이었다"):
            f.write_text(self._valid(row["pick_id"]).replace("## 3. 판정", s + "\n## 3. 판정"))
            self.assertTrue(any("원장에 기록된" in e for e in self.LR.check(f)), s)

    def test_known_close_ignores_ticker_header_and_urls(self):
        row = self.LR.due(self.d)[0]
        p = {x["pick_id"]: x for x in L.read_ledger(self.d, "picks")}[row["pick_id"]]
        L.append(self.d, "prices", {"market": p["market"], "ticker": p["ticker"], "session": "2026-10-03", "close": 352800, "status": "final", "source": "SAMPLE"})
        f = self.LR.review_path(self.d, p); f.parent.mkdir(parents=True, exist_ok=True)
        f.write_text(self._valid(row["pick_id"]).replace("\n\n## 1.", "\n- 종목: ♦ 가상 (352800) · 라운드\n\n## 1.", 1).replace("https://example.com", "https://example.com/news?idxno=352800"))
        self.assertFalse(any("원장에 기록된" in e for e in self.LR.check(f)))   # 머리글 티커·URL 숫자는 원장 종가와 대조하지 않는다(가상 코드는 숫자 규칙이 따로 막음)


class ReviewsOnSite(unittest.TestCase):
    """운영자 요청 2026-11-16: 주간 복기 요약을 리그 화면에 — 사이트에만 싣고 공유 결과 묶음에는 넣지 않는다."""
    def test_reviews_alias_price_filter_and_not_in_bundle(self):
        import dashboard_data as D, build_play as BP
        base = Path(tempfile.mkdtemp(prefix="league-tests-")) / "league"
        shutil.copytree(ROOT / "league", base, ignore=shutil.ignore_patterns("reviews", "public", "sandbox"))
        d = base / "reviews" / "2026-W46" / "claude"; d.mkdir(parents=True)
        (d / "summary.json").write_text(json.dumps({"week": "2026-W46", "note": "결론", "common": [{"summary": "공통", "agents": ["buffett"]}],
            "agents": [{"agent_id": "buffett", "status": "cooldown", "one_line": "11/06 종가 188,700원에서 샀다",
                        "signals": [{"summary": "직전 흐름 미점검", "n": 3}, {"summary": "목표가 $250", "n": 2}]}]}, ensure_ascii=False))
        r = D.reviews(base)
        a = r[0]["agents"][0]
        self.assertEqual(a["agent_id"], L.load_config(base)["public_alias"]["claude"]["buffett"])      # 실존 인물 id 대신 별칭
        self.assertEqual(a["nickname"], "뚝심이")
        self.assertEqual(a["one_line"], "")                                                            # 원 가격 문장은 뺌
        self.assertEqual([x["summary"] for x in a["signals"]], ["직전 흐름 미점검"])
        self.assertEqual(r[0]["common"][0]["who"], ["뚝심이"])
        self.assertNotIn("reviews", D.bundle(base=base))                                               # 공유 묶음(슈슈 사본)에는 없음
        self.assertEqual(BP.table_data(base=base)["reviews"][0]["week"], "2026-W46")                     # 사이트 데이터에는 있음


class WatchCashV22(unittest.TestCase):
    """규칙 v2.2(2026-11-23 라운드부터, 운영자 결정 2026-11-17): 관망 = 현금 0%, 초과 = −지수,
    주 1회 제한 대신 시장별 주 2건 이상 실제 종목(남은 개장일로 못 채우면 관망 거부), 원본 접수 마감 08:55."""
    def test_cash_scoring_from_1123_only(self):
        d = new_league(); enable_v22(d / "config.json")
        price(d, "KR", "KOSPI", "2026-11-20", 2000.0); price(d, "KR", "KOSPI", "2026-11-23", 1960.0)
        price(d, "KR", "KOSPI", "2026-11-13", 2000.0); price(d, "KR", "KOSPI", "2026-11-16", 1960.0)
        cfg, pi, ca = L.load_config(d), L.price_index(d), L.corporate_actions(d)
        new = L.evaluate_pick(pick(d, "buffett", "2026-11-23", "KR", "WATCH"), pi, cfg, date(2026, 11, 24), ca)
        self.assertEqual((new["status"], new["score"], new["benchmark_return"], new["score_excess"]), ("final", 0.0, -2.0, 2.0))
        old = L.evaluate_pick(pick(d, "lynch", "2026-11-16", "KR", "WATCH"), pi, cfg, date(2026, 11, 17), ca)
        self.assertEqual((old["score"], old["score_excess"]), (-2.0, 0.0))                   # 이전 라운드는 그대로(과거 점수 불변)

    def test_min_real_picks_per_market(self):
        d = new_league(); enable_v22(d / "config.json")       # 11/23~27 한국 5일 개장
        for day in ("23", "24", "25"):
            pick(d, "buffett", f"2026-11-{day}", "KR", "WATCH")                  # 0 + 남은 2일 ≥ 2 → 수요일까지 가능
        with self.assertRaisesRegex(ValueError, "최소 2건"):
            pick(d, "buffett", "2026-11-26", "KR", "WATCH")                       # 0 + 1 < 2
        pick(d, "lynch", "2026-11-23", "KR", "005930"); pick(d, "lynch", "2026-11-24", "KR", "WATCH")
        pick(d, "lynch", "2026-11-25", "KR", "WATCH"); pick(d, "lynch", "2026-11-26", "KR", "WATCH")   # 1 + 1 ≥ 2
        with self.assertRaisesRegex(ValueError, "최소 2건"):
            pick(d, "lynch", "2026-11-27", "KR", "WATCH")                         # 1 + 0 < 2
        pick(d, "buffett", "2026-11-23", "US", "WATCH")                           # 시장마다 따로 센다
        # 미국은 11/26 추수감사절 휴장 → 개장 4일(23·24·25·27)
        pick(d, "buffett", "2026-11-24", "US", "WATCH")
        with self.assertRaisesRegex(ValueError, "최소 2건"):
            pick(d, "buffett", "2026-11-25", "US", "WATCH")                       # 0 + 남은 1일(27) < 2

    def test_later_real_pick_processed_first_not_double_counted(self):
        """검수 2026-11-17: 금요일 실제 종목이 목요일 파일보다 먼저 처리돼도 목요일 관망을 통과시키지 않는다(남은 개장일과 겹침)."""
        d = new_league(); enable_v22(d / "config.json")
        pick(d, "buffett", "2026-11-27", "KR", "005930")
        with self.assertRaisesRegex(ValueError, "최소 2건"):
            pick(d, "buffett", "2026-11-26", "KR", "WATCH")                       # 앞선 실제 0 + 남은 1일 < 2

    def test_switch_off_keeps_old_rules_after_date(self):
        """스위치(rule_v22.confirmed)가 꺼져 있으면 11/23이 지나도 자동 전환하지 않는다(운영자 결정 2026-11-17)."""
        d = new_league()
        self.assertFalse(L.load_config(d)["rule_v22"]["confirmed"])
        price(d, "KR", "KOSPI", "2026-11-20", 2000.0); price(d, "KR", "KOSPI", "2026-11-23", 1960.0)
        cfg, pi, ca = L.load_config(d), L.price_index(d), L.corporate_actions(d)
        r = L.evaluate_pick(pick(d, "buffett", "2026-11-23", "KR", "WATCH"), pi, cfg, date(2026, 11, 24), ca)
        self.assertEqual((r["score"], r["score_excess"]), (-2.0, 0.0))                       # 지수 수익률(이전 규칙)
        with self.assertRaises(ValueError):
            pick(d, "buffett", "2026-11-24", "KR", "WATCH")                                   # 리그별 주 1회(이전 규칙)

    def test_accept_deadline_0855_from_1123(self):
        cfg = L.load_config(new_league())
        self.assertEqual(L.reveal_accept_deadline(date(2026, 11, 23), cfg).strftime("%H:%M"), "12:00")   # 스위치 꺼짐(실제 설정) = 이전 규칙
        cfg["rule_v22"]["confirmed"] = True
        self.assertEqual(L.reveal_accept_deadline(date(2026, 11, 23), cfg).strftime("%H:%M"), "08:55")
        self.assertEqual(L.reveal_accept_deadline(date(2026, 11, 20), cfg).strftime("%H:%M"), "12:00")
        self.assertEqual(L.reveal_deadline(date(2026, 11, 23), cfg).strftime("%H:%M"), "12:00")   # 동기화 처리 시한은 그대로


def set_v22(cfg_path, value):
    p = Path(cfg_path)
    c = json.loads(p.read_text()); c["rule_v22"]["confirmed"] = value
    p.write_text(json.dumps(c, ensure_ascii=False))


class RuleV22Freeze(unittest.TestCase):
    """슈슈 검토 2026-11-17: (1) 스위치는 JSON true만 켜짐 (2) 라운드 규칙(스위치·날짜·시각·최소 건수)은 라운드 시작(07:05) 뒤 첫 유효 기록 때 고정.
    고정 뒤 설정을 바꿔도 그 라운드는 그대로(검수 H1), 라운드 시작 전·거부된 기록으로는 고정하지 않음(검수 H2)."""
    AT = datetime.fromisoformat("2026-11-23T08:20:00+09:00")

    def _lock(self, d, rd="2026-11-23", at=None):
        return L.lock_round_rule(d, rd, L.load_config(d), "test", at=at or self.AT)

    def _cfg(self, d, fn):
        p = d / "config.json"; c = json.loads(p.read_text()); fn(c); p.write_text(json.dumps(c, ensure_ascii=False))

    def test_switch_type_strict(self):
        self.assertFalse(L.rule_v22_on({}))
        self.assertFalse(L.rule_v22_on({"rule_v22": {"confirmed": None}}))
        self.assertTrue(L.rule_v22_on({"rule_v22": {"confirmed": True}}))
        for bad in ("false", "true", 1, 0, "", []):
            with self.assertRaises(ValueError):
                L.rule_v22_on({"rule_v22": {"confirmed": bad}})
        d = new_league(); set_v22(d / "config.json", "false")
        self.assertTrue(any("설정 오류" in e for e in L.verify(d)))
        self.assertEqual(L.round_rule("2026-11-20", L.load_config(d)), "v2.1")    # 적용일 전 라운드는 스위치를 읽지 않음

    def test_locked_v22_round_stays_v22_after_switch_off(self):
        d = new_league(); enable_v22(d / "config.json")
        price(d, "KR", "KOSPI", "2026-11-20", 2000.0); price(d, "KR", "KOSPI", "2026-11-23", 1960.0)
        pick(d, "buffett", "2026-11-23", "KR", "WATCH")
        self.assertEqual(self._lock(d)["rule"], "v2.2")
        set_v22(d / "config.json", False)
        cfg = L.load_config(d)
        self.assertEqual(L.round_rule("2026-11-23", cfg, d), "v2.2")
        self.assertEqual(L.reveal_accept_deadline(date(2026, 11, 23), cfg, d).strftime("%H:%M"), "08:55")
        L.run_scoring(d, today=date(2026, 11, 24), now="2026-11-24T08:35:00+09:00")
        sc = L.latest_scores(d)["2026-11-23-claude-buffett-KR"]
        self.assertEqual((sc["score"], sc["score_excess"]), (0.0, 2.0))
        pick(d, "lynch", "2026-11-23", "KR", "WATCH")                         # 같은 라운드 검사도 고정값
        self.assertTrue(any("고정 규칙 v2.2" in e for e in L.rule_lock_problems(d)))
        self.assertFalse(L.verify(d))

    def test_locked_round_ignores_later_date_and_time_changes(self):
        d = new_league(); enable_v22(d / "config.json")
        price(d, "KR", "KOSPI", "2026-11-20", 2000.0); price(d, "KR", "KOSPI", "2026-11-23", 1960.0)
        pick(d, "buffett", "2026-11-23", "KR", "WATCH"); self._lock(d)
        def move(c):
            c["watch"]["cash_from"] = "2026-11-30"; c["commit_reveal"]["accept_deadline"]["time"] = "11:00"
            c["watch"]["min_real_per_week_per_market"] = 3
        self._cfg(d, move)
        cfg = L.load_config(d)
        self.assertTrue(L.watch_is_cash("2026-11-23", cfg, d))
        self.assertEqual(L.reveal_accept_deadline(date(2026, 11, 23), cfg, d).strftime("%H:%M"), "08:55")
        self.assertEqual(L.round_snapshot("2026-11-23", cfg, d)["min_real"], 2)
        L.run_scoring(d, today=date(2026, 11, 24), now="2026-11-24T08:35:00+09:00")
        self.assertEqual(L.latest_scores(d)["2026-11-23-claude-buffett-KR"]["score"], 0.0)
        probs = L.rule_lock_problems(d)
        self.assertTrue(probs and "watch_cash" in probs[0] and "accept_time" in probs[0])

    def test_locked_old_round_stays_old_after_switch_on(self):
        d = new_league()
        price(d, "KR", "KOSPI", "2026-11-20", 2000.0); price(d, "KR", "KOSPI", "2026-11-23", 1960.0)
        pick(d, "buffett", "2026-11-23", "KR", "WATCH"); self._lock(d)
        enable_v22(d / "config.json")
        cfg = L.load_config(d)
        self.assertEqual(L.round_rule("2026-11-23", cfg, d), "v2.1")
        self.assertEqual(L.reveal_accept_deadline(date(2026, 11, 23), cfg, d).strftime("%H:%M"), "12:00")
        L.run_scoring(d, today=date(2026, 11, 24), now="2026-11-24T08:35:00+09:00")
        self.assertEqual(L.latest_scores(d)["2026-11-23-claude-buffett-KR"]["score"], -2.0)
        self.assertEqual(L.round_rule("2026-11-25", cfg, d), "v2.2")       # 고정 안 된 뒤 라운드는 지금 설정

    def test_locked_old_round_keeps_its_deadline_after_config_change(self):
        """슈슈 재검증 2026-11-17: 기존 규칙으로 고정된 라운드도 원본 접수 마감 시각이 고정돼, 뒤에 reveal_deadline·accept_deadline을 바꿔도 그대로."""
        d = new_league()
        self.assertEqual(self._lock(d)["accept_time"], "12:00")
        def move(c):
            c["commit_reveal"]["reveal_deadline"] = "10:00"
            c["commit_reveal"]["accept_deadline"].update({"from": "2026-11-20", "time": "08:50"})
            c["rule_v22"]["confirmed"] = True
        self._cfg(d, move)
        cfg = L.load_config(d)
        self.assertEqual(L.reveal_accept_deadline(date(2026, 11, 23), cfg, d).strftime("%H:%M"), "12:00")
        self.assertEqual(L.round_rule("2026-11-23", cfg, d), "v2.1")
        self.assertTrue(any("accept_time" in e for e in L.rule_lock_problems(d)))

    def test_locked_old_round_keeps_watch_cap(self):
        """이전 규칙으로 고정된 라운드는 리그별 관망 한도(주 1회)도 고정."""
        d = new_league()
        self._lock(d, "2026-11-23"); self._lock(d, "2026-11-24", at=datetime.fromisoformat("2026-11-24T08:20:00+09:00"))
        self._cfg(d, lambda c: c["watch"].update(max_per_week_per_market=3))
        pick(d, "buffett", "2026-11-23", "KR", "WATCH")
        with self.assertRaisesRegex(ValueError, "주 1회"):
            pick(d, "buffett", "2026-11-24", "KR", "WATCH")

    def test_no_lock_before_round_start_or_before_from(self):
        d = new_league()
        self._lock(d, at=datetime.fromisoformat("2026-11-22T21:00:00+09:00"))    # 일요일 밤에 미리 낸 지문
        self._lock(d, rd="2026-12-23", at=datetime.fromisoformat("2026-11-23T08:20:00+09:00"))   # 날짜 오타(먼 미래)
        self.assertEqual(L.read_ledger(d, "rule_locks"), [])
        enable_v22(d / "config.json")                                          # 월요일 07:00에 켜면
        self.assertEqual(self._lock(d)["rule"], "v2.2")                        # 11/23은 v2.2로 고정
        pick(d, "lynch", "2026-11-20", "KR", "005930")
        L.run_scoring(d, today=date(2026, 11, 21), now="2026-11-21T08:35:00+09:00")
        self.assertEqual([r["round_date"] for r in L.read_ledger(d, "rule_locks")], ["2026-11-23"])

    def test_pick_write_always_locks_even_before_round_start(self):
        """재검수 M1: 라운드 시작 전에 접수된 종목(이른 공개)도 그 판정 규칙으로 고정 → 뒤에 스위치를 바꿔도 채점이 판정과 같다."""
        d = new_league(); enable_v22(d / "config.json")
        price(d, "KR", "KOSPI", "2026-11-20", 2000.0); price(d, "KR", "KOSPI", "2026-11-23", 1960.0)
        pick(d, "buffett", "2026-11-23", "KR", "WATCH")                        # 실제 시계는 라운드 전
        set_v22(d / "config.json", False)
        L.run_scoring(d, today=date(2026, 11, 24), now="2026-11-24T08:35:00+09:00")
        self.assertEqual(L.latest_scores(d)["2026-11-23-claude-buffett-KR"]["score"], 0.0)

    def test_bad_freeze_time_blocks_verify(self):
        d = new_league()
        self._cfg(d, lambda c: c["rule_v22"].update(freeze_time="7시"))
        self.assertTrue(any("설정 오류" in e for e in L.verify(d)))

    def test_dry_run_writes_no_lock(self):
        d = new_league(); enable_v22(d / "config.json")
        f = d / "x.csv"
        f.write_text("round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"
                     "2026-11-23,buffett,1,KR,WATCH,,2026-11-23T08:00:00+09:00,근거,,\n")
        L.import_csv(d, f, "claude", dry_run=True)
        self.assertEqual(L.read_ledger(d, "rule_locks"), [])


class SampleBoard(unittest.TestCase):
    """표본 관찰판(읽기 전용): 유형×상태 두 축, 미제출 별도, 확정 관망은 한 칸에만."""
    def test_cells_and_missed(self):
        import sample_board as SB
        d = new_league()
        cfg = L.load_config(d)
        a = pick(d, "buffett", "2026-11-17", "KR", "005930")
        w = pick(d, "buffett", "2026-11-18", "KR", "WATCH")
        L.append(d, "scores", {"pick_id": a["pick_id"], "status": "final", "score": 1.5})
        L.append(d, "scores", {"pick_id": w["pick_id"], "status": "final", "score": -0.5})
        data = SB.collect(d, datetime.fromisoformat("2026-11-19T09:00:00+09:00"), start="2026-11-17")
        rows = [r for r in SB.summarize(data) if (r["team"], r["agent_id"], r["market"]) == ("claude", "buffett", "KR")]
        self.assertEqual(len(rows), 1); r = rows[0]
        self.assertEqual((r["real_final"], r["watch_final"], r["final"], r["submitted"]), (1, 1, 2, 2))
        self.assertEqual((r["missed"], r["rounds"], r["band"]), (1, 2, "<10"))     # 11/19 KR 미제출 1건
        self.assertEqual(L.read_ledger(d, "rule_locks"), [])                      # 아무것도 쓰지 않음
