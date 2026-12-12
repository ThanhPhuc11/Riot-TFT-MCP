# Riot TFT MCP

<img src="assets/banner.png" alt="Riot TFT MCP" width="100%">

MCP server for [Teamfight Tactics](https://developer.riotgames.com/docs/tft). An agent calls a tool. The server calls the official Riot API and returns a compact result.

Works with any client that speaks stdio MCP, including Claude Desktop, Cursor, and Grok.

Sources: [TFT docs](https://developer.riotgames.com/docs/tft), [API reference](https://developer.riotgames.com/apis).

## API key

1. Sign in at [developer.riotgames.com](https://developer.riotgames.com/).
2. Create a personal API key. A development key expires after 24 hours.
3. Pass the key as `RIOT_API_KEY`. Do not commit it.

## Install

Python 3.11+ and [uv](https://docs.astral.sh/uv/).

```bash
git clone https://github.com/ThanhPhuc11/Riot-TFT-MCP.git
cd Riot-TFT-MCP
uv sync
RIOT_API_KEY=RGAPI-... uv run riot-tft-mcp
```

The process speaks stdio and stays quiet while it waits.

## Client config

Point `--directory` at the clone. Replace the key.

```json
{
  "mcpServers": {
    "riot-tft": {
      "command": "uv",
      "args": ["run", "--directory", "/path/to/Riot-TFT-MCP", "riot-tft-mcp"],
      "env": {
        "RIOT_API_KEY": "RGAPI-...",
        "TFT_LOCALE": "en_US"
      }
    }
  }
}
```

`TFT_LOCALE` selects the Data Dragon locale. The default is `en_US`. A missing locale file falls back to `en_US`. `vi_VN` is valid when that Dragon file exists.

## Tools

| Tool | What it returns |
| --- | --- |
| `tft_player` | Riot ID `Name#TAG` to puuid, level, and rank |
| `tft_recent_matches` | Last 1–10 games, that player's board |
| `tft_match` | One match such as `VN2_...`, all eight players |
| `tft_ladder` | Challenger, a tier page, or the Hyper Roll top. At most 25 rows |
| `tft_status` | Incidents and maintenance for one shard |
| `tft_in_game` | Whether this player is in a game |
| `tft_static` | Champions, traits, items, augments, or queues from Data Dragon |

`platform` is the shard: `vn2`, `kr`, `na1`, `euw1`, `eun1`, `jp1`, `br1`, `la1`, `la2`, `oc1`, `tr1`, `ru`, `me1`, `sg2`, `tw2`. Leave it empty and the server asks `account-v1` for the TFT active region.

Match traffic uses the regional host: `americas`, `asia`, `europe`, or `sea`. `vn2`, `sg2`, `tw2`, and `oc1` use `sea`.

## Out of scope

- RSO routes (`/accounts/me`, `/summoners/me`). A development key cannot call them.
- The live lobby roster and the spectator encryption key. Riot's TFT policy forbids opponent scouting and advice based on the current game. `tft_in_game` reports only whether the queried player is in a game.
- Production keys, tournaments, and monetized products. Register a product with Riot before you ship one to other players.

A development key allows about 20 requests per second and 100 requests per 2 minutes. `tft_recent_matches` with `count=10` costs one id-list request plus ten match requests.
