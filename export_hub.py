import io
import urllib.parse
import streamlit as st
from docx import Document
from fpdf import FPDF


# ==========================================
# 1. SAFE WORD (.DOCX) & PDF GENERATORS
# ==========================================

def create_word_file(title: str, content: str) -> bytes:
    """Generates a clean Microsoft Word (.docx) file in memory."""
    doc = Document()
    doc.add_heading(title or "Document", level=1)
    safe_content = content.strip() if content and content.strip() else "No text content available."

    for line in safe_content.splitlines():
        clean_line = line.strip()
        if not clean_line:
            continue
        if clean_line.startswith("### "):
            doc.add_heading(clean_line.replace("### ", ""), level=3)
        elif clean_line.startswith("## "):
            doc.add_heading(clean_line.replace("## ", ""), level=2)
        elif clean_line.startswith("# "):
            doc.add_heading(clean_line.replace("# ", ""), level=1)
        elif clean_line.startswith(("- ", "* ")):
            doc.add_paragraph(clean_line[2:], style="List Bullet")
        else:
            doc.add_paragraph(clean_line)

    buffer = io.BytesIO()
    doc.save(buffer)
    return buffer.getvalue()


def create_pdf_file(title: str, content: str) -> bytes:
    """Safely generates a PDF without horizontal space crashes."""
    pdf = FPDF()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.add_page()
    usable_width = pdf.w - 2 * pdf.l_margin

    pdf.set_font("Helvetica", "B", 15)
    safe_title = (title or "Document").encode("latin-1", "replace").decode("latin-1")
    pdf.set_x(pdf.l_margin)
    pdf.multi_cell(usable_width, 9, safe_title)
    pdf.ln(4)

    pdf.set_font("Helvetica", "", 11)
    safe_content = content.strip() if content and content.strip() else "No extractable text found in this document."

    for raw_line in safe_content.splitlines():
        clean = raw_line.encode("latin-1", "replace").decode("latin-1").strip()
        if not clean:
            pdf.ln(4)
            continue
        wrapped_chunks = [clean[i:i + 85] for i in range(0, len(clean), 85)]
        for chunk in wrapped_chunks:
            pdf.set_x(pdf.l_margin)
            pdf.multi_cell(usable_width, 6.5, chunk)

    return bytes(pdf.output())


# ==========================================
# 2. SHARE LINKS HELPER (ALL MESSAGING & AI APPS)
# ==========================================

def _render_share_platforms(doc_title: str, content_preview: str):
    """Renders nested list of all messaging, browser & AI platforms."""
    preview_snippet = (content_preview or doc_title)[:500]
    encoded_text = urllib.parse.quote(f"{doc_title}\n\n{preview_snippet}")
    encoded_title = urllib.parse.quote(doc_title)
    share_url = urllib.parse.quote(f"https://propdfstudio.ai/doc/{doc_title.replace(' ', '-')}")

    platforms = [
        ("💬 WhatsApp", f"https://api.whatsapp.com/send?text={encoded_text}"),
        ("📧 Gmail", f"https://mail.google.com/mail/?view=cm&fs=1&su={encoded_title}&body={encoded_text}"),
        ("💙 Messenger", f"https://www.messenger.com/new"),
        ("✈️ Telegram", f"https://t.me/share/url?url={share_url}&text={encoded_text}"),
        ("🐦 X (Twitter)", f"https://twitter.com/intent/tweet?text={encoded_text}"),
        ("💼 LinkedIn", f"https://www.linkedin.com/sharing/share-offsite/?url={share_url}"),
        ("📘 Facebook", f"https://www.facebook.com/sharer/sharer.php?u={share_url}"),
        ("✉️ Default Email App", f"mailto:?subject={encoded_title}&body={encoded_text}"),
        ("🔍 Google Search", f"https://www.google.com/search?q={encoded_title}"),
        ("🌐 Chrome Browser", "https://www.google.com/chrome/"),
        ("🤖 ChatGPT", f"https://chatgpt.com/?q={encoded_text}"),
        ("✨ Gemini AI", "https://gemini.google.com/app"),
        ("🧠 Claude AI", f"https://claude.ai/new?q={encoded_text}"),
    ]
    for label, url in platforms:
        st.link_button(label, url, use_container_width=True)


@st.dialog("📤 Share Document")
def open_share_modal(doc_title: str, content_preview: str):
    st.markdown(f"**File:** `{doc_title}`")
    _render_share_platforms(doc_title, content_preview)


# ==========================================
# 3. SINGLE UNIFIED DROPDOWN MENU (⋮ Actions ▼)
# ==========================================

def render_three_option_bar(doc_title: str, content_text: str, key_prefix: str, pdf_bytes: bytes = None):
    """
    Single compact dropdown box with an arrow (⋮ Actions ▼).
    Clicking opens nested sub-menus for:
      1. Download ▸ (PDF / Word)
      2. Share ▸ (WhatsApp, Gmail, Messenger, Telegram, ChatGPT, Gemini, etc.)
      3. Copy Link ▸
      4. Save to Library
    """
    with st.popover(f"⋮  {doc_title[:28]}  —  Actions ▼", use_container_width=False):
        # 1. DOWNLOAD SUB-MENU
        with st.expander("⬇️  Download  ▸", expanded=False):
            if pdf_bytes is not None:
                st.download_button(
                    label="📄 Download PDF (.pdf)",
                    data=pdf_bytes,
                    file_name=f"{doc_title.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    key=f"{key_prefix}_raw_pdf",
                    use_container_width=True
                )
            else:
                st.download_button(
                    label="📄 Download as PDF (.pdf)",
                    data=create_pdf_file(doc_title, content_text),
                    file_name=f"{doc_title.replace(' ', '_')}.pdf",
                    mime="application/pdf",
                    key=f"{key_prefix}_dl_pdf",
                    use_container_width=True
                )
                st.download_button(
                    label="📝 Download as Word (.docx)",
                    data=create_word_file(doc_title, content_text),
                    file_name=f"{doc_title.replace(' ', '_')}.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    key=f"{key_prefix}_dl_word",
                    use_container_width=True
                )

        # 2. SHARE SUB-MENU
        with st.expander("📤  Share via Apps & AI  ▸", expanded=False):
            _render_share_platforms(doc_title, content_text)

        # 3. COPY LINK SUB-MENU
        with st.expander("🔗  Copy Link  ▸", expanded=False):
            share_link = f"https://propdfstudio.ai/share/{urllib.parse.quote(doc_title.replace(' ', '-'))}"
            st.code(share_link, language=None)
            st.caption("Click the copy icon on the right side of the box above.")

        # 4. SAVE TO LIBRARY
        if st.button("💾  Save to Library", key=f"{key_prefix}_save", use_container_width=True):
            if "saved_docs" not in st.session_state:
                st.session_state.saved_docs = []
            st.session_state.saved_docs.append({
                "title": doc_title,
                "content": content_text,
                "pinned": False,
                "pdf_bytes": pdf_bytes
            })
            st.toast(f"✅ Saved '{doc_title}' to Saved Library!")


# ==========================================
# 4. GEMINI-STYLE SINGLE MENU FOR SAVED LIBRARY ITEMS
# ==========================================

def render_library_item_menu(idx: int, item: dict):
    """
    Single Gemini-style menu button (⋮ ▼) per saved item containing:
    Rename, Pin/Unpin, Delete, Download ▸, Share ▸, Copy Link ▸
    """
    pin_icon = "📌 " if item.get("pinned") else "📄 "
    col_title, col_menu = st.columns([4, 1.3])

    with col_title:
        st.markdown(f"#### {pin_icon}{item['title']}")

    with col_menu:
        with st.popover("⋮  Options ▼", use_container_width=True):
            # Rename
            with st.expander("✏️  Rename  ▸", expanded=False):
                new_name = st.text_input("New File Name", value=item["title"], key=f"lib_rn_in_{idx}")
                if st.button("Apply Name", key=f"lib_rn_bt_{idx}", use_container_width=True):
                    if new_name.strip():
                        st.session_state.saved_docs[idx]["title"] = new_name.strip()
                        st.rerun()

            # Pin / Unpin
            pin_text = "📍  Unpin from Top" if item.get("pinned") else "📌  Pin to Top"
            if st.button(pin_text, key=f"lib_pn_bt_{idx}", use_container_width=True):
                st.session_state.saved_docs[idx]["pinned"] = not item.get("pinned", False)
                st.rerun()

            # Download Sub-menu
            with st.expander("⬇️  Download  ▸", expanded=False):
                if item.get("pdf_bytes") is not None:
                    st.download_button(
                        label="📄 Download PDF (.pdf)",
                        data=item["pdf_bytes"],
                        file_name=f"{item['title'].replace(' ', '_')}.pdf",
                        mime="application/pdf",
                        key=f"lib_dl_raw_{idx}",
                        use_container_width=True
                    )
                else:
                    st.download_button(
                        label="📄 Download as PDF (.pdf)",
                        data=create_pdf_file(item["title"], item.get("content", "")),
                        file_name=f"{item['title'].replace(' ', '_')}.pdf",
                        mime="application/pdf",
                        key=f"lib_dl_pdf_{idx}",
                        use_container_width=True
                    )
                    st.download_button(
                        label="📝 Download as Word (.docx)",
                        data=create_word_file(item["title"], item.get("content", "")),
                        file_name=f"{item['title'].replace(' ', '_')}.docx",
                        mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                        key=f"lib_dl_word_{idx}",
                        use_container_width=True
                    )

            # Share Sub-menu
            with st.expander("📤  Share  ▸", expanded=False):
                _render_share_platforms(item["title"], item.get("content", item["title"]))

            # Copy Link Sub-menu
            with st.expander("🔗  Copy Link  ▸", expanded=False):
                link = f"https://propdfstudio.ai/share/{urllib.parse.quote(item['title'].replace(' ', '-'))}"
                st.code(link, language=None)

            st.divider()
            # Delete
            if st.button("🗑️  Delete File", key=f"lib_dl_bt_{idx}", use_container_width=True):
                st.session_state.saved_docs.pop(idx)
                st.rerun()