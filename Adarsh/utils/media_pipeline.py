import os
import urllib.request
import aiohttp
import aiofiles
import logging
import asyncio
from pyrogram.types import InputMediaPhoto, InputMediaVideo
from Adarsh.bot import StreamBot

logger = logging.getLogger(__name__)

class MediaPipeline:
    def __init__(self, media_list: list[dict], chat_id: int, model_name: str):
        self.media_list = media_list
        self.chat_id = chat_id
        self.model_name = model_name
        self.temp_dir = os.path.abspath(f"temp_{chat_id}_{model_name}")

    async def run(self, progress_message):
        os.makedirs(self.temp_dir, exist_ok=True)
        total_items = len(self.media_list)
        if total_items == 0:
            await progress_message.edit_text("No media found for this model.")
            return

        await progress_message.edit_text(f"Found {total_items} media items. Starting download...")

        # We will process/upload items in chunks of 10
        chunk_size = 10
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }

        async with aiohttp.ClientSession(headers=headers) as session:
            for i in range(0, total_items, chunk_size):
                chunk = self.media_list[i:i + chunk_size]
                chunk_num = (i // chunk_size) + 1
                total_chunks = (total_items + chunk_size - 1) // chunk_size

                await progress_message.edit_text(
                    f"Downloading batch {chunk_num}/{total_chunks}..."
                )

                # Download batch files concurrently
                download_tasks = []
                for idx, item in enumerate(chunk):
                    url = item["url"]
                    file_extension = url.split(".")[-1].split("?")[0].lower()
                    # ensure valid extensions
                    if file_extension not in ["jpg", "jpeg", "png", "mp4"]:
                        file_extension = "mp4" if item["type"] == "video" else "jpg"
                    local_filename = os.path.join(self.temp_dir, f"media_{i+idx}.{file_extension}")
                    download_tasks.append(self.download_file(session, url, local_filename, item))

                downloaded_items = await asyncio.gather(*download_tasks)
                # Filter out none/failed downloads
                downloaded_items = [item for item in downloaded_items if item is not None and os.path.isfile(item["file_path"])]

                if not downloaded_items:
                    continue

                await progress_message.edit_text(
                    f"Uploading batch {chunk_num}/{total_chunks}..."
                )

                # Prepare media group
                media_group = []
                for idx, item in enumerate(downloaded_items):
                    caption = f"Model: {self.model_name}\nItem: {i + idx + 1}/{total_items}" if idx == 0 else ""
                    if item["type"] == "photo":
                        media_group.append(InputMediaPhoto(media=item["file_path"], caption=caption))
                    else:
                        media_group.append(InputMediaVideo(media=item["file_path"], caption=caption))

                try:
                    if len(media_group) == 1:
                        single_item = downloaded_items[0]
                        caption = f"Model: {self.model_name}\nItem: {i + 1}/{total_items}"
                        if single_item["type"] == "photo":
                            await StreamBot.send_photo(chat_id=self.chat_id, photo=single_item["file_path"], caption=caption)
                        else:
                            await StreamBot.send_video(chat_id=self.chat_id, video=single_item["file_path"], caption=caption)
                    else:
                        await StreamBot.send_media_group(chat_id=self.chat_id, media=media_group)
                except Exception as e:
                    logger.error(f"Error uploading batch {chunk_num}: {e}")
                    await StreamBot.send_message(
                        chat_id=self.chat_id,
                        text=f"Failed to upload batch {chunk_num} due to an error: {e}"
                    )

                # Cleanup files for this batch to save disk space
                for item in downloaded_items:
                    try:
                        if os.path.exists(item["file_path"]):
                            os.remove(item["file_path"])
                    except Exception as ex:
                        logger.warning(f"Error deleting temporary file {item['file_path']}: {ex}")

        # Final cleanup of the directory
        try:
            if os.path.exists(self.temp_dir):
                os.rmdir(self.temp_dir)
        except Exception as ex:
            logger.warning(f"Error removing temporary directory {self.temp_dir}: {ex}")

        await progress_message.edit_text(f"Successfully processed and uploaded {total_items} media items for {self.model_name}!")

    async def download_file(self, session: aiohttp.ClientSession, url: str, local_path: str, item: dict) -> dict | None:
        abs_path = os.path.abspath(local_path)
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/120.0.0.0 Safari/537.36"
        }
        try:
            async with session.get(url, headers=headers, timeout=aiohttp.ClientTimeout(total=120)) as response:
                if response.status == 200:
                    async with aiofiles.open(abs_path, mode="wb") as f:
                        async for chunk in response.content.iter_chunked(64 * 1024):
                            await f.write(chunk)
                    if os.path.isfile(abs_path) and os.path.getsize(abs_path) > 0:
                        return {
                            "type": item["type"],
                            "file_path": abs_path,
                            "url": url
                        }
                else:
                    logger.warning(f"aiohttp failed to download {url}, status: {response.status}")
        except Exception as e:
            logger.error(f"Error downloading {url} with aiohttp: {e}")
            if os.path.exists(abs_path):
                try:
                    os.remove(abs_path)
                except Exception:
                    pass

        # Fallback using urllib.request
        def _download_urllib():
            req = urllib.request.Request(url, headers=headers)
            try:
                with urllib.request.urlopen(req, timeout=120) as resp:
                    if resp.status == 200:
                        with open(abs_path, "wb") as f:
                            while True:
                                chunk = resp.read(64 * 1024)
                                if not chunk:
                                    break
                                f.write(chunk)
                        return True
            except Exception as ex:
                logger.error(f"urllib error downloading {url}: {ex}")
                if os.path.exists(abs_path):
                    try:
                        os.remove(abs_path)
                    except Exception:
                        pass
            return False

        success = await asyncio.to_thread(_download_urllib)
        if success and os.path.isfile(abs_path) and os.path.getsize(abs_path) > 0:
            return {
                "type": item["type"],
                "file_path": abs_path,
                "url": url
            }

        if os.path.exists(abs_path):
            try:
                os.remove(abs_path)
            except Exception:
                pass
        return None
