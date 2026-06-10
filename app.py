import streamlit as st
import boto3
import json
import uuid

# ── page config ──────────────────────────────────────────────
st.set_page_config(
    page_title="AgentCore Chat",
    page_icon="🤖",
    layout="centered",
)

# ── custom CSS ───────────────────────────────────────────────
st.markdown("""
<style>
/* hide default streamlit chrome */
#MainMenu, footer, header {visibility: hidden;}

/* page background */
.stApp { background-color: #0c0e14; }

/* sidebar */
[data-testid="stSidebar"] {
    background-color: #13151f;
    border-right: 1px solid rgba(255,255,255,0.06);
}
[data-testid="stSidebar"] * { color: #dde1f0 !important; }

/* inputs */
.stTextInput input, .stTextArea textarea {
    background-color: #1c1f2e !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    color: #dde1f0 !important;
    border-radius: 8px !important;
}
.stTextInput input:focus, .stTextArea textarea:focus {
    border-color: #00d4aa !important;
    box-shadow: 0 0 0 1px #00d4aa44 !important;
}

/* buttons */
.stButton > button {
    background-color: #00d4aa !important;
    color: #0c0e14 !important;
    border: none !important;
    border-radius: 8px !important;
    font-weight: 500 !important;
    transition: opacity .15s !important;
}
.stButton > button:hover { opacity: 0.85 !important; }

/* chat messages */
[data-testid="stChatMessage"] {
    background-color: #13151f !important;
    border: 1px solid rgba(255,255,255,0.06) !important;
    border-radius: 12px !important;
    margin-bottom: 8px !important;
}

/* chat input */
[data-testid="stChatInput"] textarea {
    background-color: #1c1f2e !important;
    border: 1px solid rgba(255,255,255,0.1) !important;
    color: #dde1f0 !important;
    border-radius: 12px !important;
}

/* labels */
label { color: #6b7194 !important; font-size: 12px !important; }

/* code blocks */
code { color: #00d4aa !important; background: #1c1f2e !important; }
pre  { background: #1c1f2e !important; border-radius: 8px !important; }

/* divider */
hr { border-color: rgba(255,255,255,0.06) !important; }

/* session pill */
.session-pill {
    display: inline-block;
    background: #00d4aa18;
    border: 1px solid #00d4aa44;
    color: #00d4aa;
    font-size: 11px;
    font-family: monospace;
    padding: 3px 10px;
    border-radius: 20px;
    margin-bottom: 12px;
}
</style>
""", unsafe_allow_html=True)


# ── session state defaults ────────────────────────────────────
def make_session_id():
    # AgentCore requires 33+ chars
    return "session-" + str(uuid.uuid4())   # 8 + 36 = 44 chars

if "session_id"  not in st.session_state:
    st.session_state.session_id = make_session_id()
if "messages"    not in st.session_state:
    st.session_state.messages = []
if "agent_arn"   not in st.session_state:
    st.session_state.agent_arn = "arn:aws:bedrock-agentcore:ap-southeast-1:037311008027:runtime/RequestManagerAgent_RequestManagerAgent-Xnz3cSBTuQ"
if "region"      not in st.session_state:
    st.session_state.region = "ap-southeast-1"
if "qualifier"   not in st.session_state:
    st.session_state.qualifier = ""


# ── sidebar ───────────────────────────────────────────────────
with st.sidebar:
    st.markdown("## ⚙ Configuration")
    st.divider()

    st.session_state.agent_arn = st.text_input(
        "Agent Runtime ARN",
        value=st.session_state.agent_arn,
        help="Your AgentCore runtime ARN"
    )
    st.session_state.region = st.text_input(
        "AWS Region",
        value=st.session_state.region,
    )
    st.session_state.qualifier = st.text_input(
        "Qualifier (optional)",
        value=st.session_state.qualifier,
        placeholder="Leave blank for DEFAULT endpoint",
    )

    st.divider()
    st.markdown("**Session**")
    st.markdown(
        f'<div class="session-pill">{st.session_state.session_id[:30]}…</div>',
        unsafe_allow_html=True
    )
    if st.button("🔄 New session", use_container_width=True):
        st.session_state.session_id = make_session_id()
        st.session_state.messages   = []
        st.rerun()

    st.divider()
    st.markdown(
        '<span style="color:#6b7194;font-size:11px;">Calls AgentCore directly via boto3.<br>'
        'Credentials from your AWS environment,<br>'
        'IAM role, or ~/.aws/credentials</span>',
        unsafe_allow_html=True
    )


# ── AgentCore call ────────────────────────────────────────────
def invoke_agent(prompt: str) -> str:
    client = boto3.client("bedrock-agentcore", region_name=st.session_state.region)

    kwargs = dict(
        agentRuntimeArn  = st.session_state.agent_arn,
        runtimeSessionId = st.session_state.session_id,
        payload          = json.dumps({"prompt": prompt}),
    )
    if st.session_state.qualifier:
        kwargs["qualifier"] = st.session_state.qualifier

    response  = client.invoke_agent_runtime(**kwargs)
    raw       = response["response"].read()
    data      = json.loads(raw)

    # extract text from common response shapes
    if isinstance(data, str):
        return data
    for key in ("response", "completion", "output", "text", "answer", "result"):
        if key in data:
            return data[key]
    return json.dumps(data, indent=2)


# ── main UI ───────────────────────────────────────────────────
st.markdown("## 🤖 AgentCore Chat")
st.markdown(
    f'<div class="session-pill">session · {st.session_state.session_id}</div>',
    unsafe_allow_html=True
)

# render history
for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

# empty state
if not st.session_state.messages:
    with st.chat_message("assistant"):
        st.markdown(
            "👋 Hi! I'm your **RequestManager Agent** running on Bedrock AgentCore.\n\n"
            "Try asking me:\n"
            "- *Explain machine learning in simple terms*\n"
            "- *What can you help me with?*\n"
            "- *Summarize a topic for me*"
        )

# chat input
if prompt := st.chat_input("Send a message…"):
    # show user message
    st.session_state.messages.append({"role": "user", "content": prompt})
    with st.chat_message("user"):
        st.markdown(prompt)

    # call agent
    with st.chat_message("assistant"):
        with st.spinner("Thinking…"):
            try:
                reply = invoke_agent(prompt)
                st.markdown(reply)
                st.session_state.messages.append({"role": "assistant", "content": reply})
            except Exception as e:
                err = f"⚠ **Error:** {str(e)}"
                st.error(err)
                st.session_state.messages.append({"role": "assistant", "content": err})
