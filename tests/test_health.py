import json
import sys
import threading
import unittest
from pathlib import Path
from urllib.request import urlopen

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import HEALTH_RESPONSE, create_server


class HealthEndpointTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.server = create_server(port=0)
        cls.thread = threading.Thread(target=cls.server.serve_forever, daemon=True)
        cls.thread.start()
        cls.base_url = f"http://127.0.0.1:{cls.server.server_address[1]}"

    @classmethod
    def tearDownClass(cls) -> None:
        cls.server.shutdown()
        cls.server.server_close()
        cls.thread.join(timeout=5)

    def test_get_health_returns_ok_json(self) -> None:
        with urlopen(f"{self.base_url}/health") as response:
            status_code = response.status
            content_type = response.headers.get_content_type()
            payload = json.load(response)

        self.assertEqual(status_code, 200)
        self.assertEqual(content_type, "application/json")
        self.assertEqual(payload, HEALTH_RESPONSE)
        self.assertEqual(payload["status"], "ok")


if __name__ == "__main__":
    unittest.main()
