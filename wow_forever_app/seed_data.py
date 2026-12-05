import reflex as rx
from sqlmodel import select
from .models import (
    Character,
    GearItem,
    MacroEntry,
    ProgressionTask,
    ServerRule,
    TalentStep,
)


def seed_initial_data() -> None:
    """Puebla la base de datos local la primera vez que arranca la aplicación."""
    with rx.session() as session:
        existing = session.exec(select(Character)).first()
        if existing:
            return

        druid = Character(
            name="Tauren Feral",
            race="Tauren",
            char_class="Druida",
            level=26,
            primary_spec="Combate Feral",
            secondary_spec="Restauración",
            notes="Enfoque en misiones de mundo abierto y mazmorras de nivel 25-30.",
        )
        session.add(druid)
        session.commit()
        session.refresh(druid)
        cid = druid.id

        gear_items = [
            GearItem(
                character_id=cid,
                slot="Arma (2 Manos)",
                item_name="Pata de araña segmentada",
                quality="uncommon",
                role_set="primary",
                audit_status="urgent",
                upgrade_target="Martillo pesado (Heavehammer) o Hacedora de cadáveres",
                source_hint="Misión Eco terrenal en Sitio de Excavación o Horado Rajacieno",
            ),
            GearItem(
                character_id=cid,
                slot="Pecho",
                item_name="Túnica Nómada del Gorila",
                quality="uncommon",
                role_set="secondary",
                audit_status="urgent",
                upgrade_target="Cuero del Mono/Tigre o Atuendo de plumas floridas",
                source_hint="Mover a mochila para Healer; reemplazar en subasta o mazmorra",
            ),
            GearItem(
                character_id=cid,
                slot="Espalda",
                item_name="Manteo Derviche del Gorila",
                quality="uncommon",
                role_set="secondary",
                audit_status="urgent",
                upgrade_target="Capa del Mono/Tigre (filtrar en Tela > Espalda) o Capa de piel de jabalí",
                source_hint="Mover a mochila para Healer; reemplazar en subasta o Horado Rajacieno",
            ),
            GearItem(
                character_id=cid,
                slot="Hombro",
                item_name="Bufa Bastas",
                quality="common",
                role_set="primary",
                audit_status="urgent",
                upgrade_target="Hombreras de cuero del Mono/Tigre u Hombreras cristalinas inestables",
                source_hint="Subasta (nivel 23-27) o Ciudad de Dalaran",
            ),
            GearItem(
                character_id=cid,
                slot="Dedo 1",
                item_name="Aro de sacrificio",
                quality="uncommon",
                role_set="primary",
                audit_status="replace",
                upgrade_target="Banda de oro macizo (Solid Gold Band)",
                source_hint="Misión Educación oportunista en Ciudad de Dalaran",
            ),
            GearItem(
                character_id=cid,
                slot="Muñeca",
                item_name="Atadura de piezas de repuesto",
                quality="uncommon",
                role_set="primary",
                audit_status="acceptable",
                upgrade_target="Brazales pesados de tierra (Dirt-Heavy Bracers)",
                source_hint="Misión Abrir las fauces en Sitio de Excavación: Los Humedales",
            ),
            GearItem(
                character_id=cid,
                slot="Manos",
                item_name="Guantes de cuero ceremonial",
                quality="uncommon",
                role_set="primary",
                audit_status="acceptable",
                upgrade_target="Guantes de espina de jabalí o cuero del Mono/Tigre",
                source_hint="Horado Rajacieno o subasta",
            ),
            GearItem(
                character_id=cid,
                slot="Cintura",
                item_name="Cordón lupino de oso",
                quality="uncommon",
                role_set="primary",
                audit_status="good",
                upgrade_target="Mantener hasta nivel 32+",
                source_hint="Buen balance de Fuerza y Aguante",
            ),
            GearItem(
                character_id=cid,
                slot="Piernas",
                item_name="Leotardo pelambres de huargo",
                quality="uncommon",
                role_set="primary",
                audit_status="good",
                upgrade_target="Mantener hasta nivel 32+",
                source_hint="Estadísticas físicas adecuadas para el rango actual",
            ),
            GearItem(
                character_id=cid,
                slot="Pies",
                item_name="Botas de cuero de bosque",
                quality="uncommon",
                role_set="primary",
                audit_status="good",
                upgrade_target="Mantener hasta nivel 30+",
                source_hint="Cumplen bien en mundo abierto",
            ),
            GearItem(
                character_id=cid,
                slot="Dedo 2",
                item_name="Sello familiar de Filargenta",
                quality="rare",
                role_set="primary",
                audit_status="optimal",
                upgrade_target="Conservar hasta pasado nivel 35",
                source_hint="Excelente anillo de estadísticas múltiples",
            ),
            GearItem(
                character_id=cid,
                slot="Reliquia",
                item_name="Ídolo de las mareas cambiantes",
                quality="rare",
                role_set="primary",
                audit_status="optimal",
                upgrade_target="Conservar (reliquia clave de cambio de forma)",
                source_hint="Reduce en 40 de maná el coste de cambiar de forma",
            ),
        ]
        session.add_all(gear_items)

        talents = [
            TalentStep(
                character_id=cid,
                level_range="10 - 14",
                tree_name="Combate Feral",
                talent_name="Ferocidad",
                ranks="5/5",
                impact_note="Reduce en 5 puntos el coste de energía de Zarpa, Arañazo y Destrozar.",
                is_unlocked=True,
            ),
            TalentStep(
                character_id=cid,
                level_range="15 - 16",
                tree_name="Combate Feral",
                talent_name="Furia salvaje",
                ranks="2/2",
                impact_note="Aumenta un 20% el daño de Zarpa, Arañazo y Magullar.",
                is_unlocked=True,
            ),
            TalentStep(
                character_id=cid,
                level_range="17 - 19",
                tree_name="Combate Feral",
                talent_name="Instinto feral",
                ranks="3/3",
                impact_note="Aumenta un 30% el daño de Flagelo y mejora el nivel de sigilo.",
                is_unlocked=True,
            ),
            TalentStep(
                character_id=cid,
                level_range="20 - 21",
                tree_name="Combate Feral",
                talent_name="Presteza feral",
                ranks="2/2",
                impact_note="Otorga 30% de velocidad de movimiento permanente en Forma felina en exteriores.",
                is_unlocked=True,
            ),
            TalentStep(
                character_id=cid,
                level_range="22 - 24",
                tree_name="Combate Feral",
                talent_name="Garras afiladas",
                ranks="3/3",
                impact_note="Aumenta un 6% la probabilidad de golpe crítico en forma animal.",
                is_unlocked=True,
            ),
            TalentStep(
                character_id=cid,
                level_range="25 - 26",
                tree_name="Combate Feral",
                talent_name="Ataques machacadores",
                ranks="2/2",
                impact_note="Reduce en 18 puntos el coste de energía de Triturar (de 60 a 42).",
                is_unlocked=True,
            ),
            TalentStep(
                character_id=cid,
                level_range="27 - 29",
                tree_name="Combate Feral",
                talent_name="Golpes depredadores",
                ranks="3/3",
                impact_note="Aumenta el poder de ataque cuerpo a cuerpo en 150% de tu nivel.",
                is_unlocked=False,
            ),
            TalentStep(
                character_id=cid,
                level_range="30",
                tree_name="Combate Feral",
                talent_name="Carga feral",
                ranks="1/1",
                impact_note="Salto a la espalda del objetivo en felino e interrupción/inmovilización en oso.",
                is_unlocked=False,
            ),
            TalentStep(
                character_id=cid,
                level_range="31 - 32",
                tree_name="Combate Feral",
                talent_name="Instinto de nutrición",
                ranks="2/2",
                impact_note="Convierte el 70% de tu Agilidad en Poder de Sanación.",
                is_unlocked=False,
            ),
            TalentStep(
                character_id=cid,
                level_range="33 - 37",
                tree_name="Restauración",
                talent_name="Furor",
                ranks="5/5",
                impact_note="Conserva hasta 100 de energía al volver a gato y da 10 de ira al entrar en oso.",
                is_unlocked=False,
            ),
            TalentStep(
                character_id=cid,
                level_range="38 - 55",
                tree_name="Combate Feral",
                talent_name="Ruta hasta Destrozar (41 pts Feral)",
                ranks="18 pts",
                impact_note="Furia primigenia (2/2), Corazón de lo salvaje (5/5), Líder de la manada + Mejorado (3/3), Precisión primigenia (2/2), Instintos depredadores (3/3), Supervivencia (2/3) y Destrozar (1/1).",
                is_unlocked=False,
            ),
            TalentStep(
                character_id=cid,
                level_range="56 - 60",
                tree_name="Restauración",
                talent_name="Naturalista",
                ranks="5/5",
                impact_note="Aumenta todo tu daño físico un 10% y reduce 0,5 s el lanzamiento de Toque de sanación.",
                is_unlocked=False,
            ),
        ]
        session.add_all(talents)

        macros = [
            MacroEntry(
                character_id=cid,
                title="Carga Feral Dual (Gato y Oso)",
                category="Movilidad y Corte",
                macro_code="#showtooltip\n/cast [stance:1] Carga feral (oso); [stance:3] Carga feral (felino)",
                usage_note="Usa salto a la espalda en Forma felina y corte/inmovilización en Forma de oso.",
            ),
            MacroEntry(
                character_id=cid,
                title="Curación de Emergencia con Furor",
                category="Supervivencia",
                macro_code="#showtooltip Recrecimiento\n/cancelform\n/castsequence reset=6 [@player] Recrecimiento, Rejuvenecimiento",
                usage_note="Sale de forma animal y lanza Recrecimiento; segundo clic aplica Rejuvenecimiento.",
            ),
            MacroEntry(
                character_id=cid,
                title="Reinicio de Forma Felina (Powershift)",
                category="Utilidad",
                macro_code="#showtooltip Forma felina\n/cast !Forma felina",
                usage_note="Rompe ralentizaciones al instante manteniendo energía gracias a Furor.",
            ),
        ]
        session.add_all(macros)

        tasks = [
            ProgressionTask(
                character_id=cid,
                category="economy",
                difficulty_tier="facil",
                title="Comprar pechera, capa y hombreras del Mono o del Tigre en subasta",
                location="Orgrimmar / Cima del Trueno",
                reward_summary="Filtrar capas en Armadura > Tela > Espalda (nivel 22-27).",
                completed=False,
            ),
            ProgressionTask(
                character_id=cid,
                category="quest",
                difficulty_tier="medio",
                title="Aceptar Eco terrenal (Earthen Echo) y completar Abrir las fauces",
                location="Cima del Trueno -> Sentencia -> Los Humedales",
                reward_summary="Desbloquea Brazales pesados de tierra y prepara la recompensa del arma.",
                completed=False,
            ),
            ProgressionTask(
                character_id=cid,
                category="dungeon",
                difficulty_tier="grupo",
                title="Completar Sitio de Excavación: Los Humedales (Excavation Site)",
                location="Los Humedales (junto a Roca Thelgen)",
                reward_summary="Elige Martillo pesado (Heavehammer) al entregar Eco terrenal en Mulgore.",
                completed=False,
            ),
            ProgressionTask(
                character_id=cid,
                category="dungeon",
                difficulty_tier="grupo",
                title="Completar Ciudad de Dalaran (City of Dalaran) y Horado Rajacieno",
                location="Laderas de Trabalomas / Sur de Los Baldíos",
                reward_summary="Banda de oro macizo, Bastón golpeador o Hacedora de cadáveres.",
                completed=False,
            ),
        ]
        session.add_all(tasks)

        rules = [
            ServerRule(
                title="Tope de nivel 60 y 51 puntos de talento",
                category="mecanica",
                content="WoW Forever tiene tope de nivel 60 (51 puntos totales de talento). No aplicar progresión ni zonas de nivel 61-80.",
            ),
            ServerRule(
                title="Escalado de DPS de arma en Forma felina y Oso",
                category="balance",
                content="El daño de las habilidades ferales escala directamente con el DPS del arma equipada, además de Fuerza y Agilidad.",
            ),
            ServerRule(
                title="Mazmorras e ítems personalizados",
                category="mazmorra",
                content="Existen instancias exclusivas como Sitio de Excavación: Los Humedales (Excavation Site: Wetlands) y Ciudad de Dalaran (City of Dalaran), además de reliquias como Ídolo de las mareas cambiantes.",
            ),
            ServerRule(
                title="Localización en Español Latino (esMX)",
                category="mecanica",
                content="Usar siempre nombres en español latino para habilidades, talentos, macros, PNJ y objetos clásicos; incluir el nombre original entre paréntesis solo para contenido custom sin traducción.",
            ),
        ]
        session.add_all(rules)
        session.commit()