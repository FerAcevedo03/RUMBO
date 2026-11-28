"""Pruebas del PARADIGMA FUNCIONAL (models/processor.py).

Verifican que el scoring, el ranking, los filtros y la cotización (construidos
con map/filter/reduce/lambda) devuelvan resultados correctos y estables.
"""

import unittest

from models.data import DESTINATIONS, PACKAGES
from models import processor


class TestScoring(unittest.TestCase):
    def setUp(self):
        # Preferencias de referencia orientadas a un destino cultural andino.
        self.preferencias = {
            "presupuesto": "moderado",
            "duracion": 5,
            "tipo_viaje": "cultural",
            "clima": "templado",
            "actividades": ["montana", "fotografia"],
            "grupo": "pareja",
            "intensidad": "media",
            "accesibilidad": "estandar",
        }

    def test_puntuacion_devuelve_estructura_esperada(self):
        destino = DESTINATIONS[0]
        resultado = processor.calcular_puntuacion_destino(destino, self.preferencias)
        self.assertIn("porcentaje", resultado)
        self.assertIn("detalles", resultado)
        self.assertIn("puntuacion_total", resultado)

    def test_porcentaje_dentro_de_rango(self):
        # El procesador acota el porcentaje entre 35 y 99.
        for destino in DESTINATIONS:
            porcentaje = processor.calcular_puntuacion_destino(destino, self.preferencias)["porcentaje"]
            self.assertGreaterEqual(porcentaje, 35)
            self.assertLessEqual(porcentaje, 99)

    def test_presupuesto_exacto_puntua_mas_que_incompatible(self):
        destino = DESTINATIONS[0]
        nivel_valido = destino["budget_level"][0]
        alta = processor.calcular_puntuacion_presupuesto(destino, nivel_valido)
        baja = processor.calcular_puntuacion_presupuesto(destino, "___inexistente___")
        self.assertGreater(alta, baja)

    def test_duracion_ideal_da_maximo(self):
        destino = DESTINATIONS[0]
        dias_ideales = destino["ideal_duration_min"]
        self.assertEqual(processor.calcular_puntuacion_duracion(destino, dias_ideales), 20)


class TestRanking(unittest.TestCase):
    def setUp(self):
        self.preferencias = {
            "presupuesto": "moderado",
            "duracion": 5,
            "tipo_viaje": "cultural",
            "clima": "templado",
            "actividades": [],
            "grupo": "pareja",
        }

    def test_ranking_ordenado_descendente(self):
        ranking = processor.ranking_destinos(self.preferencias)
        porcentajes = [d["scoring"]["porcentaje"] for d in ranking]
        self.assertEqual(porcentajes, sorted(porcentajes, reverse=True))

    def test_ranking_incluye_todos_los_destinos(self):
        ranking = processor.ranking_destinos(self.preferencias)
        self.assertEqual(len(ranking), len(DESTINATIONS))

    def test_recomendacion_principal_es_la_de_mayor_puntaje(self):
        principal = processor.obtener_recomendacion_principal(self.preferencias)
        ranking = processor.ranking_destinos(self.preferencias)
        self.assertEqual(principal["slug"], ranking[0]["slug"])

    def test_alternativas_excluyen_a_la_principal(self):
        principal = processor.obtener_recomendacion_principal(self.preferencias)
        alternativas = processor.obtener_alternativas(self.preferencias, cantidad=3)
        slugs = [a["slug"] for a in alternativas]
        self.assertNotIn(principal["slug"], slugs)
        self.assertLessEqual(len(alternativas), 3)


class TestFiltros(unittest.TestCase):
    def test_filtrar_por_texto(self):
        objetivo = DESTINATIONS[0]["name"]
        resultado = processor.filtrar_destinos(DESTINATIONS, query=objetivo)
        self.assertTrue(any(d["name"] == objetivo for d in resultado))

    def test_orden_precio_ascendente(self):
        resultado = processor.filtrar_destinos(DESTINATIONS, orden="precio_asc")
        precios = [d["base_price"] for d in resultado]
        self.assertEqual(precios, sorted(precios))

    def test_filtro_sin_coincidencias_devuelve_vacio(self):
        resultado = processor.filtrar_destinos(DESTINATIONS, query="zzz_no_existe_zzz")
        self.assertEqual(resultado, [])


class TestValidacion(unittest.TestCase):
    def test_preferencias_validas(self):
        prefs = {
            "presupuesto": "moderado",
            "clima": "templado",
            "duracion": 5,
            "grupo": "pareja",
            "tipo_viaje": "cultural",
            "actividades": [],
        }
        self.assertTrue(processor.validar_preferencias(prefs)["validas"])

    def test_preferencias_invalidas(self):
        prefs = {
            "presupuesto": "carisimo",   # valor inexistente
            "clima": "templado",
            "duracion": 99,              # fuera de rango
            "grupo": "pareja",
            "tipo_viaje": "cultural",
            "actividades": [],
        }
        self.assertFalse(processor.validar_preferencias(prefs)["validas"])


class TestCotizacion(unittest.TestCase):
    def test_cotizacion_de_paquete_valido(self):
        package_id = PACKAGES[0]["id"]
        item = {"package_id": package_id, "travelers": 2, "extras": ["insurance"]}
        cotizado = processor.calcular_cotizacion_item(item)
        self.assertIsNotNone(cotizado)
        self.assertEqual(cotizado["travelers"], 2)
        self.assertGreater(cotizado["subtotal"], 0)

    def test_cotizacion_paquete_inexistente_devuelve_none(self):
        self.assertIsNone(processor.calcular_cotizacion_item({"package_id": "no_existe"}))

    def test_resumen_carrito_suma_subtotales(self):
        items = [{"package_id": PACKAGES[0]["id"], "travelers": 1, "extras": []}]
        resumen = processor.calcular_resumen_carrito(items)
        self.assertGreater(resumen["total"], 0)
        self.assertEqual(resumen["currency"], "PEN")

    def test_cupon_invalido_reporta_error(self):
        items = [{"package_id": PACKAGES[0]["id"], "travelers": 1, "extras": []}]
        resumen = processor.calcular_resumen_carrito(items, coupon_code="NO_EXISTE")
        self.assertIsNotNone(resumen["coupon_error"])


class TestItinerarioYMetricas(unittest.TestCase):
    def test_itinerario_respeta_numero_de_dias(self):
        destino = DESTINATIONS[0]
        agenda = processor.generar_itinerario(destino, 4)
        self.assertEqual(len(agenda), 4)
        self.assertEqual(agenda[0]["day"], 1)

    def test_metricas_catalogo_coherentes(self):
        metricas = processor.metricas_catalogo()
        self.assertEqual(metricas["destinations"], len(DESTINATIONS))
        self.assertEqual(metricas["packages"], len(PACKAGES))
        self.assertGreater(metricas["average_price"], 0)


if __name__ == "__main__":
    unittest.main()
