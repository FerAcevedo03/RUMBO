"""Servicios con estado controlado: persistencia local de reservas."""

import json
import os
import secrets
import threading
from datetime import datetime


class BookingRepository:
    """Repositorio JSON simple y seguro para una demostración académica.

    No guarda números completos de tarjeta, CVV ni claves. Solo conserva el
    método de pago y una referencia parcial o código de operación.
    """

    def __init__(self, path):
        self.path = path
        self._lock = threading.Lock()
        os.makedirs(os.path.dirname(path), exist_ok=True)
        if not os.path.exists(path):
            self._write([])

    def _read(self):
        try:
            with open(self.path, "r", encoding="utf-8") as archivo:
                data = json.load(archivo)
                return data if isinstance(data, list) else []
        except (OSError, json.JSONDecodeError):
            return []

    def _write(self, data):
        temporary = f"{self.path}.tmp"
        with open(temporary, "w", encoding="utf-8") as archivo:
            json.dump(data, archivo, ensure_ascii=False, indent=2)
        os.replace(temporary, self.path)

    @staticmethod
    def _reference():
        year = datetime.now().year
        return f"TS-{year}-{secrets.token_hex(3).upper()}"

    def create(self, booking):
        with self._lock:
            bookings = self._read()
            stored = {
                **booking,
                "reference": self._reference(),
                "created_at": datetime.now().isoformat(timespec="seconds"),
            }
            bookings.append(stored)
            self._write(bookings)
            return stored

    def get(self, reference):
        return next((item for item in self._read() if item.get("reference") == reference), None)

    def find_by_email(self, email):
        normalized = (email or "").strip().lower()
        return [
            item for item in reversed(self._read())
            if item.get("customer", {}).get("email", "").strip().lower() == normalized
        ]

    def recent(self, references):
        wanted = set(references or [])
        return [item for item in reversed(self._read()) if item.get("reference") in wanted]

    def count(self):
        return len(self._read())
