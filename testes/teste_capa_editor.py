"""Editor visual de capa: endpoints (modelo, fonte, quadro, salvar arte) e interação real no navegador
(adicionar camadas, mover, desfazer, salvar modelo, usar como capa). Uso: python testes/teste_capa_editor.py"""
import os, sys, json, time, subprocess, threading, tempfile, base64, urllib.request, urllib.error, shutil
from pathlib import Path
S = Path(tempfile.mkdtemp(prefix="gregio_ce_")); RAIZ = Path(__file__).resolve().parent.parent
os.environ.update(GREGIO_DADOS=str(S / "d"), GREGIO_PASTA=str(S / "p"), GREGIO_TOKEN="tok", GREGIO_PORTA="47996")
sys.path.insert(0, str(RAIZ / "app")); sys.path.insert(0, str(RAIZ / "motor"))
import servidor as sv  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
from PIL import Image  # noqa: E402
falhas = 0
def ok(c, m):
    global falhas
    print(("  ok: " if c else "  FALHOU: ") + m); falhas += 0 if c else 1
sv.DADOS.mkdir(parents=True, exist_ok=True)
srv = ThreadingHTTPServer(("127.0.0.1", 47996), sv.App); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
pid = "ce1234"; pd = sv.dir_projeto(pid); T = pd / "trabalho"; (pd / "takes").mkdir(parents=True); T.mkdir(parents=True)
def ff(*a): subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
ff("-f", "lavfi", "-i", "color=c=teal:s=540x960:r=30:d=3", "-f", "lavfi", "-i", "sine=f=300:d=3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(pd / "takes" / "a.mp4"))
shutil.copy(pd / "takes" / "a.mp4", T / "Teste.mp4")
Image.new("RGB", (1080, 1920), (10, 20, 30)).save(T / "CAPA - Teste.jpg")
sv.PROJETOS.mkdir(parents=True, exist_ok=True)
(pd / "projeto.json").write_text(json.dumps({"id": pid, "nome": "Teste", "titulo": "Meu título", "estado": "previa", "pode_ajustar": True, "rev": 1,
                                             "arquivos": {"video": str(T / "Teste.mp4"), "capa": str(T / "CAPA - Teste.jpg")}}))
H = {"X-Gregio-Chave": "tok", "Host": "127.0.0.1:47996", "Content-Type": "application/json"}
def api(path, corpo=None, bruto=False):
    r = urllib.request.Request("http://127.0.0.1:47996" + path, data=json.dumps(corpo).encode() if corpo is not None else None, headers=H)
    try:
        resp = urllib.request.urlopen(r); return resp.read() if bruto else json.load(resp)
    except urllib.error.HTTPError as e:
        return {"erro": json.load(e).get("erro", "?"), "_status": e.code}
j = api(f"/api/capa_editor?id={pid}")
ok(j["titulo"] == "Meu título" and j["fontes"] and "takes" in j, "capa_editor devolve título, fontes e takes")
f0 = j["fontes"][0]["arquivo"]
ok(len(api("/api/fonte?nome=" + f0, bruto=True)) > 1000, "fonte do app é servida ao editor (mesma da capa automática)")
ok(api("/api/fonte?nome=../../servidor.py").get("_status") == 404, "fonte recusa caminho fora das pastas de fontes")
q = api(f"/api/quadro?id={pid}&take=a.mp4&seg=1", bruto=True); ok(q[:2] == b"\xff\xd8", "quadro de take (JPEG)")
q = api(f"/api/quadro_final?id={pid}&seg=1", bruto=True); ok(q[:2] == b"\xff\xd8", "quadro do vídeo final (JPEG)")
ok("erro" in api("/api/capa_arte", {"id": pid, "imagem": "data:text/html;base64,AAAA"}), "capa_arte recusa tipo que não é imagem")
ok("erro" in api("/api/capa_modelos", {"nome": "x", "modelo": {"camadas": [{"tipo": "script"}]}}), "modelo com tipo de camada desconhecido é recusado")
ok("erro" in api("/api/capa_modelos", {"nome": "x", "modelo": {"versao": 99, "camadas": []}}), "modelo de versão futura é recusado")
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={"width": 1300, "height": 1000}); erros = []
    pg.on("pageerror", lambda e: erros.append(str(e)))
    pg.goto("http://127.0.0.1:47996/#tok"); time.sleep(2)
    pg.evaluate("abrirEditorCapa('%s')" % pid); pg.wait_for_selector("#modal-ce", state="visible"); time.sleep(1.5)
    n0 = pg.evaluate("CE.camadas.length"); ok(n0 == 2, "abre com fundo e título editável (%d camadas)" % n0)
    pg.click("#ce-add-ret"); pg.click("#ce-add-texto")
    pg.evaluate("CE.sel = CE.camadas[CE.camadas.length-1].id; ceProps(); CE.camadas[CE.camadas.length-1].texto='Olá capa'; ceDesenhar()")
    ok(pg.evaluate("CE.camadas.length") == 4, "adicionar retângulo e texto")
    # arrastar o texto com o mouse: tela 310 px de largura para 1080 (fator 3.48)
    caixa = pg.locator("#ce-ov").bounding_box(); c = pg.evaluate("(()=>{const c=CE.camadas[3];return [c.x,c.y]})()")
    ex, ey = caixa["x"] + c[0] / 1080 * caixa["width"], caixa["y"] + c[1] / 1920 * caixa["height"]
    pg.mouse.move(ex, ey); pg.mouse.down(); pg.mouse.move(ex - 40, ey - 60, steps=5); pg.mouse.up(); time.sleep(.3)
    c2 = pg.evaluate("(()=>{const c=CE.camadas[3];return [c.x,c.y]})()")
    ok(c2[0] < c[0] - 50 and c2[1] < c[1] - 100, "arrastar move a camada: %s -> %s" % ([round(v) for v in c], [round(v) for v in c2]))
    # alça de rotação: arrasta o círculo acima da caixa para o lado direito (~90 graus)
    pg.evaluate("CE.sel = CE.camadas[3].id; ceDesenhar()")
    g = pg.evaluate("(()=>{const c=CE.camadas[3];return [c.x,c.y-c.h/2-60]})()")
    gx, gy = caixa["x"] + g[0] / 1080 * caixa["width"], caixa["y"] + g[1] / 1920 * caixa["height"]
    cc = pg.evaluate("(()=>{const c=CE.camadas[3];return [c.x,c.y]})()")
    alvo_x, alvo_y = caixa["x"] + (cc[0] + 300) / 1080 * caixa["width"], caixa["y"] + cc[1] / 1920 * caixa["height"]
    pg.mouse.move(gx, gy); pg.mouse.down(); pg.mouse.move(alvo_x, alvo_y, steps=6); pg.mouse.up(); time.sleep(.3)
    rot = pg.evaluate("CE.camadas[3].rot"); ok(abs(rot - 90) <= 4, "alça de rotação gira a camada (%s graus)" % rot)
    pg.keyboard.press("Control+z"); time.sleep(.2); pg.evaluate("CE.camadas[3].rot = 0; ceDesenhar()")
    pg.keyboard.press("Control+z"); time.sleep(.2)
    c3 = pg.evaluate("(()=>{const c=CE.camadas[3];return [c.x,c.y]})()")
    ok(abs(c3[0] - c[0]) < 1 and abs(c3[1] - c[1]) < 1, "Ctrl+Z desfaz o movimento")
    pg.evaluate("CE.camadas[3].x=540; ceDesenhar()")
    pg.click("#ce-add-estrela"); pg.click("#ce-add-tri"); pg.click("#ce-add-linha")
    ok(pg.evaluate("CE.camadas.slice(-3).map(c=>c.forma).join()") == "estrela,triangulo,ret", "estrela, triângulo e linha")
    pg.evaluate("CE.camadas.splice(-3)"); pg.evaluate("ceTudo()")
    pg.evaluate("CE.sel=CE.camadas[0].id; CE.camadas[0].zoom=2; CE.camadas[0].pan_x=0; ceDesenhar()")
    ok(pg.evaluate("CE.camadas[0].tipo") == "imagem", "imagem de fundo aceita zoom e deslocamento do recorte")
    pg.evaluate("CE.sel=null; ceTudo()")
    pg.fill("#ce-nome-modelo", "meu modelo"); pg.click("#ce-salvar-modelo"); time.sleep(1)
    ok((sv.capa_modelos_pasta() / "meu modelo.json").exists(), "modelo salvo no disco")
    pg.screenshot(path=str(S / "ce.png"))
    antes = Image.open(T / "CAPA - Teste.jpg").getpixel((540, 960))
    pg.click("#ce-usar"); time.sleep(2)
    im = Image.open(T / "CAPA - Teste.jpg"); ok(im.size == (1080, 1920), "capa final salva em 1080x1920")
    ok(im.getpixel((540, 1000)) != (10, 20, 30) and (T / "capa_modelo.json").exists(), "capa nova do editor chegou ao arquivo da capa, com modelo versionado")
    ok(json.loads((T / "capa_modelo.json").read_text())["versao"] == 1, "modelo gravado com versão")
    pg.evaluate("abrirEditorCapa('%s')" % pid); time.sleep(1.2)
    ok(pg.evaluate("CE.camadas.length") == 4, "reabrir recupera as camadas salvas do projeto")
    ok(not erros, "sem erros de JavaScript: %s" % erros)
    b.close()
shutil.copy(S / "ce.png", "/tmp/ui/ce.png") if (S / "ce.png").exists() and Path("/tmp/ui").exists() else None
shutil.rmtree(S, ignore_errors=True)
print("%d falha(s)" % falhas); sys.exit(1 if falhas else 0)
