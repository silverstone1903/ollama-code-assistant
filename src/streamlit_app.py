"""Streamlit UI for Ollama Code Assistant."""

import streamlit as st
import requests
import time
from typing import Optional

# =============================================================================
# CONFIGURATION
# =============================================================================

API_BASE_URL = "http://127.0.0.1:8000"

# Page config
st.set_page_config(
    page_title="Ollama Code Assistant",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

# Custom CSS
st.markdown(
    """
    <style>
    .stAlert {
        padding: 10px;
        margin: 10px 0;
    }
    .code-output {
        background-color: #1e1e1e;
        border-radius: 5px;
        padding: 10px;
    }
    .rate-limit-warning {
        background-color: #ff6b6b;
        color: white;
        padding: 10px;
        border-radius: 5px;
        margin: 10px 0;
    }
    .rate-limit-ok {
        background-color: #51cf66;
        color: white;
        padding: 10px;
        border-radius: 5px;
        margin: 10px 0;
    }
    .main-header {
        text-align: center;
        padding: 20px 0;
    }
    </style>
    """,
    unsafe_allow_html=True,
)


# =============================================================================
# API HELPERS
# =============================================================================


def check_api_status() -> dict | None:
    """Check if API is running and get status."""
    try:
        response = requests.get(f"{API_BASE_URL}/status", timeout=5)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.RequestException:
        pass
    return None


def get_rate_limit_status() -> dict | None:
    """Get current rate limit status."""
    try:
        response = requests.get(f"{API_BASE_URL}/rate-limit", timeout=5)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.RequestException:
        pass
    return None


def get_models() -> list:
    """Get available models."""
    try:
        response = requests.get(f"{API_BASE_URL}/models", timeout=10)
        if response.status_code == 200:
            return response.json()
    except requests.exceptions.RequestException:
        pass
    return {"models": [], "current": "unknown"}


def set_model(model_name: str) -> bool:
    """Set the active model."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/models/set",
            json={"model_name": model_name},
            timeout=10,
        )
        return response.status_code == 200
    except requests.exceptions.RequestException:
        return False


def call_api(endpoint: str, payload: dict) -> dict:
    """Call an API endpoint and handle rate limiting."""
    try:
        response = requests.post(
            f"{API_BASE_URL}/{endpoint}",
            json=payload,
            timeout=120,  # Long timeout for LLM responses
        )

        if response.status_code == 429:
            error_detail = response.json().get("detail", {})
            return {
                "success": False,
                "error": error_detail.get("message", "Rate limit exceeded"),
                "rate_limited": True,
                "reset_in": error_detail.get("reset_in", 60),
            }

        return response.json()

    except requests.exceptions.Timeout:
        return {"success": False, "error": "Request timed out. Try again."}
    except requests.exceptions.RequestException as e:
        return {"success": False, "error": f"API error: {str(e)}"}


# =============================================================================
# UI COMPONENTS
# =============================================================================


def render_sidebar():
    """Render the sidebar with status and settings."""
    with st.sidebar:
        st.header("⚙️ Settings")

        # API Status
        status = check_api_status()
        if status:
            st.success("✅ API Connected")

            # Model selection
            st.subheader("🤖 Model")
            models_data = get_models()
            models = models_data.get("models", [])
            current_model = models_data.get("current", "unknown")

            if models:
                model_names = [m["name"] for m in models]
                # Filter to code-related models
                code_models = [
                    m
                    for m in model_names
                    if "coder" in m.lower() or "code" in m.lower()
                ]
                all_models = code_models + [
                    m for m in model_names if m not in code_models
                ]

                selected_model = st.selectbox(
                    "Select Model",
                    all_models,
                    index=(
                        all_models.index(current_model)
                        if current_model in all_models
                        else 0
                    ),
                )

                if selected_model != current_model:
                    if st.button("Apply Model"):
                        if set_model(selected_model):
                            st.success(f"Model changed to {selected_model}")
                            st.rerun()
                        else:
                            st.error("Failed to change model")

            # Model info
            st.info(f"**Current:** {current_model}")

            # Rate Limit Status
            st.subheader("📊 Rate Limit")
            rate_status = get_rate_limit_status()
            if rate_status:
                if rate_status.get("in_cooldown"):
                    st.error(
                        f"⏳ Cooldown: {rate_status['cooldown_remaining']}s remaining"
                    )
                else:
                    col1, col2 = st.columns(2)
                    with col1:
                        st.metric(
                            "Per Minute",
                            f"{rate_status['requests_last_minute']}/{rate_status['limit_per_minute']}",
                        )
                    with col2:
                        st.metric(
                            "Per Hour",
                            f"{rate_status['requests_last_hour']}/{rate_status['limit_per_hour']}",
                        )

            # Settings info
            st.subheader("🔧 Model Settings")
            st.json(status.get("settings", {}))

        else:
            st.error("❌ API Not Connected")
            st.warning(
                """
                Start the API server:
                ```
                uv run python -m src.api
                ```
                """
            )

        # Help
        st.subheader("ℹ️ Help")
        st.markdown(
            """
            **Available Tools:**
            - 📝 Complete Code
            - 📖 Explain Code
            - 🔄 Refactor Code
            - 🐛 Debug Code
            - 📚 Document Code
            - 🧪 Generate Tests
            - 👀 Review Code
            - 🔀 Convert to Python
            """
        )


def render_code_input(key_prefix: str = "default") -> str:
    """Render code input area and return the code.

    Args:
        key_prefix: Unique prefix for the text_area key
    """
    st.subheader("📝 Input Code")

    # Code input with syntax highlighting
    code = st.text_area(
        "Enter your Python code:",
        height=300,
        placeholder="# Paste your Python code here...\n\ndef example_function():\n    pass",
        key=f"code_input_{key_prefix}",
    )

    return code


def render_result(result: dict):
    """Render the API response result."""
    if result.get("rate_limited"):
        st.error(f"⏳ {result['error']}")
        st.warning(
            f"Please wait {result.get('reset_in', 60)} seconds before trying again."
        )

        # Countdown timer
        if st.button("Wait and Retry"):
            with st.spinner(f"Waiting {result.get('reset_in', 60)} seconds..."):
                time.sleep(result.get("reset_in", 60))
            st.rerun()
        return

    if result.get("success"):
        st.success("✅ Success!")

        # Display rate limit info
        rate_info = result.get("rate_limit", {})
        if rate_info:
            remaining = rate_info.get("remaining_minute", "?")
            st.caption(f"Requests remaining this minute: {remaining}")

        # Display result
        st.subheader("📤 Result")
        st.markdown(result.get("result", "No result"))

    else:
        st.error(f"❌ Error: {result.get('error', 'Unknown error')}")


# =============================================================================
# MAIN TABS
# =============================================================================


def tab_complete():
    """Code completion tab."""
    st.header("📝 Code Completion")
    st.markdown(
        "Complete code at the cursor position. Use `|CURSOR|` to mark where completion should happen."
    )

    code = st.text_area(
        "Code with cursor marker:",
        height=200,
        placeholder="def calculate_sum(numbers):\n    |CURSOR|",
        key="complete_code",
    )

    additional_context = st.text_area(
        "Additional context (optional):",
        height=100,
        placeholder="This function should calculate the sum of a list of numbers...",
        key="complete_context",
    )

    if st.button("🚀 Complete Code", type="primary", key="btn_complete"):
        if code:
            with st.spinner("Generating completion...", show_time=True):
                result = call_api(
                    "complete",
                    {
                        "code": code,
                        "additional_context": (
                            additional_context if additional_context else None
                        ),
                    },
                )
                render_result(result)
        else:
            st.warning("Please enter some code.")


def tab_explain():
    """Code explanation tab."""
    st.header("📖 Explain Code")
    st.markdown("Get a detailed explanation of what your code does.")

    code = render_code_input("explain")

    if st.button("🔍 Explain Code", type="primary", key="btn_explain"):
        if code:
            with st.spinner("Analyzing code...", show_time=True):
                result = call_api("explain", {"code": code})
                render_result(result)
        else:
            st.warning("Please enter some code.")


def tab_refactor():
    """Code refactoring tab."""
    st.header("🔄 Refactor Code")
    st.markdown("Improve code quality, readability, and performance.")

    code = render_code_input("refactor")

    focus = st.selectbox(
        "Focus Area:",
        ["all", "readability", "performance", "patterns"],
        index=0,
        key="refactor_focus",
    )

    if st.button("♻️ Refactor Code", type="primary", key="btn_refactor"):
        if code:
            with st.spinner("Refactoring code...", show_time=True):
                result = call_api("refactor", {"code": code, "focus": focus})
                render_result(result)
        else:
            st.warning("Please enter some code.")


def tab_debug():
    """Code debugging tab."""
    st.header("🐛 Debug Code")
    st.markdown("Find and fix bugs in your code.")

    code = render_code_input("debug")

    col1, col2 = st.columns(2)
    with col1:
        error_message = st.text_area(
            "Error message (optional):",
            height=100,
            placeholder="IndexError: list index out of range",
            key="debug_error",
        )
    with col2:
        expected_behavior = st.text_area(
            "Expected behavior (optional):",
            height=100,
            placeholder="The function should return the sum of all numbers...",
            key="debug_expected",
        )

    if st.button("🔧 Debug Code", type="primary", key="btn_debug"):
        if code:
            with st.spinner("Analyzing bugs...", show_time=True):
                result = call_api(
                    "debug",
                    {
                        "code": code,
                        "error_message": error_message if error_message else None,
                        "expected_behavior": (
                            expected_behavior if expected_behavior else None
                        ),
                    },
                )
                render_result(result)
        else:
            st.warning("Please enter some code.")


def tab_document():
    """Documentation generation tab."""
    st.header("📚 Generate Documentation")
    st.markdown("Generate comprehensive docstrings and type hints.")

    code = render_code_input("document")

    style = st.selectbox(
        "Docstring Style:",
        ["google", "numpy", "sphinx"],
        index=0,
        key="doc_style",
    )

    if st.button("📝 Generate Docs", type="primary", key="btn_document"):
        if code:
            with st.spinner("Generating documentation...", show_time=True):
                result = call_api("document", {"code": code, "style": style})
                render_result(result)
        else:
            st.warning("Please enter some code.")


def tab_tests():
    """Test generation tab."""
    st.header("🧪 Generate Tests")
    st.markdown("Generate comprehensive unit tests for your code.")

    code = render_code_input("tests")

    framework = st.selectbox(
        "Test Framework:",
        ["pytest", "unittest"],
        index=0,
        key="test_framework",
    )

    if st.button("🧬 Generate Tests", type="primary", key="btn_tests"):
        if code:
            with st.spinner("Generating tests...", show_time=True):
                result = call_api("tests", {"code": code, "test_framework": framework})
                render_result(result)
        else:
            st.warning("Please enter some code.")


def tab_review():
    """Code review tab."""
    st.header("👀 Code Review")
    st.markdown("Get professional feedback on your code.")

    code = render_code_input("review")

    focus_areas = st.multiselect(
        "Focus Areas:",
        ["security", "performance", "style", "bugs"],
        default=["bugs", "style"],
        key="review_focus",
    )

    if st.button("🔎 Review Code", type="primary", key="btn_review"):
        if code:
            with st.spinner("Reviewing code...", show_time=True):
                result = call_api(
                    "review",
                    {
                        "code": code,
                        "focus_areas": focus_areas if focus_areas else None,
                    },
                )
                render_result(result)
        else:
            st.warning("Please enter some code.")


def tab_convert():
    """Code conversion tab."""
    st.header("🔀 Convert to Python")
    st.markdown("Convert code from another language to Python.")

    source_language = st.selectbox(
        "Source Language:",
        ["javascript", "typescript", "java", "c++", "c#", "go", "rust", "ruby", "php"],
        index=0,
        key="convert_lang",
    )

    code = st.text_area(
        f"Enter your {source_language} code:",
        height=300,
        placeholder=f"// Paste your {source_language} code here...",
        key="convert_code",
    )

    if st.button("🔄 Convert to Python", type="primary", key="btn_convert"):
        if code:
            with st.spinner("Converting code...", show_time=True):
                result = call_api(
                    "convert",
                    {
                        "code": code,
                        "source_language": source_language,
                    },
                )
                render_result(result)
        else:
            st.warning("Please enter some code.")


# =============================================================================
# MAIN APP
# =============================================================================


def main():
    """Main application."""
    # Header
    st.markdown(
        """
        <div class="main-header">
            <h1>🤖 Ollama Code Assistant</h1>
            <p>Local AI-powered Python code assistance</p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Render sidebar
    render_sidebar()

    # Check API connection
    if not check_api_status():
        st.error("⚠️ Cannot connect to API server")
        st.info(
            """
            Please start the FastAPI server first:
            ```bash
            cd C:\\Users\\silverstone\\Desktop\\ollama-code-assist-mcp
            uv run python -m src.api
            ```
            Then refresh this page.
            """
        )
        return

    # Main tabs
    tabs = st.tabs(
        [
            "📝 Complete",
            "📖 Explain",
            "🔄 Refactor",
            "🐛 Debug",
            "📚 Document",
            "🧪 Tests",
            "👀 Review",
            "🔀 Convert",
        ]
    )

    with tabs[0]:
        tab_complete()
    with tabs[1]:
        tab_explain()
    with tabs[2]:
        tab_refactor()
    with tabs[3]:
        tab_debug()
    with tabs[4]:
        tab_document()
    with tabs[5]:
        tab_tests()
    with tabs[6]:
        tab_review()
    with tabs[7]:
        tab_convert()


if __name__ == "__main__":
    main()
