from flask import Flask, request, redirect, send_file
import sqlite3, os, io
from datetime import date
from reportlab.lib.pagesizes import letter
from reportlab.pdfgen import canvas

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
            ("20263001","Pérez Gómez Luis Ángel","304","PEGL090101HGT"),
            ("20263002","García López Juan Carlos","304","GALJ090202HGT"),
            ("20263003","Hernández Ruiz María Fernanda","305","HERF090303MGT"),
            ("20263004","Martínez Pérez Diego","305","MAPD090404HGT"),
            ("20263005","López Sánchez Ana Sofía","306","LOSA090505MGT"),
        ]
        cur.executemany("INSERT INTO alumnos (matricula,nombre,grupo,curp) VALUES (?,?,?,?)", alumnos)
        cals = [(1,"Gestión de Servicios en la Nube",1,9.5),(1,"Matemáticas",1,8.7),
                (1,"Inglés",1,9.1),(2,"Gestión de Servicios en la Nube",1,8.2),
                (3,"Programación",1,9.0),(4,"Inglés",1,7.8),
                (5,"Gestión de Servicios en la Nube",1,10.0)]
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
.btn-pdf{background:#c0392b;color:#fff;padding:7px 12px;border-radius:5px;text-decoration:none;font-size:14px}
.card{background:#e6f4f1;padding:15px;border-radius:8px;margin:12px 0}
</style>"""

def layout(titulo, contenido):
            return f"""<html><head><meta charset='utf-8'><title>{titulo}</title>
    <link rel="icon" href="data:image/svg+xml,<svg xmlns=%22http://www.w3.org/2000/svg%22 viewBox=%220 0 100 100%22><text y=%22.9em%22 font-size=%2290%22>🎓</text></svg>">
    {CSS}</head>
    <body><header><h1>Portal de Boleta de Calificaciones</h1><p>CONALEP León II | CDA 304</p></header>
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
    filas_a = "".join(f"<tr><td>{a['matricula']}</td><td>{a['nombre']}</td><td>{a['grupo']}</td>"
                      f"<td><a class='btn-pdf' href='/boleta/{a['id']}'>📄 Boleta PDF</a></td></tr>" for a in alumnos)
    filas_c = "".join(f"<tr><td>{c['nombre']}</td><td>{c['materia']}</td><td>{c['parcial']}</td><td>{c['calificacion']}</td></tr>" for c in cals)
    filas_n = "".join(f"<li>{n['fecha']}: {n['mensaje']}</li>" for n in notifs)
    opciones = "".join(f"<option value='{a['id']}'>{a['nombre']} ({a['grupo']})</option>" for a in alumnos)
    return layout("Control Escolar", f"""
    <div class='card'><b>Perfil del plantel:</b> 3,200 estudiantes, 60 profesores, 15 administrativos.</div>
    <h2>🔔 Notificaciones</h2><ul>{filas_n}</ul>
    <h2>👥 Alumnos registrados</h2>
    <table><tr><th>Matrícula</th><th>Nombre</th><th>Grupo</th><th>Boleta</th></tr>{filas_a}</table>
    <h2>📚 Consulta de calificaciones</h2>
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
    """)

@app.route("/boleta/<int:alumno_id>")
def boleta(alumno_id):
    con = db()
    alumno = con.execute("SELECT * FROM alumnos WHERE id=?", (alumno_id,)).fetchone()
    cals = con.execute("SELECT * FROM calificaciones WHERE alumno_id=? ORDER BY materia", (alumno_id,)).fetchall()
    asist = con.execute("SELECT estado, COUNT(*) AS total FROM asistencias WHERE alumno_id=? GROUP BY estado", (alumno_id,)).fetchall()
    con.close()
    if not alumno:
        return "Alumno no encontrado", 404

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=letter)
    ancho, alto = letter

    # Encabezado
    pdf.setFillColorRGB(0, 0.48, 0.43)
    pdf.rect(0, alto - 90, ancho, 90, fill=1, stroke=0)
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawCentredString(ancho/2, alto - 45, "CONALEP León II")
    pdf.setFont("Helvetica", 13)
    pdf.drawCentredString(ancho/2, alto - 68, "Boleta de Calificaciones - Portal de Control Escolar")

    # Datos del alumno
    pdf.setFillColorRGB(0, 0, 0)
    y = alto - 140
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(60, y, "Datos del alumno")
    pdf.setFont("Helvetica", 12)
    y -= 25; pdf.drawString(60, y, f"Nombre: {alumno['nombre']}")
    y -= 20; pdf.drawString(60, y, f"Matrícula: {alumno['matricula']}    Grupo: {alumno['grupo']}")
    y -= 20; pdf.drawString(60, y, f"CURP: {alumno['curp']}    Fecha: {date.today()}")

    # Tabla de calificaciones
    y -= 45
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(60, y, "Calificaciones")
    y -= 25
    pdf.setFillColorRGB(0, 0.48, 0.43)
    pdf.rect(60, y - 5, 490, 22, fill=1, stroke=0)
    pdf.setFillColorRGB(1, 1, 1)
    pdf.setFont("Helvetica-Bold", 11)
    pdf.drawString(70, y, "Materia"); pdf.drawString(380, y, "Parcial"); pdf.drawString(460, y, "Calificación")
    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica", 11)
    total = 0
    for c in cals:
        y -= 22
        pdf.drawString(70, y, c["materia"])
        pdf.drawString(395, y, str(c["parcial"]))
        pdf.drawString(485, y, str(c["calificacion"]))
        total += c["calificacion"]

    if cals:
        y -= 35
        pdf.setFont("Helvetica-Bold", 12)
        pdf.drawString(60, y, f"Promedio general: {total/len(cals):.2f}")

    # Asistencias
    y -= 40
    pdf.setFont("Helvetica-Bold", 13)
    pdf.drawString(60, y, "Asistencias registradas")
    pdf.setFont("Helvetica", 12)
    if asist:
        for a in asist:
            y -= 20
            pdf.drawString(60, y, f"{a['estado']}: {a['total']}")
    else:
        y -= 20
        pdf.drawString(60, y, "Sin asistencias registradas")

    pdf.setFont("Helvetica-Oblique", 9)
    pdf.drawCentredString(ancho/2, 50, "Documento generado automáticamente por el Portal de Control Escolar CONALEP León II")

    pdf.showPage(); pdf.save()
    buffer.seek(0)
    return send_file(buffer, mimetype="application/pdf",
                     as_attachment=False,
                     download_name=f"boleta_{alumno['matricula']}.pdf")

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
