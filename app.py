from __future__ import annotations

import base64
import hashlib
from pathlib import Path

import streamlit as st
import streamlit.components.v1 as components

from agents import AGENTS, AgentError
from diagrams import (
    create_diagram,
    delete_diagram,
    ensure_diagrams_dir,
    export_d2,
    list_diagrams,
    load_diagram,
    render_d2,
    sanitize_diagram_name,
    save_diagram,
)


LOGO_PATH = Path("assets/vibeogram-logo.svg")


st.set_page_config(page_title="Vibeogram", page_icon="V", layout="wide")

st.markdown(
    """
    <style>
        textarea[aria-label="Describe the diagram change"] {
            min-height: 260px !important;
            max-height: 360px !important;
            overflow-y: auto !important;
            resize: vertical;
        }
        .diagram-action-spacer {
            height: 1.7rem;
        }
    </style>
    """,
    unsafe_allow_html=True,
)


def logo_data_uri() -> str:
    encoded = base64.b64encode(LOGO_PATH.read_bytes()).decode("ascii")
    return f"data:image/svg+xml;base64,{encoded}"


def render_header() -> None:
    st.markdown(
        f"""
        <div style="display:flex; align-items:center; gap:14px; margin:0 0 1.25rem 0;">
            <img src="{logo_data_uri()}" alt="vibeogram logo" style="width:52px; height:52px;" />
            <h1
                aria-label="Vibeogram"
                style="
                    font-family: ui-rounded, 'Avenir Next', Avenir, 'Segoe UI', system-ui, sans-serif;
                    font-size:2.55rem;
                    font-weight:800;
                    line-height:1;
                    margin:0;
                    letter-spacing:0;
                "
            >
                <span style="color:#1f9d8a;">Vibe</span><span
                    style="
                        color:#3f6fd8;
                        font-family: Georgia, 'Times New Roman', serif;
                        font-style:italic;
                        font-weight:700;
                    "
                >o</span><span style="color:#c7d2fe;">gram</span>
            </h1>
        </div>
        """,
        unsafe_allow_html=True,
    )


def initialize_state() -> None:
    ensure_diagrams_dir()
    diagrams = list_diagrams()
    if "selected_diagram" not in st.session_state:
        st.session_state.selected_diagram = diagrams[0] if diagrams else ""
    if diagrams and st.session_state.selected_diagram not in diagrams:
        st.session_state.selected_diagram = diagrams[0]
    if "diagram_source" not in st.session_state and st.session_state.selected_diagram:
        st.session_state.diagram_source = load_diagram(st.session_state.selected_diagram)
    if "pending_agent_source" in st.session_state:
        st.session_state.diagram_source = st.session_state.pending_agent_source
        st.session_state.source_editor = st.session_state.pending_agent_source
        del st.session_state.pending_agent_source
    if "source_editor" not in st.session_state:
        st.session_state.source_editor = st.session_state.get("diagram_source", "")
    if "preview_zoom" not in st.session_state:
        st.session_state.preview_zoom = 1.0
    if "messages" not in st.session_state:
        st.session_state.messages = []


def switch_diagram(name: str) -> None:
    st.session_state.selected_diagram = name
    st.session_state.diagram_source = load_diagram(name)
    st.session_state.source_editor = st.session_state.diagram_source
    st.session_state.messages = []


def save_current_source() -> None:
    st.session_state.diagram_source = st.session_state.source_editor
    save_diagram(st.session_state.selected_diagram, st.session_state.source_editor)


def adjust_preview_zoom(delta: float) -> None:
    st.session_state.preview_zoom = min(
        4.0,
        max(0.25, round(st.session_state.preview_zoom + delta, 2)),
    )


def source_digest(source: str) -> str:
    return hashlib.sha256(source.encode("utf-8")).hexdigest()


def select_first_available_diagram() -> None:
    ensure_diagrams_dir()
    diagrams = list_diagrams()
    if not diagrams:
        return
    switch_diagram(diagrams[0])


@st.dialog("Delete diagram?", icon=":material/delete:")
def confirm_delete_dialog(name: str) -> None:
    st.write(f"This will permanently delete `{name}`.")
    st.write("This action cannot be undone.")

    cancel_col, delete_col = st.columns(2)
    with cancel_col:
        if st.button("Cancel", use_container_width=True):
            st.rerun()
    with delete_col:
        if st.button("Delete", type="primary", use_container_width=True):
            try:
                delete_diagram(name)
                st.toast(f"Deleted {name}")
                select_first_available_diagram()
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


@st.dialog("New diagram", icon=":material/add:")
def new_diagram_dialog() -> None:
    with st.form("new_diagram_dialog_form", clear_on_submit=True):
        new_name = st.text_input("Diagram name", placeholder="system-context")
        cancel_col, create_col = st.columns(2)
        with cancel_col:
            cancel = st.form_submit_button("Cancel", use_container_width=True)
        with create_col:
            create = st.form_submit_button(
                "Create",
                type="primary",
                use_container_width=True,
            )

    if cancel:
        st.rerun()

    if create:
        safe_name = sanitize_diagram_name(new_name)
        if not safe_name:
            st.error("Enter a diagram name.")
        else:
            try:
                create_diagram(safe_name)
                switch_diagram(safe_name)
                st.rerun()
            except ValueError as exc:
                st.error(str(exc))


initialize_state()

render_header()

left, right = st.columns([0.42, 0.58], gap="large")

with left:
    st.subheader("Source")
    diagrams = list_diagrams()

    if diagrams:
        current_index = (
            diagrams.index(st.session_state.selected_diagram)
            if st.session_state.selected_diagram in diagrams
            else 0
        )
        diagram_col, new_col, delete_col = st.columns([1, 0.18, 0.22], gap="small")
        with diagram_col:
            selected = st.selectbox("Diagram", diagrams, index=current_index)
            if selected != st.session_state.selected_diagram:
                switch_diagram(selected)
                st.rerun()
        with new_col:
            st.markdown('<div class="diagram-action-spacer"></div>', unsafe_allow_html=True)
            if st.button("New", icon=":material/add:", use_container_width=True):
                new_diagram_dialog()
        with delete_col:
            st.markdown('<div class="diagram-action-spacer"></div>', unsafe_allow_html=True)
            if st.button(
                "Delete",
                icon=":material/delete:",
                use_container_width=True,
                type="secondary",
            ):
                confirm_delete_dialog(st.session_state.selected_diagram)

    st.text_area(
        "D2 source",
        key="source_editor",
        height=520,
        label_visibility="visible",
    )

    save_col, render_col = st.columns(2)
    with save_col:
        if st.button("Save source", use_container_width=True):
            save_current_source()
            st.toast("Saved")
    with render_col:
        if st.button("Refresh preview", use_container_width=True):
            save_current_source()
            st.rerun()

with right:
    st.subheader("Rendered diagram")
    current_source = st.session_state.source_editor
    filename_base = st.session_state.selected_diagram or "diagram"
    result = render_d2(st.session_state.source_editor)
    if result.svg:
        svg_data = result.svg.encode("utf-8")
        current_digest = source_digest(current_source)
        if st.session_state.get("png_source_digest") != current_digest:
            st.session_state.png_data = None
            st.session_state.png_error = None
            st.session_state.png_source_digest = current_digest

        (
            svg_col,
            prepare_png_col,
            download_png_col,
            zoom_out_col,
            zoom_reset_col,
            zoom_in_col,
        ) = st.columns(
            [1, 1, 1, 0.42, 0.5, 0.42]
        )
        with svg_col:
            st.download_button(
                "Download SVG",
                data=svg_data,
                file_name=f"{filename_base}.svg",
                mime="image/svg+xml",
                use_container_width=True,
            )
        with prepare_png_col:
            if st.button("Prepare PNG", use_container_width=True):
                with st.spinner("Rendering PNG..."):
                    png_export = export_d2(current_source, "png")
                st.session_state.png_data = png_export.data
                st.session_state.png_error = png_export.error
                st.session_state.png_source_digest = current_digest
                st.rerun()
        with download_png_col:
            if st.session_state.get("png_data"):
                st.download_button(
                    "Download PNG",
                    data=st.session_state.png_data,
                    file_name=f"{filename_base}.png",
                    mime="image/png",
                    use_container_width=True,
                )
            else:
                st.button("Download PNG", disabled=True, use_container_width=True)
                if st.session_state.get("png_error"):
                    st.caption(st.session_state.png_error)
        with zoom_out_col:
            if st.button("🔍−", help="Zoom out", use_container_width=True):
                adjust_preview_zoom(-0.25)
                st.rerun()
        with zoom_reset_col:
            if st.button(
                f"{int(st.session_state.preview_zoom * 100)}%",
                help="Reset zoom",
                use_container_width=True,
            ):
                st.session_state.preview_zoom = 1.0
                st.rerun()
        with zoom_in_col:
            if st.button("🔍+", help="Zoom in", use_container_width=True):
                adjust_preview_zoom(0.25)
                st.rerun()

        components.html(
            f"""
            <style>
                html, body {{
                    margin: 0;
                    padding: 0;
                    background: transparent;
                }}
                .diagram-viewport {{
                    width: 100%;
                    height: 620px;
                    overflow: auto;
                    scrollbar-gutter: stable both-edges;
                    border: 1px solid #d5d7db;
                    border-radius: 8px;
                    background: #ffffff;
                }}
                .diagram-viewport::-webkit-scrollbar {{
                    width: 14px;
                    height: 14px;
                }}
                .diagram-viewport::-webkit-scrollbar-track {{
                    background: #f1f3f5;
                    border-radius: 8px;
                }}
                .diagram-viewport::-webkit-scrollbar-thumb {{
                    background: #9aa1ad;
                    border: 3px solid #f1f3f5;
                    border-radius: 8px;
                }}
                .diagram-viewport::-webkit-scrollbar-thumb:hover {{
                    background: #6f7785;
                }}
                .diagram-canvas {{
                    display: inline-block;
                    min-width: 100%;
                    min-height: 100%;
                    padding: 18px;
                    box-sizing: border-box;
                }}
                .diagram-canvas svg {{
                    width: {st.session_state.preview_zoom * 100}%;
                    max-width: none;
                    height: auto;
                }}
            </style>
            <div class="diagram-viewport">
                <div class="diagram-canvas">
                    {result.svg}
                </div>
            </div>
            """,
            height=660,
            scrolling=False,
        )
    else:
        st.warning(result.error or "Unable to render this diagram.")

st.divider()
st.subheader("Agent chat")

agent_name = st.selectbox("Agent", list(AGENTS.keys()), label_visibility="collapsed")
agent = AGENTS[agent_name]

for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.write(message["content"])

with st.form("agent_chat_form", clear_on_submit=True):
    prompt = st.text_area(
        "Describe the diagram change",
        height=260,
        placeholder=(
            "Describe the full diagram you want, or explain the edits to make. "
            "Long multi-paragraph prompts are fine."
        ),
    )
    submitted_prompt = st.form_submit_button("Send")

if submitted_prompt and prompt.strip():
    prompt = prompt.strip()
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.write(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Editing D2 source..."):
            try:
                response = agent.edit_diagram(st.session_state.source_editor, prompt)
                save_diagram(st.session_state.selected_diagram, response.source)
                st.session_state.pending_agent_source = response.source
                content = "Updated the D2 source and refreshed the saved diagram."
                st.write(content)
                st.session_state.messages.append({"role": "assistant", "content": content})
                st.rerun()
            except AgentError as exc:
                content = str(exc)
                st.error(content)
                st.session_state.messages.append({"role": "assistant", "content": content})
