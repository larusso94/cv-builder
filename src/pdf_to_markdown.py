#!/usr/bin/env python3
"""
Utilidad para convertir archivos PDF a Markdown usando PyMuPDF.
"""

from pathlib import Path
try:
    import pymupdf  # PyMuPDF
except ImportError as exc:
    raise ImportError(
        "PyMuPDF no está instalado. Instálalo con: pip install pymupdf"
    ) from exc


def extract_text_from_pdf(pdf_path):
    """
    Extrae texto de un archivo PDF usando PyMuPDF.
    
    Args:
        pdf_path: Ruta al archivo PDF
        
    Returns:
        String con el contenido del PDF
    """
    doc = pymupdf.open(pdf_path)
    text_content = []
    
    for page_num in range(len(doc)):
        page = doc[page_num]
        text = page.get_text()
        
        # Agregar encabezado de página
        text_content.append(f"\n## Página {page_num + 1}\n")
        text_content.append(text)
    
    doc.close()
    return "\n".join(text_content)


def pdf_to_markdown(pdf_path, output_path=None):
    """
    Convierte un PDF a Markdown.
    
    Args:
        pdf_path: Ruta al archivo PDF
        output_path: Ruta de salida para el archivo .md (opcional)
    """
    pdf_path = Path(pdf_path)
    
    if not pdf_path.exists():
        print(f"Error: El archivo {pdf_path} no existe")
        return
    
    # Si no se especifica output_path, usar el mismo nombre con extensión .md
    if output_path is None:
        output_path = pdf_path.with_suffix('.md')
    else:
        output_path = Path(output_path)
    
    print(f"Procesando: {pdf_path.name}")
    
    try:
        # Extraer texto del PDF
        content = extract_text_from_pdf(str(pdf_path))
        
        # Crear encabezado del documento
        markdown_content = f"# {pdf_path.stem}\n\n"
        markdown_content += f"*Extraído de: {pdf_path.name}*\n\n"
        markdown_content += "---\n\n"
        markdown_content += content
        
        # Guardar como Markdown
        output_path.write_text(markdown_content, encoding='utf-8')
        print(f"✓ Creado: {output_path.name}")
        
    except Exception as e:
        print(f"Error procesando {pdf_path.name}: {str(e)}")


def process_all_pdfs_in_directory(directory=None):
    """
    Procesa todos los archivos PDF en un directorio.
    
    Args:
        directory: Directorio a procesar (por defecto: directorio actual)
    """
    if directory is None:
        directory = Path.cwd()
    else:
        directory = Path(directory)
    
    # Buscar todos los PDFs
    pdf_files = list(directory.glob("*.pdf"))
    
    if not pdf_files:
        print("No se encontraron archivos PDF en el directorio")
        return
    
    print(f"\nEncontrados {len(pdf_files)} archivo(s) PDF:\n")
    
    # Procesar cada PDF
    for pdf_file in pdf_files:
        pdf_to_markdown(pdf_file)
        print()
    
    print(f"Procesamiento completado. {len(pdf_files)} archivo(s) convertidos a Markdown.")


if __name__ == "__main__":
    import sys

    if len(sys.argv) > 1:
        target = Path(sys.argv[1])
        if target.is_dir():
            process_all_pdfs_in_directory(target)
        else:
            output = sys.argv[2] if len(sys.argv) > 2 else None
            pdf_to_markdown(target, output)
    else:
        # No argument: process all PDFs in cwd
        process_all_pdfs_in_directory()
