"""
MemoryVerse AI - Streamlit Frontend (Layman-Friendly Redesign)
A clean, guided UI that any non-technical user can navigate.
"""
from __future__ import annotations
import json
import time
from typing import Any
import requests
import streamlit as st

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="MemoryVerse AI — Your Personal Document Brain",
    page_icon="🧠",
    layout="wide",
    initial_sidebar_state="expanded",
)

API_BASE = "http://localhost:8000"

DOC_TYPE_META = {
    "Project":       {"color": "#4e79a7", "icon": "🔧", "desc": "A project you built or contributed to"},
    "Skill":         {"color": "#f28e2b", "icon": "⚡", "desc": "A skill, course, or training"},
    "Certification": {"color": "#e15759", "icon": "🎓", "desc": "A certificate or credential"},
    "Internship":    {"color": "#76b7b2", "icon": "💼", "desc": "Internship or work experience"},
    "Achievement":   {"color": "#59a14f", "icon": "🏆", "desc": "An award or recognition"},
    "Academic":      {"color": "#edc948", "icon": "📚", "desc": "Academic records or transcripts"},
}
DOC_TYPES = list(DOC_TYPE_META.keys())

# ── Global CSS ───────────────────────────────────────────────────────────────
st.markdown("""
<style>
/* Import Google Font */
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] { font-family: 'Inter', sans-serif; }

/* Hero banner */
.hero-banner {
    background: linear-gradient(135deg, #1a1a2e 0%, #16213e 50%, #0f3460 100%);
    border-radius: 16px; padding: 32px 40px; margin-bottom: 24px;
    border: 1px solid #2a2a5a;
}
.hero-title { font-size: 2.4rem; font-weight: 700; color: #e0e0ff; margin: 0; }
.hero-sub   { font-size: 1.1rem; color: #9999cc; margin-top: 8px; }
.hero-badge {
    display:inline-block; background:#0f3460; border:1px solid #4444aa;
    color:#8888ff; border-radius:20px; padding:4px 14px; font-size:0.8rem;
    margin-top:12px;
}

/* Step cards */
.step-card {
    background: #1e1e3a; border-radius: 12px; padding: 20px;
    border-left: 4px solid #4e79a7; margin-bottom: 12px;
    transition: transform 0.2s;
}
.step-card:hover { transform: translateX(4px); }
.step-number {
    font-size: 1.8rem; font-weight: 800; color: #4e79a7;
    line-height: 1; margin-bottom: 6px;
}
.step-title { font-size: 1rem; font-weight: 600; color: #e0e0ff; }
.step-desc  { font-size: 0.85rem; color: #9999bb; margin-top: 4px; }

/* Doc type pill */
.doc-pill {
    display: inline-block; border-radius: 20px; padding: 3px 12px;
    font-size: 0.78rem; font-weight: 600; color: white; margin: 2px;
}

/* Info card */
.info-card {
    background: #1a2a1a; border: 1px solid #2a5a2a; border-radius: 10px;
    padding: 16px; margin-bottom: 8px;
}
.warn-card {
    background: #2a2a1a; border: 1px solid #5a5a2a; border-radius: 10px;
    padding: 16px; margin-bottom: 8px;
}

/* Chat bubbles */
.chat-user {
    background: #1e3a5f; border-left: 4px solid #4e79a7;
    border-radius: 0 12px 12px 0; padding: 14px 18px; margin-bottom: 6px;
}
.chat-ai {
    background: #1a2f1a; border-left: 4px solid #59a14f;
    border-radius: 0 12px 12px 0; padding: 14px 18px; margin-bottom: 6px;
}
.chat-label { font-size: 0.75rem; font-weight: 700; text-transform: uppercase;
              letter-spacing: 1px; margin-bottom: 6px; }
.chat-user .chat-label { color: #7aabef; }
.chat-ai   .chat-label { color: #7acf8a; }

/* Status dot */
.dot-green { color: #59a14f; font-size: 1.1rem; }
.dot-red   { color: #e15759; font-size: 1.1rem; }

/* Metric card */
.metric-box {
    background: #1e1e3a; border-radius: 10px; padding: 16px;
    text-align: center; border: 1px solid #2a2a5a;
}
.metric-val  { font-size: 2rem; font-weight: 700; color: #e0e0ff; }
.metric-lbl  { font-size: 0.8rem; color: #8888aa; margin-top: 4px; }

/* Tip box */
.tip-box {
    background: #1a1a2e; border: 1px dashed #4444aa; border-radius: 8px;
    padding: 12px 16px; font-size: 0.85rem; color: #9999cc;
}

/* Skill tag */
.skill-tag {
    display: inline-block; background: #2a2a4a; color: #aaaaff;
    border-radius: 6px; padding: 2px 10px; margin: 2px; font-size: 0.8rem;
}
</style>
""", unsafe_allow_html=True)

# ── API helpers ───────────────────────────────────────────────────────────────
def api_get(path: str, params: dict | None = None, silent: bool = False) -> Any:
    try:
        r = requests.get(f"{API_BASE}{path}", params=params, timeout=30)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        if not silent:
            st.error("⚠️ Cannot reach the backend. Make sure you launched the app via **start_memoryverse.bat**.")
        return None
    except Exception as exc:
        if not silent:
            st.error(f"API error: {exc}")
        return None

def api_post_json(path: str, payload: dict) -> Any:
    try:
        r = requests.post(f"{API_BASE}{path}", json=payload, timeout=120)
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot reach the backend. Make sure you launched the app via **start_memoryverse.bat**.")
        return None
    except Exception as exc:
        st.error(f"API error: {exc}")
        return None

def api_post_file(path: str, file_obj, filename: str) -> Any:
    try:
        r = requests.post(
            f"{API_BASE}{path}",
            files={"file": (filename, file_obj, "application/octet-stream")},
            timeout=180,
        )
        r.raise_for_status()
        return r.json()
    except requests.exceptions.ConnectionError:
        st.error("⚠️ Cannot reach the backend. Make sure you launched the app via **start_memoryverse.bat**.")
        return None
    except Exception as exc:
        st.error(f"Upload error: {exc}")
        return None

def doc_pill(doc_type: str) -> str:
    meta = DOC_TYPE_META.get(doc_type, {"color": "#555", "icon": "📄"})
    return (f'<span class="doc-pill" style="background:{meta["color"]}">'
            f'{meta["icon"]} {doc_type}</span>')

def skill_tags(skills: list[str]) -> str:
    return " ".join(f'<span class="skill-tag">{s}</span>' for s in skills[:12])

# ── Sidebar ───────────────────────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 🧠 MemoryVerse AI")
    st.caption("Your personal document brain")
    st.markdown("---")

    # Backend status
    health = api_get("/health", silent=True)
    if health:
        graph_stats = health.get("graph", {})
        vs_stats    = health.get("vector_store", {})
        n_docs = graph_stats.get("node_count", 0)
        n_rels = graph_stats.get("edge_count", 0)
        st.markdown('<span class="dot-green">●</span> **System online**', unsafe_allow_html=True)
        st.markdown(f"""
        <div style="display:flex;gap:12px;margin-top:10px;">
            <div class="metric-box" style="flex:1">
                <div class="metric-val">{n_docs}</div>
                <div class="metric-lbl">Documents</div>
            </div>
            <div class="metric-box" style="flex:1">
                <div class="metric-val">{n_rels}</div>
                <div class="metric-lbl">Connections</div>
            </div>
        </div>
        """, unsafe_allow_html=True)
        st.markdown(f"<br><small style='color:#666'>AI model: `{vs_stats.get('embed_model','N/A')}`</small>",
                    unsafe_allow_html=True)
    else:
        st.markdown('<span class="dot-red">●</span> **Backend offline**', unsafe_allow_html=True)
        st.markdown("""
        <div class="warn-card">
        <b>How to fix:</b><br>
        Double-click <code>start_memoryverse.bat</code> in the project folder to start everything.
        </div>
        """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("### 📖 How it works")
    st.markdown("""
    1. **Upload** your documents (PDFs, Word files, images)
    2. **AI reads** and understands them automatically
    3. **Timeline** shows your career journey
    4. **Graph** reveals hidden connections
    5. **Chat** to ask any question about your docs
    """)
    st.markdown("---")
    st.markdown("""
    <div class="tip-box">
    💡 <b>Tip:</b> Start by uploading 3–5 documents — a certificate, a resume, and an internship letter — to see the magic!
    </div>
    """, unsafe_allow_html=True)

# ── Hero banner ───────────────────────────────────────────────────────────────
st.markdown("""
<div class="hero-banner">
    <div class="hero-title">🧠 MemoryVerse AI</div>
    <div class="hero-sub">Upload your certificates, resumes, and project reports —<br>
    AI organises them, finds hidden connections, and answers your questions.</div>
    <div class="hero-badge">✨ Powered by local AI — your data never leaves your computer</div>
</div>
""", unsafe_allow_html=True)

# Show first-time guide if no documents yet
if health and health.get("graph", {}).get("node_count", 0) == 0:
    st.markdown("### 👋 Welcome! Here's how to get started:")
    c1, c2, c3, c4 = st.columns(4)
    steps = [
        ("1", "📤 Upload", "Go to the **Upload** tab and drop in a PDF or Word file — like a certificate or resume."),
        ("2", "⏳ Wait", "The AI reads and understands your document in about 30–60 seconds."),
        ("3", "🔍 Explore", "Check the **Timeline** and **Graph** tabs to see your career story come alive."),
        ("4", "💬 Ask", "Use **Chat Search** to ask things like *\"What are my Python skills?\"*"),
    ]
    for col, (num, title, desc) in zip([c1,c2,c3,c4], steps):
        with col:
            st.markdown(f"""
            <div class="step-card">
                <div class="step-number">{num}</div>
                <div class="step-title">{title}</div>
                <div class="step-desc">{desc}</div>
            </div>
            """, unsafe_allow_html=True)
    st.markdown("---")

# ── Tabs ──────────────────────────────────────────────────────────────────────
tab1, tab2, tab3, tab4 = st.tabs([
    "📤  Upload Documents",
    "📅  My Timeline",
    "🕸️  Connections Map",
    "💬  Ask AI",
])

# ══════════════════════════════════════════════════════════════════════════════
# TAB 1 — UPLOAD
# ══════════════════════════════════════════════════════════════════════════════
with tab1:
    st.markdown("## 📤 Upload Your Documents")
    st.markdown(
        "Drop in any personal document below. The AI will **automatically read it, "
        "identify what type it is, extract key details, and add it to your knowledge base.**"
    )

    # Supported types visual guide
    st.markdown("#### What can I upload?")
    cols = st.columns(len(DOC_TYPE_META))
    for col, (dtype, meta) in zip(cols, DOC_TYPE_META.items()):
        with col:
            st.markdown(f"""
            <div style="background:{meta['color']}22;border:1px solid {meta['color']}55;
                        border-radius:10px;padding:12px;text-align:center;">
                <div style="font-size:1.8rem">{meta['icon']}</div>
                <div style="font-weight:600;color:#e0e0ff;font-size:0.85rem">{dtype}</div>
                <div style="font-size:0.72rem;color:#999;margin-top:4px">{meta['desc']}</div>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # Upload method toggle
    method = st.radio(
        "Choose how to add a document:",
        ["📁  Upload a file from my computer", "🌐  Paste a website link (URL)"],
        horizontal=True,
        label_visibility="visible",
    )
    st.markdown("---")

    if "📁" in method:
        st.markdown("#### 📁 Drop your file below")
        st.markdown('<div class="tip-box">💡 Supported: PDF, Word (.docx), Images (PNG, JPG). Max recommended size: 10 MB.</div>', unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

        uploaded = st.file_uploader(
            "Drag & drop a file here, or click to browse",
            type=["pdf","docx","doc","png","jpg","jpeg","tiff","bmp","webp"],
            label_visibility="collapsed",
        )

        if uploaded:
            sz_kb = uploaded.size / 1024
            sz_str = f"{sz_kb:.0f} KB" if sz_kb < 1024 else f"{sz_kb/1024:.1f} MB"
            st.markdown(f"""
            <div class="info-card">
            📄 <b>{uploaded.name}</b> &nbsp;·&nbsp; {sz_str}<br>
            <small style="color:#888">Ready to upload — click the button below when ready</small>
            </div>
            """, unsafe_allow_html=True)

            if st.button("🚀 Process this document", type="primary", use_container_width=True):
                with st.status("🤖 AI is reading your document…", expanded=True) as status:
                    st.write("📖 Extracting text from file…")
                    result = api_post_file("/ingest", uploaded, uploaded.name)
                    if result:
                        st.write("🧠 Identifying document type and details…")
                        time.sleep(0.5)
                        st.write("🔗 Finding connections to your other documents…")
                        time.sleep(0.5)
                        status.update(label="✅ Document processed successfully!", state="complete")

                if result:
                    ext = result.get("extracted", {})
                    meta = DOC_TYPE_META.get(ext.get("doc_type","Academic"), {"color":"#555","icon":"📄"})
                    st.markdown(f"""
                    <div style="background:{meta['color']}22;border:2px solid {meta['color']};
                                border-radius:12px;padding:20px;margin-top:16px;">
                        <div style="font-size:1.5rem;margin-bottom:8px">{meta['icon']} Document Added!</div>
                        <div style="font-size:1.1rem;font-weight:700;color:#e0e0ff">{ext.get('title','Untitled')}</div>
                        <div style="margin-top:4px">{doc_pill(ext.get('doc_type','Academic'))}</div>
                    </div>
                    """, unsafe_allow_html=True)

                    st.markdown("<br>", unsafe_allow_html=True)
                    c1, c2, c3 = st.columns(3)
                    c1.metric("📅 Date", ext.get("date") or "Not found")
                    c2.metric("🏢 Organization", ext.get("organization") or "Not found")
                    c3.metric("🆔 Document ID", f"#{result.get('doc_id','?')}")

                    if ext.get("summary"):
                        st.markdown("**📝 What the AI understood:**")
                        st.info(ext["summary"])

                    skills = ext.get("skills", [])
                    if skills:
                        st.markdown("**⚡ Skills detected:**")
                        st.markdown(skill_tags(skills), unsafe_allow_html=True)

    else:  # URL method
        st.markdown("#### 🌐 Paste a link to a webpage")
        st.markdown('<div class="tip-box">💡 Works with GitHub profiles, portfolio pages, or any public webpage with text content.</div>', unsafe_allow_html=True)
        st.markdown("<br>", unsafe_allow_html=True)

        url_val = st.text_input(
            "Website URL", placeholder="https://github.com/yourname  or  https://yourportfolio.com",
            label_visibility="collapsed",
        )
        if st.button("🌐 Fetch & Process URL", type="primary", use_container_width=True):
            if not url_val.strip():
                st.warning("Please paste a URL first.")
            elif not url_val.startswith(("http://","https://")):
                st.warning("URLs must start with http:// or https://")
            else:
                with st.status("🌐 Fetching webpage…", expanded=True) as status:
                    st.write("📡 Connecting to website…")
                    result = api_post_json("/ingest/url", {"url": url_val.strip()})
                    if result:
                        st.write("🧠 AI is reading the content…")
                        time.sleep(0.5)
                        status.update(label="✅ URL processed!", state="complete")
                if result:
                    ext = result.get("extracted", {})
                    st.success(f"✅ Added: **{ext.get('title','Untitled')}**")
                    if ext.get("summary"):
                        st.info(ext["summary"])

    # ── My Documents library ─────────────────────────────────────────────────
    st.markdown("---")
    st.markdown("## 📚 My Document Library")
    docs = api_get("/documents", silent=True)

    if not docs:
        st.markdown("""
        <div class="warn-card" style="text-align:center;padding:40px;">
            <div style="font-size:3rem">📭</div>
            <div style="font-size:1.1rem;color:#cccccc;margin-top:12px">No documents yet</div>
            <div style="color:#888;margin-top:6px">Upload your first document above to get started!</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Summary row
        type_counts: dict[str,int] = {}
        for d in docs:
            type_counts[d.get("doc_type","Other")] = type_counts.get(d.get("doc_type","Other"),0) + 1

        count_cols = st.columns(len(DOC_TYPE_META))
        for col, (dtype, meta) in zip(count_cols, DOC_TYPE_META.items()):
            cnt = type_counts.get(dtype, 0)
            with col:
                st.markdown(f"""
                <div class="metric-box" style="border-top:3px solid {meta['color']}">
                    <div style="font-size:1.4rem">{meta['icon']}</div>
                    <div class="metric-val" style="font-size:1.6rem">{cnt}</div>
                    <div class="metric-lbl">{dtype}</div>
                </div>
                """, unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Search bar
        search_q = st.text_input("🔍 Search your documents", placeholder="Type a name, skill, or keyword…",
                                  label_visibility="collapsed")
        shown_docs = [d for d in docs if not search_q or
                      search_q.lower() in (d.get("title","") + d.get("organization","") + str(d.get("doc_type",""))).lower()]

        st.caption(f"Showing {len(shown_docs)} of {len(docs)} documents")

        for doc in shown_docs[:20]:
            meta = DOC_TYPE_META.get(doc.get("doc_type","Academic"), {"color":"#555","icon":"📄"})
            ext  = doc.get("extracted_json") or {}
            summary = ext.get("summary","") if isinstance(ext,dict) else ""
            skills  = ext.get("skills",[])  if isinstance(ext,dict) else []

            with st.expander(
                f"{meta['icon']} **{doc.get('title','Untitled')}**  ·  "
                f"{doc.get('organization') or 'No org'}  ·  {doc.get('issue_date') or 'No date'}"
            ):
                lc, rc = st.columns([3,1])
                with lc:
                    if summary:
                        st.markdown(f"**Summary:** {summary}")
                    if skills:
                        st.markdown("**Skills:** " + skill_tags(skills), unsafe_allow_html=True)
                    st.caption(f"File: {doc.get('file_path') or 'URL'} · Added: {doc.get('created_at','')[:10]}")
                with rc:
                    st.markdown(doc_pill(doc.get("doc_type","Academic")), unsafe_allow_html=True)
                    st.caption(f"ID #{doc.get('id')}")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 2 — TIMELINE
# ══════════════════════════════════════════════════════════════════════════════
with tab2:
    st.markdown("## 📅 My Career Timeline")
    st.markdown(
        "Every document you've uploaded is placed on this timeline. "
        "It's like looking at your **career journey** from start to now."
    )

    docs_all = api_get("/documents", silent=True)

    if not docs_all:
        st.markdown("""
        <div class="warn-card" style="text-align:center;padding:40px;">
            <div style="font-size:3rem">🗓️</div>
            <div style="font-size:1.1rem;color:#ccc;margin-top:12px">Your timeline is empty</div>
            <div style="color:#888;margin-top:6px">
            Upload some documents with dates (like certificates or internship letters)
            and they'll appear here automatically.
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        import plotly.graph_objects as go

        # Filter strip
        fc1, fc2 = st.columns([3,1])
        with fc1:
            selected_types = st.multiselect(
                "Show document types:", DOC_TYPES, default=DOC_TYPES,
                help="Toggle which types of documents appear on the timeline",
            )
        with fc2:
            sort_order = st.selectbox("Sort:", ["Oldest first","Newest first"])

        dated = [d for d in docs_all if d.get("issue_date") and d.get("doc_type") in selected_types]
        undated = [d for d in docs_all if not d.get("issue_date") and d.get("doc_type") in selected_types]

        if dated:
            dated.sort(key=lambda d: d.get("issue_date",""), reverse=(sort_order=="Newest first"))
            fig = go.Figure()
            for dtype in selected_types:
                grp = [d for d in dated if d.get("doc_type")==dtype]
                if not grp: continue
                meta = DOC_TYPE_META.get(dtype,{"color":"#888","icon":"📄"})
                hover = [
                    f"<b>{meta['icon']} {d.get('title','Untitled')}</b><br>"
                    f"📅 {d.get('issue_date')}<br>"
                    f"🏢 {d.get('organization') or 'N/A'}<br>"
                    f"<i>Click for details</i>"
                    for d in grp
                ]
                fig.add_trace(go.Scatter(
                    x=[d.get("issue_date") for d in grp],
                    y=[dtype]*len(grp),
                    mode="markers+text",
                    name=f"{meta['icon']} {dtype}",
                    marker=dict(size=22, color=meta["color"],
                                line=dict(width=2, color="white"), symbol="circle"),
                    text=[d.get("title","")[:20] for d in grp],
                    textposition="top center",
                    hovertext=hover, hoverinfo="text",
                    textfont=dict(size=9, color="white"),
                ))

            fig.update_layout(
                height=400,
                plot_bgcolor="#0e1117", paper_bgcolor="#0e1117",
                font=dict(color="white", family="Inter"),
                xaxis=dict(title="Date", showgrid=True, gridcolor="#2a2a3e", zeroline=False),
                yaxis=dict(showgrid=True, gridcolor="#2a2a3e"),
                legend=dict(orientation="h", y=1.12, bgcolor="rgba(0,0,0,0)"),
                margin=dict(l=10,r=10,t=60,b=40),
                hoverlabel=dict(bgcolor="#1e1e3a", font_size=13),
            )
            st.plotly_chart(fig, use_container_width=True)
            st.caption("💡 Hover over a dot to see document details · Each dot is one document")
        else:
            st.info("No dated documents found for the selected types. Make sure your documents have dates on them.")

        # Stats bar
        if dated:
            st.markdown("---")
            s1, s2, s3, s4 = st.columns(4)
            s1.metric("📄 Total Documents", len(docs_all))
            s2.metric("📅 With Dates", len(dated))
            s3.metric("📌 Without Dates", len(undated))
            earliest = min(d.get("issue_date","") for d in dated) if dated else "—"
            s4.metric("🌱 Earliest", earliest)

        # Undated documents list
        if undated:
            with st.expander(f"📌 {len(undated)} document(s) without a date"):
                for d in undated:
                    meta = DOC_TYPE_META.get(d.get("doc_type","Academic"),{"icon":"📄"})
                    st.markdown(f"- {meta['icon']} **{d.get('title','Untitled')}** — {d.get('organization') or 'No org'}")

        # Document detail viewer
        st.markdown("---")
        st.markdown("### 🔍 View Document Details")
        st.caption("Select any document from the dropdown to see its full details")
        opts = {f"{DOC_TYPE_META.get(d.get('doc_type','Academic'),{'icon':'📄'})['icon']} "
                f"[#{d['id']}] {d.get('title','Untitled')} ({d.get('issue_date','no date')})": d["id"]
                for d in docs_all}
        sel = st.selectbox("Choose a document:", list(opts.keys()), label_visibility="collapsed")
        if sel:
            detail = api_get(f"/documents/{opts[sel]}", silent=True)
            if detail:
                ext = detail.get("extracted_json") or {}
                dc1, dc2 = st.columns(2)
                with dc1:
                    st.markdown(f"**Title:** {detail.get('title','N/A')}")
                    st.markdown(doc_pill(detail.get("doc_type","Academic")), unsafe_allow_html=True)
                    st.markdown(f"**Date:** {detail.get('issue_date') or 'Not specified'}")
                    st.markdown(f"**Organization:** {detail.get('organization') or 'Not specified'}")
                with dc2:
                    if isinstance(ext,dict):
                        if ext.get("summary"):
                            st.info(ext["summary"])
                        if ext.get("skills"):
                            st.markdown("**Skills:** " + skill_tags(ext["skills"]), unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TAB 3 — CONNECTIONS MAP (Knowledge Graph)
# ══════════════════════════════════════════════════════════════════════════════
with tab3:
    st.markdown("## 🕸️ Connections Map")
    st.markdown(
        "This map shows how your documents are **connected to each other**. "
        "For example, a Python certificate connects to a project that used Python. "
        "**Bigger dots = more connections.**"
    )

    graph_data = api_get("/graph", silent=True)

    if not graph_data or graph_data.get("node_count", 0) == 0:
        st.markdown("""
        <div class="warn-card" style="text-align:center;padding:40px;">
            <div style="font-size:3rem">🔮</div>
            <div style="font-size:1.1rem;color:#ccc;margin-top:12px">No connections yet</div>
            <div style="color:#888;margin-top:6px">
            Upload at least <b>2 documents</b> and the AI will automatically discover
            connections between them.
            </div>
        </div>
        """, unsafe_allow_html=True)
    else:
        # Stats
        n_nodes = graph_data.get("node_count", 0)
        n_edges = graph_data.get("edge_count", 0)
        mc1, mc2, mc3, mc4 = st.columns(4)
        mc1.markdown(f'<div class="metric-box"><div class="metric-val">{n_nodes}</div><div class="metric-lbl">📄 Documents</div></div>', unsafe_allow_html=True)
        mc2.markdown(f'<div class="metric-box"><div class="metric-val">{n_edges}</div><div class="metric-lbl">🔗 Connections</div></div>', unsafe_allow_html=True)

        nodes = graph_data.get("nodes", [])
        type_counts: dict[str,int] = {}
        for n in nodes:
            t = n.get("doc_type","?")
            type_counts[t] = type_counts.get(t,0)+1
        top = sorted(type_counts.items(), key=lambda x:x[1], reverse=True)
        if top:
            meta = DOC_TYPE_META.get(top[0][0],{"icon":"📄"})
            mc3.markdown(f'<div class="metric-box"><div class="metric-val">{meta["icon"]}</div><div class="metric-lbl">Most: {top[0][0]}</div></div>', unsafe_allow_html=True)
        density = round(graph_data.get("density", 0) * 100, 1) if "density" in graph_data else "—"
        mc4.markdown(f'<div class="metric-box"><div class="metric-val">{density}%</div><div class="metric-lbl">🌐 Density</div></div>', unsafe_allow_html=True)

        st.markdown("<br>", unsafe_allow_html=True)

        # Interactive graph
        gc1, gc2 = st.columns([1,3])
        load_graph = gc1.button("🔄 Load / Refresh Map", type="primary", use_container_width=True)
        gc2.markdown('<div class="tip-box" style="margin-top:4px">💡 Drag nodes around · Hover for details · Scroll to zoom in/out</div>', unsafe_allow_html=True)

        if load_graph or st.session_state.get("graph_loaded"):
            st.session_state["graph_loaded"] = True
            with st.spinner("Building your connections map…"):
                try:
                    resp = requests.get(f"{API_BASE}/graph/export", timeout=30)
                    if resp.status_code == 200:
                        st.components.v1.html(resp.text, height=700, scrolling=False)
                    else:
                        st.error("Could not generate the graph.")
                except Exception as e:
                    st.error(f"Graph error: {e}")
        else:
            st.info("👆 Click **Load / Refresh Map** above to see your connections.")

        # Color legend
        st.markdown("---")
        st.markdown("#### 🎨 What the colors mean")
        leg_cols = st.columns(len(DOC_TYPE_META))
        for col, (dtype, meta) in zip(leg_cols, DOC_TYPE_META.items()):
            col.markdown(
                f'<div style="background:{meta["color"]};border-radius:8px;padding:10px;'
                f'text-align:center;color:white;font-weight:600;font-size:0.85rem">'
                f'{meta["icon"]}<br>{dtype}</div>', unsafe_allow_html=True)

        # Connection explorer
        if graph_data.get("nodes"):
            st.markdown("---")
            st.markdown("#### 🔎 Explore a Document's Connections")
            st.caption("Pick any document to see what it's connected to and why.")

            node_opts = {
                f"{DOC_TYPE_META.get(n['doc_type'],{'icon':'📄'})['icon']} "
                f"[#{n['id']}] {n.get('label','?')} — {n.get('doc_type','?')}": n["id"]
                for n in graph_data["nodes"]
            }
            chosen_label = st.selectbox("Select document:", list(node_opts.keys()), label_visibility="collapsed")
            if chosen_label:
                chosen_id = node_opts[chosen_label]
                edges = graph_data.get("edges", [])
                related = [e for e in edges if e["source"]==chosen_id or e["target"]==chosen_id]
                node_lkp = {n["id"]: n for n in graph_data["nodes"]}

                if related:
                    st.success(f"Found **{len(related)} connection(s)** for this document:")
                    for edge in related:
                        is_out = edge["source"] == chosen_id
                        other_id = edge["target"] if is_out else edge["source"]
                        other = node_lkp.get(other_id, {})
                        ometa = DOC_TYPE_META.get(other.get("doc_type","Academic"),{"icon":"📄","color":"#555"})
                        conf = edge.get("confidence", 0)
                        arrow = "→ connects to" if is_out else "← connected from"
                        st.markdown(f"""
                        <div class="info-card">
                            <b>{arrow}</b> &nbsp;
                            {ometa['icon']} <b>{other.get('label','?')}</b>
                            <span style="background:{ometa['color']};color:white;border-radius:10px;
                                  padding:1px 8px;font-size:0.75rem;margin-left:6px">{other.get('doc_type','?')}</span>
                            <span style="float:right;color:#888;font-size:0.8rem">
                                {conf:.0%} confidence</span><br>
                            <small style="color:#7aabef">Relationship: <b>{edge.get('relation_type','related_to')}</b></small><br>
                            <small style="color:#888">{edge.get('reasoning','') or 'AI-inferred connection'}</small>
                        </div>
                        """, unsafe_allow_html=True)
                else:
                    st.info("No connections found yet. Try uploading more related documents!")

# ══════════════════════════════════════════════════════════════════════════════
# TAB 4 — ASK AI (Chat Search)
# ══════════════════════════════════════════════════════════════════════════════
with tab4:
    st.markdown("## 💬 Ask AI About Your Documents")
    st.markdown(
        "Type a question in plain English. The AI will search through all your uploaded documents "
        "and give you a clear answer — with references to which documents it used."
    )

    # Example questions as clickable chips
    st.markdown("#### 💡 Not sure what to ask? Try one of these:")
    example_qs = [
        "📋 What certifications do I have?",
        "🐍 Which projects used Python?",
        "💼 What did I do during my internship?",
        "⚡ What are my top skills?",
        "🏆 List all my achievements",
        "🏢 Which companies have I worked with?",
    ]
    eq_cols = st.columns(3)
    for i, eq in enumerate(example_qs):
        if eq_cols[i % 3].button(eq, use_container_width=True, key=f"eq_{i}"):
            st.session_state["pending_q"] = eq.split(" ", 1)[1]  # strip emoji

    st.markdown("---")

    # Initialize session state
    if "chat_history" not in st.session_state:
        st.session_state["chat_history"] = []

    # Input row
    pending = st.session_state.pop("pending_q", "")
    question = st.text_input(
        "Your question:",
        value=pending,
        placeholder="e.g.  What programming languages do I know?",
        key="chat_q",
        label_visibility="collapsed",
    )

    ac1, ac2 = st.columns([1, 5])
    ask_btn   = ac1.button("🔍 Ask", type="primary", use_container_width=True)
    clear_btn = ac2.button("🗑️ Clear conversation", use_container_width=False)

    if clear_btn:
        st.session_state["chat_history"] = []
        st.rerun()

    if ask_btn and question.strip():
        with st.spinner("🤖 Searching your documents and thinking…"):
            resp = api_post_json("/query/json", {"question": question.strip()})
        if resp:
            st.session_state["chat_history"].insert(0, {
                "question": resp.get("question", question),
                "answer":   resp.get("answer", "No answer returned."),
                "sources":  resp.get("sources", []),
                "neighbors": resp.get("graph_neighbors_used", []),
            })
            st.rerun()

    # No docs warning
    docs_check = api_get("/documents", silent=True)
    if not docs_check:
        st.markdown("""
        <div class="warn-card" style="text-align:center;padding:30px;">
            <div style="font-size:2.5rem">🤔</div>
            <div style="color:#ccc;margin-top:10px">Nothing to search yet!</div>
            <div style="color:#888;font-size:0.9rem;margin-top:6px">
            Go to the <b>Upload Documents</b> tab and add some files first.
            </div>
        </div>
        """, unsafe_allow_html=True)

    # Chat history
    history = st.session_state.get("chat_history", [])
    if not history and docs_check:
        st.markdown("""
        <div style="text-align:center;padding:40px;color:#666;">
            <div style="font-size:2.5rem">💬</div>
            <div style="margin-top:10px">Ask your first question above!</div>
        </div>
        """, unsafe_allow_html=True)

    for i, chat in enumerate(history):
        # Question bubble
        st.markdown(f"""
        <div class="chat-user">
            <div class="chat-label">🙋 You asked</div>
            <div style="color:#e0e0ff;font-size:1rem">{chat['question']}</div>
        </div>
        """, unsafe_allow_html=True)

        # Answer bubble
        answer_html = chat['answer'].replace('\n','<br>')
        st.markdown(f"""
        <div class="chat-ai">
            <div class="chat-label">🧠 MemoryVerse AI answered</div>
            <div style="color:#e0e0ff;font-size:0.95rem;line-height:1.6">{answer_html}</div>
        </div>
        """, unsafe_allow_html=True)

        # Sources accordion
        sources = chat.get("sources", [])
        if sources:
            with st.expander(f"📚 View {len(sources)} source document(s) the AI used", expanded=(i==0)):
                for src in sources:
                    score = src.get("relevance_score", 0)
                    color = "#59a14f" if score>=0.7 else ("#f28e2b" if score>=0.4 else "#e15759")
                    smeta = DOC_TYPE_META.get(src.get("doc_type","Academic"),{"icon":"📄"})
                    excerpt = src.get("excerpt","")
                    st.markdown(f"""
                    <div class="info-card" style="margin-bottom:8px">
                        <div style="display:flex;justify-content:space-between;align-items:center">
                            <span>{smeta['icon']} <b>{src.get('title','Untitled')}</b>
                            {doc_pill(src.get('doc_type','Academic'))}</span>
                            <span style="color:{color};font-weight:700">{score:.0%} match</span>
                        </div>
                        <div style="background:#111;border-radius:4px;height:4px;margin:8px 0">
                            <div style="background:{color};width:{int(score*100)}%;height:4px;border-radius:4px"></div>
                        </div>
                        {f'<div style="color:#888;font-size:0.82rem;margin-top:4px">↳ {excerpt[:180]}…</div>' if excerpt else ''}
                    </div>
                    """, unsafe_allow_html=True)

        nbrs = chat.get("neighbors", [])
        if nbrs:
            st.caption(f"🕸️ Also pulled in {len(nbrs)} related document(s) via the connections map")

        st.markdown("<hr style='border-color:#2a2a3a;margin:16px 0'>", unsafe_allow_html=True)
