import reflex as rx
from ..models import GearItem, SetAnalysisSummary
from .svg_icons import icon_claw, icon_leaf, icon_shield_alert

def armory_sync_bar() -> rx.Component:
    from wow_forever_app.wow_forever_app import AppState
    return rx.hstack(
        rx.input(
            placeholder="Pega la URL de Armeria (o escribe el reino)",
            value=AppState.armory_input,
            on_change=AppState.set_armory_input,
            width="320px",
        ),
        rx.input(
            placeholder="Nombre PJ (opcional si usas URL)",
            value=AppState.armory_char_fallback,
            on_change=AppState.set_armory_char_fallback,
            width="210px",
        ),
        rx.button(
            rx.cond(
                AppState.is_syncing_armory,
                "Sincronizando...",
                "Sincronizar Armeria",
            ),
            on_click=AppState.sync_from_armory,
            disabled=AppState.is_syncing_armory | AppState.is_analyzing_gear,
            color_scheme="amber",
        ),
        spacing="2",
        wrap="wrap",
        align="center",
    )

def _audit_label(status: rx.Var[str]) -> rx.Component:
    """Convierte el codigo interno de auditoria en etiqueta legible en espanol."""
    return rx.match(
        status,
        ("urgent", "Cambio Urgente"),
        ("replace", "Reemplazar Pronto"),
        ("acceptable", "Aceptable"),
        ("good", "Buen Estado"),
        ("optimal", "Optimo"),
        "Revisar",
    )


def _gear_item_card(
    item: GearItem,
    on_toggle_role,
    on_open_edit,
) -> rx.Component:
    """Tarjeta individual de pieza de equipo con borde de rareza WoW."""
    return rx.box(
        rx.flex(
            rx.vstack(
                rx.hstack(
                    rx.text(
                        item.slot,
                        font_size="0.74rem",
                        color="#9aa4b8",
                        text_transform="uppercase",
                        letter_spacing="0.05em",
                        font_weight="600",
                    ),
                    rx.box(
                        _audit_label(item.audit_status),
                        class_name="audit-pill audit-" + item.audit_status,
                    ),
                    spacing="2",
                    align="center",
                    wrap="wrap",
                ),
                rx.text(
                    item.item_name,
                    class_name="item-title",
                    font_size="0.98rem",
                    font_weight="700",
                ),
                rx.cond(
                    item.upgrade_target != "",
                    rx.text(
                        "Objetivo: " + item.upgrade_target,
                        font_size="0.82rem",
                        color="#e2e8f0",
                    ),
                ),
                rx.cond(
                    item.source_hint != "",
                    rx.text(
                        item.source_hint,
                        font_size="0.78rem",
                        color="#9aa4b8",
                    ),
                ),
                spacing="1",
                align="start",
                width="100%",
            ),
            rx.vstack(
                rx.button(
                    rx.cond(
                        item.role_set == "primary",
                        "Mover a Mochila",
                        "Equipar Feral",
                    ),
                    size="1",
                    variant="outline",
                    color_scheme="amber",
                    on_click=lambda: on_toggle_role(item.id),
                    cursor="pointer",
                ),
                rx.button(
                    "Cambiar Pieza",
                    size="1",
                    variant="ghost",
                    color_scheme="gray",
                    on_click=lambda: on_open_edit(item.id),
                    cursor="pointer",
                ),
                spacing="2",
                align="end",
                flex_shrink="0",
            ),
            justify="between",
            align="start",
            gap="3",
            width="100%",
        ),
        class_name="wow-item-card rarity-" + item.quality,
        width="100%",
    )


def armory_panel(
    primary_gear: list[GearItem],
    secondary_gear: list[GearItem],
    urgent_count: int,
    analysis: SetAnalysisSummary,
    is_analyzing: bool,
    on_run_audit,
    on_toggle_role,
    on_open_edit,
    on_open_add_gear,
    on_open_bulk_import,
) -> rx.Component:
    """Vista Bento de Armeria Dual con diagnostico automatico continuo."""
    return rx.vstack(
        # Panel superior de diagnostico automatico en vivo
        rx.box(
            rx.vstack(
                rx.flex(
                    rx.hstack(
                        icon_shield_alert(22),
                        rx.vstack(
                            rx.heading(
                                "Diagnostico Automatico del Set",
                                size="4",
                                class_name="wow-title",
                            ),
                            rx.cond(
                                is_analyzing,
                                rx.hstack(
                                    rx.spinner(size="1", color="amber"),
                                    rx.text(
                                        "Analizando piezas y recalculando mejoras para tu nivel...",
                                        font_size="0.82rem",
                                        color="#e2b857",
                                    ),
                                    spacing="2",
                                    align="center",
                                ),
                                rx.text(
                                    rx.cond(
                                        analysis.updated_at != "",
                                        "Ultima evaluacion automatica: " + analysis.updated_at,
                                        "Se recalcula automaticamente al cambiar piezas o subir de nivel.",
                                    ),
                                    font_size="0.8rem",
                                    color="#9aa4b8",
                                ),
                            ),
                            spacing="1",
                            align="start",
                        ),
                        spacing="3",
                        align="center",
                    ),
                    rx.hstack(
                        rx.box(
                            rx.text(
                                f"Feral: {analysis.feral_score}%",
                                class_name="wow-mono",
                                font_size="0.78rem",
                                font_weight="600",
                                color="#e2b857",
                            ),
                            padding="5px 10px",
                            border_radius="8px",
                            background="rgba(226, 184, 87, 0.12)",
                            border="1px solid rgba(226, 184, 87, 0.35)",
                        ),
                        rx.box(
                            rx.text(
                                f"Healer: {analysis.healer_score}%",
                                class_name="wow-mono",
                                font_size="0.78rem",
                                font_weight="600",
                                color="#6ee7b7",
                            ),
                            padding="5px 10px",
                            border_radius="8px",
                            background="rgba(16, 185, 129, 0.12)",
                            border="1px solid rgba(16, 185, 129, 0.35)",
                        ),
                        rx.box(
                            rx.text(
                                f"Alertas: {urgent_count}",
                                class_name="wow-mono",
                                font_size="0.78rem",
                                font_weight="600",
                                color="#fca5a5",
                            ),
                            padding="5px 10px",
                            border_radius="8px",
                            background="rgba(239, 68, 68, 0.14)",
                            border="1px solid rgba(239, 68, 68, 0.4)",
                        ),
                        armory_sync_bar(),
                        rx.button(
                            "Re-analizar Set",
                            size="2",
                            variant="outline",
                            color_scheme="amber",
                            disabled=is_analyzing,
                            on_click=on_run_audit,
                            cursor="pointer",
                        ),
                        rx.button(
                            "Importar Lote",
                            size="2",
                            variant="outline",
                            color_scheme="amber",
                            disabled=is_analyzing,
                            on_click=on_open_bulk_import,
                            cursor="pointer",
                        ),
                        rx.button(
                            "+ Registrar Objeto",
                            class_name="wow-btn-gold",
                            padding="8px 14px",
                            on_click=on_open_add_gear,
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
                rx.cond(
                    analysis.top_priority_action != "",
                    rx.box(
                        rx.vstack(
                            rx.text(
                                "ACCION PRIORITARIA AHORA: " + analysis.top_priority_action,
                                font_size="0.86rem",
                                font_weight="700",
                                color="#f1f3f8",
                            ),
                            rx.cond(
                                analysis.overall_summary != "",
                                rx.text(
                                    analysis.overall_summary,
                                    font_size="0.82rem",
                                    color="#9aa4b8",
                                ),
                            ),
                            spacing="1",
                            align="start",
                        ),
                        padding="10px 14px",
                        border_radius="10px",
                        background="rgba(11, 13, 17, 0.72)",
                        border="1px solid rgba(200, 155, 60, 0.25)",
                        width="100%",
                    ),
                ),
                spacing="3",
                width="100%",
            ),
            class_name="wow-bento-card",
            padding="16px 20px",
            width="100%",
        ),
        # Cuadricula dual: Set Feral vs Set Healer
        rx.grid(
            rx.box(
                rx.vstack(
                    rx.hstack(
                        icon_claw(20),
                        rx.heading(
                            "Set Principal: Combate Feral (Equipado)",
                            size="4",
                            class_name="wow-title",
                        ),
                        spacing="2",
                        align="center",
                    ),
                    rx.vstack(
                        rx.foreach(
                            primary_gear,
                            lambda item: _gear_item_card(
                                item, on_toggle_role, on_open_edit
                            ),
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
            ),
            rx.box(
                rx.vstack(
                    rx.hstack(
                        icon_leaf(20),
                        rx.heading(
                            "Set Secundario: Restauracion (Mochila)",
                            size="4",
                            class_name="wow-title",
                        ),
                        spacing="2",
                        align="center",
                    ),
                    rx.text(
                        "Piezas con Intelecto, Espiritu o Poder con hechizos separadas automaticamente para curar mazmorras.",
                        font_size="0.82rem",
                        color="#9aa4b8",
                    ),
                    rx.vstack(
                        rx.foreach(
                            secondary_gear,
                            lambda item: _gear_item_card(
                                item, on_toggle_role, on_open_edit
                            ),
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
            ),
            columns=rx.breakpoints(initial="1", lg="2"),
            spacing="4",
            width="100%",
        ),
        spacing="4",
        width="100%",
    )