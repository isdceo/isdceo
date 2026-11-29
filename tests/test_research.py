"""자료 조회 도구 시험(네트워크 없음).  실행: python3 -m unittest discover -s tests"""
import json, sys, tempfile, unittest
from datetime import date, datetime, timezone
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import league as L  # noqa: E402
import research as R  # noqa: E402

CFG = L.load_config(L.ROOT / "league")


def fake(rows_by):
    return lambda m, t, s: (f"https://example/{t}", json.dumps(rows_by.get(t, [])).encode(), rows_by.get(t, []))


class Research(unittest.TestCase):
    def test_close_returns_only_base_session_row(self):
        rows = {"033780": [("2026-11-05", 194200.0), ("2026-11-06", 189900.0)], "000660": [("2026-11-05", 1264000.0)]}
        out = R.close("KR", ["033780", "000660"], date(2026, 11, 9), CFG, fake(rows))   # 11/9 라운드 기준 세션 = 11/6
        self.assertEqual((out[0]["session"], out[0]["value"]), ("2026-11-06", 189900.0))
        self.assertIsNone(out[1]["value"])                                                # 11/5로 메우지 않음
        self.assertIn("가장 최근 행 2026-11-05", out[1]["note"])
        self.assertTrue(out[0]["sha256"] and out[0]["retrieved_at"].endswith("+09:00"))

    def test_holiday_round(self):
        out = R.close("KR", ["005930"], date(2026, 11, 7), CFG, fake({}))                 # 토요일
        self.assertIn("휴장", out[0]["note"])

    def test_yahoo_rows_meta_fallback_only_after_close(self):
        def body(meta_time, end):
            return json.dumps({"chart": {"result": [{"meta": {"gmtoffset": 32400, "regularMarketTime": meta_time, "regularMarketPrice": 189900,
                                                               "currentTradingPeriod": {"regular": {"end": end}}},
                                                      "timestamp": [int(datetime(2026, 11, 5, 0, 0, tzinfo=timezone.utc).timestamp())],
                                                      "indicators": {"quote": [{"close": [194200]}]}}]}}).encode()
        t_close = int(datetime(2026, 11, 6, 6, 30, tzinfo=timezone.utc).timestamp())       # 15:30 KST
        end = int(datetime(2026, 11, 6, 6, 30, tzinfo=timezone.utc).timestamp())
        self.assertEqual(dict(R.yahoo_rows(body(t_close, end))).get("2026-11-06"), 189900.0)
        self.assertIsNone(dict(R.yahoo_rows(body(t_close - 3600, end))).get("2026-11-06"))  # 장중 값은 쓰지 않음

    def test_yahoo_rows_meta_fallback_next_morning(self):
        """다음 날 07시: 일봉에 전날 행이 없고 currentTradingPeriod는 오늘(개장 전). 전날 마감 meta 값은 써야 한다."""
        def body(meta_time, start, end):
            return json.dumps({"chart": {"result": [{"meta": {"gmtoffset": 32400, "regularMarketTime": meta_time, "regularMarketPrice": 4711.21,
                                                               "currentTradingPeriod": {"regular": {"start": start, "end": end}}},
                                                      "timestamp": [int(datetime(2026, 11, 25, 0, 0, tzinfo=timezone.utc).timestamp())],
                                                      "indicators": {"quote": [{"close": [4697.51]}]}}]}}).encode()
        t_prev = int(datetime(2026, 11, 26, 6, 30, tzinfo=timezone.utc).timestamp())          # 11/26 15:30 KST
        start = int(datetime(2026, 11, 27, 0, 0, tzinfo=timezone.utc).timestamp())            # 11/27 09:00 KST
        end = int(datetime(2026, 11, 27, 6, 30, tzinfo=timezone.utc).timestamp())
        self.assertEqual(dict(R.yahoo_rows(body(t_prev, start, end))).get("2026-11-26"), 4711.21)
        # 오늘 장중 값(시작 뒤·마감 전)은 여전히 쓰지 않는다
        t_mid = int(datetime(2026, 11, 27, 3, 0, tzinfo=timezone.utc).timestamp())
        self.assertIsNone(dict(R.yahoo_rows(body(t_mid, start, end))).get("2026-11-27"))
        # (a) 전날 장중에 멈춘 값(14:50 KST)은 다음 날 아침에도 쓰지 않는다
        t_stuck = int(datetime(2026, 11, 26, 5, 50, tzinfo=timezone.utc).timestamp())
        self.assertIsNone(dict(R.yahoo_rows(body(t_stuck, start, end))).get("2026-11-26"))
        # (b) 주말 공백: 금요일 마감 뒤 값, 월요일 정규장 구간 → 금요일 날짜로
        t_fri = int(datetime(2026, 11, 27, 11, 5, tzinfo=timezone.utc).timestamp())            # 금 20:05 KST
        mon_s = int(datetime(2026, 11, 30, 0, 0, tzinfo=timezone.utc).timestamp())
        mon_e = int(datetime(2026, 11, 30, 6, 0, tzinfo=timezone.utc).timestamp())
        self.assertEqual(dict(R.yahoo_rows(body(t_fri, mon_s, mon_e))).get("2026-11-27"), 4711.21)
        # (d) 일봉에 같은 날짜 행이 이미 있으면 덮어쓰거나 중복하지 않는다
        t_25 = int(datetime(2026, 11, 25, 11, 0, tzinfo=timezone.utc).timestamp())
        rows = R.yahoo_rows(body(t_25, start, end))
        self.assertEqual([v for d_, v in rows if d_ == "2026-11-25"], [4697.51])
        # (e) end가 없으면 마감 여부를 알 수 없어 쓰지 않는다
        self.assertIsNone(dict(R.yahoo_rows(body(t_prev, start, None))).get("2026-11-26"))

    def test_yahoo_rows_meta_fallback_us_negative_offset(self):
        """미국(gmtoffset 음수): 전날 16:00 ET 마감 값은 전날 날짜로, 다음 날 프리마켓 시각 값은 쓰지 않는다."""
        def body(meta_time, start, end):
            return json.dumps({"chart": {"result": [{"meta": {"gmtoffset": -18000, "regularMarketTime": meta_time, "regularMarketPrice": 600.5,
                                                               "currentTradingPeriod": {"regular": {"start": start, "end": end}}},
                                                      "timestamp": [], "indicators": {"quote": [{"close": []}]}}]}}).encode()
        t_close = int(datetime(2026, 11, 24, 21, 0, tzinfo=timezone.utc).timestamp())          # 11/24 16:00 ET
        start = int(datetime(2026, 11, 25, 14, 30, tzinfo=timezone.utc).timestamp())          # 11/25 09:30 ET
        end = int(datetime(2026, 11, 25, 21, 0, tzinfo=timezone.utc).timestamp())
        self.assertEqual(dict(R.yahoo_rows(body(t_close, start, end))).get("2026-11-24"), 600.5)
        t_pre = int(datetime(2026, 11, 25, 13, 0, tzinfo=timezone.utc).timestamp())           # 11/25 08:00 ET
        self.assertIsNone(dict(R.yahoo_rows(body(t_pre, start, end))).get("2026-11-25"))

    def test_check_csv_warnings(self):
        d = Path(tempfile.mkdtemp())
        log = d / "log.jsonl"
        R.write_log(log, [R._rec("close", "KR", "033780", "2026-11-06", 189900.0, "u", b"x")])
        f = d / "x.csv"
        f.write_text("round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"
                     "2026-11-09,buffett,1,KR,033780,KT&G,2026-11-09T08:10:00+09:00,\"11/06 종가 189,900원 기준 배당수익률 4.2%\",위험,https://a|2026-11-06|2026-11-09T07:30:00+09:00\n"
                     "2026-11-09,lynch,1,KR,033780,KT&G,2026-11-09T08:10:00+09:00,\"11/06 종가 190,700원, 11/05 종가 194,200원\",위험,https://b|2026-11-10|2026-11-09T07:30:00+09:00\n",
                     encoding="utf-8")
        w = R.check_csv(f, log, CFG)
        self.assertFalse(any(x.startswith("2행") for x in w))                            # 일치 → 경고 없음
        self.assertTrue(any("3행" in x and "190,700" in x and "다름" in x for x in w))      # 통합 시세 → 다름
        self.assertTrue(any("3행" in x and "11/05" in x and "기준 세션" in x for x in w))   # 다른 날 종가
        self.assertTrue(any("3행" in x and "늦음" in x for x in w))                        # 출처 기준일 > 라운드


class CheckCsvMore(unittest.TestCase):
    def test_watch_and_index_and_date_after(self):
        d = Path(tempfile.mkdtemp())
        log = d / "log.jsonl"
        R.write_log(log, [R._rec("macro", "KR", "KOSPI", "2026-11-13", 2000.0, "u", b"x"),
                          R._rec("close", "KR", "033780", "2026-11-13", 189900.0, "u", b"x")])
        f = d / "x.csv"
        f.write_text("round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"
                     "2026-11-16,buffett,1,KR,WATCH,관망,2026-11-16T08:10:00+09:00,\"11/13 종가 2,000 급락 뒤 방향 불확실\",,\n"
                     "2026-11-16,lynch,1,KR,033780,KT&G,2026-11-16T08:10:00+09:00,\"KOSPI 11/13 종가 2,000에도 종가 190,700원(11/13)\",위험,\n",
                     encoding="utf-8")
        w = R.check_csv(f, log, CFG)
        self.assertFalse(any(x.startswith("2행") for x in w), w)                         # 관망 → 지수 기록과 일치
        self.assertFalse(any("3행" in x and "2,000" in x for x in w), w)                  # 지수 인용은 같은 날 기록과 일치
        self.assertTrue(any("3행" in x and "190,700" in x and "다름" in x for x in w), w)  # 날짜가 뒤에 와도 대조

    def test_swapped_values_are_flagged(self):
        """2차 검수 지적: 다른 종목 값과 같다고 불일치가 덮이면 안 됨."""
        d = Path(tempfile.mkdtemp()); log = d / "log.jsonl"
        R.write_log(log, [R._rec("close", "KR", "005930", "2026-11-13", 219500.0, "u", b"x"),
                          R._rec("close", "KR", "000660", "2026-11-13", 612000.0, "u", b"x")])
        f = d / "x.csv"
        f.write_text("round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"
                     "2026-11-16,buffett,1,KR,005930,삼성전자,2026-11-16T08:10:00+09:00,\"11/13 종가 612,000원\",위험,\n"
                     "2026-11-16,lynch,1,KR,035720,카카오,2026-11-16T08:10:00+09:00,\"11/13 종가 612,000원\",위험,\n", encoding="utf-8")
        w = R.check_csv(f, log, CFG)
        self.assertTrue(any(x.startswith("2행") and "000660" in x for x in w), w)
        self.assertTrue(any(x.startswith("3행") and "000660" in x for x in w), w)


if __name__ == "__main__":
    unittest.main()


class WeeklyCheck20261115(unittest.TestCase):
    """2026-11-15 주간 개선 점검: 11/11~11/13 라운드 기록에서 찾은 도구 결함."""
    def test_check_csv_comma_after_closing_word_does_not_crash(self):
        # "종가, ..." 처럼 종가 뒤에 쉼표가 오면 숫자 칸이 ','만 잡혀 float 변환에서 멈췄다(라운드 세션이 사흘 우회)
        d = Path(tempfile.mkdtemp())
        log = d / "log.jsonl"
        R.write_log(log, [R._rec("close", "KR", "033780", "2026-11-06", 189900.0, "u", b"x")])
        f = d / "x.csv"
        f.write_text("round_date,agent_id,agent_version,market,ticker,name,locked_at,rationale,risks,sources\n"
                     "2026-11-09,buffett,1,KR,033780,KT&G,2026-11-09T08:10:00+09:00,\"11/06 종가, 그리고 마감 ,(11/6) 뒤 11/06 종가 189,900원\",위험,https://a|2026-11-06|2026-11-09T07:30:00+09:00\n",
                     encoding="utf-8")
        self.assertEqual(R.check_csv(f, log, CFG), [])
        self.assertEqual(R.PRICE_CLAIM.findall("11/10 종가, 그리고"), [])
        self.assertEqual(R.PRICE_CLAIM.findall("11/6 종가 $1,234.5"), [("11", "6", "1,234.5")])

    def test_get_retries_429_then_succeeds_and_gives_up_after_two(self):
        import io, urllib.error, unittest.mock as M
        calls, waits = [], []
        def opener(codes):
            it = iter(codes)
            def f(req, timeout=30):
                c = next(it); calls.append(c)
                if c != 200:
                    raise urllib.error.HTTPError(req.full_url, c, "x", {"Retry-After": "1"} if c == 429 else {}, io.BytesIO(b""))
                return io.BytesIO(b"ok")
            return f
        with M.patch("urllib.request.urlopen", opener([429, 503, 200])):
            self.assertEqual(R._get("https://example/a", sleep=waits.append), b"ok")
        self.assertEqual((calls, waits), ([429, 503, 200], [1.0, 5.0]))
        calls.clear(); waits.clear()
        with M.patch("urllib.request.urlopen", opener([429, 429, 429])):
            with self.assertRaises(urllib.error.HTTPError):
                R._get("https://example/a", sleep=waits.append)
        self.assertEqual(len(calls), 3)
        calls.clear()
        with M.patch("urllib.request.urlopen", opener([404])):
            with self.assertRaises(urllib.error.HTTPError):
                R._get("https://example/a", sleep=waits.append)
        self.assertEqual(calls, [404])                                                     # 4xx(429 제외)는 바로 실패
