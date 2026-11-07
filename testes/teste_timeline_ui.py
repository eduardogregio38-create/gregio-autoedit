"""Tela do editor de vídeo no Chromium: miniaturas, forma da onda, dividir, apagar, trocar take, desfazer, arrastar apoio, aplicar."""
import os, sys, json, time, subprocess, threading, tempfile, shutil
from pathlib import Path
S = Path(tempfile.mkdtemp(prefix="gregio_ui_")); RAIZ = Path(__file__).resolve().parent.parent
os.environ.update(GREGIO_DADOS=str(S / "d"), GREGIO_PASTA=str(S / "p"), GREGIO_TOKEN="tok", GREGIO_PORTA="47995")
sys.path.insert(0, str(RAIZ / "app")); sys.path.insert(0, str(RAIZ / "motor"))
import servidor as sv  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
falhas = 0
def ok(c, m):
    global falhas
    print(("  ok: " if c else "  FALHOU: ") + m); falhas += 0 if c else 1
sv.DADOS.mkdir(parents=True, exist_ok=True)
srv = ThreadingHTTPServer(("127.0.0.1", 47995), sv.App); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
pid = "ui1234"; pd = sv.dir_projeto(pid); T = pd / "trabalho"; (pd / "takes").mkdir(parents=True); T.mkdir(parents=True)
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
for c in ("red", "green", "blue"):
    ff("-f", "lavfi", "-i", f"color=c={c}:s=540x960:r=30:d=2", "-f", "lavfi", "-i", "sine=f=300:d=2", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(S / f"{c}.mp4"))
(S / "l.txt").write_text("".join(f"file '{S / (c + '.mp4')}'\n" for c in ("red", "green", "blue")))
ff("-f", "concat", "-safe", "0", "-i", str(S / "l.txt"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(T / "montagem.mp4"))
ff("-f", "lavfi", "-i", "color=c=yellow:s=540x960:r=30:d=3", "-f", "lavfi", "-i", "sine=f=500:d=3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(pd / "takes" / "amarelo.mp4"))
(T / "audio.json").write_text(json.dumps({"nomes": [], "efeitos": []})); (T / "legenda.json").write_text("[]")
sv.PROJETOS.mkdir(parents=True, exist_ok=True)
shutil.copy(T / "montagem.mp4", T / "Teste_UI.mp4")
(pd / "projeto.json").write_text(json.dumps({"id": pid, "nome": "Teste UI", "estado": "previa", "arquivos": {"video": str(T / "Teste_UI.mp4")}, "rev": 1, "pode_ajustar": True}))
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1200, "height": 900}); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.goto("http://127.0.0.1:47995/#tok"); time.sleep(2)
    pg.evaluate("abrirTimeline('%s')" % pid); pg.wait_for_selector("#modal-tl", state="visible"); time.sleep(1.5)
    n = pg.evaluate("document.querySelectorAll('.tl-tira img').length")
    ok(n >= 4, "o clipe mostra uma tira de miniaturas (%d quadros)" % n)
    time.sleep(1)
    barras = pg.evaluate("(()=>{const c=document.querySelector('.tl-onda');const d=c.getContext('2d').getImageData(0,0,c.width,c.height).data;let n=0;for(let i=3;i<d.length;i+=4)if(d[i]>0)n++;return n})()")
    ok(barras > 200, "forma da onda desenhada no clipe (%d pixels)" % barras)
    pg.evaluate("TL.t=2.0"); pg.click("#tl-dividir"); time.sleep(.8); pg.evaluate("TL.t=4.0"); pg.click("#tl-dividir"); time.sleep(.8)
    ok(pg.locator(".tl-clipe").count() == 3, "dividir duas vezes dá 3 clipes")
    pg.locator(".tl-clipe").nth(1).click(position={"x": 40, "y": 30}); pg.click("#tl-excluir"); time.sleep(.8)
    ok(pg.locator(".tl-clipe").count() == 2 and "4.0" in pg.inner_text("#tl-tempo"), "apagar fechando o espaço: %s" % pg.inner_text("#tl-tempo"))
    pg.locator(".tl-clipe").nth(1).click(position={"x": 40, "y": 30}); pg.select_option("#tl-troca", "amarelo.mp4"); time.sleep(.8)
    ok("amarelo" in pg.locator(".tl-clipe span").nth(1).inner_text(), "trocar por outro take")
    pg.keyboard.press("Control+z"); time.sleep(.6)
    ok("amarelo" not in pg.locator(".tl-clipe span").nth(1).inner_text(), "Ctrl+Z desfaz a troca")
    pg.select_option("#tl-apoio", "amarelo.mp4"); time.sleep(.8)
    ok(pg.locator(".tl-ap").count() == 1, "apoio entra na faixa de cima")
    ap = pg.locator(".tl-ap").first; bx = ap.bounding_box(); t0 = pg.evaluate("TL.timeline.faixas.overlay[0].t")
    pg.mouse.move(bx["x"] + 10, bx["y"] + 8); pg.mouse.down(); pg.mouse.move(bx["x"] + 80, bx["y"] + 8, steps=5); pg.mouse.up(); time.sleep(.8)
    t1 = pg.evaluate("TL.timeline.faixas.overlay[0].t")
    ok(t1 > t0 + 0.5, "arrastar o apoio na faixa muda o instante: %.1f -> %.1f s" % (t0, t1))
    pg.locator(".tl-ap").first.click(); time.sleep(.3)
    cx = pg.evaluate("TL.timeline.faixas.overlay[0].x"); tela = pg.locator(".tl-tela").bounding_box()
    pg.mouse.move(tela["x"] + tela["width"] * cx, tela["y"] + tela["height"] * .5); pg.mouse.down(); pg.mouse.move(tela["x"] + tela["width"] * .2, tela["y"] + tela["height"] * .2, steps=5); pg.mouse.up(); time.sleep(.8)
    nx = pg.evaluate("TL.timeline.faixas.overlay[0].x")
    ok(nx < 0.3, "arrastar o apoio sobre o vídeo muda a posição (x %.2f -> %.2f)" % (cx, nx))
    pg.click("#tl-prev"); time.sleep(14)
    ok(pg.is_visible("#tl-previa") and "/api/arquivo" in (pg.get_attribute("#tl-previa-v", "src") or ""), "prévia completa aparece dentro do editor e o editor continua aberto")
    ok(pg.is_disabled("#tl-aplicar"), "depois da prévia completa a timeline consta como aplicada (botão Aplicar desligado)")
    ok(json.loads((pd / "projeto.json").read_text()).get("estado") == "previa" and (T / "montagem_base.mp4").exists(), "aplicar termina e preserva a montagem original")
    ok(not erros, "sem erros de JavaScript: %s" % erros)
    b.close()
shutil.rmtree(S, ignore_errors=True)
print("%d falha(s)" % falhas); sys.exit(1 if falhas else 0)
