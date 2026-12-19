# Correção da captura de capas — Windows Portable

Base revisada: `tysudess/noticias-python`, branch `main`, commit `7cc773e6e5a4bcb0b5b59b59af1ccbea33bbd196`.

1. Extraia o ZIP na raiz do repositório `noticias-python`.
2. Execute `python apply_windows_fix.py` na raiz do repositório.
3. O script atualiza `src/monitor_noticias/ui/covers_frontpages_browser_capture_patch.py`.
4. Envie ao GitHub o arquivo-fonte modificado e `tests/unit/test_covers_post_capture_validation.py`. O script `apply_windows_fix.py` é auxiliar e não precisa integrar o aplicativo.
5. Execute o workflow Windows Portable já existente.

A correção rejeita capturas brancas e vazias. Se a captura fora da tela for inválida, o fluxo retorna à URL real da imagem e ao download normal do Central, que usa Proxy Geral, Referer e cookies coletados do Chromium. Uma página branca não será salva nem marcada como capa.

Não altera Apps Script, catálogo de jornais, fluxo Gmail dos outros jornais, Valor Econômico ou workflows.
