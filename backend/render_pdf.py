import fitz  # PyMuPDF
import os

def render_pdf_to_images(pdf_path, output_dir):
    os.makedirs(output_dir, exist_ok=True)
    doc = fitz.open(pdf_path)
    for i in range(len(doc)):
        page = doc[i]
        pix = page.get_pixmap(dpi=150)
        out_path = os.path.join(output_dir, f"page_{i+1}.png")
        pix.save(out_path)
        print(f"Saved {out_path}")

if __name__ == "__main__":
    render_pdf_to_images("sample_report.pdf", "pdf_renders")
