import streamlit as st
import urllib.parse
from pdf_engine import (
    fetch_pdf_from_url,
    get_pdf_info,
    search_chapters_or_topics,
    search_line_with_position,
    remove_page_range,
    add_merge_pdfs,
    split_pdf_into_parts,
    extract_all_text,
    extract_images_and_diagrams,
)
from ai_studio import (
    generate_summary,
    generate_important_points,
    extract_difficult_things,
    generate_important_questions,
    generate_practice_questions,
    translate_document_text,
)
from export_hub import render_three_option_bar, open_share_modal, render_library_item_menu

st.set_page_config(page_title="Pro PDF Studio AI", page_icon="📄", layout="wide", initial_sidebar_state="expanded")

defaults = {
    "authenticated": False,
    "user_mode": "Guest",
    "user_email": "",
    "plan": "Free",
    "theme": "Midnight Dark",
    "accent_color": "#2563EB",
    "ui_lang": "English",
    "font_scale": "Medium (16px)",
    "auto_save": True,
    "watermark_enabled": False,
    "notifications_enabled": True,
    "gemini_api_key": "",
    "active_pdf_bytes": None,
    "active_pdf_name": "",
    "extracted_text": "",
    "saved_docs": [],
    "active_section": "1. Upload & Browser Import"
}
for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

THEMES = {
    "Midnight Dark": {"bg": "#0F172A", "card": "#1E293B", "sidebar": "#0B1120", "text": "#F8FAFC", "border": "#334155"},
    "Obsidian Black": {"bg": "#09090B", "card": "#18181B", "sidebar": "#000000", "text": "#FAFAFA", "border": "#27272A"},
    "Deep Navy": {"bg": "#0A192F", "card": "#112240", "sidebar": "#020C1B", "text": "#E6F1FF", "border": "#233554"},
    "Charcoal Slate": {"bg": "#1E1E2E", "card": "#2A2A3C", "sidebar": "#161622", "text": "#CDD6F4", "border": "#45475A"},
    "Pure Daylight": {"bg": "#F8FAFC", "card": "#FFFFFF", "sidebar": "#F1F5F9", "text": "#0F172A", "border": "#CBD5E1"},
    "Warm Ivory": {"bg": "#FAF8F5", "card": "#FFFFFF", "sidebar": "#F3EFEA", "text": "#1C1917", "border": "#D6D3D1"},
    "Mint Breeze": {"bg": "#F0FDF4", "card": "#FFFFFF", "sidebar": "#DCFCE7", "text": "#064E3B", "border": "#86EFAC"},
}

ACCENT_COLORS = {
    "Royal Blue": "#2563EB", "Emerald Green": "#059669", "Deep Purple": "#7C3AED",
    "Crimson Red": "#DC2626", "Amber Gold": "#D97706", "Teal Cyan": "#0D9488",
    "Indigo Night": "#4F46E5", "Rose Pink": "#E11D48", "Cobalt Blue": "#1D4ED8",
    "Forest Green": "#15803D", "Burnt Orange": "#EA580C", "Magenta Plum": "#C026D3",
    "Ocean Sky": "#0284C7", "Slate Steel": "#475569", "Ruby Wine": "#9F1239",
    "Electric Violet": "#6D28D9", "Pine Jade": "#047857", "Bronze Copper": "#B45309",
}

LANGUAGES_36 = [
    "English", "Urdu (اردو)", "Arabic (العربية)", "Hindi (हिन्दी)", "Punjabi (پنجابی)",
    "Pashto (پښتو)", "Sindhi (سنڌي)", "Persian (فارسی)", "Turkish (Türkçe)", "French (Français)",
    "Spanish (Español)", "German (Deutsch)", "Italian (Italiano)", "Portuguese (Português)",
    "Russian (Русский)", "Chinese Simplified (简体中文)", "Chinese Traditional (繁體中文)",
    "Japanese (日本語)", "Korean (한국어)", "Bengali (বাংলা)", "Tamil (தமிழ்)", "Telugu (తెలుగు)",
    "Marathi (मराठी)", "Gujarati (ગુજરાતી)", "Indonesian (Bahasa Indonesia)", "Malay (Bahasa Melayu)",
    "Thai (ไทย)", "Vietnamese (Tiếng Việt)", "Dutch (Nederlands)", "Polish (Polski)",
    "Ukrainian (Українська)", "Swedish (Svenska)", "Norwegian (Norsk)", "Greek (Ελληνικά)",
    "Swahili (Kiswahili)", "Filipino (Tagalog)"
]


def apply_high_contrast_theme():
    t = THEMES.get(st.session_state.theme, THEMES["Midnight Dark"])
    accent = st.session_state.accent_color
    font_px = "14px" if "Small" in st.session_state.font_scale else ("18px" if "Large" in st.session_state.font_scale else "16px")

    st.markdown(f"""
    <style>
        html, body, .stApp {{
            background-color: {t['bg']} !important;
            color: {t['text']} !important;
            font-size: {font_px};
        }}
        [data-testid="stSidebar"] {{
            background-color: {t['sidebar']} !important;
            border-right: 2px solid {t['border']};
        }}
        h1, h2, h3, h4, h5, h6, p, label, span, div, li {{
            color: {t['text']} !important;
        }}
        /* Eliminate ALL white bars in Selectbox, Inputs, Alerts & Expanders */
        [data-baseweb="select"], [data-baseweb="select"] > div, [data-baseweb="select"] * ,
        .stTextInput input, .stNumberInput input, .stTextArea textarea,
        div[data-baseweb="base-input"], div[data-baseweb="input"] {{
            background-color: {t['card']} !important;
            color: {t['text']} !important;
            border-color: {t['border']} !important;
        }}
        ul[role="listbox"], li[role="option"] {{
            background-color: {t['card']} !important;
            color: {t['text']} !important;
        }}
        [data-testid="stAlert"], [data-testid="stNotification"] {{
            background-color: {t['card']} !important;
            color: {t['text']} !important;
            border: 1.5px solid {accent} !important;
            border-radius: 10px !important;
        }}
        [data-testid="stExpander"] {{
            background-color: {t['card']} !important;
            border: 1.5px solid {t['border']} !important;
            border-radius: 10px !important;
        }}
        [data-testid="stFileUploaderDropzone"] {{
            background-color: {t['card']} !important;
            border: 2px dashed {accent} !important;
        }}
        .stButton > button, .stDownloadButton > button, .stLinkButton > a, [data-testid="stPopover"] > button {{
            background-color: {accent} !important;
            color: #FFFFFF !important;
            border: 1px solid {accent} !important;
            border-radius: 8px !important;
            font-weight: 700 !important;
        }}
        .stButton > button *, .stDownloadButton > button *, .stLinkButton > a *, [data-testid="stPopover"] > button * {{
            color: #FFFFFF !important;
        }}
        .studio-card {{
            background-color: {t['card']};
            border: 1.5px solid {t['border']};
            border-radius: 12px;
            padding: 16px;
            margin-bottom: 12px;
        }}
        .badge {{
            background-color: {accent};
            color: #FFFFFF !important;
            padding: 4px 12px;
            border-radius: 20px;
            font-weight: bold;
        }}
    </style>
    """, unsafe_allow_html=True)


apply_high_contrast_theme()

# LOGIN & DEMO GATEWAY
if not st.session_state.authenticated:
    c1, c2, c3 = st.columns([1, 1.4, 1])
    with c2:
        st.markdown("<div class='studio-card' style='text-align:center;'><h1>📄 Pro PDF Studio AI</h1><p>Enterprise PDF Intelligence, Splitter & AI Assistant</p></div>", unsafe_allow_html=True)
        with st.container(border=True):
            st.subheader("🔐 Account Login")
            email = st.text_input("Email Address", placeholder="student@uos.edu.pk")
            password = st.text_input("Password", type="password", placeholder="••••••••")
            b1, b2 = st.columns(2)
            with b1:
                if st.button("Login to Workspace", use_container_width=True):
                    if email and len(password) >= 4:
                        st.session_state.authenticated = True
                        st.session_state.user_mode = "Registered Member"
                        st.session_state.user_email = email
                        st.rerun()
                    else:
                        st.error("Enter a valid email and 4+ character password.")
            with b2:
                if st.button("🚀 Demo Mode (No Password)", use_container_width=True):
                    st.session_state.authenticated = True
                    st.session_state.user_mode = "Demo Guest"
                    st.session_state.user_email = "demo@propdfstudio.ai"
                    st.rerun()
    st.stop()

# SIDEBAR
with st.sidebar:
    st.markdown(f"### 👤 {st.session_state.user_mode}")
    st.caption(f"📧 {st.session_state.user_email}")
    st.markdown(f"<span class='badge'>Plan: {st.session_state.plan}</span>", unsafe_allow_html=True)
    st.divider()

    with st.expander("🔑 Gemini AI API Key", expanded=False):
        st.session_state.gemini_api_key = st.text_input("Google Gemini API Key", value=st.session_state.gemini_api_key, type="password", placeholder="AIzaSy...")

    with st.expander("🔔 Notifications & Updates (3 New)", expanded=False):
        st.checkbox("Desktop Alerts", value=st.session_state.notifications_enabled)
        st.info("🆕 **v3.1 Update:** Fixed all white bars & unhid all PDF/AI tools!")

    with st.expander("⚙️ Settings (Themes, Colors, Languages)", expanded=True):
        theme_choice = st.selectbox("🎨 Theme Mode (7)", list(THEMES.keys()), index=list(THEMES.keys()).index(st.session_state.theme))
        if theme_choice != st.session_state.theme:
            st.session_state.theme = theme_choice
            st.rerun()

        curr_col = [k for k, v in ACCENT_COLORS.items() if v == st.session_state.accent_color][0]
        color_choice = st.selectbox("🖌️ Accent Color (18)", list(ACCENT_COLORS.keys()), index=list(ACCENT_COLORS.keys()).index(curr_col))
        if ACCENT_COLORS[color_choice] != st.session_state.accent_color:
            st.session_state.accent_color = ACCENT_COLORS[color_choice]
            st.rerun()

        st.session_state.ui_lang = st.selectbox("🌍 Language (36)", LANGUAGES_36, index=LANGUAGES_36.index(st.session_state.ui_lang) if st.session_state.ui_lang in LANGUAGES_36 else 0)
        font_choice = st.selectbox("🔠 Font Size", ["Small (14px)", "Medium (16px)", "Large (18px)"], index=["Small (14px)", "Medium (16px)", "Large (18px)"].index(st.session_state.font_scale))
        if font_choice != st.session_state.font_scale:
            st.session_state.font_scale = font_choice
            st.rerun()
        st.session_state.auto_save = st.toggle("💾 Auto-Save Outputs", value=st.session_state.auto_save)
        st.session_state.watermark_enabled = st.toggle("🛡️ Export Watermark", value=st.session_state.watermark_enabled)

    with st.expander("💎 Plans (Free / Pro / Paid)", expanded=False):
        st.markdown("**Free ($0):** Basic Tools | **Pro ($9):** Unlimited AI | **Paid ($29):** Enterprise")
        new_plan = st.selectbox("Select Plan", ["Free", "Pro", "Paid Enterprise"], index=["Free", "Pro", "Paid Enterprise"].index(st.session_state.plan))
        if st.button("Update Plan", use_container_width=True):
            st.session_state.plan = new_plan
            st.rerun()

    if st.button("🚪 Logout", use_container_width=True):
        st.session_state.authenticated = False
        st.rerun()

        # TOP NAVIGATION BAR (ALL 5 SECTIONS CLEARLY VISIBLE & HIGHLIGHTED)
st.markdown("<div class='studio-card'><h2>📄 Pro PDF Studio AI — Complete Workspace</h2></div>", unsafe_allow_html=True)

nav_items = [
    "1. Upload & Browser Import",
    "2. Search & Page Tools",
    "3. Extract, AI Study & Translate",
    "4. Export & Share Hub",
    "5. Saved Library"
]
nav_cols = st.columns(5)
for i, nav_label in enumerate(nav_items):
    with nav_cols[i]:
        if st.button(nav_label, key=f"nav_btn_{i}", use_container_width=True):
            st.session_state.active_section = nav_label

st.divider()
sec = st.session_state.active_section

# ==========================================
# SECTION 1: UPLOAD & BROWSER / URL IMPORT
# ==========================================
if sec == "1. Upload & Browser Import":
    st.subheader("📂 1. Upload from Device or Import from Google Browser")
    c1, c2 = st.columns(2)
    with c1:
        with st.container(border=True):
            st.markdown("### 💻 Upload Local PDF")
            up_file = st.file_uploader("Select PDF File", type=["pdf"])
            if up_file:
                st.session_state.active_pdf_bytes = up_file.read()
                st.session_state.active_pdf_name = up_file.name
                st.session_state.extracted_text = extract_all_text(st.session_state.active_pdf_bytes)
                st.success(f"Loaded: {up_file.name}")
    with c2:
        with st.container(border=True):
            st.markdown("### 🌐 Google Search & Direct URL Import")
            q = st.text_input("Search PDF on Google Browser", placeholder="e.g. Operating Systems book filetype:pdf")
            if q:
                st.link_button("🔍 Search on Google Browser", f"https://www.google.com/search?q={urllib.parse.quote(q + ' filetype:pdf')}", use_container_width=True)
            url = st.text_input("Paste Direct PDF Link (URL)", placeholder="https://example.com/file.pdf")
            if st.button("⬇️ Load PDF from Link", use_container_width=True) and url:
                try:
                    b = fetch_pdf_from_url(url)
                    st.session_state.active_pdf_bytes = b
                    st.session_state.active_pdf_name = url.split("/")[-1] or "Web_PDF.pdf"
                    st.session_state.extracted_text = extract_all_text(b)
                    st.success("PDF Loaded from Browser URL!")
                except Exception as e:
                    st.error(f"Error: {e}")

    if st.session_state.active_pdf_bytes:
        info = get_pdf_info(st.session_state.active_pdf_bytes)
        st.markdown(f"<div class='studio-card'><h4>📊 File: {st.session_state.active_pdf_name} | Total Pages: {info['total_pages']} | Title: {info['title']}</h4></div>", unsafe_allow_html=True)

# ==========================================
# SECTION 2: SEARCH, SPLIT, REMOVE & ADD PAGES
# ==========================================
elif sec == "2. Search & Page Tools":
    if not st.session_state.active_pdf_bytes:
        st.warning("⚠️ Please upload or import a PDF in Section 1 first.")
    else:
        pdf_bytes = st.session_state.active_pdf_bytes
        total_pg = get_pdf_info(pdf_bytes)["total_pages"]
        st.markdown(f"<div class='studio-card'><h4>📘 Active PDF: {st.session_state.active_pdf_name} — Total Pages: {total_pg}</h4></div>", unsafe_allow_html=True)

        # Row 1: Chapter Finder & Line Position Locator
        r1c1, r1c2 = st.columns(2)
        with r1c1:
            with st.container(border=True):
                st.markdown("### 📑 Chapter / Topic Start & End Finder")
                ch_q = st.text_input("Chapter or Topic Name", placeholder="Enter chapter name...")
                if st.button("Find Chapter Pages", use_container_width=True) and ch_q:
                    res = search_chapters_or_topics(pdf_bytes, ch_q)
                    if res:
                        for item in res:
                            st.success(f"**{item['chapter_name']}** → Start: **Page {item['start_page']}** | End: **Page {item['end_page']}**")
                    else:
                        st.warning("Chapter not found.")
        with r1c2:
            with st.container(border=True):
                st.markdown("### 🎯 Line & Page Position Locator (Upper / Middle / Lower)")
                ln_q = st.text_input("Search Exact Line", placeholder="Type line from book...")
                if st.button("Find Exact Page & Position", use_container_width=True) and ln_q:
                    matches = search_line_with_position(pdf_bytes, ln_q)
                    if matches:
                        for m in matches[:15]:
                            st.success(f"**Page {m['page_number']}** → Location: **{m['position']}**")
                    else:
                        st.warning("Line not found.")

        # Row 2: Divide into N Parts, Remove Pages, Add/Merge Pages
        r2c1, r2c2, r2c3 = st.columns(3)
        with r2c1:
            with st.container(border=True):
                st.markdown("### ✂️ Divide PDF into Parts (2, 3, 4, N)")
                n_parts = st.number_input("How many equal parts?", min_value=2, max_value=max(2, total_pg), value=2)
                if st.button("Divide PDF Now", use_container_width=True):
                    st.session_state["split_parts"] = split_pdf_into_parts(pdf_bytes, int(n_parts))
                if "split_parts" in st.session_state:
                    for idx, p in enumerate(st.session_state["split_parts"]):
                        st.markdown(f"**{p['part_name']} ({p['page_range']})**")
                        render_three_option_bar(p["part_name"].replace(".pdf", ""), p["page_range"], f"sp_{idx}", pdf_bytes=p["bytes"])

        with r2c2:
            with st.container(border=True):
                st.markdown("### ➖ Remove Page Range (e.g. 50 to 60)")
                p_from = st.number_input("Start Page to Remove", min_value=1, max_value=total_pg, value=1)
                p_to = st.number_input("End Page to Remove", min_value=1, max_value=total_pg, value=min(2, total_pg))
                if st.button("Remove Pages & Return PDF", use_container_width=True):
                    try:
                        st.session_state["trimmed_pdf"] = remove_page_range(pdf_bytes, int(p_from), int(p_to))
                        st.success(f"Removed pages {p_from} to {p_to}!")
                    except ValueError:
                        st.warning("⚠️ Cannot delete all pages. At least one page must remain in the PDF.")
                if "trimmed_pdf" in st.session_state:
                    render_three_option_bar(f"Trimmed_{st.session_state.active_pdf_name}", "Trimmed PDF", "trm_pdf", pdf_bytes=st.session_state["trimmed_pdf"])

        with r2c3:
            with st.container(border=True):
                st.markdown("### ➕ Add / Merge New Pages")
                add_file = st.file_uploader("Select PDF to Add", type=["pdf"], key="add_pdf_up")
                pos = st.selectbox("Insert Position", ["end", "start"])
                if st.button("Add Pages & Return New PDF", use_container_width=True) and add_file:
                    st.session_state["merged_pdf"] = add_merge_pdfs(pdf_bytes, add_file.read(), position=pos)
                    st.success(f"New Total Pages: {get_pdf_info(st.session_state['merged_pdf'])['total_pages']}")
                if "merged_pdf" in st.session_state:
                    render_three_option_bar(f"Merged_{st.session_state.active_pdf_name}", "Merged PDF", "mrg_pdf", pdf_bytes=st.session_state["merged_pdf"])

# ==========================================
# SECTION 3: EXTRACT (TEXT/IMAGES/DIAGRAMS), AI STUDY & TRANSLATE
# ==========================================
elif sec == "3. Extract, AI Study & Translate":
    if not st.session_state.active_pdf_bytes:
        st.warning("⚠️ Please upload or import a PDF in Section 1 first.")
    else:
        # Part A: Text, Image & Diagram Extraction
        st.subheader("🖼️ Part A: Extract Text, Images & Diagrams")
        ex1, ex2 = st.columns(2)
        with ex1:
            with st.container(border=True):
                st.markdown("### 📝 Extracted Text")
                st.text_area("Document Text", value=st.session_state.extracted_text, height=220)
                render_three_option_bar("Extracted_Text", st.session_state.extracted_text, "ext_t")
        with ex2:
            with st.container(border=True):
                st.markdown("### 📊 Extracted Images & Diagrams")
                if st.button("Extract All Images & Diagrams Now", use_container_width=True):
                    imgs, z_bytes = extract_images_and_diagrams(st.session_state.active_pdf_bytes)
                    st.session_state["ext_imgs"] = imgs
                    st.session_state["ext_zip"] = z_bytes
                if "ext_imgs" in st.session_state:
                    st.success(f"Extracted {len(st.session_state['ext_imgs'])} Images & Diagrams!")
                    if st.session_state["ext_imgs"]:
                        st.download_button("📦 Download All Images/Diagrams (ZIP)", st.session_state["ext_zip"], "Images_Diagrams.zip", "application/zip", use_container_width=True)
                        for im in st.session_state["ext_imgs"][:4]:
                            st.image(im["bytes"], caption=im["filename"], width=220)

        st.divider()

        # Part B: All 5 AI Study Generators + Any-Language Translation Visible Together
        st.subheader("🤖 Part B: AI Study Generators & Any-Language Translation")
        ai_c1, ai_c2 = st.columns([1.3, 1])

        with ai_c1:
            with st.container(border=True):
                st.markdown("### 🧠 Generate Notes, Difficult Things & Questions")
                b_row1 = st.columns(3)
                b_row2 = st.columns(2)
                chosen_task = None
                if b_row1[0].button("📋 Summary", use_container_width=True):
                    chosen_task = "Summary"
                if b_row1[1].button("⭐ Important Points", use_container_width=True):
                    chosen_task = "Important Points"
                if b_row1[2].button("🧩 Difficult Things", use_container_width=True):
                    chosen_task = "Difficult Things"
                if b_row2[0].button("❓ Important Questions", use_container_width=True):
                    chosen_task = "Important Questions"
                if b_row2[1].button("📝 Practice Questions / Quiz", use_container_width=True):
                    chosen_task = "Practice Questions"

                if chosen_task:
                    with st.spinner(f"Generating {chosen_task}..."):
                        key = st.session_state.gemini_api_key
                        txt = st.session_state.extracted_text
                        if chosen_task == "Summary":
                            out = generate_summary(key, txt)
                        elif chosen_task == "Important Points":
                            out = generate_important_points(key, txt)
                        elif chosen_task == "Difficult Things":
                            out = extract_difficult_things(key, txt)
                        elif chosen_task == "Important Questions":
                            out = generate_important_questions(key, txt)
                        else:
                            out = generate_practice_questions(key, txt)
                        st.session_state["ai_out"] = out
                        st.session_state["ai_title"] = chosen_task
                        if st.session_state.auto_save:
                            st.session_state.saved_docs.append({"title": f"{chosen_task} - {st.session_state.active_pdf_name}", "content": out, "pinned": False, "pdf_bytes": None})

        with ai_c2:
            with st.container(border=True):
                st.markdown("### 🌍 Translate PDF into Any Language")
                t_lang = st.selectbox("Select Target Language", LANGUAGES_36, index=1)
                if st.button("🌐 Translate Document Now", use_container_width=True):
                    with st.spinner(f"Translating to {t_lang}..."):
                        tr_out = translate_document_text(st.session_state.gemini_api_key, st.session_state.extracted_text, t_lang)
                        st.session_state["ai_out"] = tr_out
                        st.session_state["ai_title"] = f"Translated_{t_lang}"
                        if st.session_state.auto_save:
                            st.session_state.saved_docs.append({"title": f"Translation ({t_lang}) - {st.session_state.active_pdf_name}", "content": tr_out, "pinned": False, "pdf_bytes": None})

        if "ai_out" in st.session_state:
            st.markdown(f"<div class='studio-card'><h3>✅ {st.session_state['ai_title']}</h3></div>", unsafe_allow_html=True)
            st.markdown(st.session_state["ai_out"])
            render_three_option_bar(st.session_state["ai_title"], st.session_state["ai_out"], "ai_res_bar")

# ==========================================
# SECTION 4: EXPORT & SHARE HUB
# ==========================================
elif sec == "4. Export & Share Hub":
    st.subheader("📤 4. Export (PDF / Word), Copy Link & Share Hub")
    if st.session_state.extracted_text:
        render_three_option_bar(st.session_state.active_pdf_name or "Document", st.session_state.extracted_text, "hub_sec4")
    else:
        st.info("Load a PDF in Section 1 first to export or share.")

# ==========================================
# SECTION 5: SAVED LIBRARY (SINGLE GEMINI-STYLE MENU PER ITEM)
# ==========================================
elif sec == "5. Saved Library":
    st.subheader("💾 5. Saved Library")
    if st.session_state.active_pdf_bytes:
        if st.button("➕ Save Current PDF to Library"):
            st.session_state.saved_docs.append({
                "title": st.session_state.active_pdf_name,
                "content": st.session_state.extracted_text or "PDF Document",
                "pinned": False,
                "pdf_bytes": st.session_state.active_pdf_bytes
            })
            st.rerun()

    st.divider()
    if not st.session_state.saved_docs:
        st.info("No saved documents yet. Open any 'Actions ▼' menu and click 'Save to Library'.")
    else:
        indexed = list(enumerate(st.session_state.saved_docs))
        indexed.sort(key=lambda x: x[1].get("pinned", False), reverse=True)
        for idx, item in indexed:
            with st.container(border=True):
                render_library_item_menu(idx, item)
