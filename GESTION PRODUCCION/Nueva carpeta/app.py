import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import json
import os
from PIL import Image, ImageTk

DIRECTORI_BASE = os.path.dirname(os.path.abspath(__file__))
FITXER_DADES = os.path.join(DIRECTORI_BASE, "dades_produccio.json")
RUTA_LOGO = os.path.join(DIRECTORI_BASE, "Logo AH.png")

# Carpeta correcta en plural
CARPETA_PAUTES = os.path.join(DIRECTORI_BASE, "PAUTES MUNTATGE")
if not os.path.exists(CARPETA_PAUTES):
    os.makedirs(CARPETA_PAUTES)

DADES = {
    "enginyers": ["Enginyer 1", "Enginyer 2"],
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

        # Pestanya 1: Nova Estructura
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

        ttk.Label(frame_inputs, text="Enginyer:").grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.combo_enginyers = ttk.Combobox(frame_inputs, values=DADES["enginyers"], state="readonly", width=20)
        self.combo_enginyers.grid(row=2, column=1, padx=5, pady=5, sticky="w")
        if DADES["enginyers"]:
            self.combo_enginyers.current(0)

        ttk.Label(frame_inputs, text="Nou Enginyer:").grid(row=2, column=2, padx=(15, 5), pady=5, sticky="w")
        self.entry_nou_enginyer = ttk.Entry(frame_inputs, width=15)
        self.entry_nou_enginyer.grid(row=2, column=3, padx=5, pady=5, sticky="w")

        btn_afegir_eng = ttk.Button(frame_inputs, text="+", width=3, command=self.afegir_enginyer_llista)
        btn_afegir_eng.grid(row=2, column=4, padx=5, pady=5)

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

        # Pestanya 2: Entrada Pautes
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

    def afegir_enginyer_llista(self):
        nou_nom = self.entry_nou_enginyer.get().strip()
        if not nou_nom:
            messagebox.showwarning("Camp buit", "Escriu el nom del nou enginyer.")
            return

        if nou_nom in DADES["enginyers"]:
            messagebox.showinfo("Duplicat", "Aquest enginyer ja està a la llista.")
            return

        DADES["enginyers"].append(nou_nom)
        desar_dades()
        
        self.combo_enginyers['values'] = DADES["enginyers"]
        self.combo_enginyers.set(nou_nom)
        self.entry_nou_enginyer.delete(0, tk.END)
        messagebox.showinfo("Èxit", f"Enginyer '{nou_nom}' afegit!")

    def guardar_estructura(self):
        est = self.entry_estructura.get().strip()
        desc = self.entry_descripcio.get().strip()
        eng = self.combo_enginyers.get()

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
        self.top.geometry("950x700")
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        self.notebook = ttk.Notebook(self.top)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # Pestanya Pantalles
        self.pestanya_pantalles = ttk.Frame(self.notebook)
        self.notebook.add(self.pestanya_pantalles, text="Pantalles")

        frame_form = ttk.LabelFrame(self.pestanya_pantalles, text=" Selecció d'Estructura ", padding=10)
        frame_form.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_form, text="Seleccionar Estructura:").grid(row=0, column=0, padx=5, pady=5)
        self.combo_estructures = ttk.Combobox(frame_form, state="readonly", width=30)
        self.combo_estructures.grid(row=0, column=1, padx=5, pady=5)
        self.combo_estructures.bind("<<ComboboxSelected>>", self.al_seleccionar_estructura)

        ttk.Label(frame_form, text="Enginyer:").grid(row=0, column=2, padx=5, pady=5)
        self.lbl_enginyer_val = ttk.Label(frame_form, text="-", font=("Helvetica", 10, "bold"))
        self.lbl_enginyer_val.grid(row=0, column=3, padx=5, pady=5)

        # Taula Codi Pauta
        frame_pautes_vinc = ttk.LabelFrame(self.pestanya_pantalles, text=" Pautes de Producció Aplicables (Doble clic per obrir arxiu) ", padding=10)
        frame_pautes_vinc.pack(fill="x", padx=10, pady=5)

        self.taula_pautes_vinculades = ttk.Treeview(frame_pautes_vinc, columns=("Codi",), show="headings", height=4)
        self.taula_pautes_vinculades.heading("Codi", text="Codi Pauta")
        self.taula_pautes_vinculades.column("Codi", width=300, anchor="center")
        self.taula_pautes_vinculades.pack(fill="x", expand=True)

        self.taula_pautes_vinculades.bind("<Double-1>", self.obrir_arxiu_pauta)

        frame_reg = ttk.LabelFrame(self.pestanya_pantalles, text=" Afegir Moviment ", padding=10)
        frame_reg.pack(fill="x", padx=10, pady=5)

        ttk.Label(frame_reg, text="Tipus Moviment:").grid(row=0, column=0, padx=5, pady=5)
        self.combo_tipus = ttk.Combobox(frame_reg, values=["Entrada", "Sortida"], state="readonly", width=12)
        self.combo_tipus.set("Entrada")
        self.combo_tipus.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(frame_reg, text="Quantitat:").grid(row=0, column=2, padx=5, pady=5)
        self.entry_quantitat = ttk.Entry(frame_reg, width=10)
        self.entry_quantitat.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        btn_afegir = ttk.Button(frame_reg, text="Afegir Registre", command=self.afegir_registre)
        btn_afegir.grid(row=0, column=4, padx=15, pady=5)

        frame_taula = ttk.Frame(self.pestanya_pantalles, padding=5)
        frame_taula.pack(fill="both", expand=True)

        columnes = ("Hora", "Tipus", "Estructura", "Descripció", "Enginyer", "Quantitat")
        self.taula = ttk.Treeview(frame_taula, columns=columnes, show="headings", height=5)
        for col in columnes:
            self.taula.heading(col, text=col)
            self.taula.column(col, width=120, anchor="center")

        self.taula.pack(fill="both", expand=True)
        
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

    def actualitzar_desplegable(self):
        opcions = [d["estructura"] for d in DADES["estructures"]]
        self.combo_estructures['values'] = opcions

    def al_seleccionar_estructura(self, event):
        nom_est = self.combo_estructures.get()
        descripcio_est = ""
        
        for d in DADES["estructures"]:
            if d["estructura"] == nom_est:
                self.lbl_enginyer_val.config(text=d["enginyer"])
                descripcio_est = d.get("descripcio", "")
                break

        self.avaluar_i_carregar_pautes(descripcio_est)

    def avaluar_i_carregar_pautes(self, descripcio):
        for item in self.taula_pautes_vinculades.get_children():
            self.taula_pautes_vinculades.delete(item)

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
        # Cercar qualsevol fitxer dins PAUTES MUNTATGE que coincideixi amb el codi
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
        est = self.combo_estructures.get()
        tipus = self.combo_tipus.get()
        cant = self.entry_quantitat.get().strip()

        if not est or not cant:
            messagebox.showwarning("Alerta", "Selecciona una estructura i una quantitat.")
            return

        desc = ""
        eng = self.lbl_enginyer_val.cget("text")
        for d in DADES["estructures"]:
            if d["estructura"] == est:
                desc = d["descripcio"]
                break

        hora = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        registre = {
            "hora": hora, "tipus": tipus, "estructura": est,
            "descripcio": desc, "enginyer": eng, "quantitat": cant
        }

        DADES["registres_pantalles"].append(registre)
        desar_dades()

        self.taula.insert("", "end", values=(hora, tipus, est, desc, eng, cant))
        self.entry_quantitat.delete(0, tk.END)

    def carregar_registres(self):
        for item in self.taula.get_children():
            self.taula.delete(item)
        for r in DADES["registres_pantalles"]:
            self.taula.insert("", "end", values=(r["hora"], r["tipus"], r["estructura"], r["descripcio"], r["enginyer"], r["quantitat"]))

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
        self.root.geometry("650x450")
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

        tk.Button(frame_botons, text="PRODUCCIÓ", command=self.obrir_produccio, **estil_boto_quadrat).grid(row=0, column=0, padx=20, pady=15)
        tk.Button(frame_botons, text="QUALITAT", command=self.obrir_qualitat, **estil_boto_quadrat).grid(row=0, column=1, padx=20, pady=15)
        tk.Button(frame_botons, text="ENGINYERIA", command=self.obrir_enginyeria, **estil_boto_quadrat).grid(row=1, column=0, padx=20, pady=15)
        tk.Button(frame_botons, text="SAT", command=self.obrir_sat, **estil_boto_quadrat).grid(row=1, column=1, padx=20, pady=15)

    def obrir_produccio(self):
        FinestraProduccio(self.root)

    def obrir_enginyeria(self):
        FinestraEnginyeria(self.root)

    def obrir_qualitat(self):
        FinestraGenerica(self.root, "Qualitat")

    def obrir_sat(self):
        FinestraGenerica(self.root, "SAT")

if __name__ == "__main__":
    root = tk.Tk()
    app = AplicacioPrincipal(root)
    root.mainloop()