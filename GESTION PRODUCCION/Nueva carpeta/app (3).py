import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import json
import os
from PIL import Image, ImageTk

DIRECTORI_BASE = os.path.dirname(os.path.abspath(__file__))
FITXER_DADES = os.path.join(DIRECTORI_BASE, "dades_produccio.json")
RUTA_LOGO = os.path.join(DIRECTORI_BASE, "Logo AH.png")

# Carpeta de pautes de muntatge
CARPETA_PAUTES = os.path.join(DIRECTORI_BASE, "PAUTES MUNTATGE")
if not os.path.exists(CARPETA_PAUTES):
    os.makedirs(CARPETA_PAUTES)

DADES = {
    "enginyers": ["Enginyer 1", "Enginyer 2"],
    "operaris": ["Operari 1", "Operari 2", "Operari 3"],
    "estructures": [],
    "pautes_produccio": [],
    "registres_pantalles": []
}

def carregar_dades():
    global DADES
    if os.path.exists(FITXER_DADES):
        try:
            with open(FITXER_DADES, "r", encoding="utf-8") as f:
                DADES = json.load(f)
                if "pautes_produccio" not in DADES:
                    DADES["pautes_produccio"] = []
                if "operaris" not in DADES:
                    DADES["operaris"] = ["Operari 1", "Operari 2", "Operari 3"]
                if "enginyers" not in DADES:
                    DADES["enginyers"] = ["Enginyer 1", "Enginyer 2"]
                if "registres_pantalles" not in DADES:
                    DADES["registres_pantalles"] = []
        except Exception as e:
            print(f"Error en carregar les dades: {e}")

def desar_dades():
    try:
        with open(FITXER_DADES, "w", encoding="utf-8") as f:
            json.dump(DADES, f, ensure_ascii=False, indent=4)
    except Exception as e:
        messagebox.showerror("Error", f"No s'han pogut desar les dades: {e}")

carregar_dades()


class FinestraEnginyeria:
    def __init__(self, parent_root):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title("Mòdul d'Enginyeria")
        self.top.geometry("850x650")
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        self.notebook = ttk.Notebook(self.top)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # ---------------------------------------------------------
        # PESTANYA 1: NOVA ESTRUCTURA
        # ---------------------------------------------------------
        self.p_estructura = ttk.Frame(self.notebook)
        self.notebook.add(self.p_estructura, text="Nova Estructura")

        frame_inputs = ttk.LabelFrame(self.p_estructura, text=" Enregistrar Nova Estructura ", padding=15)
        frame_inputs.pack(fill="x", padx=15, pady=10)

        ttk.Label(frame_inputs, text="Estructura:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_estructura = ttk.Entry(frame_inputs, width=30)
        self.entry_estructura.grid(row=0, column=1, padx=5, pady=5, columnspan=2, sticky="w")

        ttk.Label(frame_inputs, text="Descripció:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_descripcio = ttk.Entry(frame_inputs, width=45)
        self.entry_descripcio.grid(row=1, column=1, padx=5, pady=5, columnspan=3, sticky="w")

        # Desplegable Enginyer (Dinàmic i Autofiltrant)
        ttk.Label(frame_inputs, text="Enginyer:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.combo_enginyers = ttk.Combobox(frame_inputs, width=20)
        self.combo_enginyers.grid(row=2, column=1, padx=5, pady=5, sticky="w")
        self.combo_enginyers.bind("<KeyRelease>", self.filtrar_enginyers)
        self.carregar_combo_enginyers()

        btn_afegir = ttk.Button(frame_inputs, text="Guardar Estructura", command=self.guardar_estructura)
        btn_afegir.grid(row=3, column=1, padx=5, pady=15, sticky="w")

        frame_taula = ttk.LabelFrame(self.p_estructura, text=" Estructures Registrades ", padding=10)
        frame_taula.pack(fill="both", expand=True, padx=15, pady=5)

        columnes = ("Estructura", "Descripció", "Enginyer")
        self.taula_est = ttk.Treeview(frame_taula, columns=columnes, show="headings", height=5)
        for col in columnes:
            self.taula_est.heading(col, text=col)

        self.taula_est.column("Estructura", width=150)
        self.taula_est.column("Descripció", width=350)
        self.taula_est.column("Enginyer", width=150)
        self.taula_est.pack(fill="both", expand=True)

        # ---------------------------------------------------------
        # PESTANYA 2: ENTRADA DE PAUTES DE PRODUCCIÓ
        # ---------------------------------------------------------
        self.p_pautes = ttk.Frame(self.notebook)
        self.notebook.add(self.p_pautes, text="Entrada de Pautes de Producció")

        frame_form_pauta = ttk.LabelFrame(self.p_pautes, text=" Nova Pauta de Producció ", padding=10)
        frame_form_pauta.pack(fill="x", padx=15, pady=5)

        ttk.Label(frame_form_pauta, text="Codi de la Pauta:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_codi_pauta = ttk.Entry(frame_form_pauta, width=20)
        self.entry_codi_pauta.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(frame_form_pauta, text="Secció Producció:").grid(row=0, column=2, padx=(15, 5), pady=5, sticky="w")
        self.combo_seccio = ttk.Combobox(frame_form_pauta, values=["Pantalles", "Mecànica", "Ajust", "Qualitat"], state="readonly", width=15)
        self.combo_seccio.set("Pantalles")
        self.combo_seccio.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        frame_filtres = ttk.LabelFrame(frame_form_pauta, text=" Filtres de Pauta ", padding=8)
        frame_filtres.grid(row=1, column=0, columnspan=4, pady=10, sticky="ew")

        self.entrades_filtres = []
        self.combos_operadors = []

        ttk.Label(frame_filtres, text="Filtre 1:").grid(row=0, column=0, padx=5, pady=2, sticky="w")
        e1 = ttk.Entry(frame_filtres, width=25)
        e1.grid(row=0, column=1, padx=5, pady=2, sticky="w")
        self.entrades_filtres.append(e1)

        for i in range(2, 6):
            ttk.Label(frame_filtres, text=f"Filtre {i}:").grid(row=i-1, column=0, padx=5, pady=2, sticky="w")
            
            c_op = ttk.Combobox(frame_filtres, values=["Y", "O"], state="readonly", width=4)
            c_op.set("Y")
            c_op.grid(row=i-1, column=1, padx=5, pady=2, sticky="w")
            self.combos_operadors.append(c_op)

            e = ttk.Entry(frame_filtres, width=25)
            e.grid(row=i-1, column=2, padx=5, pady=2, sticky="w")
            self.entrades_filtres.append(e)

        btn_guardar_pauta = ttk.Button(frame_form_pauta, text="Guardar Pauta", command=self.guardar_pauta)
        btn_guardar_pauta.grid(row=2, column=1, padx=5, pady=10, sticky="w")

        frame_taula_pautas = ttk.LabelFrame(self.p_pautes, text=" Pautes Definides ", padding=5)
        frame_taula_pautas.pack(fill="both", expand=True, padx=15, pady=5)

        cols_pauta = ("Codi", "Secció", "Filtres Lògics")
        self.taula_pautes = ttk.Treeview(frame_taula_pautas, columns=cols_pauta, show="headings", height=4)
        for col in cols_pauta:
            self.taula_pautes.heading(col, text=col)

        self.taula_pautes.column("Codi", width=150)
        self.taula_pautes.column("Secció", width=120)
        self.taula_pautes.column("Filtres Lògics", width=450)
        self.taula_pautes.pack(fill="both", expand=True)

        btn_tornar = tk.Button(
            self.top, 
            text="← Tornar a la Pantalla Principal", 
            bg="#546e7a", fg="white", font=("Helvetica", 10, "bold"),
            command=self.tornar_principal
        )
        btn_tornar.pack(anchor="w", padx=15, pady=10)

        self.carregar_taula_estructures()
        self.carregar_taula_pautes()

    def carregar_combo_enginyers(self):
        self.combo_enginyers['values'] = DADES["enginyers"]
        if DADES["enginyers"]:
            self.combo_enginyers.set(DADES["enginyers"][0])

    def filtrar_enginyers(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        text = self.combo_enginyers.get().strip().lower()
        if not text:
            self.combo_enginyers['values'] = DADES["enginyers"]
        else:
            filtrats = [e for e in DADES["enginyers"] if text in e.lower()]
            self.combo_enginyers['values'] = filtrats

    def guardar_estructura(self):
        est = self.entry_estructura.get().strip()
        desc = self.entry_descripcio.get().strip()
        eng = self.combo_enginyers.get().strip()

        if not est or not eng:
            messagebox.showwarning("Falten dades", "Omple l'Estructura i tria un Enginyer.")
            return

        dada = {"estructura": est, "descripcio": desc, "enginyer": eng}
        DADES["estructures"].append(dada)
        desar_dades()

        self.entry_estructura.delete(0, tk.END)
        self.entry_descripcio.delete(0, tk.END)
        self.carregar_taula_estructures()
        messagebox.showinfo("Èxit", f"Estructura '{est}' guardada!")

    def guardar_pauta(self):
        codi = self.entry_codi_pauta.get().strip()
        seccio = self.combo_seccio.get()

        if not codi:
            messagebox.showwarning("Alerta", "Introdueix el codi de la pauta.")
            return

        filtres = []
        txt1 = self.entrades_filtres[0].get().strip()
        if txt1:
            filtres.append({"op": None, "val": txt1})

        for idx in range(1, 5):
            txt = self.entrades_filtres[idx].get().strip()
            op = self.combos_operadors[idx-1].get()
            if txt:
                filtres.append({"op": op, "val": txt})

        dada = {
            "codi": codi,
            "seccio": seccio,
            "filtres": filtres
        }

        DADES["pautes_produccio"].append(dada)
        desar_dades()

        self.entry_codi_pauta.delete(0, tk.END)
        for e in self.entrades_filtres:
            e.delete(0, tk.END)

        self.carregar_taula_pautes()
        messagebox.showinfo("Èxit", f"Pauta '{codi}' guardada correctament!")

    def carregar_taula_estructures(self):
        for item in self.taula_est.get_children():
            self.taula_est.delete(item)
        for d in DADES["estructures"]:
            self.taula_est.insert("", "end", values=(d["estructura"], d["descripcio"], d["enginyer"]))

    def carregar_taula_pautes(self):
        for item in self.taula_pautes.get_children():
            self.taula_pautes.delete(item)
        for p in DADES["pautes_produccio"]:
            str_filtres = ""
            for f in p.get("filtres", []):
                if f["op"]:
                    str_filtres += f" {f['op']} '{f['val']}'"
                else:
                    str_filtres += f"'{f['val']}'"
            self.taula_pautes.insert("", "end", values=(p["codi"], p["seccio"], str_filtres))

    def tornar_principal(self):
        self.top.destroy()
        self.parent_root.deiconify()


class FinestraProduccio:
    def __init__(self, parent_root):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title("Mòdul de Producció")
        self.top.geometry("980x720")
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        self.notebook = ttk.Notebook(self.top)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # ---------------------------------------------------------
        # PESTANYA PANTALLES
        # ---------------------------------------------------------
        self.pestanya_pantalles = ttk.Frame(self.notebook)
        self.notebook.add(self.pestanya_pantalles, text="Pantalles")

        # --- MARC SELECCIÓ D'ESTRUCTURA I CAMPS ---
        frame_form = ttk.LabelFrame(self.pestanya_pantalles, text=" Selecció d'Estructura i Dades ", padding=10)
        frame_form.pack(fill="x", padx=10, pady=5)

        # Fila 0: Desplegable Estructura (Cercable) + Descripció al costat
        ttk.Label(frame_form, text="Estructura:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        
        self.combo_estructures = ttk.Combobox(frame_form, width=22)
        self.combo_estructures.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.combo_estructures.bind("<KeyRelease>", self.filtrar_desplegable_estructures)
        self.combo_estructures.bind("<<ComboboxSelected>>", self.al_seleccionar_estructura)

        ttk.Label(frame_form, text="Descripció:").grid(row=0, column=2, padx=(15, 5), pady=5, sticky="w")
        self.lbl_descripcio_val = ttk.Label(frame_form, text="-", font=("Helvetica", 10, "italic"))
        self.lbl_descripcio_val.grid(row=0, column=3, columnspan=3, padx=5, pady=5, sticky="w")

        # Fila 1: Operari (Dinàmic i Autofiltrant) + Enginyer (Dreta)
        ttk.Label(frame_form, text="Operari:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        
        self.combo_operari = ttk.Combobox(frame_form, width=18)
        self.combo_operari.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        self.combo_operari.bind("<KeyRelease>", self.filtrar_operaris)
        self.actualitzar_llista_operaris()
        self.combo_operari.set("")  # Comença inicialment en blanc

        ttk.Label(frame_form, text="Enginyer:").grid(row=1, column=2, padx=(15, 5), pady=5, sticky="w")
        self.lbl_enginyer_val = ttk.Label(frame_form, text="-", font=("Helvetica", 10, "bold"))
        self.lbl_enginyer_val.grid(row=1, column=3, padx=5, pady=5, sticky="w")

        # Fila 2: SN + Codi Controladora Video
        ttk.Label(frame_form, text="SN:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        
        vcmd_sn = (self.top.register(self.validar_sn), '%P')
        self.entry_sn = ttk.Entry(frame_form, width=12, validate="key", validatecommand=vcmd_sn)
        self.entry_sn.grid(row=2, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(frame_form, text="Codi Controladora Video:").grid(row=2, column=2, padx=(15, 5), pady=5, sticky="w")
        self.entry_ctrl_video = ttk.Entry(frame_form)
        self.entry_ctrl_video.grid(row=2, column=3, columnspan=3, padx=5, pady=5, sticky="ew")
        frame_form.columnconfigure(3, weight=1)

        # --- LLISTA DE PAUTES VINCULADES ---
        frame_pautes_vinc = ttk.LabelFrame(self.pestanya_pantalles, text=" Pautes de Producció Aplicables (Doble clic per obrir arxiu) ", padding=10)
        frame_pautes_vinc.pack(fill="x", padx=10, pady=5)

        self.taula_pautes_vinculades = ttk.Treeview(frame_pautes_vinc, columns=("Codi",), show="headings", height=4)
        self.taula_pautes_vinculades.heading("Codi", text="Codi Pauta")
        self.taula_pautes_vinculades.column("Codi", width=300, anchor="center")
        self.taula_pautes_vinculades.pack(fill="x", expand=True)

        self.taula_pautes_vinculades.bind("<Double-1>", self.obrir_arxiu_pauta)

        # --- BOTÓ REGISTRE I CERCA PER SN ---
        frame_reg = ttk.Frame(self.pestanya_pantalles, padding=5)
        frame_reg.pack(fill="x", padx=10, pady=5)

        btn_afegir = ttk.Button(frame_reg, text="Afegir Registre", command=self.afegir_registre)
        btn_afegir.pack(side="left", padx=5)

        ttk.Label(frame_reg, text="Buscar per SN:").pack(side="left", padx=(25, 5))
        self.entry_cerca_sn = ttk.Entry(frame_reg, width=15)
        self.entry_cerca_sn.pack(side="left", padx=5)
        self.entry_cerca_sn.bind("<KeyRelease>", self.filtrar_registres_per_sn)

        # --- TAULA DE REGISTRES D'HISTÒRIC ---
        frame_taula = ttk.Frame(self.pestanya_pantalles, padding=5)
        frame_taula.pack(fill="both", expand=True)

        columnes = ("Hora+dia", "SN", "Estructura", "Descripció", "Operari", "Enginyer")
        self.taula = ttk.Treeview(frame_taula, columns=columnes, show="headings", height=5)
        
        self.taula.heading("Hora+dia", text="Hora+dia")
        self.taula.heading("SN", text="SN")
        self.taula.heading("Estructura", text="Estructura")
        self.taula.heading("Descripció", text="Descripció")
        self.taula.heading("Operari", text="Operari")
        self.taula.heading("Enginyer", text="Enginyer")

        self.taula.column("Hora+dia", width=140, anchor="center")
        self.taula.column("SN", width=100, anchor="center")
        self.taula.column("Estructura", width=120, anchor="center")
        self.taula.column("Descripció", width=250, anchor="w")
        self.taula.column("Operari", width=120, anchor="center")
        self.taula.column("Enginyer", width=120, anchor="center")

        self.taula.pack(fill="both", expand=True)
        
        self.llista_estructures_totals = []
        self.actualitzar_desplegable()
        self.carregar_registres()

        self.notebook.add(ttk.Frame(self.notebook), text="Mecànica")
        self.notebook.add(ttk.Frame(self.notebook), text="Equips Extres")
        self.notebook.add(ttk.Frame(self.notebook), text="Ajust")

        btn_tornar = tk.Button(
            self.top, 
            text="← Tornar a la Pantalla Principal", 
            bg="#546e7a", fg="white", font=("Helvetica", 10, "bold"),
            command=self.tornar_principal
        )
        btn_tornar.pack(anchor="w", padx=15, pady=10)

    def validar_sn(self, text_proposat):
        return len(text_proposat) <= 8

    def actualitzar_llista_operaris(self):
        self.combo_operari['values'] = [""] + DADES["operaris"]

    def filtrar_operaris(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        text = self.combo_operari.get().strip().lower()
        llista = [""] + DADES["operaris"]
        if not text:
            self.combo_operari['values'] = llista
        else:
            filtrats = [op for op in llista if text in op.lower()]
            self.combo_operari['values'] = filtrats

    def actualitzar_desplegable(self):
        self.llista_estructures_totals = [d["estructura"] for d in DADES["estructures"]]
        self.combo_estructures['values'] = self.llista_estructures_totals

    def filtrar_desplegable_estructures(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        
        text_entrada = self.combo_estructures.get().strip().lower()
        if not text_entrada:
            self.combo_estructures['values'] = self.llista_estructures_totals
        else:
            filtrats = [e for e in self.llista_estructures_totals if text_entrada in e.lower()]
            self.combo_estructures['values'] = filtrats

    def al_seleccionar_estructura(self, event=None):
        nom_est = self.combo_estructures.get().strip()
        descripcio_est = ""
        
        for d in DADES["estructures"]:
            if d["estructura"] == nom_est:
                self.lbl_enginyer_val.config(text=d["enginyer"])
                descripcio_est = d.get("descripcio", "")
                self.lbl_descripcio_val.config(text=descripcio_est if descripcio_est else "-")
                break

        self.avaluar_i_carregar_pautes(descripcio_est)

    def avaluar_i_carregar_pautes(self, descripcio):
        for item in self.taula_pautes_vinculades.get_children():
            self.taula_pautes_vinculades.delete(item)

        if not descripcio:
            return

        pautes_valides = []

        for pauta in DADES["pautes_produccio"]:
            if pauta.get("seccio") != "Pantalles":
                continue

            filtres = pauta.get("filtres", [])
            if not filtres:
                continue

            es_valida = False
            desc_lower = descripcio.lower()

            for idx, f in enumerate(filtres):
                val_search = f["val"].lower()
                trobat = val_search in desc_lower

                if idx == 0:
                    es_valida = trobat
                else:
                    op = f["op"]
                    if op == "Y":
                        es_valida = es_valida and trobat
                    elif op == "O":
                        es_valida = es_valida or trobat

            if es_valida:
                pautes_valides.append(pauta)

        for pauta in pautes_valides[:6]:
            self.taula_pautes_vinculades.insert("", "end", values=(pauta["codi"],))

    def obrir_arxiu_pauta(self, event):
        seleccio = self.taula_pautes_vinculades.selection()
        if not seleccio:
            return

        codi_pauta = str(self.taula_pautes_vinculades.item(seleccio[0], "values")[0]).strip().lower()

        if not os.path.exists(CARPETA_PAUTES):
            messagebox.showerror("Error", f"No existeix la carpeta:\n{CARPETA_PAUTES}")
            return

        fitxer_trobat = None
        for arxiu in os.listdir(CARPETA_PAUTES):
            nom, ext = os.path.splitext(arxiu)
            if nom.strip().lower() == codi_pauta:
                fitxer_trobat = os.path.join(CARPETA_PAUTES, arxiu)
                break

        if fitxer_trobat:
            try:
                os.startfile(fitxer_trobat)
            except Exception as e:
                messagebox.showerror("Error", f"No s'ha pogut obrir el fitxer: {e}")
        else:
            messagebox.showwarning(
                "Arxiu no trobat", 
                f"No s'ha trobat cap arxiu anomenat '{codi_pauta}' (PDF, PNG, etc.) a la carpeta:\n{CARPETA_PAUTES}"
            )

    def afegir_registre(self):
        est = self.combo_estructures.get().strip()
        sn = self.entry_sn.get().strip()
        operari = self.combo_operari.get().strip()

        if not est:
            messagebox.showwarning("Alerta", "Selecciona una estructura.")
            return

        if not operari:
            messagebox.showwarning("Alerta", "Selecciona un operari de la llista.")
            return

        desc = self.lbl_descripcio_val.cget("text")
        eng = self.lbl_enginyer_val.cget("text")

        hora_dia = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        
        registre = {
            "hora_dia": hora_dia,
            "sn": sn,
            "estructura": est,
            "descripcio": desc if desc != "-" else "",
            "operari": operari,
            "enginyer": eng if eng != "-" else "",
            "ctrl_video": self.entry_ctrl_video.get().strip()
        }

        DADES["registres_pantalles"].append(registre)
        desar_dades()

        self.carregar_registres()

        # Neteja de camps post-enregistrament
        self.entry_sn.delete(0, tk.END)
        self.entry_ctrl_video.delete(0, tk.END)
        messagebox.showinfo("Èxit", "Moviment enregistrat correctament!")

    def carregar_registres(self, filtres=None):
        for item in self.taula.get_children():
            self.taula.delete(item)
        
        registres = DADES["registres_pantalles"] if filtres is None else filtres
        
        for r in registres:
            self.taula.insert("", "end", values=(
                r.get("hora_dia", r.get("hora", "-")),
                r.get("sn", "-"),
                r.get("estructura", "-"),
                r.get("descripcio", "-"),
                r.get("operari", "-"),
                r.get("enginyer", "-")
            ))

    def filtrar_registres_per_sn(self, event=None):
        text_cerca = self.entry_cerca_sn.get().strip().lower()
        if not text_cerca:
            self.carregar_registres()
        else:
            filtrats = [
                r for r in DADES["registres_pantalles"] 
                if text_cerca in str(r.get("sn", "")).lower()
            ]
            self.carregar_registres(filtres=filtrats)

    def tornar_principal(self):
        self.top.destroy()
        self.parent_root.deiconify()


class FinestraQualitat:
    """ Mòdul de Qualitat: Cerca de traçabilitat per Número de Sèrie """
    def __init__(self, parent_root):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title("Mòdul de Qualitat")
        self.top.geometry("750x450")
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        titol = tk.Label(self.top, text="🔍 MÒDUL DE QUALITAT - TRAÇABILITAT", font=("Helvetica", 14, "bold"))
        titol.pack(pady=15)

        # Frame principal de cerca i resultats
        frame_box = ttk.LabelFrame(self.top, text=" Consulta de Producte per Número de Sèrie ", padding=15)
        frame_box.pack(fill="both", expand=True, padx=20, pady=10)

        # Fila 0: Entrada Número de Sèrie (A dalt a l'esquerra)
        ttk.Label(frame_box, text="Número de Sèrie:", font=("Helvetica", 11, "bold")).grid(row=0, column=0, padx=5, pady=10, sticky="w")
        self.entry_sn = ttk.Entry(frame_box, width=20, font=("Helvetica", 11))
        self.entry_sn.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        self.entry_sn.bind("<KeyRelease>", self.cercar_per_sn)

        btn_cercar = ttk.Button(frame_box, text="Cercar", command=self.cercar_per_sn)
        btn_cercar.grid(row=0, column=2, padx=10, pady=10, sticky="w")

        # Fila 1: Estructura + Descripció
        ttk.Label(frame_box, text="Estructura:").grid(row=1, column=0, padx=5, pady=8, sticky="w")
        self.lbl_estructura_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "bold"), foreground="#1565c0")
        self.lbl_estructura_val.grid(row=1, column=1, padx=5, pady=8, sticky="w")

        ttk.Label(frame_box, text="Descripció:").grid(row=1, column=2, padx=(15, 5), pady=8, sticky="w")
        self.lbl_descripcio_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "italic"))
        self.lbl_descripcio_val.grid(row=1, column=3, padx=5, pady=8, sticky="w")

        # Fila 2: Enginyer
        ttk.Label(frame_box, text="Enginyer:").grid(row=2, column=0, padx=5, pady=8, sticky="w")
        self.lbl_enginyer_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "bold"))
        self.lbl_enginyer_val.grid(row=2, column=1, columnspan=3, padx=5, pady=8, sticky="w")

        # Fila 3: Pantalles / Operari
        ttk.Label(frame_box, text="Pantalles (Operari):").grid(row=3, column=0, padx=5, pady=8, sticky="w")
        self.lbl_operari_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "bold"), foreground="#2e7d32")
        self.lbl_operari_val.grid(row=3, column=1, columnspan=3, padx=5, pady=8, sticky="w")

        btn_tornar = tk.Button(
            self.top, 
            text="← Tornar a la Pantalla Principal", 
            bg="#546e7a", fg="white", font=("Helvetica", 10, "bold"),
            command=self.tornar_principal
        )
        btn_tornar.pack(anchor="w", padx=20, pady=15)

    def cercar_per_sn(self, event=None):
        sn_cercat = self.entry_sn.get().strip()

        if not sn_cercat:
            self.netejar_camps()
            return

        # Buscar el registre a 'registres_pantalles' pel SN
        registre_trobat = None
        for r in DADES.get("registres_pantalles", []):
            if str(r.get("sn", "")).strip().lower() == sn_cercat.lower():
                registre_trobat = r
                break

        if registre_trobat:
            nom_est = registre_trobat.get("estructura", "-")
            desc_est = registre_trobat.get("descripcio", "-")
            operari = registre_trobat.get("operari", "-")
            enginyer = registre_trobat.get("enginyer", "-")

            # Si l'enginyer no estava al registre, el busquem a la definició d'estructures
            if not enginyer or enginyer == "-":
                for est in DADES.get("estructures", []):
                    if est.get("estructura") == nom_est:
                        enginyer = est.get("enginyer", "-")
                        if not desc_est or desc_est == "-":
                            desc_est = est.get("descripcio", "-")
                        break

            self.lbl_estructura_val.config(text=nom_est if nom_est else "-")
            self.lbl_descripcio_val.config(text=desc_est if desc_est else "-")
            self.lbl_enginyer_val.config(text=enginyer if enginyer else "-")
            self.lbl_operari_val.config(text=operari if operari else "-")
        else:
            self.lbl_estructura_val.config(text="No trobat")
            self.lbl_descripcio_val.config(text="-")
            self.lbl_enginyer_val.config(text="-")
            self.lbl_operari_val.config(text="-")

    def netejar_camps(self):
        self.lbl_estructura_val.config(text="-")
        self.lbl_descripcio_val.config(text="-")
        self.lbl_enginyer_val.config(text="-")
        self.lbl_operari_val.config(text="-")

    def tornar_principal(self):
        self.top.destroy()
        self.parent_root.deiconify()


class FinestraConfiguracio:
    """ Finestra d'Engranatge per a la gestió d'Operaris i Enginyers """
    def __init__(self, parent_root):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title("Configuració - Gestió Personal")
        self.top.geometry("600x480")
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        titol = tk.Label(self.top, text="⚙ CONFIGURACIÓ DE PERSONAL", font=("Helvetica", 14, "bold"))
        titol.pack(pady=15)

        # --- SECCIÓ OPERARIS ---
        frame_op = ttk.LabelFrame(self.top, text=" Gestió d'Operaris ", padding=15)
        frame_op.pack(fill="x", padx=20, pady=10)

        # Desplegable Operari (Dinàmic i Autofiltrant)
        ttk.Label(frame_op, text="Operari:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.combo_operaris = ttk.Combobox(frame_op, width=20)
        self.combo_operaris.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.combo_operaris.bind("<KeyRelease>", self.filtrar_operaris)

        # Botó Eliminar (-) Operari
        btn_eliminar_op = tk.Button(
            frame_op, text="-", bg="#e53935", fg="white", 
            font=("Helvetica", 11, "bold"), width=3, command=self.eliminar_operari
        )
        btn_eliminar_op.grid(row=0, column=2, padx=5, pady=5)

        # Entrada Nou Operari
        ttk.Label(frame_op, text="Entra nou Operari:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_nou_op = ttk.Entry(frame_op, width=20)
        self.entry_nou_op.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        # Botó Confirmar Afegir (+) Operari
        btn_afegir_op = tk.Button(
            frame_op, text="+", bg="#4caf50", fg="white", 
            font=("Helvetica", 11, "bold"), width=3, command=self.afegir_operari
        )
        btn_afegir_op.grid(row=1, column=2, padx=5, pady=5)

        # --- SECCIÓ ENGINYERS ---
        frame_eng = ttk.LabelFrame(self.top, text=" Gestió d'Enginyers ", padding=15)
        frame_eng.pack(fill="x", padx=20, pady=10)

        # Desplegable Enginyer (Dinàmic i Autofiltrant)
        ttk.Label(frame_eng, text="Enginyer:").grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.combo_enginyers = ttk.Combobox(frame_eng, width=20)
        self.combo_enginyers.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.combo_enginyers.bind("<KeyRelease>", self.filtrar_enginyers)

        # Botó Eliminar (-) Enginyer
        btn_eliminar_eng = tk.Button(
            frame_eng, text="-", bg="#e53935", fg="white", 
            font=("Helvetica", 11, "bold"), width=3, command=self.eliminar_enginyer
        )
        btn_eliminar_eng.grid(row=0, column=2, padx=5, pady=5)

        # Entrada Nou Enginyer
        ttk.Label(frame_eng, text="Entra nou Enginyer:").grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_nou_eng = ttk.Entry(frame_eng, width=20)
        self.entry_nou_eng.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        # Botó Confirmar Afegir (+) Enginyer
        btn_afegir_eng = tk.Button(
            frame_eng, text="+", bg="#4caf50", fg="white", 
            font=("Helvetica", 11, "bold"), width=3, command=self.afegir_enginyer
        )
        btn_afegir_eng.grid(row=1, column=2, padx=5, pady=5)

        self.carregar_operaris()
        self.carregar_enginyers()

        btn_tornar = tk.Button(
            self.top, 
            text="← Tornar a la Pantalla Principal", 
            bg="#546e7a", fg="white", font=("Helvetica", 10, "bold"),
            command=self.tornar_principal
        )
        btn_tornar.pack(anchor="w", padx=20, pady=15)

    # --- MÈTODES OPERARIS ---
    def carregar_operaris(self):
        self.combo_operaris['values'] = DADES["operaris"]
        if DADES["operaris"]:
            self.combo_operaris.set(DADES["operaris"][0])
        else:
            self.combo_operaris.set("")

    def filtrar_operaris(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        text = self.combo_operaris.get().strip().lower()
        if not text:
            self.combo_operaris['values'] = DADES["operaris"]
        else:
            filtrats = [op for op in DADES["operaris"] if text in op.lower()]
            self.combo_operaris['values'] = filtrats

    def afegir_operari(self):
        nom = self.entry_nou_op.get().strip()
        if not nom:
            messagebox.showwarning("Camp buit", "Si us plau, escriu el nom del nou operari.")
            return

        if nom in DADES["operaris"]:
            messagebox.showinfo("Duplicat", "Aquest operari ja està registrat.")
            return

        DADES["operaris"].append(nom)
        desar_dades()

        self.entry_nou_op.delete(0, tk.END)
        self.carregar_operaris()
        self.combo_operaris.set(nom)
        messagebox.showinfo("Èxit", f"Operari '{nom}' afegit correctament!")

    def eliminar_operari(self):
        op_seleccionat = self.combo_operaris.get().strip()
        if not op_seleccionat or op_seleccionat not in DADES["operaris"]:
            messagebox.showwarning("Alerta", "Selecciona un operari vàlid de la llista per eliminar.")
            return

        confirmacio = messagebox.askyesno(
            "Confirmar eliminació", 
            f"Estàs segur que vols eliminar l'operari '{op_seleccionat}'?"
        )
        if confirmacio:
            DADES["operaris"].remove(op_seleccionat)
            desar_dades()
            self.carregar_operaris()
            messagebox.showinfo("Operació realitzada", f"L'operari '{op_seleccionat}' s'ha eliminat correctament!")

    # --- MÈTODES ENGINYERS ---
    def carregar_enginyers(self):
        self.combo_enginyers['values'] = DADES["enginyers"]
        if DADES["enginyers"]:
            self.combo_enginyers.set(DADES["enginyers"][0])
        else:
            self.combo_enginyers.set("")

    def filtrar_enginyers(self, event):
        if event.keysym in ("Up", "Down", "Return", "Escape"):
            return
        text = self.combo_enginyers.get().strip().lower()
        if not text:
            self.combo_enginyers['values'] = DADES["enginyers"]
        else:
            filtrats = [e for e in DADES["enginyers"] if text in e.lower()]
            self.combo_enginyers['values'] = filtrats

    def afegir_enginyer(self):
        nom = self.entry_nou_eng.get().strip()
        if not nom:
            messagebox.showwarning("Camp buit", "Si us plau, escriu el nom del nou enginyer.")
            return

        if nom in DADES["enginyers"]:
            messagebox.showinfo("Duplicat", "Aquest enginyer ja està registrat.")
            return

        DADES["enginyers"].append(nom)
        desar_dades()

        self.entry_nou_eng.delete(0, tk.END)
        self.carregar_enginyers()
        self.combo_enginyers.set(nom)
        messagebox.showinfo("Èxit", f"Enginyer '{nom}' afegit correctament!")

    def eliminar_enginyer(self):
        eng_seleccionat = self.combo_enginyers.get().strip()
        if not eng_seleccionat or eng_seleccionat not in DADES["enginyers"]:
            messagebox.showwarning("Alerta", "Selecciona un enginyer vàlid de la llista per eliminar.")
            return

        confirmacio = messagebox.askyesno(
            "Confirmar eliminació", 
            f"Estàs segur que vols eliminar l'enginyer '{eng_seleccionat}'?"
        )
        if confirmacio:
            DADES["enginyers"].remove(eng_seleccionat)
            desar_dades()
            self.carregar_enginyers()
            messagebox.showinfo("Operació realitzada", f"L'enginyer '{eng_seleccionat}' s'ha eliminat correctament!")

    def tornar_principal(self):
        self.top.destroy()
        self.parent_root.deiconify()


class FinestraGenerica:
    def __init__(self, parent_root, titol_pantalla):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title(f"Mòdul de {titol_pantalla}")
        self.top.geometry("600x400")
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        lbl = tk.Label(self.top, text=f"Pantalla de {titol_pantalla}", font=("Helvetica", 16, "bold"))
        lbl.pack(expand=True)

        btn_tornar = tk.Button(
            self.top, 
            text="← Tornar a la Pantalla Principal", 
            bg="#546e7a", fg="white", font=("Helvetica", 10, "bold"),
            command=self.tornar_principal
        )
        btn_tornar.pack(anchor="w", padx=15, pady=15)

    def tornar_principal(self):
        self.top.destroy()
        self.parent_root.deiconify()


class AplicacioPrincipal:
    def __init__(self, root):
        self.root = root
        self.root.title("Sistema de Gestió de la Producció")
        self.root.geometry("650x500")
        self.root.configure(bg="#ffffff")

        frame_top = tk.Frame(root, bg="#ffffff")
        frame_top.pack(fill="x", padx=15, pady=15)

        if os.path.exists(RUTA_LOGO):
            try:
                img_original = Image.open(RUTA_LOGO)
                base_width = 120
                w_percent = (base_width / float(img_original.size[0]))
                h_size = int((float(img_original.size[1]) * float(w_percent)))
                img_resized = img_original.resize((base_width, h_size), Image.Resampling.LANCZOS)
                
                self.logo_img = ImageTk.PhotoImage(img_resized)
                lbl_logo = tk.Label(frame_top, image=self.logo_img, bg="#ffffff")
                lbl_logo.pack(side="left", anchor="nw")
            except Exception as e:
                print(f"Error en carregar la imatge del logo: {e}")

        titol = tk.Label(
            frame_top, 
            text="GESTIÓ DE PRODUCCIÓ I PROCESSOS", 
            font=("Helvetica", 15, "bold"),
            bg="#ffffff",
            fg="#1a252c"
        )
        titol.pack(side="left", expand=True, pady=10)

        frame_botons = tk.Frame(root, bg="#ffffff")
        frame_botons.pack(expand=True, pady=10)

        estil_boto_quadrat = {
            "font": ("Helvetica", 11, "bold"),
            "bg": "#e0e0e0",
            "fg": "#000000",
            "activebackground": "#d6d6d6",
            "activeforeground": "#000000",
            "width": 16,
            "height": 4,
            "bd": 1,
            "relief": "solid",
            "cursor": "hand2"
        }

        # Matriu de botons (3 files)
        tk.Button(frame_botons, text="PRODUCCIÓ", command=self.obrir_produccio, **estil_boto_quadrat).grid(row=0, column=0, padx=20, pady=10)
        tk.Button(frame_botons, text="QUALITAT", command=self.obrir_qualitat, **estil_boto_quadrat).grid(row=0, column=1, padx=20, pady=10)
        tk.Button(frame_botons, text="ENGINYERIA", command=self.obrir_enginyeria, **estil_boto_quadrat).grid(row=1, column=0, padx=20, pady=10)
        tk.Button(frame_botons, text="SAT", command=self.obrir_sat, **estil_boto_quadrat).grid(row=1, column=1, padx=20, pady=10)
        
        # Botó d'Engranatge (Configuració)
        tk.Button(frame_botons, text="⚙ CONFIGURACIÓ", command=self.obrir_configuracio, **estil_boto_quadrat).grid(row=2, column=0, columnspan=2, padx=20, pady=10)

    def obrir_produccio(self):
        FinestraProduccio(self.root)

    def obrir_enginyeria(self):
        FinestraEnginyeria(self.root)

    def obrir_qualitat(self):
        FinestraQualitat(self.root)

    def obrir_sat(self):
        FinestraGenerica(self.root, "SAT")

    def obrir_configuracio(self):
        FinestraConfiguracio(self.root)

if __name__ == "__main__":
    root = tk.Tk()
    app = AplicacioPrincipal(root)
    root.mainloop()