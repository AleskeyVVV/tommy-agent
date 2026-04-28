import asyncio
import aiohttp
import ssl

# Тест 1: Базовое подключение
async def test_basic():
    print("=== ТЕСТ 1: Базовое подключение ===")
    try:
        async with aiohttp.ClientSession() as session:
            async with session.get('https://api.telegram.org', ssl=False, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                print(f"✅ Успешно! Статус: {resp.status}")
                return True
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

# Тест 2: С принудительным IPv4
async def test_ipv4():
    print("\n=== ТЕСТ 2: Принудительный IPv4 ===")
    conn = aiohttp.TCPConnector(family=socket.AF_INET)
    try:
        async with aiohttp.ClientSession(connector=conn) as session:
            async with session.get('https://api.telegram.org', ssl=False, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                print(f"✅ Успешно! Статус: {resp.status}")
                return True
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False
    finally:
        await conn.close()

# Тест 3: Проверка getMe через Bot API
async def test_bot_api():
    print("\n=== ТЕСТ 3: Bot API getMe ===")
    from dotenv import load_dotenv
    load_dotenv()
    token = os.getenv('TELEGRAM_BOT_TOKEN')

    try:
        url = f'https://api.telegram.org/bot{token}/getMe'
        async with aiohttp.ClientSession() as session:
            async with session.get(url, ssl=False, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                data = await resp.json()
                if data.get('ok'):
                    print(f"✅ Успешно! Бот: {data['result']['username']}")
                    return True
                else:
                    print(f"❌ Ошибка API: {data}")
                    return False
    except Exception as e:
        print(f"❌ Ошибка: {e}")
        return False

import os
import socket

async def main():
    print("Диагностика подключения к Telegram API\n")
    print("=" * 50)

    test1 = await test_basic()
    test2 = await test_ipv4()
    test3 = await test_bot_api()

    print("\n" + "=" * 50)
    print("РЕЗУЛЬТАТЫ:")
    print(f"Базовое подключение: {'✅' if test1 else '❌'}")
    print(f"IPv4 подключение: {'✅' if test2 else '❌'}")
    print(f"Bot API: {'✅' if test3 else '❌'}")

    if not test2 and test1:
        print("\n💡 РЕШЕНИЕ: Используйте принудительный IPv4 в боте!")

if __name__ == '__main__':
    asyncio.run(main())
