from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

from monitor_noticias.ui.covers_post_image_recovery_patch import (
    image_bytes_have_content,
    image_file_has_content,
    _is_direct_image_url,
)


def _png_with_print() -> bytes:
    image = Image.new("RGB", (700, 1000), "white")
    draw = ImageDraw.Draw(image)
    # Masthead, linhas de texto e blocos editoriais semelhantes a uma capa.
    draw.rectangle((35, 30, 665, 112), outline="black", width=5)
    for y in range(160, 920, 24):
        draw.line((45, y, 420 if y % 48 else 650, y), fill=(25, 25, 25), width=3)
    draw.rectangle((450, 170, 650, 520), fill=(40, 80, 120))
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    return buffer.getvalue()


def test_rejects_blank_white_capture():
    buffer = BytesIO()
    Image.new("RGB", (1200, 1600), "white").save(buffer, format="PNG")
    assert not image_bytes_have_content(buffer.getvalue())


def test_accepts_newspaper_like_image_without_requiring_ocr():
    assert image_bytes_have_content(_png_with_print())


def test_rejects_invalid_image_bytes():
    assert not image_bytes_have_content(b"not-an-image")


def test_file_validator_checks_actual_pixels(tmp_path: Path):
    path = tmp_path / "cover.png"
    path.write_bytes(_png_with_print())
    assert image_file_has_content(path)
    Image.new("RGB", (900, 1300), "white").save(path, format="PNG")
    assert not image_file_has_content(path)


def test_patch_has_no_apps_script_or_other_newspaper_coupling():
    source = Path(__file__).parents[2] / "src/monitor_noticias/ui/covers_post_image_recovery_patch.py"
    text = source.read_text(encoding="utf-8")
    assert "THE WASHINGTON POST" in text
    assert "last_browser_capture" in text
    assert "last_referer" in text
    assert "Apps Script" not in text


def test_only_retries_a_direct_image_url_not_the_article_page():
    assert _is_direct_image_url("https://www.frontpages.com/g/2026/12/18/the-washington-post-cover.webp")
    assert not _is_direct_image_url("https://www.frontpages.com/the-washington-post/")


def test_accepts_grayscale_newspaper_page():
    image = Image.new("RGB", (700, 1000), "white")
    draw = ImageDraw.Draw(image)
    for y in range(80, 920, 22):
        draw.line((35, y, 660 if y % 44 else 510, y), fill=(20, 20, 20), width=3)
    buffer = BytesIO()
    image.save(buffer, format="PNG")
    assert image_bytes_have_content(buffer.getvalue())
