import aiohttp
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class XScraper:
    API_URL = "https://api.fxtwitter.com/{author}/status/{tweet_id}"

    def __init__(self, target: str):
        self.target = target.strip()
        self.tweet_id = self.extract_tweet_id(self.target)
        self.author = self.extract_author(self.target)

    @staticmethod
    def extract_tweet_id(url: str) -> str:
        url = url.strip()
        if "/status/" in url:
            parts = url.split("/status/")
            if len(parts) > 1:
                return parts[1].split("/")[0].split("?")[0]
        return ""

    @staticmethod
    def extract_author(url: str) -> str:
        url = url.strip()
        if "/status/" in url:
            parts = url.split("/status/")[0].split("/")
            if parts:
                return parts[-1]
        return "status"

    async def scrape_media_links(self, progress_callback=None) -> list[dict]:
        if not self.tweet_id:
            return []

        if progress_callback:
            await progress_callback(f"Fetching Tweet {self.tweet_id} details...")

        # Construct FXTwitter API url
        api_endpoint = self.API_URL.format(author=self.author, tweet_id=self.tweet_id)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }

        media_list = []
        try:
            async with aiohttp.ClientSession(headers=headers) as session:
                async with session.get(api_endpoint, timeout=15) as r:
                    if r.status != 200:
                        logger.error(f"FXTwitter API returned status {r.status} for tweet {self.tweet_id}")
                        return []

                    data = await r.json()
                    tweet = data.get("tweet")
                    if not tweet:
                        return []

                    # Get media information
                    media_data = tweet.get("media", {})

                    # 1. Gather all photos/images
                    photos = media_data.get("photos", [])
                    # If empty, try 'all'
                    if not photos:
                        photos = [m for m in media_data.get("all", []) if m.get("type") == "photo"]

                    for p in photos:
                        url = p.get("url")
                        if url:
                            media_list.append({"type": "photo", "url": url})

                    # 2. Gather all videos (videos / gifs)
                    videos = media_data.get("videos", [])
                    if not videos:
                        videos = [m for m in media_data.get("all", []) if m.get("type") in ["video", "gif"]]

                    for v in videos:
                        url = v.get("url")
                        if url:
                            media_list.append({"type": "video", "url": url})

        except Exception as e:
            logger.error(f"Error scraping tweet {self.tweet_id}: {e}", exc_info=True)

        return media_list
