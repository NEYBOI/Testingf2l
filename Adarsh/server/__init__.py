# Minimal aiohttp web server to bind to PORT and keep Render service alive
from aiohttp import web

async def homepage(request):
    return web.Response(text="Fapello Scraper Bot is running 24/7!")

async def web_server():
    app = web.Application()
    app.router.add_get('/', homepage)
    return app
