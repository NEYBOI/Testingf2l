import urllib.request
import urllib.error
import aiohttp
import bs4
import asyncio
import logging
from urllib.parse import urlparse

logger = logging.getLogger(__name__)

class FapelloScraper:
    AJAX_URL = "https://fapello.com/ajax/model/{name}/page-{page}/"

    def __init__(self, target: str):
        self.target = target.strip()
        self.model_name = self.extract_model_name(self.target)

    @staticmethod
    def extract_model_name(target: str) -> str:
        target = target.strip().lower()
        if "fapello.com" in target:
            parsed = urlparse(target)
            path = parsed.path.strip("/")
            parts = [p for p in path.split("/") if p]
            if "model" in parts:
                idx = parts.index("model")
                if idx + 1 < len(parts):
                    return parts[idx + 1]
            if parts:
                return parts[0]
            return ""
        else:
            return target

    async def get_html(self, session: aiohttp.ClientSession | None, url: str) -> str:
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.5",
        }

        def _fetch_urllib():
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=15) as resp:
                    if resp.status == 200:
                        return True, resp.read().decode("utf-8", errors="ignore")
                    logger.warning(f"Failed to fetch {url}, status: {resp.status}")
                    return True, ""
            except urllib.error.HTTPError as he:
                if he.code == 404:
                    return True, ""
                logger.warning(f"urllib HTTP error for {url}: {he.code}")
            except Exception as e:
                logger.warning(f"urllib fetch error for {url}: {e}")
            return False, ""

        success, html = await asyncio.to_thread(_fetch_urllib)
        if success:
            return html

        # Fallback to aiohttp if urllib encountered an unexpected error
        if session and not session.closed:
            try:
                async with session.get(url, headers=headers, timeout=15) as r:
                    if r.status == 200:
                        return await r.text()
                    logger.warning(f"aiohttp failed to fetch {url}, status: {r.status}")
            except Exception as e:
                logger.error(f"aiohttp error fetching {url}: {e}")

        return ""

    async def scrape_media_links(self, progress_callback=None) -> list[dict]:
        """
        Scrapes all images and videos for the model.
        Returns a list of dict: {"type": "photo"|"video", "url": str}
        """
        if not self.model_name:
            return []

        media_list = []
        page = 1
        consecutive_empty = 0

        async with aiohttp.ClientSession() as session:
            while consecutive_empty < 2:
                ajax_url = self.AJAX_URL.format(name=self.model_name, page=page)
                if progress_callback:
                    await progress_callback(f"Scraping page {page}...")

                html = await self.get_html(session, ajax_url)
                if not html or html.strip() == "":
                    consecutive_empty += 1
                    page += 1
                    continue

                soup = bs4.BeautifulSoup(html, "html.parser")
                anchors = soup.find_all("a", href=True)

                if not anchors:
                    consecutive_empty += 1
                    page += 1
                    continue

                consecutive_empty = 0
                page_media_tasks = []

                for a in anchors:
                    href = a.get("href")
                    img = a.find("img")
                    img_src = ""
                    if img:
                        img_src = img.get("src", "")

                    anchor_str = str(a)
                    is_video = "icon-play" in anchor_str or "uk-icon=\"play\"" in anchor_str or "play" in img_src

                    if is_video:
                        # Video post page: scrape the source or video tag
                        page_media_tasks.append(self.resolve_video_url(session, href))
                    else:
                        # Standard image page: construct original quality URL from the image source
                        if img_src:
                            orig_url = img_src.replace("_300px", "")
                            if orig_url.startswith("//"):
                                orig_url = "https:" + orig_url
                            media_list.append({"type": "photo", "url": orig_url})

                if page_media_tasks:
                    resolved_videos = await asyncio.gather(*page_media_tasks)
                    for v_url in resolved_videos:
                        if v_url:
                            media_list.append({"type": "video", "url": v_url})

                page += 1

        # De-duplicate media URLs while preserving order
        seen = set()
        unique_media = []
        for m in media_list:
            if m["url"] not in seen:
                seen.add(m["url"])
                unique_media.append(m)

        return unique_media

    async def resolve_video_url(self, session: aiohttp.ClientSession | None, page_url: str) -> str:
        html = await self.get_html(session, page_url)
        if not html:
            return ""
        soup = bs4.BeautifulSoup(html, "html.parser")
        source = soup.find("source")
        if source and source.get("src"):
            video_url = source.get("src")
            if video_url.startswith("//"):
                video_url = "https:" + video_url
            return video_url
        video = soup.find("video")
        if video and video.get("src"):
            video_url = video.get("src")
            if video_url.startswith("//"):
                video_url = "https:" + video_url
            return video_url
        return ""
