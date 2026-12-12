# Riot TFT MCP

Personal MCP server for Teamfight Tactics. The agent calls a tool. The server calls the Riot API with your personal key.

MCP server cá nhân cho Teamfight Tactics. Agent gọi tool. Server gọi Riot API bằng personal key của bạn.

Sources / Nguồn: [TFT docs](https://developer.riotgames.com/docs/tft), [API reference](https://developer.riotgames.com/apis).

## Key

1. Sign in at [developer.riotgames.com](https://developer.riotgames.com/).
2. Create a personal API key. A development key expires after 24 hours.
3. Do not commit the key. Do not put the key in code.

1. Đăng nhập [developer.riotgames.com](https://developer.riotgames.com/).
2. Tạo personal API key. Key dev hết hạn sau 24 giờ.
3. Không commit key. Không nhét key vào code.

## Install / Cài

Python 3.11+ and [uv](https://docs.astral.sh/uv/).

Python 3.11+ và [uv](https://docs.astral.sh/uv/).

```bash
cd /Users/phucmt/Desktop/AI/Riot-TFT-MCP
uv sync
```

Smoke run. The process speaks stdio and stays quiet while it waits.

Chạy thử. Process nói stdio và im khi chờ.

```bash
RIOT_API_KEY=RGAPI-... uv run riot-tft-mcp
```

## Agent config / Gắn vào agent

Claude Desktop, Cursor, or Grok. Change the path and the key.

Claude Desktop, Cursor, hoặc Grok. Đổi đường dẫn và key.

```json
{
  "mcpServers": {
    "riot-tft": {
      "command": "uv",
      "args": [
        "run",
        "--directory",
        "/Users/phucmt/Desktop/AI/Riot-TFT-MCP",
        "riot-tft-mcp"
      ],
      "env": {
        "RIOT_API_KEY": "RGAPI-...",
        "TFT_LOCALE": "vi_VN"
      }
    }
  }
}
```

`TFT_LOCALE` is the Data Dragon locale. The default is `en_US`. A missing locale file falls back to `en_US`.

`TFT_LOCALE` là locale Data Dragon. Mặc định `en_US`. File locale thiếu thì server dùng `en_US`.

## Tools

| Tool | English | Tiếng Việt |
| --- | --- | --- |
| `tft_player` | Riot ID `Name#TAG` to puuid, level, and rank | Riot ID `Name#TAG` ra puuid, level, rank |
| `tft_recent_matches` | Last 1–10 games, that player's board | 1–10 trận gần nhất, board của người đó |
| `tft_match` | One match `VN2_...`, all 8 players | Một trận `VN2_...`, cả 8 người |
| `tft_ladder` | Challenger, tier, or Hyper Roll top, at most 25 rows | Challenger, tier, hoặc Hyper Roll, tối đa 25 dòng |
| `tft_status` | Incidents and maintenance for the shard | Sự cố và bảo trì của shard |
| `tft_in_game` | Whether this player is in a game | Người này có đang trong trận không |
| `tft_static` | Search champions, traits, items, augments, queues | Tìm tướng, tộc, item, augment, queue |

`platform` is the shard: `vn2`, `kr`, `na1`, `euw1`, `eun1`, `jp1`, `br1`, `la1`, `la2`, `oc1`, `tr1`, `ru`, `me1`, `sg2`, `tw2`. Leave it empty and the server calls `account-v1` for the TFT active region.

`platform` là shard: `vn2`, `kr`, `na1`, `euw1`, `eun1`, `jp1`, `br1`, `la1`, `la2`, `oc1`, `tr1`, `ru`, `me1`, `sg2`, `tw2`. Bỏ trống thì server gọi `account-v1` active region cho TFT.

Match routing uses `americas`, `asia`, `europe`, and `sea`. VN2, SG2, TW2, and OC1 use `sea`.

Match đi theo cụm `americas`, `asia`, `europe`, `sea`. VN2, SG2, TW2, OC1 thuộc `sea`.

## Not included / Không có

- RSO endpoints (`/accounts/me`, `/summoners/me`). A personal key cannot call them.
- The live lobby list and the spectator encryption key. TFT policy forbids scouting opponents and advice based on the current game.
- Production keys, tournaments, and monetization.

- Endpoint RSO (`/accounts/me`, `/summoners/me`). Personal key không gọi được.
- Danh sách người trong lobby live và encryption key spectator. Policy TFT cấm soi đối thủ và gợi ý theo trận đang chơi.
- Production key, tournament, monetization.

A personal key allows about 20 requests per second and 100 requests per 2 minutes. `tft_recent_matches` with `count=10` costs 1 list request plus 10 match requests.

Personal key: khoảng 20 request/giây và 100 request/2 phút. `tft_recent_matches` với `count=10` tốn 1 request danh sách cộng 10 request trận.
