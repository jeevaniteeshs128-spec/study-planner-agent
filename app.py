import streamlit as st

from agent_core import STEP_LIMIT, run_agent


st.set_page_config(
    page_title="Study Planner AI",
    page_icon="📚",
    layout="centered",
)

st.markdown(
    """
    <style>
    .block-container { max-width: 900px; padding-top: 2rem; }
    [data-testid="stSidebar"] { border-right: 1px solid rgba(128, 128, 128, .2); }
    .stChatMessage { border-radius: 12px; }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Study Planner AI")
st.caption("A read-only academic planning assistant for your upcoming assignments.")

with st.sidebar:
    st.subheader("Connect Gemini")
    api_key = st.text_input(
        "Gemini API key",
        type="password",
        help="Used for this session only. It is not saved by this app.",
        key="gemini_api_key",
    )
    st.caption("Your key is sent to Google Gemini to generate responses.")
    if st.button("Clear chat", use_container_width=True):
        st.session_state["study_planner_history"] = []
        st.rerun()

if "study_planner_history" not in st.session_state:
    st.session_state["study_planner_history"] = []

history = st.session_state["study_planner_history"]
for item in history:
    with st.chat_message(item["role"]):
        st.markdown(item["content"])
        if item["role"] == "assistant" and item.get("trace"):
            with st.expander("Agent Steps"):
                for index, step in enumerate(item["trace"], start=1):
                    st.markdown(f"**{index}. `{step['tool']}`**")
                    st.code(step["arguments"], language="json")
                    st.markdown(f"**Result**\n\n{step['result']}")
        if item["role"] == "assistant" and item.get("step_limit_reached"):
            st.warning(
                f"The agent reached its {STEP_LIMIT}-step limit. "
                "Try a narrower question."
            )

if prompt := st.chat_input("Ask about deadlines or a study plan"):
    if not api_key.strip():
        st.warning("Enter your Gemini API key in the sidebar to start a chat.")
    else:
        prior_messages = [
            {"role": item["role"], "content": item["content"]}
            for item in history
            if item["role"] in ("user", "assistant")
        ]
        history.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        with st.chat_message("assistant"):
            with st.spinner("Planning..."):
                result = run_agent(api_key.strip(), prompt, prior_messages)
            st.markdown(result["response"])
            if result["trace"]:
                with st.expander("Agent Steps"):
                    for index, step in enumerate(result["trace"], start=1):
                        st.markdown(f"**{index}. `{step['tool']}`**")
                        st.code(step["arguments"], language="json")
                        st.markdown(f"**Result**\n\n{step['result']}")
            if result["step_limit_reached"]:
                st.warning(
                    f"The agent reached its {STEP_LIMIT}-step limit. "
                    "Try a narrower question."
                )
        history.append(
            {
                "role": "assistant",
                "content": result["response"],
                "trace": result["trace"],
                "step_limit_reached": result["step_limit_reached"],
            }
        )
