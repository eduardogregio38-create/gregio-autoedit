"""Decisões editoriais: toda cena tem justificativa, a ordem tem continuidade e o descarte diz o motivo."""
import sys
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "motor"))
import selecao, editor  # noqa: E402

cfg = editor.carregar_config()
def item(nome, brilho, tempo=0.0, palavras=None):
    return {"path": Path(nome), "duracao": 20.0, "ini_util": 0.0, "fim_util": 20.0, "tempo_fala": tempo, "palavras": palavras or [],
            "confianca": -0.2, "clareza": 0.9, "densidade": 0.8, "n_palavras": len(palavras or []), "ordem": 0,
            "visual": [(float(t), 0.8) for t in range(20)],
            "assinaturas": [(float(t), [1.0 if k == brilho else 0.0 for k in range(32)]) for t in range(20)]}
falhas = 0
def ok(c, m):
    global falhas
    print(("  ok: " if c else "  FALHOU: ") + m)
    falhas += 0 if c else 1

js = [{"item": item("local_%d.mp4" % i, i), "ini": 0, "fim": 3, "nota": 0.5 + i / 20} for i in range(6)]
ordem = selecao.ordenar_continuidade(js)
ok(len(ordem) == 6 and len({id(j) for j in ordem}) == 6, "continuidade mantém todas as imagens, sem repetir")
ok(ordem[0]["nota"] == max(j["nota"] for j in js), "abre pela imagem de melhor nota")
ok(all("transicao_dist" in j for j in ordem[1:]), "cada passagem registra a variação de cor")
# duas falas iguais: o descarte precisa dizer quem venceu e por quê
pal = lambda: [{"w": w, "s": i * 0.4, "e": i * 0.4 + 0.35, "p": 0.9} for i, w in enumerate("a escola tem cursos novos venha conhecer hoje mesmo".split())]
a, b = item("fala_1.mp4", 1, 5, pal()), item("fala_2.mp4", 2, 5, pal())
b["confianca"] = -0.8
a["ordem"], b["ordem"] = 0, 1
selecao.fixar_semente("t")
roteiro, desc = selecao.montar_roteiro([a, b, item("local_a.mp4", 3), item("local_b.mp4", 8)], cfg)
ok(desc and "motivo_descarte" in desc[0] and "fala_1.mp4" in desc[0]["motivo_descarte"], "take descartado informa o vencedor e o critério")
ok(all(bl.get("motivo") for bl in roteiro), "todo bloco do roteiro tem justificativa: %d blocos" % len(roteiro))
est = editor.para_estado([a, b], roteiro, [], desc, None)
ok(all("motivo" in bl for bl in est["roteiro"]) and est["descartados_motivos"].get("fala_2.mp4"), "justificativas chegam ao estado.json")
# aprendizado: imagem parecida com uma cena apagada perde para outra, mesmo com nota maior
def jan(brilho, nota):
    return {"item": item("x_%d.mp4" % brilho, brilho), "ini": 0, "fim": 3, "nota": nota}
cand = [jan(1, 0.9), jan(5, 0.6), jan(9, 0.6)]
selecao.definir_evitar([])
selecao.fixar_semente("a"); sem = selecao._escolher_variados(list(cand), 1)[0]
selecao.definir_evitar([[1.0 if k == 1 else 0.0 for k in range(32)]])
selecao.fixar_semente("a"); com = selecao._escolher_variados(list(cand), 1)[0]
selecao.definir_evitar([])
ok(selecao._penalidade_evitar(None) == 0.0, "sem lista a evitar não há penalidade")
selecao.definir_evitar([[1.0 if k == 1 else 0.0 for k in range(32)]])
ok(selecao._penalidade_evitar([1.0 if k == 1 else 0.0 for k in range(32)]) > 0.5 > selecao._penalidade_evitar([1.0 if k == 9 else 0.0 for k in range(32)]), "cena igual à apagada é penalizada, cena diferente não")
selecao.definir_evitar([])
import numpy as np, cv2, analise  # noqa: E401
a = np.zeros((180, 320), np.uint8) + 90; cv2.circle(a, (160, 90), 30, 255, -1)
b = np.zeros((180, 320), np.uint8) + 90; cv2.circle(b, (10, 10), 12, 255, -1)
ok(analise.composicao(a) > 0.8 > 0.3 > analise.composicao(b), "composição: assunto no centro vale mais que assunto colado no canto")
h = np.zeros((180, 320), np.uint8) + 120; cv2.line(h, (0, 90), (319, 90), 255, 3)
t = np.zeros((180, 320), np.uint8) + 120; cv2.line(t, (0, 70), (319, 110), 255, 3)
ok(abs(analise.inclinacao(h)) < 1 and abs(analise.inclinacao(t)) > 5, "horizonte reto = 0 graus, torto é medido")
import os, tempfile  # noqa: E401
os.environ.update(GREGIO_DADOS=tempfile.mkdtemp(), GREGIO_PASTA=tempfile.mkdtemp())
sys.path.insert(0, str(RAIZ / "app"))
import servidor as sv  # noqa: E402
ev, ins = sv.config_edicao({"receita": "evento"}), sv.config_edicao({"receita": "institucional"})
ok(ev["ritmo"]["duracao_max_seg"] < sv.config_edicao({})["ritmo"]["duracao_max_seg"] < ins["ritmo"]["duracao_max_seg"],
   "perfis de produção mudam o ritmo de verdade: evento < padrão < institucional")
ok(ev["audio"]["volume_musica_db"] > ins["audio"]["volume_musica_db"], "evento deixa a música mais presente que o institucional")
print("%d falha(s)" % falhas)
sys.exit(1 if falhas else 0)
