import io
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import urlencode
from wsgiref.util import setup_testing_defaults

PROJECT_ROOT = Path(__file__).resolve().parents[1]
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from todo_app import TodoStore, create_app


def call_app(app, method="GET", path="/", form_data=None):
    encoded_body = b""
    content_type = ""
    if form_data is not None:
        encoded_body = urlencode(form_data).encode("utf-8")
        content_type = "application/x-www-form-urlencoded"

    environ = {}
    setup_testing_defaults(environ)
    environ["REQUEST_METHOD"] = method
    environ["PATH_INFO"] = path
    environ["CONTENT_LENGTH"] = str(len(encoded_body))
    environ["CONTENT_TYPE"] = content_type
    environ["wsgi.input"] = io.BytesIO(encoded_body)

    captured = {}

    def start_response(status, headers, exc_info=None):
        captured["status"] = status
        captured["headers"] = headers

    body = b"".join(app(environ, start_response))
    captured["body"] = body.decode("utf-8")
    return captured


class TodoStoreTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "todos.db"
        self.store = TodoStore(self.db_path)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_and_list_persisted_todos(self):
        created = self.store.add("Write release notes")

        reopened_store = TodoStore(self.db_path)
        todos = reopened_store.list_all()

        self.assertEqual(1, len(todos))
        self.assertEqual(created.id, todos[0].id)
        self.assertEqual("Write release notes", todos[0].title)
        self.assertFalse(todos[0].completed)

    def test_complete_and_delete_todo(self):
        todo = self.store.add("Ship todo app")

        completed_todo = self.store.complete(todo.id)
        self.store.delete(todo.id)

        self.assertTrue(completed_todo.completed)
        self.assertEqual([], self.store.list_all())


class TodoAppTests(unittest.TestCase):
    def setUp(self):
        self.temp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.temp_dir.name) / "todos.db"
        self.store = TodoStore(self.db_path)
        self.app = create_app(self.store)

    def tearDown(self):
        self.temp_dir.cleanup()

    def test_add_todo_from_form_and_render_list(self):
        post_response = call_app(
            self.app,
            method="POST",
            path="/todos",
            form_data={"title": "Review pull request"},
        )
        page_response = call_app(self.app, method="GET", path="/")

        self.assertTrue(post_response["status"].startswith("303"))
        self.assertIn("Review pull request", page_response["body"])
        self.assertIn("Todo App", page_response["body"])

    def test_complete_todo_from_form_route(self):
        todo = self.store.add("Prepare demo")

        response = call_app(self.app, method="POST", path=f"/todos/{todo.id}/complete")
        page_response = call_app(self.app, method="GET", path="/")

        self.assertTrue(response["status"].startswith("303"))
        self.assertTrue(self.store.get(todo.id).completed)
        self.assertIn("Completed", page_response["body"])

    def test_delete_todo_from_form_route(self):
        todo = self.store.add("Clean up backlog")

        response = call_app(self.app, method="POST", path=f"/todos/{todo.id}/delete")
        page_response = call_app(self.app, method="GET", path="/")

        self.assertTrue(response["status"].startswith("303"))
        self.assertEqual([], self.store.list_all())
        self.assertIn("No todos yet", page_response["body"])

    def test_empty_title_shows_validation_error(self):
        response = call_app(
            self.app,
            method="POST",
            path="/todos",
            form_data={"title": "   "},
        )

        self.assertTrue(response["status"].startswith("400"))
        self.assertIn("Todo title cannot be empty.", response["body"])


if __name__ == "__main__":
    unittest.main()
