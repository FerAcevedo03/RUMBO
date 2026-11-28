"""Paradigma lógico: reglas declarativas con kanren (programación relacional).

El motor lógico se construye con **kanren** (miniKanren para Python). La base de
conocimiento se declara como un conjunto de *hechos* (relaciones) y las consultas
se resuelven por **unificación**: no describimos CÓMO buscar, sino QUÉ relación
debe cumplirse. La regla `recomendacion_fuerte` es una inferencia real: una
conjunción de tres relaciones que solo se satisface si las tres unifican.

Si kanren no estuviese instalado, se activa una degradación controlada
(equivalente en Python puro) para que la aplicación nunca deje de arrancar; el
README explica cómo instalar el motor completo. En condiciones normales, con
`pip install -r requirements-logical.txt`, corre kanren.
"""

from models.data import DESTINATIONS

try:
    from kanren import Relation, fact, run, var, eq
    KANREN_AVAILABLE = True
except Exception:  # pragma: no cover - depende del entorno del usuario
    Relation = fact = run = var = eq = None
    KANREN_AVAILABLE = False


# ---------------------------------------------------------------------------
# Construcción de la base de hechos (solo si kanren está disponible)
# ---------------------------------------------------------------------------
if KANREN_AVAILABLE:
    # Cada relación es un predicado lógico. Los hechos se declaran una sola vez
    # al importar el módulo; kanren los indexa para resolver por unificación.
    presupuesto_rel = Relation()   # presupuesto_rel(Destino, Nivel)
    tipo_viaje_rel = Relation()    # tipo_viaje_rel(Destino, Tipo)
    clima_rel = Relation()         # clima_rel(Destino, Clima)
    actividad_rel = Relation()     # actividad_rel(Destino, Actividad)
    grupo_rel = Relation()         # grupo_rel(Destino, Grupo)
    intensidad_rel = Relation()    # intensidad_rel(Destino, Intensidad)
    duracion_rel = Relation()      # duracion_rel(Destino, DiaValido)

    def _cargar_hechos():
        for destino in DESTINATIONS:
            nombre = destino["name"]
            for nivel in destino["budget_level"]:
                fact(presupuesto_rel, nombre, nivel)
            for tipo in destino["trip_types"]:
                fact(tipo_viaje_rel, nombre, tipo)
            fact(clima_rel, nombre, destino["climate"])
            for actividad in destino["activities"]:
                fact(actividad_rel, nombre, actividad)
            for grupo in destino["group_types"]:
                fact(grupo_rel, nombre, grupo)
            for intensidad in destino.get("intensity", []):
                fact(intensidad_rel, nombre, intensidad)
            # El rango [min, max] se despliega como hechos de días válidos, de
            # modo que "¿la duración D es compatible?" es una consulta de
            # pertenencia resuelta por el motor lógico.
            for dia in range(destino["ideal_duration_min"], destino["ideal_duration_max"] + 1):
                fact(duracion_rel, nombre, dia)

    _cargar_hechos()

    def _consultar(*objetivos):
        """Devuelve True si la conjunción de objetivos lógicos es satisfacible.

        Se ata un testigo a True mediante unificación (eq). Si todas las
        relaciones unifican, kanren devuelve una solución y la lista no queda
        vacía; si alguna falla, no hay solución.
        """
        testigo = var()
        soluciones = run(1, testigo, eq(testigo, True), *objetivos)
        return len(soluciones) > 0


# ---------------------------------------------------------------------------
# Utilidad para el fallback declarativo (Python puro)
# ---------------------------------------------------------------------------
def _destino(nombre):
    return next((d for d in DESTINATIONS if d["name"] == nombre), None)


# ---------------------------------------------------------------------------
# Predicados públicos: misma interfaz para kanren y para el fallback
# ---------------------------------------------------------------------------
def es_compatible_presupuesto(nombre, valor):
    if KANREN_AVAILABLE:
        return _consultar(presupuesto_rel(nombre, valor))
    destino = _destino(nombre)
    return bool(destino and valor in destino["budget_level"])


def es_compatible_tipo_viaje(nombre, valor):
    if KANREN_AVAILABLE:
        return _consultar(tipo_viaje_rel(nombre, valor))
    destino = _destino(nombre)
    return bool(destino and valor in destino["trip_types"])


def es_compatible_clima(nombre, valor):
    if KANREN_AVAILABLE:
        return _consultar(clima_rel(nombre, valor))
    destino = _destino(nombre)
    return bool(destino and destino["climate"] == valor)


def es_compatible_duracion(nombre, dias):
    if KANREN_AVAILABLE:
        return _consultar(duracion_rel(nombre, dias))
    destino = _destino(nombre)
    return bool(destino and destino["ideal_duration_min"] <= dias <= destino["ideal_duration_max"])


def es_compatible_actividad(nombre, valor):
    if KANREN_AVAILABLE:
        return _consultar(actividad_rel(nombre, valor))
    destino = _destino(nombre)
    return bool(destino and valor in destino["activities"])


def es_compatible_grupo(nombre, valor):
    if KANREN_AVAILABLE:
        return _consultar(grupo_rel(nombre, valor))
    destino = _destino(nombre)
    return bool(destino and valor in destino["group_types"])


def es_compatible_intensidad(nombre, valor):
    if not valor:
        return True
    if KANREN_AVAILABLE:
        return _consultar(intensidad_rel(nombre, valor))
    destino = _destino(nombre)
    return bool(destino and valor in destino.get("intensity", []))


def es_recomendacion_fuerte(nombre, presupuesto, clima, tipo_viaje):
    """Inferencia lógica: conjunción de tres relaciones.

    En kanren es una consulta con tres objetivos que deben unificar a la vez
    (equivale a la regla recomendacion_fuerte(D,P,C,T) :- presupuesto(D,P),
    clima(D,C), tipo_viaje(D,T)).
    """
    if KANREN_AVAILABLE:
        return _consultar(
            presupuesto_rel(nombre, presupuesto),
            clima_rel(nombre, clima),
            tipo_viaje_rel(nombre, tipo_viaje),
        )
    return all(
        [
            es_compatible_presupuesto(nombre, presupuesto),
            es_compatible_clima(nombre, clima),
            es_compatible_tipo_viaje(nombre, tipo_viaje),
        ]
    )


def verificar_compatibilidad_logica(destino_nombre, preferencias):
    actividades = preferencias.get("actividades", [])
    actividad = actividades[0] if actividades else ""
    return {
        "presupuesto": es_compatible_presupuesto(destino_nombre, preferencias.get("presupuesto")),
        "tipo_viaje": es_compatible_tipo_viaje(destino_nombre, preferencias.get("tipo_viaje")),
        "clima": es_compatible_clima(destino_nombre, preferencias.get("clima")),
        "duracion": es_compatible_duracion(destino_nombre, preferencias.get("duracion", 5)),
        "actividad": es_compatible_actividad(destino_nombre, actividad) if actividad else True,
        "grupo": es_compatible_grupo(destino_nombre, preferencias.get("grupo")),
        "intensidad": es_compatible_intensidad(destino_nombre, preferencias.get("intensidad")),
        "recomendacion_fuerte": es_recomendacion_fuerte(
            destino_nombre,
            preferencias.get("presupuesto"),
            preferencias.get("clima"),
            preferencias.get("tipo_viaje"),
        ),
    }


def contar_compatibilidades(resultado_reglas):
    return sum(1 for valor in resultado_reglas.values() if valor)


def estado_motor_logico():
    return {
        "engine": "kanren" if KANREN_AVAILABLE else "fallback declarativo",
        "available": KANREN_AVAILABLE,
    }
