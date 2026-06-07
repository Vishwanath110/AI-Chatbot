import logging
import streamlit as st

from utils.db import get_usage, increment_usage

logger = logging.getLogger(__name__)


def check_usage_limit(username, limit):
    """Check whether the user has exceeded their usage limit.

    Displays an error and stops execution if the limit is reached.
    Returns True if within limit, False otherwise.
    """
    if get_usage(username) >= limit:
        st.error("🚫 Limit reached")
        st.button("💳 Upgrade Plan", use_container_width=True, disabled=True)
        st.stop()
        return False
    return True


def validate_topic(topic):
    """Validate that the topic is non-empty and long enough.

    Displays an error and stops execution on failure.
    Returns True if valid, False otherwise.
    """
    if not topic or len(topic.strip()) < 2:
        st.error("Please enter a topic")
        st.stop()
        return False
    return True


def generate_content(client, topic, uploaded_file, prompt_template, spinner_text,
                     content_type, limit, process_file_fn, get_context_fn):
    """Shared content-generation workflow used by Instagram, YouTube, and Ideas pages.

    Parameters
    ----------
    client : groq.Groq
        The Groq API client.
    topic : str
        The user-supplied topic.
    uploaded_file : UploadedFile | None
        Optional uploaded PDF.
    prompt_template : str
        A format-string with a ``{topic}`` and ``{context}`` placeholder,
        e.g. ``"{context}\\nInstagram content for {topic}"``.
    spinner_text : str
        Text shown in the spinner while generating.
    content_type : str
        Label used in log messages (e.g. "Instagram content").
    limit : int
        Per-user generation limit.
    process_file_fn : callable
        Function to process an uploaded PDF into a vector store.
    get_context_fn : callable
        Function to retrieve context from the vector store.
    """
    validate_topic(topic)
    check_usage_limit(st.session_state.user, limit)

    try:
        with st.spinner(spinner_text):
            db = process_file_fn(uploaded_file)
            context = get_context_fn(db, topic)

            output = client.chat.completions.create(
                model="llama-3.3-70b-versatile",
                messages=[
                    {"role": "user", "content": prompt_template.format(context=context, topic=topic)}
                ],
            )

            increment_usage(st.session_state.user)
            st.write(output.choices[0].message.content)
            logger.info(f"{content_type} generated for: {topic}")
    except Exception as e:
        logger.error(f"Error generating {content_type}: {e}")
        st.error(f"Error generating {content_type}: {str(e)[:100]}")


def render_content_page(title, input_placeholder, prompt_template, spinner_text,
                        content_type, button_label, client, limit,
                        process_file_fn, get_context_fn):
    """Render a full content-generation page (title, inputs, button, output).

    Eliminates the duplicated page layout across Instagram, YouTube, and Ideas.
    """
    st.title(title)

    topic = st.text_input("Enter topic", placeholder=input_placeholder)
    uploaded_file = st.file_uploader("Upload PDF (optional)", type="pdf")

    if st.button(button_label, use_container_width=True):
        generate_content(
            client=client,
            topic=topic,
            uploaded_file=uploaded_file,
            prompt_template=prompt_template,
            spinner_text=spinner_text,
            content_type=content_type,
            limit=limit,
            process_file_fn=process_file_fn,
            get_context_fn=get_context_fn,
        )
