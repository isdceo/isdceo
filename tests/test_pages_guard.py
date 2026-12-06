"""배포 잠금 확인·되돌리기 시험(네트워크 없음)."""
import os, sys, tempfile, unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "tools"))
import pages_guard as G  # noqa: E402


class Guard(unittest.TestCase):
    def setUp(self):
        self._st, self._api = G.status, G.api
        os.environ.update(GUARD_WAIT="0", CLOUDFLARE_API_TOKEN="t", CLOUDFLARE_ACCOUNT_ID="a")
        self._sleep, self._mono, self._once = G.time.sleep, G.time.monotonic, G._status_once
        self.clock = [0.0]; self.sleeps = []
        def fake_sleep(s):
            self.sleeps.append(s); self.clock[0] += s
        G.time.sleep = fake_sleep
        G.time.monotonic = lambda: self.clock[0]
        G._status_once = lambda url, auth=None: G.status(url, auth)          # 로그용 상태도 가짜 status를 따른다

    def tearDown(self):
        G.status, G.api, G._status_once = self._st, self._api, self._once
        G.time.sleep, G.time.monotonic = self._sleep, self._mono

    def _log(self, text):
        f = Path(tempfile.mkdtemp()) / "deploy.log"; f.write_text(text); return str(f)

    def test_parse_url(self):
        log = "Take a peek over at https://ab12cd34.p.pages.dev\nDeployment alias URL: https://main.p.pages.dev\n"
        self.assertEqual(G.this_deploy_url(log, "p"), "https://ab12cd34.p.pages.dev")     # 별칭(main) 제외

    def test_ok_when_both_locked(self):
        G.status = lambda url, auth=None: 401
        self.assertEqual(G.verify("p", self._log("https://0e1a2b3c.p.pages.dev")), 0)

    def test_rollback_skips_unlocked_previous_and_deletes_failed(self):
        open_hosts = {"https://0e1a2b3c.p.pages.dev", "https://old1.p.pages.dev"}      # 이번 배포와 직전 배포(이전 실패)는 열림
        state = {"rolled": None}
        def st(url, auth=None):
            host = url.split("/", 3)[:3]; base = "/".join(host)
            if base == "https://p.pages.dev":
                return 401 if state["rolled"] == "d3" else 200
            return 200 if base in open_hosts else 401
        calls = []
        def api(method, path, tok, acct, proj):
            calls.append((method, path))
            if method == "GET":
                return 200, {"result": [{"id": "d1", "url": "https://0e1a2b3c.p.pages.dev"}, {"id": "d2", "url": "https://old1.p.pages.dev"},
                                        {"id": "d3", "url": "https://good.p.pages.dev"}]}
            if method == "POST":
                state["rolled"] = path.split("/")[2]
            return 200, {}
        G.status, G.api = st, api
        self.assertEqual(G.verify("p", self._log("https://0e1a2b3c.p.pages.dev")), 1)
        self.assertIn(("POST", "/deployments/d3/rollback"), calls)                 # 잠금 확인된 d3로(열린 d2는 건너뜀)
        self.assertIn(("DELETE", "/deployments/d1?force=true"), calls)             # 실패한 이번 배포 삭제

    def test_new_unique_url_locked_after_propagation_is_ok(self):
        # 12/1·12/2·12/4: 새 고유 주소가 처음엔 열려 보이다 곧 잠김 → 되돌리지 않아야 한다
        G.status = lambda url, auth=None: 401 if (not url.startswith("https://0e1a2b3c.") or self.clock[0] >= 30) else 200
        calls = []
        G.api = lambda *a: calls.append(a) or (200, {})
        self.assertEqual(G.verify("p", self._log("https://0e1a2b3c.p.pages.dev")), 0)
        self.assertEqual(calls, [])                                                # 되돌리기·삭제 없음
        self.assertEqual(self.sleeps.count(30), 2)                                 # 연속 2번 잠김 확인

    def test_flapping_unique_url_is_not_accepted(self):
        # 다시 확인할 때마다 잠김·열림이 번갈아 나오면 통과시키지 않는다(연속 2번 필요)
        def st(url, auth=None):
            if url.startswith("https://0e1a2b3c."):
                return 401 if int(self.clock[0] // 30) % 2 else 200
            return 401
        G.status = st
        G.api = lambda method, path, *a: (200, {"result": [{"id": "d1", "url": "https://0e1a2b3c.p.pages.dev"},
                                                            {"id": "d2", "url": "https://good.p.pages.dev"}]}) if method == "GET" else (200, {})
        self.assertEqual(G.verify("p", self._log("https://0e1a2b3c.p.pages.dev")), 1)

    def test_retry_stays_within_time_limit(self):
        # 계속 열려 있으면 재확인은 GUARD_RETRY_LIMIT(기본 120초) 안에서 끝나고 되돌린다
        G.status = lambda url, auth=None: 200 if url.startswith("https://0e1a2b3c.") else 401
        calls = []
        def api(method, path, tok, acct, proj):
            calls.append((method, path))
            if method == "GET":
                return 200, {"result": [{"id": "d1", "url": "https://0e1a2b3c.p.pages.dev"}, {"id": "d2", "url": "https://good.p.pages.dev"}]}
            return 200, {}
        G.api = api
        self.assertEqual(G.verify("p", self._log("https://0e1a2b3c.p.pages.dev")), 1)
        self.assertLessEqual(sum(s for s in self.sleeps if s == 30), 120)
        self.assertIn(("POST", "/deployments/d2/rollback"), calls)
        self.assertIn(("DELETE", "/deployments/d1?force=true"), calls)

    def test_open_main_url_rolls_back_without_waiting(self):
        # 본 주소가 열려 있으면 고유 주소가 있어도 재확인 대기 없이 바로 되돌린다
        G.status = lambda url, auth=None: 401 if url.startswith("https://good.") else 200
        calls = []
        def api(method, path, *a):
            calls.append((method, path))
            return (200, {"result": [{"id": "d1", "url": "https://0e1a2b3c.p.pages.dev"}, {"id": "d2", "url": "https://good.p.pages.dev"}]}) if method == "GET" else (200, {})
        G.api = api
        self.assertEqual(G.verify("p", self._log("https://0e1a2b3c.p.pages.dev")), 1)
        self.assertNotIn(30, self.sleeps)
        self.assertIn(("POST", "/deployments/d2/rollback"), calls)

    def test_main_rechecked_after_waiting_for_unique_url(self):
        # 고유 주소를 기다린 뒤 본 주소가 열려 있으면(새 배포로 바뀜) 되돌린다
        def st(url, auth=None):
            if url.startswith("https://p.pages.dev"):
                return 401 if self.clock[0] < 30 else 200
            if url.startswith("https://0e1a2b3c."):
                return 200 if self.clock[0] < 30 else 401
            return 401
        G.status = st
        calls = []
        def api(method, path, *a):
            calls.append((method, path))
            return (200, {"result": [{"id": "d1", "url": "https://0e1a2b3c.p.pages.dev"}, {"id": "d2", "url": "https://good.p.pages.dev"}]}) if method == "GET" else (200, {})
        G.api = api
        self.assertEqual(G.verify("p", self._log("https://0e1a2b3c.p.pages.dev")), 1)
        self.assertIn(("POST", "/deployments/d2/rollback"), calls)

    def test_bad_env_values_fall_back_to_defaults(self):
        os.environ["GUARD_RETRY_WAIT"] = ""
        self.addCleanup(os.environ.pop, "GUARD_RETRY_WAIT", None)
        self.assertEqual(G._env_int("GUARD_RETRY_WAIT", 30), 30)

if __name__ == "__main__":
    unittest.main()
