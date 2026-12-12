import json
import os
import threading
import unittest
import urllib.error
import urllib.request

import sample
from server import make_server


class ServerTest(unittest.TestCase):
    def setUp(self):
        path = sample.write_store()
        self.addCleanup(os.remove, path)
        self.httpd = make_server(port=0, data_path=path, quiet=True)
        self.base = "http://127.0.0.1:%d" % self.httpd.server_address[1]
        threading.Thread(target=self.httpd.serve_forever, daemon=True).start()
        self.addCleanup(self.httpd.server_close)
        self.addCleanup(self.httpd.shutdown)

    def call(self, method, path, body=None):
        data = None if body is None else json.dumps(body).encode("utf-8")
        request = urllib.request.Request(self.base + path, data=data, method=method,
                                         headers={"Content-Type": "application/json"})
        try:
            with urllib.request.urlopen(request, timeout=5) as response:
                return response.status, response.read()
        except urllib.error.HTTPError as error:
            return error.code, error.read()

    def test_pages_and_assets_are_served(self):
        status, body = self.call("GET", "/")
        self.assertEqual(status, 200)
        self.assertIn(b"<title>Rehearsals", body)
        self.assertEqual(self.call("GET", "/css/main.css")[0], 200)
        self.assertEqual(self.call("GET", "/../server.py")[0], 404)

    def test_add_singer(self):
        status, body = self.call("POST", "/api/singers", {"name": "Nour Abendroth", "email": "nour@tallowmere.example"})
        self.assertEqual(status, 201)
        self.assertEqual(json.loads(body)["voice_part"], None)
        status, body = self.call("POST", "/api/singers", {"name": "Nour Abendroth", "email": "nope"})
        self.assertEqual((status, json.loads(body)), (400, {"error": "email is not valid"}))

    def test_rehearsal_detail_and_notes(self):
        status, body = self.call("PUT", "/api/rehearsals/2", {"notes": "Tenors at 19:00."})
        self.assertEqual(status, 200)
        detail = json.loads(self.call("GET", "/api/rehearsals/2")[1])
        self.assertEqual(detail["notes"], "Tenors at 19:00.")
        self.assertEqual([p["title"] for p in detail["pieces"]], ["Evening Tide", "Winter Carol Set"])
        self.assertEqual(self.call("GET", "/api/rehearsals/9")[0], 404)

    def test_rsvp(self):
        status, body = self.call("POST", "/api/rehearsals/2/rsvp", {"singer_id": 2, "answer": "yes"})
        self.assertEqual((status, json.loads(body)["confirmed"]), (200, 2))
        self.assertEqual(self.call("POST", "/api/rehearsals/2/rsvp", {"singer_id": 2, "answer": "maybe"})[0], 400)

