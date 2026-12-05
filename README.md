# client-demo Todo App

A small web-based Todo application with local SQLite persistence.

## Features

- Add a new todo item
- View the current todo list
- Mark a todo as complete
- Delete a todo
- Persist todos locally between restarts

## Requirements

- Python 3.9+

## Run locally

From the repository root:

```bash
python app.py
```

Then open <http://127.0.0.1:8000> in your browser.

### Optional server settings

```bash
python app.py --host 0.0.0.0 --port 9000 --db-path ./data/custom-todos.db
```

## Run tests

```bash
python -m unittest discover -s tests -v
```

## Project structure

- `app.py` - server entry point
- `todo_app.py` - todo persistence and WSGI application logic
- `tests/test_todo_app.py` - automated tests for core behavior
