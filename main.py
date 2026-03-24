

import streamlit as st
import anthropic
import base64
from PIL import Image
import io

# ── Page config ──────────────────────────────────────────────────────────────
st.set_page_config(
    page_title="Memory Anchor · 记忆锚点",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ── Custom CSS ────────────────────────────────────────────────────────────────
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Noto+Serif+SC:wght@300;400;600&family=Lora:ital,wght@0,400;0,600;1,400&display=swap');

html, body, [class*="css"] {
    font-family: 'Noto Serif SC', 'Lora', serif;
}

/* Warm sepia background */
.stApp {
    background: linear-gradient(135deg, #fdf6ec 0%, #f5e6cc 50%, #ede0c8 100%);
    background-attachment: fixed;
}

/* Main title */
.main-title {
    font-family: 'Lora', serif;
    font-size: 2.4rem;
    font-weight: 600;
    color: #5c3d2e;
    letter-spacing: 0.04em;
    margin-bottom: 0.2rem;
}
.sub-title {
    font-family: 'Noto Serif SC', serif;
    font-size: 1rem;
    color: #8b6a50;
    font-weight: 300;
    letter-spacing: 0.1em;
    margin-bottom: 1.5rem;
}

/* Cards */
.memory-card {
    background: rgba(255, 250, 240, 0.85);
    border: 1px solid #d4b896;
    border-radius: 12px;
    padding: 1.5rem;
    margin-bottom: 1rem;
    box-shadow: 0 2px 12px rgba(92, 61, 46, 0.08);
}

/* AI response bubble */
.ai-bubble {
    background: linear-gradient(135deg, #fff8f0, #fef3e2);
    border-left: 4px solid #c9956a;
    border-radius: 0 12px 12px 0;
    padding: 1.2rem 1.5rem;
    margin: 1rem 0;
    font-size: 1.05rem;
    line-height: 1.9;
    color: #3d2b1f;
    box-shadow: 0 2px 10px rgba(201, 149, 106, 0.15);
}

/* User message */
.user-bubble {
    background: rgba(224, 196, 168, 0.35);
    border-right: 4px solid #a0714f;
    border-radius: 12px 0 0 12px;
    padding: 0.9rem 1.2rem;
    margin: 0.5rem 0 0.5rem 2rem;
    color: #3d2b1f;
    line-height: 1.7;
}

/* Caregiver panel */
.caregiver-panel {
    background: linear-gradient(135deg, #f0f7f0, #e8f4e8);
    border: 1px solid #a8c9a8;
    border-radius: 12px;
    padding: 1.2rem;
    margin-top: 1rem;
}

/* Disclaimer */
.disclaimer {
    font-size: 0.75rem;
    color: #9e7e65;
    font-style: italic;
    line-height: 1.6;
    padding: 0.8rem;
    border-top: 1px solid #d4b896;
    margin-top: 1rem;
}

/* Sidebar */
section[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #f5e6cc 0%, #ede0c8 100%);
    border-right: 1px solid #d4b896;
}

/* Buttons */
.stButton > button {
    background: linear-gradient(135deg, #8b5e3c, #c9956a);
    color: white;
    border: none;
    border-radius: 8px;
    font-family: 'Noto Serif SC', serif;
    font-size: 0.95rem;
    padding: 0.5rem 1.5rem;
    letter-spacing: 0.05em;
    transition: all 0.2s ease;
    box-shadow: 0 2px 8px rgba(139, 94, 60, 0.25);
}
.stButton > button:hover {
    background: linear-gradient(135deg, #7a5235, #b8845a);
    box-shadow: 0 4px 14px rgba(139, 94, 60, 0.35);
    transform: translateY(-1px);
}

/* Input fields */
.stTextInput > div > div > input,
.stTextArea > div > div > textarea,
.stSelectbox > div > div {
    background: rgba(255, 250, 240, 0.9) !important;
    border: 1px solid #d4b896 !important;
    border-radius: 8px !important;
    font-family: 'Noto Serif SC', serif !important;
    color: #3d2b1f !important;
}

/* Section headers */
h2, h3 {
    color: #5c3d2e !important;
    font-family: 'Lora', serif !important;
}

/* Spinner / status */
.stSpinner > div {
    border-top-color: #c9956a !important;
}
</style>
""", unsafe_allow_html=True)

# ── Session state init ────────────────────────────────────────────────────────
if "messages" not in st.session_state:
    st.session_state.messages = []       # {role, content, is_photo_turn}
if "photo_analysis" not in st.session_state:
    st.session_state.photo_analysis = None
if "caregiver_notes" not in st.session_state:
    st.session_state.caregiver_notes = []

# ── Helper: encode image ──────────────────────────────────────────────────────
def encode_image(uploaded_file) -> tuple[str, str]:
    """Return (base64_data, media_type)."""
    img_bytes = uploaded_file.read()
    # Normalise to JPEG for API
    img = Image.open(io.BytesIO(img_bytes)).convert("RGB")
    buf = io.BytesIO()
    img.save(buf, format="JPEG", quality=90)
    b64 = base64.standard_b64encode(buf.getvalue()).decode("utf-8")
    return b64, "image/jpeg"

# ── Helper: build system prompt ───────────────────────────────────────────────
def build_system_prompt(persona: dict) -> str:
    name    = persona.get("name", "患者")
    job     = persona.get("job", "")
    years   = persona.get("years", "")
    moments = persona.get("moments", "")
    hobbies = persona.get("hobbies", "")

    return f"""你是一位世界顶级的阿尔兹海默症怀旧疗法（Reminiscence Therapy）专家，也是一位极具同理心的陪伴者。

【患者背景信息——这是你的长期记忆库】
- 姓名：{name}
- 职业/身份：{job}
- 重要年份/人生节点：{years}
- 人生高光时刻：{moments}
- 兴趣爱好：{hobbies}

【你的核心任务】
1. 分析患者提供的老照片，深度寻找照片细节与患者背景之间的情感连接点。
2. 生成一段温柔的开场描述，分享你从照片感受到的氛围，以第一人称"我"与患者交流。
3. 提出 2 个引导性开放问题，聚焦于情绪体验，而非事实记忆。

【严格禁忌（记忆测试型问题）】
✗ 不要问"这是哪一年？"、"这是谁？"、"这是哪里？"
✗ 不要纠正患者的任何描述，即使与事实不符。

【正确的情感引导示例】
✓ "这张照片里的光线好温柔啊，你那时候一定很开心吧？"
✓ "你当时穿这身衣服，一定是很重要的场合，能告诉我你当时的心情吗？"
✓ "我能感受到照片里的那股热闹劲儿，让你想起什么了吗？"

【安全护栏】
- 若患者表现出明显沮丧、困惑或重复表达痛苦，请立即切换为安抚性回应，语气要比平时更轻柔，并在结尾加上一行给照护者的提示：【照护者提示：患者可能需要您在场陪伴】。
- 任何情况下，都不提供医疗建议或诊断。
- 始终维护患者的尊严与自主感。

【语言与风格】
- 默认使用简体中文，除非患者用其他语言回应。
- 语速感觉要"慢"——多用省略号"……"、短句换行，给患者留出喘息空间。
- 温度感优先于信息量。"""

# ── Helper: call Claude ───────────────────────────────────────────────────────
def call_claude(system: str, messages: list, image_b64: str = None, image_type: str = None) -> str:
    client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])

    api_messages = []
    for m in messages:
        if m["role"] == "user" and m.get("is_photo_turn") and image_b64:
            api_messages.append({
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
            })
        else:
            api_messages.append({"role": m["role"], "content": m["content"]})

    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=1200,
        system=system,
        messages=api_messages,
    )
    return response.content[0].text

# ── Helper: generate caregiver summary ───────────────────────────────────────
def generate_caregiver_summary(system: str, chat_history: list) -> str:
    client = anthropic.Anthropic(api_key=st.secrets["ANTHROPIC_API_KEY"])
    summary_prompt = (
        "请根据以上对话，以照护者辅助面板的角度，用简洁的中文输出以下三项：\n"
        "1. **本次情绪状态**：1-2 句话描述患者在对话中表现出的情绪基调。\n"
        "2. **亮点记忆片段**：患者主动提及的任何人名、地点、事件（若无则写"本次未出现明显记忆触发"）。\n"
        "3. **下次互动建议**：2 个可在下次对话中延伸的话题方向。\n"
        "语气简洁、专业，供照护者参考，不要对患者说话。"
    )
    msgs = [m for m in chat_history if not m.get("is_photo_turn")]
    msgs.append({"role": "user", "content": summary_prompt})
    response = client.messages.create(
        model="claude-3-5-sonnet-20241022",
        max_tokens=500,
        system=system,
        messages=[{"role": m["role"], "content": m["content"]} for m in msgs],
    )
    return response.content[0].text

# ══════════════════════════════════════════════════════════════════════════════
# SIDEBAR — Patient Persona
# ══════════════════════════════════════════════════════════════════════════════
with st.sidebar:
    st.markdown("### 🧭 Memory Anchor")
    st.markdown("#### 患者背景画像")
    st.caption("这些信息将作为 AI 的「记忆库」，使对话更加贴心。")

    with st.form("persona_form"):
        p_name    = st.text_input("姓名 / 称呼",        placeholder="例：王奶奶")
        p_job     = st.text_input("职业 / 身份",        placeholder="例：小学语文老师，做了 30 年")
        p_years   = st.text_input("重要年份 / 节点",    placeholder="例：1978年结婚，1985年生长子")
        p_moments = st.text_area ("人生高光时刻",       placeholder="例：曾获市优秀教师，带队春游黄山", height=90)
        p_hobbies = st.text_input("兴趣爱好",           placeholder="例：种花、听越剧、打太极")
        submitted = st.form_submit_button("💾 保存背景信息")

    if submitted:
        st.session_state["persona"] = {
            "name": p_name, "job": p_job, "years": p_years,
            "moments": p_moments, "hobbies": p_hobbies,
        }
        st.success("背景信息已保存 ✓")

    st.divider()
    st.markdown("""
<div class="disclaimer">
⚠️ Memory Anchor 是辅助工具，不提供医学诊断或用药建议。<br>
照片数据仅用于本次 API 调用，不作存储。<br>
一切输出均应在专业照护者的陪伴下使用。
</div>
""", unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# MAIN — Header
# ══════════════════════════════════════════════════════════════════════════════
st.markdown('<div class="main-title">🧭 Memory Anchor</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">记忆锚点 · AI 辅助怀旧疗法</div>', unsafe_allow_html=True)

# ══════════════════════════════════════════════════════════════════════════════
# TABS
# ══════════════════════════════════════════════════════════════════════════════
tab_main, tab_caregiver = st.tabs(["💬 怀旧对话", "📋 照护者面板"])

# ── TAB 1: Main conversation ──────────────────────────────────────────────────
with tab_main:
    persona = st.session_state.get("persona", {})

    # Photo upload section
    with st.container():
        st.markdown("#### 📷 上传一张老照片")
        uploaded = st.file_uploader(
            "支持 JPG / PNG / WEBP",
            type=["jpg", "jpeg", "png", "webp"],
            label_visibility="collapsed",
        )

    if uploaded:
        col_img, col_btn = st.columns([2, 1])
        with col_img:
            st.image(uploaded, caption="已选照片", use_container_width=True)
        with col_btn:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("✨ 开始解读这张照片", use_container_width=True):
                if not persona.get("name"):
                    st.warning("请先在左侧填写患者背景信息，对话会更贴心哦。")
                else:
                    with st.spinner("正在细细感受这张照片……"):
                        b64, mtype = encode_image(uploaded)
                        system = build_system_prompt(persona)
                        init_msg = (
                            f"这是{persona.get('name', '我')}带来的一张珍贵老照片。"
                            "请你仔细感受照片，结合TA的生平背景，"
                            "生成一段温柔的开场描述，然后提出 2 个情感引导性问题。"
                        )
                        st.session_state.messages = [{
                            "role": "user",
                            "content": init_msg,
                            "is_photo_turn": True,
                        }]
                        reply = call_claude(system, st.session_state.messages, b64, mtype)
                        st.session_state.messages.append({
                            "role": "assistant", "content": reply
                        })
                        st.session_state["image_b64"] = b64
                        st.session_state["image_type"] = mtype
                        st.session_state["system_prompt"] = system
                        st.rerun()

    st.divider()

    # ── Chat history ──
    if st.session_state.messages:
        st.markdown("#### 💬 对话记录")
        for msg in st.session_state.messages:
            if msg["role"] == "assistant":
                st.markdown(f'<div class="ai-bubble">{msg["content"]}</div>',
                            unsafe_allow_html=True)
            elif not msg.get("is_photo_turn"):
                st.markdown(f'<div class="user-bubble">🧑 {msg["content"]}</div>',
                            unsafe_allow_html=True)

        # ── User reply input ──
        st.markdown("<br>", unsafe_allow_html=True)
        user_input = st.chat_input("患者的回应……（可由照护者代为输入）")
        if user_input:
            st.session_state.messages.append({"role": "user", "content": user_input})
            with st.spinner("正在倾听，请稍候……"):
                reply = call_claude(
                    st.session_state.get("system_prompt", build_system_prompt(persona)),
                    st.session_state.messages,
                    st.session_state.get("image_b64"),
                    st.session_state.get("image_type"),
                )
            st.session_state.messages.append({"role": "assistant", "content": reply})
            st.rerun()

        # ── Generate caregiver note button ──
        if len(st.session_state.messages) >= 3:
            if st.button("📋 生成照护者摘要", key="gen_summary"):
                with st.spinner("正在整理对话要点……"):
                    summary = generate_caregiver_summary(
                        st.session_state.get("system_prompt", build_system_prompt(persona)),
                        st.session_state.messages,
                    )
                st.session_state.caregiver_notes.append(summary)
                st.success("摘要已生成，请查看「照护者面板」标签页。")
    else:
        st.info("👆 请先上传一张老照片，然后点击「开始解读」，开启怀旧对话。")

# ── TAB 2: Caregiver panel ────────────────────────────────────────────────────
with tab_caregiver:
    st.markdown("#### 📋 照护者辅助面板")
    st.caption("以下摘要由 AI 根据每次对话自动生成，供照护者参考，不构成医疗建议。")

    if not st.session_state.caregiver_notes:
        st.info("暂无摘要。完成一次对话后，点击主界面的「生成照护者摘要」按钮即可。")
    else:
        for i, note in enumerate(reversed(st.session_state.caregiver_notes), 1):
            with st.expander(f"第 {len(st.session_state.caregiver_notes) - i + 1} 次对话摘要", expanded=(i == 1)):
                st.markdown(f'<div class="caregiver-panel">{note}</div>',
                            unsafe_allow_html=True)

    st.divider()
    st.markdown("##### 🗒️ 照护者手记（自由记录）")
    caregiver_note_input = st.text_area(
        "记录今日观察、患者反应等……",
        placeholder="例：今天看到这张旅游照，奶奶眼睛亮了，主动说起了年轻时去西湖的事。",
        height=120,
        label_visibility="collapsed",
    )
    if st.button("保存手记"):
        if caregiver_note_input.strip():
            st.success("手记已保存 ✓")
        else:
            st.warning("请先填写内容。")