"""
Extract text and images from patent PDF files with OCR fallback.

Usage:
    python scripts/extract_patent_text.py <input.pdf> <output.json> [--images-dir <dir>]

Examples:
    python scripts/extract_patent_text.py patent.pdf patent_text.json
    python scripts/extract_patent_text.py patent.pdf patent_text.json --images-dir patent_figures
"""
import json
import os
import sys
import argparse
from pathlib import Path


def extract_text_pypdf(pdf_path):
    from pypdf import PdfReader
    reader = PdfReader(pdf_path)
    pages = []
    total_chars = 0
    for i, page in enumerate(reader.pages):
        text = page.extract_text() or ""
        pages.append({"page": i + 1, "text": text, "char_count": len(text)})
        total_chars += len(text)
    return pages, total_chars


def extract_text_pdfplumber(pdf_path):
    try:
        import pdfplumber
    except ImportError:
        return None, None
    pages = []
    total_chars = 0
    with pdfplumber.open(pdf_path) as pdf:
        for i, page in enumerate(pdf.pages):
            text = page.extract_text() or ""
            pages.append({"page": i + 1, "text": text, "char_count": len(text)})
            total_chars += len(text)
    return pages, total_chars


def ocr_pdf(pdf_path, dpi=300):
    from pdf2image import convert_from_path
    import pytesseract
    pages = []
    total_chars = 0
    images = convert_from_path(pdf_path, dpi=dpi)
    for i, img in enumerate(images):
        text = pytesseract.image_to_string(img, lang="eng")
        pages.append({"page": i + 1, "text": text, "char_count": len(text)})
        total_chars += len(text)
    return pages, total_chars, True


def extract_images(pdf_path, output_dir, dpi=200):
    from pdf2image import convert_from_path
    Path(output_dir).mkdir(parents=True, exist_ok=True)
    images = convert_from_path(pdf_path, dpi=dpi)
    image_files = []
    for i, img in enumerate(images):
        filename = f"page_{i + 1:03d}.jpg"
        filepath = os.path.join(output_dir, filename)
        img.save(filepath, "JPEG", quality=85)
        image_files.append({
            "page": i + 1,
            "filename": filename,
            "filepath": filepath,
            "width": img.width,
            "height": img.height,
            "size_bytes": os.path.getsize(filepath),
        })
    return image_files


def get_metadata(pdf_path):
    metadata = {
        "filename": os.path.basename(pdf_path),
        "file_size_bytes": os.path.getsize(pdf_path),
    }
    try:
        from pypdf import PdfReader
        reader = PdfReader(pdf_path)
        info = reader.metadata
        if info:
            for key in ["title", "author", "subject", "creator", "producer"]:
                val = getattr(info, key, None)
                if val:
                    metadata[key] = str(val)
        metadata["page_count"] = len(reader.pages)
    except Exception:
        metadata["page_count"] = 0
    return metadata


def main():
    parser = argparse.ArgumentParser(description="Extract text from patent PDFs")
    parser.add_argument("input_pdf", help="Path to input PDF file")
    parser.add_argument("output_json", help="Path to output JSON file")
    parser.add_argument("--images-dir", help="Directory to save page images (for report figures)", default=None)
    args = parser.parse_args()

    if not os.path.isfile(args.input_pdf):
        print(f"Error: file not found: {args.input_pdf}")
        sys.exit(1)

    print(f"Extracting text from: {args.input_pdf}")
    metadata = get_metadata(args.input_pdf)
    print(f"  Pages: {metadata.get('page_count', '?')}")
    print(f"  Size: {metadata['file_size_bytes']} bytes")

    pages, total_chars = extract_text_pdfplumber(args.input_pdf)

    if pages is None:
        print("  pdfplumber not available, using pypdf...")
        pages, total_chars = extract_text_pypdf(args.input_pdf)
    elif total_chars < 100:
        print("  Text extraction yielded minimal content, retrying with pypdf...")
        pages, total_chars = extract_text_pypdf(args.input_pdf)

    used_ocr = False
    if total_chars < 100:
        print("  Text extraction insufficient, launching OCR...")
        try:
            pages, total_chars, used_ocr = ocr_pdf(args.input_pdf)
        except Exception as e:
            print(f"  OCR failed: {e}")
        if total_chars > 0:
            print(f"  OCR completed: {total_chars} characters extracted")
        else:
            print("  OCR also failed. The PDF may be empty or corrupted.")

    if used_ocr:
        print(f"  Method: OCR (scanned PDF)")
    else:
        print(f"  Method: Direct text extraction")

    full_text = "\n\n".join(p["text"] for p in pages if p["text"].strip())

    result = {
        "metadata": metadata,
        "page_count": len(pages),
        "total_characters": total_chars,
        "used_ocr": used_ocr,
        "full_text": full_text,
        "pages": pages,
    }

    # Extract page images if requested
    if args.images_dir:
        print(f"  Extracting page images to: {args.images_dir}")
        try:
            image_files = extract_images(args.input_pdf, args.images_dir)
            result["images"] = image_files
            print(f"  Extracted {len(image_files)} page images")
        except Exception as e:
            print(f"  Image extraction failed: {e}")
            result["images"] = []

    Path(args.output_json).parent.mkdir(parents=True, exist_ok=True)
    with open(args.output_json, "w", encoding="utf-8") as f:
        json.dump(result, f, ensure_ascii=False, indent=2)

    print(f"Output saved to: {args.output_json}")
    print(f"Total characters extracted: {total_chars}")


if __name__ == "__main__":
    main()
