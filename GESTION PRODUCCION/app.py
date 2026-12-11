import tkinter as tk
from tkinter import ttk, messagebox
from datetime import datetime
import json
import os
from PIL import Image, ImageTk

DIRECTORI_BASE = os.path.dirname(os.path.abspath(__file__))
FITXER_DADES = os.path.join(DIRECTORI_BASE, "dades_produccio.json")
RUTA_LOGO = os.path.join(DIRECTORI_BASE, "Logo AH.png")

CARPETA_PAUTES = os.path.join(DIRECTORI_BASE, "PAUTES MUNTATGE")
if not os.path.exists(CARPETA_PAUTES):
    os.makedirs(CARPETA_PAUTES)

# DICCIONARI DE TRADUCCIONS COMPLETA
TRADUCCIONS = {
    "CAT": {
        "titol_principal": "GESTIÓ DE PRODUCCIÓ I PROCESSOS",
        "btn_produccio": "PRODUCCIÓ",
        "btn_qualitat": "QUALITAT",
        "btn_enginyeria": "ENGINYERIA",
        "btn_sat": "SAT",
        "btn_configuracio": "⚙ CONFIGURACIÓ",
        "tornar_principal": "← Tornar a la Pantalla Principal",
        "idioma": "Idioma / Lenguaje / Language:",
        "operari": "Operari:",
        "enginyer": "Enginyer:",
        "estructura": "Estructura:",
        "descripcio": "Descripció:",
        "sn": "SN:",
        "ctrl_video": "Codi Controladora Video:",
        "afegir_registre": "Afegir Registre",
        "btn_editar": "✏️ Editar Registre",
        "btn_eliminar": "🗑️ Eliminar Registre",
        "btn_guardar_canvis": "💾 Guardar Canvis",
        "buscar_sn": "Buscar per SN:",
        "nova_estructura": "Nova Estructura",
        "guardar_estructura": "Guardar Estructura",
        "estructures_registrades": "Estructures Registrades",
        "pautes_produccio": "Entrada de Pautes de Producció",
        "nova_pauta": "Nova Pauta de Producció",
        "codi_pauta": "Codi de la Pauta:",
        "seccio_produccio": "Secció Producció:",
        "filtres_pauta": "Filtres de Pauta",
        "filtre": "Filtre",
        "guardar_pauta": "Guardar Pauta",
        "pautes_definides": "Pautes Definides",
        "pautes_aplicables": "Pautes Aplicables",
        "hora_dia": "Hora+dia",
        "gestio_personal": "⚙ CONFIGURACIÓ DE PERSONAL",
        "gestio_operaris": "Gestió d'Operaris",
        "gestio_enginyers": "Gestió d'Enginyers",
        "entra_nou_operari": "Entra nou Operari:",
        "entra_nou_enginyer": "Entra nou Enginyer:",
        "qualitat_titol": "🔍 MÒDUL DE QUALITAT - TRAÇABILITAT",
        "consulta_sn": "Consulta de Producte per Número de Sèrie",
        "num_serie": "Número de Sèrie:",
        "cercar": "Cercar",
        "pantalles_operari": "Pantalles (Operari):",
        "alerta": "Alerta",
        "exit": "Èxit",
        "camp_buit": "Camp buit",
        "duplicat": "Duplicat",
        "confirmar_eliminar": "Confirmar eliminació",
        "operacio_realitzada": "Operació realitzada",
        "no_trobat": "No trobat",
        "msg_select_est": "Selecciona una estructura.",
        "msg_select_op": "Selecciona un operari de la llista.",
        "msg_reg_ok": "Moviment enregistrat correctament!",
        "msg_fill_est_eng": "Omple l'Estructura i tria un Enginyer.",
        "msg_est_ok": "Estructura guardada!",
        "msg_pauta_ok": "Pauta guardada correctament!",
        "msg_select_edit": "Selecciona un registre de la taula per editar.",
        "msg_edit_ok": "Registre actualitzat correctament!",
        "msg_confirm_del": "Estàs segur que vols eliminar el registre seleccionat?",
        "msg_del_ok": "Registre eliminat correctament!",
        "seccio_comentaris": "Comentaris",
        "lbl_comentari": "Escriu un comentari:",
        "btn_guardar_comentari": "Guardar Comentari",
        "comentaris_registrats": "Comentaris Registrats",
        "msg_comentari_buit": "El comentari no pot estar buit.",
        "msg_comentari_ok": "Comentari guardat correctament!"
    },
    "ESP": {
        "titol_principal": "GESTIÓN DE PRODUCCIÓN Y PROCESOS",
        "btn_produccio": "PRODUCCIÓN",
        "btn_qualitat": "CALIDAD",
        "btn_enginyeria": "INGENIERÍA",
        "btn_sat": "SAT",
        "btn_configuracio": "⚙ CONFIGURACIÓN",
        "tornar_principal": "← Volver a la Pantalla Principal",
        "idioma": "Idioma / Lenguaje / Language:",
        "operari": "Operario:",
        "enginyer": "Ingeniero:",
        "estructura": "Estructura:",
        "descripcio": "Descripción:",
        "sn": "SN:",
        "ctrl_video": "Código Controladora Video:",
        "afegir_registre": "Añadir Registro",
        "btn_editar": "✏️ Editar Registro",
        "btn_eliminar": "🗑️ Eliminar Registro",
        "btn_guardar_canvis": "💾 Guardar Cambios",
        "buscar_sn": "Buscar por SN:",
        "nova_estructura": "Nueva Estructura",
        "guardar_estructura": "Guardar Estructura",
        "estructures_registrades": "Estructuras Registradas",
        "pautes_produccio": "Entrada de Pautas de Producción",
        "nova_pauta": "Nueva Pauta de Producción",
        "codi_pauta": "Código de la Pauta:",
        "seccio_produccio": "Sección Producción:",
        "filtres_pauta": "Filtros de Pauta",
        "filtre": "Filtro",
        "guardar_pauta": "Guardar Pauta",
        "pautes_definides": "Pautas Definidas",
        "pautes_aplicables": "Pautas Aplicables",
        "hora_dia": "Hora+día",
        "gestio_personal": "⚙ CONFIGURACIÓN DE PERSONAL",
        "gestio_operaris": "Gestión de Operarios",
        "gestio_enginyers": "Gestión de Ingenieros",
        "entra_nou_operari": "Entra nuevo Operario:",
        "entra_nou_enginyer": "Entra nuevo Ingeniero:",
        "qualitat_titol": "🔍 MÓDULO DE CALIDAD - TRAZABILIDAD",
        "consulta_sn": "Consulta de Producto por Número de Serie",
        "num_serie": "Número de Serie:",
        "cercar": "Buscar",
        "pantalles_operari": "Pantallas (Operario):",
        "alerta": "Alerta",
        "exit": "Éxito",
        "camp_buit": "Campo vacío",
        "duplicat": "Duplicado",
        "confirmar_eliminar": "Confirmar eliminación",
        "operacio_realitzada": "Operación realizada",
        "no_trobat": "No encontrado",
        "msg_select_est": "Selecciona una estructura.",
        "msg_select_op": "Selecciona un operario de la lista.",
        "msg_reg_ok": "¡Movimiento registrado correctamente!",
        "msg_fill_est_eng": "Rellena la Estructura y elige un Ingeniero.",
        "msg_est_ok": "¡Estructura guardada!",
        "msg_pauta_ok": "¡Pauta guardada correctamente!",
        "msg_select_edit": "Selecciona un registro de la tabla para editar.",
        "msg_edit_ok": "¡Registro actualizado correctamente!",
        "msg_confirm_del": "¿Estás seguro de que deseas eliminar el registro seleccionado?",
        "msg_del_ok": "¡Registro eliminado correctamente!",
        "seccio_comentaris": "Comentarios",
        "lbl_comentari": "Escribe un comentario:",
        "btn_guardar_comentari": "Guardar Comentario",
        "comentaris_registrats": "Comentarios Registrados",
        "msg_comentari_buit": "El comentario no puede estar vacío.",
        "msg_comentari_ok": "¡Comentario guardado correctamente!"
    },
    "ENG": {
        "titol_principal": "PRODUCTION & PROCESS MANAGEMENT",
        "btn_produccio": "PRODUCTION",
        "btn_qualitat": "QUALITY",
        "btn_enginyeria": "ENGINEERING",
        "btn_sat": "SAT",
        "btn_configuracio": "⚙ CONFIGURATION",
        "tornar_principal": "← Return to Main Screen",
        "idioma": "Idioma / Lenguaje / Language:",
        "operari": "Operator:",
        "enginyer": "Engineer:",
        "estructura": "Structure:",
        "descripcio": "Description:",
        "sn": "SN:",
        "ctrl_video": "Video Controller Code:",
        "afegir_registre": "Add Entry",
        "btn_editar": "✏️ Edit Record",
        "btn_eliminar": "🗑️ Delete Record",
        "btn_guardar_canvis": "💾 Save Changes",
        "buscar_sn": "Search by SN:",
        "nova_estructura": "New Structure",
        "guardar_estructura": "Save Structure",
        "estructures_registrades": "Registered Structures",
        "pautes_produccio": "Production Guidelines Input",
        "nova_pauta": "New Production Guideline",
        "codi_pauta": "Guideline Code:",
        "seccio_produccio": "Production Section:",
        "filtres_pauta": "Guideline Filters",
        "filtre": "Filter",
        "guardar_pauta": "Save Guideline",
        "pautes_definides": "Defined Guidelines",
        "pautes_aplicables": "Applicable Guidelines",
        "hora_dia": "Time+Date",
        "gestio_personal": "⚙ STAFF CONFIGURATION",
        "gestio_operaris": "Operators Management",
        "gestio_enginyers": "Engineers Management",
        "entra_nou_operari": "Enter new Operator:",
        "entra_nou_enginyer": "Enter new Engineer:",
        "qualitat_titol": "🔍 QUALITY MODULE - TRACEABILITY",
        "consulta_sn": "Product Query by Serial Number",
        "num_serie": "Serial Number:",
        "cercar": "Search",
        "pantalles_operari": "Screens (Operator):",
        "alerta": "Warning",
        "exit": "Success",
        "camp_buit": "Empty field",
        "duplicat": "Duplicate",
        "confirmar_eliminar": "Confirm deletion",
        "operacio_realitzada": "Operation completed",
        "no_trobat": "Not found",
        "msg_select_est": "Select a structure.",
        "msg_select_op": "Select an operator from the list.",
        "msg_reg_ok": "Entry recorded successfully!",
        "msg_fill_est_eng": "Fill in Structure and select an Engineer.",
        "msg_est_ok": "Structure saved!",
        "msg_pauta_ok": "Guideline saved successfully!",
        "msg_select_edit": "Select a record from the table to edit.",
        "msg_edit_ok": "Record updated successfully!",
        "msg_confirm_del": "Are you sure you want to delete the selected record?",
        "msg_del_ok": "Record deleted successfully!",
        "seccio_comentaris": "Comments",
        "lbl_comentari": "Write a comment:",
        "btn_guardar_comentari": "Save Comment",
        "comentaris_registrats": "Registered Comments",
        "msg_comentari_buit": "Comment cannot be empty.",
        "msg_comentari_ok": "Comment saved successfully!"
    }
}

DADES = {
    "idioma": "CAT",
    "enginyers": ["Enginyer 1", "Enginyer 2"],
    "operaris": ["Operari 1", "Operari 2", "Operari 3"],
    "estructures": [],
    "pautes_produccio": [],
    "registres_pantalles": [],
    "comentaris": []
}

def carregar_dades():
    global DADES
    if os.path.exists(FITXER_DADES):
        try:
            with open(FITXER_DADES, "r", encoding="utf-8") as f:
                DADES = json.load(f)
                if "idioma" not in DADES:
                    DADES["idioma"] = "CAT"
                if "pautes_produccio" not in DADES:
                    DADES["pautes_produccio"] = []
                if "operaris" not in DADES:
                    DADES["operaris"] = ["Operari 1", "Operari 2", "Operari 3"]
                if "enginyers" not in DADES:
                    DADES["enginyers"] = ["Enginyer 1", "Enginyer 2"]
                if "registres_pantalles" not in DADES:
                    DADES["registres_pantalles"] = []
                if "comentaris" not in DADES:
                    DADES["comentaris"] = []
        except Exception as e:
            print(f"Error en carregar les dades: {e}")

def desar_dades():
    try:
        with open(FITXER_DADES, "w", encoding="utf-8") as f:
            json.dump(DADES, f, ensure_ascii=False, indent=4)
    except Exception as e:
        messagebox.showerror("Error", f"No s'han pogut desar les dades: {e}")

carregar_dades()

def txt(clau):
    lang = DADES.get("idioma", "CAT")
    return TRADUCCIONS.get(lang, TRADUCCIONS["CAT"]).get(clau, clau)

def aplicar_format_panoramic(finestra, ample_mm=220, alt_mm=140):
    dpi = finestra.winfo_fpixels('1i')
    ample_px = int((ample_mm / 25.4) * dpi)
    alt_px = int((alt_mm / 25.4) * dpi)
    
    finestra.update_idletasks()
    pantalla_w = finestra.winfo_screenwidth()
    pantalla_h = finestra.winfo_screenheight()
    
    pos_x = (pantalla_w // 2) - (ample_px // 2)
    pos_y = (pantalla_h // 2) - (alt_px // 2)
    
    finestra.geometry(f"{ample_px}x{alt_px}+{pos_x}+{pos_y}")


class FinestraEnginyeria:
    def __init__(self, parent_root):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title(f"{txt('btn_enginyeria')}")
        aplicar_format_panoramic(self.top)
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        self.notebook = ttk.Notebook(self.top)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # PESTANYA 1: NOVA ESTRUCTURA
        self.p_estructura = ttk.Frame(self.notebook)
        self.notebook.add(self.p_estructura, text=txt("nova_estructura"))

        frame_inputs = ttk.LabelFrame(self.p_estructura, text=f" {txt('nova_estructura')} ", padding=15)
        frame_inputs.pack(fill="x", padx=15, pady=10)

        ttk.Label(frame_inputs, text=txt("estructura")).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_estructura = ttk.Entry(frame_inputs, width=30)
        self.entry_estructura.grid(row=0, column=1, padx=5, pady=5, columnspan=2, sticky="w")

        ttk.Label(frame_inputs, text=txt("descripcio")).grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_descripcio = ttk.Entry(frame_inputs, width=45)
        self.entry_descripcio.grid(row=1, column=1, padx=5, pady=5, columnspan=3, sticky="w")

        ttk.Label(frame_inputs, text=txt("enginyer")).grid(row=2, column=0, padx=5, pady=5, sticky="w")
        self.combo_enginyers = ttk.Combobox(frame_inputs, width=20)
        self.combo_enginyers.grid(row=2, column=1, padx=5, pady=5, sticky="w")
        self.combo_enginyers.bind("<KeyRelease>", self.filtrar_enginyers)
        self.carregar_combo_enginyers()

        btn_afegir = ttk.Button(frame_inputs, text=txt("guardar_estructura"), command=self.guardar_estructura)
        btn_afegir.grid(row=3, column=1, padx=5, pady=15, sticky="w")

        frame_taula = ttk.LabelFrame(self.p_estructura, text=f" {txt('estructures_registrades')} ", padding=10)
        frame_taula.pack(fill="both", expand=True, padx=15, pady=5)

        columnes = (txt("estructura").replace(":", ""), txt("descripcio").replace(":", ""), txt("enginyer").replace(":", ""))
        self.taula_est = ttk.Treeview(frame_taula, columns=columnes, show="headings", height=5)
        for col in columnes:
            self.taula_est.heading(col, text=col)

        self.taula_est.column(columnes[0], width=150)
        self.taula_est.column(columnes[1], width=350)
        self.taula_est.column(columnes[2], width=150)
        self.taula_est.pack(fill="both", expand=True)

        # PESTANYA 2: ENTRADA DE PAUTES DE PRODUCCIÓ (100% AMPLADA ORIGINAL)
        self.p_pautes = ttk.Frame(self.notebook)
        self.notebook.add(self.p_pautes, text=txt("pautes_produccio"))

        frame_form_pauta = ttk.LabelFrame(self.p_pautes, text=f" {txt('nova_pauta')} ", padding=10)
        frame_form_pauta.pack(fill="x", padx=15, pady=5)

        ttk.Label(frame_form_pauta, text=txt("codi_pauta")).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.entry_codi_pauta = ttk.Entry(frame_form_pauta, width=20)
        self.entry_codi_pauta.grid(row=0, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(frame_form_pauta, text=txt("seccio_produccio")).grid(row=0, column=2, padx=(15, 5), pady=5, sticky="w")
        self.combo_seccio = ttk.Combobox(frame_form_pauta, values=["Pantalles", "Mecànica", "Ajust", "Qualitat"], state="readonly", width=15)
        self.combo_seccio.set("Pantalles")
        self.combo_seccio.grid(row=0, column=3, padx=5, pady=5, sticky="w")

        frame_filtres = ttk.LabelFrame(frame_form_pauta, text=f" {txt('filtres_pauta')} ", padding=8)
        frame_filtres.grid(row=1, column=0, columnspan=4, pady=10, sticky="ew")

        self.entrades_filtres = []
        self.combos_operadors = []

        ttk.Label(frame_filtres, text=f"{txt('filtre')} 1:").grid(row=0, column=0, padx=5, pady=2, sticky="w")
        e1 = ttk.Entry(frame_filtres, width=25)
        e1.grid(row=0, column=1, padx=5, pady=2, sticky="w")
        self.entrades_filtres.append(e1)

        for i in range(2, 6):
            ttk.Label(frame_filtres, text=f"{txt('filtre')} {i}:").grid(row=i-1, column=0, padx=5, pady=2, sticky="w")
            c_op = ttk.Combobox(frame_filtres, values=["Y", "O"], state="readonly", width=4)
            c_op.set("Y")
            c_op.grid(row=i-1, column=1, padx=5, pady=2, sticky="w")
            self.combos_operadors.append(c_op)

            e = ttk.Entry(frame_filtres, width=25)
            e.grid(row=i-1, column=2, padx=5, pady=2, sticky="w")
            self.entrades_filtres.append(e)

        btn_guardar_pauta = ttk.Button(frame_form_pauta, text=txt("guardar_pauta"), command=self.guardar_pauta)
        btn_guardar_pauta.grid(row=2, column=1, padx=5, pady=10, sticky="w")

        frame_taula_pautas = ttk.LabelFrame(self.p_pautes, text=f" {txt('pautes_definides')} ", padding=5)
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
            text=txt("tornar_principal"), 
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
            messagebox.showwarning(txt("alerta"), txt("msg_fill_est_eng"))
            return

        dada = {"estructura": est, "descripcio": desc, "enginyer": eng}
        DADES["estructures"].append(dada)
        desar_dades()

        self.entry_estructura.delete(0, tk.END)
        self.entry_descripcio.delete(0, tk.END)
        self.carregar_taula_estructures()
        messagebox.showinfo(txt("exit"), f"{txt('msg_est_ok')}")

    def guardar_pauta(self):
        codi = self.entry_codi_pauta.get().strip()
        seccio = self.combo_seccio.get()

        if not codi:
            messagebox.showwarning(txt("alerta"), "Introdueix el codi de la pauta.")
            return

        filtres = []
        txt1 = self.entrades_filtres[0].get().strip()
        if txt1:
            filtres.append({"op": None, "val": txt1})

        for idx in range(1, 5):
            txt_val = self.entrades_filtres[idx].get().strip()
            op = self.combos_operadors[idx-1].get()
            if txt_val:
                filtres.append({"op": op, "val": txt_val})

        dada = {"codi": codi, "seccio": seccio, "filtres": filtres}
        DADES["pautes_produccio"].append(dada)
        desar_dades()

        self.entry_codi_pauta.delete(0, tk.END)
        for e in self.entrades_filtres:
            e.delete(0, tk.END)

        self.carregar_taula_pautes()
        messagebox.showinfo(txt("exit"), txt("msg_pauta_ok"))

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

        self.index_edicio = None 

        self.top = tk.Toplevel()
        self.top.title(txt("btn_produccio"))
        aplicar_format_panoramic(self.top)
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        self.notebook = ttk.Notebook(self.top)
        self.notebook.pack(fill="both", expand=True, padx=10, pady=10)

        # PESTANYA PANTALLES
        self.pestanya_pantalles = ttk.Frame(self.notebook)
        self.notebook.add(self.pestanya_pantalles, text="Pantalles")

        frame_form = ttk.LabelFrame(self.pestanya_pantalles, text=f" {txt('estructura')} ", padding=10)
        frame_form.pack(fill="x", padx=10, pady=5)

        # Fila 0: Estructura + Descripció
        ttk.Label(frame_form, text=txt("estructura")).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.combo_estructures = ttk.Combobox(frame_form, width=22)
        self.combo_estructures.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.combo_estructures.bind("<KeyRelease>", self.filtrar_desplegable_estructures)
        self.combo_estructures.bind("<<ComboboxSelected>>", self.al_seleccionar_estructura)

        ttk.Label(frame_form, text=txt("descripcio")).grid(row=0, column=2, padx=(15, 5), pady=5, sticky="w")
        self.lbl_descripcio_val = ttk.Label(frame_form, text="-", font=("Helvetica", 10, "italic"))
        self.lbl_descripcio_val.grid(row=0, column=3, columnspan=3, padx=5, pady=5, sticky="w")

        # Fila 1: Operari + Enginyer
        ttk.Label(frame_form, text=txt("operari")).grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.combo_operari = ttk.Combobox(frame_form, width=18)
        self.combo_operari.grid(row=1, column=1, padx=5, pady=5, sticky="w")
        self.combo_operari.bind("<KeyRelease>", self.filtrar_operaris)
        self.actualitzar_llista_operaris()
        self.combo_operari.set("")

        ttk.Label(frame_form, text=txt("enginyer")).grid(row=1, column=2, padx=(15, 5), pady=5, sticky="w")
        self.lbl_enginyer_val = ttk.Label(frame_form, text="-", font=("Helvetica", 10, "bold"))
        self.lbl_enginyer_val.grid(row=1, column=3, padx=5, pady=5, sticky="w")

        # Fila 2: SN + Codi Controladora Video
        ttk.Label(frame_form, text=txt("sn")).grid(row=2, column=0, padx=5, pady=5, sticky="w")
        vcmd_sn = (self.top.register(self.validar_sn), '%P')
        self.entry_sn = ttk.Entry(frame_form, width=12, validate="key", validatecommand=vcmd_sn)
        self.entry_sn.grid(row=2, column=1, padx=5, pady=5, sticky="w")

        ttk.Label(frame_form, text=txt("ctrl_video")).grid(row=2, column=2, padx=(15, 5), pady=5, sticky="w")
        self.entry_ctrl_video = ttk.Entry(frame_form)
        self.entry_ctrl_video.grid(row=2, column=3, columnspan=3, padx=5, pady=5, sticky="ew")
        frame_form.columnconfigure(3, weight=1)

        # --- SECCIÓ DIVIDIDA AL 50% / 50% (PAUTES APLICABLES I COMENTARIS) ---
        frame_inferior_dividir = ttk.Frame(self.pestanya_pantalles)
        frame_inferior_dividir.pack(fill="x", padx=10, pady=5)
        
        frame_inferior_dividir.columnconfigure(0, weight=1, uniform="meitat_prod")
        frame_inferior_dividir.columnconfigure(1, weight=1, uniform="meitat_prod")

        # MEITAT ESQUERRA: PAUTES DE PRODUCCIÓ APLICABLES
        frame_pautes_vinc = ttk.LabelFrame(frame_inferior_dividir, text=f" {txt('pautes_aplicables')} ", padding=5)
        frame_pautes_vinc.grid(row=0, column=0, sticky="nsew", padx=(0, 5))

        self.taula_pautes_vinculades = ttk.Treeview(frame_pautes_vinc, columns=("Codi",), show="headings", height=4)
        self.taula_pautes_vinculades.heading("Codi", text="Codi Pauta")
        self.taula_pautes_vinculades.column("Codi", width=200, anchor="center")
        self.taula_pautes_vinculades.pack(fill="both", expand=True)
        self.taula_pautes_vinculades.bind("<Double-1>", self.obrir_arxiu_pauta)

        # MEITAT DRETA: COMENTARIS
        frame_comentaris = ttk.LabelFrame(frame_inferior_dividir, text=f" {txt('seccio_comentaris')} ", padding=5)
        frame_comentaris.grid(row=0, column=1, sticky="nsew", padx=(5, 0))

        frame_input_com = ttk.Frame(frame_comentaris)
        frame_input_com.pack(fill="x", pady=2)

        self.txt_nou_comentari = tk.Text(frame_input_com, height=2, width=25, font=("Helvetica", 9))
        self.txt_nou_comentari.pack(side="left", fill="x", expand=True, padx=2)

        btn_guardar_com = ttk.Button(frame_input_com, text="➕", width=3, command=self.guardar_comentari)
        btn_guardar_com.pack(side="right", padx=2)

        self.taula_comentaris = ttk.Treeview(frame_comentaris, columns=("Hora", "Text"), show="headings", height=2)
        self.taula_comentaris.heading("Hora", text=txt("hora_dia"))
        self.taula_comentaris.heading("Text", text=txt("lbl_comentari").replace(":", ""))
        self.taula_comentaris.column("Hora", width=100, anchor="center")
        self.taula_comentaris.column("Text", width=180, anchor="w")
        self.taula_comentaris.pack(fill="both", expand=True, pady=(2, 0))

        # BOTÓ REGISTRE, BUSCAR, EDITAR I ELIMINAR
        frame_reg = ttk.Frame(self.pestanya_pantalles, padding=5)
        frame_reg.pack(fill="x", padx=10, pady=5)

        self.btn_afegir = ttk.Button(frame_reg, text=txt("afegir_registre"), command=self.afegir_registre)
        self.btn_afegir.pack(side="left", padx=5)

        ttk.Label(frame_reg, text=txt("buscar_sn")).pack(side="left", padx=(15, 5))
        self.entry_cerca_sn = ttk.Entry(frame_reg, width=12)
        self.entry_cerca_sn.pack(side="left", padx=5)
        self.entry_cerca_sn.bind("<KeyRelease>", self.filtrar_registres_per_sn)

        # BOTÓ EDITAR REGISTRE
        self.btn_editar = ttk.Button(frame_reg, text=txt("btn_editar"), command=self.carregar_per_editar)
        self.btn_editar.pack(side="left", padx=5)

        # BOTÓ ELIMINAR REGISTRE
        self.btn_eliminar = ttk.Button(frame_reg, text=txt("btn_eliminar"), command=self.eliminar_registre)
        self.btn_eliminar.pack(side="left", padx=5)

        # TAULA DE REGISTRES
        frame_taula = ttk.Frame(self.pestanya_pantalles, padding=5)
        frame_taula.pack(fill="both", expand=True)

        columnes = (txt("hora_dia"), txt("sn").replace(":", ""), txt("estructura").replace(":", ""), txt("descripcio").replace(":", ""), txt("operari").replace(":", ""), txt("enginyer").replace(":", ""))
        self.taula = ttk.Treeview(frame_taula, columns=columnes, show="headings", height=4)
        
        for col in columnes:
            self.taula.heading(col, text=col)

        self.taula.column(columnes[0], width=140, anchor="center")
        self.taula.column(columnes[1], width=100, anchor="center")
        self.taula.column(columnes[2], width=120, anchor="center")
        self.taula.column(columnes[3], width=250, anchor="w")
        self.taula.column(columnes[4], width=120, anchor="center")
        self.taula.column(columnes[5], width=120, anchor="center")
        self.taula.pack(fill="both", expand=True)
        
        self.llista_estructures_totals = []
        self.actualitzar_desplegable()
        self.carregar_registres()
        self.carregar_taula_comentaris()

        self.notebook.add(ttk.Frame(self.notebook), text="Mecànica")
        self.notebook.add(ttk.Frame(self.notebook), text="Equips Extres")
        self.notebook.add(ttk.Frame(self.notebook), text="Ajust")

        btn_tornar = tk.Button(
            self.top, 
            text=txt("tornar_principal"), 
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
            messagebox.showwarning("Arxiu no trobat", f"No s'ha trobat cap arxiu anomenat '{codi_pauta}' a:\n{CARPETA_PAUTES}")

    def guardar_comentari(self):
        text_com = self.txt_nou_comentari.get("1.0", tk.END).strip()
        if not text_com:
            messagebox.showwarning(txt("alerta"), txt("msg_comentari_buit"))
            return

        hora_dia = datetime.now().strftime("%d/%m/%Y %H:%M:%S")
        DADES["comentaris"].append({"hora_dia": hora_dia, "text": text_com})
        desar_dades()

        self.txt_nou_comentari.delete("1.0", tk.END)
        self.carregar_taula_comentaris()
        messagebox.showinfo(txt("exit"), txt("msg_comentari_ok"))

    def carregar_taula_comentaris(self):
        for item in self.taula_comentaris.get_children():
            self.taula_comentaris.delete(item)
        for c in DADES.get("comentaris", []):
            self.taula_comentaris.insert("", "end", values=(c.get("hora_dia", "-"), c.get("text", "-")))

    def afegir_registre(self):
        est = self.combo_estructures.get().strip()
        sn = self.entry_sn.get().strip()
        operari = self.combo_operari.get().strip()

        if not est:
            messagebox.showwarning(txt("alerta"), txt("msg_select_est"))
            return

        if not operari:
            messagebox.showwarning(txt("alerta"), txt("msg_select_op"))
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
        self.netejar_formulari()
        messagebox.showinfo(txt("exit"), txt("msg_reg_ok"))

    def carregar_per_editar(self):
        seleccio = self.taula.selection()
        if not seleccio:
            messagebox.showwarning(txt("alerta"), txt("msg_select_edit"))
            return

        item_id = seleccio[0]
        valors = self.taula.item(item_id, "values")
        
        hora_dia_sel = valors[0]
        sn_sel = valors[1]

        self.index_edicio = None
        for i, r in enumerate(DADES["registres_pantalles"]):
            h_r = r.get("hora_dia", r.get("hora", "-"))
            if h_r == hora_dia_sel and str(r.get("sn", "")) == sn_sel:
                self.index_edicio = i
                break

        if self.index_edicio is None:
            messagebox.showerror("Error", "No s'ha pogut localitzar el registre.")
            return

        registre = DADES["registres_pantalles"][self.index_edicio]

        self.combo_estructures.set(registre.get("estructura", ""))
        self.al_seleccionar_estructura()
        self.combo_operari.set(registre.get("operari", ""))
        
        self.entry_sn.delete(0, tk.END)
        self.entry_sn.insert(0, registre.get("sn", ""))

        self.entry_ctrl_video.delete(0, tk.END)
        self.entry_ctrl_video.insert(0, registre.get("ctrl_video", ""))

        self.btn_afegir.config(text=txt("btn_guardar_canvis"), command=self.guardar_modificacio)

    def guardar_modificacio(self):
        if self.index_edicio is None:
            return

        est = self.combo_estructures.get().strip()
        sn = self.entry_sn.get().strip()
        operari = self.combo_operari.get().strip()

        if not est:
            messagebox.showwarning(txt("alerta"), txt("msg_select_est"))
            return

        if not operari:
            messagebox.showwarning(txt("alerta"), txt("msg_select_op"))
            return

        desc = self.lbl_descripcio_val.cget("text")
        eng = self.lbl_enginyer_val.cget("text")

        hora_original = DADES["registres_pantalles"][self.index_edicio].get("hora_dia", datetime.now().strftime("%d/%m/%Y %H:%M:%S"))

        DADES["registres_pantalles"][self.index_edicio] = {
            "hora_dia": hora_original,
            "sn": sn,
            "estructura": est,
            "descripcio": desc if desc != "-" else "",
            "operari": operari,
            "enginyer": eng if eng != "-" else "",
            "ctrl_video": self.entry_ctrl_video.get().strip()
        }

        desar_dades()
        self.carregar_registres()
        self.netejar_formulari()

        self.index_edicio = None
        self.btn_afegir.config(text=txt("afegir_registre"), command=self.afegir_registre)
        
        messagebox.showinfo(txt("exit"), txt("msg_edit_ok"))

    def eliminar_registre(self):
        seleccio = self.taula.selection()
        if not seleccio:
            messagebox.showwarning(txt("alerta"), txt("msg_select_edit"))
            return

        item_id = seleccio[0]
        valors = self.taula.item(item_id, "values")
        hora_dia_sel = valors[0]
        sn_sel = valors[1]

        index_eliminar = None
        for i, r in enumerate(DADES["registres_pantalles"]):
            h_r = r.get("hora_dia", r.get("hora", "-"))
            if h_r == hora_dia_sel and str(r.get("sn", "")) == sn_sel:
                index_eliminar = i
                break

        if index_eliminar is not None:
            confirmacio = messagebox.askyesno(txt("confirmar_eliminar"), txt("msg_confirm_del"))
            if confirmacio:
                DADES["registres_pantalles"].pop(index_eliminar)
                desar_dades()
                self.carregar_registres()
                messagebox.showinfo(txt("exit"), txt("msg_del_ok"))

    def netejar_formulari(self):
        self.entry_sn.delete(0, tk.END)
        self.entry_ctrl_video.delete(0, tk.END)
        self.combo_estructures.set("")
        self.combo_operari.set("")
        self.lbl_descripcio_val.config(text="-")
        self.lbl_enginyer_val.config(text="-")
        for item in self.taula_pautes_vinculades.get_children():
            self.taula_pautes_vinculades.delete(item)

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
            filtrats = [r for r in DADES["registres_pantalles"] if text_cerca in str(r.get("sn", "")).lower()]
            self.carregar_registres(filtres=filtrats)

    def tornar_principal(self):
        self.top.destroy()
        self.parent_root.deiconify()


class FinestraQualitat:
    def __init__(self, parent_root):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title(txt("qualitat_titol"))
        aplicar_format_panoramic(self.top)
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        titol = tk.Label(self.top, text=txt("qualitat_titol"), font=("Helvetica", 14, "bold"))
        titol.pack(pady=15)

        frame_box = ttk.LabelFrame(self.top, text=f" {txt('consulta_sn')} ", padding=15)
        frame_box.pack(fill="both", expand=True, padx=20, pady=10)

        ttk.Label(frame_box, text=txt("num_serie"), font=("Helvetica", 11, "bold")).grid(row=0, column=0, padx=5, pady=10, sticky="w")
        self.entry_sn = ttk.Entry(frame_box, width=20, font=("Helvetica", 11))
        self.entry_sn.grid(row=0, column=1, padx=5, pady=10, sticky="w")
        self.entry_sn.bind("<KeyRelease>", self.cercar_per_sn)

        btn_cercar = ttk.Button(frame_box, text=txt("cercar"), command=self.cercar_per_sn)
        btn_cercar.grid(row=0, column=2, padx=10, pady=10, sticky="w")

        ttk.Label(frame_box, text=txt("estructura")).grid(row=1, column=0, padx=5, pady=8, sticky="w")
        self.lbl_estructura_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "bold"), foreground="#1565c0")
        self.lbl_estructura_val.grid(row=1, column=1, padx=5, pady=8, sticky="w")

        ttk.Label(frame_box, text=txt("descripcio")).grid(row=1, column=2, padx=(15, 5), pady=8, sticky="w")
        self.lbl_descripcio_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "italic"))
        self.lbl_descripcio_val.grid(row=1, column=3, padx=5, pady=8, sticky="w")

        ttk.Label(frame_box, text=txt("enginyer")).grid(row=2, column=0, padx=5, pady=8, sticky="w")
        self.lbl_enginyer_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "bold"))
        self.lbl_enginyer_val.grid(row=2, column=1, columnspan=3, padx=5, pady=8, sticky="w")

        ttk.Label(frame_box, text=txt("pantalles_operari")).grid(row=3, column=0, padx=5, pady=8, sticky="w")
        self.lbl_operari_val = ttk.Label(frame_box, text="-", font=("Helvetica", 10, "bold"), foreground="#2e7d32")
        self.lbl_operari_val.grid(row=3, column=1, columnspan=3, padx=5, pady=8, sticky="w")

        btn_tornar = tk.Button(
            self.top, 
            text=txt("tornar_principal"), 
            bg="#546e7a", fg="white", font=("Helvetica", 10, "bold"),
            command=self.tornar_principal
        )
        btn_tornar.pack(anchor="w", padx=20, pady=15)

    def cercar_per_sn(self, event=None):
        sn_cercat = self.entry_sn.get().strip()

        if not sn_cercat:
            self.netejar_camps()
            return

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
            self.lbl_estructura_val.config(text=txt("no_trobat"))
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
    def __init__(self, parent_root, callback_canvi_idioma):
        self.parent_root = parent_root
        self.callback_canvi_idioma = callback_canvi_idioma
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title(txt("btn_configuracio"))
        aplicar_format_panoramic(self.top)
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        titol = tk.Label(self.top, text=txt("gestio_personal"), font=("Helvetica", 14, "bold"))
        titol.pack(pady=15)

        # SECCIÓ SELECCIÓ D'IDIOMA
        frame_lang = ttk.LabelFrame(self.top, text=f" {txt('idioma')} ", padding=10)
        frame_lang.pack(fill="x", padx=20, pady=5)

        btn_cat = tk.Button(frame_lang, text="CAT 🐱", font=("Helvetica", 10, "bold"), width=8, bg="#e0e0e0", command=lambda: self.canviar_idioma("CAT"))
        btn_cat.pack(side="left", padx=10, pady=5)

        btn_esp = tk.Button(frame_lang, text="ESP 🇪🇸", font=("Helvetica", 10, "bold"), width=8, bg="#e0e0e0", command=lambda: self.canviar_idioma("ESP"))
        btn_esp.pack(side="left", padx=10, pady=5)

        btn_eng = tk.Button(frame_lang, text="ENG 🇬🇧", font=("Helvetica", 10, "bold"), width=8, bg="#e0e0e0", command=lambda: self.canviar_idioma("ENG"))
        btn_eng.pack(side="left", padx=10, pady=5)

        # SECCIÓ OPERARIS
        frame_op = ttk.LabelFrame(self.top, text=f" {txt('gestio_operaris')} ", padding=15)
        frame_op.pack(fill="x", padx=20, pady=10)

        ttk.Label(frame_op, text=txt("operari")).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.combo_operaris = ttk.Combobox(frame_op, width=20)
        self.combo_operaris.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.combo_operaris.bind("<KeyRelease>", self.filtrar_operaris)

        btn_eliminar_op = tk.Button(frame_op, text="-", bg="#e53935", fg="white", font=("Helvetica", 11, "bold"), width=3, command=self.eliminar_operari)
        btn_eliminar_op.grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(frame_op, text=txt("entra_nou_operari")).grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_nou_op = ttk.Entry(frame_op, width=20)
        self.entry_nou_op.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        btn_afegir_op = tk.Button(frame_op, text="+", bg="#4caf50", fg="white", font=("Helvetica", 11, "bold"), width=3, command=self.afegir_operari)
        btn_afegir_op.grid(row=1, column=2, padx=5, pady=5)

        # SECCIÓ ENGINYERS
        frame_eng = ttk.LabelFrame(self.top, text=f" {txt('gestio_enginyers')} ", padding=15)
        frame_eng.pack(fill="x", padx=20, pady=10)

        ttk.Label(frame_eng, text=txt("enginyer")).grid(row=0, column=0, padx=5, pady=5, sticky="w")
        self.combo_enginyers = ttk.Combobox(frame_eng, width=20)
        self.combo_enginyers.grid(row=0, column=1, padx=5, pady=5, sticky="w")
        self.combo_enginyers.bind("<KeyRelease>", self.filtrar_enginyers)

        btn_eliminar_eng = tk.Button(frame_eng, text="-", bg="#e53935", fg="white", font=("Helvetica", 11, "bold"), width=3, command=self.eliminar_enginyer)
        btn_eliminar_eng.grid(row=0, column=2, padx=5, pady=5)

        ttk.Label(frame_eng, text=txt("entra_nou_enginyer")).grid(row=1, column=0, padx=5, pady=5, sticky="w")
        self.entry_nou_eng = ttk.Entry(frame_eng, width=20)
        self.entry_nou_eng.grid(row=1, column=1, padx=5, pady=5, sticky="w")

        btn_afegir_eng = tk.Button(frame_eng, text="+", bg="#4caf50", fg="white", font=("Helvetica", 11, "bold"), width=3, command=self.afegir_enginyer)
        btn_afegir_eng.grid(row=1, column=2, padx=5, pady=5)

        self.carregar_operaris()
        self.carregar_enginyers()

        btn_tornar = tk.Button(
            self.top, 
            text=txt("tornar_principal"), 
            bg="#546e7a", fg="white", font=("Helvetica", 10, "bold"),
            command=self.tornar_principal
        )
        btn_tornar.pack(anchor="w", padx=20, pady=15)

    def canviar_idioma(self, nou_idioma):
        DADES["idioma"] = nou_idioma
        desar_dades()
        self.callback_canvi_idioma()
        self.tornar_principal()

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
            messagebox.showwarning(txt("camp_buit"), "Si us plau, escriu el nom del nou operari.")
            return
        if nom in DADES["operaris"]:
            messagebox.showinfo(txt("duplicat"), "Aquest operari ja està registrat.")
            return

        DADES["operaris"].append(nom)
        desar_dades()
        self.entry_nou_op.delete(0, tk.END)
        self.carregar_operaris()
        self.combo_operaris.set(nom)
        messagebox.showinfo(txt("exit"), f"Operari '{nom}' afegit!")

    def eliminar_operari(self):
        op_seleccionat = self.combo_operaris.get().strip()
        if not op_seleccionat or op_seleccionat not in DADES["operaris"]:
            messagebox.showwarning(txt("alerta"), "Selecciona un operari vàlid per eliminar.")
            return

        confirmacio = messagebox.askyesno(txt("confirmar_eliminar"), f"Vols eliminar l'operari '{op_seleccionat}'?")
        if confirmacio:
            DADES["operaris"].remove(op_seleccionat)
            desar_dades()
            self.carregar_operaris()
            messagebox.showinfo(txt("operacio_realitzada"), f"L'operari '{op_seleccionat}' s'ha eliminat!")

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
            messagebox.showwarning(txt("camp_buit"), "Si us plau, escriu el nom del nou enginyer.")
            return
        if nom in DADES["enginyers"]:
            messagebox.showinfo(txt("duplicat"), "Aquest enginyer ja està registrat.")
            return

        DADES["enginyers"].append(nom)
        desar_dades()
        self.entry_nou_eng.delete(0, tk.END)
        self.carregar_enginyers()
        self.combo_enginyers.set(nom)
        messagebox.showinfo(txt("exit"), f"Enginyer '{nom}' afegit!")

    def eliminar_enginyer(self):
        eng_seleccionat = self.combo_enginyers.get().strip()
        if not eng_seleccionat or eng_seleccionat not in DADES["enginyers"]:
            messagebox.showwarning(txt("alerta"), "Selecciona un enginyer vàlid per eliminar.")
            return

        confirmacio = messagebox.askyesno(txt("confirmar_eliminar"), f"Vols eliminar l'enginyer '{eng_seleccionat}'?")
        if confirmacio:
            DADES["enginyers"].remove(eng_seleccionat)
            desar_dades()
            self.carregar_enginyers()
            messagebox.showinfo(txt("operacio_realitzada"), f"L'enginyer '{eng_seleccionat}' s'ha eliminat!")

    def tornar_principal(self):
        self.top.destroy()
        self.parent_root.deiconify()


class FinestraGenerica:
    def __init__(self, parent_root, titol_pantalla):
        self.parent_root = parent_root
        self.parent_root.withdraw()

        self.top = tk.Toplevel()
        self.top.title(f"Mòdul de {titol_pantalla}")
        aplicar_format_panoramic(self.top)
        self.top.protocol("WM_DELETE_WINDOW", self.tornar_principal)

        lbl = tk.Label(self.top, text=f"Pantalla de {titol_pantalla}", font=("Helvetica", 16, "bold"))
        lbl.pack(expand=True)

        btn_tornar = tk.Button(
            self.top, 
            text=txt("tornar_principal"), 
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
        self.root.title(txt("titol_principal"))
        aplicar_format_panoramic(self.root)
        self.root.configure(bg="#ffffff")

        self.frame_top = tk.Frame(root, bg="#ffffff")
        self.frame_top.pack(fill="x", padx=15, pady=15)

        if os.path.exists(RUTA_LOGO):
            try:
                img_original = Image.open(RUTA_LOGO)
                base_width = 120
                w_percent = (base_width / float(img_original.size[0]))
                h_size = int((float(img_original.size[1]) * float(w_percent)))
                img_resized = img_original.resize((base_width, h_size), Image.Resampling.LANCZOS)
                
                self.logo_img = ImageTk.PhotoImage(img_resized)
                lbl_logo = tk.Label(self.frame_top, image=self.logo_img, bg="#ffffff")
                lbl_logo.pack(side="left", anchor="nw")
            except Exception as e:
                print(f"Error en carregar la imatge del logo: {e}")

        self.titol = tk.Label(
            self.frame_top, 
            text=txt("titol_principal"), 
            font=("Helvetica", 16, "bold"),
            bg="#ffffff",
            fg="#1a252c"
        )
        self.titol.pack(side="left", expand=True, pady=10)

        self.frame_botons = tk.Frame(root, bg="#ffffff")
        self.frame_botons.pack(expand=True, pady=10)

        self.estil_boto_quadrat = {
            "font": ("Helvetica", 11, "bold"),
            "bg": "#e0e0e0",
            "fg": "#000000",
            "activebackground": "#d6d6d6",
            "activeforeground": "#000000",
            "width": 18,
            "height": 4,
            "bd": 1,
            "relief": "solid",
            "cursor": "hand2"
        }

        self.crear_botons()

    def crear_botons(self):
        for widget in self.frame_botons.winfo_children():
            widget.destroy()

        self.titol.config(text=txt("titol_principal"))

        tk.Button(self.frame_botons, text=txt("btn_produccio"), command=self.obrir_produccio, **self.estil_boto_quadrat).grid(row=0, column=0, padx=20, pady=10)
        tk.Button(self.frame_botons, text=txt("btn_qualitat"), command=self.obrir_qualitat, **self.estil_boto_quadrat).grid(row=0, column=1, padx=20, pady=10)
        tk.Button(self.frame_botons, text=txt("btn_enginyeria"), command=self.obrir_enginyeria, **self.estil_boto_quadrat).grid(row=1, column=0, padx=20, pady=10)
        tk.Button(self.frame_botons, text=txt("btn_sat"), command=self.obrir_sat, **self.estil_boto_quadrat).grid(row=1, column=1, padx=20, pady=10)
        tk.Button(self.frame_botons, text=txt("btn_configuracio"), command=self.obrir_configuracio, **self.estil_boto_quadrat).grid(row=2, column=0, columnspan=2, padx=20, pady=10)

    def actualitzar_textos_interficie(self):
        self.root.title(txt("titol_principal"))
        self.crear_botons()

    def obrir_produccio(self):
        FinestraProduccio(self.root)

    def obrir_enginyeria(self):
        FinestraEnginyeria(self.root)

    def obrir_qualitat(self):
        FinestraQualitat(self.root)

    def obrir_sat(self):
        FinestraGenerica(self.root, "SAT")

    def obrir_configuracio(self):
        FinestraConfiguracio(self.root, callback_canvi_idioma=self.actualitzar_textos_interficie)

if __name__ == "__main__":
    root = tk.Tk()
    app = AplicacioPrincipal(root)
    root.mainloop()