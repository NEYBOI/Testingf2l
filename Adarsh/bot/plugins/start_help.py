# Start / help / scraping handler for Fapello, DesiHub & X.com
import logging
from pyrogram import filters
from Adarsh.bot import StreamBot
from Adarsh.utils.multisite_scraper import MultiSiteScraper
from Adarsh.utils.media_pipeline import MediaPipeline

logger = logging.getLogger(__name__)

HELP_TEXT = """
👋 **Welcome to the Multi-Site Media Scraper Telegram Bot!**

I can scrape and download all high-quality images & videos from **fapello.com**, **desihub.tv**, and **x.com (Twitter)** in their original quality!

**How to use me:**
- **Fapello:** Send a model link (e.g. `https://fapello.com/raushan-a2/`) or username (e.g. `raushan-a2`).
- **DesiHub:** Send a post link (e.g. `https://desihub.tv/post/sexy-babe...`) or index/explore page.
- **X.com (Twitter):** Send any tweet status link (e.g. `https://x.com/username/status/12345...`).

I will search, download, and upload the media in clean, high-quality albums of 10 items.
"""

@StreamBot.on_message(filters.command('start') & filters.private)
async def start_handler(bot, message):
    await message.reply_text(
        text=HELP_TEXT,
        disable_web_page_preview=True
    )

@StreamBot.on_message(filters.command('help') & filters.private)
async def help_handler(bot, message):
    await message.reply_text(
        text=HELP_TEXT,
        disable_web_page_preview=True
    )

@StreamBot.on_message(filters.text & filters.private)
async def message_handler(bot, message):
    text = message.text.strip()
    if text.startswith("/"):
        return

    # Initialize multisite scraper
    scraper = MultiSiteScraper(text)
    model_name = scraper.get_model_name()

    if not model_name:
        await message.reply_text("Could not extract a valid model name or post from your input.")
        return

    progress_message = await message.reply_text(f"🔍 Analyzing '{model_name}' on {scraper.site_type.upper()}...")

    try:
        # Define progress callback
        async def scraper_progress(msg):
            try:
                await progress_message.edit_text(f"🔍 {msg}")
            except Exception:
                pass

        media_list = await scraper.scrape_media_links(progress_callback=scraper_progress)
        
        if not media_list:
            await progress_message.edit_text(f"No media found or '{model_name}' does not exist.")
            return

        # Pass to download/upload pipeline
        pipeline = MediaPipeline(media_list, message.chat.id, model_name)
        await pipeline.run(progress_message)

    except Exception as e:
        logger.error(f"Error handling request: {e}", exc_info=True)
        try:
            await progress_message.edit_text(f"An error occurred during scraping: {e}")
        except Exception:
            pass
