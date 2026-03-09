# Todo API – Python

A simple REST API for managing todos. Built with **Python's built-in `http.server`** — no pip installs, no frameworks, runs anywhere Python 3.8+ is available.

---

## Quick Start

```bash
# 1. Start the server
python server.py
# ✅  Todo API running at http://localhost:3000

# 2. Run tests (in a separate terminal)
python tests/test_api.py
# or, if pytest is installed:
python -m pytest tests/test_api.py -v

# 3. Custom port
PORT=8080 python server.py
```

---

## Project Structure

```
todo-api-python/
├── server.py            ← API server (all logic here)
├── tests/
│   └── test_api.py      ← 18 tests, Python built-in unittest
└── README.md
```

---

## Todo Object

```json
{
  "id":          "1",
  "title":       "Learn AI",
  "description": "Practice prompts",
  "completed":   false,
  "createdAt":   "2024-01-15T10:00:00+00:00"
}
```

| Field         | Type    | Notes                            |
|---------------|---------|----------------------------------|
| `id`          | string  | Auto-incremented, set by API     |
| `title`       | string  | Required. Non-empty.             |
| `description` | string  | Optional. Defaults to `""`.      |
| `completed`   | boolean | Defaults to `false` on creation. |
| `createdAt`   | string  | ISO 8601 UTC timestamp.          |

---

## Endpoints

### `GET /todos` — List all todos
```bash
curl http://localhost:3000/todos
```
Response `200`: array of todos

---

### `GET /todos/:id` — Get one todo
```bash
curl http://localhost:3000/todos/1
```
Response `200`: todo object  
Response `404`: `{"error": "Todo with id \"1\" not found"}`

---

### `POST /todos` — Create a todo
```bash
curl -X POST http://localhost:3000/todos \
  -H "Content-Type: application/json" \
  -d '{"title":"Learn AI","description":"Practice prompts"}'
```
| Field         | Required | Type   |
|---------------|----------|--------|
| `title`       | ✅       | string |
| `description` | ❌       | string |

Response `201`: created todo  
Response `400`: `{"errors": ["title is required"]}`

---

### `PUT /todos/:id` — Update a todo
```bash
curl -X PUT http://localhost:3000/todos/1 \
  -H "Content-Type: application/json" \
  -d '{"completed": true}'
```
All fields optional — send only what changes.

Response `200`: updated todo  
Response `404`: not found  
Response `400`: validation error

---

### `DELETE /todos/:id` — Delete a todo
```bash
curl -X DELETE http://localhost:3000/todos/1
```
Response `200`: `{"message": "Todo \"1\" deleted successfully"}`  
Response `404`: not found

---

## Validation Rules

| Rule                            | Status |
|---------------------------------|--------|
| `title` missing on POST         | 400    |
| `title` is empty / whitespace   | 400    |
| `title` is not a string         | 400    |
| `description` is not a string   | 400    |
| `completed` is not a boolean    | 400    |
| Malformed JSON body             | 400    |
| ID not found                    | 404    |
| Unknown route                   | 404    |

---

## Tests

```bash
python tests/test_api.py
```
```
test_creates_with_correct_shape ... ok
test_400_missing_title ... ok
...
Ran 18 tests in ~4s   OK
```

**18 tests covering:** all 5 endpoints, validation errors, 404s, ID uniqueness.

---

## Notes

- Data is **in-memory** — resets on every restart (no database).
- **Zero dependencies** — only Python standard library.
- Requires **Python 3.8+**.
