"""Reusable UI helpers for the Streamlit app."""


def build_menu_styles(bg_color, selected_bg, text_color="#111111",
                      icon_color=None, selected_text="white"):
    """Return a styles dict for ``streamlit_option_menu``.

    Centralises the repeated style configuration so each menu only needs
    to specify the colours that differ.
    """
    if icon_color is None:
        icon_color = text_color

    return {
        "container": {
            "padding": "5px",
            "background-color": bg_color,
            "border": "1px solid black",
        },
        "icon": {"color": icon_color, "font-size": "18px"},
        "nav-link": {
            "font-size": "14px",
            "color": text_color,
            "text-align": "center",
            "margin": "3px",
            "border-radius": "8px",
        },
        "nav-link-selected": {
            "background-color": selected_bg,
            "color": selected_text,
            "font-weight": "bold",
        },
    }
