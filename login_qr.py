import asyncio
import getpass
import os
import tempfile

import qrcode
from telethon.errors import SessionPasswordNeededError

from common import make_client


def show_qr(url):
    # картинкой — консольный QR часто не сканируется из-за шрифта
    import qrcode.image.svg
    path = os.path.join(tempfile.gettempdir(), "tg_login_qr.svg")
    img = qrcode.make(url, image_factory=qrcode.image.svg.SvgFillImage, box_size=20)
    img.save(path)
    os.startfile(path)


async def main():
    client = make_client()
    await client.connect()
    if await client.is_user_authorized():
        me = await client.get_me()
        print(f"Уже вошёл как {me.first_name}.")
        return

    print("Телефон: Настройки -> Устройства -> Подключить устройство, отсканируй QR.")
    qr = await client.qr_login()
    while True:
        show_qr(qr.url)
        try:
            await qr.wait(timeout=60)
            break
        except asyncio.TimeoutError:
            print("QR устарел, показываю новый...")
            await qr.recreate()
        except SessionPasswordNeededError:
            await client.sign_in(password=getpass.getpass("Облачный пароль (2FA): "))
            break

    me = await client.get_me()
    print(f"\nГотово, вошёл как {me.first_name} (@{me.username}). Окно можно закрыть.")
    await client.disconnect()


asyncio.run(main())
input("Enter чтобы выйти...")
