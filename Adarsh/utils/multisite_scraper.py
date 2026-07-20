from Adarsh.utils.fapello_scraper import FapelloScraper
from Adarsh.utils.desihub_scraper import DesiHubScraper

class MultiSiteScraper:
    def __init__(self, target: str):
        self.target = target.strip()
        self.site_type = self.detect_site_type()

    def detect_site_type(self) -> str:
        target_lower = self.target.lower()
        if "desihub.tv" in target_lower or "desihub.com" in target_lower:
            return "desihub"
        # Otherwise default to fapello
        return "fapello"

    def get_model_name(self) -> str:
        if self.site_type == "fapello":
            return FapelloScraper.extract_model_name(self.target)
        else:
            # For desihub, return a descriptive name based on the url or domain name
            if "/post/" in self.target:
                return self.target.split("/post/")[-1].split("/")[0]
            elif "/explore/" in self.target:
                return "desihub-explore-" + self.target.split("/explore/")[-1].split("/")[0]
            return "desihub"

    async def scrape_media_links(self, progress_callback=None) -> list[dict]:
        if self.site_type == "fapello":
            scraper = FapelloScraper(self.target)
            return await scraper.scrape_media_links(progress_callback=progress_callback)
        else:
            scraper = DesiHubScraper(self.target)
            return await scraper.scrape_media_links(progress_callback=progress_callback)
