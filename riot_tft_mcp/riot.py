"""Thin client for the documented TFT and account endpoints."""

from __future__ import annotations

import json
import os
import time
import urllib.error
import urllib.parse
import urllib.request

# Platform shards from the TFT docs (2026). Match routing from tft-match-v1.
PLATFORM_REGION = {
    "BR1": "americas",
    "LA1": "americas",
    "LA2": "americas",
    "NA1": "americas",
    "KR": "asia",
    "JP1": "asia",
    "EUN1": "europe",
    "EUW1": "europe",
    "ME1": "europe",
    "RU": "europe",
    "TR1": "europe",
    "OC1": "sea",
    "SG2": "sea",
    "TW2": "sea",
    "VN2": "sea",
}

# account-v1 has americas, asia, europe only. SEA uses the nearest cluster.
ACCOUNT_CLUSTER = {
    "americas": "americas",
    "europe": "europe",
    "asia": "asia",
    "sea": "asia",
}

QUEUES = ("RANKED_TFT", "RANKED_TFT_DOUBLE_UP", "RANKED_TFT_TURBO")
TIERS = ("IRON", "BRONZE", "SILVER", "GOLD", "PLATINUM", "EMERALD", "DIAMOND")
APEX = ("CHALLENGER", "GRANDMASTER", "MASTER")
DIVISIONS = ("I", "II", "III", "IV")

DDRAGON = "https://ddragon.leagueoflegends.com"
# Cloudflare answers the default Python urllib agent with 403 error 1010.
USER_AGENT = "riot-tft-mcp/0.1.1"


class RiotError(Exception):
    def __init__(self, status: int, message: str):
        super().__init__(f"Riot API {status}: {message}")
        self.status = status


def api_key() -> str:
    key = os.environ.get("RIOT_API_KEY", "").strip()
    if not key:
        raise RiotError(0, "Set RIOT_API_KEY to a personal key from developer.riotgames.com")
    return key


def platform(value: str) -> str:
    name = value.strip().upper()
    if name not in PLATFORM_REGION:
        known = ", ".join(sorted(PLATFORM_REGION))
        raise RiotError(0, f"Unknown platform {value!r}. Use one of: {known}")
    return name


def parse_riot_id(riot_id: str) -> tuple[str, str]:
    game_name, sep, tag = riot_id.strip().rpartition("#")
    if not sep or not game_name or not tag:
        raise RiotError(0, "Riot ID must look like Name#TAG")
    return game_name, tag


def match_platform(match_id: str) -> str:
    shard, sep, _game = match_id.partition("_")
    if not sep:
        raise RiotError(0, "match_id must look like VN2_1234567890")
    return platform(shard)


def _account_cluster(shard: str | None) -> str:
    if not shard:
        return "asia"
    return ACCOUNT_CLUSTER[PLATFORM_REGION[platform(shard)]]


def _headers(with_key: bool) -> dict[str, str]:
    headers = {"User-Agent": USER_AGENT}
    if with_key:
        headers["X-Riot-Token"] = api_key()
    return headers


def _get(url: str, params: dict | None = None) -> object:
    if params:
        query = urllib.parse.urlencode({k: v for k, v in params.items() if v is not None})
        url = f"{url}?{query}"
    request = urllib.request.Request(url, headers=_headers(True))
    for attempt in range(2):
        try:
            with urllib.request.urlopen(request, timeout=20) as response:
                return json.load(response)
        except urllib.error.HTTPError as error:
            body = error.read().decode("utf-8", "replace")[:300]
            if error.code == 429 and attempt == 0:
                time.sleep(float(error.headers.get("Retry-After") or 1))
                continue
            if error.code == 404:
                raise RiotError(404, "not found") from error
            raise RiotError(error.code, body or error.reason) from error
        except urllib.error.URLError as error:
            raise RiotError(0, str(error.reason)) from error
    raise RiotError(429, "rate limit")


def _public_get(url: str) -> object:
    request = urllib.request.Request(url, headers=_headers(False))
    try:
        with urllib.request.urlopen(request, timeout=20) as response:
            return json.load(response)
    except urllib.error.HTTPError as error:
        raise RiotError(error.code, f"Data Dragon {url}") from error
    except urllib.error.URLError as error:
        raise RiotError(0, str(error.reason)) from error


def _path(part: str) -> str:
    return urllib.parse.quote(part, safe="")


def account_by_riot_id(game_name: str, tag_line: str, shard: str | None = None) -> dict:
    cluster = _account_cluster(shard)
    url = (
        f"https://{cluster}.api.riotgames.com/riot/account/v1/accounts/by-riot-id/"
        f"{_path(game_name)}/{_path(tag_line)}"
    )
    return _get(url)  # type: ignore[return-value]


def account_by_puuid(puuid: str, shard: str | None = None) -> dict:
    cluster = _account_cluster(shard)
    url = f"https://{cluster}.api.riotgames.com/riot/account/v1/accounts/by-puuid/{_path(puuid)}"
    return _get(url)  # type: ignore[return-value]


def active_region(puuid: str, shard: str | None = None) -> str:
    cluster = _account_cluster(shard)
    url = (
        f"https://{cluster}.api.riotgames.com/riot/account/v1/region/by-game/tft/by-puuid/"
        f"{_path(puuid)}"
    )
    payload = _get(url)
    region = str(payload.get("region", "")).upper()  # type: ignore[union-attr]
    return platform(region)


def summoner(puuid: str, shard: str) -> dict:
    shard = platform(shard)
    url = f"https://{shard.lower()}.api.riotgames.com/tft/summoner/v1/summoners/by-puuid/{_path(puuid)}"
    return _get(url)  # type: ignore[return-value]


def league_by_puuid(puuid: str, shard: str) -> list:
    shard = platform(shard)
    url = f"https://{shard.lower()}.api.riotgames.com/tft/league/v1/by-puuid/{_path(puuid)}"
    return _get(url)  # type: ignore[return-value]


def match_ids(puuid: str, shard: str, count: int, start: int = 0) -> list[str]:
    region = PLATFORM_REGION[platform(shard)]
    url = f"https://{region}.api.riotgames.com/tft/match/v1/matches/by-puuid/{_path(puuid)}/ids"
    return _get(url, {"start": start, "count": count})  # type: ignore[return-value]


def match(match_id: str) -> dict:
    shard = match_platform(match_id)
    region = PLATFORM_REGION[shard]
    url = f"https://{region}.api.riotgames.com/tft/match/v1/matches/{_path(match_id)}"
    return _get(url)  # type: ignore[return-value]


def apex_league(shard: str, tier: str, queue: str) -> dict:
    path = {"CHALLENGER": "challenger", "GRANDMASTER": "grandmaster", "MASTER": "master"}[tier]
    url = f"https://{platform(shard).lower()}.api.riotgames.com/tft/league/v1/{path}"
    return _get(url, {"queue": queue})  # type: ignore[return-value]


def league_entries(shard: str, tier: str, division: str, queue: str, page: int) -> list:
    url = (
        f"https://{platform(shard).lower()}.api.riotgames.com/tft/league/v1/entries/"
        f"{_path(tier)}/{_path(division)}"
    )
    return _get(url, {"queue": queue, "page": page})  # type: ignore[return-value]


def rated_ladder(shard: str, queue: str) -> list:
    url = (
        f"https://{platform(shard).lower()}.api.riotgames.com/tft/league/v1/rated-ladders/"
        f"{_path(queue)}/top"
    )
    return _get(url)  # type: ignore[return-value]


def platform_status(shard: str) -> dict:
    url = f"https://{platform(shard).lower()}.api.riotgames.com/tft/status/v1/platform-data"
    return _get(url)  # type: ignore[return-value]


def live_game(puuid: str, shard: str) -> dict | None:
    """Own-game presence only. 404 means the player is not in a game."""
    url = (
        f"https://{platform(shard).lower()}.api.riotgames.com"
        f"/lol/spectator/tft/v5/active-games/by-puuid/{_path(puuid)}"
    )
    try:
        payload = _get(url)
    except RiotError as error:
        if error.status == 404:
            return None
        raise
    return payload  # type: ignore[return-value]


_static_cache: dict[str, dict] = {}


def static_catalog(locale: str | None = None) -> dict:
    locale = locale or os.environ.get("TFT_LOCALE", "en_US")
    if locale in _static_cache:
        return _static_cache[locale]
    versions = _public_get(f"{DDRAGON}/api/versions.json")
    version = versions[0]  # type: ignore[index]
    catalog: dict[str, dict] = {"version": version, "locale": locale}
    for kind, filename in (
        ("champion", "tft-champion.json"),
        ("trait", "tft-trait.json"),
        ("item", "tft-item.json"),
        ("augment", "tft-augments.json"),
        ("queue", "tft-queues.json"),
    ):
        url = f"{DDRAGON}/cdn/{version}/data/{locale}/{filename}"
        try:
            payload = _public_get(url)
        except RiotError:
            if locale != "en_US":
                url = f"{DDRAGON}/cdn/{version}/data/en_US/{filename}"
                payload = _public_get(url)
            else:
                raise
        catalog[kind] = payload.get("data", {})  # type: ignore[union-attr]
    _static_cache[locale] = catalog
    return catalog
