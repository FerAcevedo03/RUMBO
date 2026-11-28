"""Pruebas del PARADIGMA IMPERATIVO/OO (controllers/controller.py).

Verifican que el controlador orqueste correctamente la normalización de datos
del formulario, la validación, y la generación de la recomendación final
integrando los módulos funcional y lógico.
"""

import unittest

from controllers.controller import TravelRecommendationController


class TestNormalizacion(unittest.TestCase):
    def setUp(self):
        self.ctrl = TravelRecommendationController()

    def test_mapea_presupuesto_y_duracion(self):
        datos = {"presupuesto": "medio", "duracion": "media", "tipo_viaje": "cultural"}
        prefs = self.ctrl.normalizar_preferencias(datos)
        self.assertEqual(prefs["presupuesto"], "moderado")
        self.assertEqual(prefs["duracion"], 5)

    def test_duracion_no_numerica_se_neutraliza(self):
        prefs = self.ctrl.normalizar_preferencias({"duracion": "??"})
        self.assertIsInstance(prefs["duracion"], int)

    def test_actividades_se_normalizan_a_lista(self):
        prefs = self.ctrl.normalizar_preferencias(
            {"actividades": ["senderismo", "natacion"]}
        )
        self.assertIn("montana", prefs["actividades"])
        self.assertIn("playa", prefs["actividades"])


class TestProcesarPreferencias(unittest.TestCase):
    def setUp(self):
        self.ctrl = TravelRecommendationController()

    def test_datos_validos_devuelven_success(self):
        datos = {
            "presupuesto": "medio",
            "duracion": "media",
            "tipo_viaje": "cultural",
            "clima": "templado",
            "grupo": "pareja",
        }
        resultado = self.ctrl.procesar_preferencias(datos)
        self.assertTrue(resultado["success"])
        self.assertIn("preferencias", resultado)

    def test_datos_invalidos_devuelven_error(self):
        datos = {"presupuesto": "medio", "tipo_viaje": "cultural", "clima": "x"}
        resultado = self.ctrl.procesar_preferencias(datos)
        self.assertFalse(resultado["success"])
        self.assertIn("detalles", resultado)


class TestGenerarRecomendacion(unittest.TestCase):
    def setUp(self):
        self.ctrl = TravelRecommendationController()
        self.preferencias = {
            "presupuesto": "moderado",
            "duracion": 5,
            "tipo_viaje": "cultural",
            "clima": "templado",
            "grupo": "pareja",
            "actividades": ["montana"],
            "intensidad": "media",
            "accesibilidad": "estandar",
        }

    def test_recomendacion_end_to_end(self):
        resultado = self.ctrl.generar_recomendacion(self.preferencias)
        self.assertTrue(resultado["success"])
        recomendacion = resultado["recomendacion"]
        # Integra el módulo funcional (scoring) y el lógico (compatibilidad).
        self.assertIn("puntuacion_final", recomendacion)
        self.assertIn("compatibilidad_logica", recomendacion)
        self.assertIn("razones", recomendacion)
        self.assertIn("itinerary", recomendacion)
        self.assertGreater(len(recomendacion["razones"]), 0)

    def test_alternativas_y_ranking_presentes(self):
        resultado = self.ctrl.generar_recomendacion(self.preferencias)
        self.assertIn("alternativas", resultado)
        self.assertIn("ranking", resultado)
        self.assertLessEqual(len(resultado["ranking"]), 6)

    def test_sin_preferencias_devuelve_error(self):
        resultado = self.ctrl.generar_recomendacion({})
        self.assertFalse(resultado["success"])


class TestEstadisticas(unittest.TestCase):
    def test_estadisticas_sin_historial(self):
        stats = TravelRecommendationController.obtener_estadisticas()
        self.assertEqual(stats["total_recomendaciones_generadas"], 0)
        self.assertGreater(stats["total_destinos"], 0)


if __name__ == "__main__":
    unittest.main()
