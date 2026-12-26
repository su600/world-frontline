"""Regression tests for touch-driven map dialogs (Chromium mobile emulation).

Run: python3 -m unittest discover -s tests -p 'test_touch_dialog.py' -v
Requires the Python playwright package and either a Playwright Chromium install,
Google Chrome on PATH, or CHROME_EXECUTABLE pointing to a compatible browser.
This does not replace testing on an Android device/WebView.
"""
import os
import shutil
import unittest
from pathlib import Path

from playwright.sync_api import sync_playwright


GAME = (Path(__file__).resolve().parents[1] / "index.html").as_uri()


class TouchDialogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.playwright = sync_playwright().start()
        executable = os.environ.get("CHROME_EXECUTABLE") or shutil.which("google-chrome")
        args = {"args": ["--no-sandbox"]}
        if executable:
            args["executable_path"] = executable
        cls.browser = cls.playwright.chromium.launch(**args)

    @classmethod
    def tearDownClass(cls):
        cls.browser.close()
        cls.playwright.stop()

    def new_page(self, width=844, height=390):
        context = self.browser.new_context(
            viewport={"width": width, "height": height},
            is_mobile=True,
            has_touch=True,
            device_scale_factor=1,
        )
        self.addCleanup(context.close)
        page = context.new_page()
        page.goto(GAME)
        page.locator("#start").click()
        page.locator("#panel .modal-actions button", has_text="开始战役").tap()
        return page

    @staticmethod
    def position(page, territory):
        return page.evaluate("""i => {
            const p = points.find(p => p.i === i);
            if(document.querySelector('#app').classList.contains('rotated') && matchMedia('(orientation:portrait)').matches)
                return {x:innerWidth - p.y, y:p.x};
            const r = cv.getBoundingClientRect();
            return {x:r.left + p.x, y:r.top + p.y};
        }""", territory)

    def test_australia_dialog_stays_open_until_intentional_cancel(self):
        for width, height in ((844, 390), (915, 412), (667, 300)):
            with self.subTest(viewport=(width, height)):
                page = self.new_page(width, height)
                page.evaluate("""() => {
                    G.players[0].reinf=0; G.owner[49]=0; G.owner[50]=0;
                    G.troops[49]=10; G.troops[50]=3; G.movesUsed=0; render();
                }""")
                for i in (49, 50):
                    p = self.position(page, i)
                    page.touchscreen.tap(p["x"], p["y"])
                page.wait_for_timeout(200)
                self.assertEqual(page.evaluate("view"), "move")
                self.assertTrue(page.get_by_role("button", name="取消", exact=True).is_visible())
                self.assertEqual(page.evaluate("[G.movesUsed,G.troops[49],G.troops[50]]"), [0, 10, 3])
                cancel = page.get_by_role("button", name="取消", exact=True).bounding_box()
                page.touchscreen.tap(cancel["x"] + cancel["width"] / 2,
                                     cancel["y"] + cancel["height"] / 2)
                self.assertEqual(page.evaluate("view"), "play")
                self.assertEqual(page.evaluate("[G.movesUsed,G.troops[49],G.troops[50]]"), [0, 10, 3])

    def test_every_adjacent_pair_opens_and_stays_open(self):
        for width, height in ((844, 390), (390, 844)):
            page = self.new_page(width, height)
            page.evaluate("G.players[0].reinf=0")
            edges = page.evaluate("T.flatMap((t,i)=>t.nb.filter(j=>i<j).map(j=>[i,j]))")
            failed = []
            for i, j in edges:
                page.evaluate("""([i,j]) => {
                    G.owner.fill(0); G.troops.fill(9); G.movesUsed=0; G.fortified=false;
                    if(view!=='play') close(); sel=-1; render();
                }""", [i, j])
                for k in (i, j):
                    point = self.position(page, k)
                    page.touchscreen.tap(point["x"], point["y"])
                if page.evaluate("view") != "move":
                    failed.append(page.evaluate("([i,j])=>[T[i].name,T[j].name]", [i, j]))
                page.evaluate("if(view==='move') close()")
            self.assertEqual(failed, [], f"viewport {width}x{height}: dialogs closed unexpectedly")

    def test_pointer_click_without_fresh_press_is_ignored(self):
        page = self.new_page()
        page.evaluate("""() => {
            G.owner.fill(0); G.troops.fill(9); G.players[0].reinf=0;
            G.movesUsed=0; render(); move(48,50);
        }""")
        page.evaluate("""() => {
            const cancel = document.querySelector('#panel .modal-actions button:last-child');
            cancel.dispatchEvent(new MouseEvent('click', {bubbles:true, cancelable:true, detail:1}));
        }""")
        self.assertEqual(page.evaluate("view"), "move")
        self.assertEqual(page.evaluate("G.movesUsed"), 0)
        cancel = page.get_by_role("button", name="取消", exact=True).bounding_box()
        page.touchscreen.tap(cancel["x"] + cancel["width"] / 2,
                             cancel["y"] + cancel["height"] / 2)
        self.assertEqual(page.evaluate("view"), "play")

    def test_touch_does_not_accidentally_confirm_transfer(self):
        page = self.new_page()
        page.evaluate("""() => {
            G.owner.fill(0); G.troops.fill(9); G.players[0].reinf=0;
            G.movesUsed=0; render(); move(48,50);
        }""")
        confirm = page.locator("#panel .modal-actions button", has_text="确认调动").bounding_box()
        pair = page.evaluate("""box => {
            const r=cv.getBoundingClientRect();
            for(const p of points){
                const x=r.left+p.x,y=r.top+p.y;
                if(x<=box.x+2||x>=box.x+box.width-2||y<=box.y+2||y>=box.y+box.height-2||hit(p.x,p.y)!==p.i)continue;
                for(const j of T[p.i].nb){
                    const q=points.find(q=>q.i===j);
                    if(q && hit(q.x,q.y)===j && r.left+q.x>0 && r.left+q.x<innerWidth && r.top+q.y>0 && r.top+q.y<innerHeight)
                        return {source:j,target:p.i};
                }
            }
            return null;
        }""", confirm)
        self.assertIsNotNone(pair, "No target was underneath the confirm button")
        page.evaluate("close();sel=-1;render()")
        for i in (pair["source"], pair["target"]):
            p = self.position(page, i)
            page.touchscreen.tap(p["x"], p["y"])
        page.wait_for_timeout(200)
        self.assertEqual(page.evaluate("view"), "move")
        self.assertEqual(page.evaluate("G.movesUsed"), 0)
        button = page.locator("#panel .modal-actions button", has_text="确认调动").bounding_box()
        page.touchscreen.tap(button["x"] + button["width"] / 2,
                             button["y"] + button["height"] / 2)
        self.assertEqual(page.evaluate("view"), "play")
        self.assertEqual(page.evaluate("G.movesUsed"), 1)


if __name__ == "__main__":
    unittest.main()
