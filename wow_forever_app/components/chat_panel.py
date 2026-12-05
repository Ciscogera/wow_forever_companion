import reflex as rx
from ..models import ServerRule
from .svg_icons import icon_shield_alert, icon_terminal


def _rule_card(
    rule: ServerRule,
    on_toggle_rule,
    on_delete_rule,
) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.vstack(
                rx.hstack(
                    rx.checkbox(
                        checked=rule.active,
                        on_change=lambda _: on_toggle_rule(rule.id),
                        color_scheme="amber",
                        size="2",
                    ),
                    rx.text(
                        rule.title,
                        font_weight="700",
                        font_size="0.86rem",
                        color=rx.cond(rule.active, "#e2b857", "#687387"),
                    ),
                    rx.badge(
                        rule.category,
                        color_scheme="amber",
                        variant="outline",
                        size="1",
                    ),
                    spacing="2",
                    align="center",
                    wrap="wrap",
                ),
                rx.text(
                    rule.content,
                    font_size="0.8rem",
                    color="#9aa4b8",
                ),
                spacing="1",
                align="start",
                width="100%",
            ),
            rx.button(
                "Quitar",
                size="1",
                variant="ghost",
                color_scheme="red",
                on_click=lambda: on_delete_rule(rule.id),
                cursor="pointer",
            ),
            justify="between",
            align="start",
            gap="2",
            width="100%",
        ),
        padding="10px 12px",
        border_radius="8px",
        background="rgba(15, 19, 27, 0.78)",
        border="1px solid rgba(255, 255, 255, 0.08)",
        width="100%",
    )


def chat_advisor_panel(
    messages: list[dict[str, str]],
    chat_input: str,
    is_thinking: bool,
    on_change_input,
    on_send_message,
    on_quick_prompt,
    on_clear_chat,
    rules: list[ServerRule],
    rule_title: str,
    rule_category: str,
    rule_content: str,
    on_change_rule_title,
    on_change_rule_category,
    on_change_rule_content,
    on_add_rule,
    on_toggle_rule,
    on_delete_rule,
    patch_version: str,
    patch_notes_input: str,
    is_mutating_app: bool,
    on_change_patch_notes,
    on_apply_patch_mutation,
) -> rx.Component:
    """Vista dividida: Asesor Gemini en vivo + Mutador de Parches y Reglas."""
    return rx.grid(
        # Columna izquierda: Chatbot contextual
        rx.box(
            rx.vstack(
                rx.flex(
                    rx.hstack(
                        icon_terminal(20),
                        rx.vstack(
                            rx.heading(
                                "Oraculo de WoW Forever (Gemini Contextual)",
                                size="4",
                                class_name="wow-title",
                            ),
                            rx.text(
                                "Lee automaticamente tu nivel, equipo dual, talentos y reglas activas del servidor.",
                                font_size="0.82rem",
                                color="#9aa4b8",
                            ),
                            spacing="1",
                            align="start",
                        ),
                        spacing="3",
                        align="center",
                    ),
                    rx.button(
                        "Limpiar Historial",
                        size="1",
                        variant="outline",
                        color_scheme="gray",
                        on_click=on_clear_chat,
                        cursor="pointer",
                    ),
                    justify="between",
                    align="center",
                    wrap="wrap",
                    gap="2",
                    width="100%",
                ),
                # Sugerencias rapidas de consulta
                rx.flex(
                    rx.button(
                        "Que me conviene mejorar ahora?",
                        size="1",
                        variant="soft",
                        color_scheme="amber",
                        on_click=lambda: on_quick_prompt(
                            "Analiza mi equipo actual y dime que deberia hacer exactamente en mi proxima sesion de juego."
                        ),
                        cursor="pointer",
                    ),
                    rx.button(
                        "Rotacion optima para mi nivel",
                        size="1",
                        variant="soft",
                        color_scheme="amber",
                        on_click=lambda: on_quick_prompt(
                            "Dame mi rotacion exacta en Forma felina y como reaccionar si me atacan varios enemigos."
                        ),
                        cursor="pointer",
                    ),
                    rx.button(
                        "Guia de Sitio de Excavacion",
                        size="1",
                        variant="soft",
                        color_scheme="amber",
                        on_click=lambda: on_quick_prompt(
                            "Explicame paso a paso como entrar, que misiones llevar y como completar Sitio de Excavacion: Los Humedales."
                        ),
                        cursor="pointer",
                    ),
                    wrap="wrap",
                    gap="2",
                    width="100%",
                ),
                # Area de mensajes
                rx.box(
                    rx.vstack(
                        rx.cond(
                            messages.length() == 0,
                            rx.box(
                                rx.text(
                                    "Escribe cualquier duda sobre misiones, jefes, rotaciones, subasta o cambios del servidor. "
                                    "Tu ficha actual ya esta cargada en el contexto.",
                                    font_size="0.85rem",
                                    color="#9aa4b8",
                                ),
                                padding="16px",
                                border_radius="10px",
                                border="1px dashed rgba(200, 155, 60, 0.35)",
                                width="100%",
                            ),
                        ),
                        rx.foreach(
                            messages,
                            lambda msg: rx.box(
                                rx.vstack(
                                    rx.text(
                                        rx.cond(
                                            msg["role"] == "user",
                                            "Tu consulta",
                                            "Asesor WoW Forever",
                                        ),
                                        class_name="wow-mono",
                                        font_size="0.72rem",
                                        font_weight="600",
                                        color=rx.cond(
                                            msg["role"] == "user",
                                            "#7dd3fc",
                                            "#e2b857",
                                        ),
                                    ),
                                    rx.markdown(
                                        msg["content"],
                                        font_size="0.88rem",
                                    ),
                                    spacing="1",
                                    align="start",
                                    width="100%",
                                ),
                                padding="12px 14px",
                                border_radius="10px",
                                background=rx.cond(
                                    msg["role"] == "user",
                                    "rgba(56, 189, 248, 0.08)",
                                    "rgba(25, 31, 44, 0.92)",
                                ),
                                border=rx.cond(
                                    msg["role"] == "user",
                                    "1px solid rgba(56, 189, 248, 0.25)",
                                    "1px solid rgba(200, 155, 60, 0.25)",
                                ),
                                width="100%",
                            ),
                        ),
                        rx.cond(
                            is_thinking,
                            rx.hstack(
                                rx.spinner(size="2", color="amber"),
                                rx.text(
                                    "Consultando ficha del personaje y reglas de WoW Forever...",
                                    font_size="0.82rem",
                                    color="#e2b857",
                                ),
                                spacing="2",
                                align="center",
                                padding="8px",
                            ),
                        ),
                        spacing="3",
                        width="100%",
                    ),
                    height="460px",
                    overflow_y="auto",
                    padding="12px",
                    border_radius="10px",
                    background="#080a0e",
                    border="1px solid rgba(255, 255, 255, 0.08)",
                    width="100%",
                ),
                # Formulario de envio
                rx.form(
                    rx.hstack(
                        rx.input(
                            value=chat_input,
                            on_change=on_change_input,
                            placeholder="Pregunta sobre misiones, equipo, macros o parches...",
                            width="100%",
                            size="3",
                        ),
                        rx.button(
                            "Consultar",
                            type="submit",
                            class_name="wow-btn-gold",
                            padding="10px 18px",
                            disabled=is_thinking,
                        ),
                        spacing="2",
                        width="100%",
                    ),
                    on_submit=on_send_message,
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            class_name="wow-bento-card",
            padding="18px",
            width="100%",
        ),
        # Columna derecha: Procesador de parches y reglas dinamicas
        rx.box(
            rx.vstack(
                rx.flex(
                    rx.hstack(
                        icon_shield_alert(20, "#e2b857"),
                        rx.vstack(
                            rx.heading(
                                "Reglas y Parches del Servidor",
                                size="4",
                                class_name="wow-title",
                            ),
                            rx.text(
                                "Adapta talentos, equipo y macros cuando WoW Forever publique cambios.",
                                font_size="0.8rem",
                                color="#9aa4b8",
                            ),
                            spacing="1",
                            align="start",
                        ),
                        spacing="3",
                        align="center",
                    ),
                    rx.badge(
                        patch_version,
                        color_scheme="amber",
                        variant="soft",
                        size="1",
                    ),
                    justify="between",
                    align="center",
                    wrap="wrap",
                    gap="2",
                    width="100%",
                ),
                # Bloque de auto-mutacion por notas de parche
                rx.box(
                    rx.vstack(
                        rx.text(
                            "Procesador de Parches y Cambios de Talentos",
                            font_weight="700",
                            font_size="0.86rem",
                            color="#e2b857",
                        ),
                        rx.text(
                            "Pega anuncios del Discord o cambios de talentos del servidor. Gemini actualizara las reglas, "
                            "el tope de nivel, tu arbol de talentos, equipo y macros automaticamente.",
                            font_size="0.78rem",
                            color="#9aa4b8",
                        ),
                        rx.text_area(
                            value=patch_notes_input,
                            on_change=on_change_patch_notes,
                            placeholder=(
                                "Ejemplo: En el parche de hoy cambiamos el talento X por Y, "
                                "Furia del tigre ahora da 40 de energia y subimos el tope de nivel a 65..."
                            ),
                            rows="4",
                            width="100%",
                        ),
                        rx.button(
                            rx.cond(
                                is_mutating_app,
                                "Mutando reglas, talentos y macros...",
                                "Procesar Parche y Adaptar App",
                            ),
                            class_name="wow-btn-gold",
                            padding="8px 14px",
                            width="100%",
                            disabled=is_mutating_app,
                            on_click=on_apply_patch_mutation,
                        ),
                        spacing="2",
                        width="100%",
                    ),
                    padding="12px",
                    border_radius="10px",
                    background="rgba(200, 155, 60, 0.08)",
                    border="1px solid rgba(200, 155, 60, 0.35)",
                    width="100%",
                ),
                # Formulario manual de regla puntual
                rx.vstack(
                    rx.text(
                        "Agregar Regla Manual Puntual",
                        font_weight="600",
                        font_size="0.82rem",
                        color="#e2e8f0",
                    ),
                    rx.input(
                        value=rule_title,
                        on_change=on_change_rule_title,
                        placeholder="Titulo (ej. Cambio de rate en fin de semana)",
                        width="100%",
                        size="2",
                    ),
                    rx.select(
                        ["mecanica", "balance", "mazmorra", "economia"],
                        value=rule_category,
                        on_change=on_change_rule_category,
                        width="100%",
                        size="2",
                    ),
                    rx.text_area(
                        value=rule_content,
                        on_change=on_change_rule_content,
                        placeholder="Describe el ajuste o nota de parche en espanol...",
                        rows="2",
                        width="100%",
                    ),
                    rx.button(
                        "Guardar Regla Manual",
                        size="2",
                        variant="outline",
                        color_scheme="amber",
                        width="100%",
                        on_click=on_add_rule,
                        cursor="pointer",
                    ),
                    spacing="2",
                    width="100%",
                ),
                rx.divider(color_scheme="amber", opacity="0.25"),
                rx.vstack(
                    rx.foreach(
                        rules,
                        lambda r: _rule_card(r, on_toggle_rule, on_delete_rule),
                    ),
                    spacing="2",
                    max_height="260px",
                    overflow_y="auto",
                    width="100%",
                ),
                spacing="3",
                width="100%",
            ),
            class_name="wow-bento-card",
            padding="18px",
            width="100%",
        ),
        columns=rx.breakpoints(initial="1", xl="2"),
        spacing="4",
        width="100%",
    )