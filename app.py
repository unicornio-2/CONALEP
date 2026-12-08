from flask import Flask, request, redirect, session, url_for
import sqlite3, os
from datetime import date

app = Flask(__name__)
app.secret_key = "conalep-leon2-2026"
DB = "control_escolar.db"

def db():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    con = db(); cur = con.cursor()
    cur.execute("CREATE TABLE IF NOT EXISTS alumnos (id INTEGER PRIMARY KEY, matricula TEXT, nombre TEXT, grupo TEXT, curp TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS calificaciones (id INTEGER PRIMARY KEY, alumno_id INTEGER, materia TEXT, parcial INTEGER, calificacion REAL)")
    cur.execute("CREATE TABLE IF NOT EXISTS asistencias (id INTEGER PRIMARY KEY, alumno_id INTEGER, fecha TEXT, estado TEXT)")
    cur.execute("CREATE TABLE IF NOT EXISTS notificaciones (id INTEGER PRIMARY KEY, mensaje TEXT, fecha TEXT)")
    if cur.execute("SELECT COUNT(*) FROM alumnos").fetchone()[0] == 0:
        alumnos = [
            ("20263001","Torres Silva Regina Michel","304","TOSR090101MGT"),
            ("20263002","García López Juan Carlos","304","GALJ090202HGT"),
            ("20263003","Hernández Ruiz María Fernanda","305","HERF090303MGT"),
            ("20263004","Martínez Pérez Diego","305","MAPD090404HGT"),
            ("20263005","López Sánchez Ana Sofía","306","LOSA090505MGT"),
        ]
        cur.executemany("INSERT INTO alumnos (matricula,nombre,grupo,curp) VALUES (?,?,?,?)", alumnos)
        cals = [(1,"Gestión de Servicios en la Nube",1,9.5),(1,"Matemáticas",1,8.7),
                (2,"Gestión de Servicios en la Nube",1,8.2),(3,"Programación",1,9.0),
                (4,"Inglés",1,7.8),(5,"Gestión de Servicios en la Nube",1,10.0)]
        cur.executemany("INSERT INTO calificaciones (alumno_id,materia,parcial,calificacion) VALUES (?,?,?,?)", cals)
        cur.execute("INSERT INTO notificaciones (mensaje,fecha) VALUES (?,?)",
                    ("Se publicaron las calificaciones del Parcial 1", str(date.today())))
    con.commit(); con.close()

init_db()

CSS = """<style>
body{font-family:Arial;background:#eef2f5;margin:0}
header{background:#007a6e;color:#fff;padding:18px;text-align:center}
main{max-width:950px;margin:20px auto;background:#fff;padding:25px;border-radius:10px}
table{width:100%;border-collapse:collapse;margin:15px 0}
th{background:#007a6e;color:#fff;padding:10px} td{padding:9px;border-bottom:1px solid #ddd}
input,select{padding:9px;margin:5px;border:1px solid #bbb;border-radius:5px}
button{background:#007a6e;color:#fff;border:0;padding:10px 18px;border-radius:5px;cursor:pointer}
.card{background:#e6f4f1;padding:15px;border-radius:8px;margin:12px 0}
a{color:#007a6e;font-weight:bold}
</style>"""

def layout(titulo, contenido):
    return f"""<html><head><meta charset='utf-8'><title>{titulo}</title>{CSS}</head>
    <body><header><h1>Portal de Control Escolar</h1><p>CONALEP León II | CDA 304 | Arquitectura Cloud GCP</p></header>
    <main>{contenido}</main></body></html>"""

@app.route("/")
def inicio():
    con = db()
    alumnos = con.execute("SELECT * FROM alumnos").fetchall()
    cals = con.execute("""SELECT a.nombre, c.materia, c.parcial, c.calificacion
                          FROM calificaciones c JOIN alumnos a ON a.id=c.alumno_id
                          ORDER BY a.nombre""").fetchall()
    notifs = con.execute("SELECT * FROM notificaciones ORDER BY id DESC").fetchall()
    con.close()
    filas_a = "".join(f"<tr><td>{a['matricula']}</td><td>{a['nombre']}</td><td>{a['grupo']}</td></tr>" for a in alumnos)
    filas_c = "".join(f"<tr><td>{c['nombre']}</td><td>{c['materia']}</td><td>{c['parcial']}</td><td>{c['calificacion']}</td></tr>" for c in cals)
    filas_n = "".join(f"<li>{n['fecha']}: {n['mensaje']}</li>" for n in notifs)
    opciones = "".join(f"<option value='{a['id']}'>{a['nombre']} ({a['grupo']})</option>" for a in alumnos)
    return layout("Control Escolar", f"""
    <div class='card'><b>Perfil del plantel:</b> 3,200 estudiantes, 60 profesores, 15 administrativos.
    Concurrencia pico: 800 usuarios simultáneos (8:00 AM, semana de evaluaciones).</div>

    <h2>🔔 Notificaciones (Cloud Functions)</h2><ul>{filas_n}</ul>

    <h2>👥 Alumnos registrados (Cloud SQL - MySQL)</h2>
    <table><tr><th>Matrícula</th><th>Nombre</th><th>Grupo</th></tr>{filas_a}</table>

    <h2>📚 Consulta de calificaciones (Cloud Run + Cloud Storage)</h2>
    <table><tr><th>Alumno</th><th>Materia</th><th>Parcial</th><th>Calificación</th></tr>{filas_c}</table>

    <h2>✍️ Captura de calificaciones (Docente)</h2>
    <form method='post' action='/calificacion'>
      <select name='alumno_id'>{opciones}</select>
      <input name='materia' placeholder='Materia' required>
      <input name='parcial' type='number' min='1' max='3' placeholder='Parcial' required>
      <input name='calificacion' type='number' step='0.1' min='0' max='10' placeholder='Calificación' required>
      <button>Guardar calificación</button>
    </form>

    <h2>✅ Registro de asistencias</h2>
    <form method='post' action='/asistencia'>
      <select name='alumno_id'>{opciones}</select>
      <select name='estado'><option>Presente</option><option>Ausente</option><option>Retardo</option></select>
      <button>Registrar asistencia</button>
    </form>

    <h2>☁️ Arquitectura propuesta (Google Cloud Platform)</h2>
    <table>
      <tr><th>Capa</th><th>Servicio</th><th>Justificación</th></tr>
      <tr><td>Presentación / Lógica</td><td>Cloud Run</td><td>Escala automática para 800 usuarios en hora pico, pago por uso</td></tr>
      <tr><td>Base de Datos</td><td>Cloud SQL (MySQL)</td><td>Datos relacionales, respaldos y parches automáticos</td></tr>
      <tr><td>Almacenamiento</td><td>Cloud Storage</td><td>PDFs de boletas, fotos, credenciales y constancias</td></tr>
      <tr><td>Eventos</td><td>Cloud Functions</td><td>Notificaciones al publicar notas o subir actas</td></tr>
      <tr><td>Seguridad</td><td>Cloud IAM + MFA</td><td>Control de roles y protección de datos personales (CURP)</td></tr>
      <tr><td>Monitoreo</td><td>Cloud Monitoring</td><td>Alertas de CPU, memoria y latencia</td></tr>
    </table>
    <p><b>Disponibilidad meta:</b> 99.9% con Cloud Load Balancing + CDN. Tiempo de respuesta &lt; 2 segundos.</p>
    """)

@app.route("/calificacion", methods=["POST"])
def calificacion():
    con = db()
    con.execute("INSERT INTO calificaciones (alumno_id,materia,parcial,calificacion) VALUES (?,?,?,?)",
                (request.form["alumno_id"], request.form["materia"],
                 request.form["parcial"], request.form["calificacion"]))
    con.execute("INSERT INTO notificaciones (mensaje,fecha) VALUES (?,?)",
                (f"Nueva calificación capturada en {request.form['materia']}", str(date.today())))
    con.commit(); con.close()
    return redirect("/")

@app.route("/asistencia", methods=["POST"])
def asistencia():
    con = db()
    con.execute("INSERT INTO asistencias (alumno_id,fecha,estado) VALUES (?,?,?)",
                (request.form["alumno_id"], str(date.today()), request.form["estado"]))
    con.commit(); con.close()
    return redirect("/")

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", 5000)))