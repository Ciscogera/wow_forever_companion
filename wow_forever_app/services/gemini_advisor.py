import datetime
import os
from pathlib import Path
from dotenv import find_dotenv, load_dotenv
from google import genai
from google.genai import types
from pydantic import BaseModel, Field
from ..models import (
    Character,
    GearItem,
    MacroEntry,
    ProgressionTask,
    ServerConfig,
    ServerRule,
    TalentStep,
)

_APP_DIR = Path(__file__).resolve().parents[1]
_ROOT_DIR = Path(__file__).resolve().parents[2]
load_dotenv(_ROOT_DIR / ".env")
load_dotenv(_APP_DIR / ".env")
load_dotenv(find_dotenv())


# ==============================================================================
# ESQUEMAS DE SALIDA ESTRUCTURADA (PYDANTIC)
# ==============================================================================


class SlotAuditResult(BaseModel):
    """Evaluacion individual de cada pieza de equipo."""

    item_id: int = Field(description="ID exacto de la pieza evaluada en base de datos.")
    recommended_role_set: str = Field(
        description="Debe ser 'primary' para equipo fisico/Feral o 'secondary' para piezas de Intelecto/Espiritu/Healer en mochila."
    )
    audit_status: str = Field(
        description="Debe ser exactamente uno de: urgent, replace, acceptable, good, optimal."
    )
    upgrade_target: str = Field(
        description="Nombre del objeto o sufijo recomendado en espanol latino para reemplazar esta pieza."
    )
    source_hint: str = Field(
        description="Donde conseguir la mejora o recomendacion de uso en maximo 15 palabras."
    )


class RecommendedStep(BaseModel):
    """Paso accionable para la ruta de mejora."""

    category: str = Field(description="Uno de: economy, quest, dungeon.")
    difficulty_tier: str = Field(description="Uno de: facil, medio, grupo.")
    title: str = Field(description="Titulo concreto de la accion en espanol latino.")
    location: str = Field(description="Zona, ciudad o mazmorra en espanol latino.")
    reward_summary: str = Field(description="Beneficio directo o piezas que se obtienen.")


class SetAuditReport(BaseModel):
    """Informe completo de auditoria automatica del set."""

    overall_summary: str = Field(
        description="Diagnostico tecnico breve (2 oraciones) del estado actual del equipo para el nivel del personaje."
    )
    top_priority_action: str = Field(
        description="La accion unica mas importante que el jugador debe hacer ahora mismo para subir su rendimiento."
    )
    feral_score: int = Field(
        description="Puntuacion de preparacion de 0 a 100 del set principal para su nivel actual."
    )
    healer_score: int = Field(
        description="Puntuacion de preparacion de 0 a 100 del set secundario de sanacion en mochila."
    )
    slot_evaluations: list[SlotAuditResult] = Field(
        description="Evaluacion actualizada de cada pieza recibida en el inventario."
    )
    next_steps: list[RecommendedStep] = Field(
        description="Lista de 3 a 4 pasos ordenados de mas facil (subasta/solitario) a mas dificil (mazmorras)."
    )


class ParsedBatchGearItem(BaseModel):
    """Pieza individual extraida e interpretada desde texto libre."""

    matched_existing_item_id: int = Field(
        description=(
            "ID de la pieza existente en la misma ranura y mismo set (primary/secondary) que debe ser "
            "reemplazada por este nuevo objeto. Usa 0 si debe agregarse como pieza nueva sin borrar ninguna."
        )
    )
    slot: str = Field(
        description=(
            "Ranura estandar en espanol latino: Cabeza, Cuello, Hombro, Espalda, Pecho, Muneca, "
            "Manos, Cintura, Piernas, Pies, Dedo 1, Dedo 2, Abalorio 1, Abalorio 2, Arma (2 Manos), "
            "Arma (1 Mano), Mano Izquierda o Reliquia."
        )
    )
    item_name: str = Field(
        description="Nombre limpio del objeto en espanol latino (sin notas extra del usuario)."
    )
    quality: str = Field(
        description="Rareza estimada del objeto: common, uncommon, rare o epic."
    )
    role_set: str = Field(
        description="'primary' para equipo fisico/Feral o 'secondary' para piezas de Intelecto/Espiritu/Healer en mochila."
    )
    audit_status: str = Field(
        description="Evaluacion para el nivel actual: urgent, replace, acceptable, good u optimal."
    )
    upgrade_target: str = Field(
        description="Siguiente mejora recomendada en espanol latino para esa ranura."
    )
    source_hint: str = Field(
        description="Nota breve sobre su utilidad o donde conseguir la siguiente mejora."
    )


class BatchImportReport(BaseModel):
    """Resultado completo de la importacion masiva de equipo."""

    imported_items: list[ParsedBatchGearItem] = Field(
        description="Lista de todas las piezas detectadas en el texto pegado por el usuario."
    )


class TalentStepSchema(BaseModel):
    """Paso individual dentro de la progresion de talentos."""

    level_range: str = Field(
        description="Rango de nivel exacto (ej. '30', '31 - 32', '60')."
    )
    tree_name: str = Field(
        description="Nombre de la rama en espanol latino: Equilibrio, Combate Feral o Restauracion."
    )
    talent_name: str = Field(
        description="Nombre exacto del talento en el cliente 3.3.5a en espanol latino."
    )
    ranks: str = Field(
        description="Puntos asignados en formato 'X/Y' (ej. '1/1', '3/3', '5/5')."
    )
    impact_note: str = Field(
        description="Explicacion practica breve del efecto del talento y su sinergia en WoW Forever."
    )
    is_unlocked: bool = Field(
        description="True si el nivel final del rango es menor o igual al nivel actual del personaje."
    )


class TalentBuildReport(BaseModel):
    """Plan completo de talentos ajustado al tope de nivel vigente."""

    build_summary: str = Field(
        description="Resumen breve de la distribucion (ej. '0/51/0 Combate Feral puro hasta Rabia')."
    )
    steps: list[TalentStepSchema] = Field(
        description="Lista ordenada cronologicamente desde el nivel inicial hasta el nivel maximo."
    )


class NewServerRuleSchema(BaseModel):
    """Nueva regla o cambio de parche extraido del anuncio del servidor."""

    title: str = Field(description="Titulo corto y claro del cambio en espanol latino.")
    category: str = Field(description="Uno de: mecanica, balance, mazmorra, economia.")
    content: str = Field(description="Descripcion tecnica precisa de como funciona ahora en el servidor.")


class PatchMutationReport(BaseModel):
    """Plan de mutacion del software tras leer notas de parche o cambios del servidor."""

    mutation_summary: str = Field(
        description="Resumen claro de que cambio en el servidor y como se adapto la aplicacion."
    )
    new_patch_version: str = Field(
        description="Nombre o numero actualizado del parche (ej. 'Parche 1.9 - Rework Feral')."
    )
    updated_max_level: int = Field(
        description="Nuevo nivel maximo del servidor (mantener el actual si el parche no lo cambia)."
    )
    updated_points_per_level: int = Field(
        description="Puntos de talento ganados por nivel a partir del nivel inicial (mantener 1 si no cambia)."
    )
    obsolete_rule_ids: list[int] = Field(
        description="Lista de IDs de reglas antiguas que quedaron reemplazadas o contradichas por este parche."
    )
    new_rules: list[NewServerRuleSchema] = Field(
        description="Lista de nuevas reglas estructuradas extraidas del texto del parche."
    )
    should_recalculate_talents: bool = Field(
        description="True si el parche modifica talentos, clases, puntos o tope de nivel."
    )
    should_recalculate_gear: bool = Field(
        description="True si el parche cambia estadisticas, escalado de dano, objetos o mazmorras."
    )
    should_recalculate_macros: bool = Field(
        description="True si el parche renombra habilidades, cambia tiempos de reutilizacion o rotaciones."
    )


class MutatedMacroSchema(BaseModel):
    """Macro actualizada en espanol latino para cliente 3.3.5a."""

    title: str = Field(description="Nombre descriptivo de la macro.")
    category: str = Field(description="Categoria (ej. Combate, Movilidad, Supervivencia).")
    macro_code: str = Field(description="Codigo valido en espanol latino con #showtooltip y menos de 255 caracteres.")
    usage_note: str = Field(description="Explicacion breve de uso tras los cambios del parche.")


class MacroMutationReport(BaseModel):
    """Conjunto de macros adaptadas a las reglas vigentes del servidor."""

    macros: list[MutatedMacroSchema]


# ==============================================================================
# SERIALIZACION DE CONTEXTO Y PRESETS
# ==============================================================================


def _build_character_dossier(
    character: Character,
    gear_items: list[GearItem],
    talents: list[TalentStep],
    macros: list[MacroEntry],
    tasks: list[ProgressionTask],
    rules: list[ServerRule],
    server_config: ServerConfig | None = None,
) -> str:
    """Serializa el estado vivo del personaje y las reglas del servidor."""
    cfg = server_config or ServerConfig()
    total_talent_points = max(
        0,
        (cfg.max_level - cfg.talent_start_level + 1) * cfg.points_per_level,
    )

    primary_gear = [g for g in gear_items if g.role_set == "primary"]
    secondary_gear = [g for g in gear_items if g.role_set == "secondary"]

    primary_lines = "\n".join(
        f"  - [ID:{g.id} | {g.slot}] {g.item_name} (Calidad: {g.quality}, Estado: {g.audit_status}) -> Meta: {g.upgrade_target}"
        for g in primary_gear
    ) or "  - Sin piezas registradas"

    secondary_lines = "\n".join(
        f"  - [ID:{g.id} | {g.slot}] {g.item_name} (Calidad: {g.quality}) -> Nota: {g.source_hint}"
        for g in secondary_gear
    ) or "  - Sin piezas de sanacion en mochila"

    unlocked_talents = [t for t in talents if t.is_unlocked]
    pending_talents = [t for t in talents if not t.is_unlocked]

    unlocked_lines = "\n".join(
        f"  - Nv.{t.level_range} [{t.tree_name}] {t.talent_name} ({t.ranks}): {t.impact_note}"
        for t in unlocked_talents
    ) or "  - Ningun bloque marcado aun"

    pending_lines = "\n".join(
        f"  - Nv.{t.level_range} [{t.tree_name}] {t.talent_name} ({t.ranks})"
        for t in pending_talents[:5]
    ) or "  - Ruta completada"

    pending_tasks = [t for t in tasks if not t.completed]
    task_lines = "\n".join(
        f"  - [{t.difficulty_tier.upper()}] {t.title} ({t.location})"
        for t in pending_tasks
    ) or "  - Todos los objetivos completados"

    macro_titles = ", ".join(m.title for m in macros) or "Ninguna"

    active_rules = [r for r in rules if r.active]
    rules_lines = "\n".join(
        f"  - [ID:{r.id} | {r.category.upper()}] {r.title}: {r.content}"
        for r in active_rules
    ) or "  - Sin reglas adicionales activas"

    return (
        f"=== CONFIGURACION GLOBAL DEL SERVIDOR ({cfg.patch_version}) ===\n"
        f"Nivel Maximo: {cfg.max_level} | Inicio Talentos: Nv.{cfg.talent_start_level} | "
        f"Puntos Totales Disponibles a Nivel Maximo: {total_talent_points}\n"
        f"Notas Base: {cfg.server_notes}\n\n"
        f"=== REGLAS Y PARCHES ACTIVOS DE WOW FOREVER ===\n"
        f"{rules_lines}\n\n"
        f"=== FICHA ACTIVA DEL PERSONAJE ===\n"
        f"Nombre: {character.name} | Raza: {character.race} | Clase: {character.char_class} | "
        f"Nivel: {character.level}/{cfg.max_level}\n"
        f"Especializacion Principal: {character.primary_spec} | Secundaria: {character.secondary_spec}\n"
        f"Oro disponible: {character.gold}g | Notas: {character.notes}\n\n"
        f"EQUIPO PRINCIPAL EQUIPADO ({character.primary_spec}):\n"
        f"{primary_lines}\n\n"
        f"EQUIPO SECUNDARIO EN MOCHILA ({character.secondary_spec}):\n"
        f"{secondary_lines}\n\n"
        f"TALENTOS DESBLOQUEADOS:\n"
        f"{unlocked_lines}\n\n"
        f"PROXIMOS TALENTOS EN RUTA:\n"
        f"{pending_lines}\n\n"
        f"MACROS GUARDADAS: {macro_titles}\n\n"
        f"OBJETIVOS DE PROGRESION PENDIENTES:\n"
        f"{task_lines}"
    )


def build_feral_0_51_0_steps(character_id: int, current_level: int) -> list[dict]:
    """Devuelve la ruta exacta 0/51/0 (hasta Rabia) en espanol latino para cliente 3.3.5a."""
    raw_steps = [
        ("10 - 14", "Combate Feral", "Ferocidad", "5/5", "Reduce en 5 puntos el coste de energia de Zarpa, Aranazo y Destrozar."),
        ("15 - 16", "Combate Feral", "Furia salvaje", "2/2", "Aumenta un 20% el danio de Zarpa, Aranazo y Magullar."),
        ("17 - 19", "Combate Feral", "Instinto feral", "3/3", "Aumenta un 30% el danio de Flagelo y mejora el nivel de sigilo."),
        ("20 - 21", "Combate Feral", "Presteza feral", "2/2", "Otorga 30% de velocidad de movimiento en Forma felina en exteriores."),
        ("22 - 24", "Combate Feral", "Garras afiladas", "3/3", "Aumenta un 6% la probabilidad de golpe critico en forma animal."),
        ("25 - 26", "Combate Feral", "Ataques machacadores", "2/2", "Reduce en 18 puntos el coste de energia de Triturar (de 60 a 42)."),
        ("27 - 29", "Combate Feral", "Golpes depredadores", "3/3", "Aumenta el poder de ataque cuerpo a cuerpo en 150% de tu nivel."),
        ("30", "Combate Feral", "Carga feral", "1/1", "Salto a la espalda en Forma felina e interrupcion e inmovilizacion en Forma de oso."),
        ("31 - 32", "Combate Feral", "Furia primigenia", "2/2", "100% de probabilidad de ganar 1 punto de combo extra al hacer critico."),
        ("33 - 34", "Combate Feral", "Instinto de nutricion", "2/2", "Convierte el 70% de tu Agilidad en Poder de Sanacion y mejora un 20% las curas recibidas en felino."),
        ("35 - 39", "Combate Feral", "Corazon de lo salvaje", "5/5", "Aumenta un 20% tu Intelecto y un 10% tu poder de ataque en Forma felina."),
        ("40", "Combate Feral", "Lider de la manada", "1/1", "Otorga 5% de golpe critico cuerpo a cuerpo y a distancia a todo tu grupo."),
        ("41 - 42", "Combate Feral", "Lider de la manada mejorado", "2/2", "Tus golpes criticos te sanan un 4% de tu salud maxima y restauran 8% de mana."),
        ("43", "Combate Feral", "Instintos de supervivencia", "1/1", "Aumenta un 30% tu salud maxima durante 20 segundos para sobrevivir emboscadas o jefes."),
        ("44", "Combate Feral", "Tenacidad primigenia", "1/3", "Punto puente para habilitar el siguiente nivel; reduce un 10% el danio recibido estando aturdido."),
        ("45 - 47", "Combate Feral", "Instintos depredadores", "3/3", "Aumenta un 10% el danio de tus golpes criticos en felino y reduce un 30% el danio de area recibido."),
        ("48 - 49", "Combate Feral", "Precision primigenia", "2/2", "Aumenta tu pericia en 10 puntos y devuelve el 80% de energia si un remate falla."),
        ("50", "Combate Feral", "Destrozar", "1/1", "Golpe instantaneo que aumenta un 30% el danio de sangrados y de Triturar durante 1 minuto."),
        ("51 - 53", "Combate Feral", "Rey de la selva", "3/3", "Furia del tigre otorga 60 de energia al instante y aumenta un 15% tu danio fisico con Enfurecer."),
        ("54 - 58", "Combate Feral", "Desgarrar y romper", "5/5", "Aumenta un 20% el danio de Triturar sobre objetivos sangrando y 25% el critico de Mordedura feroz."),
        ("59", "Combate Feral", "Sangre primigenia", "1/1", "Permite que tus sangrados (Aranazo, Destripar, Lacerar) puedan asestar golpes criticos."),
        ("60", "Combate Feral", "Rabia", "1/1", "Reduce un 50% el coste de energia de todas tus habilidades de Forma felina durante 15 segundos."),
    ]

    result = []
    for lvl_range, tree, name, ranks, note in raw_steps:
        end_lvl = int(lvl_range.split("-")[-1].strip())
        result.append(
            {
                "character_id": character_id,
                "level_range": lvl_range,
                "tree_name": tree,
                "talent_name": name,
                "ranks": ranks,
                "impact_note": note,
                "is_unlocked": current_level >= end_lvl,
            }
        )
    return result


# ==============================================================================
# SERVICIOS DE INTELIGENCIA ARTIFICIAL (GEMINI)
# ==============================================================================


def run_structured_gear_audit(
    character: Character,
    gear_items: list[GearItem],
    talents: list[TalentStep],
    rules: list[ServerRule],
    server_config: ServerConfig | None = None,
) -> tuple[SetAuditReport | None, str]:
    """Ejecuta una auditoria automatica completa del equipo usando salida estructurada."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "Falta GEMINI_API_KEY en el archivo .env"

    if not gear_items:
        return None, "No hay piezas registradas para analizar"

    cfg = server_config or ServerConfig()
    dossier = _build_character_dossier(
        character=character,
        gear_items=gear_items,
        talents=talents,
        macros=[],
        tasks=[],
        rules=rules,
        server_config=cfg,
    )

    system_instruction = (
        f"Eres el motor de auditoria automatica de equipo de WoW Forever ({cfg.patch_version}, "
        f"tope nivel {cfg.max_level} sobre cliente 3.3.5a).\n"
        "Analiza todas las piezas del personaje segun su nivel actual y responde estrictamente en JSON valido:\n"
        "1. Usa siempre nombres en espanol latino (esMX) para objetos, sufijos ('del Mono', 'del Tigre', 'de Oso', "
        "'del Gorila'), misiones, PNJ y mazmorras. Solo incluye entre parentesis el nombre original en ingles si es "
        "contenido exclusivo de WoW Forever sin traduccion.\n"
        "2. En WoW Forever, el danio de Forma felina y Forma de oso escala con el DPS del arma equipada ademas de "
        "Agilidad y Fuerza. Un arma de bajo DPS o piezas con Intelecto/Espiritu ('del Gorila', 'del Buho', 'del Aguila') "
        "equipadas en rol principal deben marcarse como 'urgent' o 'replace'.\n"
        "3. Si una pieza tiene estadisticas de lanzador/sanador (Intelecto, Espiritu, Poder con hechizos), asignale "
        "recommended_role_set='secondary' para que se guarde en mochila para curar mazmorras.\n"
        "4. Evalua TODOS los item_id entregados en la ficha sin omitir ninguno.\n"
        "5. Genera entre 3 y 4 pasos concretos en next_steps ordenados de menor a mayor dificultad (facil -> medio -> grupo)."
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=f"Audita el equipo completo y genera el plan de mejora actualizado:\n\n{dossier}",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=SetAuditReport,
                temperature=0.2,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        if response.parsed is not None:
            return response.parsed, datetime.datetime.now().strftime("%H:%M:%S")
        if response.text:
            parsed = SetAuditReport.model_validate_json(response.text)
            return parsed, datetime.datetime.now().strftime("%H:%M:%S")
        return None, "Respuesta vacia del analizador"
    except Exception as exc:
        return None, f"Error en auditoria automatica: {exc}"


def parse_and_import_gear_batch(
    raw_text: str,
    replace_matching_slots: bool,
    character: Character,
    existing_gear: list[GearItem],
    rules: list[ServerRule],
    server_config: ServerConfig | None = None,
) -> tuple[BatchImportReport | None, str]:
    """Interpreta una lista libre de objetos y los clasifica para importacion masiva."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "Falta GEMINI_API_KEY en el archivo .env"

    if not raw_text.strip():
        return None, "El cuadro de importacion esta vacio"

    cfg = server_config or ServerConfig()
    existing_lines = "\n".join(
        f"  - ID:{g.id} | Ranura: {g.slot} | Set: {g.role_set} | Objeto actual: {g.item_name}"
        for g in existing_gear
    ) or "  - Inventario vacio"

    active_rules = "\n".join(
        f"  - [{r.category.upper()}] {r.title}: {r.content}"
        for r in rules
        if r.active
    ) or "  - Sin reglas adicionales activas"

    replace_policy = (
        "REEMPLAZO ACTIVO: Si el nuevo objeto ocupa la misma ranura y pertenece al mismo set (primary o secondary) "
        "que una pieza existente en el inventario, asigna su ID exacto en matched_existing_item_id para actualizarla. "
        "Si el objeto es para mochila (secondary) y la ranura actual es primary (o viceversa), usa 0 para conservar ambos."
        if replace_matching_slots
        else "MODO AGREGAR: Usa siempre matched_existing_item_id = 0 para anadir todas las piezas sin sobrescribir."
    )

    system_instruction = (
        f"Eres el clasificador automatico de equipo de WoW Forever ({cfg.patch_version}, "
        f"tope nivel {cfg.max_level} sobre cliente 3.3.5a).\n"
        "Extrae cada objeto mencionado en el texto del usuario y clasificalo en JSON valido:\n"
        "1. Usa nombres de ranuras y objetos en espanol latino (esMX). Solo conserva el nombre en ingles entre "
        "parentesis si es un objeto exclusivo de WoW Forever sin traduccion.\n"
        "2. Si el objeto es fisico (Agilidad, Fuerza, DPS alto de 2 manos), asigna role_set='primary'. "
        "Si tiene Intelecto, Espiritu, Poder con hechizos o el usuario indica 'mochila'/'healer', asigna role_set='secondary'.\n"
        "3. Para Dedo 1 / Dedo 2 o Abalorio 1 / Abalorio 2, elige la ranura libre o la que tenga peor estado de auditoria.\n"
        f"4. {replace_policy}\n\n"
        f"CONFIGURACION SERVIDOR: {cfg.server_notes}\n"
        f"PERSONAJE: {character.race} {character.char_class} Nivel {character.level}/{cfg.max_level} "
        f"({character.primary_spec} / {character.secondary_spec})\n"
        f"REGLAS ACTIVAS:\n{active_rules}\n\n"
        f"INVENTARIO ACTUAL:\n{existing_lines}"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=f"Clasifica e importa estas piezas:\n\n{raw_text}",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=BatchImportReport,
                temperature=0.15,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        if response.parsed is not None:
            return response.parsed, ""
        if response.text:
            return BatchImportReport.model_validate_json(response.text), ""
        return None, "No se pudieron interpretar las piezas ingresadas"
    except Exception as exc:
        return None, f"Error al procesar el lote: {exc}"


def run_structured_talent_audit(
    character: Character,
    gear_items: list[GearItem],
    rules: list[ServerRule],
    server_config: ServerConfig | None = None,
) -> tuple[TalentBuildReport | None, str]:
    """Recalcula con Gemini la distribucion optima de talentos hasta el nivel maximo vigente."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "Falta GEMINI_API_KEY en el archivo .env"

    cfg = server_config or ServerConfig()
    total_points = max(
        0,
        (cfg.max_level - cfg.talent_start_level + 1) * cfg.points_per_level,
    )

    dossier = _build_character_dossier(
        character=character,
        gear_items=gear_items,
        talents=[],
        macros=[],
        tasks=[],
        rules=rules,
        server_config=cfg,
    )

    system_instruction = (
        f"Eres el arquitecto de talentos de WoW Forever ({cfg.patch_version}, cliente 3.3.5a con tope de nivel "
        f"{cfg.max_level} y {total_points} puntos totales disponibles).\n"
        f"Genera la ruta completa de talentos desde el nivel {cfg.talent_start_level} hasta el nivel {cfg.max_level} en JSON valido:\n"
        "1. Usa estrictamente los nombres oficiales del cliente 3.3.5a en espanol latino (esMX), incorporando cualquier "
        "talento nuevo o modificado indicado en las reglas activas del servidor.\n"
        f"2. La suma total de puntos asignados entre todos los pasos debe ser exactamente {total_points} puntos y "
        "respetar los requisitos de puntos por fila del arbol de talentos.\n"
        "3. Para Druida Combate Feral en nivel 60 sin cambios de talentos, prioriza la rama pura 0/51/0 hasta Rabia "
        "aprovechando Rey de la selva (60 de energia instantanea con Furia del tigre) y el escalado del DPS del arma.\n"
        "4. Marca is_unlocked=true solo en los bloques cuyo nivel final sea menor o igual al nivel actual del personaje.\n\n"
        f"{dossier}"
    )

    try:
        print("[TALENTOS] Enviando solicitud a Gemini...", flush=True)
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=(
                f"Genera o recalcula el arbol de talentos completo de {total_points} puntos "
                f"(nivel {cfg.talent_start_level} a {cfg.max_level}) para este personaje."
            ),
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=TalentBuildReport,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
                temperature=0.2,

            ),
        )
        print("[TALENTOS] Respuesta recibida correctamente.", flush=True)
        if response.parsed is not None:
            return response.parsed, ""
        if response.text:
            return TalentBuildReport.model_validate_json(response.text), ""
        return None, "No se recibio respuesta estructurada de talentos."
    except Exception as exc:
        return None, f"Error al recalcular talentos: {exc}"


def analyze_and_apply_patch_notes(
    raw_patch_notes: str,
    server_config: ServerConfig,
    existing_rules: list[ServerRule],
) -> tuple[PatchMutationReport | None, str]:
    """Interpreta anuncios o cambios del servidor y genera un plan de mutacion para la app."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "Falta GEMINI_API_KEY en el archivo .env"

    if not raw_patch_notes.strip():
        return None, "Pega primero las notas del parche o los cambios del servidor."

    rules_context = "\n".join(
        f"  - ID:{r.id} [{r.category}] {r.title}: {r.content} (Activa: {r.active})"
        for r in existing_rules
    ) or "  - Sin reglas previas"

    system_instruction = (
        "Eres el nucleo de auto-adaptacion de WoW Forever Companion.\n"
        "Tu tarea es leer notas de parche, cambios de balance o modificaciones de talentos anunciadas en el "
        "servidor WoW Forever y traducirlas en mutaciones estructuradas para la aplicacion:\n"
        "1. Usa siempre terminologia de espanol latino (esMX) para habilidades, talentos, objetos y mazmorras.\n"
        "2. Si el parche invalida o modifica alguna regla existente en la lista, incluye su ID en obsolete_rule_ids "
        "para desactivarla automaticamente y reemplaza su logica en new_rules.\n"
        "3. Si el parche cambia el nivel maximo o los puntos de talento por nivel, refleja los nuevos valores en "
        "updated_max_level y updated_points_per_level; de lo contrario conserva los valores actuales.\n"
        "4. Activa should_recalculate_talents, should_recalculate_gear o should_recalculate_macros segun que areas "
        "del personaje se vean afectadas por los cambios.\n\n"
        f"ESTADO ACTUAL DEL SERVIDOR:\n"
        f"Version: {server_config.patch_version} | Nivel Maximo: {server_config.max_level} | "
        f"Puntos por nivel: {server_config.points_per_level}\n"
        f"REGLAS REGISTRADAS ACTUALMENTE:\n{rules_context}"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=f"Analiza estas novedades del servidor y genera el plan de mutacion:\n\n{raw_patch_notes}",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=PatchMutationReport,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
                temperature=0.15,
            ),
        )
        if response.parsed is not None:
            return response.parsed, ""
        if response.text:
            return PatchMutationReport.model_validate_json(response.text), ""
        return None, "No se pudo interpretar el texto del parche."
    except Exception as exc:
        return None, f"Error al procesar mutacion de parche: {exc}"


def run_structured_macro_mutation(
    character: Character,
    gear_items: list[GearItem],
    talents: list[TalentStep],
    rules: list[ServerRule],
    server_config: ServerConfig | None = None,
) -> tuple[MacroMutationReport | None, str]:
    """Regenera las macros del personaje adaptandolas a los talentos y reglas vigentes."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return None, "Falta GEMINI_API_KEY en el archivo .env"

    cfg = server_config or ServerConfig()
    dossier = _build_character_dossier(
        character=character,
        gear_items=gear_items,
        talents=talents,
        macros=[],
        tasks=[],
        rules=rules,
        server_config=cfg,
    )

    system_instruction = (
        "Eres el especialista en macros de WoW Forever (cliente 3.3.5a en espanol latino).\n"
        "Genera entre 3 y 4 macros esenciales adaptadas a la clase, nivel, talentos y reglas activas del servidor:\n"
        "1. Usa estrictamente nombres de habilidades en espanol latino (esMX).\n"
        "2. Incluye siempre #showtooltip en la primera linea y asegurate de que cada macro tenga menos de 255 caracteres.\n"
        "3. Si las reglas del servidor modificaron algun talento o habilidad, adapta las macros a esa nueva realidad.\n\n"
        f"{dossier}"
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents="Genera las macros optimizadas para las reglas y talentos actuales de este personaje.",
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                response_mime_type="application/json",
                response_schema=MacroMutationReport,
                temperature=0.2,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        if response.parsed is not None:
            return response.parsed, ""
        if response.text:
            return MacroMutationReport.model_validate_json(response.text), ""
        return None, "No se pudieron generar las macros."
    except Exception as exc:
        return None, f"Error al mutar macros: {exc}"


def ask_wow_forever_advisor(
    user_question: str,
    history: list[dict[str, str]],
    character: Character,
    gear_items: list[GearItem],
    talents: list[TalentStep],
    macros: list[MacroEntry],
    tasks: list[ProgressionTask],
    rules: list[ServerRule],
    server_config: ServerConfig | None = None,
) -> str:
    """Consulta libre al chatbot inyectando la ficha del personaje y las reglas del servidor."""
    api_key = os.getenv("GEMINI_API_KEY", "").strip()
    if not api_key:
        return (
            "Falta configurar la variable GEMINI_API_KEY en tu archivo .env. "
            "Agrega GEMINI_API_KEY=tu_clave_aqui en la raiz del proyecto y reinicia la app."
        )

    cfg = server_config or ServerConfig()
    total_points = max(
        0,
        (cfg.max_level - cfg.talent_start_level + 1) * cfg.points_per_level,
    )

    dossier = _build_character_dossier(
        character=character,
        gear_items=gear_items,
        talents=talents,
        macros=macros,
        tasks=tasks,
        rules=rules,
        server_config=cfg,
    )

    system_instruction = (
        f"Eres el asesor experto de WoW Forever ({cfg.patch_version}, servidor privado personalizado con tope "
        f"de nivel {cfg.max_level} ejecutado sobre cliente 3.3.5a).\n\n"
        "DIRECTRICES OBLIGATORIAS:\n"
        "1. Responde siempre usando los nombres de la version en espanol latino (esMX) para habilidades, "
        "talentos, objetos, mazmorras y PNJ. Solo incluye entre parentesis el nombre original cuando se trate "
        "de contenido exclusivo creado por WoW Forever sin traduccion en el cliente.\n"
        "2. Nunca uses emojis convencionales en tus respuestas; emplea listas claras, negritas y tablas.\n"
        f"3. Respeta estrictamente el tope de nivel {cfg.max_level} ({total_points} puntos totales de talento) y la "
        "mecanica del servidor donde el danio en Forma felina y Forma de oso escala con el DPS del arma equipada.\n"
        "4. Si entregas macros, usa sintaxis valida de cliente 3.3.5a en espanol latino con #showtooltip y menos "
        "de 255 caracteres.\n"
        "5. Basa tus recomendaciones en el estado real del personaje y las reglas activas detalladas abajo:\n\n"
        f"{dossier}"
    )

    contents: list[types.Content] = []
    for msg in history[-8:]:
        role = "user" if msg.get("role") == "user" else "model"
        text = msg.get("content", "").strip()
        if text:
            contents.append(
                types.Content(
                    role=role,
                    parts=[types.Part.from_text(text=text)],
                )
            )

    contents.append(
        types.Content(
            role="user",
            parts=[types.Part.from_text(text=user_question)],
        )
    )

    try:
        client = genai.Client(api_key=api_key)
        response = client.models.generate_content(
            model="gemini-4-hydrogen",
            contents=contents,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.4,
                thinking_config=types.ThinkingConfig(thinking_budget=0),
            ),
        )
        return response.text or "No se recibio respuesta del modelo."
    except Exception as exc:
        return f"Error al consultar la API de Gemini: {exc}"