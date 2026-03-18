from flask import Flask, render_template, request, redirect, url_for, session, flash
import sqlite3
import hashlib
from functools import wraps
from datetime import datetime

app = Flask(__name__)
app.secret_key = "super_secret_key_2026"


# =========================
# UTILIDAD HASH
# =========================
def hash_password(password):
    return hashlib.sha256(password.encode()).hexdigest()


# =========================
# BASE DE DATOS
# =========================
def init_db():
    conn = sqlite3.connect("barberia.db")
    cursor = conn.cursor()

    # Usuarios
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usuarios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            username TEXT UNIQUE NOT NULL,
            password TEXT NOT NULL,
            rol TEXT NOT NULL
        )
    """)

    # Servicios
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS servicios (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            nombre TEXT NOT NULL,
            precio REAL NOT NULL
        )
    """)

    # Turnos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS turnos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            usuario_id INTEGER,
            fecha TEXT NOT NULL,
            hora TEXT NOT NULL,
            FOREIGN KEY(usuario_id) REFERENCES usuarios(id)
        )
    """)

    # Pagos
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS pagos (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            servicio_id INTEGER,
            metodo TEXT NOT NULL,
            monto REAL NOT NULL,
            fecha TEXT NOT NULL,
            FOREIGN KEY(servicio_id) REFERENCES servicios(id)
        )
    """)

    # Crear admin por defecto
    cursor.execute("SELECT * FROM usuarios WHERE username='admin'")
    if cursor.fetchone() is None:
        cursor.execute("""
            INSERT INTO usuarios (username, password, rol)
            VALUES (?, ?, ?)
        """, ("admin", hash_password("Admin#2026"), "admin"))

    conn.commit()
    conn.close()


init_db()


# =========================
# DECORADORES
# =========================
def login_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if "username" not in session:
            flash("Debes iniciar sesión.", "warning")
            return redirect(url_for("login"))
        return f(*args, **kwargs)
    return wrapper


def admin_required(f):
    @wraps(f)
    def wrapper(*args, **kwargs):
        if session.get("rol") != "admin":
            flash("Acceso solo para administradores.", "danger")
            return redirect(url_for("dashboard"))
        return f(*args, **kwargs)
    return wrapper


# =========================
# AUTENTICACIÓN
# =========================
@app.route("/register", methods=["GET", "POST"])
def register():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        if len(password) < 5:
            flash("La contraseña debe tener al menos 5 caracteres.", "danger")
            return redirect(url_for("register"))

        conn = sqlite3.connect("barberia.db")
        cursor = conn.cursor()

        try:
            cursor.execute("""
                INSERT INTO usuarios (username, password, rol)
                VALUES (?, ?, ?)
            """, (username, hash_password(password), "cliente"))
            conn.commit()
            flash("Cuenta creada correctamente.", "success")
            return redirect(url_for("login"))
        except:
            flash("El usuario ya existe.", "danger")
        finally:
            conn.close()

    return render_template("register.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = hash_password(request.form["password"])

        conn = sqlite3.connect("barberia.db")
        cursor = conn.cursor()

        cursor.execute("""
            SELECT rol FROM usuarios
            WHERE username=? AND password=?
        """, (username, password))

        user = cursor.fetchone()
        conn.close()

        if user:
            session["username"] = username
            session["rol"] = user[0]
            flash("Bienvenido ", "success")
            return redirect(url_for("dashboard"))
        else:
            flash("Credenciales incorrectas.", "danger")

    return render_template("login.html")


@app.route("/logout")
def logout():
    session.clear()
    flash("Sesión cerrada.", "info")
    return redirect(url_for("login"))


# =========================
# DASHBOARD
# =========================
@app.route("/")
@login_required
def dashboard():
    return render_template("dashboard.html")


# =========================
# SERVICIOS
# =========================
@app.route("/servicios", methods=["GET", "POST"])
@login_required
def servicios():

    conn = sqlite3.connect("barberia.db")
    cursor = conn.cursor()

    if request.method == "POST" and session.get("rol") == "admin":
        nombre = request.form["nombre"]
        precio = request.form["precio"]

        cursor.execute("INSERT INTO servicios (nombre, precio) VALUES (?, ?)",
                       (nombre, precio))
        conn.commit()
        flash("Servicio agregado.", "success")

    cursor.execute("SELECT * FROM servicios")
    servicios = cursor.fetchall()
    conn.close()

    return render_template("servicios.html", servicios=servicios, rol=session.get("rol"))


# =========================
# TURNOS
# =========================
@app.route("/turnos", methods=["GET", "POST"])
@login_required
def turnos():

    conn = sqlite3.connect("barberia.db")
    cursor = conn.cursor()

    # Obtener ID usuario
    cursor.execute("SELECT id FROM usuarios WHERE username=?", (session["username"],))
    usuario_id = cursor.fetchone()[0]

    if request.method == "POST":
        fecha = request.form["fecha"]
        hora = request.form["hora"]

        cursor.execute("""
            INSERT INTO turnos (usuario_id, fecha, hora)
            VALUES (?, ?, ?)
        """, (usuario_id, fecha, hora))
        conn.commit()
        flash("Turno reservado correctamente.", "success")

    cursor.execute("""
        SELECT t.id, u.username, t.fecha, t.hora
        FROM turnos t
        JOIN usuarios u ON t.usuario_id = u.id
    """)
    turnos = cursor.fetchall()
    conn.close()

    return render_template("turnos.html", turnos=turnos, rol=session.get("rol"))


# =========================
# PAGOS
# =========================
@app.route("/pagos", methods=["GET", "POST"])
@login_required
def pagos():

    conn = sqlite3.connect("barberia.db")
    cursor = conn.cursor()

    if request.method == "POST":
        metodo = request.form["metodo"]
        monto = request.form["monto"]
        fecha = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        cursor.execute("""
            INSERT INTO pagos (servicio_id, metodo, monto, fecha)
            VALUES (?, ?, ?, ?)
        """, (1, metodo, monto, fecha))  
        conn.commit()
        flash("Pago registrado.", "success")

    cursor.execute("""
        SELECT p.id, s.nombre, p.metodo, p.monto, p.fecha
        FROM pagos p
        LEFT JOIN servicios s ON p.servicio_id = s.id
    """)
    pagos = cursor.fetchall()
    conn.close()

    return render_template("pagos.html", pagos=pagos)


# =========================
# RUN
# =========================
if __name__ == "__main__":
    app.run(debug=True)