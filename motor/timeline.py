"""Timeline não destrutiva. O arquivo timeline.json (versionado) é a fonte única da verdade da edição fina:
a prévia da tela e o render final leem os mesmos clipes. Os arquivos originais nunca são alterados.

Estrutura (versao 1):
  faixas.video   : clipes em sequência {id, fonte("base" | caminho | None=espaço vazio), ini, fim, vel, vol, fade_in, fade_out, dur_fonte, nome}
  faixas.overlay : imagens/vídeos de apoio {id, arquivo, tipo, t, dur, ini, x, y, escala}
  musica_db      : volume da música (None = o que o app escolheu)
Os tempos de ini/fim são da FONTE; a posição na timeline é a soma das durações dos clipes (fim-ini)/vel."""
import copy
import json
import os
import subprocess
from pathlib import Path

VERSAO = 1
MIN_CLIPE = 0.2


def _id(tl):
    tl["contador"] = tl.get("contador", 0) + 1
    return "c%d" % tl["contador"]


def nova(duracao_base, nome="Vídeo"):
    tl = {"versao": VERSAO, "duracao_base": round(float(duracao_base), 3), "contador": 0, "musica_db": None,
          "faixas": {"video": [], "overlay": []}}
    tl["faixas"]["video"].append({"id": _id(tl), "fonte": "base", "ini": 0.0, "fim": tl["duracao_base"], "vel": 1.0, "vol": 0.0,
                                  "fade_in": 0.0, "fade_out": 0.0, "dur_fonte": tl["duracao_base"], "nome": nome})
    return tl


def migrar(tl):
    """Aceita timelines de versões anteriores sem perder o projeto."""
    if not isinstance(tl, dict) or "faixas" not in tl:
        raise ValueError("Arquivo de timeline inválido")
    v = int(tl.get("versao", 0))
    if v > VERSAO:
        raise ValueError("Esta timeline é de uma versão mais nova do aplicativo")
    tl.setdefault("musica_db", None)
    tl.setdefault("contador", 0)
    tl["faixas"].setdefault("overlay", [])
    for c in tl["faixas"]["video"]:
        c.setdefault("vel", 1.0); c.setdefault("vol", 0.0); c.setdefault("fade_in", 0.0); c.setdefault("fade_out", 0.0)
    tl["versao"] = VERSAO
    return tl


def duracao_clipe(c):
    return max(0.0, (c["fim"] - c["ini"]) / max(0.01, c.get("vel", 1.0)))


def posicoes(tl):
    """[(clipe, inicio_na_timeline, fim_na_timeline)]"""
    t, out = 0.0, []
    for c in tl["faixas"]["video"]:
        d = duracao_clipe(c)
        out.append((c, t, t + d))
        t += d
    return out


def duracao(tl):
    return round(sum(duracao_clipe(c) for c in tl["faixas"]["video"]), 3)


def validar(tl):
    clipes = tl["faixas"]["video"]
    if not clipes:
        raise ValueError("A timeline não pode ficar vazia")
    for c in clipes:
        if c["fim"] - c["ini"] < MIN_CLIPE - 1e-6:
            raise ValueError("Um clipe ficou curto demais")
        if c.get("dur_fonte") is not None and c["fim"] > c["dur_fonte"] + 0.05:
            raise ValueError("O clipe passa do fim do arquivo de origem")
        if c["ini"] < -1e-6:
            raise ValueError("O clipe começa antes do arquivo de origem")
    if all(c["fonte"] is None for c in clipes):
        raise ValueError("A timeline não pode ter só espaços vazios")
    return tl


def _achar(tl, cid):
    for i, c in enumerate(tl["faixas"]["video"]):
        if c["id"] == cid:
            return i, c
    raise ValueError("Clipe não encontrado")


# ---------------- operações (cada uma devolve uma timeline nova; o histórico guarda as anteriores) ----------------

def dividir(tl, t):
    tl = copy.deepcopy(tl)
    for i, (c, a, b) in enumerate(posicoes(tl)):
        if a + MIN_CLIPE <= t <= b - MIN_CLIPE:
            ponto = c["ini"] + (t - a) * c.get("vel", 1.0)
            c2 = copy.deepcopy(c)
            c2["id"] = _id(tl)
            c["fim"], c2["ini"] = round(ponto, 3), round(ponto, 3)
            c["fade_out"], c2["fade_in"] = 0.0, 0.0
            tl["faixas"]["video"].insert(i + 1, c2)
            return validar(tl)
    raise ValueError("Posicione o cursor dentro de um clipe, longe das pontas, para dividir")


def aparar(tl, cid, ini=None, fim=None):
    tl = copy.deepcopy(tl)
    _, c = _achar(tl, cid)
    if ini is not None:
        c["ini"] = round(max(0.0, float(ini)), 3)
    if fim is not None:
        lim = c.get("dur_fonte")
        c["fim"] = round(min(float(fim), lim) if lim else float(fim), 3)
    return validar(tl)


def excluir(tl, cid, ondulado=True):
    """ondulado=True fecha o espaço (ripple delete); False deixa um espaço vazio do mesmo tamanho."""
    tl = copy.deepcopy(tl)
    i, c = _achar(tl, cid)
    if ondulado:
        del tl["faixas"]["video"][i]
    else:
        tl["faixas"]["video"][i] = {"id": c["id"], "fonte": None, "ini": 0.0, "fim": round(duracao_clipe(c), 3), "vel": 1.0,
                                    "vol": 0.0, "fade_in": 0.0, "fade_out": 0.0, "dur_fonte": None, "nome": "Espaço vazio"}
    return validar(tl)


def mover(tl, cid, nova_posicao):
    tl = copy.deepcopy(tl)
    i, c = _achar(tl, cid)
    lista = tl["faixas"]["video"]
    lista.pop(i)
    lista.insert(max(0, min(len(lista), int(nova_posicao))), c)
    return validar(tl)


def duplicar(tl, cid):
    tl = copy.deepcopy(tl)
    i, c = _achar(tl, cid)
    c2 = copy.deepcopy(c)
    c2["id"] = _id(tl)
    tl["faixas"]["video"].insert(i + 1, c2)
    return validar(tl)


def substituir(tl, cid, arquivo, dur_arquivo, nome=None):
    """Troca a fonte do clipe por outro arquivo, mantendo a duração na timeline quando o arquivo é longo o bastante."""
    tl = copy.deepcopy(tl)
    _, c = _achar(tl, cid)
    alvo = duracao_clipe(c) * c.get("vel", 1.0)
    c.update(fonte=str(arquivo), ini=0.0, fim=round(min(float(dur_arquivo), alvo), 3), dur_fonte=round(float(dur_arquivo), 3),
             nome=nome or Path(arquivo).name)
    return validar(tl)


def propriedades(tl, cid, vol=None, vel=None, fade_in=None, fade_out=None):
    tl = copy.deepcopy(tl)
    _, c = _achar(tl, cid)
    if vol is not None:
        c["vol"] = max(-30.0, min(12.0, float(vol)))
    if vel is not None:
        if not 0.5 <= float(vel) <= 2.0:
            raise ValueError("A velocidade precisa ficar entre 0,5x e 2x")
        c["vel"] = round(float(vel), 3)
    d = duracao_clipe(c)
    if fade_in is not None:
        c["fade_in"] = max(0.0, min(3.0, d / 2, float(fade_in)))
    if fade_out is not None:
        c["fade_out"] = max(0.0, min(3.0, d / 2, float(fade_out)))
    return validar(tl)


def musica_volume(tl, db):
    tl = copy.deepcopy(tl)
    # ajuste em dB sobre o volume que o app escolheu para a música (0 = sem ajuste)
    tl["musica_db"] = None if db is None else max(-30.0, min(10.0, float(db)))
    return tl


def overlay_adicionar(tl, arquivo, tipo, t, dur, dur_arquivo=None, audio=False):
    tl = copy.deepcopy(tl)
    if tipo not in ("imagem", "video"):
        raise ValueError("Tipo de apoio inválido")
    total = duracao(tl)
    t = max(0.0, min(float(t), max(0.0, total - 0.5)))
    dur = max(0.5, min(float(dur), total - t))
    if tipo == "video" and dur_arquivo:
        dur = min(dur, float(dur_arquivo))
    tl["faixas"]["overlay"].append({"id": _id(tl), "arquivo": str(arquivo), "tipo": tipo, "t": round(t, 3), "dur": round(dur, 3),
                                    "ini": 0.0, "x": 0.5, "y": 0.5, "escala": 0.4, "audio": bool(audio and tipo == "video"), "vol": 0.0,
                                    "nome": Path(arquivo).name})
    return tl


def para_apoio(tl, cid, arquivo_base, ondulado=False):
    """Move um clipe da faixa principal para a faixa de apoio (tela cheia, com o som dele), no mesmo instante.
    Na faixa principal fica um espaço vazio (ou o espaço fecha, se ondulado)."""
    tl = copy.deepcopy(tl)
    i, c = _achar(tl, cid)
    if c["fonte"] is None:
        raise ValueError("Esse espaço está vazio")
    t = next(a for cc, a, b in posicoes(tl) if cc["id"] == cid)
    arq = arquivo_base if c["fonte"] == "base" else c["fonte"]
    d = duracao_clipe(c)
    ov = {"id": _id(tl), "arquivo": str(arq), "tipo": "video", "t": round(t, 3), "dur": round(d, 3), "ini": c["ini"],
          "x": 0.5, "y": 0.5, "escala": 1.0, "audio": True, "vol": c.get("vol", 0.0), "nome": c.get("nome") or "Clipe"}
    tl = excluir(tl, cid, ondulado)
    tl["faixas"]["overlay"].append(ov)
    return tl


def overlay_editar(tl, oid, **campos):
    tl = copy.deepcopy(tl)
    for o in tl["faixas"]["overlay"]:
        if o["id"] == oid:
            for k in ("t", "dur", "x", "y", "escala", "vol", "ini"):
                if k in campos and campos[k] is not None:
                    o[k] = float(campos[k])
            if campos.get("audio") is not None and o["tipo"] == "video":
                o["audio"] = bool(campos["audio"])
            o["x"], o["y"] = max(0.0, min(1.0, o["x"])), max(0.0, min(1.0, o["y"]))
            o["escala"] = max(0.05, min(1.0, o["escala"]))
            o["t"] = max(0.0, o["t"])
            o["dur"] = max(0.3, min(o["dur"], max(0.3, duracao(tl) - o["t"])))
            return tl
    raise ValueError("Apoio não encontrado")


def overlay_remover(tl, oid):
    tl = copy.deepcopy(tl)
    n = len(tl["faixas"]["overlay"])
    tl["faixas"]["overlay"] = [o for o in tl["faixas"]["overlay"] if o["id"] != oid]
    if len(tl["faixas"]["overlay"]) == n:
        raise ValueError("Apoio não encontrado")
    return tl


# ---------------- histórico (desfazer/refazer) e gravação segura ----------------

def gravar(arq: Path, dados):
    """Grava por arquivo temporário + troca atômica, para um fechamento inesperado nunca deixar o JSON pela metade."""
    arq = Path(arq)
    tmp = arq.with_suffix(arq.suffix + ".tmp")
    tmp.write_text(json.dumps(dados, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, arq)


def ler(arq: Path, padrao=None):
    try:
        return json.loads(Path(arq).read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return padrao


class Sessao:
    """Estado salvo no disco: timeline.json (atual) e timeline_hist.json (passado e futuro)."""
    LIMITE = 100

    def __init__(self, pasta: Path, criar):
        self.pasta = Path(pasta)
        self.arq = self.pasta / "timeline.json"
        self.arq_h = self.pasta / "timeline_hist.json"
        atual = ler(self.arq)
        try:
            self.tl = migrar(atual) if atual else None
        except ValueError:
            self.tl = None
        if self.tl is None:  # primeira vez, ou arquivo estragado: recomeça da montagem e guarda o estragado ao lado
            if self.arq.exists():
                os.replace(self.arq, self.arq.with_suffix(".quebrado.json"))
            self.tl = criar()
            gravar(self.arq, self.tl)
        h = ler(self.arq_h, {}) or {}
        self.passado = h.get("passado", [])
        self.futuro = h.get("futuro", [])
        self.aplicada = (ler(self.pasta / "timeline_aplicada.json", {}) or {}).get("contador") == self.tl.get("contador") \
            and (ler(self.pasta / "timeline_aplicada.json", {}) or {}).get("hash") == self._hash()

    def _hash(self):
        return json.dumps(self.tl, sort_keys=True)

    def _salvar(self):
        gravar(self.arq, self.tl)
        gravar(self.arq_h, {"passado": self.passado[-self.LIMITE:], "futuro": self.futuro})

    def aplicar_op(self, fn, *a, **k):
        novo = fn(self.tl, *a, **k)
        self.passado.append(self.tl)
        self.futuro = []
        self.tl = novo
        self._salvar()
        return self.tl

    def desfazer(self):
        if not self.passado:
            raise ValueError("Não há o que desfazer")
        self.futuro.append(self.tl)
        self.tl = self.passado.pop()
        self._salvar()
        return self.tl

    def refazer(self):
        if not self.futuro:
            raise ValueError("Não há o que refazer")
        self.passado.append(self.tl)
        self.tl = self.futuro.pop()
        self._salvar()
        return self.tl

    def voltar_ao_original(self, criar):
        self.passado.append(self.tl)
        self.futuro = []
        self.tl = criar()
        self._salvar()
        return self.tl

    def marcar_aplicada(self):
        gravar(self.pasta / "timeline_aplicada.json", {"contador": self.tl.get("contador"), "hash": self._hash()})
        self.aplicada = True


# ---------------- mapeamento de tempos e render ----------------

def segmentos_base(tl):
    """[(src_ini, src_fim, dst_ini, vel)] só dos clipes que vêm da montagem base (têm legenda e efeitos)."""
    return [(c["ini"], c["fim"], a, c.get("vel", 1.0)) for c, a, b in posicoes(tl) if c["fonte"] == "base"]


def mapear_tempo(segs, t):
    """Tempo da montagem base -> tempo na timeline nova (None se o trecho foi removido)."""
    for ini, fim, dst, vel in segs:
        if ini - 1e-6 <= t <= fim + 1e-6:
            return dst + (t - ini) / vel
    return None


def mapear_legenda(palavras, segs):
    novas = []
    for w in palavras:
        meio = (w["s"] + w["e"]) / 2
        for ini, fim, dst, vel in segs:
            if ini <= meio <= fim:
                w = dict(w)
                s = dst + (max(w["s"], ini) - ini) / vel
                e = dst + (min(w["e"], fim) - ini) / vel
                w["s"], w["e"] = round(s, 3), round(max(e, s + 0.05), 3)
                novas.append(w)
                break
    return novas


def mapear_audio(d, segs, total):
    d = copy.deepcopy(d)
    def m(t):
        return mapear_tempo(segs, t)
    if d.get("efeitos"):
        d["efeitos"] = [[a, round(m(t), 3)] for a, t in d["efeitos"] if m(t) is not None]
    if d.get("realces"):
        d["realces"] = [[round(m(x), 3), round(m(y), 3)] for x, y in d["realces"] if m(x) is not None and m(y) is not None and m(y) - m(x) > 0.05]
    if d.get("nomes"):
        d["nomes"] = [[round(m(x), 3), round(m(y), 3), *r] for x, y, *r in d["nomes"] if m(x) is not None and m(y) is not None and m(y) - m(x) > 0.3]
    if d.get("inicios"):
        d["inicios"] = [round(m(t), 3) for t in d["inicios"] if m(t) is not None]
    if d.get("inicio_final") is not None:
        v = m(d["inicio_final"])
        d["inicio_final"] = round(v, 3) if v is not None else None
    if d.get("fim_musica") is not None:
        d["fim_musica"] = round(total, 3)
    return d


def _sonda(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(arq)], capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        raise ValueError("O arquivo não abriu como vídeo ou imagem")
    j = json.loads(r.stdout)
    v = next((s for s in j["streams"] if s["codec_type"] == "video"), None)
    a = next((s for s in j["streams"] if s["codec_type"] == "audio"), None)
    return {"dur": float(j["format"].get("duration") or 0), "audio": a is not None, "video": v is not None,
            "w": v.get("width") if v else None, "h": v.get("height") if v else None}


sondar = _sonda


def _atempo(v):
    return f"atempo={v:.4f}"


def construir_ffmpeg(tl, base: Path, W, H, fps, saida: Path):
    """Monta o comando FFmpeg da timeline inteira (concat dos clipes com volume, fade e velocidade + apoios por cima)."""
    entradas = [str(base)]
    idx = {"base": 0}
    infos = {"base": _sonda(base)}
    partes, rot = [], ""
    n = 0
    for c in tl["faixas"]["video"]:
        d = c["fim"] - c["ini"]
        dur_tl = d / c.get("vel", 1.0)
        if c["fonte"] is None:
            partes.append(f"color=c=black:s={W}x{H}:r={fps}:d={dur_tl:.3f},format=yuv420p,setsar=1[v{n}]")
            partes.append(f"aevalsrc=0:d={dur_tl:.3f}:s=48000:c=stereo[a{n}]")
        else:
            if c["fonte"] not in idx:
                idx[c["fonte"]] = len(entradas)
                entradas.append(c["fonte"])
                infos[c["fonte"]] = _sonda(c["fonte"])
            i, info = idx[c["fonte"]], infos[c["fonte"]]
            ajuste = f"scale={W}:{H}:force_original_aspect_ratio=decrease,pad={W}:{H}:(ow-iw)/2:(oh-ih)/2:black,"
            partes.append(f"[{i}:v]trim={c['ini']:.3f}:{c['fim']:.3f},setpts=(PTS-STARTPTS)/{c.get('vel', 1.0):.4f},{ajuste}fps={fps},format=yuv420p,setsar=1[v{n}]")
            if info["audio"]:
                af = f"[{i}:a]atrim={c['ini']:.3f}:{c['fim']:.3f},asetpts=PTS-STARTPTS"
                if c.get("vel", 1.0) != 1.0:
                    af += "," + _atempo(c["vel"])
                if c.get("vol"):
                    af += f",volume={c['vol']:.1f}dB"
                af += ",aresample=48000,aformat=channel_layouts=stereo"
                if c.get("fade_in"):
                    af += f",afade=t=in:st=0:d={c['fade_in']:.2f}"
                if c.get("fade_out"):
                    af += f",afade=t=out:st={max(0, dur_tl - c['fade_out']):.3f}:d={c['fade_out']:.2f}"
                partes.append(af + f"[a{n}]")
            else:
                partes.append(f"aevalsrc=0:d={dur_tl:.3f}:s=48000:c=stereo[a{n}]")
        rot += f"[v{n}][a{n}]"
        n += 1
    partes.append(f"{rot}concat=n={n}:v=1:a=1[vc][ac]")
    vant = "[vc]"
    extra = []
    aud_ov = []
    for j, o in enumerate(tl["faixas"]["overlay"]):
        k = len(entradas) + len(extra)
        if o["tipo"] == "imagem":
            extra += ["-loop", "1", "-framerate", str(fps), "-t", f"{o['dur']:.3f}", "-i", o["arquivo"]]
            partes.append(f"[{k}:v]scale={int(W * o['escala'])}:-2,format=rgba,setpts=PTS-STARTPTS+{o['t']:.3f}/TB[o{j}]")
        else:
            extra += ["-i", o["arquivo"]]
            partes.append(f"[{k}:v]trim={o.get('ini', 0):.3f}:{o.get('ini', 0) + o['dur']:.3f},setpts=PTS-STARTPTS+{o['t']:.3f}/TB,"
                          f"scale={int(W * o['escala'])}:-2,format=rgba[o{j}]")
            if o.get("audio") and _sonda(o["arquivo"])["audio"]:
                ms = int(o["t"] * 1000)
                partes.append(f"[{k}:a]atrim={o.get('ini', 0):.3f}:{o.get('ini', 0) + o['dur']:.3f},asetpts=PTS-STARTPTS,aresample=48000,"
                              f"aformat=channel_layouts=stereo,volume={o.get('vol', 0.0):.1f}dB,adelay={ms}|{ms}[ao{j}]")
                aud_ov.append(f"[ao{j}]")
        partes.append(f"{vant}[o{j}]overlay=x={o['x']:.3f}*W-w/2:y={o['y']:.3f}*H-h/2:enable='between(t,{o['t']:.3f},{o['t'] + o['dur']:.3f})':eof_action=pass[ov{j}]")
        vant = f"[ov{j}]"
    amap = "[ac]"
    if aud_ov:
        partes.append(f"[ac]{''.join(aud_ov)}amix=inputs={1 + len(aud_ov)}:normalize=0:duration=first[am]")
        amap = "[am]"
    cmd = ["ffmpeg", "-y", "-hide_banner", "-v", "error"]
    for e in entradas:
        cmd += ["-i", e]
    cmd += extra
    cmd += ["-filter_complex", ";".join(partes), "-map", vant, "-map", amap, "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
            "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart", str(saida)]
    return cmd


def renderizar(tl, trabalho: Path, W, H, fps):
    """Gera a nova montagem.mp4 a partir da timeline e a legenda/áudio correspondentes. Partindo SEMPRE dos
    arquivos *_base, então aplicar duas vezes dá o mesmo resultado e nada original é perdido."""
    base = trabalho / "montagem_base.mp4"
    if not base.exists():
        raise RuntimeError("A montagem de base não existe mais (arquivos de trabalho já foram limpos).")
    validar(tl)
    novo = trabalho / "_montagem_tl.mp4"
    novo.unlink(missing_ok=True)
    cmd = construir_ffmpeg(tl, base, W, H, fps, novo)
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0 or not novo.exists() or novo.stat().st_size < 1000:
        novo.unlink(missing_ok=True)
        raise RuntimeError("Não consegui montar a timeline. O vídeo anterior foi mantido.")
    segs = segmentos_base(tl)
    total = duracao(tl)
    leg = ler(trabalho / "legenda_base.json", [])
    gravar(trabalho / "legenda.json", mapear_legenda(leg, segs))
    aud = ler(trabalho / "audio_base.json", {})
    if aud:
        gravar(trabalho / "audio.json", mapear_audio(aud, segs, total))
    os.replace(novo, trabalho / "montagem.mp4")
    return total


ARQUIVOS = ("timeline.json", "timeline_hist.json", "timeline_aplicada.json", "timeline.quebrado.json",
            "montagem_base.mp4", "legenda_base.json", "audio_base.json", "_montagem_tl.mp4")


def limpar(trabalho: Path):
    """Apaga a timeline e os arquivos de base (quando o vídeo é refeito do zero)."""
    for n in ARQUIVOS:
        (Path(trabalho) / n).unlink(missing_ok=True)
