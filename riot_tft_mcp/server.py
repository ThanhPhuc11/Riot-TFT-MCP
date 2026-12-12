"""stdio MCP tools over the personal Riot TFT key."""

from __future__ import annotations

import json

from mcp.server.mcpserver import MCPServer

from riot_tft_mcp import riot
from riot_tft_mcp.summary import search_static, summarize_match

mcp = MCPServer(
    "riot-tft",
    version="0.1.1",
    instructions=(
        "Personal Teamfight Tactics lookup with a Riot API key. "
        "Identify players as Riot ID Name#TAG. "
        "platform is a shard such as vn2 or kr. "
        "Do not use live-game data to scout opponents."
    ),
)

LADDER_CAP = 25
MATCH_CAP = 10


def _dump(payload: object) -> str:
    return json.dumps(payload, ensure_ascii=False)


def _resolve(riot_id: str | None, puuid: str | None, shard: str | None) -> tuple[str, str]:
    if riot_id:
        game_name, tag = riot.parse_riot_id(riot_id)
        account = riot.account_by_riot_id(game_name, tag, shard)
        puuid = account["puuid"]
    if not puuid:
        raise riot.RiotError(0, "Pass riot_id (Name#TAG) or puuid")
    if not shard:
        shard = riot.active_region(puuid, shard)
    return puuid, riot.platform(shard)


@mcp.tool()
def tft_player(riot_id: str, platform: str | None = None) -> str:
    """Look up one TFT player by Riot ID (Name#TAG).

    platform is the shard: vn2, kr, na1, euw1, sg2, tw2, oc1, and the others
    listed in the Riot TFT routing table. Omit it to use the account active region.
    Returns puuid, summoner level, and ranked entries. Personal API key only.
    """
    puuid, shard = _resolve(riot_id, None, platform)
    game_name, tag = riot.parse_riot_id(riot_id)
    summoner = riot.summoner(puuid, shard)
    entries = riot.league_by_puuid(puuid, shard)
    return _dump(
        {
            "gameName": game_name,
            "tagLine": tag,
            "puuid": puuid,
            "platform": shard,
            "region": riot.PLATFORM_REGION[shard],
            "summonerLevel": summoner.get("summonerLevel"),
            "profileIconId": summoner.get("profileIconId"),
            "league": entries,
        }
    )


@mcp.tool()
def tft_recent_matches(
    riot_id: str | None = None,
    puuid: str | None = None,
    platform: str | None = None,
    count: int = 5,
) -> str:
    """Recent TFT games for one player, compact boards only.

    count is 1 to 10. Each row is that player's placement, traits, units, and augments,
    plus the lobby placement list. Does not return the raw match document.
    """
    count = max(1, min(int(count), MATCH_CAP))
    puuid, shard = _resolve(riot_id, puuid, platform)
    ids = riot.match_ids(puuid, shard, count)
    catalog = _catalog()
    games = []
    for match_id in ids:
        games.append(summarize_match(riot.match(match_id), catalog, focus_puuid=puuid))
    return _dump({"puuid": puuid, "platform": shard, "matches": games})


@mcp.tool()
def tft_match(match_id: str) -> str:
    """One TFT match by id (for example VN2_1234567890). All eight boards, compact."""
    catalog = _catalog()
    return _dump(summarize_match(riot.match(match_id), catalog))


@mcp.tool()
def tft_ladder(
    platform: str,
    queue: str = "RANKED_TFT",
    tier: str | None = None,
    division: str = "I",
    page: int = 1,
) -> str:
    """TFT ladder page for one platform.

    queue is RANKED_TFT, RANKED_TFT_DOUBLE_UP, or RANKED_TFT_TURBO.
    RANKED_TFT_TURBO returns the rated ladder top.
    tier omitted on a ranked queue returns Challenger.
    Other tiers: GRANDMASTER, MASTER, or IRON through DIAMOND with division I-IV.
    Apex and rated lists are cut to the top 25.
    """
    queue = queue.strip().upper()
    if queue not in riot.QUEUES:
        raise riot.RiotError(0, f"queue must be one of {', '.join(riot.QUEUES)}")
    shard = riot.platform(platform)
    if queue == "RANKED_TFT_TURBO":
        rows = riot.rated_ladder(shard, queue)
        return _dump({"platform": shard, "queue": queue, "total": len(rows), "entries": rows[:LADDER_CAP]})
    chosen = (tier or "CHALLENGER").strip().upper()
    if chosen in riot.APEX:
        payload = riot.apex_league(shard, chosen, queue)
        entries = sorted(
            payload.get("entries") or [],
            key=lambda row: row.get("leaguePoints") or 0,
            reverse=True,
        )
        return _dump(
            {
                "platform": shard,
                "queue": payload.get("queue", queue),
                "tier": payload.get("tier", chosen),
                "name": payload.get("name"),
                "total": len(entries),
                "entries": entries[:LADDER_CAP],
            }
        )
    if chosen not in riot.TIERS:
        raise riot.RiotError(0, f"tier must be one of {', '.join(riot.APEX + riot.TIERS)}")
    division = division.strip().upper()
    if division not in riot.DIVISIONS:
        raise riot.RiotError(0, "division must be I, II, III, or IV")
    entries = riot.league_entries(shard, chosen, division, queue, max(1, int(page)))
    return _dump(
        {
            "platform": shard,
            "queue": queue,
            "tier": chosen,
            "division": division,
            "page": max(1, int(page)),
            "total": len(entries),
            "entries": entries[:LADDER_CAP],
        }
    )


@mcp.tool()
def tft_status(platform: str) -> str:
    """Teamfight Tactics platform status: incidents and maintenances."""
    payload = riot.platform_status(platform)
    return _dump(
        {
            "id": payload.get("id"),
            "name": payload.get("name"),
            "incidents": payload.get("incidents") or [],
            "maintenances": payload.get("maintenances") or [],
        }
    )


@mcp.tool()
def tft_in_game(
    riot_id: str | None = None,
    puuid: str | None = None,
    platform: str | None = None,
) -> str:
    """Whether this player is in a TFT game right now.

    Returns queue and game length only. Other players in the lobby are omitted.
    Riot policy forbids scouting opponent boards or lobby history during a game.
    """
    puuid, shard = _resolve(riot_id, puuid, platform)
    game = riot.live_game(puuid, shard)
    if not game:
        return _dump({"inGame": False, "puuid": puuid, "platform": shard})
    return _dump(
        {
            "inGame": True,
            "puuid": puuid,
            "platform": shard,
            "gameId": game.get("gameId"),
            "queueId": game.get("gameQueueConfigId"),
            "gameLengthSec": game.get("gameLength"),
            "gameStartTime": game.get("gameStartTime"),
        }
    )


@mcp.tool()
def tft_static(kind: str, name: str) -> str:
    """Search live-set Data Dragon: champion, trait, item, augment, or queue.

    name is a substring of the display name or id. At most 20 rows.
    Set TFT_LOCALE (default en_US) for another Data Dragon locale, such as vi_VN.
    """
    kind = kind.strip().lower()
    if kind not in {"champion", "trait", "item", "augment", "queue"}:
        raise riot.RiotError(0, "kind must be champion, trait, item, augment, or queue")
    return _dump(search_static(_catalog(), kind, name))


def _catalog() -> dict:
    try:
        return riot.static_catalog()
    except riot.RiotError:
        return {}


def main() -> None:
    mcp.run(transport="stdio")
