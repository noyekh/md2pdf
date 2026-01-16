#!/usr/bin/env python3
"""
md2pdf GUI - Interface graphique pour convertir Markdown en PDF
"""

import sys
import threading
from pathlib import Path

# GUI
import tkinter as tk
from tkinter import ttk, filedialog, messagebox

# Import du convertisseur
try:
    from md2pdf import markdown_to_pdf, is_logseq_format
except ImportError:
    # Si lancé depuis un autre dossier
    script_dir = Path(__file__).parent
    sys.path.insert(0, str(script_dir))
    from md2pdf import markdown_to_pdf, is_logseq_format


class Md2PdfApp:
    """Application GUI pour md2pdf."""

    def __init__(self, root):
        self.root = root
        self.root.title("md2pdf - Markdown vers PDF")
        self.root.geometry("550x400")
        self.root.resizable(True, True)
        self.root.minsize(450, 350)

        # Variables
        self.input_path = tk.StringVar()
        self.output_path = tk.StringVar()
        self.force_logseq = tk.BooleanVar(value=False)
        self.auto_open = tk.BooleanVar(value=True)
        self.status_text = tk.StringVar(value="Sélectionnez un fichier Markdown")

        # Style
        self.setup_style()

        # Interface
        self.create_widgets()

        # Drag and drop (si possible)
        self.setup_drag_drop()

    def setup_style(self):
        """Configure le style de l'interface."""
        style = ttk.Style()

        # Essayer un thème moderne
        available_themes = style.theme_names()
        for theme in ['vista', 'clam', 'alt', 'default']:
            if theme in available_themes:
                style.theme_use(theme)
                break

        # Styles personnalisés
        style.configure('Title.TLabel', font=('Segoe UI', 16, 'bold'))
        style.configure('Status.TLabel', font=('Segoe UI', 9))
        style.configure('Big.TButton', font=('Segoe UI', 11), padding=10)

    def create_widgets(self):
        """Crée les widgets de l'interface."""
        # Frame principal avec padding
        main_frame = ttk.Frame(self.root, padding="20")
        main_frame.pack(fill=tk.BOTH, expand=True)

        # Titre
        title_label = ttk.Label(
            main_frame,
            text="📄 md2pdf",
            style='Title.TLabel'
        )
        title_label.pack(pady=(0, 5))

        subtitle_label = ttk.Label(
            main_frame,
            text="Convertisseur Markdown / Logseq vers PDF",
            foreground='gray'
        )
        subtitle_label.pack(pady=(0, 20))

        # === Fichier d'entrée ===
        input_frame = ttk.LabelFrame(main_frame, text="Fichier source", padding="10")
        input_frame.pack(fill=tk.X, pady=(0, 10))

        input_entry = ttk.Entry(input_frame, textvariable=self.input_path, width=50)
        input_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        browse_btn = ttk.Button(
            input_frame,
            text="Parcourir...",
            command=self.browse_input
        )
        browse_btn.pack(side=tk.RIGHT)

        # === Fichier de sortie ===
        output_frame = ttk.LabelFrame(main_frame, text="Fichier de sortie", padding="10")
        output_frame.pack(fill=tk.X, pady=(0, 10))

        output_entry = ttk.Entry(output_frame, textvariable=self.output_path, width=50)
        output_entry.pack(side=tk.LEFT, fill=tk.X, expand=True, padx=(0, 10))

        browse_out_btn = ttk.Button(
            output_frame,
            text="Parcourir...",
            command=self.browse_output
        )
        browse_out_btn.pack(side=tk.RIGHT)

        # === Options ===
        options_frame = ttk.LabelFrame(main_frame, text="Options", padding="10")
        options_frame.pack(fill=tk.X, pady=(0, 15))

        logseq_check = ttk.Checkbutton(
            options_frame,
            text="Forcer le mode Logseq (sinon auto-détecté)",
            variable=self.force_logseq
        )
        logseq_check.pack(anchor=tk.W)

        auto_open_check = ttk.Checkbutton(
            options_frame,
            text="Ouvrir le PDF après conversion",
            variable=self.auto_open
        )
        auto_open_check.pack(anchor=tk.W)

        # === Bouton de conversion ===
        self.convert_btn = ttk.Button(
            main_frame,
            text="🔄  Convertir en PDF",
            style='Big.TButton',
            command=self.start_conversion
        )
        self.convert_btn.pack(pady=15, ipadx=20, ipady=5)

        # === Barre de progression ===
        self.progress = ttk.Progressbar(
            main_frame,
            mode='indeterminate',
            length=300
        )
        self.progress.pack(pady=(0, 10))

        # === Statut ===
        status_label = ttk.Label(
            main_frame,
            textvariable=self.status_text,
            style='Status.TLabel',
            foreground='gray'
        )
        status_label.pack()

        # Zone de drop (indication visuelle)
        self.drop_label = ttk.Label(
            main_frame,
            text="💡 Astuce : glissez-déposez un fichier .md sur cette fenêtre",
            foreground='#888888',
            font=('Segoe UI', 8)
        )
        self.drop_label.pack(side=tk.BOTTOM, pady=(10, 0))

    def setup_drag_drop(self):
        """Configure le drag-and-drop si disponible."""
        try:
            # Essayer d'utiliser tkinterdnd2
            from tkinterdnd2 import DND_FILES, TkinterDnD

            # Recréer la fenêtre avec support DnD
            # Note: ceci nécessite que root soit créé avec TkinterDnD.Tk()
            self.root.drop_target_register(DND_FILES)
            self.root.dnd_bind('<<Drop>>', self.on_drop)
            self.drop_label.configure(text="💡 Glissez-déposez un fichier .md ici")
        except ImportError:
            # tkinterdnd2 non disponible, utiliser une alternative
            pass

    def on_drop(self, event):
        """Gère le drop de fichier."""
        file_path = event.data
        # Nettoyer le chemin (enlever les accolades si présentes)
        if file_path.startswith('{') and file_path.endswith('}'):
            file_path = file_path[1:-1]
        self.set_input_file(file_path)

    def browse_input(self):
        """Ouvre le dialogue de sélection de fichier."""
        file_path = filedialog.askopenfilename(
            title="Sélectionner un fichier Markdown",
            filetypes=[
                ("Fichiers Markdown", "*.md"),
                ("Tous les fichiers", "*.*")
            ]
        )
        if file_path:
            self.set_input_file(file_path)

    def set_input_file(self, file_path):
        """Définit le fichier d'entrée et suggère le fichier de sortie."""
        self.input_path.set(file_path)

        # Suggérer le nom de sortie
        input_p = Path(file_path)
        output_p = input_p.with_suffix('.pdf')
        self.output_path.set(str(output_p))

        # Détecter le format
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                content = f.read()
            if is_logseq_format(content):
                self.status_text.set("📋 Format Logseq détecté")
            else:
                self.status_text.set("📄 Fichier Markdown prêt")
        except Exception:
            self.status_text.set("Fichier sélectionné")

    def browse_output(self):
        """Ouvre le dialogue de sauvegarde."""
        file_path = filedialog.asksaveasfilename(
            title="Enregistrer le PDF",
            defaultextension=".pdf",
            filetypes=[("Fichiers PDF", "*.pdf")]
        )
        if file_path:
            self.output_path.set(file_path)

    def start_conversion(self):
        """Démarre la conversion dans un thread séparé."""
        input_path = self.input_path.get().strip()
        output_path = self.output_path.get().strip()

        # Validation
        if not input_path:
            messagebox.showwarning("Attention", "Veuillez sélectionner un fichier Markdown.")
            return

        if not Path(input_path).exists():
            messagebox.showerror("Erreur", f"Fichier introuvable:\n{input_path}")
            return

        if not output_path:
            output_path = str(Path(input_path).with_suffix('.pdf'))
            self.output_path.set(output_path)

        # Désactiver le bouton et démarrer la progression
        self.convert_btn.configure(state='disabled')
        self.progress.start(10)
        self.status_text.set("⏳ Conversion en cours...")

        # Lancer la conversion dans un thread
        thread = threading.Thread(
            target=self.do_conversion,
            args=(input_path, output_path),
            daemon=True
        )
        thread.start()

    def do_conversion(self, input_path, output_path):
        """Effectue la conversion (dans un thread)."""
        try:
            markdown_to_pdf(
                input_path,
                output_path,
                force_logseq=self.force_logseq.get()
            )

            # Succès - mettre à jour l'UI depuis le thread principal
            self.root.after(0, lambda: self.conversion_success(output_path))

        except Exception as e:
            # Erreur
            self.root.after(0, lambda: self.conversion_error(str(e)))

    def conversion_success(self, output_path):
        """Appelé quand la conversion réussit."""
        self.progress.stop()
        self.convert_btn.configure(state='normal')

        # Calculer la taille
        size_kb = Path(output_path).stat().st_size / 1024
        self.status_text.set(f"✅ PDF créé ({size_kb:.1f} Ko)")

        # Ouvrir le fichier si demandé
        if self.auto_open.get():
            import os
            os.startfile(output_path)

        messagebox.showinfo(
            "Conversion réussie",
            f"PDF créé avec succès !\n\n{output_path}\n\nTaille : {size_kb:.1f} Ko"
        )

    def conversion_error(self, error_message):
        """Appelé en cas d'erreur."""
        self.progress.stop()
        self.convert_btn.configure(state='normal')
        self.status_text.set("❌ Erreur de conversion")

        messagebox.showerror(
            "Erreur",
            f"La conversion a échoué :\n\n{error_message}"
        )


def main():
    """Point d'entrée de l'application."""
    # Vérifier les dépendances
    try:
        import reportlab
    except ImportError:
        # Créer une fenêtre d'erreur simple
        root = tk.Tk()
        root.withdraw()
        messagebox.showerror(
            "Dépendance manquante",
            "reportlab n'est pas installé.\n\n"
            "Installez-le avec :\n"
            "pip install reportlab\n\n"
            "Ou exécutez install.bat"
        )
        sys.exit(1)

    # Essayer d'utiliser TkinterDnD pour le drag-and-drop
    try:
        from tkinterdnd2 import TkinterDnD
        root = TkinterDnD.Tk()
    except ImportError:
        root = tk.Tk()

    # Icône (si disponible)
    try:
        root.iconbitmap(default='')
    except Exception:
        pass

    # Créer et lancer l'application
    app = Md2PdfApp(root)

    # Gérer les arguments de ligne de commande (fichier passé en argument)
    if len(sys.argv) > 1:
        file_path = sys.argv[1]
        if Path(file_path).exists():
            app.set_input_file(file_path)

    root.mainloop()


if __name__ == "__main__":
    main()
