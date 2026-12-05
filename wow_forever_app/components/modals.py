import reflex as rx


def new_character_modal(
    is_open: bool,
    on_close,
    name: str,
    race: str,
    char_class: str,
    level: str,
    primary_spec: str,
    secondary_spec: str,
    on_change_name,
    on_change_race,
    on_change_class,
    on_change_level,
    on_change_primary,
    on_change_secondary,
    on_save,
) -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Registrar Nuevo Personaje", class_name="wow-title"),
            rx.dialog.description(
                "Crea un perfil adicional para gestionar otro personaje dentro de WoW Forever.",
                font_size="0.84rem",
                color="#9aa4b8",
            ),
            rx.vstack(
                rx.input(
                    value=name,
                    on_change=on_change_name,
                    placeholder="Nombre del personaje",
                    width="100%",
                ),
                rx.grid(
                    rx.input(
                        value=race,
                        on_change=on_change_race,
                        placeholder="Raza (ej. Orco, Elfo de la noche)",
                    ),
                    rx.input(
                        value=char_class,
                        on_change=on_change_class,
                        placeholder="Clase (ej. Chaman, Guerrero)",
                    ),
                    columns="2",
                    spacing="2",
                    width="100%",
                ),
                rx.input(
                    value=level,
                    on_change=on_change_level,
                    placeholder="Nivel actual (1 a 60)",
                    width="100%",
                ),
                rx.grid(
                    rx.input(
                        value=primary_spec,
                        on_change=on_change_primary,
                        placeholder="Especializacion principal",
                    ),
                    rx.input(
                        value=secondary_spec,
                        on_change=on_change_secondary,
                        placeholder="Especializacion secundaria",
                    ),
                    columns="2",
                    spacing="2",
                    width="100%",
                ),
                rx.hstack(
                    rx.button(
                        "Cancelar",
                        variant="soft",
                        color_scheme="gray",
                        on_click=on_close,
                    ),
                    rx.button(
                        "Crear Personaje",
                        class_name="wow-btn-gold",
                        padding="8px 16px",
                        on_click=on_save,
                    ),
                    justify="end",
                    spacing="2",
                    width="100%",
                ),
                spacing="3",
                margin_top="12px",
                width="100%",
            ),
            max_width="460px",
        ),
        open=is_open,
    )


def gear_form_modal(
    is_open: bool,
    modal_title: str,
    on_close,
    slot: str,
    item_name: str,
    quality: str,
    role_set: str,
    audit_status: str,
    upgrade_target: str,
    source_hint: str,
    on_change_slot,
    on_change_item_name,
    on_change_quality,
    on_change_role_set,
    on_change_audit_status,
    on_change_upgrade_target,
    on_change_source_hint,
    on_save,
) -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(modal_title, class_name="wow-title"),
            rx.vstack(
                rx.grid(
                    rx.input(
                        value=slot,
                        on_change=on_change_slot,
                        placeholder="Ranura (ej. Pecho, Arma, Espalda)",
                    ),
                    rx.select(
                        ["common", "uncommon", "rare", "epic"],
                        value=quality,
                        on_change=on_change_quality,
                    ),
                    columns="2",
                    spacing="2",
                    width="100%",
                ),
                rx.input(
                    value=item_name,
                    on_change=on_change_item_name,
                    placeholder="Nombre del objeto en espanol latino",
                    width="100%",
                ),
                rx.grid(
                    rx.select(
                        ["primary", "secondary"],
                        value=role_set,
                        on_change=on_change_role_set,
                    ),
                    rx.select(
                        ["urgent", "replace", "acceptable", "good", "optimal"],
                        value=audit_status,
                        on_change=on_change_audit_status,
                    ),
                    columns="2",
                    spacing="2",
                    width="100%",
                ),
                rx.input(
                    value=upgrade_target,
                    on_change=on_change_upgrade_target,
                    placeholder="Siguiente mejora recomendada",
                    width="100%",
                ),
                rx.input(
                    value=source_hint,
                    on_change=on_change_source_hint,
                    placeholder="Donde conseguirlo o nota de uso",
                    width="100%",
                ),
                rx.hstack(
                    rx.button(
                        "Cancelar",
                        variant="soft",
                        color_scheme="gray",
                        on_click=on_close,
                    ),
                    rx.button(
                        "Guardar Pieza",
                        class_name="wow-btn-gold",
                        padding="8px 16px",
                        on_click=on_save,
                    ),
                    justify="end",
                    spacing="2",
                    width="100%",
                ),
                spacing="3",
                margin_top="12px",
                width="100%",
            ),
            max_width="480px",
        ),
        open=is_open,
    )


def add_macro_modal(
    is_open: bool,
    on_close,
    title: str,
    category: str,
    macro_code: str,
    usage_note: str,
    on_change_title,
    on_change_category,
    on_change_code,
    on_change_note,
    on_save,
) -> rx.Component:
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title("Agregar Macro en Espanol Latino", class_name="wow-title"),
            rx.vstack(
                rx.grid(
                    rx.input(
                        value=title,
                        on_change=on_change_title,
                        placeholder="Nombre de la macro",
                    ),
                    rx.input(
                        value=category,
                        on_change=on_change_category,
                        placeholder="Categoria (ej. Combate, Sanacion)",
                    ),
                    columns="2",
                    spacing="2",
                    width="100%",
                ),
                rx.text_area(
                    value=macro_code,
                    on_change=on_change_code,
                    placeholder="#showtooltip\n/cast ...",
                    rows="5",
                    class_name="wow-mono",
                    width="100%",
                ),
                rx.input(
                    value=usage_note,
                    on_change=on_change_note,
                    placeholder="Explicacion breve de uso",
                    width="100%",
                ),
                rx.hstack(
                    rx.button(
                        "Cancelar",
                        variant="soft",
                        color_scheme="gray",
                        on_click=on_close,
                    ),
                    rx.button(
                        "Guardar Macro",
                        class_name="wow-btn-gold",
                        padding="8px 16px",
                        on_click=on_save,
                    ),
                    justify="end",
                    spacing="2",
                    width="100%",
                ),
                spacing="3",
                margin_top="12px",
                width="100%",
            ),
            max_width="480px",
        ),
        open=is_open,
    )
def bulk_gear_import_modal(
    is_open: bool,
    on_close,
    raw_text: str,
    replace_existing: bool,
    is_processing: bool,
    on_change_text,
    on_toggle_replace,
    on_submit_batch,
) -> rx.Component:
    """Modal para pegar multiples piezas nuevas y clasificarlas con Gemini."""
    return rx.dialog.root(
        rx.dialog.content(
            rx.dialog.title(
                "Importador Rapido de Equipo por Lote",
                class_name="wow-title",
            ),
            rx.dialog.description(
                "Pega una lista con las piezas nuevas que conseguiste (una por linea o separadas por comas). "
                "Gemini detectara cada ranura, rareza y si corresponde a Feral o mochila de Healer.",
                font_size="0.84rem",
                color="#9aa4b8",
            ),
            rx.vstack(
                rx.text_area(
                    value=raw_text,
                    on_change=on_change_text,
                    placeholder=(
                        "Ejemplo:\n"
                        "Martillo pesado (azul)\n"
                        "Capa de piel de jabali\n"
                        "Tunica de cuero del Tigre\n"
                        "Banda de oro macizo\n"
                        "Caperuza de tela del Buho - guardar para healer"
                    ),
                    rows="7",
                    width="100%",
                ),
                rx.hstack(
                    rx.checkbox(
                        checked=replace_existing,
                        on_change=on_toggle_replace,
                        color_scheme="amber",
                        size="2",
                    ),
                    rx.text(
                        "Reemplazar automaticamente las piezas anteriores de esas mismas ranuras",
                        font_size="0.82rem",
                        color="#e2e8f0",
                    ),
                    spacing="2",
                    align="center",
                ),
                rx.hstack(
                    rx.button(
                        "Cancelar",
                        variant="soft",
                        color_scheme="gray",
                        disabled=is_processing,
                        on_click=on_close,
                    ),
                    rx.button(
                        rx.cond(
                            is_processing,
                            "Clasificando y actualizando...",
                            "Procesar y Actualizar Set",
                        ),
                        class_name="wow-btn-gold",
                        padding="8px 16px",
                        disabled=is_processing,
                        on_click=on_submit_batch,
                    ),
                    justify="end",
                    spacing="2",
                    width="100%",
                ),
                spacing="3",
                margin_top="12px",
                width="100%",
            ),
            max_width="540px",
        ),
        open=is_open,
    )