"""Timeline não destrutiva: operações (dividir, aparar, excluir com ripple, mover, trocar take, volume/velocidade,
apoio), desfazer/refazer, persistência, e ponta a ponta pelo servidor: o vídeo aplicado tem que refletir a timeline.
Uso: python testes/teste_timeline.py (precisa de ffmpeg e Pillow)"""
import os, sys, json, time, subprocess, shutil, threading, urllib.request, tempfile
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "motor")); sys.path.insert(0, str(RAIZ / "app"))
import timeline as tl  # noqa: E402

falhas = 0
def ok(c, m):
    global falhas
    print(("  ok: " if c else "  FALHOU: ") + m)
    falhas += 0 if c else 1
def lanca(fn, *a, **k):
    try:
        fn(*a, **k); return False
    except ValueError:
        return True

# ---------- 1) operações puras ----------
t0 = tl.nova(6.0)
t1 = tl.dividir(t0, 2.0); t2 = tl.dividir(t1, 4.0)
ok(len(t2["faixas"]["video"]) == 3 and abs(tl.duracao(t2) - 6.0) < 1e-6, "dividir em 2 s e 4 s mantém 6 s no total")
ok(lanca(tl.dividir, t2, 2.05), "não divide colado na ponta do clipe")
a, b, c = [x["id"] for x in t2["faixas"]["video"]]
t3 = tl.excluir(t2, b)
ok(abs(tl.duracao(t3) - 4.0) < 1e-6 and len(t3["faixas"]["video"]) == 2, "excluir com ripple fecha o espaço (4 s)")
t3b = tl.excluir(t2, b, ondulado=False)
ok(abs(tl.duracao(t3b) - 6.0) < 1e-6 and t3b["faixas"]["video"][1]["fonte"] is None, "excluir sem ripple deixa espaço vazio")
t4 = tl.mover(t2, c, 0)
ok([x["id"] for x in t4["faixas"]["video"]] == [c, a, b], "mover reordena")
t5 = tl.aparar(t2, a, fim=1.5)
ok(abs(tl.duracao(t5) - 5.5) < 1e-6, "aparar encurta")
ok(tl.aparar(t0, "c1", fim=99)["faixas"]["video"][0]["fim"] == 6.0, "aparar além do arquivo é limitado ao fim dele")
t6 = tl.propriedades(t2, a, vel=2.0)
ok(abs(tl.duracao(t6) - 5.0) < 1e-6, "velocidade 2x encurta o clipe pela metade")
ok(lanca(tl.propriedades, t2, a, vel=5.0), "velocidade fora de 0,5x a 2x é recusada")
ok(lanca(tl.excluir, t0, t0["faixas"]["video"][0]["id"], False), "não deixa a timeline só com espaço vazio")
ok(t0["faixas"]["video"][0]["fim"] == 6.0 and t2["faixas"]["video"][0]["fim"] == 2.0, "operações não alteram a timeline anterior (imutável)")
segs = tl.segmentos_base(t3)
mapa = tl.mapear_legenda([{"w": "a", "s": 0.5, "e": 1.0}, {"w": "b", "s": 2.5, "e": 3.0}, {"w": "c", "s": 4.5, "e": 5.0}], segs)
ok([w["w"] for w in mapa] == ["a", "c"] and abs(mapa[1]["s"] - 2.5) < 1e-6, "legenda acompanha: palavra do trecho excluído some, a seguinte sobe 2 s")

tA = tl.para_apoio(t2, b, "/tmp/base.mp4")
ok(len(tA["faixas"]["overlay"]) == 1 and abs(tl.duracao(tA) - 6.0) < 1e-6 and tA["faixas"]["video"][1]["fonte"] is None
   and abs(tA["faixas"]["overlay"][0]["t"] - 2.0) < 1e-6 and tA["faixas"]["overlay"][0]["audio"], "mandar clipe para a faixa de apoio: mesmo instante, tela cheia, com som, vira espaço vazio embaixo")

# ---------- 2) sessão: desfazer, refazer, persistência, arquivo estragado ----------
d = Path(tempfile.mkdtemp(prefix="gregio_tl_"))
s = tl.Sessao(d, lambda: tl.nova(6.0))
s.aplicar_op(tl.dividir, 3.0); s.aplicar_op(tl.dividir, 1.0)
ok(len(s.tl["faixas"]["video"]) == 3, "sessão aplica operações")
s.desfazer(); ok(len(s.tl["faixas"]["video"]) == 2, "desfazer")
s.refazer(); ok(len(s.tl["faixas"]["video"]) == 3, "refazer")
s2 = tl.Sessao(d, lambda: tl.nova(6.0))
ok(len(s2.tl["faixas"]["video"]) == 3 and len(s2.passado) == 2, "ao reabrir (autosave) a timeline e o histórico voltam")
(d / "timeline.json").write_text("{quebrado")
s3 = tl.Sessao(d, lambda: tl.nova(6.0))
ok(len(s3.tl["faixas"]["video"]) == 1 and (d / "timeline.quebrado.json").exists(), "arquivo estragado: recomeça do original e guarda o estragado")

# ---------- 3) ponta a ponta pelo servidor ----------
S = Path(tempfile.mkdtemp(prefix="gregio_tls_"))
os.environ.update(GREGIO_DADOS=str(S / "d"), GREGIO_PASTA=str(S / "p"), GREGIO_TOKEN="tok", GREGIO_PORTA="47998")
import servidor as sv  # noqa: E402
from http.server import ThreadingHTTPServer  # noqa: E402
sv.DADOS.mkdir(parents=True, exist_ok=True)
srv = ThreadingHTTPServer(("127.0.0.1", 47998), sv.App); srv.daemon_threads = True
threading.Thread(target=srv.serve_forever, daemon=True).start()
pid = "tl1234"; pd = sv.dir_projeto(pid); T = pd / "trabalho"; (pd / "takes").mkdir(parents=True); T.mkdir(parents=True)
def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
for cor in ("red", "green", "blue"):
    ff("-f", "lavfi", "-i", f"color=c={cor}:s=540x960:r=30:d=2", "-f", "lavfi", "-i", "sine=f=300:d=2", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(S / f"{cor}.mp4"))
(S / "lista.txt").write_text("".join(f"file '{S / (c + '.mp4')}'\n" for c in ("red", "green", "blue")))
ff("-f", "concat", "-safe", "0", "-i", str(S / "lista.txt"), "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(T / "montagem.mp4"))
ff("-f", "lavfi", "-i", "color=c=yellow:s=1080x1920:r=30:d=3", "-f", "lavfi", "-i", "sine=f=500:d=3", "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(pd / "takes" / "amarelo.mp4"))
(T / "audio.json").write_text(json.dumps({"nomes": [], "efeitos": [], "inicios": [0.0, 2.0, 4.0]}))
(T / "estado.json").write_text(json.dumps({"versao": 2, "roteiro": [{"tipo": "local"}, {"tipo": "local"}, {"tipo": "local"}]}))
pal = [{"w": "um", "s": 0.5, "e": 1.0, "p": .9}, {"w": "dois", "s": 2.5, "e": 3.0, "p": .9}, {"w": "tres", "s": 4.5, "e": 5.0, "p": .9}]
(T / "legenda.json").write_text(json.dumps(pal))
sv.PROJETOS.mkdir(parents=True, exist_ok=True)
(pd / "projeto.json").write_text(json.dumps({"id": pid, "nome": "Teste", "estado": "previa", "arquivos": {"video": str(T / "Teste.mp4")}, "rev": 1}))
H = {"X-Gregio-Chave": "tok", "Host": "127.0.0.1:47998", "Content-Type": "application/json"}
def api(path, corpo=None):
    r = urllib.request.Request("http://127.0.0.1:47998" + path, data=json.dumps(corpo).encode() if corpo is not None else None, headers=H)
    try:
        return json.load(urllib.request.urlopen(r))
    except urllib.error.HTTPError as e:
        return json.load(e)
def op(**k):
    return api("/api/timeline", {"id": pid, **k})
def esperar():
    for _ in range(120):
        time.sleep(1); p = api("/api/projetos")["projetos"][0]
        if p["estado"] == "previa": return p
sv.refazer_final_em_segundo_plano(pid, "x", palavras=pal); esperar()
v = api(f"/api/timeline?id={pid}")
ok(len(v["timeline"]["faixas"]["video"]) == 1 and v["aplicada"] and abs(v["duracao"] - 6.0) < 0.3, "abrir cria a timeline a partir do vídeo pronto, sem mudanças")
v = op(op="dividir", t=2.0); v = op(op="dividir", t=4.0)
ids = [c["id"] for c in v["timeline"]["faixas"]["video"]]
ok(len(ids) == 3 and not v["aplicada"], "dividir pelo servidor; aparece como não aplicada")
v = op(op="excluir", clipe=ids[1], ondulado=True)
ok(abs(v["duracao"] - 4.0) < 0.05, "excluir (ripple) pelo servidor")
v = op(op="substituir", clipe=v["timeline"]["faixas"]["video"][1]["id"], take="amarelo.mp4")
ok(v["timeline"]["faixas"]["video"][1]["fonte"].endswith("amarelo.mp4"), "trocar take pelo servidor")
ok("erro" in op(op="substituir", clipe=ids[0], take="../../etc/passwd"), "troca de take recusa caminho fora da pasta de takes")
ok("erro" in op(op="aparar", clipe="nao_existe", ini=0), "clipe inexistente devolve erro claro")
v = op(op="desfazer"); v = op(op="refazer")
ok(v["timeline"]["faixas"]["video"][1]["fonte"].endswith("amarelo.mp4"), "desfazer/refazer pelo servidor")
r = op(op="aplicar"); ok(r.get("aplicando"), "aplicar começa em segundo plano")
p = esperar()
def baixar(tag):
    rq = urllib.request.Request(f"http://127.0.0.1:47998/api/arquivo?id={pid}&k=video", headers=H)
    (S / (tag + ".mp4")).write_bytes(urllib.request.urlopen(rq).read()); return S / (tag + ".mp4")
def dur(a):
    return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(a)], capture_output=True, text=True).stdout)
def cor_em(arq, seg):
    ff("-ss", str(seg), "-i", str(arq), "-frames:v", "1", "-vf", "scale=8:8", str(S / "q.png"))
    from PIL import Image
    return Image.open(S / "q.png").convert("RGB").getpixel((4, 4))
f1 = baixar("aplicado")
aprend = sv.aprendizado().get("evitar_assinaturas", [])
ok(len(aprend) == 2 and abs(sum(aprend[0]) - 1.0) < 0.01, "aprendizado por clipe: a cena apagada (meio) e a trocada (fim) viraram assinaturas a evitar (%d); a que ficou, não" % len(aprend))
ok(abs(dur(f1) - 4.0) < 0.4, "vídeo entregue tem a duração da timeline (%.2f s)" % dur(f1))
c0, c1 = cor_em(f1, 0.8), cor_em(f1, 3.0)
ok(c0[0] > 150 and c0[1] < 90, "primeiro trecho continua vermelho: %s" % (c0,))
ok(c1[0] > 150 and c1[1] > 150 and c1[2] < 120, "trecho trocado aparece amarelo: %s" % (c1,))
leg = json.loads((T / "legenda.json").read_text())
ok([w["w"] for w in leg] == ["um"], "legenda: palavra do trecho excluído saiu e a do trecho trocado também (a fala era do trecho original)")
ok((T / "montagem_base.mp4").exists(), "a montagem original foi preservada")
v = api(f"/api/timeline?id={pid}")
ok(v["aplicada"], "depois de aplicar, a timeline consta como aplicada")
op(op="original"); op(op="aplicar"); esperar()
f2 = baixar("original")
ok(abs(dur(f2) - 6.0) < 0.4, "voltar ao original e aplicar restaura a duração (%.2f s)" % dur(f2))
op(op="original")
v = op(op="overlay_adicionar", take="amarelo.mp4", t=0.5, dur=1.5)
ap = v["timeline"]["faixas"]["overlay"][0]["id"]
op(op="overlay_editar", apoio=ap, x=0.5, y=0.5, escala=0.5)
op(op="aplicar"); esperar()
f3 = baixar("apoio")
com, sem = cor_em(f3, 1.0), cor_em(f3, 3.0)
ok(com[0] > 150 and com[1] > 150 and com[2] < 120, "apoio aparece por cima no intervalo certo (centro amarelo em 1,0 s): %s" % (com,))
ok(not (sem[0] > 150 and sem[1] > 150 and sem[2] < 120), "fora do intervalo o apoio não aparece (3,0 s): %s" % (sem,))
op(op="original"); op(op="dividir", t=2.0); v = op(op="dividir", t=4.0)
meio = v["timeline"]["faixas"]["video"][1]["id"]
v = op(op="para_apoio", clipe=meio); op(op="aplicar"); esperar()
f4 = baixar("faixa2")
verde = cor_em(f4, 3.0)
temsom = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=codec_name", "-of", "csv=p=0", str(f4)], capture_output=True, text=True).stdout.strip()
ok(abs(dur(f4) - 6.0) < 0.4 and verde[1] > 100 and verde[0] < 60 and temsom, "segunda faixa: clipe de apoio em tela cheia aparece no instante certo, duração mantida e com áudio: %s %s" % (verde, temsom))
shutil.rmtree(S, ignore_errors=True)
print("%d falha(s)" % falhas)
sys.exit(1 if falhas else 0)
