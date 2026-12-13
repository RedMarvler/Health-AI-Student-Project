import base64
import io
from pathlib import Path

from PIL import Image, ImageDraw, ImageOps, ImageTk

BASE = Path(__file__).parent
DEFAULT = BASE / "Images" / "default.png"
DEFAULT_BG = "#9a9a9a"
STORE_SIZE = 128                     # photos are stored as 128x128 PNGs
LANCZOS = Image.Resampling.LANCZOS


def _circle(img, size):
    """Crop to a square, resize and cut out a smooth circle."""
    img = ImageOps.fit(img.convert("RGBA"), (size, size), LANCZOS)
    big = size * 4                                   # supersample for smooth edges
    mask = Image.new("L", (big, big), 0)
    ImageDraw.Draw(mask).ellipse((0, 0, big - 1, big - 1), fill=255)
    img.putalpha(mask.resize((size, size), LANCZOS))
    return img


def make_avatar(photo_b64, size):
    """Circular PhotoImage from a base64 photo; falls back to default.png."""
    img = None
    if photo_b64:
        try:
            img = Image.open(io.BytesIO(base64.b64decode(photo_b64)))
        except Exception:
            img = None
    if img is None:
        fg = Image.open(DEFAULT).convert("RGBA")
        inner = int(size * 0.7)
        fg = fg.resize((inner, inner), LANCZOS)
        img = Image.new("RGBA", (size, size), DEFAULT_BG)
        img.paste(fg, ((size - inner) // 2, (size - inner) // 2), fg)
    return ImageTk.PhotoImage(_circle(img, size))


def encode_photo(path):
    """Read an image file, crop/resize it and return it as a base64 PNG string."""
    img = ImageOps.exif_transpose(Image.open(path)).convert("RGBA")
    img = ImageOps.fit(img, (STORE_SIZE, STORE_SIZE), LANCZOS)
    buf = io.BytesIO()
    img.save(buf, "PNG", optimize=True)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def load_icon(path, size):
    """A small, smoothly resized PhotoImage (used for the gear icon)."""
    img = Image.open(path).convert("RGBA").resize((size, size), LANCZOS)
    return ImageTk.PhotoImage(img)
