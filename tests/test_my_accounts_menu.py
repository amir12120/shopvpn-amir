# -*- coding: utf-8 -*-
"""دکمه‌ی «وضعیت اکانت‌های من» در منوی اصلی: ترتیب منو، متن خالی‌بودن و مسیر کانفیگ‌ها."""
import os
import pathlib
import re
import tempfile
import time
import unittest

os.environ.setdefault("BOT_TOKEN", "123:test")
os.environ.setdefault("OWNER_ID", "1")

import config  # noqa: E402

ROOT = pathlib.Path(__file__).resolve().parent.parent
_TMP = tempfile.mkdtemp(prefix="my_accounts_test_")
config.DB_PATH = os.path.join(_TMP, "bot.db")

from database import Database  # noqa: E402


def read(name: str) -> str:
    return (ROOT / name).read_text(encoding="utf-8")


class MyAccountsMenuTests(unittest.TestCase):
    def setUp(self):
        self.db = Database(os.path.join(_TMP, f"t{time.time_ns()}.db"))
        self.db.init_db(owner_id=1)

    def test_button_is_in_the_default_main_menu(self):
        order = self.db.get_menu_order()
        self.assertIn("btn_my_accounts", order)
        # کنار «حساب کاربری من» می‌نشیند، نه انتهای منو.
        self.assertEqual(order[order.index("btn_my_orders") + 1], "btn_my_accounts")
        self.assertEqual(self.db.get_setting("btn_my_accounts"), "📊 وضعیت اکانت‌های من")

    def test_existing_installs_get_the_button_without_losing_their_order(self):
        # نصب قدیمی: menu_order ذخیره‌شده بدون کلید جدید.
        self.db.set_setting("menu_order", '["btn_buy", "btn_test", "btn_my_orders"]')
        order = self.db.get_menu_order()
        self.assertEqual(order[:3], ["btn_buy", "btn_test", "btn_my_orders"])
        self.assertIn("btn_my_accounts", order)

    def test_menu_button_is_editable_from_the_admin_panel(self):
        import button_registry

        self.assertIn("btn_my_accounts", button_registry._group_valid_keys(self.db, "main_menu"))


class MyAccountsWiringTests(unittest.TestCase):
    def setUp(self):
        self.handlers = read("handlers_user.py")
        self.keyboards = read("keyboards.py")

    def test_button_builder_and_handlers_are_wired(self):
        self.assertIn("def item_my_accounts():", self.keyboards)
        self.assertIn('"btn_my_accounts": item_my_accounts,', self.keyboards)
        self.assertIn('db.get_setting("btn_my_accounts")', self.handlers)
        # همان دکمه از منوی شیشه‌ای بالا هم کار می‌کند.
        self.assertIn('elif key == "btn_my_accounts":', self.handlers)
        self.assertIn("await my_accounts(fake_message)", self.handlers)

    def test_progress_and_empty_state(self):
        self.assertIn('_account_status(', self.handlers)
        self.assertIn('tr("شما اکانتی برای نمایش ندارید.")', self.handlers)
        for needle in ("\u23f3 \u0631\u0648\u0632 \u0628\u0627\u0642\u06cc\u200c\u0645\u0627\u0646\u062f\u0647:",
                       "\U0001f50b \u062d\u062c\u0645 \u0628\u0627\u0642\u06cc\u200c\u0645\u0627\u0646\u062f\u0647:",
                       "\U0001f4ca \u0645\u0635\u0631\u0641:"):
            self.assertIn(needle, self.handlers)

    def test_configs_are_sent_as_tap_to_copy_code(self):
        self.assertIn('callback_data=f"accs:{b[\'cb_id\']}"', self.keyboards)
        self.assertIn('F.data.startswith("accs:")', self.handlers)
        # هر کانفیگ داخل <code> تا با یک لمس کپی شود.
        self.assertIn('block = f"<code>{html.escape(str(cfg))}</code>\\n\\n"', self.handlers)
        self.assertIn('tr(\"برای کپی، روی هر کانفیگ بزنید.\")', self.handlers)
        # دکمه‌ی بازگشت به همان لیست.
        self.assertIn('callback_data="accs:list"', self.keyboards)

    def test_refresh_handler_is_registered_before_the_generic_one(self):
        exact = self.handlers.index('F.data == "accs:list"')
        generic = self.handlers.index('F.data.startswith("accs:")')
        self.assertLess(exact, generic)


if __name__ == "__main__":
    unittest.main()
