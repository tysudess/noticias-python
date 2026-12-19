from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parent
TARGET = ROOT / "src/monitor_noticias/ui/covers_reference_page.py"
MARKER = "install_covers_post_image_recovery_patch(covers_ui)"
ANCHOR = "            window = ReferenceCoversWindow()\n"
INSERT = '''            # V43: rejeita capturas brancas do Washington Post e tenta o arquivo
            # original com o resolver/proxy/cookies já configurados.
            from monitor_noticias.capas_tool.app import ui as covers_ui
            from monitor_noticias.ui.covers_post_image_recovery_patch import (
                install_covers_post_image_recovery_patch,
            )
            install_covers_post_image_recovery_patch(covers_ui)

'''


def main() -> int:
    if not TARGET.is_file():
        print(f"ERRO: não encontrei {TARGET.relative_to(ROOT)}. Execute na raiz do repositório noticias-python.")
        return 2
    source = TARGET.read_text(encoding="utf-8")
    if MARKER in source:
        print("Integração V43 já está instalada; nenhum arquivo foi alterado.")
        return 0
    if source.count(ANCHOR) != 1:
        print("ERRO: o ponto de integração esperado não foi encontrado uma única vez. Nada foi alterado.")
        return 3
    TARGET.write_text(source.replace(ANCHOR, INSERT + ANCHOR, 1), encoding="utf-8")
    print("Correção Windows aplicada em covers_reference_page.py.")
    print("Arquivos novos do ZIP precisam permanecer nas pastas src/ e tests/ correspondentes.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
