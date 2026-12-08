import fitz  # PyMuPDF
import requests
import io
import zipfile
import re


# ==========================================
# PART 1: WEB FETCH, ANALYTICS & SMART SEARCH
# ==========================================

def fetch_pdf_from_url(url: str) -> bytes:
    """Downloads a PDF directly from a web/browser URL and returns bytes."""
    headers = {"User-Agent": "Mozilla/5.0"}
    response = requests.get(url.strip(), headers=headers, timeout=20)
    response.raise_for_status()
    return response.content


def get_pdf_info(pdf_bytes: bytes) -> dict:
    """Returns total pages and document metadata."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    info = {
        "total_pages": len(doc),
        "title": doc.metadata.get("title") or "Untitled Document",
        "author": doc.metadata.get("author") or "Unknown"
    }
    doc.close()
    return info


def search_chapters_or_topics(pdf_bytes: bytes, query: str) -> list:
    """
    Finds matching chapters/topics using Table of Contents (TOC),
    returning exact chapter title, start page, and end page.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(doc)
    toc = doc.get_toc()  # List of [level, title, page_number]
    results = []
    q_lower = query.strip().lower()

    if toc:
        for i, item in enumerate(toc):
            level, title, start_page = item[0], item[1], item[2]
            if q_lower in title.lower():
                # Find end page (just before the next chapter of same or higher level)
                end_page = total_pages
                for j in range(i + 1, len(toc)):
                    if toc[j][0] <= level:
                        end_page = max(start_page, toc[j][2] - 1)
                        break
                results.append({
                    "chapter_name": title,
                    "start_page": start_page,
                    "end_page": end_page
                })

    # Fallback: If PDF has no embedded TOC, scan pages for heading-like lines
    if not results:
        for page_idx in range(total_pages):
            text = doc[page_idx].get_text("text")
            for line in text.splitlines():
                clean_line = line.strip()
                if q_lower in clean_line.lower() and len(clean_line) < 100:
                    results.append({
                        "chapter_name": clean_line,
                        "start_page": page_idx + 1,
                        "end_page": "Check subsequent pages (No embedded TOC)"
                    })
                    break

    doc.close()
    return results


def search_line_with_position(pdf_bytes: bytes, line_query: str) -> list:
    """
    Searches for a specific line/sentence across the PDF and identifies:
    - Exact Page Number
    - Vertical Position: Upper, Middle, or Lower part of the page
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    matches = []
    query = line_query.strip()

    if not query:
        return matches

    for page_idx in range(len(doc)):
        page = doc[page_idx]
        page_height = page.rect.height
        rects = page.search_for(query)

        for rect in rects:
            y_center = (rect.y0 + rect.y1) / 2.0
            ratio = y_center / page_height

            if ratio <= 0.33:
                position = "Upper Part (Top)"
            elif ratio <= 0.66:
                position = "Middle Part (Center)"
            else:
                position = "Lower Part (Bottom)"

            matches.append({
                "page_number": page_idx + 1,
                "position": position,
                "matched_text": query
            })

    doc.close()
    return matches


# ==========================================
# PART 2: PAGE MANIPULATION & EXTRACTION
# ==========================================

def remove_page_range(pdf_bytes: bytes, start_page: int, end_page: int) -> bytes:
    """
    Removes pages from start_page to end_page (1-based inclusive)
    and returns the modified PDF bytes.
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total = len(doc)
    s_idx = max(0, start_page - 1)
    e_idx = min(total - 1, end_page - 1)

    if s_idx <= e_idx:
        if (e_idx - s_idx + 1) >= total:
            doc.close()
            raise ValueError("تمام صفحات ڈیلیٹ نہیں کیے جا سکتے؛ کم از کم ایک صفحہ باقی رہنا ضروری ہے۔")
        doc.delete_pages(from_page=s_idx, to_page=e_idx)

    out_bytes = doc.tobytes()
    doc.close()
    return out_bytes


def add_merge_pdfs(base_pdf_bytes: bytes, extra_pdf_bytes: bytes, position: str = "end") -> bytes:
    """
    Adds/merges extra PDF pages into the base PDF (at 'start' or 'end')
    and returns the combined PDF bytes.
    """
    base_doc = fitz.open(stream=base_pdf_bytes, filetype="pdf")
    extra_doc = fitz.open(stream=extra_pdf_bytes, filetype="pdf")

    if position == "start":
        new_doc = fitz.open()
        new_doc.insert_pdf(extra_doc)
        new_doc.insert_pdf(base_doc)
        out_bytes = new_doc.tobytes()
        new_doc.close()
    else:
        base_doc.insert_pdf(extra_doc)
        out_bytes = base_doc.tobytes()

    base_doc.close()
    extra_doc.close()
    return out_bytes


def split_pdf_into_parts(pdf_bytes: bytes, num_parts: int) -> list:
    """
    Divides the PDF into 'num_parts' equal chunks (e.g., 2 parts, 4 parts, etc.)
    and returns a list of dicts: [{'part_name': ..., 'page_range': ..., 'bytes': ...}]
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    total_pages = len(doc)
    num_parts = max(1, min(num_parts, total_pages))

    chunk_size = total_pages // num_parts
    remainder = total_pages % num_parts

    parts_output = []
    current_start = 0

    for i in range(num_parts):
        extra = 1 if i < remainder else 0
        current_end = current_start + chunk_size + extra - 1

        part_doc = fitz.open()
        part_doc.insert_pdf(doc, from_page=current_start, to_page=current_end)

        parts_output.append({
            "part_name": f"Part_{i + 1}_Pages_{current_start + 1}_to_{current_end + 1}.pdf",
            "page_range": f"Pages {current_start + 1} - {current_end + 1}",
            "bytes": part_doc.tobytes()
        })
        part_doc.close()
        current_start = current_end + 1

    doc.close()
    return parts_output


def extract_all_text(pdf_bytes: bytes) -> str:
    """Extracts clean text from every page of the PDF."""
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    full_text = []
    for idx, page in enumerate(doc):
        page_text = page.get_text("text").strip()
        full_text.append(f"--- Page {idx + 1} ---\n{page_text}")
    doc.close()
    return "\n\n".join(full_text)


def extract_images_and_diagrams(pdf_bytes: bytes) -> tuple:
    """
    Extracts all embedded images and diagrams from the PDF.
    Returns:
      1. list of dicts: [{'filename': ..., 'page': ..., 'bytes': ..., 'ext': ...}]
      2. zip_bytes: all images packaged into a single downloadable ZIP file
    """
    doc = fitz.open(stream=pdf_bytes, filetype="pdf")
    extracted_list = []
    zip_buffer = io.BytesIO()
    seen_xrefs = set()

    with zipfile.ZipFile(zip_buffer, "w", zipfile.ZIP_DEFLATED) as zf:
        img_counter = 1
        for page_idx in range(len(doc)):
            page = doc[page_idx]
            images = page.get_images(full=True)

            for img in images:
                xref = img[0]
                if xref in seen_xrefs:
                    continue
                seen_xrefs.add(xref)

                base_image = doc.extract_image(xref)
                img_bytes = base_image["image"]
                img_ext = base_image["ext"]
                width = base_image.get("width", 0)
                height = base_image.get("height", 0)

                # Filter out tiny 1x1 spacer icons
                if width < 40 or height < 40:
                    continue

                filename = f"Diagram_Img_{img_counter}_Page_{page_idx + 1}.{img_ext}"
                zf.writestr(filename, img_bytes)

                extracted_list.append({
                    "filename": filename,
                    "page": page_idx + 1,
                    "bytes": img_bytes,
                    "ext": img_ext
                })
                img_counter += 1

    doc.close()
    return extracted_list, zip_buffer.getvalue()
