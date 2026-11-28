"""Paradigma imperativo/OO: controlador principal de rumbo."""

from models.data import DESTINATIONS, ACTIVITY_LABELS, TRIP_TYPE_LABELS
from models.logic_rules import verificar_compatibilidad_logica, contar_compatibilidades
from models.processor import (
    obtener_recomendacion_principal,
    obtener_alternativas,
    validar_preferencias,
    ranking_destinos,
    generar_itinerario,
)


class TravelRecommendationController:
    """Orquesta normalización, validación, ranking e inferencia lógica."""

    presupuesto_map = {"bajo": "economico", "medio": "moderado", "alto": "premium"}
    duracion_map = {"corta": 2, "media": 5, "larga": 10, "extensa": 15}
    actividad_map = {
        "senderismo": "montana",
        "natacion": "playa",
        "fotografia": "fotografia",
        "vida_nocturna": "vida_nocturna",
    }

    @staticmethod
    def _get_list(datos, key):
        if hasattr(datos, "getlist"):
            return datos.getlist(key)
        value = datos.get(key, [])
        if isinstance(value, list):
            return value
        return [value] if value else []

    def normalizar_preferencias(self, datos):
        duracion_raw = datos.get("duracion") or 5
        duracion = self.duracion_map.get(duracion_raw, duracion_raw)
        try:
            duracion = int(duracion)
        except (TypeError, ValueError):
            duracion = 0

        actividades = [
            self.actividad_map.get(item, item)
            for item in self._get_list(datos, "actividades")
            if item
        ]

        return {
            "presupuesto": self.presupuesto_map.get(datos.get("presupuesto"), datos.get("presupuesto")),
            "duracion": duracion,
            "tipo_viaje": datos.get("tipo_viaje"),
            "clima": "frio" if datos.get("clima") == "muy_frio" else datos.get("clima"),
            "grupo": datos.get("grupo"),
            "genero": datos.get("genero") or "prefiero_no_decir",
            "actividades": actividades,
            "intensidad": datos.get("intensidad") or "media",
            "accesibilidad": datos.get("accesibilidad") or "estandar",
            "alojamiento": datos.get("alojamiento") or "hotel",
        }

    def procesar_preferencias(self, datos_formulario):
        preferencias = self.normalizar_preferencias(datos_formulario)
        validacion = validar_preferencias(preferencias)
        if not validacion["validas"]:
            return {
                "success": False,
                "error": "Revisa los campos marcados antes de continuar.",
                "detalles": validacion["detalles"],
                "preferencias": preferencias,
            }
        return {"success": True, "preferencias": preferencias}

    def generar_recomendacion(self, preferencias):
        if not preferencias:
            return {"success": False, "error": "No hay preferencias cargadas."}

        recomendacion = obtener_recomendacion_principal(preferencias)
        if not recomendacion:
            return {"success": False, "error": "No se pudo generar una recomendación."}

        reglas = verificar_compatibilidad_logica(recomendacion["name"], preferencias)
        enriquecida = {
            **recomendacion,
            "compatibilidad_logica": reglas,
            "coincidencias": contar_compatibilidades(reglas),
            "puntuacion_final": recomendacion["scoring"]["porcentaje"],
            "razones": self._generar_razones(recomendacion, preferencias),
            "itinerary": generar_itinerario(recomendacion, preferencias.get("duracion", 5)),
        }
        return {
            "success": True,
            "recomendacion": enriquecida,
            "alternativas": obtener_alternativas(preferencias, cantidad=4),
            "ranking": [
                {"slug": d["slug"], "name": d["name"], "score": d["scoring"]["porcentaje"]}
                for d in ranking_destinos(preferencias)[:6]
            ],
        }

    def _generar_razones(self, destino, preferencias):
        scoring = destino["scoring"]["detalles"]
        razones = []
        if scoring["presupuesto"] >= 20:
            razones.append("El precio del destino encaja con el nivel de presupuesto elegido.")
        if scoring["duracion"] >= 16:
            razones.append(f"La estadía de {preferencias['duracion']} días está dentro de su rango ideal.")
        if scoring["tipo_viaje"] >= 20:
            tipo = TRIP_TYPE_LABELS.get(preferencias["tipo_viaje"], preferencias["tipo_viaje"])
            razones.append(f"Su propuesta turística coincide con tu estilo de viaje {tipo.lower()}.")
        if scoring["clima"] == 15:
            razones.append(f"Tiene el clima {preferencias['clima']} que seleccionaste.")
        if scoring["actividades"] > 0 and preferencias.get("actividades"):
            coincidentes = [
                ACTIVITY_LABELS.get(a, a)
                for a in preferencias["actividades"]
                if a in destino["activities"]
            ]
            if coincidentes:
                razones.append("Incluye actividades clave: " + ", ".join(coincidentes[:3]) + ".")
        if scoring["grupo"] == 10:
            razones.append(f"Es una alternativa apropiada para viajar en modalidad: {preferencias['grupo']}.")
        return razones[:6] or ["Es el destino con mayor compatibilidad global de toda la base de conocimiento."]

    def obtener_detalles_recomendacion(self, recomendacion, alternativas=None):
        if not recomendacion:
            return {"success": False, "error": "No hay recomendación disponible."}
        return {"success": True, "destino": recomendacion, "alternativas": alternativas or []}

    @staticmethod
    def resetear_sistema():
        return {"success": True, "mensaje": "Búsqueda reiniciada."}

    @staticmethod
    def obtener_estadisticas(historial=None, bookings=0):
        historial = historial or []
        return {
            "total_destinos": len(DESTINATIONS),
            "total_recomendaciones_generadas": len(historial),
            "total_reservas": bookings,
            "promedio_compatibilidad": round(
                sum(item.get("puntuacion", 0) for item in historial) / len(historial), 1
            ) if historial else 0,
        }


controller = TravelRecommendationController()
