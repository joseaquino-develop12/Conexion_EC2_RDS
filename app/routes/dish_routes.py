import os
import re
import unicodedata
import uuid
from datetime import datetime, date, time
import pymysql
from PIL import Image, ImageOps
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash, abort
from dotenv import load_dotenv
from app.services.menu_service import get_all_dishes, get_dish_by_slug, get_days_catalog

load_dotenv()

dish_bp = Blueprint("dishes", __name__, url_prefix="/dishes")

DAY_NAMES_ES = {
    1: "Lunes",
    2: "Martes",
    3: "Miércoles",
    4: "Jueves",
    5: "Viernes",
    6: "Sábado",
    7: "Domingo",
}

CATEGORY_EN_MAP = {
    "Platos de Fondo": "Main Courses",
    "Entradas Frías": "Cold Starters",
    "Especialidades Criollas": "Creole Specialties",
    "Parrillas y Brasas": "Grilled & Fire Specialties",
    "Postres de Autor": "Signature Desserts",
}


def get_db_connection():
    return pymysql.connect(
        host=os.getenv("DB_HOST"),
        port=int(os.getenv("DB_PORT", 3306)),
        user=os.getenv("DB_USER"),
        password=os.getenv("DB_PASSWORD"),
        database=os.getenv("DB_NAME", "brasa_tierra_db"),
        charset="utf8mb4",
        cursorclass=pymysql.cursors.DictCursor,
    )


def slugify_dish(text):
    normalized = unicodedata.normalize("NFKD", text).encode("ascii", "ignore").decode("ascii")
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "-", normalized.lower()).strip("-")
    return f"{cleaned}-{uuid.uuid4().hex[:4]}"


def optimize_and_save_image(file_storage):
    """Redimensiona a máx. 1000px de ancho, corrige orientación EXIF y guarda en WebP ligero."""
    upload_dir = os.path.join("app", "static", "uploads", "dishes")
    os.makedirs(upload_dir, exist_ok=True)

    img = Image.open(file_storage.stream)
    img = ImageOps.exif_transpose(img)
    if img.mode in ("RGBA", "P"):
        img = img.convert("RGB")

    max_width = 1000
    if img.width > max_width:
        ratio = max_width / float(img.width)
        new_height = int(float(img.height) * ratio)
        img = img.resize((max_width, new_height), Image.Resampling.LANCZOS)

    filename = f"{uuid.uuid4().hex}.webp"
    filepath = os.path.join(upload_dir, filename)
    img.save(filepath, format="WEBP", quality=78, optimize=True)

    return f"/static/uploads/dishes/{filename}"


def validate_order_data(customer_name, customer_phone, customer_email, dish_slug, portions_raw, delivery_raw, notes_raw):
    # 1. Validar Nombre Completo (sin espacios al inicio, solo letras/tildes/ñ, mínimo 2 palabras)
    if not customer_name or customer_name != customer_name.lstrip():
        return "El nombre no debe empezar con espacios en blanco."
    clean_name = " ".join(customer_name.split())
    if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s]{5,80}", clean_name):
        return "Ingresa un nombre completo válido (solo letras, sin números ni símbolos)."
    words = clean_name.split(" ")
    if len(words) < 2 or any(len(w) < 2 for w in words):
        return "Debes ingresar tu nombre y apellido completos (ej. Sofía Ramírez)."
    if re.search(r"(.)\1{3,}", clean_name.lower()):
        return "El nombre ingresado no parece válido."

    # 2. Validar Teléfono Peruano (exactamente 9 dígitos iniciando en 9)
    if not re.fullmatch(r"9\d{8}", customer_phone):
        return "El teléfono debe ser un celular peruano válido de 9 dígitos que empiece con 9."

    # 3. Validar Correo estrictamente @gmail.com
    if not re.fullmatch(r"[a-zA-Z0-9._%+-]{3,64}@gmail\.com", customer_email, re.IGNORECASE):
        return "Solo se aceptan correos electrónicos válidos terminados en @gmail.com."

    # 4. Validar Plato existente
    dish = get_dish_by_slug(dish_slug)
    if not dish:
        return "Selecciona un plato válido de la carta."

    # 5. Validar Cantidad de Porciones (1 a 20)
    try:
        quantity = int(portions_raw)
    except (ValueError, TypeError):
        return "La cantidad de porciones debe ser un número entero."
    if quantity < 1 or quantity > 20:
        return "La cantidad de porciones debe estar entre 1 y 20."

    # 6. Validar Fecha y Hora (solo días actuales o futuros, dentro de horario 12:00 - 22:00)
    if not delivery_raw:
        return "Debes seleccionar la fecha y hora de entrega."
    try:
        if "T" in delivery_raw:
            dt = datetime.strptime(delivery_raw, "%Y-%m-%dT%H:%M")
            delivery_date = dt.date()
            delivery_time = dt.time()
        else:
            delivery_date = datetime.strptime(delivery_raw, "%Y-%m-%d").date()
            delivery_time = time(13, 0)
    except ValueError:
        return "El formato de fecha y hora de entrega no es válido."

    now = datetime.now()
    if delivery_date < now.date():
        return "No se permiten pedidos en fechas pasadas. Elige hoy o un día posterior."
    if "T" in delivery_raw and dt < now:
        return "La hora elegida ya pasó. Selecciona una hora futura."

    if delivery_time < time(12, 0) or delivery_time > time(22, 0):
        return "El horario de atención para pedidos es de 12:00 p. m. a 10:00 p. m."

    # 7. Validar disponibilidad del plato según el Calendario Semanal
    weekday_num = delivery_date.isoweekday()  # 1 = Lunes ... 7 = Domingo
    available_days = dish.get("available_days", [])
    if weekday_num not in available_days:
        allowed_names = ", ".join(DAY_NAMES_ES[d] for d in available_days)
        return (
            f"El plato '{dish['name_es']}' no está disponible los días {DAY_NAMES_ES[weekday_num]}. "
            f"Días disponibles según calendario: {allowed_names}."
        )

    # 8. Validar Indicaciones (sin espacios al inicio y mínimo 10 caracteres reales)
    if not notes_raw or notes_raw.startswith(" "):
        return "Las indicaciones no pueden empezar con espacios en blanco."
    if len(notes_raw.strip()) < 10:
        return "Las indicaciones deben tener al menos 10 caracteres (término, guarnición o dirección)."

    return None


@dish_bp.route("/", methods=["GET"])
def index():
    return render_template("dishes/index.html", dishes=get_all_dishes())


@dish_bp.route("/calendar", methods=["GET"])
def calendar():
    return render_template(
        "dishes/calendar.html",
        dishes=get_all_dishes(),
        days=get_days_catalog(),
    )


@dish_bp.route("/new", methods=["GET", "POST"])
def create_dish():
    if request.method == "GET":
        return render_template("dishes/create.html", days=get_days_catalog())

    name_es = (request.form.get("name_es") or "").strip()
    name_en = (request.form.get("name_en") or "").strip()
    category_es = (request.form.get("category_es") or "Platos de Fondo").strip()
    category_en = CATEGORY_EN_MAP.get(category_es, "Specialties")
    price_raw = (request.form.get("price") or "").strip()
    prep_time = (request.form.get("prep_time") or "").strip()
    servings = (request.form.get("servings") or "").strip()
    pairing = (request.form.get("pairing") or "").strip()
    spice_level = (request.form.get("spice_level") or "").strip()
    summary_es = (request.form.get("summary_es") or "").strip()
    description_es = (request.form.get("description_es") or "").strip()
    available_days = request.form.getlist("available_days")
    special_days = request.form.getlist("special_days")
    image_file = request.files.get("image_file")

    if not name_es or not name_en or not price_raw or not summary_es or not description_es:
        flash("Completa todos los campos obligatorios del plato.", "error")
        return redirect(url_for("dishes.create_dish"))

    if not available_days:
        flash("Selecciona al menos un día disponible en el calendario.", "error")
        return redirect(url_for("dishes.create_dish"))

    if not image_file or not image_file.filename:
        flash("Debes subir una fotografía del plato.", "error")
        return redirect(url_for("dishes.create_dish"))

    try:
        price_formatted = f"S/ {float(price_raw):.2f}"
    except ValueError:
        flash("El precio ingresado no es válido.", "error")
        return redirect(url_for("dishes.create_dish"))

    try:
        image_url = optimize_and_save_image(image_file)
    except Exception:
        flash("El archivo subido no es una imagen válida (JPG, PNG o WebP).", "error")
        return redirect(url_for("dishes.create_dish"))

    slug = slugify_dish(name_es)
    avail_str = ",".join(available_days)
    special_str = ",".join(special_days)

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO dishes
                (slug, name_es, name_en, category_es, category_en, price, prep_time, servings,
                 pairing, spice_level, summary_es, summary_en, description_es, description_en,
                 available_days, special_days, image)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql,
                (
                    slug,
                    name_es,
                    name_en,
                    category_es,
                    category_en,
                    price_formatted,
                    prep_time,
                    servings,
                    pairing,
                    spice_level,
                    summary_es,
                    summary_es,
                    description_es,
                    description_es,
                    avail_str,
                    special_str,
                    image_url,
                ),
            )
        conn.commit()
    finally:
        conn.close()

    flash(f"¡Plato '{name_es}' publicado con imagen optimizada en la Carta y el Calendario!", "success")
    return redirect(url_for("dishes.index"))


@dish_bp.route("/api/create", methods=["POST"])
def api_create_dish():
    expected_key = os.getenv("API_SECRET_KEY", "BrasaTierra2026SecretKey!")
    provided_key = request.headers.get("X-API-KEY", "")
    if provided_key != expected_key:
        return jsonify({"ok": False, "message": "No autorizado (API Key inválida)."}), 401

    name_es = (request.form.get("name_es") or "").strip()
    name_en = (request.form.get("name_en") or "").strip()
    category_es = (request.form.get("category_es") or "Platos de Fondo").strip()
    category_en = CATEGORY_EN_MAP.get(category_es, "Specialties")
    price = (request.form.get("price") or "").strip()
    prep_time = (request.form.get("prep_time") or "").strip()
    servings = (request.form.get("servings") or "").strip()
    pairing = (request.form.get("pairing") or "").strip()
    spice_level = (request.form.get("spice_level") or "").strip()
    summary_es = (request.form.get("summary_es") or "").strip()
    description_es = (request.form.get("description_es") or "").strip()
    available_days = (request.form.get("available_days") or "").strip()
    special_days = (request.form.get("special_days") or "6,7").strip()
    image_file = request.files.get("image_file")

    if not name_es or not name_en or not price or not available_days or not image_file:
        return jsonify({"ok": False, "message": "Faltan datos obligatorios o imagen."}), 400

    try:
        image_url = optimize_and_save_image(image_file)
    except Exception as e:
        return jsonify({"ok": False, "message": f"Error procesando imagen: {str(e)}"}), 400

    slug = slugify_dish(name_es)

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO dishes
                (slug, name_es, name_en, category_es, category_en, price, prep_time, servings,
                 pairing, spice_level, summary_es, summary_en, description_es, description_en,
                 available_days, special_days, image)
                VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
            """
            cursor.execute(
                sql,
                (
                    slug,
                    name_es,
                    name_en,
                    category_es,
                    category_en,
                    price,
                    prep_time,
                    servings,
                    pairing,
                    spice_level,
                    summary_es,
                    summary_es,
                    description_es,
                    description_es,
                    available_days,
                    special_days,
                    image_url,
                ),
            )
        conn.commit()
    finally:
        conn.close()

    return jsonify({"ok": True, "message": "Plato publicado en EC2 y Amazon RDS.", "image": image_url}), 201


@dish_bp.route("/api/update/<int:dish_id>", methods=["POST"])
def api_update_dish(dish_id):
    expected_key = os.getenv("API_SECRET_KEY", "BrasaTierra2026SecretKey!")
    provided_key = request.headers.get("X-API-KEY", "")
    if provided_key != expected_key:
        return jsonify({"ok": False, "message": "No autorizado (API Key inválida)."}), 401

    name_es = (request.form.get("name_es") or "").strip()
    name_en = (request.form.get("name_en") or "").strip()
    category_es = (request.form.get("category_es") or "Platos de Fondo").strip()
    category_en = CATEGORY_EN_MAP.get(category_es, "Specialties")
    price = (request.form.get("price") or "").strip()
    prep_time = (request.form.get("prep_time") or "").strip()
    servings = (request.form.get("servings") or "").strip()
    pairing = (request.form.get("pairing") or "").strip()
    spice_level = (request.form.get("spice_level") or "").strip()
    summary_es = (request.form.get("summary_es") or "").strip()
    description_es = (request.form.get("description_es") or "").strip()
    available_days = (request.form.get("available_days") or "").strip()
    image_file = request.files.get("image_file")

    if not name_es or not name_en or not price or not available_days:
        return jsonify({"ok": False, "message": "Faltan datos obligatorios para actualizar."}), 400

    new_image_url = None
    if image_file and image_file.filename:
        try:
            new_image_url = optimize_and_save_image(image_file)
        except Exception as e:
            return jsonify({"ok": False, "message": f"Error procesando imagen: {str(e)}"}), 400

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            if new_image_url:
                sql = """
                    UPDATE dishes SET
                        name_es=%s, name_en=%s, category_es=%s, category_en=%s,
                        price=%s, prep_time=%s, servings=%s, pairing=%s, spice_level=%s,
                        summary_es=%s, summary_en=%s, description_es=%s, description_en=%s,
                        available_days=%s, image=%s
                    WHERE id=%s
                """
                params = (
                    name_es, name_en, category_es, category_en,
                    price, prep_time, servings, pairing, spice_level,
                    summary_es, summary_es, description_es, description_es,
                    available_days, new_image_url, dish_id,
                )
            else:
                sql = """
                    UPDATE dishes SET
                        name_es=%s, name_en=%s, category_es=%s, category_en=%s,
                        price=%s, prep_time=%s, servings=%s, pairing=%s, spice_level=%s,
                        summary_es=%s, summary_en=%s, description_es=%s, description_en=%s,
                        available_days=%s
                    WHERE id=%s
                """
                params = (
                    name_es, name_en, category_es, category_en,
                    price, prep_time, servings, pairing, spice_level,
                    summary_es, summary_es, description_es, description_es,
                    available_days, dish_id,
                )
            cursor.execute(sql, params)
        conn.commit()
    finally:
        conn.close()

    return jsonify({"ok": True, "message": "Plato actualizado correctamente."}), 200


@dish_bp.route("/order", methods=["GET", "POST"])
@dish_bp.route("/request", methods=["GET", "POST"])
def order_request():
    if request.method == "GET":
        selected_slug = request.args.get("dish", "")
        return render_template(
            "dishes/request.html",
            dishes=get_all_dishes(),
            selected_slug=selected_slug,
            form_data={},
            today_str=date.today().isoformat(),
        )

    data = request.get_json(silent=True) or request.form

    customer_name = data.get("customer_name") or ""
    customer_phone = (data.get("phone") or data.get("customer_phone") or "").strip()
    customer_email = (data.get("email") or data.get("customer_email") or "").strip().lower()
    dish_slug = (data.get("dish_slug") or data.get("dish") or "").strip()
    portions_raw = data.get("portions") or data.get("quantity") or ""
    delivery_raw = (data.get("delivery_date") or "").strip()
    notes_raw = data.get("notes") or ""

    error_msg = validate_order_data(
        customer_name,
        customer_phone,
        customer_email,
        dish_slug,
        portions_raw,
        delivery_raw,
        notes_raw,
    )

    if error_msg:
        if request.is_json:
            return jsonify({"ok": False, "message": error_msg}), 400
        flash(error_msg, "error")
        return render_template(
            "dishes/request.html",
            dishes=get_all_dishes(),
            selected_slug=dish_slug,
            form_data={
                "customer_name": customer_name,
                "phone": customer_phone,
                "email": customer_email,
                "portions": portions_raw,
                "delivery_date": delivery_raw,
                "notes": notes_raw,
            },
            today_str=date.today().isoformat(),
        )

    dish = get_dish_by_slug(dish_slug)
    dish_name = dish["name_es"]
    quantity = int(portions_raw)
    formatted_delivery = delivery_raw.replace("T", " ")
    delivery_mode = f"Delivery / Catering ({formatted_delivery})"

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO dish_requests
                (customer_name, customer_email, customer_phone, dish_name, quantity, delivery_mode, notes, status)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'PENDIENTE')
            """
            cursor.execute(
                sql,
                (
                    " ".join(customer_name.split()),
                    customer_email,
                    customer_phone,
                    dish_name,
                    quantity,
                    delivery_mode,
                    notes_raw.strip(),
                ),
            )
        conn.commit()
    finally:
        conn.close()

    if request.is_json:
        return jsonify({"ok": True, "message": "Pedido registrado en Amazon RDS."}), 201

    flash("¡Tu solicitud de plato fue registrada exitosamente!", "success")
    return redirect(url_for("dishes.order_request"))


@dish_bp.route("/<slug>", methods=["GET"])
def detail(slug):
    dish = get_dish_by_slug(slug)
    if dish is None:
        abort(404)
    return render_template(
        "dishes/detail.html",
        dish=dish,
        dishes=get_all_dishes(),
        days=get_days_catalog(),
    )