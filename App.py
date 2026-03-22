import os, threading, json
import tkinter as tk
from tkinter import ttk, messagebox
import pandas as pd
import numpy as np

from Toma import (extraer_datos, extraer_aire_externo, extraer_reddit_no_estructurado, 
                  listar_archivos_locales)

class VisorMovilidadApp:
    def __init__(self, root):
        self.root = root
        self.root.title("DSS Movilidad CDMX")
        self.root.geometry("1000x800")
        self.df_transformacion = None
        self._construir_ui()

    def _construir_ui(self):
        nb = ttk.Notebook(self.root)
        nb.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        # --- PESTAÑA 1: EXTRACCIÓN ---
        t1 = ttk.Frame(nb); nb.add(t1, text=" 1. Extracción ")
        
        f_btns = ttk.LabelFrame(t1, text="Motores de Búsqueda")
        f_btns.pack(fill=tk.X, padx=10, pady=5)
        tk.Button(f_btns, text="INTERNOS (API)", bg="#1a73e8", fg="white", command=self._descargar_ui).pack(side=tk.LEFT, padx=5, pady=5)
        tk.Button(f_btns, text="EXTERNOS (Aire)", bg="#5e35b1", fg="white", command=self._externos_ui).pack(side=tk.LEFT, padx=5)
        tk.Button(f_btns, text="REDDIT (Texto)", bg="#e65100", fg="white", command=self._reddit_ui).pack(side=tk.LEFT, padx=5)
        
        self.log = tk.Text(t1, height=5, bg="black", fg="#00ff00"); self.log.pack(fill=tk.X, padx=10)
        
        f_sel = ttk.LabelFrame(t1, text="Visualizador de Datos Extraídos")
        f_sel.pack(fill=tk.BOTH, expand=True, padx=10, pady=5)
        
        f_combo = tk.Frame(f_sel); f_combo.pack(fill=tk.X, padx=5, pady=5)
        tk.Label(f_combo, text="Seleccionar Tabla:").pack(side=tk.LEFT)
        self.cb_arch = ttk.Combobox(f_combo, state="readonly", width=70)
        self.cb_arch.pack(side=tk.LEFT, padx=5)
        self.cb_arch.bind("<<ComboboxSelected>>", lambda e: self._visualizar_tabla_preview())
        tk.Button(f_combo, text="🔄", command=self._actualizar_archivos).pack(side=tk.LEFT)

        # Tabla Preview
        self.tree = ttk.Treeview(f_sel, show="headings")
        self.tree.pack(fill=tk.BOTH, expand=True, padx=5, pady=5)

        # --- PESTAÑA 2: TRANSFORMACIÓN ---
        t2 = ttk.Frame(nb); nb.add(t2, text=" 2. Transformación ")
        f_trans = tk.Frame(t2); f_trans.pack(fill=tk.X, padx=10, pady=10)
        self.cb_arch_trans = ttk.Combobox(f_trans, state="readonly", width=60); self.cb_arch_trans.pack(side=tk.LEFT)
        tk.Button(f_trans, text="Cargar para Limpieza", command=self._cargar_etl).pack(side=tk.LEFT, padx=5)
        
        self.txt_info = tk.Text(t2, height=8, bg="#f8f8f8"); self.txt_info.pack(fill=tk.X, padx=10)
        tk.Button(t2, text="APLICAR LIMPIEZA Y VER COMPARATIVA", bg="#e67e22", fg="white", 
                  font=("Arial", 12, "bold"), command=self._limpieza_con_comparativa).pack(pady=20)

        self._actualizar_archivos()

    def _actualizar_archivos(self):
        listado = listar_archivos_locales()
        self.cb_arch["values"] = listado
        self.cb_arch_trans["values"] = listado

    def _visualizar_tabla_preview(self):
        ruta = self.cb_arch.get()
        if not ruta: return
        try:
            self.tree.delete(*self.tree.get_children()) # Limpiar tabla
            
            if ruta.endswith('.csv'):
                # NUEVA ESTRATEGIA: Detección automática de separador
                try:
                    # sep=None junto con engine='python' hace que pandas detecte si es , o ; automáticamente
                    df = pd.read_csv(ruta, nrows=50, sep=None, engine='python', encoding='latin-1', on_bad_lines='skip')
                except Exception as e:
                    # Si falla la detección automática, intentamos carga forzada saltando errores
                    df = pd.read_csv(ruta, nrows=50, on_bad_lines='skip', encoding='latin-1')
            
            elif ruta.endswith('.json'):
                with open(ruta, 'r', encoding='utf-8') as f:
                    data = json.load(f)
                df = pd.DataFrame(data).head(50)

            if df.empty:
                return messagebox.showwarning("Aviso", "El archivo está vacío o no es un formato válido.")

            # Configurar columnas
            self.tree["columns"] = list(df.columns)
            for col in df.columns:
                self.tree.heading(col, text=col)
                self.tree.column(col, width=150, anchor="w")
            
            # Insertar filas
            for _, fila in df.iterrows():
                valores = [str(v) if pd.notna(v) else "NULO" for v in fila]
                self.tree.insert("", tk.END, values=valores)
                
        except Exception as e:
            # Si el error menciona "HTML", es que el archivo externo bajó mal
            if "html" in str(e).lower():
                messagebox.showerror("Error de Fuente", "El archivo contiene código HTML en lugar de datos. La plataforma externa no entregó el archivo correctamente.")
            else:
                messagebox.showerror("Error de Visualización", f"No se pudo leer el archivo:\n{e}")

    def _descargar_ui(self):
        threading.Thread(target=lambda: extraer_datos(callback=lambda m: self.log.insert(tk.END, m+"\n")), daemon=True).start()

    def _externos_ui(self):
        res = extraer_aire_externo()
        self._actualizar_archivos()
        messagebox.showinfo("Externos", res)

    def _reddit_ui(self):
        # Limpiamos el log para que el usuario vea el intento
        self.log.insert(tk.END, "Intentando conectar con la API de Reddit...\n")
        res = extraer_reddit_no_estructurado()
        
        # Mostramos el resultado (ya sea éxito o el error que definimos arriba)
        self.log.insert(tk.END, res + "\n")
        self._actualizar_archivos()
        
        if "Error" in res:
            messagebox.showwarning("Fallo de Conexión", res)
        else:
            messagebox.showinfo("Reddit", res)

    def _cargar_etl(self):
        ruta = self.cb_arch_trans.get()
        if not ruta or not ruta.endswith('.csv'): 
            return messagebox.showwarning("Aviso", "Selecciona un archivo CSV para limpiar")
        self.df_transformacion = pd.read_csv(ruta, encoding='latin-1')
        self.txt_info.delete("1.0", tk.END)
        self.txt_info.insert(tk.END, f"Cargado: {ruta}\nFilas: {len(self.df_transformacion)}")

    def _limpieza_con_comparativa(self):
        if self.df_transformacion is None: return
        df_old = self.df_transformacion.copy()
        
        # Limpieza básica
        self.df_transformacion.drop_duplicates(inplace=True)
        for c in self.df_transformacion.select_dtypes(include=['object']).columns:
            self.df_transformacion[c] = self.df_transformacion[c].astype(str).str.upper().str.strip()
        self.df_transformacion.fillna("SIN DATO", inplace=True)
        
        self._ventana_comparativa(df_old, self.df_transformacion)

    def _ventana_comparativa(self, old, new):
        v = tk.Toplevel(self.root); v.title("Antes vs Después"); v.geometry("900x500")
        tree = ttk.Treeview(v, columns=("Col", "Ant", "Des"), show="headings")
        tree.heading("Col", text="Columna"); tree.heading("Ant", text="Antes"); tree.heading("Des", text="Después")
        tree.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        
        cont = 0
        for c in old.select_dtypes(include=['object']).columns:
            for i in range(min(len(old), 50)):
                if str(old[c].iloc[i]) != str(new[c].iloc[i]):
                    tree.insert("", tk.END, values=(c, old[c].iloc[i], new[c].iloc[i]))
                    cont += 1
            if cont > 30: break

if __name__ == "__main__":
    root = tk.Tk(); app = VisorMovilidadApp(root); root.mainloop()