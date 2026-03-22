import requests
import pandas as pd
import tkinter as tk
from tkinter import messagebox
import threading

# ==============================
# CONFIGURACIÓN API CDMX
# ==============================

RESOURCE_ID = "03368e1e-f05e-4bea-ac17-58fc650f6fee"  # Incidentes viales C5
BASE_URL = "https://datos.cdmx.gob.mx/es/api/3/action/datastore_search"

def fetch_data(limit=10000):
    """
    Extrae datos del portal de Datos Abiertos CDMX usando la API CKAN.
    """
    records = []
    offset = 0

    while True:
        params = {
            "resource_id": RESOURCE_ID,
            "limit": limit,
            "offset": offset
        }

        response = requests.get(BASE_URL, params=params)
        response.raise_for_status()

        data = response.json()
        result = data.get("result", {})
        batch = result.get("records", [])

        if not batch:
            break

        records.extend(batch)
        offset += limit

        print(f"Registros descargados: {len(records)}")

    return pd.DataFrame(records)


# ==============================
# INTERFAZ GRÁFICA
# ==============================

def start_extraction():
    try:
        status_label.config(text="Descargando datos...")
        df = fetch_data()
        df.to_csv("incidentes_viales_c5.csv", index=False)
        status_label.config(text="Proceso finalizado")
        messagebox.showinfo("Éxito", f"Se descargaron {len(df)} registros.")
    except Exception as e:
        status_label.config(text="Error")
        messagebox.showerror("Error", str(e))


def run_thread():
    threading.Thread(target=start_extraction).start()


# Ventana principal
app = tk.Tk()
app.title("ETL - Incidentes Viales CDMX C5")
app.geometry("400x200")

title = tk.Label(app, text="Extractor de Datos CDMX - C5", font=("Arial", 14))
title.pack(pady=10)

btn = tk.Button(app, text="Iniciar extracción", command=run_thread)
btn.pack(pady=10)

status_label = tk.Label(app, text="Esperando acción...")
status_label.pack(pady=10)

app.mainloop()