from flask import Flask, render_template, request, send_file
from datetime import datetime
from rapidfuzz import process
import csv
import os

app = Flask(__name__)

UPLOAD_FOLDER = "uploads"
OUTPUT_FOLDER = "output"
LOG_FOLDER = "logs"

os.makedirs(UPLOAD_FOLDER, exist_ok=True)
os.makedirs(OUTPUT_FOLDER, exist_ok=True)
os.makedirs(LOG_FOLDER, exist_ok=True)

FAMOSOS = [
    "Albert Einstein",
    "William Shakespeare",
    "Isaac Newton",
    "Leonardo da Vinci",
    "Marie Curie",
    "Neil Armstrong",
    "George Washington",
    "Napoleon Bonaparte",
    "Vincent van Gogh",
    "Mahatma Gandhi"
]

def corregir_nombre(nombre):

    resultado = process.extractOne(
        nombre,
        FAMOSOS
    )

    if resultado and resultado[1] >= 80:
        return resultado[0]

    return nombre

def normalizar_fecha(fecha):

    formatos = [
        "%Y/%m/%d",
        "%Y-%m-%d",
        "%d/%m/%Y",
        "%d-%m-%Y"
    ]

    for formato in formatos:

        try:

            fecha_obj = datetime.strptime(
                fecha.strip(),
                formato
            )

            fecha_chile = fecha_obj.strftime(
                "%d-%m-%Y"
            )

            return fecha_chile, fecha_obj

        except:
            pass

    return "DESCONOCIDA", None

def calcular_edad(fecha):

    hoy = datetime.now()

    edad = hoy.year - fecha.year

    if (hoy.month, hoy.day) < (fecha.month, fecha.day):
        edad -= 1

    return edad

def escribir_log(mensaje):

    fecha = datetime.now().strftime(
        "%Y-%m-%d %H:%M:%S"
    )

    with open(
        "logs/log.txt",
        "a",
        encoding="utf-8"
    ) as log:

        log.write(f"[{fecha}] {mensaje}\n")

@app.route("/", methods=["GET", "POST"])

def index():

    resultados = []

    if request.method == "POST":

        archivo = request.files["archivo"]

        if archivo:

            ruta = os.path.join(
                UPLOAD_FOLDER,
                archivo.filename
            )

            archivo.save(ruta)

            escribir_log(
                f"Archivo cargado: {archivo.filename}"
            )

            with open(
                ruta,
                "r",
                encoding="utf-8"
            ) as file:

                lineas = file.readlines()

            registros = set()

            for linea in lineas:

                if " - " not in linea:
                    continue

                try:

                    partes = linea.strip().split(" - ")

                    nombre_original = partes[0]
                    fecha_original = partes[1]

                    nombre = corregir_nombre(
                        nombre_original
                    )

                    fecha_normalizada, fecha_obj = normalizar_fecha(
                        fecha_original
                    )

                    if fecha_obj:

                        edad = calcular_edad(
                            fecha_obj
                        )

                        hoy = datetime.now()

                        cumple = (
                            hoy.day == fecha_obj.day and
                            hoy.month == fecha_obj.month
                        )

                    else:

                        edad = "N/A"
                        cumple = False

                    registro = (
                        nombre,
                        fecha_normalizada,
                        edad,
                        "SI" if cumple else "NO"
                    )

                    if registro not in registros:

                        registros.add(registro)

                        escribir_log(
                            f"Registro normalizado: "
                            f"{nombre_original} -> {nombre}"
                        )

                except Exception as e:

                    escribir_log(
                        f"ERROR: {str(e)}"
                    )

            resultados = sorted(registros)

            with open(
                "output/famosos_normalizados.csv",
                "w",
                newline="",
                encoding="utf-8"
            ) as csvfile:

                writer = csv.writer(csvfile)

                writer.writerow([
                    "Nombre",
                    "Fecha",
                    "Edad",
                    "Cumpleaños"
                ])

                for fila in resultados:
                    writer.writerow(fila)

            escribir_log(
                "CSV generado correctamente"
            )

    return render_template(
        "index.html",
        resultados=resultados
    )

@app.route("/download")

def download():

    return send_file(
        "output/famosos_normalizados.csv",
        as_attachment=True
    )

if __name__ == "__main__":
    app.run(debug=True)
