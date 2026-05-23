import streamlit as st
import base64
import os
from dotenv import load_dotenv
from pypdf import PdfReader
from scripts import get_text, extract_claims, search_evidence, judge_claims
import json

# ── Load .env ──
load_dotenv()

# ── Page Config ──
st.set_page_config(
    page_title="Factwire — Automated Fact Checker",
    layout="wide"
)

# ── Load logo as base64 ──
LOGO_PATH = os.path.join(os.path.dirname(__file__), "news_logo.png")
logo_b64 = ""
if os.path.exists(LOGO_PATH):
    with open(LOGO_PATH, "rb") as f:
        logo_b64 = base64.b64encode(f.read()).decode()

# ── Custom CSS — Light theme with navy accents ──
st.markdown("""
""", unsafe_allow_html=True)

# ── Header ──
if logo_b64:
    st.markdown(f"""
    <div style="display: flex; align-items: center; gap: 20px; margin-bottom: 32px; padding-bottom: 20px; border-bottom: 1px solid #eee;">
      <img src="data:image/png;base64,{logo_b64}" height="60" style="object-fit: contain; border-radius: 8px;">
      <div style="display: flex; flex-direction: column; justify-content: center;">
        <h1 style="margin: 0; font-size: 32px; font-family: 'Georgia', serif; color: #2E456E; line-height: 0.95;">
            Factwire
        </h1>
        <p style="margin: 0; color: #444; font-size: 13px; font-weight: 600; letter-spacing: 0.5px; text-transform: uppercase;">
            Proof of Concept: Automated Fact Checker
        </p>
        <p style="margin: 4px 0 0 0; color: #666; font-size: 12px;">
            Developed by Jinsheng · 
            <a href="https://github.com/jinsh3ng/FactWire" target="_blank" 
               style="color: #2E456E; text-decoration: none; font-weight: 600;">
               View Source Code
            </a>
        </p>
      </div>
    </div>
    """, unsafe_allow_html=True)


# ── Footer ──
st.markdown("""
    <style>
    .footer {
        position: fixed;
        left: 0;
        bottom: 0;
        width: 100%;
        background-color: white;
        color: #888;
        text-align: center;
        padding: 8px 0;
        font-size: 11px;
        border-top: 1px solid #eee;
        font-style: italic;
        z-index: 100;
    }
    </style>
    <div class="footer">
        Developed by <span style="color: #2E456E; font-weight: 600; font-style: normal;">Jinsheng</span>  
    </div>
""", unsafe_allow_html=True)
# ── Custom CSS — Navy Theme ──
st.markdown("""
    <style>
    /* Primary Button Styling */
    div.stButton > button[kind="primary"] {
        background-color: #2E456E;
        color: white;
        border: none;
        border-radius: 4px;
        transition: all 0.3s ease;
    }

    /* Hover effect */
    div.stButton > button[kind="primary"]:hover {
        background-color: #3A5A8A;
        color: white;
        border: none;
    }

    /* Secondary/Regular Button Styling */
    div.stButton > button[kind="secondary"] {
        border: 1px solid #2E456E;
        color: #2E456E;
    }

    /* Target the 'Extract Claims' and 'Verify Claims' buttons specifically */
    .st-emotion-cache-199z605 {
        background-color: #2E456E !important;
    }
    </style>
""", unsafe_allow_html=True)

# ── API Key: .env → sidebar input ──
GOOGLE_KEY = os.getenv("API_KEY", "")

# ── Sidebar ──
with st.sidebar:
    st.markdown("### 🔑 API Key")
    api_input = st.text_input(
        "Google Gemini API Key",
        value=GOOGLE_KEY,
        type="password",
        help="Loaded from .env if set. You can also paste your key here.",
    )
    GOOGLE_KEY = api_input.strip() if api_input else GOOGLE_KEY

    if not GOOGLE_KEY:
        st.warning("Enter your Google Gemini API key to proceed.")

    st.markdown("---")
    st.markdown("### Model Selection")
    # ── Available Models ──
    GEMINI_MODELS = {
        "Gemini 2.5 Flash": "gemini-2.5-flash",
        "Gemini 2.5 Pro": "gemini-2.5-pro",
    }

    MODEL_DESCRIPTIONS = {
        "Gemini 2.5 Flash": "Ultra-fast responses, ideal for quick fact-checks.",
        "Gemini 2.5 Pro": "Deeper reasoning and analysis, better for nuanced claims.",
    }

    selected_model_name = st.selectbox(
        "Choose Gemini model",
        options=list(GEMINI_MODELS.keys()),
        index=0,
        help="Select the Gemini model used for all 3 pipeline steps.",
    )
    selected_model = GEMINI_MODELS[selected_model_name]
    st.markdown(
        f'<div style="font-size:11px;color:#888;margin-top:-8px;margin-bottom:16px">'
        f'Model ID: <code>{selected_model}</code><br>'
        f'{MODEL_DESCRIPTIONS[selected_model_name]}'
        f'</div>',
        unsafe_allow_html=True,
    )
    st.markdown("---")
    st.markdown("### Pipeline")
    st.markdown(f"""
    <div style="font-size:13px;line-height:2">
      <b>01</b> Extract verifiable claims<br>
      <b>02</b> Search for evidence (Google Search)<br>
      <b>03</b> Judge each claim
    </div>
    """, unsafe_allow_html=True)
    st.markdown("---")

# ── PDF Upload ──
uploaded_file = st.file_uploader("Upload a PDF document to fact-check", type=["pdf"])
# ── PDF Preview ──
if uploaded_file is not None:
    with st.expander("📄 Document Preview", expanded=False):
        reader = PdfReader(uploaded_file)
        for i, page in enumerate(reader.pages):
            text = page.extract_text() or ""
            if text.strip():
                st.markdown(f"**Page {i+1}**")
                st.text(text)
                st.markdown("---")
        uploaded_file.seek(0)
# ── Step 1: Extract Claims ──
if st.button("Extract Claims", type="primary", use_container_width=True):
    if not GOOGLE_KEY:
        st.error("Please enter your Google Gemini API key in the sidebar.")
    elif uploaded_file is None:
        st.error("Please upload a PDF document.")
    else:
        text = "\n".join(page.extract_text() or "" for page in PdfReader(uploaded_file).pages)
        uploaded_file.seek(0)
        with st.status(f"**Step 1/3** — Extracting claims with {selected_model_name}...", expanded=True) as status:
            claims = extract_claims(text, GOOGLE_KEY, selected_model)
            st.write(f"Found **{len(claims)}** verifiable claims")
            status.update(label=f"**Step 1/3** — Extracted {len(claims)} claims", state="complete")
        st.session_state["claims"] = claims
        st.session_state["edit_mode"] = False
        st.session_state.pop("results", None)
        st.session_state.pop("evidence", None)
        st.rerun()


# ── Claims Preview & Edit ──
if "claims" in st.session_state:
    claims = st.session_state["claims"]
    edit_mode = st.session_state.get("edit_mode", False)

    # Header with edit toggle
    col_title, col_toggle = st.columns([0.8, 0.2])
    with col_title:
        st.markdown(f"### Extracted Claims ({len(claims)})")
    with col_toggle:
        if not edit_mode:
            if st.button("✏️ Edit Claims"):
                st.session_state["edit_mode"] = True
                st.rerun()
        else:
            if st.button("👁️ Preview"):
                st.session_state["edit_mode"] = False
                st.rerun()

    if not edit_mode:
        # ── Preview mode ──
        for i, c in enumerate(claims, 1):
            category = c.get("category", "")
            cat_html = f'<span style="background:#dce4f0;color:#2E456E;padding:2px 8px;border-radius:12px;font-size:11px;margin-left:8px">{category}</span>' if category else ""
            st.markdown(
                f'<div style="padding:10px 14px;background:#fafafa;border-left:3px solid #2E456E;margin-bottom:6px;border-radius:4px;font-size:14px">'
                f'<b>#{i:02d}</b> {c["claim"]}{cat_html}</div>',
                unsafe_allow_html=True
            )
    else:
            # ── Edit mode ──
            st.caption("Edit, remove, or add claims before running verification.")
            edited_claims = []
            remove_index = None

            for i, c in enumerate(claims):
                col1, col2 = st.columns([0.92, 0.08])
                with col1:
                    new_text = st.text_input(
                        f"Claim #{i+1}", value=c["claim"], key=f"claim_{i}", label_visibility="collapsed",
                    )
                with col2:
                    if st.button("✕", key=f"remove_{i}", help="Remove this claim"):
                        remove_index = i

                if new_text.strip():
                    edited_claims.append({
                        "claim": new_text.strip(),
                        "category": c.get("category", ""),
                        "verbatim_quote": c.get("verbatim_quote", ""),
                    })

            # Apply removal immediately
            if remove_index is not None:
                edited_claims.pop(remove_index)
                st.session_state["claims"] = edited_claims
                st.rerun()

            # Add new claim
            new_claim = st.text_input("➕ Add a new claim", placeholder="Type a claim and press Enter...", key="new_claim_input")
            if new_claim and new_claim.strip():
                edited_claims.append({"claim": new_claim.strip(), "category": "", "verbatim_quote": ""})
                st.session_state["claims"] = edited_claims

            # Save edits
            if st.button("Save Changes", use_container_width=True):
                st.session_state["claims"] = edited_claims
                st.session_state["edit_mode"] = False
                st.rerun()

    # ── Step 2 & 3: Verify Claims ──
    st.markdown("")
    if st.button("Verify Claims", type="primary", use_container_width=True):
        if not GOOGLE_KEY:
            st.error("Please enter your Google Gemini API key in the sidebar.")
        else:
            current_claims = st.session_state["claims"]
            if not current_claims:
                st.error("No claims to verify.")
            else:
                # Step 2
                with st.status(f"**Step 2/3** — Searching for evidence with {selected_model_name}...", expanded=True) as status:
                    evidence = search_evidence(current_claims, GOOGLE_KEY, selected_model)
                    status.update(label="**Step 2/3** — Evidence gathered", state="complete")
                # Step 3
                with st.status(f"**Step 3/3** — Judging claims with {selected_model_name}...", expanded=True) as status:
                    results = judge_claims(current_claims, evidence, GOOGLE_KEY, selected_model)
                    status.update(label="**Step 3/3** — Fact-check complete", state="complete")
                st.session_state["evidence"] = evidence
                st.session_state["results"] = results


# ── Display Results ──
if "results" in st.session_state:
    results  = st.session_state["results"]
    claims   = st.session_state["claims"]
    evidence = st.session_state["evidence"]

    supported       = sum(1 for r in results if r.get("status", "").lower() == "supported")
    contradicted    = sum(1 for r in results if r.get("status", "").lower() == "contradicted")
    unsubstantiated = sum(1 for r in results if r.get("status", "").lower() == "unsubstantiated")
    total = len(results)

    st.markdown("---")

    # ── Summary cards — always visible ──
    st.markdown(f"""
    <div style="display:flex;gap:12px;margin-bottom:16px;flex-wrap:wrap">
      <div style="flex:1;min-width:120px;background:#f8f9fa;padding:16px;border-radius:8px;text-align:center">
        <div style="font-size:28px;font-weight:700;color:#1a1a2e">{total}</div>
        <div style="font-size:12px;color:#666">Total Claims</div>
      </div>
      <div style="flex:1;min-width:120px;background:#e6f4ea;padding:16px;border-radius:8px;text-align:center">
        <div style="font-size:28px;font-weight:700;color:#137333">{supported}</div>
        <div style="font-size:12px;color:#137333">Supported</div>
      </div>
      <div style="flex:1;min-width:120px;background:#fce8e6;padding:16px;border-radius:8px;text-align:center">
        <div style="font-size:28px;font-weight:700;color:#c5221f">{contradicted}</div>
        <div style="font-size:12px;color:#c5221f">Contradicted</div>
      </div>
      <div style="flex:1;min-width:120px;background:#fef7e0;padding:16px;border-radius:8px;text-align:center">
        <div style="font-size:28px;font-weight:700;color:#b06000">{unsubstantiated}</div>
        <div style="font-size:12px;color:#b06000">Unsubstantiated</div>
      </div>
    </div>
    """, unsafe_allow_html=True)

    # ── Collapsible detailed results ──
    with st.expander("📋 View Detailed Results", expanded=False):

        tab_all, tab_sup, tab_con, tab_unsub = st.tabs([
            f"All ({total})",
            f"Supported ({supported})",
            f"Contradicted ({contradicted})",
            f"Unsubstantiated ({unsubstantiated})",
        ])

        claim_category = {c["claim"]: c.get("category", "") for c in claims}

        def render_claims(filtered_results):
            if not filtered_results:
                st.info("No claims in this category.")
                return
            for idx, r in enumerate(filtered_results):
                claim_text = r.get("claim", "")
                status = r.get("status", "Unknown").lower()
                reasoning = r.get("reasoning", "")
                category = claim_category.get(claim_text, "")
                category_html = f'<span style="background:#dce4f0;color:#2E456E;padding:2px 8px;border-radius:12px;font-size:11px;margin-left:8px">{category}</span>' if category else ""

                ev_data = evidence.get(claim_text, {})
                sources = ev_data.get("sources", []) if isinstance(ev_data, dict) else []
                source_html = ""
                if sources:
                    links = []
                    seen = set()
                    for s in sources:
                        url = s.get("url", "")
                        title = s.get("title", url)
                        if url and url not in seen:
                            seen.add(url)
                            links.append(f'<a href="{url}" target="_blank" style="color:#2E456E;text-decoration:none;font-size:12px">↗ {title}</a>')
                    if links:
                        source_html = '<div style="margin-top:6px">' + " · ".join(links[:3]) + '</div>'

                reasoning_html = ""
                if status != "supported" and reasoning:
                    reasoning_html = f'<div style="font-size:12px;color:#555;margin-top:4px;font-style:italic">{reasoning}</div>'

                # Status badge colors
                if status == "supported":
                    badge_bg, badge_color, border_color = "#e6f4ea", "#137333", "#34a853"
                elif status == "contradicted":
                    badge_bg, badge_color, border_color = "#fce8e6", "#c5221f", "#ea4335"
                elif status == "unsubstantiated":
                    badge_bg, badge_color, border_color = "#fef7e0", "#b06000", "#f9ab00"
                else:
                    badge_bg, badge_color, border_color = "#f0f0f0", "#666", "#ccc"

                # Get evidence summary for display
                ev_summary = ev_data.get("summary", "") if isinstance(ev_data, dict) else str(ev_data)
                
                # Add evidence summary to reasoning if claim is not supported
                if status != "supported" and ev_summary:
                    reasoning_html += f'<div style="font-size:12px;color:#666;margin-top:6px;padding:8px;background:#f8f9fa;border-radius:4px"><strong>Evidence:</strong> {ev_summary}</div>'

                st.markdown(f"""
                <div style="padding:12px 16px;background:#fff;border-left:4px solid {border_color};margin-bottom:8px;border-radius:4px;box-shadow:0 1px 3px rgba(0,0,0,0.08)">
                  <div style="font-size:14px">{claim_text}{category_html}</div>
                  <div style="margin-top:6px">
                    <span style="background:{badge_bg};color:{badge_color};padding:2px 10px;border-radius:12px;font-size:12px;font-weight:600">{status}</span>
                  </div>
                  {reasoning_html}
                  {source_html}
                </div>
                """, unsafe_allow_html=True)

        with tab_all:
            render_claims(results)
        with tab_sup:
            render_claims([r for r in results if r.get("status", "").lower() == "supported"])
        with tab_con:
            render_claims([r for r in results if r.get("status", "").lower() == "contradicted"])
        with tab_unsub:
            render_claims([r for r in results if r.get("status", "").lower() == "unsubstantiated"])

    st.markdown("---")