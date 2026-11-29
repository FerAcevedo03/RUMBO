"""Rumbo: recomendador y marketplace turístico académico."""

import os
import re
import uuid
from datetime import date, datetime, timedelta
from flask import (
    Flask,
    abort,
    flash,
    jsonify,
    redirect,
    render_template,
    request,
    session,
    url_for,
)

from controllers.controller import controller
from models.data import (
    DESTINATIONS,
    PACKAGES,
    EXTRAS,
    PAYMENT_METHODS,
    ACTIVITY_LABELS,
    TRIP_TYPE_LABELS,
)
from models.logic_rules import estado_motor_logico
from models.processor import (
    calcular_resumen_carrito,
    filtrar_destinos,
    generar_itinerario,
    metricas_catalogo,
    obtener_destino_por_slug,
    obtener_paquete_por_id,
    paquetes_por_destino,
)
from models.services import BookingRepository

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__)
app.config.update(
    SECRET_KEY=os.environ.get("RUMBO_SECRET", "RUMBO-dev-secret-change-in-production"),
    JSON_SORT_KEYS=False,
    SESSION_COOKIE_HTTPONLY=True,
    SESSION_COOKIE_SAMESITE="Lax",
)
booking_repository = BookingRepository(os.path.join(BASE_DIR, "storage", "bookings.json"))

DEMO_USERS = {
    "docente@rumbo.pe": {"password": "rumbo2026", "name": "Docente Frank Huamanchumo"},
    "admin@rumbo.pe": {"password": "admin2026", "name": "Administrador"},
}


def _cart():
    return session.setdefault("cart", [])


def _favorites():
    return session.setdefault("favorites", [])


def _cart_summary():
    return calcular_resumen_carrito(_cart(), session.get("coupon_code", ""))


def _future_date(days=30):
    return (date.today() + timedelta(days=days)).isoformat()


@app.template_filter("money")
def money(value):
    try:
        return f"S/ {float(value):,.2f}"
    except (TypeError, ValueError):
        return "S/ 0.00"


@app.template_filter("date_es")
def date_es(value):
    if not value:
        return "Por definir"
    try:
        parsed = datetime.fromisoformat(str(value)).date()
        months = [
            "enero", "febrero", "marzo", "abril", "mayo", "junio",
            "julio", "agosto", "septiembre", "octubre", "noviembre", "diciembre",
        ]
        return f"{parsed.day} de {months[parsed.month - 1]} de {parsed.year}"
    except ValueError:
        return str(value)


@app.context_processor
def inject_global_context():
    return {
        "cart_count": len(_cart()),
        "favorites_count": len(_favorites()),
        "current_year": datetime.now().year,
        "activity_labels": ACTIVITY_LABELS,
        "trip_type_labels": TRIP_TYPE_LABELS,
        "engine_status": estado_motor_logico(),
        "current_user": session.get("user"),
    }


# ---------------------------------------------------------------------------
# Autenticación demo
# ---------------------------------------------------------------------------

@app.route("/login", methods=["GET", "POST"])
def login():
    if session.get("user"):
        return redirect(url_for("index"))

    error = None
    email = ""
    if request.method == "POST":
        email = request.form.get("email", "").strip().lower()
        password = request.form.get("password", "").strip()
        user = DEMO_USERS.get(email)
        if user and user["password"] == password:
            session["user"] = {"email": email, "name": user["name"]}
            session.modified = True
            flash(f"Bienvenido, {user['name']}.", "success")
            return redirect(url_for("index"))
        error = "Correo o contraseña incorrectos."

    return render_template("Login.html", error=error, email=email)


@app.route("/logout")
def logout():
    session.pop("user", None)
    session.pop("recent_bookings", None)
    session.pop("last_booking", None)
    session.modified = True
    flash("Sesión cerrada correctamente.", "info")
    return redirect(url_for("index"))


# ---------------------------------------------------------------------------
# Páginas públicas
# ---------------------------------------------------------------------------

@app.route("/")
def index():
    featured_destinations = [d for d in DESTINATIONS if d.get("featured")][:6]
    featured_packages = [p for p in PACKAGES if p.get("featured")][:4]
    return render_template(
        "Index.html",
        featured_destinations=featured_destinations,
        featured_packages=featured_packages,
        metrics=metricas_catalogo(),
        destination_map={d["slug"]: d for d in DESTINATIONS},
        default_date=_future_date(),
    )


@app.route("/explorar")
def explorar():
    filters = {
        "query": request.args.get("q", ""),
        "region": request.args.get("region", ""),
        "tipo": request.args.get("tipo", ""),
        "presupuesto": request.args.get("presupuesto", ""),
        "orden": request.args.get("orden", "recomendados"),
    }
    destinos = filtrar_destinos(DESTINATIONS, **filters)
    regions = sorted({d["region"] for d in DESTINATIONS})
    return render_template("Explorar.html", destinations=destinos, regions=regions, filters=filters)


@app.route("/destino/<slug>")
def destino_detalle(slug):
    destino = obtener_destino_por_slug(slug)
    if not destino:
        abort(404)
    packages = paquetes_por_destino(slug)
    days = request.args.get("dias", destino["ideal_duration_min"], type=int)
    itinerary = generar_itinerario(destino, days)
    return render_template(
        "Destino.html",
        destination=destino,
        packages=packages,
        itinerary=itinerary,
        selected_days=days,
        is_favorite=slug in _favorites(),
        default_date=_future_date(),
    )


@app.route("/formulario", methods=["GET", "POST"])
def formulario():
    if request.method == "POST":
        processed = controller.procesar_preferencias(request.form)
        if not processed["success"]:
            flash(processed["error"], "error")
            return render_template("Formulario.html", submitted=processed.get("preferencias", {})), 400

        preferences = processed["preferencias"]
        result = controller.generar_recomendacion(preferences)
        if not result["success"]:
            flash(result["error"], "error")
            return render_template("Formulario.html", submitted=preferences), 400

        session["preferences"] = preferences
        session["recommended_slug"] = result["recomendacion"]["slug"]
        history = session.setdefault("recommendation_history", [])
        history.append(
            {
                "destino": result["recomendacion"]["name"],
                "slug": result["recomendacion"]["slug"],
                "puntuacion": result["recomendacion"]["puntuacion_final"],
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
        )
        session["recommendation_history"] = history[-10:]
        session.modified = True
        return redirect(url_for("recomendacion"))

    return render_template("Formulario.html", submitted=session.get("preferences", {}))


@app.route("/recomendacion", methods=["GET", "POST"])
def recomendacion():
    if request.method == "POST":
        return formulario()
    preferences = session.get("preferences")
    if not preferences:
        flash("Primero completa el planificador inteligente.", "info")
        return redirect(url_for("formulario"))
    result = controller.generar_recomendacion(preferences)
    if not result["success"]:
        flash(result["error"], "error")
        return redirect(url_for("formulario"))
    return render_template(
        "Recomendacion.html",
        recommendation=result["recomendacion"],
        alternatives=result["alternativas"],
        ranking=result.get("ranking", []),
        preferences=preferences,
        packages=paquetes_por_destino(result["recomendacion"]["slug"]),
        default_date=_future_date(),
    )


@app.route("/paquetes")
def paquetes():
    category = request.args.get("categoria", "")
    selected = [p for p in PACKAGES if not category or p["category"].lower() == category.lower()]
    destination_map = {d["slug"]: d for d in DESTINATIONS}
    categories = sorted({p["category"] for p in PACKAGES})
    return render_template(
        "Paquetes.html",
        packages=selected,
        destination_map=destination_map,
        categories=categories,
        selected_category=category,
        default_date=_future_date(),
    )


@app.route("/about")
def about():
    return render_template("About.html", metrics=metricas_catalogo())


# ---------------------------------------------------------------------------
# Favoritos y comparación
# ---------------------------------------------------------------------------

@app.route("/favoritos")
def favoritos():
    slugs = set(_favorites())
    destinations = [d for d in DESTINATIONS if d["slug"] in slugs]
    return render_template("Favoritos.html", destinations=destinations)


@app.route("/favoritos/<slug>/toggle", methods=["POST"])
def toggle_favorite(slug):
    if not obtener_destino_por_slug(slug):
        abort(404)
    favorites = _favorites()
    if slug in favorites:
        favorites.remove(slug)
        active = False
    else:
        favorites.append(slug)
        active = True
    session["favorites"] = favorites
    session.modified = True

    if request.headers.get("X-Requested-With") == "XMLHttpRequest" or request.is_json:
        return jsonify({"success": True, "favorite": active, "count": len(favorites)})
    return redirect(request.referrer or url_for("favoritos"))


@app.route("/comparar")
def comparar():
    raw = request.args.getlist("destinos")
    if len(raw) == 1 and "," in raw[0]:
        raw = [item for item in raw[0].split(",") if item]
    selected = []
    for slug in raw[:3]:
        destination = obtener_destino_por_slug(slug)
        if destination and destination not in selected:
            selected.append(destination)
    return render_template("Comparar.html", destinations=selected, all_destinations=DESTINATIONS)


# ---------------------------------------------------------------------------
# Carrito, checkout y reservas
# ---------------------------------------------------------------------------

@app.route("/carrito/agregar/<package_id>", methods=["POST"])
def agregar_carrito(package_id):
    package = obtener_paquete_por_id(package_id)
    if not package:
        abort(404)
    travelers = request.form.get("travelers", 1, type=int) or 1
    travelers = max(1, min(travelers, 12))
    travel_date = request.form.get("travel_date") or _future_date()
    extras = request.form.getlist("extras")
    item = {
        "item_id": uuid.uuid4().hex[:10],
        "package_id": package_id,
        "travelers": travelers,
        "travel_date": travel_date,
        "extras": extras,
    }
    cart = _cart()
    cart.append(item)
    session["cart"] = cart
    session.modified = True
    flash(f"{package['name']} fue agregado al carrito.", "success")
    next_url = request.form.get("next")
    return redirect(next_url if next_url and next_url.startswith("/") else url_for("carrito"))


@app.route("/carrito")
def carrito():
    return render_template("Carrito.html", summary=_cart_summary(), extras_catalog=EXTRAS, min_date=date.today().isoformat())


@app.route("/carrito/actualizar/<item_id>", methods=["POST"])
def actualizar_carrito(item_id):
    cart = _cart()
    item = next((entry for entry in cart if entry.get("item_id") == item_id), None)
    if not item:
        flash("El paquete ya no está en tu carrito.", "error")
        return redirect(url_for("carrito"))
    item["travelers"] = max(1, min(request.form.get("travelers", 1, type=int) or 1, 12))
    item["travel_date"] = request.form.get("travel_date") or item.get("travel_date")
    item["extras"] = request.form.getlist("extras")
    session["cart"] = cart
    session.modified = True
    flash("Carrito actualizado.", "success")
    return redirect(url_for("carrito"))


@app.route("/carrito/eliminar/<item_id>", methods=["POST"])
def eliminar_carrito(item_id):
    session["cart"] = [item for item in _cart() if item.get("item_id") != item_id]
    session.modified = True
    flash("Paquete eliminado del carrito.", "info")
    return redirect(url_for("carrito"))


@app.route("/carrito/cupon", methods=["POST"])
def aplicar_cupon():
    code = request.form.get("coupon", "").strip().upper()
    session["coupon_code"] = code
    summary = _cart_summary()
    if summary["coupon_error"]:
        flash(summary["coupon_error"], "error")
    elif summary["coupon"]:
        flash(f"Cupón aplicado: {summary['coupon']['label']}.", "success")
    else:
        flash("Cupón retirado.", "info")
    return redirect(url_for("carrito"))


@app.route("/checkout", methods=["GET", "POST"])
def checkout():
    summary = _cart_summary()
    if not summary["items"]:
        flash("Tu carrito está vacío.", "info")
        return redirect(url_for("paquetes"))

    if request.method == "POST":
        customer = {
            "first_name": request.form.get("first_name", "").strip(),
            "last_name": request.form.get("last_name", "").strip(),
            "email": request.form.get("email", "").strip().lower(),
            "phone": request.form.get("phone", "").strip(),
            "document": request.form.get("document", "").strip(),
            "notes": request.form.get("notes", "").strip()[:500],
        }
        payment_method = request.form.get("payment_method", "card")
        allowed_methods = {method["id"] for method in PAYMENT_METHODS}
        errors = []
        if not customer["first_name"] or not customer["last_name"]:
            errors.append("Ingresa el nombre completo del viajero principal.")
        if not re.match(r"^[^@\s]+@[^@\s]+\.[^@\s]+$", customer["email"]):
            errors.append("Ingresa un correo electrónico válido.")
        if len(re.sub(r"\D", "", customer["phone"])) < 7:
            errors.append("Ingresa un teléfono válido.")
        if payment_method not in allowed_methods:
            errors.append("Selecciona un método de pago válido.")

        payment = {"method": payment_method, "reference": "", "last4": ""}
        status = "Confirmada"
        if payment_method == "card":
            card_number = re.sub(r"\D", "", request.form.get("card_number", ""))
            cvv = re.sub(r"\D", "", request.form.get("cvv", ""))
            expiry = request.form.get("expiry", "").strip()
            if len(card_number) not in range(13, 20):
                errors.append("El número de tarjeta de demostración no es válido.")
            if len(cvv) not in {3, 4}:
                errors.append("El CVV debe tener 3 o 4 dígitos.")
            if not re.match(r"^(0[1-9]|1[0-2])/\d{2}$", expiry):
                errors.append("Usa el formato MM/AA para la fecha de vencimiento.")
            payment["last4"] = card_number[-4:] if len(card_number) >= 4 else ""
            payment["reference"] = f"CARD-{payment['last4']}"
        elif payment_method in {"yape", "plin"}:
            operation = re.sub(r"[^A-Za-z0-9-]", "", request.form.get("operation_code", ""))
            if len(operation) < 6:
                errors.append("Ingresa un código de operación válido.")
            payment["reference"] = operation
        elif payment_method == "transfer":
            payment["reference"] = request.form.get("operation_code_transfer", "").strip()[:30] or "PENDIENTE"
            status = "Pendiente de validación"
        else:
            payment["reference"] = "PAGO-EN-AGENCIA"
            status = "Pendiente de pago"

        if not request.form.get("terms"):
            errors.append("Debes aceptar los términos de la reserva.")

        if errors:
            for error in errors:
                flash(error, "error")
            return render_template(
                "Checkout.html",
                summary=summary,
                payment_methods=PAYMENT_METHODS,
                form_data=request.form,
            ), 400

        booking = booking_repository.create(
            {
                "customer": customer,
                "payment": payment,
                "status": status,
                "summary": summary,
            }
        )
        recent = session.setdefault("recent_bookings", [])
        recent.append(booking["reference"])
        session["recent_bookings"] = recent[-10:]
        session["last_booking"] = booking["reference"]
        session["cart"] = []
        session.pop("coupon_code", None)
        session.modified = True
        return redirect(url_for("confirmacion", reference=booking["reference"]))

    return render_template(
        "Checkout.html",
        summary=summary,
        payment_methods=PAYMENT_METHODS,
        form_data={"email": session["user"]["email"]} if session.get("user") else {},
    )


@app.route("/confirmacion/<reference>")
def confirmacion(reference):
    booking = booking_repository.get(reference)
    if not booking:
        abort(404)
    return render_template("Confirmacion.html", booking=booking)


@app.route("/mis-reservas")
def mis_reservas():
    user = session.get("user")
    if not user:
        flash("Inicia sesión para ver tus reservas.", "info")
        return redirect(url_for("login"))

    email = request.args.get("email", "").strip()
    if email:
        bookings = booking_repository.find_by_email(email)
    else:
        by_email = booking_repository.find_by_email(user["email"])
        recent = booking_repository.recent(session.get("recent_bookings", []))
        seen = {b["reference"] for b in by_email}
        bookings = by_email + [b for b in recent if b["reference"] not in seen]

    return render_template("Reservas.html", bookings=bookings, searched_email=email)

@app.route("/nueva-busqueda", methods=["POST"])
def nueva_busqueda_page():
    session.pop("preferences", None)
    session.pop("recommended_slug", None)
    flash("El planificador está listo para una nueva búsqueda.", "info")
    return redirect(url_for("formulario"))


# ---------------------------------------------------------------------------
# API JSON (incluye compatibilidad con el proyecto original)
# ---------------------------------------------------------------------------

@app.route("/api/destinos")
def api_destinos():
    return jsonify({"success": True, "destinations": DESTINATIONS, "count": len(DESTINATIONS)})


@app.route("/api/destinos/<slug>/itinerario")
def api_itinerario(slug):
    destination = obtener_destino_por_slug(slug)
    if not destination:
        return jsonify({"success": False, "error": "Destino no encontrado"}), 404
    days = request.args.get("dias", destination["ideal_duration_min"], type=int)
    return jsonify({"success": True, "destination": destination["name"], "itinerary": generar_itinerario(destination, days)})


@app.route("/api/cotizar", methods=["POST"])
def api_cotizar():
    data = request.get_json(silent=True) or {}
    items = data.get("items", [])
    return jsonify({"success": True, "summary": calcular_resumen_carrito(items, data.get("coupon", ""))})


@app.route("/api/procesar-preferencias", methods=["POST"])
def procesar_preferencias():
    data = request.get_json(silent=True) or request.form
    result = controller.procesar_preferencias(data)
    return jsonify(result), 200 if result["success"] else 400


@app.route("/api/generar-recomendacion", methods=["POST"])
def generar_recomendacion_api():
    data = request.get_json(silent=True) or {}
    preferences = data.get("preferencias") or session.get("preferences")
    result = controller.generar_recomendacion(preferences)
    if result["success"]:
        session["preferences"] = preferences
        session["recommended_slug"] = result["recomendacion"]["slug"]
    return jsonify(result), 200 if result["success"] else 400


@app.route("/api/detalles-recomendacion")
def detalles_recomendacion():
    preferences = session.get("preferences")
    if not preferences:
        return jsonify({"success": False, "error": "No hay recomendación disponible"}), 400
    result = controller.generar_recomendacion(preferences)
    if not result["success"]:
        return jsonify(result), 400
    return jsonify({"success": True, "destino": result["recomendacion"], "alternativas": result["alternativas"]})


@app.route("/api/nueva-busqueda", methods=["POST"])
def nueva_busqueda_api():
    session.pop("preferences", None)
    session.pop("recommended_slug", None)
    return jsonify(controller.resetear_sistema())


@app.route("/api/estadisticas")
def estadisticas():
    stats = controller.obtener_estadisticas(
        session.get("recommendation_history", []),
        bookings=booking_repository.count(),
    )
    return jsonify({"success": True, "estadisticas": stats, "catalogo": metricas_catalogo()})


@app.route("/api/favoritos/<slug>", methods=["POST"])
def api_toggle_favorite(slug):
    return toggle_favorite(slug)


# ---------------------------------------------------------------------------
# Errores
# ---------------------------------------------------------------------------

@app.errorhandler(404)
def not_found(_error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "error": "Recurso no encontrado"}), 404
    return render_template("404.html"), 404


@app.errorhandler(500)
def server_error(_error):
    if request.path.startswith("/api/"):
        return jsonify({"success": False, "error": "Error interno del servidor"}), 500
    return render_template("500.html"), 500


if __name__ == "__main__":
    print("\n✈️  Rumbo Pro iniciado")
    print("🌐 Abre http://localhost:5000")
    print("🧠 Motor lógico:", estado_motor_logico()["engine"], "\n")
    app.run(debug=True, port=5000)