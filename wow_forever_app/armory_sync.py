import os
import re
import unicodedata
from urllib.parse import unquote, urlparse
import httpx
import reflex as rx
from sqlmodel import delete, select
from wow_forever_app.models import GearItem, ServerRule, TalentStep

SLOT_MAP = {
    "HEAD": "Cabeza",
    "NECK": "Cuello",
    "SHOULDER": "Hombros",
    "BACK": "Espalda",
    "CHEST": "Pecho",
    "WRIST": "Muñecas",
    "HANDS": "Manos",
    "WAIST": "Cintura",
    "LEGS": "Piernas",
    "FEET": "Pies",
    "FINGER_1": "Anillo 1",
    "FINGER_2": "Anillo 2",
    "TRINKET_1": "Abalorio 1",
    "TRINKET_2": "Abalorio 2",
    "MAIN_HAND": "Mano principal",
    "OFF_HAND": "Mano secundaria",
    "RANGED": "Ídolo / Reliquia / A distancia",
}

VALID_QUALITIES = {"common", "uncommon", "rare", "epic", "legendary", "heirloom"}

FLAVOR_TO_NAMESPACE_PREFIX = {
    "forever": "profile-classic1x",
    "classic": "profile-classic",
    "worldsoul": "profile",
}

VALID_REGIONS = {"us", "eu", "kr", "tw"}


def _slugify_realm(realm_name: str) -> str:
    normalized = unicodedata.normalize("NFKD", realm_name.strip().lower())
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_text = ascii_text.replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def parse_armory_target(
    armory_url_or_realm: str,
    character_name: str = "",
    default_region: str = "us",
) -> tuple[str, str, str, str]:
    """Extrae (region, realm_slug, character_slug, namespace_prefix) usando urlparse."""
    raw = armory_url_or_realm.strip()
    lower_raw = raw.lower()

    if "://" in raw or "blizzard.com" in lower_raw:
        parsed = urlparse(raw if "://" in raw else f"https://{raw}")
        segments = [unquote(seg).strip() for seg in parsed.path.split("/") if seg.strip()]
        lower_segments = [seg.lower() for seg in segments]

        if "character" not in lower_segments:
            raise ValueError(
                "La URL pegada no apunta a un personaje. Debe terminar en /character/<reino>/<personaje>."
            )

        char_idx = lower_segments.index("character")
        after_char = segments[char_idx + 1 :]
        before_char = lower_segments[:char_idx]

        # Soporta tanto /forever/us/armory/character/<reino>/<pj> como /character/us/<reino>/<pj>
        if len(after_char) >= 3 and after_char[0].lower() in VALID_REGIONS:
            region = after_char[0].lower()
            realm_raw = after_char[1]
            char_raw = after_char[2]
        elif len(after_char) >= 2:
            region = next(
                (seg for seg in before_char if seg in VALID_REGIONS),
                default_region.strip().lower() or "us",
            )
            realm_raw = after_char[0]
            char_raw = after_char[1]
        else:
            raise ValueError(
                "Falta el reino o el nombre del personaje al final de la URL (/character/<reino>/<personaje>)."
            )

        flavor = next(
            (seg for seg in before_char if seg in FLAVOR_TO_NAMESPACE_PREFIX),
            "forever",
        )
        ns_prefix = FLAVOR_TO_NAMESPACE_PREFIX[flavor]
        return region, _slugify_realm(realm_raw), char_raw.lower(), ns_prefix

    # Entrada manual: reino en primer campo y nombre en segundo campo
    region = default_region.strip().lower() or "us"
    realm_slug = _slugify_realm(raw)
    char_slug = character_name.strip().lower()
    return region, realm_slug, char_slug, "profile-classic1x"


def _get_blizzard_token(client: httpx.Client, client_id: str, client_secret: str) -> str:
    resp = client.post(
        "https://oauth.battle.net/token",
        data={"grant_type": "client_credentials"},
        auth=(client_id, client_secret),
    )
    resp.raise_for_status()
    return resp.json()["access_token"]


def fetch_blizzard_armory_data(
    armory_url_or_realm: str,
    character_name: str = "",
    region: str = "us",
    locale: str = "es_ES",
) -> dict:
    """Descarga equipo, conjuntos activos y talentos desde la API oficial de Blizzard."""
    client_id = os.getenv("BLIZZARD_CLIENT_ID", "").strip()
    client_secret = os.getenv("BLIZZARD_CLIENT_SECRET", "").strip()
    if not client_id or not client_secret:
        raise ValueError(
            "Faltan BLIZZARD_CLIENT_ID o BLIZZARD_CLIENT_SECRET en las variables de entorno."
        )

    reg, realm_slug, char_slug, primary_ns = parse_armory_target(
        armory_url_or_realm, character_name, region
    )
    if not realm_slug or not char_slug:
        raise ValueError(
            "Pega la URL completa de la Armeria o ingresa el reino y el nombre del personaje."
        )

    base_url = f"https://{reg}.api.blizzard.com/profile/wow/character/{realm_slug}/{char_slug}"
    candidate_prefixes = list(
        dict.fromkeys([primary_ns, "profile-classic1x", "profile-classic", "profile"])
    )

    with httpx.Client(timeout=20.0) as client:
        token = _get_blizzard_token(client, client_id, client_secret)
        headers = {"Authorization": f"Bearer {token}"}

        eq_payload = None
        matched_ns = f"{primary_ns}-{reg}"

        for ns_prefix in candidate_prefixes:
            namespace = f"{ns_prefix}-{reg}"
            params = {"namespace": namespace, "locale": locale}
            eq_resp = client.get(f"{base_url}/equipment", params=params, headers=headers)
            if eq_resp.status_code == 200:
                eq_payload = eq_resp.json()
                matched_ns = namespace
                break
            if eq_resp.status_code != 404:
                eq_resp.raise_for_status()

        if eq_payload is None:
            raise ValueError(
                f"Personaje '{char_slug}' no encontrado en el reino '{realm_slug}' ({reg.upper()}). "
                "Verifica que en la URL el orden sea .../character/<reino>/<personaje>."
            )

        spec_resp = client.get(
            f"{base_url}/specializations",
            params={"namespace": matched_ns, "locale": locale},
            headers=headers,
        )
        spec_payload = spec_resp.json() if spec_resp.status_code == 200 else {}

    # 1. Procesar objetos equipados
    items: list[dict] = []
    for entry in eq_payload.get("equipped_items", []):
        slot_type = entry.get("slot", {}).get("type", "")
        if slot_type in ("SHIRT", "TABARD"):
            continue

        slot_label = SLOT_MAP.get(
            slot_type, entry.get("slot", {}).get("name", slot_type)
        )
        item_name = entry.get("name", "Objeto desconocido")
        ilvl = entry.get("level", {}).get("value", 0)
        raw_quality = entry.get("quality", {}).get("type", "uncommon").lower()
        quality = raw_quality if raw_quality in VALID_QUALITIES else "uncommon"
        set_name = entry.get("set", {}).get("item_set", {}).get("name", "")
        enchants = [
            e.get("display_string", "")
            for e in entry.get("enchantments", [])
            if e.get("display_string")
        ]

        items.append(
            {
                "slot": slot_label,
                "name": item_name,
                "item_level": int(ilvl) if isinstance(ilvl, int) else 0,
                "quality": quality,
                "set_name": set_name,
                "enchants": enchants,
            }
        )

    # 2. Procesar bonificaciones de conjuntos activos
    active_sets: list[str] = []
    for item_set in eq_payload.get("equipped_item_sets", []):
        set_title = item_set.get("item_set", {}).get("name", "")
        display_str = item_set.get("display_string", "")
        effects = [
            eff.get("display_string", "")
            for eff in item_set.get("effects", [])
            if eff.get("is_active")
        ]
        summary = display_str or set_title
        if effects:
            summary += f" -> {' | '.join(effects)}"
        if summary.strip():
            active_sets.append(summary.strip())

    # 3. Procesar talentos (soporta Classic Era specialization_groups y Retail loadouts)
    active_spec_name = ""
    selected_talents: list[dict] = []

    if "specialization_groups" in spec_payload:
        tree_summaries: list[str] = []
        for group in spec_payload.get("specialization_groups", []):
            if not group.get("is_active"):
                continue
            for tree in group.get("specializations", []):
                t_tree_name = tree.get("specialization_name", "Rama")
                spent = tree.get("spent_points", 0)
                if spent:
                    tree_summaries.append(f"{t_tree_name} ({spent})")
                for tal in tree.get("talents", []):
                    t_name = tal.get("talent", {}).get("name", "")
                    rank = tal.get("talent_rank", 1)
                    if t_name:
                        selected_talents.append(
                            {
                                "tree_name": t_tree_name,
                                "talent_name": t_name,
                                "ranks": f"Rango {rank}",
                            }
                        )
        active_spec_name = " / ".join(tree_summaries)
    else:
        active_spec_name = spec_payload.get("active_specialization", {}).get("name", "")
        for spec_entry in spec_payload.get("specializations", []):
            if spec_entry.get("specialization", {}).get("name") != active_spec_name:
                continue
            for loadout in spec_entry.get("loadouts", []):
                if not loadout.get("is_active"):
                    continue
                hero_tree = loadout.get("selected_hero_talent_tree", {}).get("name", "")
                for branch_key, branch_label in (
                    ("selected_class_talents", "Clase"),
                    ("selected_spec_talents", active_spec_name or "Especialización"),
                    ("selected_hero_talents", hero_tree or "Talentos Heroicos"),
                ):
                    for tal in loadout.get(branch_key, []):
                        t_name = tal.get("tooltip", {}).get("talent", {}).get("name", "")
                        rank = tal.get("rank", 1)
                        if t_name:
                            selected_talents.append(
                                {
                                    "tree_name": branch_label,
                                    "talent_name": t_name,
                                    "ranks": f"Rango {rank}",
                                }
                            )

    return {
        "char_slug": char_slug,
        "items": items,
        "active_sets": active_sets,
        "active_spec": active_spec_name,
        "talents": selected_talents,
    }


def sync_character_armory_to_db(
    character_id: int,
    armory_url_or_realm: str,
    character_name: str = "",
    region: str = "us",
) -> dict:
    """Actualiza GearItem, TalentStep y ServerRule en Neon."""
    data = fetch_blizzard_armory_data(
        armory_url_or_realm=armory_url_or_realm,
        character_name=character_name,
        region=region,
    )
    items = data["items"]
    active_sets = data["active_sets"]
    talents = data["talents"]

    if not items:
        raise ValueError("La Armeria devolvio 0 objetos equipados.")

    with rx.session() as session:
        session.execute(
            delete(GearItem).where(
                GearItem.character_id == character_id,
                GearItem.role_set == "primary",
            )
        )
        for it in items:
            hints = []
            if it["set_name"]:
                hints.append(f"Set: {it['set_name']}")
            if it["enchants"]:
                hints.append(", ".join(it["enchants"]))

            display_name = (
                f"{it['name']} (iLvl {it['item_level']})"
                if it["item_level"] > 0
                else it["name"]
            )

            session.add(
                GearItem(
                    character_id=character_id,
                    slot=it["slot"],
                    item_name=display_name,
                    quality=it["quality"],
                    role_set="primary",
                    audit_status="acceptable",
                    upgrade_target="",
                    source_hint=" | ".join(hints) or "Sincronizado desde Armeria Blizzard",
                )
            )

        if talents:
            session.execute(
                delete(TalentStep).where(TalentStep.character_id == character_id)
            )
            spec_note = data["active_spec"] or "Armeria Blizzard"
            for idx, tal in enumerate(talents, start=1):
                session.add(
                    TalentStep(
                        character_id=character_id,
                        level_range=f"Punto {idx}",
                        tree_name=tal["tree_name"],
                        talent_name=tal["talent_name"],
                        ranks=tal["ranks"],
                        impact_note=f"Build activa ({spec_note})",
                        is_unlocked=True,
                    )
                )

        context_parts = []
        if active_sets:
            context_parts.append("Sets activos: " + "; ".join(active_sets))
        if data["active_spec"]:
            context_parts.append(f"Distribución de talentos: {data['active_spec']}")

        if context_parts:
            rule_title = f"Sincronizacion Armeria ({data['char_slug']})"
            existing = session.exec(
                select(ServerRule).where(ServerRule.title == rule_title)
            ).first()
            full_content = " | ".join(context_parts)
            if existing:
                existing.content = full_content
                existing.active = True
                session.add(existing)
            else:
                session.add(
                    ServerRule(
                        title=rule_title,
                        category="mecanica",
                        content=full_content,
                        active=True,
                    )
                )

        session.commit()

    return {
        "items_count": len(items),
        "sets_count": len(active_sets),
        "talents_count": len(talents),
    }