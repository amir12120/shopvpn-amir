import os
import tempfile
import unittest
from io import BytesIO
from unittest import mock

os.environ.setdefault("BOT_TOKEN", "123:test")
os.environ.setdefault("OWNER_ID", "1")

import referral_image as ri  # noqa: E402

try:  # Pillow در CI سبک نصب نیست؛ بقیه‌ی تست‌ها بدون آن هم اجرا می‌شوند
    import types as _types

    import PIL.Image as _PILImage

    # تست‌های دیگر (مثل test_qr_delivery_fallback) در نبود Pillow یک MagicMock
    # در sys.modules می‌گذارند؛ آن را Pillow واقعی حساب نکن.
    HAVE_PIL = isinstance(_PILImage, _types.ModuleType) and hasattr(_PILImage, "new")
except Exception:  # pragma: no cover
    _PILImage = None
    HAVE_PIL = False


class ReferralImageTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        p = mock.patch.object(ri, "REFERRAL_IMAGE_PATH", os.path.join(self.tmp, "r.jpg"))
        p.start()
        self.addCleanup(p.stop)

    def _png(self, size=(400, 300)):
        if not HAVE_PIL:
            self.skipTest("Pillow not installed")
        buf = BytesIO()
        _PILImage.new("RGBA", size, (255, 0, 0, 128)).save(buf, format="PNG")
        return buf.getvalue()

    def test_save_read_remove(self):
        self.assertFalse(ri.has_image())
        ri.save_image_bytes(self._png())
        self.assertTrue(ri.has_image())
        self.assertTrue(ri.read_image().startswith(b"\xff\xd8"))  # JPEG
        self.assertTrue(ri.remove_image())
        self.assertFalse(ri.has_image())

    def test_invalid(self):
        with self.assertRaises(ValueError):
            ri.save_image_bytes(b"not an image")
        with self.assertRaises(ValueError):
            ri.save_image_bytes(b"")
        self.assertFalse(ri.has_image())

    def test_big_image_is_shrunk(self):
        if not HAVE_PIL:
            self.skipTest("Pillow not installed")
        ri.save_image_bytes(self._png((3000, 1000)))
        with _PILImage.open(BytesIO(ri.read_image())) as im:
            self.assertLessEqual(max(im.size), ri.MAX_SIDE)

    def test_caption_has_link(self):
        self.assertIn("https://t.me/x?start=ref1", ri.build_caption("https://t.me/x?start=ref1"))


if __name__ == "__main__":
    unittest.main()
