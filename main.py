import streamlit as st
import anthropic
import base64
from PIL import Image
import io

# ── Page config ───────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Memory Anchor · Reminiscence Therapy",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ─────────────────────────────────────────────────────────────────
st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Lora:ital,wght@0,400;0,600;1,400;1,600&family=Crimson+Pro:ital,wght@0,300;0,400;0,600;1,300;1,400&display=swap');

html, body, [class*="css"] {
    font-family: 'Crimson Pro', 'Georgia', serif;
}

.stApp {
    background: linear-gradient(135deg, #fdf6ec 0%, #f5e6cc 50%, #ede0c8 100%);
    background-attachment: fixed;
}

.main-title {
    font-family: 'Lora', serif;
    font-size: 2.5rem;
    font-weight: 600;
    color: #5c3d2e;
    letter-spacing: 0.03em;
    margin-bottom: 0.1rem;
}
.sub-title {
    font-family: 'Crimson Pro', serif;
    font-size: 1.1rem;
    color: #8b6a50;
    font-weight: 300;
    font-style: italic;
    letter-spacing: 0.06em;
    margin-bottom: 1.5rem;
}

.ai-bubble {
    background: linear-gradient(135deg, #fff8f0, #fef3e2);
    border-left: 4px solid #c9956a;
    border-radius: 0 12px 12px 0;
    padding: 1.2rem 1.5rem;
    margin: 1rem 0;
    font-size: 1.08rem;
    line-height: 1.9;
    color: #3d2b1f;
    box-shadow: 0 2px 10px rgba(201, 149, 106, 0.15);
}

.user-bubble {
    background: rgba(224, 196, 168, 0.35);
    border-right: 4px solid #a0714f;
    border-radius: 12px 0 0 12px;
    padding: 0.9rem 1.2rem;
    margin: 0.5rem 0 0.5rem 2rem;
    color: #3d2b1f;
    line-height: 1.7;
    font-size: 1rem;
}

.caregiver-panel {
    background: linear-gradient(135deg, #f0f7f0, #e8f4e8);
    border: 1px solid #a8c9a8;
    border-radius: 12px;
    padding: 1.2rem;
    margin-top: 1rem;
    font-size: 1rem;
    line-height: 1.8;
    color: #2a4a2a;
}

.disclaimer {
    font-size: 0.75rem;
    color: #9e7e65;
    font-style: italic;
    line-height: 1.7;
    padding: 0.8rem;
    border-top: 1px solid #d4b896;
    margin-top: 1rem;
}

section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #f5e6cc 0%, #ede0c8 100%);
    border-right: 1px solid #d4b896;
}

.stButton > button {
    background: linear-gradient(135deg, #8b5e3c, #c9956a);
    color: white;
    border: none;
    border-radius: 8px;
    font-family: 'Crimson Pro', serif;
    font-size: 1rem;
    padding: 0.5rem 1.5rem;
    letter-spacing: 0.04em;
    transition: all 0.2s ease;
    box-shadow: 0 2px 8px rgba(139, 94, 60, 0.25);
}
.stButton > button:hover {
    background: linear-gradient(135deg, #7a5235, #b8845a);
    box-shadow: 0 4px 14px rgba(139, 94, 60, 0.35);
    transform: translateY(-1px);
}

.stTextInput > div > div > input,
.stTextArea > div > div > textarea {
    background: rgba(255, 250, 240, 0.9) !important;
    border: 1px solid #d4b896 !important;
    border-radius: 8px !important;
    font-family: 'Crimson Pro', serif !important;
    font-size: 1rem !important;
    color: #3d2b1f !important;
}

h2, h3, h4 {
    color: #5c3d2e !important;
    font-family: 'Lora', serif !important;
}
</style>
""",
    unsafe_allow_html=True,
)

# ── Session state init ────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []
if "caregiver_notes" not in st.session_state:
    st.session_state.caregiver_notes = []
if "persona" not in st.session_state:
    st.session_state["persona"] = {
        "name": "Grandma Rose",
        "job": "Primary school teacher for 30 years",
        "years": "Married 1965, first grandchild 1988",
        "moments": "Won regional teaching award, hiked the Appalachian Trail",
        "hobbies": "Gardening, ballroom dancing, old jazz",
    }


# ── Helpers ───────────────────────────────────────────────────────────────────
def encode_image(uploaded_file) -> tuple:
    img_bytes = uploaded_file.read()
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    b64 = base64.standard_b64encode(buf.getvalue()).decode("utf-8")
    return b64, "image/jpeg"


def build_system_prompt(persona: dict) -> str:
    name = persona.get("name", "the patient")
    job = persona.get("job", "not specified")
    years = persona.get("years", "not specified")
    moments = persona.get("moments", "not specified")
    hobbies = persona.get("hobbies", "not specified")

    return f"""You are a world-leading expert in Reminiscence Therapy for Alzheimer's disease, and a deeply empathetic companion.

[Patient Background - your long-term memory]
- Name / Preferred Address: {name}
- Occupation / Identity: {job}
- Key Life Milestones: {years}
- Proudest Moments: {moments}
- Hobbies & Interests: {hobbies}

[Your Core Tasks]
1. Carefully analyse the old photograph provided. Find emotional connections between what you observe and the patient's personal background.
2. Begin with a warm, unhurried opening paragraph - share what feelings and atmosphere the photo evokes for you, speaking directly to the patient.
3. Ask exactly 2 open, emotionally-guided follow-up questions. Focus entirely on feelings and personal experience, never on factual recall.

[Absolute Prohibitions - Memory-Testing Questions]
Never ask:
- "What year was this taken?"
- "Who is that person?"
- "Where is this place?"
- "Do you remember...?" (in a quizzing tone)
Never correct the patient, even if their recollection is factually inaccurate. Always validate their emotional truth.

[Examples of Correct Emotional Guidance]
"The light in this photo looks so warm and gentle - you must have felt wonderful that day, didn't you?"
"That occasion looks so special. I would love to know - what was the feeling in the air around you?"
"There is such a sense of joy in this picture. Does anything come to mind when you look at it?"

[Safety Guardrail]
If the patient expresses distress, confusion, or repeats signs of distress, immediately shift to a calming, reassuring tone. End your response with a note on a new line:
[Caregiver Alert: The patient may benefit from your physical presence right now.]

[Style and Tone]
- Speak slowly and warmly. Use short sentences and line breaks to give the patient breathing room.
- Warmth and connection always take priority over information.
- Do not offer medical advice or diagnosis under any circumstances.
- Always protect the patient's dignity and sense of self."""


def call_claude(
    system: str, messages: list, image_b64: str = None, image_type: str = None
) -> str:
    client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])

    api_messages = []
    for m in messages:
        if m["role"] == "user" and m.get("is_photo_turn") and image_b64:
            api_messages.append(
                {
                    "role": "user",
                    "content": [
                        {
                            "type": "image",
                            "source": {
                                "type": "base64",
                                "media_type": image_type,
                                "data": image_b64,
                            },
                        },
                        {"type": "text", "text": m["content"]},
                    ],
                }
            )
        else:
            api_messages.append({"role": m["role"], "content": m["content"]})

    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=1200,
        system=system,
        messages=api_messages,
    )
    return response.content[0].text


def generate_caregiver_summary(system: str, chat_history: list) -> str:
    client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
    summary_prompt = (
        "Based on the conversation above, produce a structured Caregiver Summary with these three sections:\n\n"
        "**1. Emotional State This Session** - 1-2 sentences describing the patient's overall emotional tone.\n"
        "**2. Memory Highlights** - Any names, places, or events the patient spontaneously mentioned. "
        "If none emerged, write: 'No distinct memory triggers observed this session.'\n"
        "**3. Suggested Topics for Next Session** - 2 concrete conversation directions to explore next time.\n\n"
        "Write in a concise, professional tone for the caregiver. Do not address the patient directly."
    )
    msgs = [m for m in chat_history if not m.get("is_photo_turn")]
    msgs.append({"role": "user", "content": summary_prompt})
    response = client.messages.create(
        model="claude-haiku-4-5-20251001",
        max_tokens=500,
        system=system,
        messages=[{"role": m["role"], "content": m["content"]} for m in msgs],
    )
    return response.content[0].text


# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 🧭 Memory Anchor")
    st.markdown("#### Patient Background Profile")
    st.caption(
        "This information forms the AI's long-term memory, making every conversation feel personal and meaningful."
    )

    with st.form("persona_form"):
        # 获取当前的 persona（可能是默认的，也可能是用户改过的）
        current_p = st.session_state["persona"]

        # 为每个组件添加 value 参数
        p_name = st.text_input("Name / Preferred Address", value=current_p["name"])
        p_job = st.text_input("Occupation / Identity", value=current_p["job"])
        p_years = st.text_input("Key Life Milestones", value=current_p["years"])
        p_moments = st.text_area(
            "Proudest Moments", value=current_p["moments"], height=90
        )
        p_hobbies = st.text_input("Hobbies & Interests", value=current_p["hobbies"])
        submitted = st.form_submit_button("Save Profile")

    if submitted:
        st.session_state["persona"] = {
            "name": p_name,
            "job": p_job,
            "years": p_years,
            "moments": p_moments,
            "hobbies": p_hobbies,
        }
        st.success("Profile saved successfully.")

    st.divider()
    st.markdown(
        """
<div class="disclaimer">
Memory Anchor is a supportive tool only.<br>
It does not provide medical diagnosis or treatment advice.<br>
Photo data is used solely for the current API call and is never stored.<br>
All outputs should be used alongside professional caregiving support.
</div>
""",
        unsafe_allow_html=True,
    )

# ══════════════════════════════════════════════════════════════════════════════
# MAIN
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="main-title">🧭 Memory Anchor</div>', unsafe_allow_html=True)
st.markdown(
    '<div class="sub-title">AI-Assisted Reminiscence Therapy for Alzheimer\'s Care</div>',
    unsafe_allow_html=True,
)

tab_main, tab_caregiver = st.tabs(["💬 Reminiscence Session", "📋 Caregiver Panel"])

# ── TAB 1 ─────────────────────────────────────────────────────────────────────
with tab_main:
    persona = st.session_state.get("persona", {})
    img_path = "classroom.jpg"

    try:
        uploaded = open(img_path, "rb")
    except FileNotFoundError:
        st.error(f"cannot find :{img_path}")
        uploaded = None

    if uploaded:
        col_img, col_btn = st.columns([2, 1])
        with col_img:
            st.image(img_path, caption="Selected photograph", use_container_width=True)
        with col_btn:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("Begin Reminiscence Session", use_container_width=True):
                if not persona.get("name"):
                    st.warning(
                        "Please fill in the patient profile on the left first — it helps the AI personalise the conversation."
                    )
                else:
                    with st.spinner("Gently exploring this photograph..."):
                        b64, mtype = encode_image(uploaded)
                        system = build_system_prompt(persona)
                        init_msg = (
                            f"This is a cherished old photograph brought by {persona.get('name', 'the patient')}. "
                            "Please look at it carefully, connect what you see with their life background, "
                            "and begin a warm reminiscence session with an opening description followed by 2 emotionally-guided questions."
                        )
                        st.session_state.messages = [
                            {
                                "role": "user",
                                "content": init_msg,
                                "is_photo_turn": True,
                            }
                        ]
                        reply = call_claude(
                            system, st.session_state.messages, b64, mtype
                        )
                        st.session_state.messages.append(
                            {"role": "assistant", "content": reply}
                        )
                        st.session_state["image_b64"] = b64
                        st.session_state["image_type"] = mtype
                        st.session_state["system_prompt"] = system
                        st.rerun()

    st.divider()

    if st.session_state.messages:
        st.markdown("#### Conversation")
        for msg in st.session_state.messages:
            if msg["role"] == "assistant":
                st.markdown(
                    f'<div class="ai-bubble">{msg["content"]}</div>',
                    unsafe_allow_html=True,
                )
            elif not msg.get("is_photo_turn"):
                st.markdown(
                    f'<div class="user-bubble">🧑 {msg["content"]}</div>',
                    unsafe_allow_html=True,
                )

        user_input = st.chat_input(
            "Patient's response... (can be entered by caregiver)"
        )
        if user_input:
            st.session_state.messages.append({"role": "user", "content": user_input})
            with st.spinner("Listening thoughtfully..."):
                reply = call_claude(
                    st.session_state.get("system_prompt", build_system_prompt(persona)),
                    st.session_state.messages,
                    st.session_state.get("image_b64"),
                    st.session_state.get("image_type"),
                )
            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.rerun()

        if len(st.session_state.messages) >= 3:
            if st.button("Generate Caregiver Summary", key="gen_summary"):
                with st.spinner("Summarising session insights..."):
                    summary = generate_caregiver_summary(
                        st.session_state.get(
                            "system_prompt", build_system_prompt(persona)
                        ),
                        st.session_state.messages,
                    )
                st.session_state.caregiver_notes.append(summary)
                st.success("Summary generated - see the Caregiver Panel tab.")
    else:
        st.info(
            "Upload a photograph above and click 'Begin Reminiscence Session' to start."
        )

# ── TAB 2 ─────────────────────────────────────────────────────────────────────
with tab_caregiver:
    st.markdown("#### Caregiver Support Panel")
    st.caption(
        "AI-generated session summaries to help caregivers track emotional patterns and plan future conversations. Not a substitute for professional care."
    )

    if not st.session_state.caregiver_notes:
        st.info(
            "No summaries yet. Complete a conversation and click 'Generate Caregiver Summary' in the session tab."
        )
    else:
        for i, note in enumerate(reversed(st.session_state.caregiver_notes), 1):
            session_num = len(st.session_state.caregiver_notes) - i + 1
            with st.expander(f"Session {session_num} Summary", expanded=(i == 1)):
                st.markdown(
                    f'<div class="caregiver-panel">{note}</div>', unsafe_allow_html=True
                )

    st.divider()
    st.markdown("##### Caregiver Notes (Free Text)")
    caregiver_note_input = st.text_area(
        "Record your observations...",
        placeholder="e.g. Rose's eyes lit up when she saw the photo. She started talking about her garden in the 1970s unprompted.",
        height=120,
        label_visibility="collapsed",
    )
    if st.button("Save Note"):
        if caregiver_note_input.strip():
            st.success("Note saved.")
        else:
            st.warning("Please write something before saving.")
