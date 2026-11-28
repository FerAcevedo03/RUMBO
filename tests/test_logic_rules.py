"""Pruebas del PARADIGMA LÓGICO (models/logic_rules.py).

Comprueban que las reglas e inferencias declarativas (kanren o el fallback
declarativo equivalente) respondan correctamente a hechos verdaderos y falsos.
Al usar los datos reales de la base de conocimiento, las pruebas funcionan con
cualquiera de los dos motores.
"""

import unittest

from models.data import DESTINATIONS
from models import logic_rules


class TestReglasIndividuales(unittest.TestCase):
    def setUp(self):
        # Tomamos un destino real y extraemos hechos verdaderos de su ficha.
        self.destino = DESTINATIONS[0]
        self.nombre = self.destino["name"]

    def test_presupuesto_compatible_verdadero(self):
        nivel = self.destino["budget_level"][0]
        self.assertTrue(logic_rules.es_compatible_presupuesto(self.nombre, nivel))

    def test_presupuesto_compatible_falso(self):
        self.assertFalse(logic_rules.es_compatible_presupuesto(self.nombre, "___no___"))

    def test_tipo_viaje_compatible(self):
        tipo = self.destino["trip_types"][0]
        self.assertTrue(logic_rules.es_compatible_tipo_viaje(self.nombre, tipo))

    def test_clima_compatible(self):
        self.assertTrue(logic_rules.es_compatible_clima(self.nombre, self.destino["climate"]))
        self.assertFalse(logic_rules.es_compatible_clima(self.nombre, "___clima___"))

    def test_duracion_dentro_de_rango(self):
        dias = self.destino["ideal_duration_min"]
        self.assertTrue(logic_rules.es_compatible_duracion(self.nombre, dias))
        self.assertFalse(logic_rules.es_compatible_duracion(self.nombre, 999))

    def test_actividad_compatible(self):
        actividad = self.destino["activities"][0]
        self.assertTrue(logic_rules.es_compatible_actividad(self.nombre, actividad))

    def test_grupo_compatible(self):
        grupo = self.destino["group_types"][0]
        self.assertTrue(logic_rules.es_compatible_grupo(self.nombre, grupo))


class TestInferenciaCompuesta(unittest.TestCase):
    """La regla recomendacion_fuerte combina 3 hechos (inferencia lógica)."""

    def setUp(self):
        self.destino = DESTINATIONS[0]
        self.nombre = self.destino["name"]

    def test_recomendacion_fuerte_verdadera(self):
        presupuesto = self.destino["budget_level"][0]
        clima = self.destino["climate"]
        tipo = self.destino["trip_types"][0]
        self.assertTrue(
            logic_rules.es_recomendacion_fuerte(self.nombre, presupuesto, clima, tipo)
        )

    def test_recomendacion_fuerte_falsa_si_falla_un_hecho(self):
        presupuesto = self.destino["budget_level"][0]
        tipo = self.destino["trip_types"][0]
        # Clima incorrecto -> la conjunción debe fallar.
        self.assertFalse(
            logic_rules.es_recomendacion_fuerte(self.nombre, presupuesto, "___clima___", tipo)
        )


class TestVerificacionGlobal(unittest.TestCase):
    def test_verificar_compatibilidad_devuelve_ocho_reglas(self):
        destino = DESTINATIONS[0]
        preferencias = {
            "presupuesto": destino["budget_level"][0],
            "tipo_viaje": destino["trip_types"][0],
            "clima": destino["climate"],
            "duracion": destino["ideal_duration_min"],
            "actividades": [destino["activities"][0]],
            "grupo": destino["group_types"][0],
            "intensidad": (destino.get("intensity") or [""])[0],
        }
        reglas = logic_rules.verificar_compatibilidad_logica(destino["name"], preferencias)
        self.assertEqual(len(reglas), 8)
        # Con hechos tomados del propio destino, todas deben cumplirse.
        self.assertEqual(logic_rules.contar_compatibilidades(reglas), 8)

    def test_contar_compatibilidades(self):
        muestra = {"a": True, "b": False, "c": True}
        self.assertEqual(logic_rules.contar_compatibilidades(muestra), 2)

    def test_estado_motor_reporta_engine(self):
        estado = logic_rules.estado_motor_logico()
        self.assertIn("engine", estado)
        self.assertIn("available", estado)


if __name__ == "__main__":
    unittest.main()
