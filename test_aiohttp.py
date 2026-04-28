import asyncio
import ssl

# Отключаем SSL
ssl._create_default_https_context = ssl._create_unverified_context

import aiohttp

async def test():
    async with aiohttp.ClientSession(connector=aiohttp.TCPConnector(ssl=False)) as session:
        async with session.get('https://api.telegram.org/bot8418728540:AAF4UaK2TcimPU96n7BsvOnhduuieHqEK00/getMe') as resp:
            print(await resp.json())

asyncio.run(test())
