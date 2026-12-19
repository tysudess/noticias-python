from io import BytesIO

from PIL import Image, ImageDraw

from monitor_noticias.ui.covers_frontpages_browser_capture_patch import (
    _has_usable_cover_image,
)


def _png(image):
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_rejects_full_white_capture():
    image = Image.new("RGB", (900, 1400), "white")
    assert not _has_usable_cover_image(_png(image))


def test_rejects_uniform_placeholder():
    image = Image.new("RGB", (900, 1400), (238, 238, 238))
    assert not _has_usable_cover_image(_png(image))


def test_accepts_newspaper_like_page_with_content():
    image = Image.new("RGB", (900, 1400), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((45, 35, 855, 190), fill=(20, 20, 20))
    draw.rectangle((60, 220, 840, 240), fill=(45, 45, 45))
    for row in range(18):
        y = 300 + row * 48
        for col in range(3):
            x = 55 + col * 270
            draw.rectangle((x, y, x + 220 - (row % 4) * 17, y + 5), fill=(35 + (row % 8) * 18,)*3)
            draw.rectangle((x, y + 12, x + 205, y + 16), fill=(110, 110, 110))
    draw.rectangle((520, 285, 835, 580), fill=(45, 75, 105))
    assert _has_usable_cover_image(_png(image))


def test_rejects_small_image_even_if_colorful():
    image = Image.new("RGB", (100, 120), "white")
    draw = ImageDraw.Draw(image)
    draw.rectangle((5, 5, 95, 115), fill="black")
    assert not _has_usable_cover_image(_png(image))
