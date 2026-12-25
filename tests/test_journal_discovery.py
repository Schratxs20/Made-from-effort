"""Keep paths from the homepage and service pages usable without JavaScript."""
from datetime import date
from pathlib import Path
import sys
import unittest
from urllib.parse import urljoin
from xml.etree import ElementTree as ET

from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / 'scripts'))
import build_journal as builder


class JournalDiscoveryTests(unittest.TestCase):
    def test_homepage_recent_articles_match_feed(self):
        feed = ET.parse(ROOT / 'journal/feed.xml')
        latest = [item.text for item in feed.findall('./channel/item/link')[:3]]
        home = BeautifulSoup((ROOT / 'index.html').read_text(), 'html.parser')
        lists = home.select('#home-journal ul')
        self.assertEqual(len(lists), 2)
        links = [urljoin(builder.SITE_URL, a['href']) for a in lists[1].select('a[href]')]
        self.assertTrue(latest)
        self.assertEqual(links, latest)

    def test_editorial_links_reach_live_articles(self):
        urls = {e.text for e in ET.parse(ROOT / 'sitemap.xml').findall('.//{*}loc')}
        for file in ('index', 'estimator', 'residential-gym-design', 'project-yacht',
                     'commercial-gym-design', 'country-club-fitness-design'):
            page = BeautifulSoup((ROOT / (file + '.html')).read_text(), 'html.parser')
            links = [a for a in page.select('a[href^="/journal/"]') if a['href'] != '/journal/']
            self.assertTrue(links, file)
            for a in links:
                with self.subTest(file=file, href=a['href']):
                    self.assertTrue(a.get_text(strip=True))
                    self.assertNotIn('nofollow', a.get('rel', []))
                    self.assertIn(builder.SITE_URL + a['href'], urls)

    def test_publish_filter_and_homepage_update(self):
        post = dict(date='2099-01-03', slug='one', title='One & two <three>')
        candidates = [dict(post, date='2099-01-04'), dict(post, status='draft'),
                      dict(post, status='held'), post, dict(post, slug='two', status='published')]
        live = builder.published_as_of(candidates, date(2099, 1, 3))
        self.assertEqual([p['slug'] for p in live], ['one', 'two'])
        source = 'a<!-- journal-latest:start -->old<!-- journal-latest:end -->b'
        first = builder.render_homepage(source, live)
        self.assertIn('One &amp; two &lt;three&gt;', first)
        self.assertNotIn('old', first)
        self.assertEqual(first, builder.render_homepage(first, live))
        self.assertEqual(ET.fromstring(builder.render_sitemap(live)).findtext('./{*}url/{*}lastmod'), post['date'])
        with self.assertRaises(ValueError):
            builder.render_homepage(source + source, live)
