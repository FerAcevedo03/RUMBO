"""Pruebas de INTEGRACIÓN de la interfaz web (app.py con Flask test client).

Confirman que las rutas principales respondan, que la API entregue los datos
esperados y que el flujo formulario -> recomendación funcione de extremo a extremo.
"""

import unittest

import app as app_module
from models.data import DESTINATIONS, PACKAGES


class TestRutasPrincipales(unittest.TestCase):
    def setUp(self):
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def test_home_responde(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_explorar_responde(self):
        self.assertEqual(self.client.get("/explorar").status_code, 200)

    def test_formulario_responde(self):
        self.assertEqual(self.client.get("/formulario").status_code, 200)

    def test_detalle_destino_valido(self):
        slug = DESTINATIONS[0]["slug"]
        self.assertEqual(self.client.get(f"/destino/{slug}").status_code, 200)

    def test_detalle_destino_inexistente_da_404(self):
        self.assertEqual(self.client.get("/destino/no-existe-xyz").status_code, 404)


class TestAPI(unittest.TestCase):
    def setUp(self):
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def test_api_destinos_devuelve_json(self):
        respuesta = self.client.get("/api/destinos")
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertTrue(datos["success"])
        self.assertEqual(datos["count"], len(DESTINATIONS))
        self.assertEqual(len(datos["destinations"]), len(DESTINATIONS))

    def test_api_itinerario(self):
        slug = DESTINATIONS[0]["slug"]
        respuesta = self.client.get(f"/api/destinos/{slug}/itinerario?dias=4")
        self.assertEqual(respuesta.status_code, 200)

    def test_api_generar_recomendacion(self):
        # La API espera preferencias YA normalizadas dentro de la clave "preferencias".
        payload = {
            "preferencias": {
                "presupuesto": "moderado",
                "duracion": 5,
                "tipo_viaje": "cultural",
                "clima": "templado",
                "grupo": "pareja",
                "actividades": ["montana"],
                "intensidad": "media",
                "accesibilidad": "estandar",
            }
        }
        respuesta = self.client.post("/api/generar-recomendacion", json=payload)
        self.assertEqual(respuesta.status_code, 200)
        datos = respuesta.get_json()
        self.assertTrue(datos["success"])
        self.assertIn("recomendacion", datos)


class TestFlujoRecomendacion(unittest.TestCase):
    def setUp(self):
        app_module.app.config["TESTING"] = True
        self.client = app_module.app.test_client()

    def test_formulario_post_genera_recomendacion(self):
        payload = {
            "presupuesto": "medio",
            "duracion": "media",
            "tipo_viaje": "cultural",
            "clima": "templado",
            "grupo": "pareja",
        }
        # follow_redirects para llegar a la vista final de recomendación.
        respuesta = self.client.post("/formulario", data=payload, follow_redirects=True)
        self.assertEqual(respuesta.status_code, 200)


if __name__ == "__main__":
    unittest.main()
