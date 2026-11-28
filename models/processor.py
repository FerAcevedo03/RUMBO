"""Paradigma funcional: scoring, filtros, cotización e itinerarios.

La mayoría de funciones son puras: reciben datos y devuelven nuevos datos sin
modificar el estado global. Se usan map, filter, reduce y comprehensions para
hacer visible el enfoque funcional del proyecto académico.
"""

from datetime import date, datetime
from functools import reduce
from math import ceil
from models.data import DESTINATIONS, PACKAGES, EXTRAS, COUPONS


def obtener_destino_por_nombre(nombre):
    return next((d for d in DESTINATIONS if d["name"].lower() == str(nombre).lower()), None)


def obtener_destino_por_slug(slug):
    return next((d for d in DESTINATIONS if d["slug"] == slug), None)


def obtener_paquete_por_id(package_id):
    return next((p for p in PACKAGES if p["id"] == package_id), None)


def paquetes_por_destino(slug):
    return list(filter(lambda p: p["destination_slug"] == slug, PACKAGES))


def calcular_puntuacion_presupuesto(destino, presupuesto):
    niveles = destino.get("budget_level", [])
    if presupuesto in niveles:
        return 25
    cercania = {
        ("economico", "moderado"): 12,
        ("moderado", "economico"): 15,
        ("moderado", "premium"): 12,
        ("premium", "moderado"): 15,
    }
    return max((cercania.get((presupuesto, nivel), 4) for nivel in niveles), default=0)


def calcular_puntuacion_duracion(destino, dias):
    minimo = destino["ideal_duration_min"]
    maximo = destino["ideal_duration_max"]
    if minimo <= dias <= maximo:
        return 20
    distancia = min(abs(dias - minimo), abs(dias - maximo))
    return max(4, 20 - distancia * 4)


def calcular_puntuacion_lista(valores_destino, valores_usuario, puntos_por_match, maximo):
    usuario = valores_usuario if isinstance(valores_usuario, list) else [valores_usuario]
    coincidencias = list(filter(lambda item: item in valores_destino, usuario))
    return min(len(coincidencias) * puntos_por_match, maximo)


def calcular_puntuacion_clima(destino, clima):
    return 15 if destino.get("climate") == clima else 4


def calcular_puntuacion_grupo(destino, grupo):
    return 10 if grupo in destino.get("group_types", []) else 2


def calcular_puntuacion_intensidad(destino, intensidad):
    if not intensidad:
        return 5
    return 8 if intensidad in destino.get("intensity", []) else 2


def calcular_puntuacion_accesibilidad(destino, accesibilidad):
    if not accesibilidad:
        return 4
    return 7 if accesibilidad in destino.get("accessibility", []) else 1


def calcular_puntuacion_destino(destino, preferencias):
    """Calcula una compatibilidad normalizada sobre 100 puntos."""
    detalles = {
        "presupuesto": calcular_puntuacion_presupuesto(destino, preferencias.get("presupuesto")),
        "duracion": calcular_puntuacion_duracion(destino, preferencias.get("duracion", 5)),
        "tipo_viaje": calcular_puntuacion_lista(
            destino.get("trip_types", []), preferencias.get("tipo_viaje", []), 20, 20
        ),
        "clima": calcular_puntuacion_clima(destino, preferencias.get("clima")),
        "actividades": calcular_puntuacion_lista(
            destino.get("activities", []), preferencias.get("actividades", []), 6, 15
        ),
        "grupo": calcular_puntuacion_grupo(destino, preferencias.get("grupo")),
        "intensidad": calcular_puntuacion_intensidad(destino, preferencias.get("intensidad")),
        "accesibilidad": calcular_puntuacion_accesibilidad(destino, preferencias.get("accesibilidad")),
    }
    total = reduce(lambda acc, valor: acc + valor, detalles.values(), 0)
    maximo = 120
    porcentaje = min(99, max(35, round((total / maximo) * 100)))
    return {"puntuacion_total": total, "porcentaje": porcentaje, "detalles": detalles}


def ranking_destinos(preferencias):
    puntuados = list(
        map(lambda destino: {**destino, "scoring": calcular_puntuacion_destino(destino, preferencias)}, DESTINATIONS)
    )
    return sorted(
        puntuados,
        key=lambda item: (item["scoring"]["porcentaje"], item.get("rating", 0)),
        reverse=True,
    )


def obtener_recomendacion_principal(preferencias):
    ranking = ranking_destinos(preferencias)
    return ranking[0] if ranking else None


def obtener_alternativas(preferencias, cantidad=3, excluir_principal=True):
    ranking = ranking_destinos(preferencias)
    if excluir_principal:
        ranking = ranking[1:]
    return [
        {
            "slug": destino["slug"],
            "name": destino["name"],
            "country": destino["country"],
            "region": destino["region"],
            "image": destino["image"],
            "porcentaje": destino["scoring"]["porcentaje"],
            "rating": destino["rating"],
            "base_price": destino["base_price"],
        }
        for destino in ranking[:cantidad]
    ]


def validar_preferencias(preferencias):
    validaciones = {
        "presupuesto": preferencias.get("presupuesto") in {"economico", "moderado", "premium"},
        "clima": preferencias.get("clima") in {"calido", "templado", "frio"},
        "duracion": isinstance(preferencias.get("duracion"), int) and 1 <= preferencias["duracion"] <= 15,
        "grupo": preferencias.get("grupo") in {"solo", "pareja", "amigos", "familia"},
        "tipo_viaje": preferencias.get("tipo_viaje") in {
            "cultural", "aventura", "playa", "naturaleza", "gastronomico", "relax", "historico"
        },
        "actividades": isinstance(preferencias.get("actividades", []), list),
    }
    return {"validas": all(validaciones.values()), "detalles": validaciones}


def filtrar_destinos(destinos, query="", region="", tipo="", presupuesto="", orden="recomendados"):
    query_normalizada = query.strip().lower()

    def coincide(destino):
        texto = f'{destino["name"]} {destino["region"]} {destino["description"]}'.lower()
        return (
            (not query_normalizada or query_normalizada in texto)
            and (not region or destino["region"] == region)
            and (not tipo or tipo in destino["trip_types"])
            and (not presupuesto or presupuesto in destino["budget_level"])
        )

    filtrados = list(filter(coincide, destinos))
    ordenadores = {
        "precio_asc": lambda d: d["base_price"],
        "precio_desc": lambda d: -d["base_price"],
        "rating": lambda d: -d["rating"],
        "recomendados": lambda d: (not d.get("featured", False), -d["rating"]),
    }
    return sorted(filtrados, key=ordenadores.get(orden, ordenadores["recomendados"]))


def _temporada_multiplier(fecha_viaje):
    """Ajuste demostrativo por temporada, sin consultar servicios externos."""
    if not fecha_viaje:
        return 1.0
    try:
        fecha = datetime.strptime(fecha_viaje, "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return 1.0
    if fecha.month in {7, 8, 12}:
        return 1.12
    if fecha.month in {2, 3, 11}:
        return 0.95
    return 1.0


def calcular_cotizacion_item(item):
    paquete = obtener_paquete_por_id(item.get("package_id"))
    if not paquete:
        return None

    viajeros = max(1, min(int(item.get("travelers", 1)), 12))
    extras_ids = item.get("extras", []) or []
    extras_validos = [extra_id for extra_id in extras_ids if extra_id in EXTRAS]
    multiplicador = _temporada_multiplier(item.get("travel_date"))

    precio_paquete = round(paquete["price"] * viajeros * multiplicador, 2)
    precio_extras = round(
        reduce(lambda total, extra_id: total + EXTRAS[extra_id]["price"] * viajeros, extras_validos, 0), 2
    )
    subtotal = round(precio_paquete + precio_extras, 2)

    destino = obtener_destino_por_slug(paquete["destination_slug"])
    return {
        **item,
        "package": paquete,
        "destination": destino,
        "travelers": viajeros,
        "extras": extras_validos,
        "extra_details": [{"id": key, **EXTRAS[key]} for key in extras_validos],
        "season_multiplier": multiplicador,
        "package_total": precio_paquete,
        "extras_total": precio_extras,
        "subtotal": subtotal,
    }


def calcular_resumen_carrito(items, coupon_code=""):
    cotizados = [cotizado for cotizado in map(calcular_cotizacion_item, items) if cotizado]
    subtotal = round(reduce(lambda total, item: total + item["subtotal"], cotizados, 0), 2)
    codigo = (coupon_code or "").strip().upper()
    cupon = COUPONS.get(codigo)
    descuento = 0.0
    coupon_error = None

    if codigo and not cupon:
        coupon_error = "El cupón ingresado no existe."
    elif cupon:
        minimo = cupon.get("min_total", 0)
        if subtotal < minimo:
            coupon_error = f"Este cupón requiere una compra mínima de S/ {minimo:.2f}."
        elif cupon["type"] == "percent":
            descuento = subtotal * (cupon["value"] / 100)
        else:
            descuento = cupon["value"]

    descuento = round(min(descuento, subtotal), 2)
    base = max(0, subtotal - descuento)
    tarifa_servicio = round(base * 0.025, 2) if base else 0
    total = round(base + tarifa_servicio, 2)

    return {
        "items": cotizados,
        "subtotal": subtotal,
        "discount": descuento,
        "service_fee": tarifa_servicio,
        "total": total,
        "coupon_code": codigo if cupon and not coupon_error else "",
        "coupon": cupon if cupon and not coupon_error else None,
        "coupon_error": coupon_error,
        "currency": "PEN",
    }


def generar_itinerario(destino, dias):
    """Genera un itinerario coherente usando actividades del destino."""
    dias = max(1, min(int(dias), 15))
    nombre = destino["name"]
    actividades = destino.get("activities", []) or ["naturaleza"]

    plantillas = {
        "museos": ("Patrimonio e historia", f"Recorrido guiado por los principales espacios culturales de {nombre}."),
        "montana": ("Ruta de montaña", "Excursión progresiva con pausas, miradores y acompañamiento local."),
        "gastronomia": ("Sabores locales", "Mercado, degustación y una experiencia gastronómica representativa."),
        "playa": ("Día de costa", "Tiempo libre, actividad acuática opcional y atardecer frente al mar."),
        "deportes_extremos": ("Aventura controlada", "Actividad de aventura con operadores y equipamiento especializado."),
        "naturaleza": ("Naturaleza y biodiversidad", "Recorrido por paisajes naturales y puntos de observación."),
        "aventura": ("Exploración activa", "Circuito dinámico con desafíos de intensidad moderada."),
        "fotografia": ("Ruta fotográfica", "Paradas seleccionadas para capturar paisajes y vida local."),
        "vida_nocturna": ("Noche local", "Cena libre y recorrido por una zona segura de entretenimiento."),
    }

    agenda = [
        {
            "day": 1,
            "title": f"Llegada y primera mirada a {nombre}",
            "description": "Recepción, traslado, orientación del viaje y paseo suave de aclimatación.",
            "pace": "Suave",
        }
    ]

    for dia in range(2, dias + 1):
        if dia == dias:
            agenda.append(
                {
                    "day": dia,
                    "title": "Últimas experiencias y retorno",
                    "description": "Mañana libre, recomendaciones de compras locales y traslado de salida.",
                    "pace": "Suave",
                }
            )
            continue
        actividad = actividades[(dia - 2) % len(actividades)]
        titulo, descripcion = plantillas.get(actividad, ("Explora a tu ritmo", "Actividad flexible según el destino."))
        agenda.append(
            {
                "day": dia,
                "title": titulo,
                "description": descripcion,
                "pace": "Activo" if actividad in {"montana", "aventura", "deportes_extremos"} else "Moderado",
            }
        )
    return agenda


def metricas_catalogo():
    precios = list(map(lambda d: d["base_price"], DESTINATIONS))
    promedio = round(reduce(lambda a, b: a + b, precios, 0) / len(precios), 2)
    return {
        "destinations": len(DESTINATIONS),
        "packages": len(PACKAGES),
        "regions": len(set(map(lambda d: d["region"], DESTINATIONS))),
        "average_price": promedio,
    }
