"""Smoke tests use public entry points with temporary, synthetic inputs."""
import json
from pathlib import Path
import subprocess
import sys
import unittest


class CommandLine(unittest.TestCase):
    def test_read_stdin_and_print_machine_readable_result(self):
        sample = {"minutes": 90, "tasks": [
            {"id": "m1", "title": "话筒检查", "value": 7, "minutes": 40}
        ]}
        run = subprocess.run([sys.executable, "-B", "-S", "-m", "app", "-"],
                             input=json.dumps(sample).encode(), capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        self.assertEqual(json.loads(run.stdout)["selected"], ["m1"])

    def test_rejects_duplicate_keys_and_does_not_echo_input(self):
        invalid = b'{"minutes": 2, "minutes": 5, "tasks": [], "private": "redacted"}'
        run = subprocess.run([sys.executable, "-B", "-S", "-m", "app", "-"],
                             input=invalid, capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 2)
        self.assertIn(b"duplicate", run.stderr.lower())
        self.assertNotIn(b"redacted", run.stderr)
        self.assertNotIn(b"Traceback", run.stderr)

    def test_example_from_disk_keeps_the_completed_microphone_check(self):
        run = subprocess.run([sys.executable, "-B", "-S", "-m", "app", "meeting.json"],
                             capture_output=True, timeout=10)
        self.assertEqual(run.returncode, 0, run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["completed"], ["mic"])
        self.assertEqual(result["selected"], ["video", "remote", "backup"])
        self.assertEqual(result["free"], 10)


class LocalBrowser(unittest.TestCase):
    def setUp(self):
        from app.web import make_server
        from threading import Thread
        self.server = make_server()
        self.address = self.server.server_address
        self.origin = "http://%s:%d" % self.address
        worker = Thread(target=self.server.serve_forever, args=(0.02,), daemon=True)
        worker.start()
        self.addCleanup(self.server.server_close)
        self.addCleanup(self.server.shutdown)

    def send(self, method, path, body=None, **headers):
        from http.client import HTTPConnection
        conn = HTTPConnection(*self.address, timeout=5)
        self.addCleanup(conn.close)
        conn.request(method, path, body=body, headers=headers)
        r = conn.getresponse()
        return r.status, r.read()

    def test_browser_and_cli_share_the_example(self):
        self.assertEqual(self.address[0], "127.0.0.1")
        status, sample = self.send("GET", "/meeting.json")
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(sample), json.loads(Path("meeting.json").read_bytes()))
        status, raw = self.send("POST", "/plan", sample, Origin=self.origin,
                                **{"Content-Type": "application/json"})
        self.assertEqual(status, 200)
        self.assertEqual(json.loads(raw)["result"]["value"], 24)

    def test_origin_host_and_content_type_are_checked(self):
        ok = Path("meeting.json").read_bytes()
        for origin, mime in [("https://other.invalid", "application/json"),
                             (self.origin, "text/plain")]:
            status, _ = self.send("POST", "/plan", ok, Origin=origin, **{"Content-Type": mime})
            self.assertEqual(status, 403)
        self.assertEqual(self.send("GET", "/meeting.json", Host="other.invalid")[0], 403)
        self.assertEqual(self.send("GET", "/../README.md")[0], 404)
        self.assertEqual(self.send("GET", "/app/models.py")[0], 404)

    def test_bad_input_gets_a_clear_error_without_leaking_other_rows(self):
        for body, expected in [(b'{"secret": "user note"}', 400), (b' ' * 131073, 413)]:
            status, raw = self.send("POST", "/plan", body, Origin=self.origin,
                                    **{"Content-Type": "application/json"})
            self.assertEqual(status, expected)
            self.assertIn("error", json.loads(raw))
            self.assertNotIn(b"user note", raw)

    def test_local_editor_resources_load_offline(self):
        for path in ("/", "/style.css", "/planner.js"):
            status, data = self.send("GET", path)
            self.assertEqual(status, 200)
            self.assertNotIn(b"https://", data)
        self.assertIn(b'Replan Offline', self.send("GET", "/")[1])


class StartingTheEditor(unittest.TestCase):
    def test_no_browser_mode_prints_a_loopback_url(self):
        from concurrent.futures import ThreadPoolExecutor
        from urllib.request import build_opener, ProxyHandler
        with subprocess.Popen([sys.executable, "-B", "-S", "-m", "app", "--serve"],
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE) as proc:
            with ThreadPoolExecutor(max_workers=1) as pool:
                try:
                    url = pool.submit(proc.stdout.readline).result(timeout=5).decode().strip()
                    self.assertRegex(url, r"^http://127\.0\.0\.1:[0-9]+/$")
                    with build_opener(ProxyHandler({})).open(url, timeout=3) as response:
                        self.assertIn(b"Replan Offline", response.read())
                finally:
                    if proc.poll() is None:
                        proc.terminate()
                    proc.wait(timeout=3)
