importer = True

from os import system # CMD !!!

while importer:

    try:

        import customtkinter as ctk
        import pandas as pd
        from sqlalchemy import create_engine, text
        from tkinter import messagebox, ttk
        from datetime import datetime
    
    except ModuleNotFoundError:

        system("pip install customtkinter pandas sqlalchemy mysql-connector-python")

    else:

        importer = False

DB_URL = "mysql+mysqlconnector://h100933_ws:webserverGITS@web15.wh20.easyname.systems:3307/h100933_webserver"
engine = create_engine(DB_URL)

class RoomDialog(ctk.CTkToplevel):
    def __init__(self, parent, callback):
        super().__init__(parent)
        self.title("Raum Details")
        self.geometry("300x200")
        self.callback = callback
        self.grab_set()  # Fenster modal machen

        ctk.CTkLabel(self, text="Zone:").pack(pady=(10,0))
        self.ent_z = ctk.CTkEntry(self)
        self.ent_z.pack(pady=5)
        
        ctk.CTkLabel(self, text="Raumname:").pack(pady=(5,0))
        self.ent_r = ctk.CTkEntry(self)
        self.ent_r.pack(pady=5)

        ctk.CTkButton(self, text="Speichern", command=self.send_data).pack(pady=10)

    def send_data(self):
        self.callback(self.ent_z.get(), self.ent_r.get())
        self.destroy()

class UltimateRenovationManager(ctk.CTk):
    def __init__(self):
        super().__init__()
        self.title("RenovationMaster - Grafik & Dialog")
        self.geometry("1366x768")
        ctk.set_appearance_mode("dark")

        self.draw_start_x = self.draw_start_y = None
        self.temp_rect = None
        self.full_data_df = pd.DataFrame()

        # Layout
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # --- SIDEBAR ---
        self.sidebar = ctk.CTkFrame(self, width=200)
        self.sidebar.grid(row=0, column=0, sticky="nsew", padx=10, pady=10)
        ctk.CTkLabel(self.sidebar, text="RenovationMaster", font=("Arial", 18, "bold")).pack(pady=20)
        ctk.CTkButton(self.sidebar, text="APP ZURÜCKSETZEN", fg_color="#700", command=self.reset_database).pack(side="bottom", pady=20, padx=20)

        # --- TABS ---
        self.tabs = ctk.CTkTabview(self)
        self.tabs.grid(row=0, column=1, sticky="nsew", padx=10, pady=10)
        self.tab_draw = self.tabs.add("🎨 Grafik-Editor")
        self.tab_crud = self.tabs.add("📋 Manager")
        
        self.setup_canvas_tab()
        self.setup_crud_tab()
        self.refresh_all()

    def setup_canvas_tab(self):
        lbl = ctk.CTkLabel(self.tab_draw, text="Ziehen Sie mit der Maus einen Bereich auf, um einen Raum zu erstellen.")
        lbl.pack(pady=5)
        self.canvas = ctk.CTkCanvas(self.tab_draw, bg="#1e1e1e", highlightthickness=0)
        self.canvas.pack(fill="both", expand=True, padx=10, pady=10)
        
        self.canvas.bind("<ButtonPress-1>", self.on_press)
        self.canvas.bind("<B1-Motion>", self.on_move)
        self.canvas.bind("<ButtonRelease-1>", self.on_release)

    def setup_crud_tab(self):
        f_top = ctk.CTkFrame(self.tab_crud)
        f_top.pack(fill="x", padx=10, pady=10)
        self.ent_search = ctk.CTkEntry(f_top, placeholder_text="Suche...", width=400)
        self.ent_search.pack(side="left", padx=10)
        self.ent_search.bind("<KeyRelease>", self.filter_data)
        self.lbl_sum = ctk.CTkLabel(f_top, text="Summe: 0.00 €", font=("Arial", 16, "bold"))
        self.lbl_sum.pack(side="right", padx=20)

        f_input = ctk.CTkFrame(self.tab_crud)
        f_input.pack(fill="x", padx=10, pady=5)
        self.cb_room = ctk.CTkComboBox(f_input, values=["Raum wählen"])
        self.cb_room.grid(row=0, column=0, padx=5, pady=10)
        self.ent_el_name = ctk.CTkEntry(f_input, placeholder_text="Element")
        self.ent_el_name.grid(row=0, column=1, padx=5)
        self.ent_qty = ctk.CTkEntry(f_input, placeholder_text="Menge", width=80)
        self.ent_qty.grid(row=0, column=2, padx=5)
        self.ent_price = ctk.CTkEntry(f_input, placeholder_text="Preis", width=80)
        self.ent_price.grid(row=0, column=3, padx=5)
        ctk.CTkButton(f_input, text="Hinzufügen", command=self.save_element).grid(row=0, column=4, padx=5)

        self.tree = ttk.Treeview(self.tab_crud, columns=("ID", "Zone", "Raum", "Element", "Menge", "Gesamt"), show="headings")
        for col in self.tree["columns"]: self.tree.heading(col, text=col)
        self.tree.pack(fill="both", expand=True, padx=10, pady=5)
        ctk.CTkButton(self.tab_crud, text="Löschen", fg_color="red", command=self.delete_element).pack(pady=5)

    # --- GRAFIK LOGIK ---
    def on_press(self, event):
        self.draw_start_x = event.x
        self.draw_start_y = event.y
        self.temp_rect = self.canvas.create_rectangle(event.x, event.y, event.x, event.y, outline="cyan")

    def on_move(self, event):
        self.canvas.coords(self.temp_rect, self.draw_start_x, self.draw_start_y, event.x, event.y)

    def on_release(self, event):
        coords = f"{self.draw_start_x},{self.draw_start_y},{event.x},{event.y}"
        # Öffne Dialog und übergebe die Koordinaten
        RoomDialog(self, lambda z, r: self.save_structure(z, r, coords))

    def save_structure(self, zone, raum, coords):
        if not zone or not raum: return
        df = pd.DataFrame([{"zone": zone, "raum": raum, "coords": coords}])
        df.to_sql('stamm_struktur', con=engine, if_exists='append', index=False)
        self.write_log(f"Raum {raum} angelegt.")
        self.refresh_all()

    # --- DATEN LOGIK ---
    def refresh_all(self):
        try:
            struct = pd.read_sql("SELECT * FROM stamm_struktur", con=engine)
            self.cb_room.configure(values=struct['raum'].tolist() if not struct.empty else ["Keine Räume"])
            
            self.canvas.delete("all")
            for _, r in struct.iterrows():
                c = [int(x) for x in r['coords'].split(',')]
                self.canvas.create_rectangle(c[0], c[1], c[2], c[3], outline="cyan", width=2, fill="#333")
                self.canvas.create_text(c[0]+5, c[1]+5, text=r['raum'], fill="white", anchor="nw")

            self.full_data_df = pd.read_sql("SELECT id, zone, raum, bezeichnung, menge, summe FROM umbau_elemente", con=engine)
            self.update_tree(self.full_data_df)
        except Exception as e: print(f"Refresh Error: {e}")

    def save_element(self):
        try:
            r_name = self.cb_room.get()
            with engine.connect() as conn:
                z_name = conn.execute(text("SELECT zone FROM stamm_struktur WHERE raum = :r"), {"r": r_name}).scalar()
            
            qty = float(self.ent_qty.get() or 0)
            price = float(self.ent_price.get() or 0)
            df = pd.DataFrame([{"zone": str(z_name), "raum": r_name, "bezeichnung": self.ent_el_name.get(), "menge": qty, "preis": price, "summe": qty*price}])
            df.to_sql('umbau_elemente', con=engine, if_exists='append', index=False)
            self.refresh_all()
        except Exception as e: messagebox.showerror("Fehler", str(e))

    def delete_element(self):
        sel = self.tree.selection()
        if not sel: return
        item_id = self.tree.item(sel)['values'][0]
        with engine.connect() as conn:
            conn.execute(text("DELETE FROM umbau_elemente WHERE id = :id"), {"id": item_id})
            conn.commit()
        self.refresh_all()

    def update_tree(self, df):
        for i in self.tree.get_children(): self.tree.delete(i)
        total = 0
        for _, r in df.iterrows():
            self.tree.insert("", "end", values=(r['id'], r['zone'], r['raum'], r['bezeichnung'], r['menge'], f"{r['summe']:.2f} €"))
            total += r['summe']
        self.lbl_sum.configure(text=f"Summe: {total:,.2f} €")

    def filter_data(self, event=None):
        search = self.ent_search.get().lower()
        if self.full_data_df.empty: return
        mask = self.full_data_df.apply(lambda row: row.astype(str).str.contains(search, case=False).any(), axis=1)
        self.update_tree(self.full_data_df[mask])

    def write_log(self, msg):
        try:
            log_df = pd.DataFrame([{"zeitpunkt": datetime.now(), "nachricht": msg}])
            log_df.to_sql('app_log', con=engine, if_exists='append', index=False)
        except: pass

    def reset_database(self):
        if messagebox.askyesno("Reset", "Wirklich ALLE Tabellen löschen?"):
            with engine.connect() as conn:
                conn.execute(text("DROP TABLE IF EXISTS umbau_elemente"))
                conn.execute(text("DROP TABLE IF EXISTS stamm_struktur"))
                conn.execute(text("DROP TABLE IF EXISTS app_log"))
                conn.execute(text("CREATE TABLE stamm_struktur (id INT AUTO_INCREMENT PRIMARY KEY, zone VARCHAR(255), raum VARCHAR(255), coords VARCHAR(255))"))
                conn.execute(text("CREATE TABLE umbau_elemente (id INT AUTO_INCREMENT PRIMARY KEY, zone VARCHAR(255), raum VARCHAR(255), bezeichnung VARCHAR(255), menge FLOAT, preis FLOAT, summe FLOAT)"))
                conn.execute(text("CREATE TABLE app_log (id INT AUTO_INCREMENT PRIMARY KEY, zeitpunkt DATETIME, nachricht TEXT)"))
                conn.commit()
            self.refresh_all()

if __name__ == "__main__":
    app = UltimateRenovationManager()
    app.mainloop()