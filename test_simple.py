import asyncio
import aiohttp
import socket

async def test_ipv4():
    print("Testing IPv4 connection to Telegram API...")
    conn = aiohttp.TCPConnector(
        family=socket.AF_INET,
        force_close=True,
        enable_cleanup_closed=True
    )
    try:
        async with aiohttp.ClientSession(connector=conn) as session:
            async with session.get(
                'https://api.telegram.org',
                ssl=False,
                timeout=aiohttp.ClientTimeout(total=15)
            ) as resp:
                print(f"SUCCESS! Status: {resp.status}")
                text = await resp.text()
                print(f"Response: {text[:100]}...")
                return True
    except asyncio.TimeoutError:
        print("ERROR: Timeout")
        return False
    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")
        return False
    finally:
        await conn.close()

async def test_dns():
    print("\nTesting DNS resolution...")
    try:
        # IPv4 only
        info = socket.getaddrinfo('api.telegram.org', 443, socket.AF_INET, socket.SOCK_STREAM)
        print(f"DNS results (IPv4): {info}")
        return True
    except Exception as e:
        print(f"DNS ERROR: {e}")
        return False

async def main():
    await test_dns()
    print()
    await test_ipv4()

if __name__ == '__main__':
    asyncio.run(main())
