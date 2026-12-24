import functools
import http.server
import pathlib
import threading
import unittest
from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[1]

class SiteTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT)))
        threading.Thread(target=cls.server.serve_forever, daemon=True).start()
        cls.pw = sync_playwright().start()
        cls.browser = cls.pw.chromium.launch(executable_path='/usr/bin/google-chrome', headless=True, args=['--no-sandbox'])
        cls.url = 'http://127.0.0.1:%d/' % cls.server.server_port

    @classmethod
    def tearDownClass(cls):
        cls.browser.close(); cls.pw.stop(); cls.server.shutdown(); cls.server.server_close()

    def setUp(self):
        self.page = self.browser.new_page(locale="zh-TW")
        self.page.set_default_timeout(2000)
        self.page.add_init_script("localStorage.setItem('curdHoneyTourSeen','1')")

    def tearDown(self): self.page.close()

    def test_language_detection_and_persistence(self):
        for locale, expected in [('zh-TW', 'zh-Hant'), ('en-US', 'en'), ('ja-JP', 'en')]:
            page = self.browser.new_page(locale=locale, viewport={'width': 390, 'height': 844})
            page.add_init_script("localStorage.setItem('curdHoneyTourSeen','1')")
            page.goto(self.url)
            self.assertEqual(page.locator('html').get_attribute('lang'), expected)
            page.locator('#langToggle').click()
            selected = 'en' if expected == 'zh-Hant' else 'zh-Hant'
            page.reload()
            self.assertEqual(page.locator('html').get_attribute('lang'), selected)
            self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), 390)
            page.close()

    def test_primary_system_language_decides(self):
        for languages, expected in [(['en-US', 'zh-TW'], 'en'), (['zh-CN', 'en-US'], 'zh-Hant'), (['zh-HK'], 'zh-Hant')]:
            page = self.browser.new_page(locale=languages[0])
            page.add_init_script("localStorage.setItem('curdHoneyTourSeen','1');Object.defineProperty(navigator,'languages',{get:()=>%r})" % languages)
            page.goto(self.url)
            self.assertEqual(page.locator('html').get_attribute('lang'), expected, languages)
            page.close()

    def test_english_dynamic_text(self):
        page = self.browser.new_page(locale='en-US', viewport={'width': 390, 'height': 844})
        page.set_default_timeout(3000)
        page.add_init_script("localStorage.setItem('curdHoneyTourSeen','1')")
        page.goto(self.url)
        footer = page.locator('footer').inner_text()
        self.assertIn('Curds & Honey v', footer)
        self.assertIn('Guide', footer)
        self.assertNotRegex(footer, '[一-鿿]')
        self.assertTrue(page.locator('.volume > button strong').first.inner_text().startswith('Volume 1 · '))
        self.assertIn('18 lessons', page.locator('.volume > button').first.inner_text())
        page.locator('#searchInput').fill('召會')
        head = page.locator('#textHits .thHead').first
        page.locator('#textHits .thPage').first.wait_for()
        self.assertIn('lessons', head.inner_text())
        self.assertRegex(page.locator('#textHits .thTitle span').first.inner_text(), r'^Volume \d+ · ')
        page.locator('#searchInput').fill('volume 14 lesson 2')
        page.wait_for_timeout(300)
        self.assertEqual(page.locator('.lessons button:visible').count(), 1)
        page.goto(self.url + '#v6-l11-p2')
        self.assertTrue(page.locator('#lessonVolume').inner_text().startswith('Volume 6 · '))
        self.assertEqual(page.locator('#lessonTitle').inner_text().split('　')[0], 'Lesson 11')
        self.assertIn('10 pages', page.locator('#lessonSub').inner_text())
        self.assertEqual(page.locator('#scrollBtn').inner_text(), 'Scroll')
        self.assertIn('Page 2 text', page.locator('#cardBox summary').inner_text())
        page.goto(self.url + '#v1-l1')
        self.assertIn('coming soon', page.locator('#cardBox').inner_text())
        page.locator('#backBtn').click()
        page.locator('#tourBtn').click()
        self.assertEqual(page.locator('#tourTitle').inner_text(), 'Welcome to Curds & Honey')
        self.assertEqual(page.locator('#tourStep').inner_text(), 'Step 1 of 10')
        self.assertEqual(page.locator('#tourNext').inner_text(), 'Next')
        self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), 390)
        page.close()

    def test_lesson_13_6_has_ten_cards(self):
        self.assertEqual(sorted(p.name for p in (ROOT / 'cards' / '13-6').glob('*.webp')), ['%02d.webp' % i for i in range(1, 11)])
        for locale, sub in [('zh-TW', '共十頁'), ('en-US', '10 pages')]:
            page = self.browser.new_page(locale=locale, viewport={'width': 390, 'height': 844})
            page.add_init_script("localStorage.setItem('curdHoneyTourSeen','1')")
            page.goto(self.url + '#v14-l6-p10')
            self.assertIn('以基督為榜樣活出佳美的品行（一）', page.locator('#lessonTitle').inner_text())
            self.assertIn(sub, page.locator('#lessonSub').inner_text())
            self.assertEqual(page.locator('#pageNo').inner_text(), '10 / 10')
            self.assertEqual(page.locator('#cardBox img.cardImg').get_attribute('src'), 'cards/13-6/10.webp')
            page.wait_for_function("document.querySelector('#cardBox img.cardImg').complete && document.querySelector('#cardBox img.cardImg').naturalWidth > 0")
            page.locator('#cardBox summary').click()
            page.wait_for_function("!/載入中|Loading/.test(document.querySelector('#cardBox .cardText p').textContent)")
            text = page.locator('#cardBox .cardText p').inner_text()
            self.assertTrue(text)
            self.assertNotIn('什麼', text)
            self.assertLessEqual(page.evaluate('document.documentElement.scrollWidth'), 390)
            page.close()

    def test_failed_index_can_retry_and_variants_match(self):
        calls = []
        def route(r):
            calls.append(1)
            if len(calls) == 1: r.fulfill(status=503, body='unavailable')
            else: r.continue_()
        self.page.route('**/search-index.json', route)
        self.page.goto(self.url)
        self.page.locator('#searchInput').fill('什麼')
        self.page.get_by_role('button', name='重試').click()
        self.page.locator('#textHits .thPage').first.wait_for()
        first = self.page.locator('#textHits').inner_text()
        self.assertNotIn('什麼', first)
        self.page.locator('#searchInput').fill('甚麼')
        self.page.wait_for_timeout(300)
        self.assertEqual(self.page.locator('#textHits .thPage').count() > 0, True)

    def test_page_text_and_history(self):
        self.page.goto(self.url)
        self.page.locator('#searchInput').fill('召會')
        self.page.locator('#textHits .thPage').first.click()
        self.page.locator('#flipCard .cardText').first.wait_for()
        self.assertTrue(self.page.locator('#flipCard .cardText').first.inner_text())
        self.page.go_back()
        self.assertTrue(self.page.locator('#catalog').is_visible())
        self.assertEqual(self.page.locator('#searchInput').input_value(), '召會')
        self.page.go_forward()
        self.assertTrue(self.page.locator('#lessonView').is_visible())
        self.page.locator('#scrollBtn').click()
        self.assertGreater(self.page.locator('#scrollCards .cardText').count(), 0)

    def test_tour_focus_is_contained_and_restored(self):
        self.page.goto(self.url)
        trigger = self.page.locator('#tourBtn'); trigger.focus(); trigger.click()
        self.assertEqual(self.page.evaluate('document.activeElement.id'), 'tourSkip')
        self.page.locator('#tourNext').focus(); self.page.keyboard.press('Tab')
        self.assertEqual(self.page.evaluate('document.activeElement.id'), 'tourSkip')
        self.page.keyboard.press('Shift+Tab')
        self.assertEqual(self.page.evaluate('document.activeElement.id'), 'tourNext')
        self.page.locator('#tourSkip').click()
        self.assertEqual(self.page.evaluate('document.activeElement.id'), 'tourBtn')

if __name__ == '__main__': unittest.main()
