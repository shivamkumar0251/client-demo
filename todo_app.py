from __future__ import annotations

import html
import sqlite3
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Tuple, Union
from urllib.parse import parse_qs


@dataclass(frozen=True)
class Todo:
    id: int
    title: str
    completed: bool
    created_at: str


class TodoStore:
    def __init__(self, db_path: Union[Path, str]):
        self.db_path = Path(db_path)
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        connection = sqlite3.connect(self.db_path)
        connection.row_factory = sqlite3.Row
        return connection

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS todos (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    title TEXT NOT NULL,
                    completed INTEGER NOT NULL DEFAULT 0,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )

    def add(self, title: str) -> Todo:
        normalized_title = title.strip()
        if not normalized_title:
            raise ValueError("Todo title cannot be empty.")

        with self._connect() as connection:
            cursor = connection.execute(
                "INSERT INTO todos (title, completed) VALUES (?, 0)",
                (normalized_title,),
            )
            todo_id = cursor.lastrowid

        return self.get(todo_id)

    def list_all(self) -> List[Todo]:
        with self._connect() as connection:
            rows = connection.execute(
                "SELECT id, title, completed, created_at FROM todos ORDER BY id ASC"
            ).fetchall()

        return [self._row_to_todo(row) for row in rows]

    def get(self, todo_id: int) -> Todo:
        with self._connect() as connection:
            row = connection.execute(
                "SELECT id, title, completed, created_at FROM todos WHERE id = ?",
                (todo_id,),
            ).fetchone()

        if row is None:
            raise KeyError(f"Todo {todo_id} not found.")

        return self._row_to_todo(row)

    def complete(self, todo_id: int) -> Todo:
        existing = self.get(todo_id)
        with self._connect() as connection:
            connection.execute(
                "UPDATE todos SET completed = 1 WHERE id = ?",
                (todo_id,),
            )

        return Todo(
            id=existing.id,
            title=existing.title,
            completed=True,
            created_at=existing.created_at,
        )

    def delete(self, todo_id: int) -> None:
        self.get(todo_id)
        with self._connect() as connection:
            connection.execute("DELETE FROM todos WHERE id = ?", (todo_id,))

    @staticmethod
    def _row_to_todo(row: sqlite3.Row) -> Todo:
        return Todo(
            id=row["id"],
            title=row["title"],
            completed=bool(row["completed"]),
            created_at=row["created_at"],
        )


Headers = List[Tuple[str, str]]


def create_app(store: TodoStore):
    def app(environ: Dict[str, object], start_response):
        method = str(environ.get("REQUEST_METHOD", "GET")).upper()
        path = str(environ.get("PATH_INFO", "/"))

        if method == "GET" and path == "/":
            return _html_response(start_response, render_page(store.list_all()))

        if method == "POST" and path == "/todos":
            form_data = _parse_form_data(environ)
            try:
                store.add(form_data.get("title", ""))
            except ValueError as exc:
                return _html_response(
                    start_response,
                    render_page(store.list_all(), error_message=str(exc)),
                    status="400 Bad Request",
                )
            return _redirect(start_response, "/")

        todo_route = _match_todo_route(path)
        if method == "POST" and todo_route is not None:
            todo_id, action = todo_route
            try:
                if action == "complete":
                    store.complete(todo_id)
                elif action == "delete":
                    store.delete(todo_id)
            except KeyError:
                return _html_response(
                    start_response,
                    render_page(store.list_all(), error_message="Todo not found."),
                    status="404 Not Found",
                )
            return _redirect(start_response, "/")

        return _html_response(
            start_response,
            render_page(store.list_all(), error_message="Page not found."),
            status="404 Not Found",
        )

    return app


def _parse_form_data(environ: Dict[str, object]) -> Dict[str, str]:
    body = _read_request_body(environ)
    parsed = parse_qs(body.decode("utf-8"))
    return {key: values[0] for key, values in parsed.items()}


def _read_request_body(environ: Dict[str, object]) -> bytes:
    raw_length = environ.get("CONTENT_LENGTH") or "0"
    try:
        content_length = int(raw_length)
    except (TypeError, ValueError):
        content_length = 0

    stream = environ.get("wsgi.input")
    if stream is None:
        return b""

    return stream.read(content_length)


def _match_todo_route(path: str) -> Optional[Tuple[int, str]]:
    parts = path.strip("/").split("/")
    if len(parts) != 3 or parts[0] != "todos" or not parts[1].isdigit():
        return None

    action = parts[2]
    if action not in {"complete", "delete"}:
        return None

    return int(parts[1]), action


def _html_response(start_response, body: str, status: str = "200 OK") -> Iterable[bytes]:
    response_body = body.encode("utf-8")
    headers: Headers = [
        ("Content-Type", "text/html; charset=utf-8"),
        ("Content-Length", str(len(response_body))),
    ]
    start_response(status, headers)
    return [response_body]


def _redirect(start_response, location: str) -> Iterable[bytes]:
    start_response("303 See Other", [("Location", location), ("Content-Length", "0")])
    return [b""]


def render_page(todos: List[Todo], error_message: str = "") -> str:
    items = "\n".join(_render_todo_item(todo) for todo in todos)
    if not items:
        items = '<li class="empty-state">No todos yet. Add one above to get started.</li>'

    error_block = (
        f'<p class="error" role="alert">{html.escape(error_message)}</p>'
        if error_message
        else ""
    )

    return f"""<!doctype html>
<html lang="en">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1">
  <title>Todo App</title>
  <style>
    body {{ font-family: Arial, sans-serif; margin: 2rem auto; max-width: 44rem; padding: 0 1rem; background: #f8fafc; color: #0f172a; }}
    .panel {{ background: white; border-radius: 12px; padding: 1.5rem; box-shadow: 0 10px 25px rgba(15, 23, 42, 0.08); }}
    h1 {{ margin-top: 0; }}
    form.add-form {{ display: flex; gap: 0.75rem; margin-bottom: 1rem; }}
    input[type="text"] {{ flex: 1; padding: 0.75rem; border: 1px solid #cbd5e1; border-radius: 8px; font-size: 1rem; }}
    button {{ border: none; border-radius: 8px; padding: 0.65rem 0.9rem; font-size: 0.95rem; cursor: pointer; }}
    button.primary {{ background: #2563eb; color: white; }}
    button.success {{ background: #16a34a; color: white; }}
    button.danger {{ background: #dc2626; color: white; }}
    ul {{ list-style: none; padding: 0; margin: 0; }}
    li.todo-item {{ display: flex; justify-content: space-between; gap: 1rem; padding: 0.9rem 0; border-top: 1px solid #e2e8f0; }}
    li.todo-item:first-child {{ border-top: 0; }}
    .todo-title.completed {{ text-decoration: line-through; color: #64748b; }}
    .todo-actions {{ display: flex; gap: 0.5rem; align-items: center; }}
    .todo-actions form {{ margin: 0; }}
    .status {{ font-size: 0.85rem; color: #475569; margin-left: 0.5rem; }}
    .error {{ background: #fee2e2; color: #991b1b; padding: 0.75rem; border-radius: 8px; }}
    .empty-state {{ color: #64748b; padding: 1rem 0; }}
  </style>
</head>
<body>
  <main class="panel">
    <h1>Todo App</h1>
    <p>Add tasks, mark them complete, or delete them when finished.</p>
    {error_block}
    <form class="add-form" method="post" action="/todos">
      <input type="text" name="title" placeholder="What needs to be done?" aria-label="Todo title" required>
      <button class="primary" type="submit">Add Todo</button>
    </form>
    <ul>
      {items}
    </ul>
  </main>
</body>
</html>
"""


def _render_todo_item(todo: Todo) -> str:
    title_class = "todo-title completed" if todo.completed else "todo-title"
    title = html.escape(todo.title)
    status = "Completed" if todo.completed else "Pending"
    complete_button = ""
    if not todo.completed:
        complete_button = f"""
        <form method="post" action="/todos/{todo.id}/complete">
          <button class="success" type="submit">Complete</button>
        </form>
        """

    return f"""
    <li class="todo-item">
      <div>
        <strong class="{title_class}">{title}</strong>
        <span class="status">{status}</span>
      </div>
      <div class="todo-actions">
        {complete_button}
        <form method="post" action="/todos/{todo.id}/delete">
          <button class="danger" type="submit">Delete</button>
        </form>
      </div>
    </li>
    """
