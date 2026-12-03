from pathlib import Path

from mcp.server.fastmcp import FastMCP
from telethon.tl.types import User
from telethon.utils import get_display_name

from common import make_client

mcp = FastMCP("telegram")
_client = None


async def client():
    global _client
    if _client is None:
        _client = make_client()
        await _client.connect()
        if not await _client.is_user_authorized():
            _client = None
            raise RuntimeError("Сессия не авторизована — запусти login.py")
    return _client


def allowed(entity):
    """Только личные чаты с людьми: без групп, каналов и ботов."""
    return isinstance(entity, User) and not entity.bot


async def resolve(chat: str):
    """Чат по id, @username или части имени из списка диалогов."""
    c = await client()
    s = chat.strip()
    if s.lstrip("-").isdigit() or s.startswith("@"):
        entity = await c.get_entity(int(s) if s.lstrip("-").isdigit() else s)
        if not allowed(entity):
            raise PermissionError("Доступ только к личным чатам — группы, каналы и боты закрыты")
        return entity

    needle = s.lower()
    matches = [d async for d in c.iter_dialogs(limit=300)
               if allowed(d.entity) and needle in (d.name or "").lower()]
    exact = [d for d in matches if d.name.lower() == needle]
    if len(exact) == 1:
        return exact[0].entity
    if len(matches) == 1:
        return matches[0].entity
    if not matches:
        raise ValueError(f"Чат «{chat}» не найден")
    names = "\n".join(f"{d.id}: {d.name}" for d in matches[:15])
    raise ValueError(f"Несколько чатов подходят под «{chat}», уточни id:\n{names}")


def fmt(m, me_id):
    who = "Я" if m.sender_id == me_id else get_display_name(m.sender) or str(m.sender_id)
    text = m.text or ("[медиа]" if m.media else "")
    reply = f" (ответ на #{m.reply_to_msg_id})" if m.reply_to_msg_id else ""
    return f"#{m.id} {m.date:%d.%m %H:%M} {who}{reply}: {text}"


@mcp.tool()
async def list_chats(limit: int = 30, unread_only: bool = False) -> str:
    """Последние личные диалоги: id, имя, число непрочитанных, последнее сообщение."""
    c = await client()
    out = []
    async for d in c.iter_dialogs(limit=300):
        if not allowed(d.entity):
            continue
        if unread_only and not d.unread_count:
            continue
        last = (d.message.text or "[медиа]")[:80].replace("\n", " ") if d.message else ""
        unread = f" [{d.unread_count} непр.]" if d.unread_count else ""
        out.append(f"{d.id}: {d.name}{unread} — {last}")
        if len(out) >= limit:
            break
    return "\n".join(out) or "Пусто"


@mcp.tool()
async def read_messages(chat: str, limit: int = 20) -> str:
    """Последние сообщения чата (старые сверху). chat: id, @username или имя."""
    c = await client()
    entity = await resolve(chat)
    me = await c.get_me()
    msgs = [m async for m in c.iter_messages(entity, limit=limit)]
    title = get_display_name(entity)
    return f"Чат: {title}\n" + "\n".join(fmt(m, me.id) for m in reversed(msgs))


@mcp.tool()
async def send_message(chat: str, text: str, reply_to: int | None = None) -> str:
    """Отправить сообщение от имени пользователя. reply_to — номер сообщения для ответа."""
    c = await client()
    entity = await resolve(chat)
    m = await c.send_message(entity, text, reply_to=reply_to)
    return f"Отправлено в «{get_display_name(entity)}» (#{m.id})"


@mcp.tool()
async def send_file(chat: str, path: str, caption: str = "", reply_to: int | None = None) -> str:
    """Отправить файл с компьютера (как документ) от имени пользователя. path — полный путь к файлу."""
    c = await client()
    entity = await resolve(chat)
    if not Path(path).is_file():
        raise FileNotFoundError(f"Файл не найден: {path}")
    m = await c.send_file(entity, path, caption=caption or None, reply_to=reply_to, force_document=True)
    return f"Файл отправлен в «{get_display_name(entity)}» (#{m.id})"


@mcp.tool()
async def mark_read(chat: str) -> str:
    """Отметить чат прочитанным."""
    c = await client()
    entity = await resolve(chat)
    await c.send_read_acknowledge(entity)
    return "Ок"


if __name__ == "__main__":
    mcp.run()
