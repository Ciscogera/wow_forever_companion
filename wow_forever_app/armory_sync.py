import os
import re
import unicodedata
from urllib.parse import unquote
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
    "RANGED": "A distancia / Reliquia",
}


def _slugify_realm(realm_name: str) -> str:
    normalized = unicodedata.normalize("NFKD", realm_name.strip().lower())
    ascii_text = normalized.encode("ascii", "ignore").decode("ascii")
    ascii_text = ascii_text.replace("'", "")
    return re.sub(r"[^a-z0-9]+", "-", ascii_text).strip("-")


def parse_armory_target(
    armory_url_or_realm: str,
    character_name: str = "",
    default_region: str = "us",
) -> tuple[str, str, str]:
    """Extrae (region, realm_slug, character_slug) desde una URL de Armeria o desde reino + nombre."""
    raw = armory_url_or_realm.strip()
    match = re.search(
        r"/character/([a-z]{2})/([^/]+)/([^/?#]+)",
        raw,
        flags=re.IGNORECASE,
    )
    if match:
        region = match.group(1).lower()
        realm_slug = _slugify_realm(unquote(match.group(2)))
        char_slug = unquote(match.group(3)).strip().lower()
        return region, realm_slug, char_slug

    region = default_region.strip().lower() or "us"
    realm_slug = _slugify_realm(raw)
    char_slug = character_name.strip().lower()
    return region, realm_slug, char_slug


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

    reg, realm_slug, char_slug = parse_armory_target(
        armory_url_or_realm, character_name, region
    )
    if not realm_slug or not char_slug:
        raise ValueError(
            "Pega la URL completa de la Armeria o ingresa el reino y el nombre del personaje."
        )

    base_url = f"https://{reg}.api.blizzard.com/profile/wow/character/{realm_slug}/{char_slug}"
    params = {"namespace": f"profile-{reg}", "locale": locale}

    with httpx.Client(timeout=20.0) as client:
        token = _get_blizzard_token(client, client_id, client_secret)
        headers = {"Authorization": f"Bearer {token}"}

        eq_resp = client.get(f"{base_url}/equipment", params=params, headers=headers)
        if eq_resp.status_code == 404:
            raise ValueError(
                f"Personaje '{char_slug}' no encontrado en el reino '{realm_slug}' ({reg.upper()})."
            )
        eq_resp.raise_for_status()
        eq_payload = eq_resp.json()

        spec_resp = client.get(
            f"{base_url}/specializations", params=params, headers=headers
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
        quality = entry.get("quality", {}).get("name", "")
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

    # 3. Procesar especializacion y talentos activos
    active_spec_name = spec_payload.get("active_specialization", {}).get("name", "")
    hero_tree_name = ""
    loadout_code = ""
    selected_talents: list[dict] = []

    for spec_entry in spec_payload.get("specializations", []):
        if spec_entry.get("specialization", {}).get("name") != active_spec_name:
            continue
        for loadout in spec_entry.get("loadouts", []):
            if not loadout.get("is_active"):
                continue
            loadout_code = loadout.get("talent_loadout_code", "")
            hero_tree_name = loadout.get("selected_hero_talent_tree", {}).get(
                "name", ""
            )
            for branch_key, branch_label in (
                ("selected_class_talents", "Clase"),
                ("selected_spec_talents", "Especializacion"),
                ("selected_hero_talents", "Heroe"),
            ):
                for tal in loadout.get(branch_key, []):
                    t_name = tal.get("tooltip", {}).get("talent", {}).get("name", "")
                    rank = tal.get("rank", 1)
                    if t_name:
                        selected_talents.append(
                            {
                                "branch": branch_label,
                                "name": t_name,
                                "rank": rank,
                            }
                        )

    return {
        "char_slug": char_slug,
        "items": items,
        "active_sets": active_sets,
        "active_spec": active_spec_name,
        "hero_tree": hero_tree_name,
        "loadout_code": loadout_code,
        "talents": selected_talents,
    }


def sync_character_armory_to_db(
    character_id: int,
    armory_url_or_realm: str,
    character_name: str = "",
    region: str = "us",
) -> dict:
    """Actualiza GearItem, TalentStep y reglas de sets en Neon."""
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
        # Actualizar piezas principales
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
            if it["quality"]:
                hints.append(it["quality"])

            gear_kwargs = {
                "character_id": character_id,
                "slot": it["slot"],
                "role_set": "primary",
                "audit_status": "acceptable",
                "upgrade_target": "",
                "source_hint": " | ".join(hints) or "Armeria Blizzard",
            }
            if "item_name" in GearItem.model_fields:
                gear_kwargs["item_name"] = it["name"]
            elif "name" in GearItem.model_fields:
                gear_kwargs["name"] = it["name"]

            if "item_level" in GearItem.model_fields:
                gear_kwargs["item_level"] = it["item_level"]

            session.add(GearItem(**gear_kwargs))

        # Actualizar talentos si la API devolvio nodos activos
        if talents:
            session.execute(
                delete(TalentStep).where(TalentStep.character_id == character_id)
            )
            for idx, tal in enumerate(talents, start=1):
                tal_kwargs = {"character_id": character_id}
                label = f"[{tal['branch']}] {tal['name']} (Rango {tal['rank']})"
                if "talent_name" in TalentStep.model_fields:
                    tal_kwargs["talent_name"] = label
                elif "name" in TalentStep.model_fields:
                    tal_kwargs["name"] = label
                elif "title" in TalentStep.model_fields:
                    tal_kwargs["title"] = label

                if "step_order" in TalentStep.model_fields:
                    tal_kwargs["step_order"] = idx
                if "is_unlocked" in TalentStep.model_fields:
                    tal_kwargs["is_unlocked"] = True
                if "notes" in TalentStep.model_fields:
                    tal_kwargs["notes"] = data["active_spec"]

                session.add(TalentStep(**tal_kwargs))

        # Guardar resumen de sets y talentos como regla de contexto para Gemini
        context_parts = []
        if active_sets:
            context_parts.append("Sets activos: " + "; ".join(active_sets))
        if data["active_spec"]:
            spec_info = f"Especializacion activa: {data['active_spec']}"
            if data["hero_tree"]:
                spec_info += f" ({data['hero_tree']})"
            context_parts.append(spec_info)

        if context_parts:
            rule_title = f"Sincronizacion Armeria ({data['char_slug']})"
            existing = session.exec(
                select(ServerRule).where(ServerRule.title == rule_title)
            ).first()
            full_desc = " | ".join(context_parts)
            if existing:
                existing.description = full_desc
                session.add(existing)
            else:
                r_kwargs = {"title": rule_title, "description": full_desc}
                if "category" in ServerRule.model_fields:
                    r_kwargs["category"] = "Armeria"
                if "active" in ServerRule.model_fields:
                    r_kwargs["active"] = True
                session.add(ServerRule(**r_kwargs))

        session.commit()

    return {
        "items_count": len(items),
        "sets_count": len(active_sets),
        "talents_count": len(talents),
    }