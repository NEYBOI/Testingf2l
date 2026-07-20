import aiohttp
import bs4
import asyncio
import logging
from urllib.parse import urlparse, unquote

logger = logging.getLogger(__name__)

class DesiHubScraper:
    def __init__(self, target: str):
        self.target = target.strip()
        self.headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }

    async def get_html(self, session: aiohttp.ClientSession, url: str) -> str:
        try:
            async with session.get(url, headers=self.headers, timeout=15) as r:
                if r.status == 200:
                    return await r.text()
                logger.warning(f"Failed to fetch {url}, status: {r.status}")
        except Exception as e:
            logger.error(f"Error fetching {url}: {e}")
        return ""

    async def scrape_media_links(self, progress_callback=None) -> list[dict]:
        """
        Scrapes all images and videos from DesiHub.
        Supports single post pages (e.g. https://desihub.tv/post/...)
        as well as index pages (e.g. https://desihub.tv/explore/...).
        """
        parsed = urlparse(self.target)
        # Normalize target
        url = self.target
        if not url.startswith("http"):
            url = "https://" + url

        if "/post/" in url:
            if progress_callback:
                await progress_callback("Scraping single post page...")
            async with aiohttp.ClientSession() as session:
                return await self.scrape_post_page(session, url)
        else:
            # It's an index page, list page, or homepage
            if progress_callback:
                await progress_callback("Scraping index page for posts...")
            async with aiohttp.ClientSession() as session:
                html = await self.get_html(session, url)
                if not html:
                    return []
                soup = bs4.BeautifulSoup(html, "html.parser")
                post_links = []
                for a in soup.find_all("a", href=True):
                    href = a.get("href")
                    if href.startswith("/post/"):
                        post_links.append("https://desihub.tv" + href)

                # De-duplicate post links
                post_links = list(dict.fromkeys(post_links))

                if not post_links:
                    return []

                if progress_callback:
                    await progress_callback(f"Found {len(post_links)} posts. Scraping post media...")

                # Scrape each post page concurrently
                tasks = [self.scrape_post_page(session, post_url) for post_url in post_links]
                results = await asyncio.gather(*tasks)

                all_media = []
                for res in results:
                    all_media.extend(res)

                # De-duplicate media
                seen = set()
                unique_media = []
                for m in all_media:
                    if m["url"] not in seen:
                        seen.add(m["url"])
                        unique_media.append(m)

                return unique_media

    async def scrape_post_page(self, session: aiohttp.ClientSession, post_url: str) -> list[dict]:
        html = await self.get_html(session, post_url)
        if not html:
            return []

        soup = bs4.BeautifulSoup(html, "html.parser")
        media_list = []

        # 1. Scrape original photos (NextJS optimized images have the original URL encoded in their src parameter)
        for img in soup.find_all("img"):
            src = img.get("src", "")
            if "_next/image?url=" in src:
                # Extract the real image URL from the 'url' parameter
                try:
                    params = src.split("?")[1].split("&")
                    for p in params:
                        if p.startswith("url="):
                            real_url = unquote(p.split("=")[1])
                            if "ibb.co" in real_url or "downloaddirect" in real_url:
                                media_list.append({"type": "photo", "url": real_url})
                except Exception:
                    pass
            elif "ibb.co" in src or "downloaddirect" in src:
                if src.startswith("//"):
                    src = "https:" + src
                media_list.append({"type": "photo", "url": src})

        # 2. Scrape videos from any embeds (iframe tags pointing to downloaddirect.xyz/embed/...)
        iframe_tasks = []
        for iframe in soup.find_all("iframe", src=True):
            iframe_src = iframe.get("src")
            if "downloaddirect.xyz/embed/" in iframe_src:
                iframe_tasks.append(self.resolve_embed_video(session, iframe_src))

        if iframe_tasks:
            resolved_videos = await asyncio.gather(*iframe_tasks)
            for video_url in resolved_videos:
                if video_url:
                    media_list.append({"type": "video", "url": video_url})

        # De-duplicate within this post
        seen = set()
        unique_media = []
        for m in media_list:
            if m["url"] not in seen:
                seen.add(m["url"])
                unique_media.append(m)

        return unique_media

    async def resolve_embed_video(self, session: aiohttp.ClientSession, embed_url: str) -> str:
        html = await self.get_html(session, embed_url)
        if not html:
            return ""
        soup = bs4.BeautifulSoup(html, "html.parser")
        source = soup.find("source")
        if source and source.get("src"):
            video_url = source.get("src")
            if video_url.startswith("//"):
                video_url = "https:" + video_url
            return video_url
        return ""
