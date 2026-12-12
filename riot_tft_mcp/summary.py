"""Compact match text so an agent does not eat a raw MatchDto."""

from __future__ import annotations

STYLE = {0: "none", 1: "bronze", 2: "silver", 3: "gold", 4: "prismatic"}


def _name(table: dict, key: str) -> str:
    if not key:
        return key
    row = table.get(key) or table.get(str(key))
    if isinstance(row, dict) and row.get("name"):
        return str(row["name"])
    return key


def summarize_match(payload: dict, catalog: dict | None = None, focus_puuid: str | None = None) -> dict:
    catalog = catalog or {}
    champions = catalog.get("champion", {})
    items = catalog.get("item", {})
    traits = catalog.get("trait", {})
    augments = catalog.get("augment", {})
    queues = catalog.get("queue", {})
    info = payload.get("info") or {}
    meta = payload.get("metadata") or {}
    queue_id = info.get("queue_id", info.get("queueId"))
    players = []
    for person in info.get("participants") or []:
        board = {
            "placement": person.get("placement"),
            "riotId": _riot_id(person),
            "puuid": person.get("puuid"),
            "level": person.get("level"),
            "goldLeft": person.get("gold_left"),
            "lastRound": person.get("last_round"),
            "playersEliminated": person.get("players_eliminated"),
            "damageToPlayers": person.get("total_damage_to_players"),
            "traits": [
                {
                    "name": _name(traits, trait.get("name", "")),
                    "units": trait.get("num_units"),
                    "tier": trait.get("tier_current"),
                    "style": STYLE.get(trait.get("style"), trait.get("style")),
                }
                for trait in person.get("traits") or []
                if trait.get("style")
            ],
            "units": [_unit(unit, champions, items) for unit in person.get("units") or []],
            "augments": [_name(augments, name) for name in person.get("augments") or []],
        }
        players.append(board)
    players.sort(key=lambda row: row["placement"] or 99)
    summary = {
        "matchId": meta.get("match_id"),
        "set": info.get("tft_set_number"),
        "setName": info.get("tft_set_core_name"),
        "queueId": queue_id,
        "queue": _name(queues, str(queue_id)) if queue_id is not None else None,
        "gameType": info.get("tft_game_type"),
        "version": info.get("game_version"),
        "lengthSec": info.get("game_length"),
        "playedAtMs": info.get("game_datetime"),
        "end": info.get("endOfGameResult"),
        "players": players,
    }
    if focus_puuid:
        focus = next((row for row in players if row.get("puuid") == focus_puuid), None)
        summary = {
            "matchId": summary["matchId"],
            "set": summary["set"],
            "queueId": summary["queueId"],
            "queue": summary["queue"],
            "lengthSec": summary["lengthSec"],
            "playedAtMs": summary["playedAtMs"],
            "lobby": [
                {"placement": row["placement"], "riotId": row["riotId"]} for row in players
            ],
            "player": focus,
        }
    return summary


def _riot_id(person: dict) -> str | None:
    name = person.get("riotIdGameName")
    tag = person.get("riotIdTagline")
    if name and tag:
        return f"{name}#{tag}"
    return None


def _unit(unit: dict, champions: dict, items: dict) -> dict:
    names = unit.get("itemNames") or []
    if not names:
        names = [str(item) for item in unit.get("items") or []]
    return {
        "name": _name(champions, unit.get("character_id") or unit.get("name") or ""),
        "stars": unit.get("tier"),
        "items": [_name(items, name) for name in names],
    }


def search_static(catalog: dict, kind: str, name: str | None, limit: int = 20) -> dict:
    table = catalog.get(kind)
    if not isinstance(table, dict):
        raise KeyError(kind)
    rows = []
    needle = (name or "").casefold()
    for key, row in table.items():
        if not isinstance(row, dict):
            continue
        label = str(row.get("name") or key)
        if needle and needle not in label.casefold() and needle not in str(key).casefold():
            continue
        item = {"id": row.get("id", key), "name": row.get("name", key)}
        for field in ("cost", "tier", "description", "queueType"):
            if field in row:
                item[field] = row[field]
        rows.append(item)
        if name and len(rows) >= limit:
            break
        if not name and len(rows) >= limit:
            break
    return {
        "version": catalog.get("version"),
        "locale": catalog.get("locale"),
        "kind": kind,
        "count": len(table),
        "shown": len(rows),
        "entries": rows,
    }
