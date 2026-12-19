"""V43 — valida capturas do Washington Post e tenta recuperar a imagem original.

O FrontPages pode carregar a capa em um domínio/CDN diferente do domínio da
página. A captura de uma QWebEngineView fora da tela pode, em algumas máquinas,
produzir uma imagem branca. Este patch rejeita esse resultado e deixa o fluxo
existente baixar o recurso original usando o resolver/proxy/cookies já ativos.
"""
from __future__ import annotations

from io import BytesIO
from pathlib import Path

from PIL import Image

POST_NAME = "THE WASHINGTON POST"
_INSTALLED = False


def image_bytes_have_content(data: bytes) -> bool:
    """Retorna False para capturas vazias/brancas; não exige OCR/Tesseract."""
    if not data:
        return False
    try:
        with Image.open(BytesIO(data)) as source:
            image = source.convert("RGB")
            image.thumbnail((96, 128), Image.Resampling.BILINEAR)
            pixels = [image.getpixel((x, y)) for y in range(image.height) for x in range(image.width)]
    except Exception:
        return False
    return _pixels_have_content(pixels)


def image_file_has_content(path: Path | str) -> bool:
    try:
        with Image.open(Path(path)) as source:
            image = source.convert("RGB")
            image.thumbnail((96, 128), Image.Resampling.BILINEAR)
            pixels = [image.getpixel((x, y)) for y in range(image.height) for x in range(image.width)]
    except Exception:
        return False
    return _pixels_have_content(pixels)


def _pixels_have_content(pixels) -> bool:
    if not pixels:
        return False
    ink = 0
    tones = set()
    for red, green, blue in pixels:
        luminance = (299 * red + 587 * green + 114 * blue) // 1000
        tones.add(luminance // 16)
        saturation = max(red, green, blue) - min(red, green, blue)
        if luminance < 242 or (saturation > 24 and luminance < 249):
            ink += 1
    # Uma capa real tem masthead, texto e imagens. Um retângulo branco ou uma
    # captura sem conteúdo não deve ser aceito como candidata, mesmo com tamanho válido.
    return ink >= max(12, int(len(pixels) * 0.003)) and len(tones) >= 2


def _is_direct_image_url(value: str) -> bool:
    value = str(value or "").strip().lower().split("?", 1)[0]
    return value.startswith(("https://", "http://")) and any(
        extension in value for extension in (".webp", ".jpg", ".jpeg", ".png")
    )


def install_covers_post_image_recovery_patch(covers_ui) -> None:
    """Instala validação/fallback apenas para Washington Post, sem tocar no Gmail."""
    global _INSTALLED
    cls = covers_ui.MainWindow
    if _INSTALLED or getattr(cls, "_covers_post_image_recovery_installed", False):
        _INSTALLED = True
        return

    original_web_resolved = cls._web_resolved
    original_candidate_ready = cls._web_candidate_ready

    def web_resolved(self, entry, resolver, url, err, generation, one_done):
        if entry.name != POST_NAME:
            return original_web_resolved(
                self, entry, resolver, url, err, generation, one_done
            )

        captured = getattr(resolver, "last_browser_capture", b"") or b""
        if captured and not image_bytes_have_content(captured):
            # A V42 pode capturar uma janela fora do viewport e retornar apenas
            # pixels brancos. Limpa o resultado para o handler anterior usar a
            # URL WEBP original via download_image (Proxy Geral + referer + cookies).
            resolver.last_browser_capture = b""
            asset_url = str(
                getattr(resolver, "last_browser_capture_url", "") or url or ""
            ).strip()
            if _is_direct_image_url(asset_url):
                url = asset_url
        return original_web_resolved(
            self, entry, resolver, url, err, generation, one_done
        )

    def candidate_ready(self, self_, entry, resolver, candidate, generation, one_done):
        if entry.name != POST_NAME:
            return original_candidate_ready(
                self_, entry, resolver, candidate, generation, one_done
            )

        path = getattr(candidate, "path", None)
        if not path or not Path(path).is_file() or not image_file_has_content(path):
            try:
                if path:
                    Path(path).unlink(missing_ok=True)
            except Exception:
                pass
            entry.status = (
                "Falha: o FrontPages retornou uma imagem vazia ou inválida; "
                "nenhuma capa incorreta foi selecionada"
            )
            self_._refresh_list()
            if getattr(self_, "current_entry", None) is entry:
                self_._show_entry()
            one_done()
            return

        asset_url = str(getattr(candidate, "source_url", "") or "")
        page_url = str(getattr(resolver, "last_referer", "") or "")
        if page_url and "frontpages.com" in page_url.lower():
            # Mantém a URL real do arquivo para diagnóstico, mas usa a página
            # de origem para rotular a fonte corretamente na interface.
            candidate.source_asset_url = asset_url
            candidate.source_url = page_url

        result = original_candidate_ready(
            self_, entry, resolver, candidate, generation, one_done
        )

        # O OCR/Tesseract é opcional no pacote Windows. Confiança 0% sem OCR
        # não deve ser apresentada como se fosse uma avaliação negativa da capa.
        try:
            from monitor_noticias.capas_tool.app.ocr import _tesseract_exe
            ocr_available = _tesseract_exe() is not None
        except Exception:
            ocr_available = False
        if not ocr_available and getattr(candidate, "confidence", 0) == 0:
            entry.status = str(entry.status or "").replace(
                "confiança 0%", "OCR indisponível • confiança não calculada"
            )
            entry.automatic_status = entry.status
            self_._refresh_list()
            if getattr(self_, "current_entry", None) is entry:
                self_._show_entry()
        return result

    cls._web_resolved = web_resolved
    cls._web_candidate_ready = candidate_ready
    cls._covers_post_image_recovery_installed = True
    _INSTALLED = True
