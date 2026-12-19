from __future__ import annotations

import ast
import re
import sys
from pathlib import Path

TARGET = Path("src/monitor_noticias/ui/covers_frontpages_browser_capture_patch.py")
MARKER = "_CENTRAL_WP_CAPTURE_VALIDATION_V2"

HELPER = r'''
def _has_usable_cover_image(image_bytes: bytes) -> bool:
    """Retorna False para PNG/JPEG branco, vazio, placeholder ou cor uniforme."""
    try:
        if not image_bytes:
            return False
        with Image.open(BytesIO(image_bytes)) as original:
            if original.width < 300 or original.height < 450:
                return False
            sample = original.convert("L").resize((48, 64), Image.Resampling.LANCZOS)
            values = list(sample.getdata())
        if not values:
            return False
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / len(values)
        tones = {value // 12 for value in values}
        non_white = sum(value < 245 for value in values)
        return len(tones) >= 8 and non_white >= 24 and variance >= 45.0
    except Exception:
        return False


def _has_usable_cover_file(path: Path) -> bool:
    try:
        with Image.open(Path(path)) as image:
            if image.width < 300 or image.height < 450:
                return False
            sample = image.convert("L").resize((48, 64), Image.Resampling.LANCZOS)
            values = list(sample.getdata())
        if not values:
            return False
        mean = sum(values) / len(values)
        variance = sum((value - mean) ** 2 for value in values) / len(values)
        tones = {value // 12 for value in values}
        non_white = sum(value < 245 for value in values)
        return len(tones) >= 8 and non_white >= 24 and variance >= 45.0
    except Exception:
        return False

'''

FINISH_METHOD = r'''def _finish_browser_capture(
    resolver: RobustFrontPageResolver,
    data: dict,
    generation: int,
) -> None:
    if not resolver._active(generation):
        return

    url = str(data.get("url", "") or "").strip()
    image_bytes = _decode_data_url(str(data.get("dataUrl", "") or ""))

    # O canvas HTML pode falhar por CORS; a captura da janela fora da tela também
    # pode ser branca. Nenhuma dessas imagens deve ser declarada como capa válida.
    if image_bytes and not _has_usable_cover_image(image_bytes):
        image_bytes = b""

    if not image_bytes:
        rendered = _grab_rendered_image(resolver, data.get("rect", {}) or {})
        if _has_usable_cover_image(rendered):
            image_bytes = rendered

    if _has_usable_cover_image(image_bytes):
        resolver.last_browser_capture = image_bytes
        resolver.last_browser_capture_url = url or resolver.last_referer
        resolver._success(url or resolver.last_referer, generation)
        return

    # Importante: sem captura íntegra, completamos a navegação com a URL real
    # encontrada no DOM. _web_resolved seguirá pelo download normal do Central,
    # usando Proxy Geral, Referer e cookies Chromium. Não salva uma tela branca.
    resolver.last_browser_capture = b""
    resolver.last_browser_capture_url = ""
    resolver.last_capture_rejection = "captura do navegador vazia; tentando baixar a imagem original"
    resolver._success(url or resolver.last_referer, generation)


'''


def main() -> int:
    if not TARGET.is_file():
        print(f"ERRO: execute este script na raiz do repositório noticias-python. Arquivo não encontrado: {TARGET}")
        return 2
    source = TARGET.read_text(encoding="utf-8")
    if MARKER in source:
        print("A correção V2 já está aplicada; nenhum arquivo foi alterado.")
        return 0

    # Insere os validadores depois dos imports e antes do primeiro código funcional.
    anchor = "_INSTALLED = False\n"
    if source.count(anchor) != 1:
        raise RuntimeError("Não encontrei exatamente um bloco _INSTALLED = False; arquivo não foi gravado.")
    source = source.replace(anchor, anchor + "\n" + HELPER, 1)

    start = source.find("def _finish_browser_capture(")
    end = source.find("def _handle_capture_result(", start)
    if start < 0 or end < 0:
        raise RuntimeError("Não encontrei os limites de _finish_browser_capture/_handle_capture_result; arquivo não foi gravado.")
    source = source[:start] + FINISH_METHOD + source[end:]

    # Capturas geradas via JS também passam pela validação antes de chegarem ao OCR.
    marker = '    """Salva a captura do Chromium e executa a mesma validação OCR."""\n'
    if source.count(marker) != 1:
        raise RuntimeError("Não encontrei o início de _save_capture_and_score; arquivo não foi gravado.")
    source = source.replace(
        marker,
        marker + '\n    if not _has_usable_cover_image(image_bytes):\n        raise RuntimeError("Captura do navegador vazia/branca; arquivo não será aceito como capa.")\n',
        1,
    )

    # A rota de download direto (fallback depois de captura rejeitada) também não
    # pode aceitar uma imagem em branco só porque o arquivo abriu como PNG/JPEG.
    install_anchor = "def install_covers_browser_capture_patch() -> None:\n"
    if source.count(install_anchor) != 1:
        raise RuntimeError("Não encontrei o instalador do patch de captura; arquivo não foi gravado.")
    installer_path = Path(__file__).with_name("download_validation_installer.txt")
    if not installer_path.is_file():
        raise RuntimeError("Arquivo auxiliar download_validation_installer.txt não encontrado.")
    installer = installer_path.read_text(encoding="utf-8")
    source = source.replace(install_anchor, installer + "\n" + install_anchor, 1)
    source = source.replace(
        install_anchor,
        install_anchor + "    " + MARKER + " = True\n",
        1,
    )
    install_end = source.rfind("    _INSTALLED = True\n")
    if install_end < 0:
        raise RuntimeError("Não encontrei o final do instalador para ativar a validação do download.")
    source = source[:install_end] + "    _install_wapo_download_validation()\n" + source[install_end:]

    # A proteção é instalada no mesmo ponto de inicialização que já instala a captura.
    # Mantém todos os demais jornais e caminhos sem alteração.
    write_text = source
    ast.parse(write_text)
    TARGET.write_text(write_text, encoding="utf-8", newline="")
    print(f"Correção aplicada: {TARGET}")
    print("Captura branca é rejeitada; o Windows retorna ao download real com Proxy/Referer/cookies Chromium.")
    print("O OCR não é usado para decidir se os pixels estão vazios.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
