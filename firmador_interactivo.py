import os
import tkinter as tk
from tkinter import filedialog, messagebox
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

        self.setup_ui()

    def setup_ui(self):
        """Configura los elementos de la interfaz gráfica."""
        # Panel superior de controles
        control_panel = tk.Frame(self.root, pady=10)
        control_panel.pack(side=tk.TOP, fill=tk.X)

        tk.Button(control_panel, text="1. Seleccionar Carpeta PDFs", command=self.select_input).pack(side=tk.LEFT, padx=5)
        tk.Button(control_panel, text="2. Seleccionar Firma (PNG/JPG)", command=self.select_signature).pack(side=tk.LEFT, padx=5)
        tk.Button(control_panel, text="3. Procesar Todo", command=self.process_all, bg="green", fg="white").pack(side=tk.RIGHT, padx=5)
        
        self.status_label = tk.Label(self.root, text="Seleccione una carpeta para comenzar", fg="blue")
        self.status_label.pack(side=tk.TOP)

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
        count = 0

        # Dimensiones deseadas para la firma
        sig_w, sig_h = 100, 50 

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
            except Exception as e:
                print(f"Error procesando {filename}: {e}")

        messagebox.showinfo("Completado", f"Se han procesado {count} archivos en:\n{self.output_folder}")

if __name__ == "__main__":
    root = tk.Tk()
    app = FirmadorApp(root)
    root.mainloop()