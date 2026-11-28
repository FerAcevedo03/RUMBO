# TravelSmart Pro ✈️

Sistema web de recomendación de **viajes personalizados** desarrollado en Python
con un enfoque **multiparadigma** (imperativo, funcional y lógico) sobre una
interfaz web construida con **Flask**.

El usuario ingresa sus preferencias (presupuesto, clima, duración, tipo de viaje,
actividades, etc.) y el sistema devuelve un destino recomendado con su nivel de
compatibilidad, las razones de la recomendación, un itinerario sugerido y
destinos alternativos.

---

## 🧩 Los tres paradigmas

El proyecto aplica de forma explícita y diferenciada los tres paradigmas exigidos:

| Paradigma | Dónde vive | Qué hace |
|-----------|------------|----------|
| **Imperativo / OO** | `controllers/controller.py` (clase `TravelRecommendationController`) | Controlador principal: coordina el flujo, normaliza los datos del formulario, valida e integra los otros módulos. |
| **Funcional** | `models/processor.py` | Scoring, ranking, filtros y cotización mediante funciones puras con `map`, `filter`, `reduce` y `lambda`. |
| **Lógico** | `models/logic_rules.py` | Reglas e inferencias declarativas con **kanren** (miniKanren): hechos + unificación (con un *fallback* declarativo equivalente si la librería no está instalada). |

La base de conocimiento (`models/data.py`) contiene **12 destinos** (el mínimo
pedido era 10), además de paquetes, extras y cupones.

---

## 📁 Estructura del proyecto

```
TravelSmart_Pro/
├── app.py                  # Aplicación Flask (rutas web + API)
├── controllers/
│   └── controller.py       # Paradigma IMPERATIVO/OO
├── models/
│   ├── data.py             # Base de conocimiento (12 destinos, paquetes, extras)
│   ├── processor.py        # Paradigma FUNCIONAL
│   ├── logic_rules.py      # Paradigma LÓGICO (kanren + fallback)
│   └── services.py         # Persistencia de reservas
├── templates/              # Vistas HTML (Jinja2)
├── static/                 # CSS y JavaScript
├── storage/                # Datos de reservas (JSON)
├── tests/                  # Pruebas unitarias y de integración
├── requirements.txt        # Dependencias base
├── requirements-logical.txt# Dependencias + motor lógico (kanren)
└── README.md
```

---

## ⚙️ Requisitos

- **Python 3.11 o superior**
- pip

---

## 🚀 Instalación y ejecución

### 1. Crear y activar un entorno virtual

**Windows (PowerShell):**
```powershell
python -m venv venv
venv\Scripts\activate
```

**Linux / macOS:**
```bash
python3 -m venv venv
source venv/bin/activate
```

### 2. Instalar dependencias

Instalación base (usa el *fallback* lógico, no requiere compilar nada):
```bash
pip install -r requirements.txt
```

Instalación completa con el motor lógico kanren:
```bash
pip install -r requirements-logical.txt
```

> El sistema funciona igual en ambos casos. Con kanren las reglas se resuelven
> en su motor lógico real; sin él, se usa una implementación declarativa
> equivalente para que la app siempre pueda arrancar.

### 3. Ejecutar la aplicación

```bash
python app.py
```

Luego abre en el navegador: **http://localhost:5000**

En Linux/macOS también puedes usar el script incluido:
```bash
bash iniciar.sh
```

---

## 🧪 Pruebas

El proyecto incluye **49 pruebas** (unitarias y de integración) que cubren los
tres paradigmas y las rutas web. Desde la raíz del proyecto:

```bash
python -m unittest discover -s tests -v
```

Cobertura de las pruebas:

- `tests/test_processor.py` — paradigma funcional (scoring, ranking, filtros, cotización, itinerario).
- `tests/test_logic_rules.py` — paradigma lógico (reglas individuales e inferencia compuesta).
- `tests/test_controller.py` — paradigma imperativo/OO (normalización, validación, recomendación end-to-end).
- `tests/test_app.py` — integración de la interfaz web (rutas HTML y API con Flask test client).

---

## 🧠 Cómo funciona la recomendación (flujo)

1. El usuario completa el formulario de preferencias en la web.
2. El **controlador** (imperativo) normaliza y valida los datos.
3. El **procesador** (funcional) calcula la puntuación de compatibilidad de cada
   destino y genera un ranking.
4. Las **reglas lógicas** verifican la compatibilidad del mejor destino y refuerzan
   la recomendación.
5. La interfaz muestra el destino recomendado, sus razones, el itinerario y las
   alternativas.

---

## 👥 Equipo

Proyecto del curso **Lenguajes de Programación** — Equipo 6:
*Sistema para recomendar viajes personalizados.*
