from Adarsh.utils.fapello_scraper import FapelloScraper
from Adarsh.utils.desihub_scraper import DesiHubScraper
from Adarsh.utils.x_scraper import XScraper

class MultiSiteScraper:
    def __init__(self, target: str):
        self.target = target.strip()
        self.site_type = self.detect_site_type()

    def detect_site_type(self) -> str:
        target_lower = self.target.lower()
        if "desihub.tv" in target_lower or "desihub.com" in target_lower:
            return "desihub"
        elif any(domain in target_lower for domain in ["x.com", "twitter.com", "fxtwitter.com", "vxtwitter.com"]):
            return "x"
        return "fapello"

    def get_model_name(self) -> str:
        if self.site_type == "fapello":
            return FapelloScraper.extract_model_name(self.target)
        elif self.site_type == "x":
            return XScraper.extract_tweet_id(self.target) or "tweet"
        else:
            if "/post/" in self.target:
                return self.target.split("/post/")[-1].split("/")[0]
            elif "/explore/" in self.target:
                return "desihub-explore-" + self.target.split("/explore/")[-1].split("/")[0]
            return "desihub"

    async def scrape_media_links(self, progress_callback=None) -> list[dict]:
        if self.site_type == "fapello":
            scraper = FapelloScraper(self.target)
            return await scraper.scrape_media_links(progress_callback=progress_callback)
        elif self.site_type == "x":
            scraper = XScraper(self.target)
            return await scraper.scrape_media_links(progress_callback=progress_callback)
        else:
            scraper = DesiHubScraper(self.target)
            return await scraper.scrape_media_links(progress_callback=progress_callback)
