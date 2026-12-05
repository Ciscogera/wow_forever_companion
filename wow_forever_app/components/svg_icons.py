import reflex as rx


def icon_claw(size: int = 18, color: str = "#e2b857") -> rx.Component:
    """Icono vectorial para Combate Feral."""
    return rx.html(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M5 19C7 12 11 7 18 4" />'
        f'<path d="M9 20C11 14 14 10 20 8" />'
        f'<path d="M14 20C15 16 17 13 21 12" />'
        f"</svg>"
    )


def icon_leaf(size: int = 18, color: str = "#6ee7b7") -> rx.Component:
    """Icono vectorial para Restauracion / Sanador."""
    return rx.html(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M11 20A7 7 0 0 1 9.8 6.1C15.5 5 17 4.48 19 2c1 2 2 4.18 2 8 0 5.5-4.78 10-10 10Z" />'
        f'<path d="M2 21c0-3 1.85-5.36 5.08-6C9.5 14.52 12 13 13 12" />'
        f"</svg>"
    )


def icon_shield_alert(size: int = 18, color: str = "#fca5a5") -> rx.Component:
    """Icono vectorial para auditoria de equipo."""
    return rx.html(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'<path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10" />'
        f'<path d="M12 8v4" />'
        f'<path d="M12 16h.01" />'
        f"</svg>"
    )


def icon_terminal(size: int = 18, color: str = "#e2b857") -> rx.Component:
    """Icono vectorial para macros 3.3.5a."""
    return rx.html(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'<polyline points="4 17 10 11 4 5" />'
        f'<line x1="12" y1="19" x2="20" y2="19" />'
        f"</svg>"
    )


def icon_copy(size: int = 15, color: str = "#0b0d11") -> rx.Component:
    """Icono vectorial para copiar al portapapeles."""
    return rx.html(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round">'
        f'<rect x="9" y="9" width="13" height="13" rx="2" ry="2" />'
        f'<path d="M5 15H4a2 2 0 0 1-2-2V4a2 2 0 0 1 2-2h9a2 2 0 0 1 2 2v1" />'
        f"</svg>"
    )


def icon_compass(size: int = 18, color: str = "#e2b857") -> rx.Component:
    """Icono vectorial para ruta de mazmorras y misiones."""
    return rx.html(
        f'<svg width="{size}" height="{size}" viewBox="0 0 24 24" fill="none" '
        f'stroke="{color}" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">'
        f'<circle cx="12" cy="12" r="10" />'
        f'<polygon points="16.24 7.76 14.12 14.12 7.76 16.24 9.88 9.88 16.24 7.76" />'
        f"</svg>"
    )