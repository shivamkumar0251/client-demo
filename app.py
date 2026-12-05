from argparse import ArgumentParser
from pathlib import Path
from wsgiref.simple_server import make_server

from todo_app import TodoStore, create_app


def main() -> None:
    project_root = Path(__file__).resolve().parent
    default_db_path = project_root / "data" / "todos.db"

    parser = ArgumentParser(description="Run the todo web application.")
    parser.add_argument("--host", default="127.0.0.1", help="Host interface to bind.")
    parser.add_argument("--port", default=8000, type=int, help="Port to listen on.")
    parser.add_argument(
        "--db-path",
        default=str(default_db_path),
        help="Path to the SQLite database file.",
    )
    args = parser.parse_args()

    store = TodoStore(args.db_path)
    app = create_app(store)

    print(f"Serving Todo App on http://{args.host}:{args.port}")
    print(f"Persisting data in {Path(args.db_path).resolve()}")
    with make_server(args.host, args.port, app) as server:
        server.serve_forever()


if __name__ == "__main__":
    main()
