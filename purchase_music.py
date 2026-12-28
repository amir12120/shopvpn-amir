# -*- coding: utf-8 -*-
"""موزیک حین خرید (MY-VPN).

هر کاربر می‌تواند از «حساب کاربری من ← 🎵 موسیقی خرید» یکی از آهنگ‌های آماده را
انتخاب کند یا موسیقی را خاموش کند. وقتی کاربر خرید یک محصول را شروع می‌کند
(دکمه‌ی «ادامه و انتخاب پرداخت»)، آهنگ انتخابی‌اش یک‌بار به‌صورت پیام صوتی
(sendAudio) برایش ارسال می‌شود تا هنگام خرید گوش کند. تلگرام اجازه‌ی پخش خودکار
صدا از طرف ربات را نمی‌دهد؛ پس آهنگ به‌شکل پیام قابل‌پخش فرستاده می‌شود.

انتخاب در ستون users.purchase_music نگه داشته می‌شود:
  ''        → پیش‌فرض (آهنگ اول)
  'off'     → بدون موسیقی
  '<id>'    → شناسه‌ی یکی از TRACKS
"""

import asyncio
import logging
import os

from aiogram.types import FSInputFile, InlineKeyboardButton, InlineKeyboardMarkup

from i18n import tr

logger = logging.getLogger("purchase_music")

MUSIC_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "assets", "music")

DEFAULT_TRACK_ID = "chill"
OFF_CHOICE = "off"

TRACKS = (
    {
        "id": "chill",
        "file": "chill.mp3",
        "label_fa": "🎵 آرام (Lo-Fi)",
        "title": "MY-VPN Chill",
        "performer": "MY-VPN",
    },
    {
        "id": "energy",
        "file": "energy.mp3",
        "label_fa": "⚡ پرانرژی (الکترونیک)",
        "title": "MY-VPN Energy",
        "performer": "MY-VPN",
    },
    {
        "id": "ambient",
        "file": "ambient.mp3",
        "label_fa": "🌙 آرامش‌بخش (Ambient)",
        "title": "MY-VPN Ambient",
        "performer": "MY-VPN",
    },
)


def track_ids() -> tuple:
    return tuple(t["id"] for t in TRACKS)


def _track(track_id):
    for track in TRACKS:
        if track["id"] == track_id:
            return track
    return None


def normalize_choice(value) -> str:
    """ورودی را به مقدار معتبر ('off'، شناسه‌ی آهنگ یا '' برای پیش‌فرض) تبدیل می‌کند."""
    value = str(value or "").strip().lower()
    if value in ("off", "none", "0"):
        return OFF_CHOICE
    if value in track_ids():
        return value
    return ""


def get_choice(db, user_id: int) -> str:
    try:
        raw = db.get_user_purchase_music(user_id)
    except Exception:
        logger.debug("خواندن انتخاب موسیقی خرید ناموفق بود", exc_info=True)
        raw = ""
    return normalize_choice(raw)


def set_choice(db, user_id: int, choice) -> bool:
    return bool(db.set_user_purchase_music(user_id, normalize_choice(choice)))


def effective_track(db, user_id: int):
    """آهنگی که واقعاً هنگام خرید ارسال می‌شود؛ None یعنی موسیقی خاموش است."""
    choice = get_choice(db, user_id)
    if choice == OFF_CHOICE:
        return None
    return _track(choice or DEFAULT_TRACK_ID)


def track_label(track) -> str:
    return tr(track["label_fa"])


def current_label(db, user_id: int) -> str:
    track = effective_track(db, user_id)
    return track_label(track) if track else tr("🔕 بدون موسیقی")


def menu_text(db, user_id: int) -> str:
    return (
        tr("🎵 موسیقی خرید") + "\n\n"
        + tr("وقتی خرید را شروع کنی، آهنگ انتخابی‌ات به‌صورت پیام صوتی برایت ارسال می‌شود.") + "\n"
        + tr("🎧 موسیقی فعلی:") + " " + current_label(db, user_id)
    )


def purchase_music_kb(db, user_id: int) -> InlineKeyboardMarkup:
    choice = get_choice(db, user_id)
    rows = []
    for track in TRACKS:
        mark = "✅ " if choice == track["id"] else ""
        rows.append([InlineKeyboardButton(
            text=mark + track_label(track), callback_data=f"music:set:{track['id']}",
        )])
    off_mark = "✅ " if choice == OFF_CHOICE else ""
    rows.append([InlineKeyboardButton(
        text=off_mark + tr("🔕 بدون موسیقی"), callback_data=f"music:set:{OFF_CHOICE}",
    )])
    rows.append([InlineKeyboardButton(text=tr("⬅️ بازگشت به حساب کاربری"), callback_data="acct:hub")])
    return InlineKeyboardMarkup(inline_keyboard=rows)


async def send_purchase_music(bot, db, user_id: int, chat_id: int, state=None, key: str = "") -> bool:
    """آهنگ انتخابی کاربر را هنگام شروع خرید یک‌بار می‌فرستد.

    اگر state و key داده شوند، برای یک خرید (همان product/quantity) فقط یک‌بار
    ارسال می‌شود تا با برگشت بین مراحل خرید، آهنگ تکرار نشود.
    هرگز استثنا نمی‌اندازد؛ خطای تلگرام نباید جلوی خرید را بگیرد.
    """
    sent_key = f"music:{key}" if key else ""
    if state is not None and sent_key:
        try:
            data = await state.get_data()
        except Exception:
            data = {}
        if data.get("purchase_music_key") == sent_key:
            return False
    try:
        track = await asyncio.to_thread(effective_track, db, user_id)
    except Exception:
        logger.debug("تشخیص آهنگ خرید ناموفق بود", exc_info=True)
        return False
    if not track:
        return False
    path = os.path.join(MUSIC_DIR, track["file"])
    cache_key = f"purchase_music_file_{track['id']}"
    caption = tr("🎵 موسیقی خرید MY-VPN")
    try:
        cached_id = (await asyncio.to_thread(db.get_setting, cache_key, "") or "").strip()
    except Exception:
        cached_id = ""
    sent = None
    if cached_id:
        try:
            sent = await bot.send_audio(
                chat_id, cached_id, title=track["title"], performer=track["performer"], caption=caption,
            )
        except Exception:
            # file_id قدیمی/نامعتبر است؛ از نو آپلود می‌کنیم.
            cached_id = ""
    if sent is None:
        if not os.path.isfile(path):
            logger.warning("فایل موسیقی خرید پیدا نشد: %s", path)
            return False
        try:
            sent = await bot.send_audio(
                chat_id,
                FSInputFile(path),
                title=track["title"],
                performer=track["performer"],
                caption=caption,
            )
        except Exception:
            logger.warning("ارسال موسیقی خرید برای کاربر %s ناموفق بود", user_id, exc_info=True)
            return False
        # file_id آپلودشده را کش می‌کنیم تا ارسال‌های بعدی آنی و بدون آپلود دوباره باشند.
        try:
            audio = getattr(sent, "audio", None)
            file_id = getattr(audio, "file_id", "") if audio is not None else ""
            if file_id:
                await asyncio.to_thread(db.set_setting, cache_key, file_id)
        except Exception:
            logger.debug("ذخیره‌ی file_id موسیقی خرید ناموفق بود", exc_info=True)
    if state is not None and sent_key:
        try:
            await state.update_data(purchase_music_key=sent_key)
        except Exception:
            pass
    return True
