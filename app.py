import streamlit as st
import pandas as pd
from io import BytesIO
import json
import os
import re
import time
import random
from google import genai

# =========================================================
# PAGE CONFIG
# =========================================================

st.set_page_config(
    page_title="AI Project Planning Assistant",
    page_icon="📊",
    layout="wide"
)

# =========================================================
# CUSTOM CSS
# =========================================================

st.markdown("""
<style>

@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

/* Sidebar */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #0f172a 0%, #1e293b 100%);
    border-right: 1px solid #334155;
}

[data-testid="stSidebar"] * {
    color: #e2e8f0 !important;
}

.main {
    padding-top: 0.5rem;
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 1rem;
}

.app-title {
    font-size: 1.7rem;
    font-weight: 700;
    color: #1e293b;
    margin-bottom: 0;
}

.app-subtitle {
    color: #64748b;
    font-size: 0.95rem;
    margin-top: 0.1rem;
    margin-bottom: 1rem;
}

.stChatMessage {
    border-radius: 12px;
    padding: 8px;
    margin-bottom: 8px;
}

/* Upload Banner */
.upload-banner {
    background: linear-gradient(135deg, #eff6ff, #dbeafe);
    border: 1px solid #bfdbfe;
    border-radius: 10px;
    padding: 1.2rem 1.5rem;
    text-align: center;
    color: #1e40af;
    font-size: 0.95rem;
    margin-bottom: 1rem;
}

/* Excel Card */
.excel-card {
    background: #ffffff;
    border: 1px solid #e2e8f0;
    border-radius: 12px;
    padding: 1.2rem 1.5rem 1rem 1.5rem;
    box-shadow: 0 2px 8px rgba(0,0,0,0.06);
    margin-bottom: 1rem;
}

.excel-card-title {
    font-size: 1rem;
    font-weight: 600;
    color: #1e293b;
    margin-bottom: 0.5rem;
}

.excel-meta {
    font-size: 0.82rem;
    color: #64748b;
    margin-bottom: 0.8rem;
}

/* Glow Animation */
.glow-card {
    animation: glowPulse 2s infinite;
}

@keyframes glowPulse {
    0% {
        box-shadow: 0 0 0 rgba(99,102,241,0.3);
    }
    50% {
        box-shadow: 0 0 25px rgba(99,102,241,0.6);
    }
    100% {
        box-shadow: 0 0 0 rgba(99,102,241,0.3);
    }
}

.ai-badge {
    display: inline-block;
    background: linear-gradient(135deg, #6366f1, #8b5cf6);
    color: white;
    font-size: 0.75rem;
    font-weight: 600;
    border-radius: 20px;
    padding: 2px 10px;
    margin-left: 8px;
    vertical-align: middle;
}

.modified-badge {
    display: inline-block;
    background: linear-gradient(135deg, #3b82f6, #2563eb);
    color: white;
    font-size: 0.72rem;
    font-weight: 600;
    border-radius: 20px;
    padding: 2px 9px;
    margin-left: 6px;
    vertical-align: middle;
}

/* Download Button */
[data-testid="stDownloadButton"] > button {
    background: linear-gradient(135deg, #10b981, #059669) !important;
    color: white !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 600 !important;
}

/* Floating Popup */
.update-popup {
    position: fixed;
    bottom: 95px;
    right: 28px;
    background: linear-gradient(135deg,#6366f1,#8b5cf6);
    color: white;
    padding: 14px 18px;
    border-radius: 16px;
    font-size: 0.9rem;
    font-weight: 600;
    z-index: 9999;
    box-shadow: 0 10px 30px rgba(0,0,0,0.25);
    animation: floatUp 2s ease-in-out infinite;
}

@keyframes floatUp {
    0% { transform: translateY(0px); }
    50% { transform: translateY(-8px); }
    100% { transform: translateY(0px); }
}

</style>
""", unsafe_allow_html=True)

# =========================================================
# SETTINGS
# =========================================================

SETTINGS_FILE = "settings.json"

def load_settings():
    if os.path.exists(SETTINGS_FILE):
        with open(SETTINGS_FILE, "r") as f:
            return json.load(f)
    return {}

settings = load_settings()

# =========================================================
# CACHE (Removed buggy cache for history)
# =========================================================

# =========================================================
# SESSION STATE
# =========================================================

defaults = {
    "chat_sessions": {"Chat 1": []},
    "current_chat": "Chat 1",
    "df": None,
    "original_df": None,
    "is_modified": False,
    "selected_model": "gemini-2.5-flash"
}

for k, v in defaults.items():
    if k not in st.session_state:
        st.session_state[k] = v

# =========================================================
# SIDEBAR
# =========================================================

with st.sidebar:

    st.markdown("## 📊 AI Planning Assistant")

    st.markdown("---")

    # MODEL SECTION

    st.markdown("### 🤖 Model")

    model_options = {
        "Gemini 2.5 Flash": "gemini-2.5-flash",
        "Gemini 2.5 Pro": "gemini-2.5-pro",
        "Gemini 1.5 Flash": "gemini-1.5-flash",
        "Gemini 1.5 Pro": "gemini-1.5-pro"
    }

    selected_model_name = st.selectbox(
        "Select Model",
        list(model_options.keys()),
        index=list(model_options.values()).index(
            st.session_state.selected_model
        ),
        label_visibility="collapsed"
    )

    st.session_state.selected_model = (
        model_options[selected_model_name]
    )

    st.caption(
        f"Using: {st.session_state.selected_model}"
    )

    st.markdown("---")

    # CHAT SECTION

    st.markdown("### 💬 Chat Sessions")

    chat_names = list(
        st.session_state.chat_sessions.keys()
    )

    selected_chat = st.radio(
        "Select Chat",
        chat_names,
        index=chat_names.index(
            st.session_state.current_chat
        ),
        label_visibility="collapsed"
    )

    st.session_state.current_chat = selected_chat

    col_new, col_del = st.columns(2)

    with col_new:

        if st.button(
            "➕ New",
            width="stretch"
        ):

            if len(st.session_state.chat_sessions) >= 2:

                st.warning(
                    "Only 2 chats allowed."
                )

            else:

                new_name = (
                    f"Chat "
                    f"{len(st.session_state.chat_sessions)+1}"
                )

                st.session_state.chat_sessions[
                    new_name
                ] = []

                st.session_state.current_chat = new_name

                st.rerun()

    with col_del:

        if st.button(
            "🗑️ Clear",
            width="stretch"
        ):

            st.session_state.chat_sessions[
                st.session_state.current_chat
            ] = []

            st.rerun()

    st.markdown("---")

    if st.session_state.df is not None:

        if st.session_state.is_modified:
            st.warning("✏️ Plan modified by AI")
        else:
            st.success("✅ Excel loaded")

        st.caption(
            f"Rows: {len(st.session_state.df)} | "
            f"Cols: {len(st.session_state.df.columns)}"
        )

        if st.session_state.is_modified:

            if st.button(
                "↩️ Revert to Original",
                width="stretch"
            ):

                st.session_state.df = (
                    st.session_state.original_df.copy()
                )

                st.session_state.is_modified = False

                st.success(
                    "✅ Reverted Successfully"
                )

                st.rerun()

# =========================================================
# TITLE
# =========================================================

st.markdown(
    '<p class="app-title">'
    '📊 AI Project Planning Assistant'
    '</p>',
    unsafe_allow_html=True
)

st.markdown(
    '<p class="app-subtitle">'
    'Upload your Excel plan · Ask questions · '
    'Let AI update the table · Download anytime'
    '</p>',
    unsafe_allow_html=True
)

# =========================================================
# FILE UPLOAD
# =========================================================

uploaded_file = st.file_uploader(
    "Upload Excel File",
    type=["xlsx", "xls"]
)

if uploaded_file is not None:

    try:

        df = pd.read_excel(uploaded_file)

        if st.session_state.df is None:

            st.session_state.df = df
            st.session_state.original_df = df.copy()

            st.success(
                f"✅ Loaded {uploaded_file.name}"
            )

    except Exception as e:
        st.error(f"Error loading file: {e}")

# =========================================================
# TABLE DISPLAY
# =========================================================

if st.session_state.df is not None:

    df = st.session_state.df

    badge_html = (
        '<span class="ai-badge">'
        '✨ AI Editable'
        '</span>'
    )

    if st.session_state.is_modified:

        badge_html += (
            '<span class="modified-badge">'
            '📝 Modified'
            '</span>'
        )

    card_class = (
        "excel-card glow-card"
        if st.session_state.is_modified
        else "excel-card"
    )

    st.markdown(
        f'<div class="{card_class}">',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="excel-card-title">'
        f'📄 Project Plan {badge_html}'
        f'</div>',
        unsafe_allow_html=True
    )

    st.markdown(
        f'<div class="excel-meta">'
        f'{len(df)} rows · '
        f'{len(df.columns)} columns'
        f'</div>',
        unsafe_allow_html=True
    )

    st.dataframe(
        df,
        use_container_width=False,
        height=400,
        hide_index=True
    )

    excel_buffer = BytesIO()

    with pd.ExcelWriter(
        excel_buffer,
        engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            index=False
        )

    st.download_button(
        label="📥 Download Updated Excel",
        data=excel_buffer.getvalue(),
        file_name="updated_project_plan.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        )
    )

    st.markdown("</div>", unsafe_allow_html=True)

    st.markdown("---")

else:

    st.markdown(
        """
        <div class="upload-banner">
            📎 <strong>Attach your Excel project plan</strong><br><br>

            ✨ Then ask AI to:
            ✅ Update statuses
            📅 Shift deadlines
            👤 Reassign owners
            📊 Analyse delays
        </div>
        """,
        unsafe_allow_html=True
    )

# =========================================================
# FLOATING POPUP
# =========================================================

if st.session_state.df is not None:

    st.markdown(
        """
        <div class="update-popup">
            ✨ Ask AI anything about your project plan!<br>
            Example: <i>Which tasks are delayed?</i>
        </div>
        """,
        unsafe_allow_html=True
    )

# =========================================================
# GEMINI FUNCTION
# =========================================================

def get_llm_response(user_text, dataframe):

    api_key = settings.get(
        "gemini_api_key",
        ""
    ).strip()

    if not api_key:
        return (
            "⚠️ Add Gemini API key "
            "inside settings.json",
            None
        )

    try:

        client = genai.Client(api_key=api_key)

        columns = list(dataframe.columns)

        data_json = dataframe.head(200).to_json(
            orient="records"
        )

        system_prompt = f"""
You are an intelligent AI Project Planning Assistant.

You help users:
- analyse project plans
- explain timelines
- identify delays
- suggest improvements
- recommend task prioritization
- answer project management questions
- guide users on how to manage projects
- update Excel tables when requested

Current Project Columns:
{columns}

Project Data:
{data_json}

IMPORTANT RULES:

1. Behave like an expert project management assistant. Provide detailed, lengthy ideas, comprehensive plans, and robust recommendations.

2. When the user asks you to UPDATE, CHANGE, or APPLY modifications (e.g. "update the table with the above data"):
You MUST output the following exact JSON block at the very end of your response:

##UPDATES##
[
  {{"row": 0, "column": "Status", "value": "Completed"}}
]
##END_UPDATES##

3. You CAN create new columns if they are helpful (e.g., "Remarks", "Risk Level", "Assigned To") by simply specifying the new column name in the JSON.
4. Always use exact column names as shown above, unless you are creating a new one.
5. Row index is 0-based (first row of data is 0).
"""

        # =========================================================
        # BUILD MEMORY CONTEXT
        # =========================================================

        cached_history = st.session_state.chat_sessions[
            st.session_state.current_chat
        ]

        history_text = ""

        for msg in cached_history:

            role = msg["role"].upper()

            history_text += (
                f"{role}: "
                f"{msg['content']}\n\n"
            )

        full_prompt = f"""
{system_prompt}

PREVIOUS CONVERSATION:
{history_text}

CURRENT USER MESSAGE:
{user_text}
"""

        # =========================================================
        # GEMINI API CALL
        # =========================================================

        response = client.models.generate_content(
            model=st.session_state.selected_model,
            contents=full_prompt
        )

        reply = response.text or ""

        updated_df = None

        print("========== GEMINI RESPONSE ==========")
        print(reply)
        print("=====================================")

        # =========================================================
        # APPLY TABLE UPDATES
        # =========================================================

        if "##UPDATES##" in reply:

            try:

                match = re.search(
                    r"##UPDATES##\s*(\[.*?\])\s*##END_UPDATES##",
                    reply,
                    re.DOTALL
                )

                if match:

                    edits = json.loads(
                        match.group(1)
                    )

                    updated_df = dataframe.copy()

                    for edit in edits:

                        row = int(edit["row"])
                        column = edit["column"]
                        value = edit["value"]

                        if row < len(updated_df):
                            
                            # If AI suggested a new column (like 'Remarks'), create it
                            if column not in updated_df.columns:
                                updated_df[column] = pd.Series(dtype='object')
                            
                            # Ensure the value is cast properly or the column is changed to object
                            # to prevent "Invalid value for dtype 'float64'"
                            col_dtype = updated_df[column].dtype
                            try:
                                if pd.api.types.is_numeric_dtype(col_dtype):
                                    value = pd.to_numeric(value)
                                elif pd.api.types.is_datetime64_any_dtype(col_dtype):
                                    value = pd.to_datetime(value)
                            except ValueError:
                                # Convert column to string/object if cast fails
                                updated_df[column] = updated_df[column].astype(object)

                            updated_df.at[
                                row,
                                column
                            ] = value

                    reply = re.sub(
                        r"##UPDATES##.*?##END_UPDATES##",
                        "",
                        reply,
                        flags=re.DOTALL
                    ).strip()

            except Exception as e:

                reply += (
                    f"\n\n⚠️ Update Error: {e}"
                )

        return reply, updated_df

    except Exception as e:

        return (
            f"❌ Gemini Error: {e}",
            None
        )

# =========================================================
# CHAT WINDOW
# =========================================================

st.subheader(
    f"💬 {st.session_state.current_chat}"
)

current_messages = st.session_state.chat_sessions[
    st.session_state.current_chat
]

for msg in current_messages:

    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# =========================================================
# CHAT INPUT
# =========================================================

prompt = st.chat_input(
    "Ask about the plan or request updates..."
)

# =========================================================
# HANDLE USER INPUT
# =========================================================

if prompt:

    with st.chat_message("user"):
        st.markdown(prompt)

    current_messages.append({
        "role": "user",
        "content": prompt
    })

    if st.session_state.df is None:

        msg = (
            "⚠️ Please upload an "
            "Excel file first."
        )

        with st.chat_message("assistant"):
            st.markdown(msg)

        current_messages.append({
            "role": "assistant",
            "content": msg
        })

    else:

        thinking_msgs = [
            "🤖 Analysing project timeline...",
            "📊 Reviewing dependencies...",
            "⚡ Finding bottlenecks...",
            "🧠 Generating recommendations...",
            "📅 Checking milestones..."
        ]

        with st.chat_message("assistant"):

            with st.spinner(
                random.choice(thinking_msgs)
            ):

                reply, updated_df = (
                    get_llm_response(
                        prompt,
                        st.session_state.df
                    )
                )

                st.markdown(reply)

                current_messages.append({
                    "role": "assistant",
                    "content": reply
                })

                if updated_df is not None:

                    st.session_state.df = updated_df

                    st.session_state.is_modified = True

                    st.toast(
                        "✨ Project Plan updated by AI!",
                        icon="✅"
                    )

                    st.balloons()

                    st.success(
                        "✅ Table Updated Successfully!"
                    )

                    time.sleep(1)

                    st.rerun()