import asyncio
import json

from common import CONFIG, load_config, make_client


async def main():
    client = make_client()
    await client.start()  # спросит телефон, код из Telegram и облачный пароль, если есть
    me = await client.get_me()
    print(f"\nГотово, вошёл как {me.first_name} (@{me.username}). Окно можно закрыть.")
    await client.disconnect()


if not load_config():
    print("api_id и api_hash берутся на https://my.telegram.org -> API development tools")
    api_id = input("api_id: ").strip()
    api_hash = input("api_hash: ").strip()
    CONFIG.write_text(json.dumps({"api_id": int(api_id), "api_hash": api_hash}), encoding="utf-8")

asyncio.run(main())
input("Enter чтобы выйти...")
