import os
import tkinter as tk
from tkinter import filedialog, messagebox
from tkinter import filedialog, messagebox, ttk
import fitz  # PyMuPDF
from PIL import Image, ImageTk

class FirmadorApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Firmador de Recibos Pro - Interactivo")
        self.root.geometry("1000x800")

        # Variables de estado
        self.input_folder = ""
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
        # Panel superior de controles
        control_panel = tk.Frame(self.root, pady=10)
        control_panel.pack(side=tk.TOP, fill=tk.X)

        tk.Button(control_panel, text="1. Seleccionar Carpeta PDFs", command=self.select_input).pack(side=tk.LEFT, padx=5)
        tk.Button(control_panel, text="2. Seleccionar Firma (PNG/JPG)", command=self.select_signature).pack(side=tk.LEFT, padx=5)
        tk.Button(control_panel, text="3. Procesar Todo", command=self.process_all, bg="green", fg="white").pack(side=tk.RIGHT, padx=5)
        

        # Controles de tamaño
        tk.Label(control_panel, text="Ancho:").pack(side=tk.LEFT, padx=(20, 2))
        tk.Entry(control_panel, textvariable=self.sig_w, width=5).pack(side=tk.LEFT)
        tk.Label(control_panel, text="Alto:").pack(side=tk.LEFT, padx=(10, 2))
        tk.Entry(control_panel, textvariable=self.sig_h, width=5).pack(side=tk.LEFT)

        self.status_label = tk.Label(self.root, text="Seleccione una carpeta para comenzar", fg="blue")
        self.status_label.pack(side=tk.TOP)

        # Barra de progreso
        self.progress = ttk.Progressbar(self.root, orient=tk.HORIZONTAL, length=400, mode='determinate')
        self.progress.pack(side=tk.TOP, pady=5)

        tk.Button(control_panel, text="3. Procesar Todo", command=self.process_all, bg="#4CAF50", fg="white", font=('Arial', 10, 'bold')).pack(side=tk.RIGHT, padx=5)

        # Área de visualización del PDF
        self.canvas = tk.Canvas(self.root, bg="gray")
        self.canvas.pack(fill=tk.BOTH, expand=True)
        self.canvas.bind("<Button-1>", self.set_signature_pos)

    def select_input(self):
        self.input_folder = filedialog.askdirectory()
        if self.input_folder:
            # Intentar cargar el primer PDF de la carpeta para la previsualización
            files = [f for f in os.listdir(self.input_folder) if f.endswith(".pdf")]
            # Listar PDFs ignorando mayúsculas/minúsculas
            files = [f for f in os.listdir(self.input_folder) if f.lower().endswith(".pdf")]
            # Listar PDFs reales ignorando mayúsculas/minúsculas y evitando carpetas
            files = [f for f in os.listdir(self.input_folder) if f.lower().endswith(".pdf") and os.path.isfile(os.path.join(self.input_folder, f))]
            
            if files:
                self.load_pdf_preview(os.path.join(self.input_folder, files[0]))
                self.output_folder = os.path.join(self.input_folder, "firmados")
                os.makedirs(self.output_folder, exist_ok=True)
                self.status_label.config(text=f"PDF cargado. Haga CLIC en el recibo donde quiera poner la firma.")
            else:
                messagebox.showerror("Error", "No se encontraron PDFs en esa carpeta.")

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
        
        # Generar imagen de la página
        pix = page.get_pixmap(matrix=fitz.Matrix(1.2, 1.2)) # Zoom ligero para ver mejor
        img = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        
        # Ajustar ratio para mapear clics después
        self.zoom_ratio = pix.width / page.rect.width
        
        self.tk_img = ImageTk.PhotoImage(img)
        self.canvas.config(width=pix.width, height=pix.height)
        self.canvas.create_image(0, 0, anchor=tk.NW, image=self.tk_img)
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
        if not self.input_folder or not self.signature_path:
            messagebox.showwarning("Faltan datos", "Seleccione carpeta y firma primero.")
            return

        files = [f for f in os.listdir(self.input_folder) if f.endswith(".pdf")]
        files = [f for f in os.listdir(self.input_folder) if f.lower().endswith(".pdf")]
        files = [f for f in os.listdir(self.input_folder) if f.lower().endswith(".pdf") and os.path.isfile(os.path.join(self.input_folder, f))]
        
        # Configurar progreso
        self.progress["maximum"] = len(files)
        self.progress["value"] = 0
        count = 0

        # Dimensiones deseadas para la firma
        sig_w, sig_h = 100, 50 
        # Dimensiones deseadas para la firma desde la UI
        sig_w = self.sig_w.get()
        sig_h = self.sig_h.get()

        for filename in files:
            input_path = os.path.join(self.input_folder, filename)
            output_path = os.path.join(self.output_folder, filename)
            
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

if __name__ == "__main__":
    root = tk.Tk()
    app = FirmadorApp(root)
    root.mainloop()