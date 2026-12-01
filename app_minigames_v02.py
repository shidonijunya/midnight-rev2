"""Independent Streamlit entry point for Midnight Sun minigames V02."""
import json
from pathlib import Path
import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(page_title="Midnight Sun — Salão dos Desafios", layout="wide", page_icon="🌘")
ROOT = Path(__file__).resolve().parent
html = (ROOT / "minigames_v02.html").read_text(encoding="utf-8")
try:
    import dice3d
except (ImportError, OSError):
    st.caption("Modo de demonstração: rolador simplificado. Coloque estes arquivos ao lado de dice3d.py e audio/ para usar o rolador original.")
else:
    original = {"html": dice3d.HTML, "js": dice3d.JS, "three": dice3d.THREE_URL,
                "audio": dice3d.DICE_AUDIO, "palette": dice3d.PALETTE}
    safe_json = json.dumps(original, ensure_ascii=True).replace("<", "\\u003c")
    html = html.replace("const ORIGINAL = null; /*__ORIGINAL__*/", "const ORIGINAL = " + safe_json + ";", 1)

st.markdown("<style>[data-testid='stAppViewBlockContainer']{max-width:1500px;padding-top:1rem;padding-bottom:0} [data-testid='stHeader']{background:transparent}</style>", unsafe_allow_html=True)
components.html(html, height=1080, scrolling=True)
