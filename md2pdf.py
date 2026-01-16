#!/usr/bin/env python3
"""
md2pdf - Convertisseur Markdown/Logseq vers PDF

Usage:
    python md2pdf.py input.md                    # Crée input.pdf
    python md2pdf.py input.md output.pdf         # Nom de sortie personnalisé
    python md2pdf.py input.md --logseq           # Mode Logseq (auto-détecté)

Supporte:
    - Titres (# ## ###)
    - Gras (**texte**) et italique (*texte*)
    - Listes à puces et numérotées
    - Citations (> texte)
    - Séparateurs horizontaux (---)
    - Format Logseq (tirets + indentation)
"""

import re
import sys
import argparse
from pathlib import Path

try:
    from reportlab.lib.pagesizes import A4
    from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
    from reportlab.lib.units import cm
    from reportlab.lib.colors import HexColor
    from reportlab.platypus import (
        SimpleDocTemplate, Paragraph, Spacer, HRFlowable
    )
    from reportlab.lib.enums import TA_CENTER, TA_JUSTIFY, TA_LEFT
except ImportError:
    print("=" * 60)
    print("ERREUR: reportlab n'est pas installé.")
    print("=" * 60)
    print("\nInstallez-le avec:")
    print("  pip install reportlab")
    print("\nOu sous Windows:")
    print("  py -m pip install reportlab")
    print("=" * 60)
    sys.exit(1)


# ============================================================================
# CONFIGURATION DES STYLES
# ============================================================================

COLORS = {
    'title': '#1a1a1a',
    'h2': '#2c3e50',
    'h3': '#34495e',
    'body': '#2c2c2c',
    'muted': '#555555',
    'accent': '#3498db',
    'quote_bg': '#f5f5f5',
    'quote_border': '#3498db',
    'hr': '#cccccc',
}


def create_styles():
    """Crée les styles personnalisés pour le PDF."""
    styles = getSampleStyleSheet()

    # Titre principal (H1)
    styles.add(ParagraphStyle(
        name='MainTitle',
        parent=styles['Title'],
        fontSize=24,
        leading=30,
        spaceBefore=0,
        spaceAfter=8,
        alignment=TA_CENTER,
        textColor=HexColor(COLORS['title']),
        fontName='Helvetica-Bold'
    ))

    # Sous-titre / épigraphe
    styles.add(ParagraphStyle(
        name='Subtitle',
        parent=styles['Normal'],
        fontSize=11,
        leading=15,
        spaceAfter=20,
        alignment=TA_CENTER,
        textColor=HexColor(COLORS['muted']),
        fontName='Helvetica-Oblique'
    ))

    # Titre de section (H2)
    styles.add(ParagraphStyle(
        name='Heading2Custom',
        parent=styles['Heading2'],
        fontSize=16,
        leading=22,
        spaceBefore=28,
        spaceAfter=12,
        textColor=HexColor(COLORS['h2']),
        fontName='Helvetica-Bold',
    ))

    # Sous-titre de section (H3)
    styles.add(ParagraphStyle(
        name='Heading3Custom',
        parent=styles['Heading3'],
        fontSize=12,
        leading=16,
        spaceBefore=18,
        spaceAfter=8,
        textColor=HexColor(COLORS['h3']),
        fontName='Helvetica-BoldOblique'
    ))

    # Texte courant
    styles.add(ParagraphStyle(
        name='CustomBody',
        parent=styles['Normal'],
        fontSize=10,
        leading=15,
        spaceAfter=10,
        alignment=TA_JUSTIFY,
        textColor=HexColor(COLORS['body']),
        fontName='Helvetica'
    ))

    # Élément de liste
    styles.add(ParagraphStyle(
        name='ListItemText',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        spaceAfter=4,
        textColor=HexColor(COLORS['body']),
        fontName='Helvetica'
    ))

    # Citation (blockquote)
    styles.add(ParagraphStyle(
        name='BlockQuote',
        parent=styles['Normal'],
        fontSize=10,
        leading=14,
        leftIndent=20,
        rightIndent=20,
        spaceBefore=10,
        spaceAfter=10,
        textColor=HexColor(COLORS['muted']),
        fontName='Helvetica-Oblique',
        backColor=HexColor(COLORS['quote_bg']),
        borderPadding=8,
    ))

    return styles


# ============================================================================
# PRÉTRAITEMENT LOGSEQ
# ============================================================================

def is_logseq_format(content):
    """Détecte si le contenu est au format Logseq."""
    lines = content.split('\n')
    logseq_patterns = 0
    for line in lines[:50]:
        if line.startswith('\t') and '- ' in line:
            logseq_patterns += 1
        if line.strip() == '-':
            logseq_patterns += 1
    return logseq_patterns > 5


def preprocess_logseq(content):
    """Convertit le format Logseq en markdown standard avec gestion des niveaux."""
    lines = content.split('\n')
    result = []
    base_indent = None  # Niveau d'indentation des paragraphes normaux

    for line in lines:
        # Compter les tabs au début
        indent = 0
        temp = line
        while temp.startswith('\t'):
            indent += 1
            temp = temp[1:]

        # Retirer le tiret Logseq
        if temp.startswith('- '):
            temp = temp[2:]
        elif temp == '-':
            continue  # Ligne vide Logseq, ignorer

        stripped = temp.strip()
        if not stripped:
            result.append('')
            base_indent = None  # Reset après ligne vide
            continue

        # Titres et séparateurs : pas de modification
        if stripped.startswith('#') or stripped == '---':
            result.append(stripped)
            base_indent = None
            continue

        # Définir le niveau de base si pas encore défini
        if base_indent is None:
            base_indent = indent

        # Si indentation > base, c'est une liste/sous-liste
        if indent > base_indent:
            extra_levels = indent - base_indent
            md_indent = '  ' * (extra_levels - 1)  # 2 espaces par niveau
            result.append(f'{md_indent}- {stripped}')
        else:
            # Paragraphe normal
            result.append(stripped)
            base_indent = indent

    return '\n'.join(result)


# ============================================================================
# CONVERSION MARKDOWN
# ============================================================================

def process_inline_formatting(text):
    """Convertit le formatage inline markdown en balises reportlab."""
    # Échapper les caractères spéciaux XML d'abord
    text = text.replace('&', '&amp;')

    # Gras: **texte** ou __texte__
    text = re.sub(r'\*\*(.+?)\*\*', r'<b>\1</b>', text)
    text = re.sub(r'__(.+?)__', r'<b>\1</b>', text)

    # Italique: *texte* ou _texte_
    text = re.sub(r'(?<![*\w])\*([^*]+)\*(?![*\w])', r'<i>\1</i>', text)
    text = re.sub(r'(?<![_\w])_([^_]+)_(?![_\w])', r'<i>\1</i>', text)

    # Code inline: `texte`
    text = re.sub(r'`([^`]+)`', r'<font face="Courier" size="9">\1</font>', text)

    # Liens: [texte](url) - on garde juste le texte souligné
    text = re.sub(r'\[([^\]]+)\]\([^)]+\)', r'<u>\1</u>', text)

    # Guillemets français
    text = text.replace('«', '« ').replace('»', ' »')
    text = re.sub(r'« +', '« ', text)
    text = re.sub(r' +»', ' »', text)

    return text


def parse_markdown(content, styles):
    """Parse le contenu markdown et génère les flowables reportlab."""
    flowables = []
    lines = content.split('\n')
    i = 0
    first_h1 = True

    while i < len(lines):
        line = lines[i]
        stripped = line.strip()

        # Ligne vide
        if not stripped:
            i += 1
            continue

        # Séparateur horizontal
        if stripped == '---':
            flowables.append(Spacer(1, 12))
            flowables.append(HRFlowable(
                width="100%",
                thickness=1,
                color=HexColor(COLORS['hr']),
                spaceBefore=8,
                spaceAfter=12
            ))
            i += 1
            continue

        # Titre H1
        if stripped.startswith('# ') and not stripped.startswith('## '):
            title_text = process_inline_formatting(stripped[2:])
            flowables.append(Paragraph(title_text, styles['MainTitle']))

            # Vérifier si la ligne suivante est un sous-titre (italique)
            if first_h1 and i + 1 < len(lines):
                next_line = lines[i + 1].strip()
                if next_line.startswith('*') and next_line.endswith('*') and not next_line.startswith('**'):
                    subtitle = next_line[1:-1]
                    flowables.append(Paragraph(subtitle, styles['Subtitle']))
                    i += 1
            first_h1 = False
            i += 1
            continue

        # Titre H2
        if stripped.startswith('## '):
            heading = process_inline_formatting(stripped[3:])
            flowables.append(Spacer(1, 8))
            flowables.append(Paragraph(heading, styles['Heading2Custom']))
            i += 1
            continue

        # Titre H3
        if stripped.startswith('### '):
            heading = process_inline_formatting(stripped[4:])
            flowables.append(Paragraph(heading, styles['Heading3Custom']))
            i += 1
            continue

        # Citation (blockquote)
        if stripped.startswith('> '):
            quote_lines = []
            while i < len(lines) and lines[i].strip().startswith('> '):
                quote_lines.append(lines[i].strip()[2:])
                i += 1
            quote_text = process_inline_formatting(' '.join(quote_lines))
            flowables.append(Paragraph(quote_text, styles['BlockQuote']))
            continue

        # Liste à puces (avec support multi-niveaux)
        if stripped.startswith('- ') or stripped.startswith('* '):
            while i < len(lines):
                current = lines[i]
                current_stripped = current.strip()

                # Vérifier si c'est un élément de liste
                if not (current_stripped.startswith('- ') or current_stripped.startswith('* ')):
                    break

                # Calculer le niveau d'indentation
                leading_spaces = len(current) - len(current.lstrip())
                indent_level = leading_spaces // 2  # 2 espaces = 1 niveau

                item_text = process_inline_formatting(current_stripped[2:])

                # Symbole et style selon le niveau
                if indent_level == 0:
                    bullet = '•'
                    indent_str = ''
                    color = COLORS['body']
                elif indent_level == 1:
                    bullet = '◦'
                    indent_str = '&nbsp;&nbsp;&nbsp;&nbsp;'
                    color = COLORS['muted']
                else:
                    bullet = '–'
                    indent_str = '&nbsp;&nbsp;&nbsp;&nbsp;' * indent_level
                    color = COLORS['muted']

                bullet_para = Paragraph(
                    f'{indent_str}<font color="{color}">{bullet}</font>  {item_text}',
                    styles['ListItemText']
                )
                flowables.append(bullet_para)
                i += 1

            flowables.append(Spacer(1, 6))
            continue

        # Liste numérotée
        if re.match(r'^\d+\.\s', stripped):
            num = 1
            while i < len(lines) and re.match(r'^\d+\.\s', lines[i].strip()):
                item_text = re.sub(r'^\d+\.\s', '', lines[i].strip())
                item_text = process_inline_formatting(item_text)
                num_para = Paragraph(
                    f'<b>{num}.</b>  {item_text}',
                    styles['ListItemText']
                )
                flowables.append(num_para)
                num += 1
                i += 1

            flowables.append(Spacer(1, 6))
            continue

        # Paragraphe normal
        para_text = process_inline_formatting(stripped)
        try:
            flowables.append(Paragraph(para_text, styles['CustomBody']))
        except Exception as e:
            # En cas d'erreur de parsing, ajouter le texte brut
            safe_text = stripped.replace('<', '&lt;').replace('>', '&gt;')
            flowables.append(Paragraph(safe_text, styles['CustomBody']))
        i += 1

    return flowables


# ============================================================================
# GÉNÉRATION PDF
# ============================================================================

def markdown_to_pdf(input_path, output_path, force_logseq=False):
    """Convertit un fichier markdown en PDF."""

    # Lire le fichier
    with open(input_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # Détecter et prétraiter le format Logseq
    if force_logseq or is_logseq_format(content):
        print("  [i] Format Logseq détecté, prétraitement...")
        content = preprocess_logseq(content)

    # Créer le document PDF
    doc = SimpleDocTemplate(
        str(output_path),
        pagesize=A4,
        rightMargin=2*cm,
        leftMargin=2*cm,
        topMargin=2.5*cm,
        bottomMargin=2.5*cm,
        title=Path(input_path).stem,
        author='md2pdf'
    )

    # Générer le contenu
    styles = create_styles()
    flowables = parse_markdown(content, styles)

    # Construire le PDF
    doc.build(flowables)

    return output_path


# ============================================================================
# INTERFACE CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description='Convertit un fichier Markdown/Logseq en PDF',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Exemples:
  python md2pdf.py document.md              # Crée document.pdf
  python md2pdf.py notes.md rapport.pdf     # Nom personnalisé
  python md2pdf.py page.md --logseq         # Force le mode Logseq

Formats supportés:
  - Markdown standard
  - Format Logseq (auto-détecté)
        """
    )

    parser.add_argument(
        'input',
        help='Fichier markdown à convertir'
    )

    parser.add_argument(
        'output',
        nargs='?',
        help='Fichier PDF de sortie (optionnel)'
    )

    parser.add_argument(
        '--logseq', '-l',
        action='store_true',
        help='Forcer le mode Logseq (auto-détecté par défaut)'
    )

    parser.add_argument(
        '--version', '-v',
        action='version',
        version='md2pdf 1.0.0'
    )

    args = parser.parse_args()

    # Vérifier le fichier d'entrée
    input_path = Path(args.input)
    if not input_path.exists():
        print(f"Erreur: fichier introuvable: {input_path}")
        sys.exit(1)

    # Déterminer le fichier de sortie
    if args.output:
        output_path = Path(args.output)
    else:
        output_path = input_path.with_suffix('.pdf')

    # Convertir
    print(f"md2pdf - Conversion Markdown vers PDF")
    print(f"  Entrée:  {input_path}")
    print(f"  Sortie:  {output_path}")

    try:
        markdown_to_pdf(input_path, output_path, force_logseq=args.logseq)
        size_kb = output_path.stat().st_size / 1024
        print(f"  [OK] PDF créé ({size_kb:.1f} Ko)")
    except Exception as e:
        print(f"  [ERREUR] {e}")
        sys.exit(1)


if __name__ == "__main__":
    main()
