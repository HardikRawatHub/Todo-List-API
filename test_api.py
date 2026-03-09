"""
Todo API – Test Suite
Uses Python's built-in unittest + http.client (zero dependencies).
Run:  python -m pytest tests/test_api.py -v
  or: python tests/test_api.py
"""

import json
import sys
import threading
import unittest
import urllib.request
import urllib.error

sys.path.insert(0, ".")          # so we can import server.py
import server as app             # noqa: E402


# ── Helper: spin up a real server on a random port ───────────────────────────
def start_test_server():
    app.reset_store()
    srv = app.make_server("127.0.0.1", 0)      # port=0 → OS picks a free port
    port = srv.server_address[1]
    thread = threading.Thread(target=srv.serve_forever, daemon=True)
    thread.start()
    return srv, port


def stop_test_server(srv):
    srv.shutdown()


# ── HTTP helpers ─────────────────────────────────────────────────────────────
def api(method: str, path: str, port: int, body=None):
    url = f"http://127.0.0.1:{port}{path}"
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(
        url,
        data=data,
        method=method,
        headers={"Content-Type": "application/json"} if data else {},
    )
    try:
        with urllib.request.urlopen(req) as resp:
            return resp.status, json.loads(resp.read())
    except urllib.error.HTTPError as e:
        return e.code, json.loads(e.read())


# ═════════════════════════════════════════════════════════════════════════════
# Tests
# ═════════════════════════════════════════════════════════════════════════════

class TestListTodos(unittest.TestCase):
    def setUp(self):
        self.srv, self.port = start_test_server()

    def tearDown(self):
        stop_test_server(self.srv)

    def test_empty_list(self):
        status, body = api("GET", "/todos", self.port)
        self.assertEqual(status, 200)
        self.assertEqual(body, [])

    def test_returns_all_todos(self):
        api("POST", "/todos", self.port, {"title": "A"})
        api("POST", "/todos", self.port, {"title": "B"})
        status, body = api("GET", "/todos", self.port)
        self.assertEqual(status, 200)
        self.assertEqual(len(body), 2)


class TestCreateTodo(unittest.TestCase):
    def setUp(self):
        self.srv, self.port = start_test_server()

    def tearDown(self):
        stop_test_server(self.srv)

    def test_creates_with_correct_shape(self):
        status, body = api("POST", "/todos", self.port,
                           {"title": "Learn AI", "description": "Practice prompts"})
        self.assertEqual(status, 201)
        self.assertEqual(body["title"], "Learn AI")
        self.assertEqual(body["description"], "Practice prompts")
        self.assertFalse(body["completed"])
        self.assertIn("id", body)
        self.assertIn("createdAt", body)

    def test_description_defaults_to_empty(self):
        status, body = api("POST", "/todos", self.port, {"title": "No desc"})
        self.assertEqual(status, 201)
        self.assertEqual(body["description"], "")

    def test_400_missing_title(self):
        status, body = api("POST", "/todos", self.port, {"description": "no title"})
        self.assertEqual(status, 400)
        self.assertIn("errors", body)

    def test_400_empty_title(self):
        status, body = api("POST", "/todos", self.port, {"title": "   "})
        self.assertEqual(status, 400)

    def test_400_title_not_string(self):
        status, body = api("POST", "/todos", self.port, {"title": 123})
        self.assertEqual(status, 400)

    def test_400_invalid_json(self):
        url = f"http://127.0.0.1:{self.port}/todos"
        req = urllib.request.Request(
            url, data=b"not-json", method="POST",
            headers={"Content-Type": "application/json", "Content-Length": "8"},
        )
        try:
            urllib.request.urlopen(req)
        except urllib.error.HTTPError as e:
            self.assertEqual(e.code, 400)


class TestGetTodo(unittest.TestCase):
    def setUp(self):
        self.srv, self.port = start_test_server()
        _, created = api("POST", "/todos", self.port, {"title": "Find me"})
        self.todo_id = created["id"]

    def tearDown(self):
        stop_test_server(self.srv)

    def test_returns_correct_todo(self):
        status, body = api("GET", f"/todos/{self.todo_id}", self.port)
        self.assertEqual(status, 200)
        self.assertEqual(body["id"], self.todo_id)
        self.assertEqual(body["title"], "Find me")

    def test_404_unknown_id(self):
        status, body = api("GET", "/todos/999", self.port)
        self.assertEqual(status, 404)
        self.assertIn("error", body)


class TestUpdateTodo(unittest.TestCase):
    def setUp(self):
        self.srv, self.port = start_test_server()
        _, created = api("POST", "/todos", self.port, {"title": "Old title"})
        self.todo_id = created["id"]

    def tearDown(self):
        stop_test_server(self.srv)

    def test_updates_title(self):
        status, body = api("PUT", f"/todos/{self.todo_id}", self.port,
                           {"title": "New title"})
        self.assertEqual(status, 200)
        self.assertEqual(body["title"], "New title")

    def test_marks_completed(self):
        status, body = api("PUT", f"/todos/{self.todo_id}", self.port,
                           {"completed": True})
        self.assertEqual(status, 200)
        self.assertTrue(body["completed"])

    def test_404_unknown_id(self):
        status, _ = api("PUT", "/todos/999", self.port, {"title": "Ghost"})
        self.assertEqual(status, 404)

    def test_400_completed_not_boolean(self):
        status, _ = api("PUT", f"/todos/{self.todo_id}", self.port,
                        {"completed": "yes"})
        self.assertEqual(status, 400)


class TestDeleteTodo(unittest.TestCase):
    def setUp(self):
        self.srv, self.port = start_test_server()
        _, created = api("POST", "/todos", self.port, {"title": "Delete me"})
        self.todo_id = created["id"]

    def tearDown(self):
        stop_test_server(self.srv)

    def test_deletes_todo(self):
        status, _ = api("DELETE", f"/todos/{self.todo_id}", self.port)
        self.assertEqual(status, 200)
        status2, _ = api("GET", f"/todos/{self.todo_id}", self.port)
        self.assertEqual(status2, 404)

    def test_404_unknown_id(self):
        status, _ = api("DELETE", "/todos/999", self.port)
        self.assertEqual(status, 404)


class TestIDGeneration(unittest.TestCase):
    def setUp(self):
        self.srv, self.port = start_test_server()

    def tearDown(self):
        stop_test_server(self.srv)

    def test_ids_are_unique_and_incrementing(self):
        _, a = api("POST", "/todos", self.port, {"title": "First"})
        _, b = api("POST", "/todos", self.port, {"title": "Second"})
        self.assertNotEqual(a["id"], b["id"])
        self.assertEqual(int(b["id"]), int(a["id"]) + 1)


class TestUnknownRoute(unittest.TestCase):
    def setUp(self):
        self.srv, self.port = start_test_server()

    def tearDown(self):
        stop_test_server(self.srv)

    def test_404_unknown_route(self):
        status, _ = api("GET", "/unknown", self.port)
        self.assertEqual(status, 404)


if __name__ == "__main__":
    unittest.main(verbosity=2)
