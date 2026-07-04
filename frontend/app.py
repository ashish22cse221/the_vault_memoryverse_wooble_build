"""MemoryVerse AI — judge-ready Streamlit experience."""

from __future__ import annotations

import html
import json
from collections import Counter
from datetime import datetime
from typing import Any

import plotly.express as px
import plotly.graph_objects as go
import requests
import streamlit as st

st.set_page_config(
    page_title="MemoryVerse AI | Your story, understood",
    page_icon="◈",
    layout="wide",
    initial_sidebar_state="expanded",
)

API = "http://127.0.0.1:8000"
TYPES = {
    "Project": ("#7C5CFC", "PRO"),
    "Skill": ("#06B6D4", "SKL"),
    "Certification": ("#F59E0B", "CER"),
    "Internship": ("#10B981", "EXP"),
    "Achievement": ("#F43F5E", "WIN"),
    "Academic": ("#3B82F6", "EDU"),
}

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;600;700&family=Manrope:wght@600;700;800&display=swap');
:root { --ink:#F5F3FF; --muted:#9992B5; --panel:#141120; --line:#29233B; --violet:#8B6DFF; }
html, body, [class*="css"] { font-family:'DM Sans',sans-serif; }
.stApp { background:
 radial-gradient(circle at 76% -10%,rgba(124,92,252,.16),transparent 31rem),
 radial-gradient(circle at -8% 40%,rgba(6,182,212,.07),transparent 26rem), #0B0911; color:var(--ink); }
[data-testid="stSidebar"] { background:#0E0C15; border-right:1px solid #211C30; }
[data-testid="stSidebar"] .block-container { padding:1.8rem 1.2rem; }
.block-container { max-width:1440px; padding-top:1.7rem; padding-bottom:4rem; }
h1,h2,h3 { font-family:'Manrope',sans-serif!important; letter-spacing:-.035em!important; }
h1 { font-size:2.4rem!important; } h2 { font-size:1.45rem!important; }
.brand { display:flex;align-items:center;gap:11px;font:800 1.18rem Manrope;letter-spacing:-.03em;margin-bottom:3px; }
.brand-mark { width:31px;height:31px;border-radius:9px;display:grid;place-items:center;
 background:linear-gradient(145deg,#9A7CFF,#5B35E5);box-shadow:0 8px 24px #6d46e844; }
.eyebrow { color:#9B82FF;font-size:.72rem;font-weight:700;letter-spacing:.14em;text-transform:uppercase; }
.hero { padding:1.5rem 0 1.25rem; }
.hero h1 { margin:.28rem 0 .5rem;font-size:3.25rem!important;line-height:1.04;max-width:840px; }
.hero h1 span { background:linear-gradient(100deg,#A78BFA,#67E8F9);-webkit-background-clip:text;color:transparent; }
.hero p { max-width:720px;color:#A8A1BE;font-size:1.05rem;line-height:1.65;margin:0; }
.status { display:inline-flex;gap:7px;align-items:center;padding:6px 10px;border:1px solid #263A35;
 background:#10221E;border-radius:999px;color:#86EFAC;font-size:.74rem;font-weight:600; }
.dot { width:6px;height:6px;border-radius:50%;background:#34D399;box-shadow:0 0 9px #34D399; }
.metric { min-height:120px;padding:19px 20px;border:1px solid var(--line);border-radius:16px;
 background:linear-gradient(145deg,rgba(24,20,36,.98),rgba(15,13,23,.98));position:relative;overflow:hidden; }
.metric:after { content:"";position:absolute;right:-25px;top:-35px;width:90px;height:90px;border-radius:50%;background:#7957f315; }
.metric-label { color:#8D86A5;font-size:.76rem;font-weight:600;text-transform:uppercase;letter-spacing:.08em; }
.metric-value { font:800 1.85rem Manrope;margin-top:9px;letter-spacing:-.05em;white-space:nowrap; }
.metric-sub { color:#716A87;font-size:.73rem;margin-top:3px; }
.glass { border:1px solid var(--line);border-radius:18px;background:#12101B;padding:20px; }
.section-head { display:flex;align-items:end;justify-content:space-between;margin:1.9rem 0 .8rem; }
.section-head h2 { margin:0; }.section-head span { color:#716A87;font-size:.8rem; }
.doc-card { padding:16px 17px;border:1px solid #282239;border-radius:14px;background:#12101B;margin-bottom:10px; }
.doc-top { display:flex;justify-content:space-between;gap:10px;align-items:start; }
.doc-title { font:700 .96rem Manrope;color:#F1EDFF; }.doc-meta { color:#817A98;font-size:.76rem;margin-top:6px; }
.pill { display:inline-block;padding:4px 8px;border-radius:7px;font-size:.65rem;font-weight:800;letter-spacing:.07em; }
.skill { display:inline-block;padding:5px 9px;margin:3px;border-radius:7px;background:#211A36;color:#B8A7FF;
 border:1px solid #382B5E;font-size:.72rem; }
.answer { padding:20px 22px;border:1px solid #3E3265;border-radius:16px;background:linear-gradient(145deg,#181329,#11101A); }
.answer-label { color:#A78BFA;font-size:.7rem;font-weight:800;letter-spacing:.12em;margin-bottom:12px; }
.source { padding:12px 14px;border-left:2px solid #7658E8;background:#14111F;margin:7px 0;border-radius:0 9px 9px 0; }
.timeline-row { display:grid;grid-template-columns:82px 18px 1fr;gap:12px;min-height:92px; }
.timeline-year { font:700 .82rem Manrope;color:#A99BF0;padding-top:3px;text-align:right; }
.timeline-track { position:relative; }.timeline-track:after { content:"";position:absolute;left:8px;top:15px;bottom:-8px;width:1px;background:#33284F; }
.timeline-dot { width:17px;height:17px;border:4px solid #0B0911;border-radius:50%;position:relative;z-index:2; }
.timeline-content { padding-bottom:17px; }.timeline-content b { font:700 .92rem Manrope; }.timeline-content p { margin:4px 0;color:#807990;font-size:.76rem; }
div[data-testid="stButton"] > button { border-radius:10px;border:1px solid #403367;background:#171223;color:#EDE9FE;font-weight:600; }
div[data-testid="stButton"] > button:hover { border-color:#8B6DFF;color:white;background:#241A3D; }
div[data-testid="stTabs"] button { font-weight:650;color:#837B9A;padding-left:14px;padding-right:14px; }
div[data-testid="stTabs"] button[aria-selected="true"] { color:#C4B5FD; }
[data-testid="stFileUploaderDropzone"] { background:#12101B;border:1px dashed #554483;border-radius:14px; }
#MainMenu, footer, header { visibility:hidden; }
</style>
""",
    unsafe_allow_html=True,
)


def get(path: str, params: dict | None = None, quiet: bool = False) -> Any:
    try:
        response = requests.get(API + path, params=params, timeout=30)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        if not quiet:
            st.error(f"MemoryVerse backend is unavailable: {exc}")
        return None


def post(path: str, payload: dict | None = None, files: Any = None) -> Any:
    try:
        response = requests.post(API + path, json=payload, files=files, timeout=180)
        response.raise_for_status()
        return response.json()
    except Exception as exc:
        try:
            message = response.json().get("detail", str(exc))
        except Exception:
            message = str(exc)
        st.error(message)
        return None


def esc(value: Any) -> str:
    return html.escape(str(value or ""))


def extracted(doc: dict) -> dict:
    value = doc.get("extracted_json") or {}
    if isinstance(value, str):
        try:
            return json.loads(value)
        except Exception:
            return {}
    return value


def pill(doc_type: str) -> str:
    color, short = TYPES.get(doc_type, ("#8B849B", "DOC"))
    return f'<span class="pill" style="color:{color};background:{color}18;border:1px solid {color}44">{short}</span>'


def document_card(doc: dict, show_summary: bool = False) -> None:
    data = extracted(doc)
    summary = f'<div class="doc-meta">{esc(data.get("summary", ""))[:240]}</div>' if show_summary else ""
    st.markdown(
        f"""<div class="doc-card"><div class="doc-top"><div>
        <div class="doc-title">{esc(doc.get("title"))}</div>
        <div class="doc-meta">{esc(doc.get("organization") or "Personal record")} · {esc(doc.get("issue_date") or "Date not found")}</div>
        </div>{pill(doc.get("doc_type", ""))}</div>{summary}</div>""",
        unsafe_allow_html=True,
    )


health = get("/health", quiet=True)
online = bool(health)
documents = get("/documents", quiet=True) or []
profile = get("/profile", quiet=True) or {}
graph = get("/graph", quiet=True) or {"nodes": [], "edges": []}

with st.sidebar:
    st.markdown('<div class="brand"><div class="brand-mark">◈</div> MemoryVerse</div>', unsafe_allow_html=True)
    st.caption("Your story, understood.")
    st.markdown("<br>", unsafe_allow_html=True)
    if online:
        st.markdown('<div class="status"><span class="dot"></span> Intelligence engine online</div>', unsafe_allow_html=True)
    else:
        st.error("Engine offline")
    st.markdown("### Identity signal")
    strength = int(profile.get("identity_strength", 0))
    st.progress(strength / 100, text=f"{strength}% profile completeness")
    st.caption("Add diverse evidence to strengthen your verified identity.")
    st.markdown("---")
    st.markdown("#### What the AI does")
    st.caption("01  Extracts facts & entities")
    st.caption("02  Creates semantic vectors")
    st.caption("03  Maps evidence relationships")
    st.caption("04  Answers with citations")
    st.markdown("---")
    st.caption("PRIVATE BY DESIGN")
    st.caption("Files and embeddings stay on this device.")

st.markdown(
    """<div class="hero"><div class="eyebrow">Intelligent identity layer</div>
    <h1>Your files are fragments.<br><span>Here, they become a story.</span></h1>
    <p>MemoryVerse transforms scattered academic and professional evidence into a living,
    searchable identity—organized automatically and grounded in your original documents.</p></div>""",
    unsafe_allow_html=True,
)

tabs = st.tabs(["Overview", "Ask your vault", "Journey", "Connections", "Evidence library", "Add evidence"])

with tabs[0]:
    cols = st.columns(4)
    metrics = [
        ("Evidence", profile.get("documents", 0), "original records preserved"),
        ("Connections", profile.get("relationships", 0), "AI-mapped relationships"),
        ("Verified skills", len(profile.get("skills", [])), "with traceable evidence"),
        ("Journey", profile.get("journey_span", "Building"), "growth across time"),
    ]
    for col, (label, value, sub) in zip(cols, metrics):
        col.markdown(
            f'<div class="metric"><div class="metric-label">{label}</div><div class="metric-value">{value}</div>'
            f'<div class="metric-sub">{sub}</div></div>', unsafe_allow_html=True
        )

    left, right = st.columns([1.45, 1], gap="large")
    with left:
        st.markdown('<div class="section-head"><h2>Your identity map</h2><span>Evidence by category</span></div>', unsafe_allow_html=True)
        categories = profile.get("categories", {})
        if categories:
            fig = go.Figure(go.Bar(
                x=list(categories.values()), y=list(categories.keys()), orientation="h",
                marker=dict(color=[TYPES.get(k, ("#8B6DFF",))[0] for k in categories]),
                text=list(categories.values()), textposition="outside",
            ))
            fig.update_layout(
                height=310, margin=dict(l=8, r=30, t=12, b=10), paper_bgcolor="rgba(0,0,0,0)",
                plot_bgcolor="rgba(0,0,0,0)", font=dict(color="#A8A1BE", family="DM Sans"),
                xaxis=dict(showgrid=False, visible=False), yaxis=dict(showgrid=False, autorange="reversed"),
                showlegend=False,
            )
            st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
    with right:
        st.markdown('<div class="section-head"><h2>Skill constellation</h2><span>ranked by evidence</span></div>', unsafe_allow_html=True)
        skills = profile.get("skills", [])
        st.markdown(
            '<div class="glass">' + "".join(
                f'<span class="skill">{esc(s["name"])} · {s["evidence"]}</span>' for s in skills
            ) + "</div>", unsafe_allow_html=True
        )
        st.markdown('<div class="section-head"><h2>Recent evidence</h2></div>', unsafe_allow_html=True)
        for doc in documents[:3]:
            document_card(doc)

with tabs[1]:
    st.markdown("## Ask your entire journey")
    st.caption("Semantic retrieval finds meaning—not just matching filenames—and every answer links back to evidence.")
    suggestions = ["What are my strongest skills?", "Show my AI projects", "What is my latest resume?", "How did my internship build on my projects?"]
    choice_cols = st.columns(4)
    for col, prompt in zip(choice_cols, suggestions):
        if col.button(prompt, use_container_width=True):
            st.session_state.question = prompt
    question = st.text_input(
        "Search with natural language", value=st.session_state.get("question", ""),
        placeholder="Try: Which documents prove my machine learning experience?"
    )
    if st.button("Ask MemoryVerse", type="primary", disabled=not question):
        with st.spinner("Tracing meaning across vectors and relationships…"):
            result = post("/query/json", {"question": question})
        if result:
            st.markdown(
                f'<div class="answer"><div class="answer-label">GROUNDED ANSWER</div>{result["answer"]}</div>',
                unsafe_allow_html=True,
            )
            st.markdown("#### Evidence trail")
            for source in result.get("sources", [])[:5]:
                score = round(source.get("relevance_score", 0) * 100)
                st.markdown(
                    f'<div class="source"><b>[{source["doc_id"]}] {esc(source["title"])}</b>'
                    f'<div class="doc-meta">{esc(source["doc_type"])} · retrieval confidence {score}%</div></div>',
                    unsafe_allow_html=True,
                )

with tabs[2]:
    st.markdown("## Your journey, reconstructed")
    st.caption("Dates extracted from your evidence become a chronological narrative of growth.")
    timeline = get("/timeline", quiet=True) or []
    if timeline:
        for item in reversed(timeline):
            date = item.get("issue_date") or ""
            year_match = next((part for part in date.replace(",", " ").split() if part.isdigit() and len(part) == 4), date[:4])
            color = TYPES.get(item.get("doc_type"), ("#8B6DFF",))[0]
            st.markdown(
                f"""<div class="timeline-row"><div class="timeline-year">{esc(year_match)}</div>
                <div class="timeline-track"><div class="timeline-dot" style="background:{color}"></div></div>
                <div class="timeline-content"><b>{esc(item.get("title"))}</b>
                <p>{esc(item.get("doc_type"))} · {esc(item.get("organization") or "Personal milestone")} · {esc(date)}</p></div></div>""",
                unsafe_allow_html=True,
            )
    else:
        st.info("Add dated evidence to generate your journey.")

with tabs[3]:
    st.markdown("## The intelligence between documents")
    st.caption("Each line is an explainable relationship inferred from shared skills, context, and experience.")
    if graph.get("nodes"):
        import networkx as nx
        net = nx.Graph()
        for node in graph["nodes"]:
            net.add_node(node["id"], **node)
        for edge in graph["edges"]:
            net.add_edge(edge["source"], edge["target"], **edge)
        positions = nx.spring_layout(net, seed=12, k=1.25)
        edge_x, edge_y = [], []
        for a, b in net.edges():
            x0, y0 = positions[a]; x1, y1 = positions[b]
            edge_x += [x0, x1, None]; edge_y += [y0, y1, None]
        traces = [go.Scatter(
            x=edge_x, y=edge_y, mode="lines", hoverinfo="none",
            line=dict(width=1, color="#3A3151")
        )]
        traces.append(go.Scatter(
            x=[positions[n][0] for n in net.nodes()], y=[positions[n][1] for n in net.nodes()],
            mode="markers+text", text=[net.nodes[n].get("label", "")[:22] for n in net.nodes()],
            textposition="bottom center", textfont=dict(size=9, color="#B7AFCB"),
            marker=dict(
                size=[20 + net.degree(n) * 3 for n in net.nodes()],
                color=[TYPES.get(net.nodes[n].get("doc_type"), ("#8B6DFF",))[0] for n in net.nodes()],
                line=dict(color="#0B0911", width=3),
            ),
            customdata=[[net.nodes[n].get("doc_type"), net.degree(n)] for n in net.nodes()],
            hovertemplate="<b>%{text}</b><br>%{customdata[0]}<br>%{customdata[1]} connections<extra></extra>",
        ))
        fig = go.Figure(traces)
        fig.update_layout(
            height=570, margin=dict(l=0, r=0, t=10, b=0), showlegend=False,
            paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(visible=False), yaxis=dict(visible=False),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        st.markdown("#### Why these connections exist")
        for edge in sorted(graph["edges"], key=lambda e: e.get("confidence", 0), reverse=True)[:6]:
            names = {n["id"]: n["label"] for n in graph["nodes"]}
            st.markdown(
                f'<div class="source"><b>{esc(names.get(edge["source"]))} → {esc(names.get(edge["target"]))}</b>'
                f'<div class="doc-meta">{esc(edge.get("relation_type", "").replace("_", " ").title())} · '
                f'{round(edge.get("confidence", 0)*100)}% confidence<br>{esc(edge.get("reasoning"))}</div></div>',
                unsafe_allow_html=True,
            )
    else:
        st.info("Connections emerge after two or more related records are added.")

with tabs[4]:
    st.markdown("## Every original, instantly accessible")
    st.caption("AI metadata enriches your records; it never replaces or modifies the source file.")
    search = st.text_input("Filter evidence", placeholder="Search title, organization, skill or category")
    visible = documents
    if search:
        found = get(f"/documents/search/{search}", quiet=True)
        visible = found if found is not None else []
    filter_col, count_col = st.columns([1, 3])
    category = filter_col.selectbox("Category", ["All"] + list(TYPES))
    if category != "All":
        visible = [doc for doc in visible if doc.get("doc_type") == category]
    count_col.markdown(f"<br><span class='doc-meta'>{len(visible)} records found</span>", unsafe_allow_html=True)
    for doc in visible:
        col, action = st.columns([5, 1])
        with col:
            document_card(doc, show_summary=True)
        with action:
            file_path = doc.get("file_path") or ""
            if file_path and not file_path.startswith("http"):
                try:
                    content = requests.get(f"{API}/documents/{doc['id']}/download", timeout=20).content
                    st.download_button("Original", content, file_name=file_path.replace("\\", "/").split("/")[-1], key=f"d{doc['id']}")
                except Exception:
                    st.caption("Unavailable")

with tabs[5]:
    st.markdown("## Add evidence. Let AI do the filing.")
    st.caption("Upload a PDF, Word document, text file, or image. The five-stage pipeline runs automatically.")
    stages = st.columns(5)
    for col, (num, label) in zip(stages, [("01","Parse"),("02","Extract"),("03","Embed"),("04","Connect"),("05","Index")]):
        col.markdown(f'<div class="metric" style="min-height:85px"><div class="metric-label">{num}</div><div style="margin-top:9px;font-weight:700">{label}</div></div>', unsafe_allow_html=True)
    uploads = st.file_uploader(
        "Drop your evidence here", type=["pdf", "docx", "txt", "md", "png", "jpg", "jpeg"],
        accept_multiple_files=True,
    )
    if uploads and st.button("Understand and add all", type="primary"):
        progress = st.progress(0.15, text=f"Reading {len(uploads)} files as one evidence batch…")
        batch_files = [
            ("files", (upload.name, upload.getvalue(), upload.type or "application/octet-stream"))
            for upload in uploads
        ]
        result = post("/ingest/batch", files=batch_files)
        progress.progress(1.0, text="Categorization, embeddings, and relationships complete")
        if result:
            for record in result.get("documents", []):
                data = record["extracted"]
                st.success(f"{data['title']} → {data['doc_type']} · {len(data.get('skills', []))} skills found")
            if result.get("failures"):
                for failure in result["failures"]:
                    st.warning(f"{failure['filename']}: {failure['error']}")
            st.info("Your files are now searchable together. Open “Ask your vault” and ask a question.")
