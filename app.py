"""Streamlit interface for the AI Content Generator."""

import os

import streamlit as st

from content_generator import ContentGenerator, GenerationRequest
from content_generator.prompts import CONTENT_TYPES, LENGTHS, TONES
from content_generator.providers import ProviderError, get_provider

try:
    from dotenv import load_dotenv

    load_dotenv()
except ImportError:
    pass


st.set_page_config(
    page_title="AI Content Generator",
    page_icon="",
    layout="wide",
)

st.markdown(
    """
    <style>
    :section[data-testid="stSidebar"] {background: #f7f8fa;}
    .block-container {max-width: 1180px; padding-top: 2rem;}
    h1, h2, h3 {color: #17233c !important; letter-spacing: -0.02em;}
    .app-title {font-size: 1.05rem; font-weight: 700; color: #17233c; margin-bottom: 1rem;}
    .panel {background: #fff; border: 1px solid #e3e7ed; border-radius: 10px; padding: 1.25rem;}
    .metric-card {background: #fff; border: 1px solid #e3e7ed; border-radius: 8px; padding: 1rem;}
    .recent-item {border-bottom: 1px solid #edf0f4; padding: 0.8rem 0;}
    .recent-item:last-child {border-bottom: 0;}
    .meta {color: #667085; font-size: 0.82rem;}
    div[data-testid="stButton"] button {border-radius: 7px; min-height: 42px;}
    div[data-testid="stMetric"] {background: #f8fafc; border: 1px solid #e3e7ed; border-radius: 8px; padding: 0.75rem;}
    </style>
    """,
    unsafe_allow_html=True,
)


if "history" not in st.session_state:
    st.session_state.history = []
if "result" not in st.session_state:
    st.session_state.result = None


with st.sidebar:
    st.markdown('<div class="app-title">AI Content Generator</div>', unsafe_allow_html=True)
    page = st.radio(
        "Navigation",
        ["Dashboard", "Content Generator"],
        label_visibility="collapsed",
    )
    st.divider()
    st.subheader("AI settings")
    provider_name = st.selectbox(
        "Provider",
        ["demo", "openai", "gemini"],
        help="Demo uses local templates. OpenAI and Gemini require an API key.",
    )
    key_env = {"openai": "OPENAI_API_KEY", "gemini": "GEMINI_API_KEY"}.get(provider_name)
    api_key = ""
    if key_env:
        api_key = st.text_input(
            key_env,
            type="password",
            value=os.getenv(key_env, ""),
            help="This key is kept in memory for the current session.",
        )
    temperature = st.slider("Creativity", 0.0, 1.0, 0.7, 0.05)


def make_request(content_key, topic, tone, length, refinement="", previous_content=""):
    kwargs = {"api_key": api_key} if key_env else {}
    generator = ContentGenerator(get_provider(provider_name, **kwargs))
    return generator, GenerationRequest(
        content_key,
        topic,
        tone,
        length,
        refinement,
        temperature,
        previous_content,
    )


def generate_content(refinement="", previous_content="", regenerate=False):
    if not st.session_state.topic.strip():
        st.warning("Enter a topic before generating content.")
        return False
    if regenerate and st.session_state.result is None:
        st.warning("Generate content before using Regenerate.")
        return False
    if previous_content and not regenerate:
        previous_content = ""

    try:
        generator, request = make_request(
            st.session_state.content_key,
            st.session_state.topic,
            st.session_state.tone,
            st.session_state.length,
            refinement,
            previous_content,
        )
        with st.spinner("Generating content..."):
            result = (
                generator.regenerate(request, refinement)
                if regenerate
                else generator.generate(request)
            )
        st.session_state.result = result
        st.session_state.history.insert(
            0,
            {
                "topic": st.session_state.topic.strip(),
                "content_type": result.request.content_type,
                "tone": result.request.tone,
                "words": result.stats.words,
                "provider": result.provider,
            },
        )
        st.session_state.history = st.session_state.history[:10]
        return True
    except (ValueError, ProviderError) as exc:
        st.error(str(exc))
        return False


if page == "Dashboard":
    st.title("Dashboard")
    st.caption("Overview of activity in this session")

    total = len(st.session_state.history)
    available_types = len(CONTENT_TYPES)
    m1, m2, m3 = st.columns(3)
    m1.metric("Total generations", total)
    m2.metric("Available content types", available_types)
    m3.metric("Active provider", provider_name.title())

    st.markdown("### Recent generated content")
    if st.session_state.history:
        for item in st.session_state.history:
            type_label = CONTENT_TYPES[item["content_type"]].label
            st.markdown(
                f'<div class="recent-item"><strong>{item["topic"]}</strong>'
                f'<div class="meta">{type_label} · {item["tone"]} · {item["words"]} words · {item["provider"]}</div></div>',
                unsafe_allow_html=True,
            )
    else:
        st.info("Generated content will appear here.")

else:
    st.title("Content Generator")
    st.caption("Turn a topic into a clear, on-brand first draft.")

    input_col, output_col = st.columns([0.42, 0.58], gap="large")

    with input_col:
        st.markdown("### 1. Add your brief")
        content_key = st.selectbox(
            "Content type",
            list(CONTENT_TYPES),
            format_func=lambda key: CONTENT_TYPES[key].label,
            key="content_key",
        )
        label = "Text to summarize" if content_key == "summary" else "Topic"
        topic = st.text_area(
            label,
            height=145,
            placeholder=(
                "Text to summarize"
                if content_key == "summary"
                else "e.g. Benefits of artificial intelligence in education"
            ),
            key="topic",
        )
        tone = st.selectbox("Tone", TONES, key="tone")
        length = st.selectbox("Length", list(LENGTHS), index=1, key="length")

        if st.button("Generate Content", type="primary", use_container_width=True):
            generate_content()

    with output_col:
        st.markdown("### 2. Review result")
        result = st.session_state.result
        if result:
            st.markdown(f"**{CONTENT_TYPES[result.request.content_type].label}**")
            st.markdown(f'<span class="meta">Tone: {result.request.tone}</span>', unsafe_allow_html=True)
            st.markdown(result.text)

            w1, w2 = st.columns(2)
            w1.metric("Words", result.stats.words)
            w2.metric("Characters", result.stats.characters)

            st.markdown("#### Actions")
            copy_col, download_col = st.columns(2)
            with copy_col:
                st.code(result.text, language="markdown")
            with download_col:
                st.download_button(
                    "Download",
                    result.text,
                    file_name="generated-content.md",
                    mime="text/markdown",
                    use_container_width=True,
                )

            if st.button("Regenerate", use_container_width=True):
                generate_content(
                    refinement="",
                    previous_content=result.text,
                    regenerate=True,
                )
                st.rerun()

            st.markdown("#### Refine")
            refinement = st.text_area(
                "Additional instructions",
                height=90,
                placeholder="e.g. Make it shorter and more persuasive",
                key="refinement",
            )
            if st.button("Refine Content", use_container_width=True):
                if not refinement.strip():
                    st.warning("Enter a refinement instruction.")
                else:
                    generate_content(
                        refinement=refinement,
                        previous_content=result.text,
                        regenerate=True,
                    )
                    st.rerun()
        else:
            st.info("Your generated content will appear here.")
