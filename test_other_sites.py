import asyncio
import aiohttp
import socket

async def test_site(url, name):
    print(f"\nTesting {name}: {url}")
    conn = aiohttp.TCPConnector(family=socket.AF_INET)
    try:
        async with aiohttp.ClientSession(connector=conn) as session:
            async with session.get(url, ssl=False, timeout=aiohttp.ClientTimeout(total=10)) as resp:
                print(f"  SUCCESS! Status: {resp.status}")
                return True
    except Exception as e:
        print(f"  ERROR: {type(e).__name__}")
        return False
    finally:
        await conn.close()

async def main():
    print("=" * 50)
    print("Testing Python HTTPS connectivity")
    print("=" * 50)

    results = {}
    results['Google'] = await test_site('https://www.google.com', 'Google')
    results['Yandex'] = await test_site('https://yandex.ru', 'Yandex')
    results['Telegram'] = await test_site('https://api.telegram.org', 'Telegram API')

    print("\n" + "=" * 50)
    print("RESULTS:")
    for name, success in results.items():
        status = "OK" if success else "FAIL"
        print(f"  {name}: {status}")

if __name__ == '__main__':
    asyncio.run(main())
