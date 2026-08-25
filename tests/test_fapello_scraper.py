import unittest
import asyncio
from unittest.mock import AsyncMock, patch, MagicMock
from Adarsh.utils.fapello_scraper import FapelloScraper

class TestFapelloScraper(unittest.TestCase):
    def test_extract_model_name(self):
        self.assertEqual(FapelloScraper.extract_model_name("anushka-deokate"), "anushka-deokate")
        self.assertEqual(FapelloScraper.extract_model_name("https://fapello.com/anushka-deokate/"), "anushka-deokate")
        self.assertEqual(FapelloScraper.extract_model_name("https://fapello.com/anushka-deokate/167/"), "anushka-deokate")
        self.assertEqual(FapelloScraper.extract_model_name("https://fapello.com/ajax/model/anushka-deokate/page-1/"), "anushka-deokate")
        self.assertEqual(FapelloScraper.extract_model_name("https://fapello.com/model/anushka-deokate/"), "anushka-deokate")

    def test_get_html_success(self):
        scraper = FapelloScraper("https://fapello.com/ajax/model/anushka-deokate/page-1/")
        self.assertEqual(scraper.model_name, "anushka-deokate")
        html = asyncio.run(scraper.get_html(None, "https://fapello.com/ajax/model/anushka-deokate/page-1/"))
        self.assertTrue(len(html) > 0)
        self.assertIn("anushka-deokate", html)

    def test_scrape_media_links(self):
        scraper = FapelloScraper("https://fapello.com/ajax/model/anushka-deokate/page-1/")
        media_list = asyncio.run(scraper.scrape_media_links())
        self.assertTrue(len(media_list) > 0)
        first_item = media_list[0]
        self.assertIn("type", first_item)
        self.assertIn("url", first_item)
        self.assertTrue(first_item["url"].startswith("https://"))
        self.assertNotIn("_300px", first_item["url"])

if __name__ == "__main__":
    unittest.main()
