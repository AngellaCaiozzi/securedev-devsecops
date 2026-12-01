"""Pruebas funcionales del código original (fase 1)."""
import unittest

from app import app


class TestApp(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_index_responde(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)

    def test_index_muestra_input(self):
        resp = self.client.get("/?input=Hola")
        self.assertIn("Hola", resp.get_data(as_text=True))


if __name__ == "__main__":
    unittest.main()
