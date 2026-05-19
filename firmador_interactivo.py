import os
import tkinter as tk
from tkinter import filedialog, messagebox, ttk
import fitz  # PyMuPDF
from PIL import Image, ImageTk

class FirmadorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Firmador de Recibos Pro - Interactivo")

        # Centrar la ventana en la pantalla
        width, height = 1100, 750
        screen_width = self.root.winfo_screenwidth()
        screen_height = self.root.winfo_screenheight()
        x = (screen_width // 2) - (width // 2)
        y = (screen_height // 2) - (height // 2)
        self.root.geometry(f"{width}x{height}+{x}+{y}")
        self.root.configure(bg="#f5f7f9") # Color de fondo suave

        # Variables de estado
        self.input_folder = ""
        self.selected_files = []
        self.output_folder = ""
        self.signature_path = ""
        self.pdf_doc = None
        self.current_page = None
        self.click_coords = (400, 100) # Coordenadas por defecto
        self.zoom_ratio = 1.0
        
        # Nuevas variables para tamaño
        self.sig_w = tk.IntVar(value=100)
        self.sig_h = tk.IntVar(value=50)
        self.sig_w.trace_add("write", lambda *args: self.draw_signature_marker())
        self.sig_h.trace_add("write", lambda *args: self.draw_signature_marker())

        self.setup_ui()

    def setup_ui(self):
        """Configura los elementos de la interfaz gráfica."""
        bg_color = "#f5f7f9"
        
        # Panel superior de controles
        control_panel = tk.Frame(self.root, pady=15, bg=bg_color)
        control_panel.pack(side=tk.TOP, fill=tk.X)

        # Estilo de botones
        btn_opt = {"padx": 10, "pady": 5, "font": ('Segoe UI', 9)}

        # Botones Izquierda
        tk.Button(control_panel, text="1. Seleccionar PDFs", command=self.select_input, bg="#e3f2fd", relief=tk.FLAT, **btn_opt).pack(side=tk.LEFT, padx=5)
        tk.Button(control_panel, text="2. Seleccionar Firma", command=self.select_signature, bg="#e3f2fd", relief=tk.FLAT, **btn_opt).pack(side=tk.LEFT, padx=5)
        tk.Button(control_panel, text="Cancelar", command=self.cancel_selection, bg="#ffebee", relief=tk.FLAT, **btn_opt).pack(side=tk.LEFT, padx=5)

        # Botones Derecha
        tk.Button(control_panel, text="Salir", command=self.root.destroy, bg="#eeeeee", relief=tk.FLAT, **btn_opt).pack(side=tk.RIGHT, padx=10)
        tk.Button(control_panel, text="3. Procesar Todo", command=self.process_all, bg="#4caf50", fg="white", font=('Segoe UI', 10, 'bold'), relief=tk.RAISED, padx=20).pack(side=tk.RIGHT, padx=5)

        # Controles de tamaño (Centro)
        tk.Label(control_panel, text="Ancho:", bg=bg_color).pack(side=tk.LEFT, padx=(20, 2))
        tk.Entry(control_panel, textvariable=self.sig_w, width=5).pack(side=tk.LEFT)
        tk.Label(control_panel, text="Alto:", bg=bg_color).pack(side=tk.LEFT, padx=(10, 2))
        tk.Entry(control_panel, textvariable=self.sig_h, width=5).pack(side=tk.LEFT)

        self.status_label = tk.Label(self.root, text="Cargue archivos PDF para comenzar", fg="#546e7a", bg=bg_color, font=("Segoe UI", 10, "italic"))
        self.status_label.pack(side=tk.TOP, pady=5)

        self.progress = ttk.Progressbar(self.root, orient=tk.HORIZONTAL, length=600, mode='determinate')
        self.progress.pack(side=tk.TOP, pady=5)

        # Área de visualización del PDF
        preview_frame = tk.Frame(self.root, bg="#cfd8dc")
        preview_frame.pack(fill=tk.BOTH, expand=True, padx=10, pady=10)
        self.canvas = tk.Canvas(preview_frame, bg="#cfd8dc", bd=2, relief=tk.SUNKEN)
        v_scroll = tk.Scrollbar(preview_frame, orient=tk.VERTICAL, command=self.canvas.yview)
        h_scroll = tk.Scrollbar(preview_frame, orient=tk.HORIZONTAL, command=self.canvas.xview)
        self.canvas.configure(yscrollcommand=v_scroll.set, xscrollcommand=h_scroll.set)

        v_scroll.pack(side=tk.RIGHT, fill=tk.Y)
        h_scroll.pack(side=tk.BOTTOM, fill=tk.X)
        self.canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)

        self.canvas.bind("<Button-1>", self.set_signature_pos)

    def select_input(self):
        files = filedialog.askopenfilenames(title="Seleccionar archivos PDF", 
                                          initialdir="pdfs_originales",
                                          filetypes=[("Archivos PDF", "*.pdf")])
        if files:
            self.selected_files = list(files)
            self.input_folder = os.path.dirname(self.selected_files[0])
            self.load_pdf_preview(self.selected_files[0])
            self.output_folder = os.path.join(self.input_folder, "firmados")
            os.makedirs(self.output_folder, exist_ok=True)
            self.status_label.config(text=f"{len(self.selected_files)} archivos cargados. Haga CLIC para posicionar la firma.")

    def select_signature(self):
        self.signature_path = filedialog.askopenfilename(filetypes=[("Imágenes", "*.png *.jpg *.jpeg")])
        if self.signature_path:
            messagebox.showinfo("Firma", "Firma seleccionada correctamente.")

    def load_pdf_preview(self, pdf_path):
        """Carga la primera página del PDF y la muestra en el canvas."""
        if self.pdf_doc:
            self.pdf_doc.close()
        self.canvas.delete("all")
        
        self.pdf_doc = fitz.open(pdf_path)
        page = self.pdf_doc[0]
        
        pix = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2))
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # Ajustar ratio para mapear clics después
        self.zoom_ratio = pix.width / page.rect.width
        
        self.tk_img = ImageTk.PhotoImage(img)
        self.canvas.config(width=pix.width, height=pix.height)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_img)
        self.canvas.config(scrollregion=self.canvas.bbox("all"))
        self.draw_signature_marker()

    def set_signature_pos(self, event):
        """Captura el clic del usuario y actualiza la posición de la firma."""
        # Convertir coordenadas del click (pantalla) a coordenadas de PDF (puntos)
        pdf_x = event.x / self.zoom_ratio
        pdf_y = event.y / self.zoom_ratio
        self.click_coords = (pdf_x, pdf_y)
        
        self.draw_signature_marker()
        self.status_label.config(text=f"Posición fijada en: X={int(pdf_x)}, Y={int(pdf_y)}")

    def draw_signature_marker(self):
        """Dibuja un recuadro rojo donde se colocará la firma para dar feedback visual."""
        self.canvas.delete("marker")
        # Convertir de nuevo a coordenadas de pantalla para dibujar
        screen_x = self.click_coords[0] * self.zoom_ratio
        screen_y = self.click_coords[1] * self.zoom_ratio
        
        # Dibujar un rectángulo simulando el tamaño de la firma (100x50 aprox)
        w, h = 60 * self.zoom_ratio, 30 * self.zoom_ratio
        # Usar los valores de las variables de ancho/alto ajustados al zoom
        try:
            w = self.sig_w.get() * self.zoom_ratio
            h = self.sig_h.get() * self.zoom_ratio
        except:
            return # Evitar error si el campo está vacío temporalmente
            
        self.canvas.create_rectangle(
            screen_x, screen_y, screen_x + w, screen_y + h, 
            outline="red", width=2, tags="marker"
        )
        self.canvas.create_text(screen_x, screen_y - 10, text="Firma aquí", fill="red", tags="marker")

    def process_all(self):
        """Aplica la firma en la posición seleccionada a todos los archivos."""
        if not self.selected_files or not self.signature_path:
            messagebox.showwarning("Faltan datos", "Seleccione archivos PDF y la firma primero.")
            return

        files = self.selected_files
        self.progress["maximum"] = len(files)
        self.progress["value"] = 0
        count = 0

        sig_w = self.sig_w.get()
        sig_h = self.sig_h.get()

        for filename in files:
            input_path = filename
            output_path = os.path.join(self.output_folder, os.path.basename(filename))
            
            try:
                doc = fitz.open(input_path)
                for page in doc:
                    # Definir el área donde se insertará la imagen
                    # Usamos las coordenadas capturadas del click
                    rect = fitz.Rect(
                        self.click_coords[0], 
                        self.click_coords[1], 
                        self.click_coords[0] + sig_w, 
                        self.click_coords[1] + sig_h
                    )
                    
                    page.insert_image(rect, filename=self.signature_path)
                
                doc.save(output_path)
                doc.close()
                count += 1
                self.progress["value"] = count
                self.root.update_idletasks()
            except Exception as e:
                print(f"Error procesando {filename}: {e}")

        self.status_label.config(text=f"Proceso finalizado: {count} archivos.")
        messagebox.showinfo("Completado", f"Se han procesado {count} archivos en:\n{self.output_folder}")

    def cancel_selection(self):
        """Limpia la selección actual."""
        self.selected_files = []
        self.signature_path = ""
        if self.pdf_doc:
            self.pdf_doc.close()
            self.pdf_doc = None
        self.canvas.delete("all")
        self.status_label.config(text="Selección cancelada. Cargue archivos para comenzar.")
        self.progress["value"] = 0

if __name__ == "__main__":
    root = tk.Tk()
    app = FirmadorApp(root)
    root.mainloop()