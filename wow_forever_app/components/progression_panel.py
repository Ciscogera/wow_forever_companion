import reflex as rx
from ..models import ProgressionTask
from .svg_icons import icon_compass


def _difficulty_label(tier: rx.Var[str]) -> rx.Component:
    return rx.match(
        tier,
        ("facil", "Paso 1: Subasta / Solitario"),
        ("medio", "Paso 2: Cadena Previa"),
        ("grupo", "Paso 3: Mazmorra (5 Jugadores)"),
        "Objetivo",
    )


def _task_card(task: ProgressionTask, on_toggle_task) -> rx.Component:
    return rx.box(
        rx.flex(
            rx.hstack(
                rx.checkbox(
                    checked=task.completed,
                    on_change=lambda _: on_toggle_task(task.id),
                    color_scheme="amber",
                    size="3",
                ),
                rx.vstack(
                    rx.hstack(
                        rx.text(
                            task.title,
                            font_weight="700",
                            font_size="0.94rem",
                            color=rx.cond(task.completed, "#687387", "#f1f3f8"),
                            text_decoration=rx.cond(
                                task.completed, "line-through", "none"
                            ),
                        ),
                        rx.badge(
                            _difficulty_label(task.difficulty_tier),
                            color_scheme=rx.cond(
                                task.difficulty_tier == "facil",
                                "jade",
                                rx.cond(
                                    task.difficulty_tier == "medio",
                                    "amber",
                                    "blue",
                                ),
                            ),
                            variant="soft",
                            size="1",
                        ),
                        spacing="2",
                        align="center",
                        wrap="wrap",
                    ),
                    rx.text(
                        "Ubicacion: " + task.location,
                        font_size="0.8rem",
                        color="#e2b857",
                    ),
                    rx.text(
                        task.reward_summary,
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
        padding="14px",
        border_radius="10px",
        background=rx.cond(
            task.completed,
            "rgba(15, 19, 27, 0.6)",
            "rgba(25, 31, 44, 0.9)",
        ),
        border="1px solid rgba(255, 255, 255, 0.08)",
        width="100%",
    )


def progression_panel(
    tasks: list[ProgressionTask],
    on_toggle_task,
) -> rx.Component:
    """Checklist de mejora progresiva ordenado de menor a mayor dificultad."""
    return rx.box(
        rx.vstack(
            rx.hstack(
                icon_compass(20),
                rx.vstack(
                    rx.heading(
                        "Ruta de Mejora y Mazmorras (De Facil a Dificil)",
                        size="4",
                        class_name="wow-title",
                    ),
                    rx.text(
                        "Marca cada paso a medida que completes tus compras en subasta, cadenas de acceso y jefes de mazmorra.",
                        font_size="0.84rem",
                        color="#9aa4b8",
                    ),
                    spacing="1",
                    align="start",
                ),
                spacing="3",
                align="center",
            ),
            rx.vstack(
                rx.foreach(
                    tasks,
                    lambda task: _task_card(task, on_toggle_task),
                ),
                spacing="3",
                width="100%",
            ),
            spacing="4",
            width="100%",
        ),
        class_name="wow-bento-card",
        padding="18px",
        width="100%",
    )