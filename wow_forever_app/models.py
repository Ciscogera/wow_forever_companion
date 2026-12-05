import datetime
from sqlmodel import Field, SQLModel


class Character(SQLModel, table=True):
    """Perfil de personaje dentro de WoW Forever (tope nivel 60)."""

    id: int | None = Field(default=None, primary_key=True)
    name: str
    race: str
    char_class: str
    level: int = 26
    primary_spec: str
    secondary_spec: str
    gold: int = 0
    notes: str = ""


class GearItem(SQLModel, table=True):
    """Piezas de equipo organizadas por rol (Feral equipado vs Healer en mochila)."""

    id: int | None = Field(default=None, primary_key=True)
    character_id: int = Field(index=True)
    slot: str
    item_name: str
    quality: str = "uncommon"  # common, uncommon, rare, epic
    role_set: str = "primary"  # primary (Feral), secondary (Healer)
    audit_status: str = "good"  # urgent, replace, acceptable, good, optimal
    upgrade_target: str = ""
    source_hint: str = ""


class TalentStep(SQLModel, table=True):
    """Progresion de talentos calculada sobre 51 puntos (niveles 10 a 60)."""

    id: int | None = Field(default=None, primary_key=True)
    character_id: int = Field(index=True)
    level_range: str
    tree_name: str
    talent_name: str
    ranks: str
    impact_note: str
    is_unlocked: bool = False


class MacroEntry(SQLModel, table=True):
    """Macros listas para copiar en cliente 3.3.5a en espanol latino."""

    id: int | None = Field(default=None, primary_key=True)
    character_id: int = Field(index=True)
    title: str
    category: str
    macro_code: str
    usage_note: str


class ProgressionTask(SQLModel, table=True):
    """Checklist de misiones, mazmorras exclusivas y economia."""

    id: int | None = Field(default=None, primary_key=True)
    character_id: int = Field(index=True)
    category: str  # quest, dungeon, economy
    difficulty_tier: str  # facil, medio, grupo
    title: str
    location: str
    reward_summary: str
    completed: bool = False
    is_auto_generated: bool = False


class ServerRule(SQLModel, table=True):
    """Reglas custom y notas de parche de WoW Forever inyectadas en Gemini."""

    id: int | None = Field(default=None, primary_key=True)
    title: str
    category: str  # mecanica, mazmorra, balance, economia
    content: str
    active: bool = True
    created_at: str = Field(
        default_factory=lambda: datetime.date.today().isoformat()
    )


class SetAnalysisSummary(SQLModel, table=True):
    """Diagnostico automatico global del equipo generado por Gemini."""

    id: int | None = Field(default=None, primary_key=True)
    character_id: int = Field(index=True)
    overall_summary: str = ""
    top_priority_action: str = ""
    feral_score: int = 50
    healer_score: int = 50
    updated_at: str = ""

class ServerConfig(SQLModel, table=True):
    """Parametros globales mutables del servidor WoW Forever."""

    id: int | None = Field(default=None, primary_key=True)
    patch_version: str = "Parche Actual (Tope 60)"
    max_level: int = 60
    talent_start_level: int = 10
    points_per_level: int = 1
    server_notes: str = "Servidor personalizado sobre cliente 3.3.5a."