"""
Todo API  –  Python (zero dependencies, built-in modules only)
Run:   python server.py
Port:  3000  (override with PORT env-var)
"""

import json
import os
import re
from datetime import datetime, timezone
from http.server import BaseHTTPRequestHandler, HTTPServer


# ── In-memory store ──────────────────────────────────────────────────────────
todos: list[dict] = []
next_id: int = 1


def reset_store():
    """Used by tests to wipe state between test runs."""
    global todos, next_id
    todos = []
    next_id = 1


# ── Validation ───────────────────────────────────────────────────────────────
def validate(body: dict, require_title: bool = False) -> list[str]:
    errors = []

    if require_title and "title" not in body:
        errors.append("title is required")

    if "title" in body:
        if not isinstance(body["title"], str):
            errors.append("title must be a string")
        elif not body["title"].strip():
            errors.append("title cannot be empty")

    if "description" in body and not isinstance(body["description"], str):
        errors.append("description must be a string")

    if "completed" in body and not isinstance(body["completed"], bool):
        errors.append("completed must be a boolean")

    return errors


# ── Request handler ──────────────────────────────────────────────────────────
class TodoHandler(BaseHTTPRequestHandler):

    # ---------- helpers ----------

    def send_json(self, status: int, data):
        body = json.dumps(data).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def read_body(self) -> dict | None:
        length = int(self.headers.get("Content-Length", 0))
        if length == 0:
            return {}
        raw = self.rfile.read(length)
        try:
            return json.loads(raw)
        except json.JSONDecodeError:
            return None  # signals invalid JSON

    def log_message(self, fmt, *args):
        # Cleaner console output
        print(f"  {self.command} {self.path}  →  {args[1]}")

    # ---------- CRUD ----------

    def handle_list(self):
        self.send_json(200, todos)

    def handle_get(self, todo_id: str):
        todo = next((t for t in todos if t["id"] == todo_id), None)
        if not todo:
            return self.send_json(404, {"error": f'Todo with id "{todo_id}" not found'})
        self.send_json(200, todo)

    def handle_create(self):
        global next_id
        body = self.read_body()
        if body is None:
            return self.send_json(400, {"error": "Invalid JSON body"})

        errors = validate(body, require_title=True)
        if errors:
            return self.send_json(400, {"errors": errors})

        todo = {
            "id": str(next_id),
            "title": body["title"].strip(),
            "description": body.get("description", "").strip(),
            "completed": False,
            "createdAt": datetime.now(timezone.utc).isoformat(),
        }
        next_id += 1
        todos.append(todo)
        self.send_json(201, todo)

    def handle_update(self, todo_id: str):
        idx = next((i for i, t in enumerate(todos) if t["id"] == todo_id), None)
        if idx is None:
            return self.send_json(404, {"error": f'Todo with id "{todo_id}" not found'})

        body = self.read_body()
        if body is None:
            return self.send_json(400, {"error": "Invalid JSON body"})

        errors = validate(body, require_title=False)
        if errors:
            return self.send_json(400, {"errors": errors})

        updated = dict(todos[idx])  # copy
        if "title" in body:
            updated["title"] = body["title"].strip()
        if "description" in body:
            updated["description"] = body["description"].strip()
        if "completed" in body:
            updated["completed"] = body["completed"]

        todos[idx] = updated
        self.send_json(200, updated)

    def handle_delete(self, todo_id: str):
        idx = next((i for i, t in enumerate(todos) if t["id"] == todo_id), None)
        if idx is None:
            return self.send_json(404, {"error": f'Todo with id "{todo_id}" not found'})
        todos.pop(idx)
        self.send_json(200, {"message": f'Todo "{todo_id}" deleted successfully'})

    # ---------- Router ----------

    def _route(self, method: str):
        path = self.path.rstrip("/") or "/"

        # /todos
        if path == "/todos":
            if method == "GET":
                return self.handle_list()
            if method == "POST":
                return self.handle_create()

        # /todos/:id
        m = re.fullmatch(r"/todos/([^/]+)", path)
        if m:
            todo_id = m.group(1)
            if method == "GET":
                return self.handle_get(todo_id)
            if method == "PUT":
                return self.handle_update(todo_id)
            if method == "DELETE":
                return self.handle_delete(todo_id)

        self.send_json(404, {"error": "Route not found"})

    def do_GET(self):    self._route("GET")
    def do_POST(self):   self._route("POST")
    def do_PUT(self):    self._route("PUT")
    def do_DELETE(self): self._route("DELETE")


# ── Entry point ──────────────────────────────────────────────────────────────
def make_server(host="127.0.0.1", port=3000):
    return HTTPServer((host, port), TodoHandler)


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 3000))
    server = make_server("0.0.0.0", port)
    print(f"✅  Todo API running at http://localhost:{port}")
    print("\nEndpoints:")
    print("  GET    /todos")
    print("  GET    /todos/:id")
    print("  POST   /todos")
    print("  PUT    /todos/:id")
    print("  DELETE /todos/:id")
    print("\nPress Ctrl+C to stop.\n")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nServer stopped.")
