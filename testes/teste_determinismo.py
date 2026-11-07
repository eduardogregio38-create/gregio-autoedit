"""O mesmo projeto com as mesmas configurações tem que gerar sempre o mesmo roteiro (sem sorteio solto).
Uma variação pedida pela pessoa (reprovar/refazer) pode mudar. Uso: python testes/teste_determinismo.py"""
import json, shutil, subprocess, sys, tempfile
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "motor"))
import analise, editor  # noqa: E402

def w(t, s, e): return {"w": t, "s": s, "e": e, "p": 0.9}
analise.transcrever = lambda v, cfg, cache: {"palavras": [w("oi", 1.0, 1.3), w("pessoal", 1.3, 2.0), w("vem", 3.0, 3.3), w("conhecer", 3.3, 4.0), w("a", 5.0, 5.1), w("escola", 5.1, 5.8)] if v.name.startswith("fala") else [], "confianca": -0.3}
base = Path(tempfile.mkdtemp(prefix="gregio_det_"))
takes = base / "takes"; takes.mkdir()
cores = ["red", "green", "blue", "yellow", "purple", "orange", "cyan", "white"]
for i, c in enumerate(cores):
    nome = f"fala_{i}.mp4" if i < 2 else f"local_{i}.mp4"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"testsrc2=s=640x360:r=30:d=8,hue=h={i*40}", "-f", "lavfi", "-i", "sine=f=300:d=8",
                    "-shortest", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(takes / nome)], check=True)

def roteiro(variacao):
    cfg = editor.carregar_config(); cfg["_variacao"] = variacao
    videos, musica, enc = editor.separar_arquivos(takes)
    editor.selecao.fixar_semente("t", [(v.name, v.stat().st_size) for v in videos], json.dumps(cfg.get("selecao", {}), sort_keys=True), variacao)
    t = base / f"tr{variacao}_{len(list(base.iterdir()))}"
    itens, rot, trans, desc = editor.planejar(videos, musica, t, cfg, enc, editor.Progresso(None), None)
    return json.dumps(editor.para_estado(itens, rot, trans, desc, musica), sort_keys=True, default=str)

a, b = roteiro(0), roteiro(0)
assert a == b, "O mesmo projeto gerou roteiros diferentes (ainda há sorteio solto)"
print("OK: duas execuções iguais geram o mesmo roteiro")
variacoes = {roteiro(v) for v in range(1, 6)} | {a}
assert len(variacoes) > 1, "Pedir outra versão não muda nada"
print("OK: pedir outra versão pode mudar o resultado (%d roteiros distintos em 6 variações)" % len(variacoes))
shutil.rmtree(base, ignore_errors=True)
