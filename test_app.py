"""Pruebas funcionales y de seguridad de la versión corregida (fase 2)."""
import unittest

from app import XSS_ATTEMPTS, app


class TestFuncional(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_index_responde(self):
        resp = self.client.get("/")
        self.assertEqual(resp.status_code, 200)

    def test_index_muestra_input(self):
        resp = self.client.get("/?input=Hola")
        self.assertIn("Hola", resp.get_data(as_text=True))

    def test_health(self):
        resp = self.client.get("/health")
        self.assertEqual(resp.get_json()["status"], "ok")

    def test_metrics(self):
        self.client.get("/")
        resp = self.client.get("/metrics")
        self.assertIn("http_requests_total", resp.get_data(as_text=True))


class TestSeguridad(unittest.TestCase):

    def setUp(self):
        self.client = app.test_client()

    def test_xss_script_se_escapa(self):
        resp = self.client.get("/?input=<script>alert(1)</script>")
        body = resp.get_data(as_text=True)
        self.assertNotIn("<script>", body)
        self.assertIn("&lt;script&gt;", body)

    def test_xss_atributo_se_escapa(self):
        resp = self.client.get('/?input="><img src=x onerror=alert(1)>')
        body = resp.get_data(as_text=True)
        self.assertNotIn("<img", body)

    def test_intento_xss_se_cuenta(self):
        antes = XSS_ATTEMPTS._value.get()
        self.client.get("/?input=<script>alert(1)</script>")
        self.assertEqual(XSS_ATTEMPTS._value.get(), antes + 1)

    def test_entrada_larga_rechazada(self):
        resp = self.client.get("/?input=" + "A" * 500)
        self.assertEqual(resp.status_code, 400)

    def test_cabeceras_de_seguridad(self):
        resp = self.client.get("/")
        self.assertIn("default-src 'none'", resp.headers["Content-Security-Policy"])
        self.assertEqual(resp.headers["X-Content-Type-Options"], "nosniff")
        self.assertEqual(resp.headers["X-Frame-Options"], "DENY")


if __name__ == "__main__":
    unittest.main()
