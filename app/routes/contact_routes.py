import os
import re
import pymysql
from flask import Blueprint, request, jsonify, render_template, redirect, url_for, flash
from dotenv import load_dotenv

load_dotenv()

contact_bp = Blueprint("contact", __name__, url_prefix="/contact")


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


def validate_contact_data(full_name, email, phone, subject, message):
    if not full_name or full_name != full_name.lstrip():
        return "El nombre completo no debe empezar con espacios en blanco."
    clean_name = " ".join(full_name.split())
    if not re.fullmatch(r"[A-Za-zÁÉÍÓÚáéíóúÑñÜü\s]{5,80}", clean_name):
        return "Ingresa un nombre completo válido (solo letras, sin números ni símbolos)."
    words = clean_name.split(" ")
    if len(words) < 2 or any(len(w) < 2 for w in words):
        return "Debes ingresar tu nombre y apellido completos (ej. Sofía Ramírez)."
    if re.search(r"(.)\1{3,}", clean_name.lower()):
        return "El nombre ingresado no parece válido."

    if not re.fullmatch(r"[a-zA-Z0-9._%+-]{3,64}@gmail\.com", email, re.IGNORECASE):
        return "Solo se aceptan correos electrónicos válidos terminados en @gmail.com."

    if not re.fullmatch(r"9\d{8}", phone):
        return "El teléfono debe ser un celular peruano válido de 9 dígitos que empiece con 9."

    if not subject or subject.startswith(" "):
        return "El motivo no puede empezar con espacios en blanco."
    if len(subject.strip()) < 8:
        return "El motivo debe tener al menos 8 caracteres."

    if not message or message.startswith(" "):
        return "El mensaje detallado no puede empezar con espacios en blanco."
    if len(message.strip()) < 15:
        return "El mensaje detallado debe tener al menos 15 caracteres."

    return None


@contact_bp.route("/", methods=["GET", "POST"])
@contact_bp.route("/form", methods=["GET", "POST"])
def form():
    if request.method == "GET":
        return render_template("contact/form.html", form_data={})

    data = request.get_json(silent=True) or request.form

    full_name = data.get("full_name") or data.get("name") or ""
    email = (data.get("email") or "").strip().lower()
    phone = (data.get("phone") or "").strip()
    subject = data.get("subject") or ""
    message = data.get("message") or ""

    error_msg = validate_contact_data(full_name, email, phone, subject, message)

    if error_msg:
        if request.is_json:
            return jsonify({"ok": False, "message": error_msg}), 400
        flash(error_msg, "error")
        return render_template(
            "contact/form.html",
            form_data={
                "full_name": full_name,
                "email": email,
                "phone": phone,
                "subject": subject,
                "message": message,
            },
        )

    conn = get_db_connection()
    try:
        with conn.cursor() as cursor:
            sql = """
                INSERT INTO contact_messages
                (full_name, email, phone, subject, message, status)
                VALUES (%s, %s, %s, %s, %s, 'NUEVO')
            """
            cursor.execute(
                sql,
                (
                    " ".join(full_name.split()),
                    email,
                    phone,
                    subject.strip(),
                    message.strip(),
                ),
            )
        conn.commit()
    finally:
        conn.close()

    if request.is_json:
        return jsonify({"ok": True, "message": "Mensaje registrado en Amazon RDS."}), 201

    flash("¡Tu mensaje o solicitud de reserva fue enviado correctamente!", "success")
    return redirect(url_for("contact.form"))


@contact_bp.route("/index", methods=["GET", "POST"])
def index():
    return form()