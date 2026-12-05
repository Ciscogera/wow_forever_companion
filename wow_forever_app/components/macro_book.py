import reflex as rx
from ..models import MacroEntry
from .svg_icons import icon_copy, icon_terminal


def _macro_card(macro: MacroEntry) -> rx.Component:
    """Tarjeta de macro con bloque de codigo esMX y copiado en un clic."""
    return rx.box(
        rx.vstack(
            rx.flex(
                rx.hstack(
                    rx.text(
                        macro.title,
                        font_weight="700",
                        font_size="0.98rem",
                        color="#e2b857",
                    ),
                    rx.badge(
                        macro.category,
                        color_scheme="amber",
                        variant="soft",
                        size="1",
                    ),
                    spacing="2",
                    align="center",
                    wrap="wrap",
                ),
                rx.button(
                    rx.hstack(
                        icon_copy(14),
                        rx.text("Copiar Macro", font_size="0.78rem"),
                        spacing="1",
                        align="center",
                    ),
                    class_name="wow-btn-gold",
                    padding="5px 10px",
                    on_click=[
                        rx.set_clipboard(macro.macro_code),
                        rx.toast.success("Macro copiada al portapapeles"),
                    ],
                ),
                justify="between",
                align="center",
                gap="2",
                width="100%",
            ),
            rx.box(
                macro.macro_code,
                class_name="wow-macro-box",
                width="100%",
            ),
            rx.text(
                macro.usage_note,
                font_size="0.82rem",
                color="#9aa4b8",
            ),
            spacing="3",
            align="start",
            width="100%",
        ),
        class_name="wow-bento-card",
        padding="16px",
        width="100%",
    )


def macro_book_panel(
    macros: list[MacroEntry],
    on_open_add_macro,
) -> rx.Component:
    """Vista del Libro de Macros en espanol latino para cliente 3.3.5a."""
    return rx.vstack(
        rx.box(
            rx.flex(
                rx.hstack(
                    icon_terminal(20),
                    rx.vstack(
                        rx.heading(
                            "Libro de Macros (Cliente 3.3.5a Espanol Latino)",
                            size="4",
                            class_name="wow-title",
                        ),
                        rx.text(
                            "Usa /macro en el juego, selecciona el icono del interrogante rojo y pega el codigo con Ctrl + V (maximo 255 caracteres).",
                            font_size="0.84rem",
                            color="#9aa4b8",
                        ),
                        spacing="1",
                        align="start",
                    ),
                    spacing="3",
                    align="center",
                ),
                rx.button(
                    "+ Nueva Macro",
                    class_name="wow-btn-gold",
                    padding="8px 14px",
                    on_click=on_open_add_macro,
                ),
                justify="between",
                align="center",
                wrap="wrap",
                gap="3",
                width="100%",
            ),
            class_name="wow-bento-card",
            padding="16px 20px",
            width="100%",
        ),
        rx.grid(
            rx.foreach(macros, _macro_card),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )