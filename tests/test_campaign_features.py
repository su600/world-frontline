"""Regression tests for campaign settings, continent maps and end-game summary.

Run: python3 -m unittest discover -s tests -p 'test_campaign_features.py' -v
Uses Chromium mobile emulation via Python Playwright. Not a substitute for
installation and play-testing on a physical Android device.
"""
import os
import shutil
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright


GAME = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


class CampaignFeatureTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        executable = os.environ.get("CHROME_EXECUTABLE") or shutil.which("google-chrome")
        options = {"args": ["--no-sandbox"]}
        if executable:
            options["executable_path"] = executable
        cls.browser = cls.playwright.chromium.launch(**options)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def new_page(self, width=844, height=390, touch=False):
        context = self.browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=touch,
            has_touch=touch,
            device_scale_factor=1,
        )
        self.addCleanup(context.close)
        page = context.new_page()
        page.goto(GAME)
        page.evaluate("localStorage.clear()")
        page.reload()
        return page

    @staticmethod
    def start_setup(page, map_id=None, players=None, moves=None, difficulty=None):
        page.locator("#start").click()
        if map_id:
            page.select_option("#setup-map", map_id)
        if players is not None:
            page.select_option("#num", str(players))
        if moves is not None:
            page.select_option("#setup-moves", str(moves))
        if difficulty is not None:
            page.select_option("#setup-difficulty", difficulty)
        page.locator("#panel .modal-actions button", has_text="开始战役").click()

    def test_last_new_campaign_settings_and_continent_map_continue(self):
        page = self.new_page()
        page.locator("#start").click()
        self.assertEqual(page.locator("#setup-map").input_value(), "world")
        self.assertEqual(page.locator("#num").input_value(), "3")
        self.assertEqual(page.locator("#setup-moves").input_value(), "1")
        self.assertEqual(page.locator("#setup-difficulty").input_value(), "standard")
        self.assertEqual(page.locator("#setup-bonus").input_value(), "on")
        # Small maps limit the number of factions and disable continent rewards.
        page.select_option("#setup-map", "oceania")
        self.assertEqual(page.locator("#num option").all_text_contents(), ["2", "3", "4", "5"])
        self.assertTrue(page.locator("#setup-bonus").is_disabled())
        page.select_option("#setup-map", "asia")
        page.select_option("#num", "6")
        page.select_option("#setup-moves", "3")
        page.select_option("#setup-difficulty", "hard")
        page.locator("#panel .modal-actions button", has_text="开始战役").click()
        game = page.evaluate("""() => ({
            map:G.mapId, active:activeMapId, territories:T.length, players:G.players.length,
            moves:G.moveLimit, difficulty:G.difficulty, bonus:G.continentBonusEnabled,
            troops:G.players.map((_,i)=>G.troops.reduce((s,v,k)=>s+(G.owner[k]===i?v:0),0)),
            counts:G.players.map((_,i)=>countOf(i))
        })""")
        self.assertEqual(game["map"], "asia")
        self.assertEqual(game["territories"], 22)
        self.assertEqual(game["players"], 6)
        self.assertEqual(game["moves"], 3)
        self.assertEqual(game["difficulty"], "hard")
        self.assertFalse(game["bonus"])
        self.assertEqual(len(set(game["troops"])), 1)
        self.assertLessEqual(max(game["counts"]) - min(game["counts"]), 1)
        page.evaluate("save()")
        page.reload()
        page.locator("#start").click()  # Do not start: inspect reused defaults.
        self.assertEqual(page.locator("#setup-map").input_value(), "asia")
        self.assertEqual(page.locator("#num").input_value(), "6")
        self.assertEqual(page.locator("#setup-moves").input_value(), "3")
        self.assertEqual(page.locator("#setup-difficulty").input_value(), "hard")
        self.assertEqual(page.locator("#setup-bonus").input_value(), "on")
        self.assertTrue(page.locator("#setup-bonus").is_disabled())
        page.select_option("#setup-map", "world")
        self.assertFalse(page.locator("#setup-bonus").is_disabled())
        page.locator("#panel .modal-actions button", has_text="返回").click()
        self.assertTrue(page.locator("#continue").is_visible())
        page.locator("#continue").click()
        self.assertEqual(page.evaluate("({map:G.mapId,active:activeMapId,n:T.length,over:G.over})"),
                         {"map": "asia", "active": "asia", "n": 22, "over": False})

    def test_every_map_builds_balanced_and_connected(self):
        page = self.new_page()
        report = page.evaluate("""() => {
            const oldRender=render, oldSchedule=schedule; render=()=>{}; schedule=()=>{};
            try {
                const result=[];
                for(const id of MAP_ORDER){
                    applyMap(id);
                    const n=T.length, seen=new Set([0]), queue=[0];
                    while(queue.length){for(const j of T[queue.shift()].nb)if(!seen.has(j)){seen.add(j);queue.push(j)}}
                    const symmetric=T.every((t,i)=>t.nb.every(j=>j>=0&&j<n&&T[j].nb.includes(i)));
                    const max=mapMaxPlayers(id); let balanced=true;
                    for(let players=2;players<=max;players++){
                        newGame(players,true,1,true,'standard');
                        const counts=G.players.map((_,i)=>countOf(i));
                        const troops=G.players.map((_,i)=>G.troops.reduce((s,v,k)=>s+(G.owner[k]===i?v:0),0));
                        if(Math.max(...counts)-Math.min(...counts)>1||new Set(troops).size!==1||troops[0]<counts[0])balanced=false;
                    }
                    result.push({id,n,W,H,connected:seen.size===n,symmetric,balanced,count:mapRegionCount(id)});
                }
                return result;
            } finally { render=oldRender; schedule=oldSchedule; applyMap('world'); }
        }""")
        self.assertEqual([x["id"] for x in report],
                         ["world", "asia", "africa", "northAmerica", "southAmerica", "europe", "oceania"])
        for item in report:
            with self.subTest(map=item["id"]):
                self.assertEqual(item["n"], item["count"])
                self.assertTrue(item["connected"] and item["symmetric"] and item["balanced"])

    def test_finish_summary_has_trend_chart_and_key_moments(self):
        page = self.new_page()
        self.start_setup(page, map_id="oceania", players=2)
        state = page.evaluate("""() => {
            G.players[0].reinf=0;
            G.owner.fill(0); G.troops.fill(2); G.troops[0]=5;
            const target=T[0].nb[0]; G.owner[target]=1; G.troops[target]=1;
            roll=k=>Array(k).fill(k===1?1:6);
            attack(0,target); render();
            return {over:G.over,winner:G.winner,view,history:G.history,events:G.events,stats:G.stats};
        }""")
        self.assertTrue(state["over"])
        self.assertEqual(state["winner"], 0)
        self.assertEqual(state["view"], "finish")
        self.assertEqual(state["history"][-1]["counts"], [5, 0])
        self.assertTrue(any(e["type"] == "victory" for e in state["events"]))
        self.assertEqual(state["stats"]["attacks"], 1)
        self.assertEqual(state["stats"]["captures"], 1)
        self.assertEqual(page.locator(".trend-svg").count(), 1)
        self.assertIn("领土趋势", page.locator("#panel").inner_text())
        self.assertIn("关键节点", page.locator("#panel").inner_text())
        self.assertIn("你 统一大洋洲", page.locator("#panel").inner_text())

    def test_world_continent_event_and_multi_round_chart(self):
        page = self.new_page()
        self.start_setup(page, map_id="world", players=2)
        page.evaluate("""() => {
            G.players[0].reinf=0;
            // Human owns all of Asia except one AI province; AI owns the rest.
            G.owner.fill(1); G.troops.fill(2);
            const asia=CONTINENTS.find(c=>c.name==='亚洲'); for(const id of asia.ids){G.owner[id]=0;G.troops[id]=3}
            const target=asia.ids.find(id=>T[id].nb.some(j=>G.owner[j]===0));
            G.owner[target]=1; G.troops[target]=1;
            const source=T[target].nb.find(j=>G.owner[j]===0); G.troops[source]=5;
            roll=k=>Array(k).fill(k===1?1:6);
            attack(source,target);
        }""")
        events = page.evaluate("G.events")
        self.assertTrue(any(e["type"] == "continent" and "亚洲" in e["text"] for e in events))
        # Exercise multiple snapshots and finish opening, checking chart polylines.
        chart = page.evaluate("""() => {
            G.history=[{round:1,counts:[32,32],troops:[96,96]},
                       {round:2,counts:[38,26],troops:[99,81]},
                       {round:3,counts:[50,14],troops:[120,36]},
                       {round:4,counts:[64,0],troops:[150,0]}];
            G.round=4; G.over=true; G.winner=0; G.endReason='conquest'; G.celebrated=false;
            render();
            return {view, lines:document.querySelectorAll('.trend-svg polyline').length,
                    labels:document.querySelectorAll('.trend-svg .chart-axis').length};
        }""")
        self.assertEqual(chart["view"], "finish")
        self.assertEqual(chart["lines"], 2)
        self.assertGreaterEqual(chart["labels"], 5)

    def test_reinforcement_has_five_army_minimum(self):
        page = self.new_page()
        self.start_setup(page, map_id="world", players=2)
        values = page.evaluate("""() => {
            G.owner.fill(1);
            return [1,12,17,18,21,24].map(n => { for(let i=0;i<n;i++) G.owner[i]=0; return reinfFor(0); });
        }""")
        self.assertEqual(values, [5, 5, 5, 6, 7, 8])

    def test_legacy_world_save_still_continues(self):
        page = self.new_page()
        self.start_setup(page, map_id="world", players=2)
        page.evaluate("""() => {
            const old={...G, owner:[...G.owner], troops:[...G.troops]};
            delete old.mapId; delete old.history; delete old.events; delete old.stats;
            localStorage.setItem('atlas-campaign-3', JSON.stringify(old));
        }""")
        page.reload()
        self.assertTrue(page.locator("#continue").is_visible())
        page.locator("#continue").click()
        state = page.evaluate("({map:G.mapId,active:activeMapId,history:G.history.length,stats:G.stats})")
        self.assertEqual(state["map"], "world")
        self.assertEqual(state["active"], "world")
        self.assertGreaterEqual(state["history"], 1)
        self.assertEqual(state["stats"], {"attacks": 0, "captures": 0})

    def test_continent_map_touch_transfer_dialog(self):
        context = self.browser.new_context(
            viewport={"width": 844, "height": 390}, is_mobile=True, has_touch=True,
            device_scale_factor=1)
        self.addCleanup(context.close)
        page = context.new_page()
        page.goto(GAME)
        page.evaluate("localStorage.clear()")
        page.reload()
        page.locator("#start").tap()
        page.select_option("#setup-map", "africa")
        page.select_option("#num", "3")
        page.locator("#panel .modal-actions button", has_text="开始战役").tap()
        pair = page.evaluate("() => { G.players[0].reinf=0; G.owner.fill(0); G.troops.fill(8); return [0,T[0].nb[0]] }")
        for territory in pair:
            point = page.evaluate("""i => {
                const p=points.find(p=>p.i===i), r=cv.getBoundingClientRect();
                return {x:r.left+p.x,y:r.top+p.y};
            }""", territory)
            page.touchscreen.tap(point["x"], point["y"])
        self.assertEqual(page.evaluate("({view,map:G.mapId,n:T.length})"),
                         {"view": "move", "map": "africa", "n": 13})
        self.assertEqual(page.evaluate("G.movesUsed"), 0)


if __name__ == "__main__":
    unittest.main()
