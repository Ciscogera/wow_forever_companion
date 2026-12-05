import reflex as rx
from ..models import TalentStep
from .svg_icons import icon_claw, icon_leaf


def _talent_row(step: TalentStep, on_toggle_talent) -> rx.Component:
    """Fila interactiva de asignacion de talentos por rango de nivel."""
    return rx.box(
        rx.flex(
            rx.hstack(
                rx.checkbox(
                    checked=step.is_unlocked,
                    on_change=lambda _: on_toggle_talent(step.id),
                    color_scheme="amber",
                    size="3",
                ),
                rx.box(
                    "Nv. " + step.level_range,
                    class_name="wow-mono",
                    font_size="0.76rem",
                    font_weight="600",
                    color="#e2b857",
                    background="rgba(200, 155, 60, 0.14)",
                    border="1px solid rgba(200, 155, 60, 0.35)",
                    padding="3px 8px",
                    border_radius="6px",
                    white_space="nowrap",
                ),
                rx.vstack(
                    rx.hstack(
                        rx.text(
                            step.talent_name,
                            font_weight="700",
                            font_size="0.95rem",
                            color="#f1f3f8",
                        ),
                        rx.badge(
                            step.ranks,
                            color_scheme="amber",
                            variant="soft",
                            size="1",
                        ),
                        rx.badge(
                            step.tree_name,
                            color_scheme=rx.cond(
                                step.tree_name == "Combate Feral",
                                "orange",
                                "jade",
                            ),
                            variant="outline",
                            size="1",
                        ),
                        spacing="2",
                        align="center",
                        wrap="wrap",
                    ),
                    rx.text(
                        step.impact_note,
                        font_size="0.82rem",
                        color="#9aa4b8",
                    ),
                    spacing="1",
                    align="start",
                ),
                spacing="3",
                align="center",
            ),
            width="100%",
        ),
        padding="12px 14px",
        border_radius="10px",
        background=rx.cond(
            step.is_unlocked,
            "rgba(16, 185, 129, 0.08)",
            "rgba(25, 31, 44, 0.85)",
        ),
        border=rx.cond(
            step.is_unlocked,
            "1px solid rgba(16, 185, 129, 0.35)",
            "1px solid rgba(255, 255, 255, 0.07)",
        ),
        width="100%",
    )


def talent_tree_panel(
    talents: list[TalentStep],
    character_level: int,
    is_updating: bool,
    on_toggle_talent,
    on_apply_rabia_preset,
    on_recalculate_talents,
) -> rx.Component:
    """Panel de progresion de talentos y glifos en espanol latino."""
    return rx.grid(
        # Columna principal: Ruta de talentos
        rx.box(
            rx.vstack(
                rx.flex(
                    rx.hstack(
                        icon_claw(20),
                        rx.vstack(
                            rx.heading(
                                "Progresion de Talentos (51 Puntos)",
                                size="4",
                                class_name="wow-title",
                            ),
                            rx.cond(
                                is_updating,
                                rx.hstack(
                                    rx.spinner(size="1", color="amber"),
                                    rx.text(
                                        "Recalculando distribucion de puntos...",
                                        font_size="0.8rem",
                                        color="#e2b857",
                                    ),
                                    spacing="2",
                                    align="center",
                                ),
                                rx.text(
                                    f"Nivel actual: {character_level} — Marca cada bloque a medida que subas de nivel.",
                                    font_size="0.8rem",
                                    color="#9aa4b8",
                                ),
                            ),
                            spacing="1",
                            align="start",
                        ),
                        spacing="2",
                        align="center",
                    ),
                    rx.hstack(
                        rx.button(
                            "Aplicar Ruta 0/51/0 (Rabia)",
                            size="2",
                            class_name="wow-btn-gold",
                            padding="6px 12px",
                            disabled=is_updating,
                            on_click=on_apply_rabia_preset,
                        ),
                        rx.button(
                            "Recalcular con Gemini",
                            size="2",
                            variant="outline",
                            color_scheme="amber",
                            disabled=is_updating,
                            on_click=on_recalculate_talents,
                            cursor="pointer",
                        ),
                        spacing="2",
                        align="center",
                        wrap="wrap",
                    ),
                    justify="between",
                    align="center",
                    wrap="wrap",
                    gap="3",
                    width="100%",
                ),
                rx.vstack(
                    rx.foreach(
                        talents,
                        lambda step: _talent_row(step, on_toggle_talent),
                    ),
                    spacing="2",
                    width="100%",
                ),
                spacing="4",
                width="100%",
            ),
            class_name="wow-bento-card",
            padding="18px",
            width="100%",
        ),
        # Columna lateral: Glifos Feral y Restauracion
        rx.vstack(
            rx.box(
                rx.vstack(
                    rx.hstack(
                        icon_claw(18),
                        rx.heading(
                            "Glifos Principales (Feral)",
                            size="4",
                            class_name="wow-title",
                        ),
                        spacing="2",
                        align="center",
                    ),
                    rx.vstack(
                        rx.box(
                            rx.text("Glifo de Destripar", font_weight="700", color="#3b9eff", font_size="0.88rem"),
                            rx.text("Aumenta 4 segundos la duracion de tu sangrado principal.", font_size="0.8rem", color="#9aa4b8"),
                        ),
                        rx.box(
                            rx.text("Glifo de Triturar", font_weight="700", color="#3b9eff", font_size="0.88rem"),
                            rx.text("Extiende 2 segundos el efecto de Destripar cada vez que usas Triturar.", font_size="0.8rem", color="#9aa4b8"),
                        ),
                        rx.box(
                            rx.text("Glifo de Rabia (Nivel 60)", font_weight="700", color="#3b9eff", font_size="0.88rem"),
                            rx.text("Aumenta 5 segundos la duracion de Rabia en combate.", font_size="0.8rem", color="#9aa4b8"),
                        ),
                        spacing="3",
                        align="start",
                        width="100%",
                    ),
                    spacing="3",
                    align="start",
                    width="100%",
                ),
                class_name="wow-bento-card",
                padding="18px",
                width="100%",
            ),
            rx.box(
                rx.vstack(
                    rx.hstack(
                        icon_leaf(18),
                        rx.heading(
                            "Glifos Secundarios (Restauracion)",
                            size="4",
                            class_name="wow-title",
                        ),
                        spacing="2",
                        align="center",
                    ),
                    rx.vstack(
                        rx.box(
                            rx.text("Glifo de Alivio presto", font_weight="700", color="#6ee7b7", font_size="0.88rem"),
                            rx.text("Alivio presto ya no consume Rejuvenecimiento ni Recrecimiento en el objetivo.", font_size="0.8rem", color="#9aa4b8"),
                        ),
                        rx.box(
                            rx.text("Glifo de Rejuvenecimiento rapido", font_weight="700", color="#6ee7b7", font_size="0.88rem"),
                            rx.text("Tu celeridad reduce el tiempo entre pulsos de Rejuvenecimiento.", font_size="0.8rem", color="#9aa4b8"),
                        ),
                        rx.box(
                            rx.text("Glifo de Espinas (Menor)", font_weight="700", color="#cbd5e1", font_size="0.88rem"),
                            rx.text("Aumenta 50 minutos la duracion de Espinas al lanzarlo sobre ti.", font_size="0.8rem", color="#9aa4b8"),
                        ),
                        spacing="3",
                        align="start",
                        width="100%",
                    ),
                    spacing="3",
                    align="start",
                    width="100%",
                ),
                class_name="wow-bento-card",
                padding="18px",
                width="100%",
            ),
            spacing="4",
            width="100%",
        ),
        columns=rx.breakpoints(initial="1", xl="2"),
        spacing="4",
        width="100%",
    )