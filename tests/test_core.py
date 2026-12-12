import unittest

from riot_tft_mcp.riot import PLATFORM_REGION, _headers, match_platform, parse_riot_id, platform
from riot_tft_mcp.riot import RiotError
from riot_tft_mcp.summary import search_static, summarize_match


MATCH = {
    "metadata": {"match_id": "VN2_7", "participants": ["p1", "p2"]},
    "info": {
        "queue_id": 1100,
        "tft_set_number": 16,
        "tft_set_core_name": "TFTSet16",
        "game_length": 1800.5,
        "game_datetime": 1700000000000,
        "participants": [
            {
                "puuid": "p2",
                "placement": 2,
                "riotIdGameName": "Bee",
                "riotIdTagline": "VN",
                "level": 8,
                "traits": [{"name": "TFT16_Slayer", "num_units": 2, "style": 0, "tier_current": 0}],
                "units": [],
            },
            {
                "puuid": "p1",
                "placement": 1,
                "riotIdGameName": "Ant",
                "riotIdTagline": "VN",
                "level": 9,
                "gold_left": 4,
                "augments": ["TFT16_Augment_Pandora"],
                "traits": [
                    {"name": "TFT16_Slayer", "num_units": 4, "style": 3, "tier_current": 2, "tier_total": 3}
                ],
                "units": [
                    {
                        "character_id": "TFT16_Ahri",
                        "tier": 2,
                        "itemNames": ["TFT_Item_SpearOfShojin"],
                    }
                ],
            },
        ],
    },
}

CATALOG = {
    "champion": {"TFT16_Ahri": {"id": "TFT16_Ahri", "name": "Ahri"}},
    "item": {"TFT_Item_SpearOfShojin": {"id": "TFT_Item_SpearOfShojin", "name": "Spear of Shojin"}},
    "trait": {"TFT16_Slayer": {"id": "TFT16_Slayer", "name": "Slayer"}},
    "augment": {"TFT16_Augment_Pandora": {"id": "TFT16_Augment_Pandora", "name": "Pandora's Items"}},
    "queue": {"1100": {"id": "1100", "name": "RANKED"}},
}


class RoutingTest(unittest.TestCase):
    def test_parse_riot_id(self):
        self.assertEqual(parse_riot_id("Hide on bush#KR1"), ("Hide on bush", "KR1"))

    def test_parse_riot_id_rejects_bare_name(self):
        with self.assertRaises(RiotError):
            parse_riot_id("onlyname")

    def test_cloudflare_user_agent(self):
        headers = _headers(False)
        self.assertIn("riot-tft-mcp", headers["User-Agent"])
        self.assertNotIn("X-Riot-Token", headers)

    def test_sea_and_me(self):
        self.assertEqual(PLATFORM_REGION[platform("vn2")], "sea")
        self.assertEqual(PLATFORM_REGION[platform("me1")], "europe")
        self.assertEqual(match_platform("KR_99"), "KR")


class SummaryTest(unittest.TestCase):
    def test_focus_player(self):
        summary = summarize_match(MATCH, CATALOG, focus_puuid="p1")
        self.assertEqual(summary["queue"], "RANKED")
        self.assertEqual(summary["lobby"][0]["riotId"], "Ant#VN")
        player = summary["player"]
        self.assertEqual(player["placement"], 1)
        self.assertEqual(player["traits"][0]["name"], "Slayer")
        self.assertEqual(player["traits"][0]["style"], "gold")
        self.assertEqual(player["units"][0]["name"], "Ahri")
        self.assertEqual(player["units"][0]["items"], ["Spear of Shojin"])
        self.assertEqual(player["augments"], ["Pandora's Items"])

    def test_inactive_trait_dropped(self):
        summary = summarize_match(MATCH, CATALOG)
        second = summary["players"][1]
        self.assertEqual(second["placement"], 2)
        self.assertEqual(second["traits"], [])

    def test_static_search_caps(self):
        found = search_static(CATALOG, "champion", "ahr")
        self.assertEqual(found["entries"][0]["name"], "Ahri")


if __name__ == "__main__":
    unittest.main()
