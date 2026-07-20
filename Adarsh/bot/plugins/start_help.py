# Fapello Scraper Bot start / help / scraping handler
import logging
from pyrogram import filters
from Adarsh.bot import StreamBot
from Adarsh.utils.fapello_scraper import FapelloScraper
from Adarsh.utils.media_pipeline import MediaPipeline

logger = logging.getLogger(__name__)

HELP_TEXT = """
👋 **Welcome to the Fapello Scraper Telegram Bot!**

I can scrape and download all images & videos of any model from fapello.com in their original quality!

**How to use me:**
- Simply send a fapello model link (e.g., `https://fapello.com/raushan-a2/`)
- Or simply send the model username (e.g., `raushan-a2`)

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

    # Extract model name
    scraper = FapelloScraper(text)
    model_name = scraper.model_name

    if not model_name:
        await message.reply_text("Could not extract a valid model name from your input. Please provide a valid fapello link or username.")
        return

    progress_message = await message.reply_text(f"🔍 Analyzing model '{model_name}' on Fapello...")

    try:
        # Define progress callback
        async def scraper_progress(msg):
            try:
                await progress_message.edit_text(f"🔍 {msg}")
            except Exception:
                pass

        media_list = await scraper.scrape_media_links(progress_callback=scraper_progress)
        
        if not media_list:
            await progress_message.edit_text(f"No media found or model '{model_name}' does not exist.")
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
