# <img src="assets/mark.png" width="48" height="48" alt=""> Riot TFT MCP

MCP server for [Teamfight Tactics](https://developer.riotgames.com/docs/tft). An agent calls a tool. The server calls the official Riot API and returns a short result.

<p>
  <a href="https://github.com/ThanhPhuc11/Riot-TFT-MCP/releases/latest"><img src="https://img.shields.io/github/v/release/ThanhPhuc11/Riot-TFT-MCP?label=release&color=orange" alt="release"></a>
  <a href="https://www.python.org/downloads/"><img src="https://img.shields.io/badge/python-%3E%3D3.11-brightgreen" alt="Python 3.11+"></a>
  <a href="https://modelcontextprotocol.io"><img src="https://img.shields.io/badge/MCP-compatible-purple" alt="MCP compatible"></a>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-blue" alt="MIT license"></a>
  <a href="https://github.com/ThanhPhuc11/Riot-TFT-MCP/actions/workflows/test.yml"><img src="https://github.com/ThanhPhuc11/Riot-TFT-MCP/actions/workflows/test.yml/badge.svg" alt="Tests"></a>
  <a href="https://developer.riotgames.com/docs/tft"><img src="https://img.shields.io/badge/Riot_API-personal_key-C8AA6E" alt="Riot API personal key"></a>
</p>

Bring your own Riot API key. A development key expires after 24 hours.

Works with any client that speaks MCP over stdio, including Claude Desktop, Cursor, and Grok.

Sources: [TFT docs](https://developer.riotgames.com/docs/tft), [API reference](https://developer.riotgames.com/apis).

## API key

1. Sign in at [developer.riotgames.com](https://developer.riotgames.com/).
2. Create a personal API key.
3. Pass it as `RIOT_API_KEY`. Do not commit it.
4. When a call returns 401 or 403, create a new key. The old development key has expired.

## Install

Python 3.11+ and [uv](https://docs.astral.sh/uv/). The current release is `v0.1.1`.

Clone into a folder you will paste into the client config. These examples use `/path/repo` for that folder and `/path/uv` for the `uv` program. Replace both with full paths. Do not use `~`. Claude does not expand it.

macOS and Linux, in bash or zsh:

```bash
git clone \
https://github.com/\
ThanhPhuc11/\
Riot-TFT-MCP.git
cd Riot-TFT-MCP
git switch --detach \
v0.1.1
uv sync
```

On Windows, open Git Bash and run the same block. In PowerShell the line break is a backtick, not `\`.

Find `uv`. A Dock or Start Menu app often cannot see the shell `PATH`, so the client needs the full program path.

```bash
# macOS or Linux
which uv
```

```bat
where.exe uv
```

The folder you pass as `--directory` must contain `pyproject.toml`.

You can start the server by hand to see that it waits:

```bash
export RIOT_API_KEY=\
RGAPI-...
uv run \
riot-tft-mcp
```

A blank terminal means it is waiting for a client. It prints nothing until one connects. Quit it with Ctrl-C before you attach a client. The client starts its own process.

## Client config

`TFT_LOCALE` picks the Data Dragon language. The default is `en_US`. A missing locale file falls back to `en_US`. `vi_VN` works when Dragon has that file.

Use the same JSON for Claude Desktop and Cursor. If the file already has `mcpServers`, add `riot-tft` inside it. Do not delete the other servers.

```json
{
  "mcpServers": {
    "riot-tft": {
      "command":
        "/path/uv",
      "args": [
        "run",
        "--directory",
        "/path/repo",
        "riot-tft-mcp"
      ],
      "env": {
        "RIOT_API_KEY":
          "RGAPI-...",
        "TFT_LOCALE":
          "en_US"
      }
    }
  }
}
```

Claude Desktop reads one file:

- macOS: `~/Library/Application Support/Claude/claude_desktop_config.json`
- Windows: `%APPDATA%\Claude\claude_desktop_config.json`
- Linux: `~/.config/Claude/claude_desktop_config.json`

Cursor reads `~/.cursor/mcp.json` for every project, or `.cursor/mcp.json` inside one project.

Grok does not read that JSON. Add the server from a shell. This writes `~/.grok/config.toml`.

```bash
grok mcp add \
riot-tft \
-e RIOT_API_KEY=RGAPI-... \
-e TFT_LOCALE=en_US \
-- /path/uv run \
--directory \
/path/repo \
riot-tft-mcp
```

The same entry by hand:

```toml
[[mcp_servers]]
name = "riot-tft"
command = "/path/uv"
args = [
  "run",
  "--directory",
  "/path/repo",
  "riot-tft-mcp",
]
env = [
  "RIOT_API_KEY=RGAPI-...",
  "TFT_LOCALE=en_US",
]
```

## Restart and check

Quit the app, then open it again. On macOS, closing the window can leave Claude running, so use Quit. For Grok, start a new session. `grok mcp list` should show `riot-tft`.

The client is ready when it lists these tools: `tft_player`, `tft_recent_matches`, `tft_match`, `tft_ladder`, `tft_status`, `tft_in_game`, `tft_static`.

A call to `tft_status` with platform `na1` is a good first check. `401` or `403` with a Riot message means the key is missing or expired. `403` and `error code: 1010` means the request never reached Riot. Use release `v0.1.1` or newer.

## What a tool returns

`tft_player` for `Player#TFT` on `vn2` looks like this. The values below are an example, not a live player.

```json
{
  "gameName": "Player",
  "tagLine": "TFT",
  "platform": "VN2",
  "region": "sea",
  "summonerLevel": 42,
  "league": [
    {
      "queueType":
        "RANKED_TFT",
      "tier": "GOLD",
      "rank": "II",
      "leaguePoints": 48,
      "wins": 20
    }
  ]
}
```

`tft_match` returns each player's board. One unit looks like this:

```json
{
  "name": "Ahri",
  "stars": 2,
  "items": [
    "Spear of Shojin"
  ]
}
```

## Tools

- `tft_player` — Riot ID `Name#TAG` to puuid, level, and rank.
- `tft_recent_matches` — last 1–10 games, and that player's board.
- `tft_match` — one match id, such as `VN2_123`, for all eight players.
- `tft_ladder` — Challenger, one tier page, or the Hyper Roll top. At most 25 rows.
- `tft_status` — incidents and maintenance for one shard.
- `tft_in_game` — whether this player is in a game.
- `tft_static` — a champion, trait, item, augment, or queue from Data Dragon.

## Routing

Leave `platform` empty and the server asks `account-v1` for the TFT region. When you pass one, use a shard from this table.

| Region | Shards |
| --- | --- |
| americas | br1, la1, la2, na1 |
| asia | jp1, kr |
| europe | eun1, euw1, me1, ru, tr1 |
| sea | oc1, sg2, tw2, vn2 |

Match requests use the region host. `vn2`, `sg2`, `tw2`, and `oc1` use `sea`.

## Out of scope

- RSO routes (`/accounts/me`, `/summoners/me`). A development key cannot call them.
- The live lobby list and the spectator encryption key. Riot's TFT policy forbids opponent scouting during a game. `tft_in_game` only says whether the queried player is in a game.
- Production keys, tournaments, and products you ship to other players. Register that product with Riot first.

A development key allows about 20 requests per second and 100 requests per 2 minutes. `tft_recent_matches` with `count=10` uses one list request and ten match requests.

## Tests

Tests mock Riot. They do not use a key. CI runs them on Python 3.11 and 3.13 for pull requests and for `main`.

```bash
uv run python -m \
unittest discover \
-s tests -q
```

## License

The code is [MIT](LICENSE). Riot's own terms still cover the API, the game data, and your key.
