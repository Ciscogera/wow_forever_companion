import asyncio
import reflex as rx
from wow_forever_app.armory_sync import sync_character_armory_to_db
from sqlmodel import select
from .components import (
    add_macro_modal,
    armory_panel,
    bulk_gear_import_modal,
    chat_advisor_panel,
    gear_form_modal,
    macro_book_panel,
    new_character_modal,
    progression_panel,
    talent_tree_panel,
)
from .components.svg_icons import icon_claw, icon_leaf
from .models import (
    Character,
    GearItem,
    MacroEntry,
    ProgressionTask,
    ServerConfig,
    ServerRule,
    SetAnalysisSummary,
    TalentStep,
)
from .seed_data import seed_initial_data
from .services import (
    analyze_and_apply_patch_notes,
    ask_wow_forever_advisor,
    build_feral_0_51_0_steps,
    parse_and_import_gear_batch,
    run_structured_gear_audit,
    run_structured_macro_mutation,
    run_structured_talent_audit,
)

def _fetch_all_data_sync(selected_char_id: int) -> dict:
    """Lee todas las tablas del personaje desde Neon en un hilo secundario."""
    with rx.session() as session:
        cfg = session.exec(select(ServerConfig)).first()
        if not cfg:
            cfg = ServerConfig()
            session.add(cfg)
            session.commit()
            session.refresh(cfg)

        chars = list(session.exec(select(Character)).all())
        cid = selected_char_id
        if chars and not any(c.id == cid for c in chars):
            cid = chars[0].id or 1

        gear = list(
            session.exec(
                select(GearItem).where(GearItem.character_id == cid)
            ).all()
        )
        talents = list(
            session.exec(
                select(TalentStep).where(TalentStep.character_id == cid)
            ).all()
        )
        macros = list(
            session.exec(
                select(MacroEntry).where(MacroEntry.character_id == cid)
            ).all()
        )
        tasks = list(
            session.exec(
                select(ProgressionTask).where(
                    ProgressionTask.character_id == cid
                )
            ).all()
        )
        rules = list(session.exec(select(ServerRule)).all())

        summary = session.exec(
            select(SetAnalysisSummary).where(
                SetAnalysisSummary.character_id == cid
            )
        ).first()
        if not summary:
            summary = SetAnalysisSummary(character_id=cid)

        session.expunge_all()

    return {
        "server_config": cfg,
        "characters": chars,
        "selected_char_id": cid,
        "all_gear": gear,
        "talents": talents,
        "macros": macros,
        "tasks": tasks,
        "rules": rules,
        "set_analysis": summary,
    }


def _save_gear_audit_sync(cid: int, report, status_or_error: str) -> None:
    """Guarda los resultados de auditoria de equipo en Neon desde un hilo secundario."""
    valid_statuses = {"urgent", "replace", "acceptable", "good", "optimal"}
    valid_roles = {"primary", "secondary"}

    with rx.session() as session:
        eval_map = {e.item_id: e for e in report.slot_evaluations}
        db_items = list(
            session.exec(
                select(GearItem).where(GearItem.character_id == cid)
            ).all()
        )
        for item in db_items:
            if item.id in eval_map:
                ev = eval_map[item.id]
                if ev.recommended_role_set in valid_roles:
                    item.role_set = ev.recommended_role_set
                if ev.audit_status in valid_statuses:
                    item.audit_status = ev.audit_status
                if ev.upgrade_target.strip():
                    item.upgrade_target = ev.upgrade_target.strip()
                if ev.source_hint.strip():
                    item.source_hint = ev.source_hint.strip()
                session.add(item)

        summary = session.exec(
            select(SetAnalysisSummary).where(
                SetAnalysisSummary.character_id == cid
            )
        ).first()
        if not summary:
            summary = SetAnalysisSummary(character_id=cid)
        summary.overall_summary = report.overall_summary.strip()
        summary.top_priority_action = report.top_priority_action.strip()
        summary.feral_score = max(0, min(100, report.feral_score))
        summary.healer_score = max(0, min(100, report.healer_score))
        summary.updated_at = status_or_error
        session.add(summary)

        old_auto_tasks = list(
            session.exec(
                select(ProgressionTask).where(
                    ProgressionTask.character_id == cid,
                    ProgressionTask.is_auto_generated == True,  # noqa: E712
                )
            ).all()
        )
        for old_task in old_auto_tasks:
            session.delete(old_task)

        for step in report.next_steps:
            tier = (
                step.difficulty_tier
                if step.difficulty_tier in ("facil", "medio", "grupo")
                else "medio"
            )
            cat = (
                step.category
                if step.category in ("economy", "quest", "dungeon")
                else "quest"
            )
            session.add(
                ProgressionTask(
                    character_id=cid,
                    category=cat,
                    difficulty_tier=tier,
                    title=step.title.strip(),
                    location=step.location.strip(),
                    reward_summary=step.reward_summary.strip(),
                    completed=False,
                    is_auto_generated=True,
                )
            )
        session.commit()

class AppState(rx.State):
    """Estado reactivo principal de WoW Forever Companion."""

    # Configuracion global mutable del servidor
    server_config: ServerConfig = ServerConfig()

    # Selector multi-personaje y navegacion
    characters: list[Character] = []
    selected_char_id: int = 1
    active_tab: str = "armeria"

    # Colecciones activas del personaje seleccionado
    all_gear: list[GearItem] = []
    talents: list[TalentStep] = []
    macros: list[MacroEntry] = []
    tasks: list[ProgressionTask] = []
    rules: list[ServerRule] = []
    set_analysis: SetAnalysisSummary = SetAnalysisSummary(character_id=1)

    # Indicadores de procesos en segundo plano
    is_analyzing_gear: bool = False
    is_updating_talents: bool = False
    is_importing_batch: bool = False
    is_mutating_app: bool = False

    # Estado del chatbot contextual
    chat_messages: list[dict[str, str]] = []
    chat_input: str = ""
    is_thinking: bool = False

    # Procesador de parches y reglas manuales
    patch_notes_input: str = ""
    new_rule_title: str = ""
    new_rule_category: str = "mecanica"
    new_rule_content: str = ""

    # Modal: Nuevo personaje
    show_char_modal: bool = False
    char_name: str = ""
    char_race: str = "Tauren"
    char_class: str = "Druida"
    char_level: str = "1"
    char_primary_spec: str = ""
    char_secondary_spec: str = ""

    # Modal: Agregar o editar equipo individual
    show_gear_modal: bool = False
    editing_gear_id: int = 0
    gear_modal_title: str = "Registrar Pieza de Equipo"
    gear_slot: str = ""
    gear_item_name: str = ""
    gear_quality: str = "uncommon"
    gear_role_set: str = "primary"
    gear_audit_status: str = "acceptable"
    gear_upgrade_target: str = ""
    gear_source_hint: str = ""

    # Modal: Importacion rapida por lote
    show_bulk_modal: bool = False
    bulk_gear_text: str = ""
    bulk_replace_existing: bool = True

    # Modal: Nueva macro
    show_macro_modal: bool = False
    macro_title: str = ""
    macro_category: str = "Combate"
    macro_code: str = ""
    macro_usage_note: str = ""


    # ==========================================================================
    # SETTERS EXPLICITOS (REQUERIDOS POR REFLEX 0.9+)
    # ==========================================================================

    @rx.event
    def set_active_tab(self, value: str) -> None:
        self.active_tab = value

    @rx.event
    def set_chat_input(self, value: str) -> None:
        self.chat_input = value

    @rx.event
    def set_patch_notes_input(self, value: str) -> None:
        self.patch_notes_input = value

    @rx.event
    def set_new_rule_title(self, value: str) -> None:
        self.new_rule_title = value

    @rx.event
    def set_new_rule_category(self, value: str) -> None:
        self.new_rule_category = value

    @rx.event
    def set_new_rule_content(self, value: str) -> None:
        self.new_rule_content = value

    @rx.event
    def set_char_name(self, value: str) -> None:
        self.char_name = value

    @rx.event
    def set_char_race(self, value: str) -> None:
        self.char_race = value

    @rx.event
    def set_char_class(self, value: str) -> None:
        self.char_class = value

    @rx.event
    def set_char_level(self, value: str) -> None:
        self.char_level = value

    @rx.event
    def set_char_primary_spec(self, value: str) -> None:
        self.char_primary_spec = value

    @rx.event
    def set_char_secondary_spec(self, value: str) -> None:
        self.char_secondary_spec = value

    @rx.event
    def set_gear_slot(self, value: str) -> None:
        self.gear_slot = value

    @rx.event
    def set_gear_item_name(self, value: str) -> None:
        self.gear_item_name = value

    @rx.event
    def set_gear_quality(self, value: str) -> None:
        self.gear_quality = value

    @rx.event
    def set_gear_role_set(self, value: str) -> None:
        self.gear_role_set = value

    @rx.event
    def set_gear_audit_status(self, value: str) -> None:
        self.gear_audit_status = value

    @rx.event
    def set_gear_upgrade_target(self, value: str) -> None:
        self.gear_upgrade_target = value

    @rx.event
    def set_gear_source_hint(self, value: str) -> None:
        self.gear_source_hint = value

    @rx.event
    def set_bulk_gear_text(self, value: str) -> None:
        self.bulk_gear_text = value

    @rx.event
    def set_bulk_replace_existing(self, value: bool) -> None:
        self.bulk_replace_existing = value

    @rx.event
    def set_macro_title(self, value: str) -> None:
        self.macro_title = value

    @rx.event
    def set_macro_category(self, value: str) -> None:
        self.macro_category = value

    @rx.event
    def set_macro_code(self, value: str) -> None:
        self.macro_code = value

    @rx.event
    def set_macro_usage_note(self, value: str) -> None:
        self.macro_usage_note = value

    # ==========================================================================
    # PROPIEDADES COMPUTADAS
    # ==========================================================================

    @rx.var
    def current_character(self) -> Character:
        for char in self.characters:
            if char.id == self.selected_char_id:
                return char
        if self.characters:
            return self.characters[0]
        return Character(
            id=1,
            name="Tauren Feral",
            race="Tauren",
            char_class="Druida",
            level=26,
            primary_spec="Combate Feral",
            secondary_spec="Restauración",
        )

    @rx.var
    def character_names(self) -> list[str]:
        return [f"{c.id} - {c.name} (Nv.{c.level})" for c in self.characters]

    @rx.var
    def selected_character_label(self) -> str:
        c = self.current_character
        return f"{c.id} - {c.name} (Nv.{c.level})"

    @rx.var
    def primary_gear(self) -> list[GearItem]:
        return [g for g in self.all_gear if g.role_set == "primary"]

    @rx.var
    def secondary_gear(self) -> list[GearItem]:
        return [g for g in self.all_gear if g.role_set == "secondary"]

    @rx.var
    def urgent_gear_count(self) -> int:
        return len(
            [g for g in self.all_gear if g.audit_status in ("urgent", "replace")]
        )

    # ==========================================================================
    # CARGA INICIAL Y GESTION DE PERSONAJES
    # ==========================================================================

    def _apply_fetched_data(self, data: dict) -> None:
        self.server_config = data["server_config"]
        self.characters = data["characters"]
        self.selected_char_id = data["selected_char_id"]
        self.all_gear = data["all_gear"]
        self.talents = data["talents"]
        self.macros = data["macros"]
        self.tasks = data["tasks"]
        self.rules = data["rules"]
        self.set_analysis = data["set_analysis"]

    @rx.event(background=True)
    async def on_load(self):
        await asyncio.to_thread(seed_initial_data)
        async with self:
            cid = self.selected_char_id
        data = await asyncio.to_thread(_fetch_all_data_sync, cid)
        should_audit = False
        async with self:
            self._apply_fetched_data(data)
            if not self.set_analysis.updated_at and self.all_gear:
                should_audit = True
        if should_audit:
            yield AppState.run_automatic_gear_audit

    def load_all_data(self) -> None:
        data = _fetch_all_data_sync(self.selected_char_id)
        self._apply_fetched_data(data)
        
    @rx.event
    def select_character(self, label: str) -> None:
        try:
            cid = int(label.split(" - ")[0].strip())
            self.selected_char_id = cid
            self.chat_messages = []
            self.load_all_data()
        except ValueError:
            pass

    @rx.event
    def adjust_level(self, delta: int):
        max_lvl = self.server_config.max_level
        with rx.session() as session:
            char = session.get(Character, self.selected_char_id)
            if char:
                new_lvl = max(1, min(max_lvl, char.level + delta))
                char.level = new_lvl
                session.add(char)
                session.commit()
        self.load_all_data()
        return AppState.run_automatic_gear_audit

    @rx.event
    def open_char_modal(self) -> None:
        self.char_name = ""
        self.char_level = "1"
        self.char_primary_spec = ""
        self.char_secondary_spec = ""
        self.show_char_modal = True

    @rx.event
    def close_char_modal(self) -> None:
        self.show_char_modal = False

    @rx.event
    def save_new_character(self) -> None:
        if not self.char_name.strip():
            return
        max_lvl = self.server_config.max_level
        try:
            lvl = max(1, min(max_lvl, int(self.char_level)))
        except ValueError:
            lvl = 1

        with rx.session() as session:
            new_char = Character(
                name=self.char_name.strip(),
                race=self.char_race.strip() or "Horda",
                char_class=self.char_class.strip() or "Aventurero",
                level=lvl,
                primary_spec=self.char_primary_spec.strip() or "Principal",
                secondary_spec=self.char_secondary_spec.strip() or "Secundaria",
            )
            session.add(new_char)
            session.commit()
            session.refresh(new_char)
            self.selected_char_id = new_char.id or 1

        self.show_char_modal = False
        self.chat_messages = []
        self.load_all_data()

    # ==========================================================================
    # MOTOR DE AUDITORIA AUTOMATICA DE EQUIPO
    # ==========================================================================

    @rx.event
    def trigger_manual_audit(self):
        if self.is_analyzing_gear:
            return
        return AppState.run_automatic_gear_audit

    @rx.event(background=True)
    async def run_automatic_gear_audit(self):
        async with self:
            if self.is_analyzing_gear or not self.all_gear:
                return
            self.is_analyzing_gear = True
            cid = self.selected_char_id
            char_snapshot = self.current_character
            gear_snapshot = list(self.all_gear)
            talents_snapshot = list(self.talents)
            rules_snapshot = list(self.rules)
            cfg_snapshot = self.server_config

        error_message = ""
        fresh_data = None
        try:
            report, status_or_error = await asyncio.to_thread(
                run_structured_gear_audit,
                char_snapshot,
                gear_snapshot,
                talents_snapshot,
                rules_snapshot,
                cfg_snapshot,
            )

            if report is None:
                error_message = (
                    status_or_error or "No se pudo completar el analisis del set."
                )
            else:
                await asyncio.to_thread(
                    _save_gear_audit_sync,
                    cid,
                    report,
                    status_or_error,
                )
                fresh_data = await asyncio.to_thread(_fetch_all_data_sync, cid)

        except Exception as exc:
            error_message = f"Error inesperado en auditoria: {exc}"
        finally:
            async with self:
                self.is_analyzing_gear = False
                if not error_message and fresh_data is not None:
                    self._apply_fetched_data(fresh_data)

        if error_message:
            print(f"[AUDITORIA WOW FOREVER ERROR] {error_message}", flush=True)
            yield rx.toast.error(error_message)
        else:
            yield rx.toast.success("Auditoria del set actualizada.")
            
    # ==========================================================================
    # GESTION DE EQUIPO INDIVIDUAL Y POR LOTE
    # ==========================================================================


    @rx.event
    def toggle_gear_role(self, gear_id: int):
        with rx.session() as session:
            item = session.get(GearItem, gear_id)
            if item:
                item.role_set = (
                    "secondary" if item.role_set == "primary" else "primary"
                )
                session.add(item)
                session.commit()
        self.load_all_data()
        return AppState.run_automatic_gear_audit

    @rx.event
    def open_add_gear_modal(self) -> None:
        self.editing_gear_id = 0
        self.gear_modal_title = "Registrar Nueva Pieza (Auto-Analisis)"
        self.gear_slot = ""
        self.gear_item_name = ""
        self.gear_quality = "uncommon"
        self.gear_role_set = "primary"
        self.gear_audit_status = "acceptable"
        self.gear_upgrade_target = ""
        self.gear_source_hint = "Pendiente de evaluacion automatica..."
        self.show_gear_modal = True

    @rx.event
    def open_edit_gear_modal(self, gear_id: int) -> None:
        with rx.session() as session:
            item = session.get(GearItem, gear_id)
            if not item:
                return
            self.editing_gear_id = item.id or 0
            self.gear_modal_title = f"Cambiar Pieza: {item.slot}"
            self.gear_slot = item.slot
            self.gear_item_name = item.item_name
            self.gear_quality = item.quality
            self.gear_role_set = item.role_set
            self.gear_audit_status = item.audit_status
            self.gear_upgrade_target = ""
            self.gear_source_hint = "Se calculara nueva meta automaticamente"
            self.show_gear_modal = True

    @rx.event
    def close_gear_modal(self) -> None:
        self.show_gear_modal = False

    @rx.event
    def save_gear_item(self):
        if not self.gear_item_name.strip():
            return
        with rx.session() as session:
            if self.editing_gear_id:
                item = session.get(GearItem, self.editing_gear_id)
                if item:
                    item.slot = self.gear_slot.strip() or item.slot
                    item.item_name = self.gear_item_name.strip()
                    item.quality = self.gear_quality
                    item.role_set = self.gear_role_set
                    item.audit_status = self.gear_audit_status
                    item.upgrade_target = self.gear_upgrade_target.strip()
                    item.source_hint = self.gear_source_hint.strip()
                    session.add(item)
            else:
                new_item = GearItem(
                    character_id=self.selected_char_id,
                    slot=self.gear_slot.strip() or "Equipo",
                    item_name=self.gear_item_name.strip(),
                    quality=self.gear_quality,
                    role_set=self.gear_role_set,
                    audit_status=self.gear_audit_status,
                    upgrade_target=self.gear_upgrade_target.strip(),
                    source_hint=self.gear_source_hint.strip(),
                )
                session.add(new_item)
            session.commit()
        self.show_gear_modal = False
        self.load_all_data()
        return AppState.run_automatic_gear_audit

    @rx.event
    def open_bulk_modal(self) -> None:
        self.bulk_gear_text = ""
        self.bulk_replace_existing = True
        self.show_bulk_modal = True

    @rx.event
    def close_bulk_modal(self) -> None:
        if not self.is_importing_batch:
            self.show_bulk_modal = False

    @rx.event
    def start_bulk_import(self):
        if not self.bulk_gear_text.strip() or self.is_importing_batch:
            return
        return AppState.process_bulk_gear_import

    @rx.event(background=True)
    async def process_bulk_gear_import(self):
        async with self:
            raw_text = self.bulk_gear_text.strip()
            if not raw_text or self.is_importing_batch:
                return
            self.is_importing_batch = True
            replace_flag = self.bulk_replace_existing
            cid = self.selected_char_id
            char_snapshot = self.current_character
            gear_snapshot = list(self.all_gear)
            rules_snapshot = list(self.rules)
            cfg_snapshot = self.server_config

        error_msg = ""
        report = None
        imported_count = 0
        try:
            report, error_msg = await asyncio.wait_for(
                asyncio.to_thread(
                    parse_and_import_gear_batch,
                    raw_text,
                    replace_flag,
                    char_snapshot,
                    gear_snapshot,
                    rules_snapshot,
                    cfg_snapshot,
                ),
                timeout=90.0,
            )

            valid_qualities = {"common", "uncommon", "rare", "epic"}
            valid_roles = {"primary", "secondary"}
            valid_statuses = {
                "urgent",
                "replace",
                "acceptable",
                "good",
                "optimal",
            }

            if report is not None and report.imported_items:
                with rx.session() as session:
                    for parsed in report.imported_items:
                        q = (
                            parsed.quality
                            if parsed.quality in valid_qualities
                            else "uncommon"
                        )
                        role = (
                            parsed.role_set
                            if parsed.role_set in valid_roles
                            else "primary"
                        )
                        status = (
                            parsed.audit_status
                            if parsed.audit_status in valid_statuses
                            else "acceptable"
                        )

                        updated = False
                        if replace_flag and parsed.matched_existing_item_id > 0:
                            existing_item = session.get(
                                GearItem, parsed.matched_existing_item_id
                            )
                            if (
                                existing_item
                                and existing_item.character_id == cid
                            ):
                                existing_item.slot = (
                                    parsed.slot.strip() or existing_item.slot
                                )
                                existing_item.item_name = parsed.item_name.strip()
                                existing_item.quality = q
                                existing_item.role_set = role
                                existing_item.audit_status = status
                                existing_item.upgrade_target = (
                                    parsed.upgrade_target.strip()
                                )
                                existing_item.source_hint = (
                                    parsed.source_hint.strip()
                                )
                                session.add(existing_item)
                                updated = True

                        if not updated:
                            session.add(
                                GearItem(
                                    character_id=cid,
                                    slot=parsed.slot.strip() or "Equipo",
                                    item_name=parsed.item_name.strip(),
                                    quality=q,
                                    role_set=role,
                                    audit_status=status,
                                    upgrade_target=parsed.upgrade_target.strip(),
                                    source_hint=parsed.source_hint.strip(),
                                )
                            )
                        imported_count += 1
                    session.commit()
        except asyncio.TimeoutError:
            error_msg = "Tiempo de espera agotado (90s) al procesar el lote de objetos."
        except Exception as exc:
            error_msg = f"Error al importar lote: {exc}"
        finally:
            async with self:
                self.is_importing_batch = False
                if report is not None and imported_count > 0 and not error_msg:
                    self.bulk_gear_text = ""
                    self.show_bulk_modal = False
                    self.load_all_data()

        if report is not None and imported_count > 0 and not error_msg:
            yield rx.toast.success(
                f"Se procesaron {imported_count} piezas. Recalculando auditoria..."
            )
            yield AppState.run_automatic_gear_audit
        else:
            yield rx.toast.error(
                error_msg or "No se detectaron objetos validos en el texto."
            )

    # ==========================================================================
    # TALENTOS, MACROS Y TAREAS
    # ==========================================================================

    @rx.event
    def toggle_talent(self, talent_id: int) -> None:
        with rx.session() as session:
            step = session.get(TalentStep, talent_id)
            if step:
                step.is_unlocked = not step.is_unlocked
                session.add(step)
                session.commit()
        self.load_all_data()

    @rx.event
    def apply_feral_rabia_preset(self):
        """Reemplaza la ruta actual por la build 0/51/0 (hasta Rabia) en espanol latino."""
        cid = self.selected_char_id
        lvl = self.current_character.level
        new_steps = build_feral_0_51_0_steps(cid, lvl)

        with rx.session() as session:
            old_steps = list(
                session.exec(
                    select(TalentStep).where(TalentStep.character_id == cid)
                ).all()
            )
            for old in old_steps:
                session.delete(old)

            for step_data in new_steps:
                session.add(TalentStep(**step_data))
            session.commit()

        self.load_all_data()
        return rx.toast.success(
            "Ruta 0/51/0 (hasta Rabia) aplicada y ajustada a tu nivel actual."
        )

    @rx.event
    def trigger_talent_recalculation(self):
        if self.is_updating_talents:
            return
        return AppState.run_automatic_talent_audit

    @rx.event(background=True)
    async def run_automatic_talent_audit(self):
        async with self:
            if self.is_updating_talents:
                return
            self.is_updating_talents = True
            cid = self.selected_char_id
            char_snapshot = self.current_character
            gear_snapshot = list(self.all_gear)
            rules_snapshot = list(self.rules)
            cfg_snapshot = self.server_config

        error_message = ""
        try:
            report, status_or_error = await asyncio.wait_for(
                asyncio.to_thread(
                    run_structured_talent_audit,
                    char_snapshot,
                    gear_snapshot,
                    rules_snapshot,
                    cfg_snapshot,
                ),
                timeout=90.0,
            )

            if report is None or not report.steps:
                error_message = (
                    status_or_error or "No se pudo recalcular el arbol de talentos."
                )
            else:
                with rx.session() as session:
                    old_steps = list(
                        session.exec(
                            select(TalentStep).where(
                                TalentStep.character_id == cid
                            )
                        ).all()
                    )
                    for old in old_steps:
                        session.delete(old)

                    for s in report.steps:
                        session.add(
                            TalentStep(
                                character_id=cid,
                                level_range=s.level_range.strip(),
                                tree_name=s.tree_name.strip(),
                                talent_name=s.talent_name.strip(),
                                ranks=s.ranks.strip(),
                                impact_note=s.impact_note.strip(),
                                is_unlocked=s.is_unlocked,
                            )
                        )
                    session.commit()
        except asyncio.TimeoutError:
            error_message = (
                "Tiempo de espera agotado (90s) al recalcular talentos con Gemini."
            )
        except Exception as exc:
            error_message = f"Error al actualizar talentos: {exc}"
        finally:
            async with self:
                self.is_updating_talents = False
                if not error_message:
                    self.load_all_data()

        if error_message:
            yield rx.toast.error(error_message)
        else:
            yield rx.toast.success("Arbol de talentos recalculado con Gemini.")

    @rx.event
    def open_macro_modal(self) -> None:
        self.macro_title = ""
        self.macro_category = "Combate"
        self.macro_code = "#showtooltip\n"
        self.macro_usage_note = ""
        self.show_macro_modal = True

    @rx.event
    def close_macro_modal(self) -> None:
        self.show_macro_modal = False

    @rx.event
    def save_new_macro(self) -> None:
        if not self.macro_title.strip() or not self.macro_code.strip():
            return
        with rx.session() as session:
            session.add(
                MacroEntry(
                    character_id=self.selected_char_id,
                    title=self.macro_title.strip(),
                    category=self.macro_category.strip() or "General",
                    macro_code=self.macro_code.strip()[:255],
                    usage_note=self.macro_usage_note.strip(),
                )
            )
            session.commit()
        self.show_macro_modal = False
        self.load_all_data()

    @rx.event(background=True)
    async def run_automatic_macro_mutation(self):
        async with self:
            cid = self.selected_char_id
            char_snapshot = self.current_character
            gear_snapshot = list(self.all_gear)
            talents_snapshot = list(self.talents)
            rules_snapshot = list(self.rules)
            cfg_snapshot = self.server_config

        error_msg = ""
        try:
            report, error_msg = await asyncio.wait_for(
                asyncio.to_thread(
                    run_structured_macro_mutation,
                    char_snapshot,
                    gear_snapshot,
                    talents_snapshot,
                    rules_snapshot,
                    cfg_snapshot,
                ),
                timeout=90.0,
            )
            if report is not None and report.macros:
                with rx.session() as session:
                    old_macros = list(
                        session.exec(
                            select(MacroEntry).where(
                                MacroEntry.character_id == cid
                            )
                        ).all()
                    )
                    for old in old_macros:
                        session.delete(old)

                    for m in report.macros:
                        session.add(
                            MacroEntry(
                                character_id=cid,
                                title=m.title.strip(),
                                category=m.category.strip() or "Combate",
                                macro_code=m.macro_code.strip()[:255],
                                usage_note=m.usage_note.strip(),
                            )
                        )
                    session.commit()
        except asyncio.TimeoutError:
            error_msg = "Tiempo de espera agotado (90s) al actualizar macros con Gemini."
        except Exception as exc:
            error_msg = f"Error al mutar macros: {exc}"

        async with self:
            if not error_msg:
                self.load_all_data()

        if error_msg:
            yield rx.toast.error(error_msg)
        else:
            yield rx.toast.success(
                "Macros adaptadas a las nuevas reglas del parche."
            )

    @rx.event
    def toggle_task(self, task_id: int) -> None:
        with rx.session() as session:
            task = session.get(ProgressionTask, task_id)
            if task:
                task.completed = not task.completed
                session.add(task)
                session.commit()
        self.load_all_data()

    # ==========================================================================
    # MUTACION POR NOTAS DE PARCHE Y REGLAS DEL SERVIDOR
    # ==========================================================================

    @rx.event
    def trigger_patch_mutation(self):
        if not self.patch_notes_input.strip() or self.is_mutating_app:
            return
        return AppState.process_patch_mutation

    @rx.event(background=True)
    async def process_patch_mutation(self):
        async with self:
            raw_notes = self.patch_notes_input.strip()
            if not raw_notes or self.is_mutating_app:
                return
            self.is_mutating_app = True
            cfg_snapshot = self.server_config
            rules_snapshot = list(self.rules)

        error_msg = ""
        mutation_report = None
        try:
            mutation_report, error_msg = await asyncio.wait_for(
                asyncio.to_thread(
                    analyze_and_apply_patch_notes,
                    raw_notes,
                    cfg_snapshot,
                    rules_snapshot,
                ),
                timeout=90.0,
            )

            if mutation_report is not None:
                with rx.session() as session:
                    cfg = session.exec(select(ServerConfig)).first()
                    if not cfg:
                        cfg = ServerConfig()
                    cfg.patch_version = (
                        mutation_report.new_patch_version.strip()
                        or cfg.patch_version
                    )
                    cfg.max_level = max(
                        10, min(100, mutation_report.updated_max_level)
                    )
                    cfg.points_per_level = max(
                        1, min(5, mutation_report.updated_points_per_level)
                    )
                    session.add(cfg)

                    for obs_id in mutation_report.obsolete_rule_ids:
                        old_rule = session.get(ServerRule, obs_id)
                        if old_rule:
                            old_rule.active = False
                            session.add(old_rule)

                    valid_cats = {"mecanica", "balance", "mazmorra", "economia"}
                    for nr in mutation_report.new_rules:
                        cat = (
                            nr.category
                            if nr.category in valid_cats
                            else "mecanica"
                        )
                        session.add(
                            ServerRule(
                                title=nr.title.strip(),
                                category=cat,
                                content=nr.content.strip(),
                                active=True,
                            )
                        )
                    session.commit()
        except asyncio.TimeoutError:
            error_msg = "Tiempo de espera agotado (90s) al procesar las notas del parche."
        except Exception as exc:
            error_msg = f"Error al mutar configuracion: {exc}"
        finally:
            async with self:
                self.is_mutating_app = False
                if mutation_report is not None and not error_msg:
                    self.patch_notes_input = ""
                    self.load_all_data()

        if error_msg or mutation_report is None:
            yield rx.toast.error(error_msg or "No se pudo aplicar el parche.")
            return

        yield rx.toast.success(
            f"Parche aplicado: {mutation_report.mutation_summary}"
        )

        if mutation_report.should_recalculate_talents:
            yield AppState.run_automatic_talent_audit
        if mutation_report.should_recalculate_gear:
            yield AppState.run_automatic_gear_audit
        if mutation_report.should_recalculate_macros:
            yield AppState.run_automatic_macro_mutation

    @rx.event
    def add_server_rule(self) -> None:
        if not self.new_rule_title.strip() or not self.new_rule_content.strip():
            return
        with rx.session() as session:
            session.add(
                ServerRule(
                    title=self.new_rule_title.strip(),
                    category=self.new_rule_category,
                    content=self.new_rule_content.strip(),
                    active=True,
                )
            )
            session.commit()
        self.new_rule_title = ""
        self.new_rule_content = ""
        self.load_all_data()

    @rx.event
    def toggle_server_rule(self, rule_id: int) -> None:
        with rx.session() as session:
            rule = session.get(ServerRule, rule_id)
            if rule:
                rule.active = not rule.active
                session.add(rule)
                session.commit()
        self.load_all_data()

    @rx.event
    def delete_server_rule(self, rule_id: int) -> None:
        with rx.session() as session:
            rule = session.get(ServerRule, rule_id)
            if rule:
                session.delete(rule)
                session.commit()
        self.load_all_data()

    # ==========================================================================
    # CHATBOT CONTEXTUAL GEMINI
    # ==========================================================================

    @rx.event
    def clear_chat(self) -> None:
        self.chat_messages = []

    @rx.event
    def submit_quick_prompt(self, prompt_text: str):
        self.chat_input = prompt_text
        return AppState.process_chat_query

    @rx.event
    def handle_chat_submit(self, form_data: dict):
        if not self.chat_input.strip() or self.is_thinking:
            return
        return AppState.process_chat_query

    @rx.event(background=True)
    async def process_chat_query(self):
        async with self:
            question = self.chat_input.strip()
            if not question:
                return
            self.chat_input = ""
            history_snapshot = list(self.chat_messages)
            self.chat_messages = [
                *self.chat_messages,
                {"role": "user", "content": question},
            ]
            self.is_thinking = True

            char_snapshot = self.current_character
            gear_snapshot = list(self.all_gear)
            talents_snapshot = list(self.talents)
            macros_snapshot = list(self.macros)
            tasks_snapshot = list(self.tasks)
            rules_snapshot = list(self.rules)
            cfg_snapshot = self.server_config

        reply = await asyncio.to_thread(
            ask_wow_forever_advisor,
            question,
            history_snapshot,
            char_snapshot,
            gear_snapshot,
            talents_snapshot,
            macros_snapshot,
            tasks_snapshot,
            rules_snapshot,
            cfg_snapshot,
        )

        async with self:
            self.chat_messages = [
                *self.chat_messages,
                {"role": "assistant", "content": reply},
            ]
            self.is_thinking = False

    armory_input: str = ""
    armory_char_fallback: str = ""
    is_syncing_armory: bool = False

    def set_armory_input(self, value: str) -> None:
        self.armory_input = value

    def set_armory_char_fallback(self, value: str) -> None:
        self.armory_char_fallback = value

    @rx.event(background=True)
    async def sync_from_armory(self):
        async with self:
            if self.is_syncing_armory or self.is_analyzing_gear:
                return
            target = self.armory_input.strip()
            fallback_name = (
                self.armory_char_fallback.strip()
                or (self.current_character.name if self.current_character else "")
            )
            cid = self.selected_char_id

            if not target:
                yield rx.toast.error(
                    "Pega la URL de la Armeria o escribe el nombre del reino."
                )
                return

            self.is_syncing_armory = True

        error_msg = ""
        stats = {}
        fresh_data = None
        try:
            stats = await asyncio.to_thread(
                sync_character_armory_to_db,
                cid,
                target,
                fallback_name,
            )
            fresh_data = await asyncio.to_thread(_fetch_all_data_sync, cid)
        except Exception as exc:
            error_msg = str(exc)
        finally:
            async with self:
                self.is_syncing_armory = False
                if not error_msg and fresh_data is not None:
                    self._apply_fetched_data(fresh_data)

        if error_msg:
            yield rx.toast.error(f"Error en Armeria: {error_msg}")
            return

        yield rx.toast.success(
            f"Sincronizados {stats.get('items_count', 0)} objetos, "
            f"{stats.get('sets_count', 0)} sets y "
            f"{stats.get('talents_count', 0)} talentos. Analizando con Gemini..."
        )
        yield AppState.run_automatic_gear_audit


# ==============================================================================
# INTERFAZ PRINCIPAL Y ORQUESTACION DE VISTAS
# ==============================================================================

def _header_bar() -> rx.Component:
    """Cabecera tematica con selector multi-personaje y control de nivel dinamico."""
    char = AppState.current_character
    max_lvl = AppState.server_config.max_level
    return rx.box(
        rx.flex(
            rx.hstack(
                icon_claw(26),
                rx.vstack(
                    rx.heading(
                        "WoW Forever Companion",
                        size="6",
                        class_name="wow-title",
                    ),
                    rx.hstack(
                        rx.text(
                            f"{char.race} {char.char_class}",
                            font_weight="600",
                            color="#f1f3f8",
                            font_size="0.86rem",
                        ),
                        rx.text("|", color="#687387"),
                        rx.hstack(
                            icon_claw(14),
                            rx.text(
                                char.primary_spec,
                                font_size="0.84rem",
                                color="#e2b857",
                            ),
                            spacing="1",
                            align="center",
                        ),
                        rx.text("|", color="#687387"),
                        rx.hstack(
                            icon_leaf(14),
                            rx.text(
                                char.secondary_spec,
                                font_size="0.84rem",
                                color="#6ee7b7",
                            ),
                            spacing="1",
                            align="center",
                        ),
                        spacing="2",
                        align="center",
                        wrap="wrap",
                    ),
                    spacing="1",
                    align="start",
                ),
                spacing="3",
                align="center",
            ),
            rx.hstack(
                rx.hstack(
                    rx.button(
                        "-",
                        size="1",
                        variant="outline",
                        color_scheme="amber",
                        on_click=lambda: AppState.adjust_level(-1),
                        cursor="pointer",
                    ),
                    rx.text(
                        f"Nivel {char.level} / {max_lvl}",
                        class_name="wow-mono",
                        font_size="0.82rem",
                        font_weight="600",
                        color="#e2b857",
                        padding_x="6px",
                    ),
                    rx.button(
                        "+",
                        size="1",
                        variant="outline",
                        color_scheme="amber",
                        on_click=lambda: AppState.adjust_level(1),
                        cursor="pointer",
                    ),
                    align="center",
                    padding="4px 8px",
                    border_radius="8px",
                    background="rgba(15, 19, 27, 0.85)",
                    border="1px solid rgba(200, 155, 60, 0.35)",
                ),
                rx.select(
                    AppState.character_names,
                    value=AppState.selected_character_label,
                    on_change=AppState.select_character,
                    size="2",
                ),
                rx.button(
                    "+ Personaje",
                    size="2",
                    variant="outline",
                    color_scheme="amber",
                    on_click=AppState.open_char_modal,
                    cursor="pointer",
                ),
                spacing="2",
                align="center",
                wrap="wrap",
            ),
            justify="between",
            align="center",
            wrap="wrap",
            gap="4",
            width="100%",
        ),
        class_name="wow-bento-card",
        padding="18px 22px",
        width="100%",
    )


def index() -> rx.Component:
    max_lvl = AppState.server_config.max_level
    return rx.box(
        rx.container(
            rx.vstack(
                _header_bar(),
                rx.tabs.root(
                    rx.tabs.list(
                        rx.tabs.trigger("Armeria Dual", value="armeria"),
                        rx.tabs.trigger(
                            f"Talentos y Glifos (Nv. {max_lvl})",
                            value="talentos",
                        ),
                        rx.tabs.trigger("Libro de Macros", value="macros"),
                        rx.tabs.trigger("Ruta de Mejora", value="ruta"),
                        rx.tabs.trigger("Oraculo Gemini y Reglas", value="oraculo"),
                        color_scheme="amber",
                        size="2",
                    ),
                    rx.box(
                        rx.tabs.content(
                            armory_panel(
                                
                                primary_gear=AppState.primary_gear,
                                secondary_gear=AppState.secondary_gear,
                                urgent_count=AppState.urgent_gear_count,
                                analysis=AppState.set_analysis,
                                is_analyzing=AppState.is_analyzing_gear,
                                on_run_audit=AppState.trigger_manual_audit,
                                on_toggle_role=AppState.toggle_gear_role,
                                on_open_edit=AppState.open_edit_gear_modal,
                                on_open_add_gear=AppState.open_add_gear_modal,
                                on_open_bulk_import=AppState.open_bulk_modal,
                            ),
                            value="armeria",
                        ),
                        rx.tabs.content(
                            talent_tree_panel(
                                talents=AppState.talents,
                                character_level=AppState.current_character.level,
                                is_updating=AppState.is_updating_talents,
                                on_toggle_talent=AppState.toggle_talent,
                                on_apply_rabia_preset=AppState.apply_feral_rabia_preset,
                                on_recalculate_talents=AppState.trigger_talent_recalculation,
                            ),
                            value="talentos",
                        ),
                        rx.tabs.content(
                            macro_book_panel(
                                macros=AppState.macros,
                                on_open_add_macro=AppState.open_macro_modal,
                            ),
                            value="macros",
                        ),
                        rx.tabs.content(
                            progression_panel(
                                tasks=AppState.tasks,
                                on_toggle_task=AppState.toggle_task,
                            ),
                            value="ruta",
                        ),
                        rx.tabs.content(
                            chat_advisor_panel(
                                messages=AppState.chat_messages,
                                chat_input=AppState.chat_input,
                                is_thinking=AppState.is_thinking,
                                on_change_input=AppState.set_chat_input,
                                on_send_message=AppState.handle_chat_submit,
                                on_quick_prompt=AppState.submit_quick_prompt,
                                on_clear_chat=AppState.clear_chat,
                                rules=AppState.rules,
                                rule_title=AppState.new_rule_title,
                                rule_category=AppState.new_rule_category,
                                rule_content=AppState.new_rule_content,
                                on_change_rule_title=AppState.set_new_rule_title,
                                on_change_rule_category=AppState.set_new_rule_category,
                                on_change_rule_content=AppState.set_new_rule_content,
                                on_add_rule=AppState.add_server_rule,
                                on_toggle_rule=AppState.toggle_server_rule,
                                on_delete_rule=AppState.delete_server_rule,
                                patch_version=AppState.server_config.patch_version,
                                patch_notes_input=AppState.patch_notes_input,
                                is_mutating_app=AppState.is_mutating_app,
                                on_change_patch_notes=AppState.set_patch_notes_input,
                                on_apply_patch_mutation=AppState.trigger_patch_mutation,
                            ),
                            value="oraculo",
                        ),
                        margin_top="16px",
                        width="100%",
                    ),
                    value=AppState.active_tab,
                    on_change=AppState.set_active_tab,
                    width="100%",
                ),
                spacing="4",
                padding_y="24px",
                width="100%",
            ),
            max_width="1360px",
            padding_x="16px",
        ),
        new_character_modal(
            is_open=AppState.show_char_modal,
            on_close=AppState.close_char_modal,
            name=AppState.char_name,
            race=AppState.char_race,
            char_class=AppState.char_class,
            level=AppState.char_level,
            primary_spec=AppState.char_primary_spec,
            secondary_spec=AppState.char_secondary_spec,
            on_change_name=AppState.set_char_name,
            on_change_race=AppState.set_char_race,
            on_change_class=AppState.set_char_class,
            on_change_level=AppState.set_char_level,
            on_change_primary=AppState.set_char_primary_spec,
            on_change_secondary=AppState.set_char_secondary_spec,
            on_save=AppState.save_new_character,
        ),
        gear_form_modal(
            is_open=AppState.show_gear_modal,
            modal_title=AppState.gear_modal_title,
            on_close=AppState.close_gear_modal,
            slot=AppState.gear_slot,
            item_name=AppState.gear_item_name,
            quality=AppState.gear_quality,
            role_set=AppState.gear_role_set,
            audit_status=AppState.gear_audit_status,
            upgrade_target=AppState.gear_upgrade_target,
            source_hint=AppState.gear_source_hint,
            on_change_slot=AppState.set_gear_slot,
            on_change_item_name=AppState.set_gear_item_name,
            on_change_quality=AppState.set_gear_quality,
            on_change_role_set=AppState.set_gear_role_set,
            on_change_audit_status=AppState.set_gear_audit_status,
            on_change_upgrade_target=AppState.set_gear_upgrade_target,
            on_change_source_hint=AppState.set_gear_source_hint,
            on_save=AppState.save_gear_item,
        ),
        bulk_gear_import_modal(
            is_open=AppState.show_bulk_modal,
            on_close=AppState.close_bulk_modal,
            raw_text=AppState.bulk_gear_text,
            replace_existing=AppState.bulk_replace_existing,
            is_processing=AppState.is_importing_batch,
            on_change_text=AppState.set_bulk_gear_text,
            on_toggle_replace=AppState.set_bulk_replace_existing,
            on_submit_batch=AppState.start_bulk_import,
        ),
        add_macro_modal(
            is_open=AppState.show_macro_modal,
            on_close=AppState.close_macro_modal,
            title=AppState.macro_title,
            category=AppState.macro_category,
            macro_code=AppState.macro_code,
            usage_note=AppState.macro_usage_note,
            on_change_title=AppState.set_macro_title,
            on_change_category=AppState.set_macro_category,
            on_change_code=AppState.set_macro_code,
            on_change_note=AppState.set_macro_usage_note,
            on_save=AppState.save_new_macro,
        ),
        min_height="100vh",
        width="100%",
    )


app = rx.App(
    stylesheets=["/wow_theme.css"],
    theme=rx.theme(
        appearance="dark",
        accent_color="amber",
        gray_color="slate",
        radius="medium",
    ),
)
app.add_page(index, title="WoW Forever Companion", on_load=AppState.on_load)