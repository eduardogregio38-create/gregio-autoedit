"""Quality gate: revisa o ARQUIVO FINAL renderizado (não o roteiro) antes de dizer que está pronto para aprovação.
Tudo aqui é medição objetiva com FFmpeg/FFprobe, local. Defeitos técnicos viram "bloqueios"; coisas que só uma
pessoa consegue julgar (estética, ritmo) viram "avisos" de revisão sugerida. Cada problema traz o tempo (timecode)."""
import json
import re
import subprocess
from pathlib import Path


def _tc(t):
    t = max(0.0, float(t))
    return "%d:%04.1f" % (t // 60, t % 60)


def _probe(arq):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", str(arq)],
                       capture_output=True, text=True, timeout=60)
    if r.returncode != 0:
        return None
    try:
        return json.loads(r.stdout)
    except ValueError:
        return None


def _fps(s):
    try:
        a, b = s.get("avg_frame_rate", "0/1").split("/")
        return float(a) / float(b) if float(b) else 0.0
    except (ValueError, ZeroDivisionError):
        return 0.0


def medir(arq, tem_audio=True):
    """Uma passada pelo arquivo medindo loudness, true peak, silêncio, quadros pretos e congelados."""
    cmd = ["ffmpeg", "-hide_banner", "-nostats", "-i", str(arq), "-vf", "blackdetect=d=0.4:pix_th=0.10,freezedetect=n=-60dB:d=2"]
    if tem_audio:
        cmd += ["-af", "ebur128=peak=true,silencedetect=n=-50dB:d=1.2"]
    cmd += ["-f", "null", "-"]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    log = r.stderr
    m = {"pretos": [], "congelados": [], "silencios": []}
    for a, b in re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", log):
        m["pretos"].append((float(a), float(b)))
    ini = None
    for linha in log.splitlines():
        x = re.search(r"freeze_start: ([\d.]+)", linha)
        if x:
            ini = float(x.group(1))
        x = re.search(r"freeze_end: ([\d.]+)", linha)
        if x and ini is not None:
            m["congelados"].append((ini, float(x.group(1))))
            ini = None
    if ini is not None:
        m["congelados"].append((ini, None))
    ini = None
    for linha in log.splitlines():
        x = re.search(r"silence_start: (-?[\d.]+)", linha)
        if x:
            ini = max(0.0, float(x.group(1)))
        x = re.search(r"silence_end: ([\d.]+)", linha)
        if x and ini is not None:
            m["silencios"].append((ini, float(x.group(1))))
            ini = None
    if ini is not None:
        m["silencios"].append((ini, None))
    resumo = log.rsplit("Summary:", 1)[-1] if "Summary:" in log else ""
    x = re.search(r"I:\s+(-?[\d.]+) LUFS", resumo)
    m["lufs"] = float(x.group(1)) if x else None
    x = re.search(r"Peak:\s+(-?[\d.]+) dBFS", resumo)
    m["true_peak"] = float(x.group(1)) if x else None
    return m


def verificar(arq, esperado=None, estado=None, estilo_legenda=None):
    """Devolve {"ok", "bloqueios", "avisos", "medidas"}. ok=True só se nenhum bloqueio.
    esperado: {"largura","altura","duracao"(aprox.),"audio"(bool),"lufs"(alvo),"tolerancia_lufs"}"""
    esperado = esperado or {}
    bloqueios, avisos = [], []
    arq = Path(arq)

    def B(codigo, texto, t=None):
        bloqueios.append({"codigo": codigo, "texto": texto + (f" (em {_tc(t)})" if t is not None else ""), "t": t})

    def A(codigo, texto, t=None):
        avisos.append({"codigo": codigo, "texto": texto + (f" (em {_tc(t)})" if t is not None else ""), "t": t})

    if not arq.exists() or arq.stat().st_size < 10_000:
        B("arquivo", "O arquivo final não existe ou está pequeno demais")
        return {"ok": False, "bloqueios": bloqueios, "avisos": avisos, "medidas": {}}
    info = _probe(arq)
    if not info:
        B("ilegivel", "O arquivo final não pôde ser lido (incompleto ou corrompido)")
        return {"ok": False, "bloqueios": bloqueios, "avisos": avisos, "medidas": {}}
    vs = [s for s in info["streams"] if s.get("codec_type") == "video"]
    au = [s for s in info["streams"] if s.get("codec_type") == "audio"]
    medidas = {}
    if not vs:
        B("sem_video", "O arquivo final não tem imagem")
        return {"ok": False, "bloqueios": bloqueios, "avisos": avisos, "medidas": medidas}
    v = vs[0]
    dur = float(info["format"].get("duration") or 0)
    medidas.update(duracao=round(dur, 2), largura=v.get("width"), altura=v.get("height"), codec=v.get("codec_name"), fps=round(_fps(v), 2))
    if v.get("codec_name") not in ("h264", "hevc"):
        B("codec", f"O vídeo está em {v.get('codec_name')}, formato que Instagram e celulares podem recusar")
    if esperado.get("largura") and (v.get("width"), v.get("height")) != (esperado["largura"], esperado["altura"]):
        B("resolucao", f"Tamanho {v.get('width')}x{v.get('height')}; o esperado era {esperado['largura']}x{esperado['altura']}")
    f = _fps(v)
    if f and not (23 <= f <= 61):
        A("fps", f"Taxa de quadros incomum ({f:.1f} fps)")
    if dur < 1:
        B("duracao", "O vídeo final tem menos de 1 segundo")
    if esperado.get("duracao") and dur and abs(dur - esperado["duracao"]) > max(1.5, 0.08 * esperado["duracao"]):
        B("duracao", f"Duração {dur:.1f}s difere do planejado ({esperado['duracao']:.1f}s): pode estar truncado")
    deve_ter_audio = esperado.get("audio", True)
    if deve_ter_audio and not au:
        B("sem_audio", "O vídeo final está sem áudio")
    if au and vs:
        da = float(au[0].get("duration") or 0)
        dv = float(v.get("duration") or dur)
        if da and dv and abs(da - dv) > 1.0:
            B("sincronismo", f"Áudio ({da:.1f}s) e imagem ({dv:.1f}s) têm durações diferentes: o som pode sair de sincronia")
        elif da and dv and abs(da - dv) > 0.6:
            A("sincronismo_leve", f"Áudio ({da:.1f}s) e imagem ({dv:.1f}s) terminam em momentos um pouco diferentes", min(da, dv))
        if au[0].get("channels", 2) < 1:
            B("canais", "Áudio sem canais")
    if v.get("color_transfer") in ("smpte2084", "arib-std-b67"):
        B("hdr", "O vídeo final ainda está em HDR: no Instagram e em muitos celulares as cores ficam lavadas ou estouradas")
    luz = _luminancia_media(arq)
    if luz is not None:
        medidas["luminancia"] = round(luz, 1)
        if luz < 45:
            A("imagem_escura", f"Imagem muito escura no geral (luminância média {luz:.0f} de 255)", 0)
        elif luz > 205:
            A("imagem_clara", f"Imagem muito clara no geral (luminância média {luz:.0f} de 255)", 0)
    m = medir(arq, bool(au))
    medidas.update(lufs=m["lufs"], true_peak=m["true_peak"])
    for a, b in m["pretos"]:
        fim = b if b is not None else dur
        if a < 0.1 and fim < 0.6:
            continue  # um piscar curto de preto na entrada costuma ser intencional
        if fim >= dur - 0.6 and (fim - a) <= 1.0:
            continue
        B("preto", f"Tela preta de {fim - a:.1f}s", a)
        if a < 0.1 and fim <= 3.0:
            medidas["aparar_ini"] = max(medidas.get("aparar_ini", 0.0), round(fim, 2))
        elif fim >= dur - 0.2 and fim - a <= 3.0:
            medidas["aparar_fim"] = min(medidas.get("aparar_fim", dur), round(a, 2))
    for a, b in m["congelados"]:
        fim = b if b is not None else dur
        if fim - a >= 4:
            B("congelado", f"Imagem congelada por {fim - a:.1f}s", a)
        else:
            A("congelado", f"Imagem parada por {fim - a:.1f}s (pode ser proposital)", a)
    if au:
        for a, b in m["silencios"]:
            fim = b if b is not None else dur
            if a < 0.1 and fim > 1.5:
                A("silencio_inicio", f"{fim:.1f}s de silêncio no começo", 0)
                if fim <= 3.0:
                    medidas["aparar_ini"] = max(medidas.get("aparar_ini", 0.0), round(max(0.0, fim - 0.15), 2))
            elif fim >= dur - 0.2 and fim - a > 2.5:
                A("silencio_fim", f"{fim - a:.1f}s de silêncio no fim", a)
                if fim - a <= 3.0:
                    medidas["aparar_fim"] = min(medidas.get("aparar_fim", dur), round(a + 0.3, 2))
            elif fim - a >= 3:
                B("silencio", f"Silêncio de {fim - a:.1f}s no meio do vídeo", a)
        if m["lufs"] is None:
            A("loudness", "Não foi possível medir o volume")
        else:
            alvo = esperado.get("lufs", -14)
            tol = esperado.get("tolerancia_lufs", 3.0)
            if m["lufs"] < -45:
                B("mudo", "O áudio está praticamente mudo")
            elif abs(m["lufs"] - alvo) > tol:
                B("loudness", f"Volume em {m['lufs']:.1f} LUFS; o alvo é {alvo} LUFS (tolerância ±{tol:g})")
        if m["true_peak"] is not None and m["true_peak"] > -0.3:
            B("clipping", f"Pico de áudio em {m['true_peak']:.1f} dBFS: pode estar distorcendo")
    # legendas dentro da área segura de Reels/Stories (centro do texto entre 12% e 78% da altura)
    if isinstance(estilo_legenda, dict) and isinstance(estilo_legenda.get("pos_y"), (int, float)):
        if not (0.12 <= estilo_legenda["pos_y"] <= 0.78):
            A("legenda_segura", "A legenda está fora da área segura do Reels (pode ficar escondida pela interface)")
    if estado:
        for it in editorial(estado, dur):
            A(it["codigo"], it["texto"], it.get("t"))
    return {"ok": not bloqueios, "bloqueios": bloqueios, "avisos": avisos, "medidas": medidas}


def editorial(estado, duracao=None):
    """Verificações editoriais que dá para medir no roteiro: cenas longas/curtas demais, repetição, pouca variedade."""
    achados = []
    blocos = [b for b in (estado.get("roteiro") or []) if isinstance(b, dict)]
    t = 0.0
    usados = {}
    vistos = []
    for b in blocos:
        trs = b.get("trechos") or []
        d = sum(max(0.0, x.get("fim", 0) - x.get("ini", 0)) for x in trs) or float(b.get("duracao") or 0)
        if d > 14 and b.get("tipo") != "fala":
            achados.append({"codigo": "cena_longa", "texto": f"Cena de apoio com {d:.0f}s, pode cansar", "t": t})
        for x in trs:
            arq = b.get("item")
            if arq is None:
                continue
            seg = (arq, x.get("ini", 0), x.get("fim", 0))
            for o in vistos:
                if o[0] == arq and min(o[2], seg[2]) - max(o[1], seg[1]) > 0.5:
                    achados.append({"codigo": "repeticao", "texto": "O mesmo momento de um take aparece duas vezes", "t": t})
                    break
            vistos.append(seg)
            usados[arq] = usados.get(arq, 0) + max(0.0, seg[2] - seg[1])
        t += d
    total = sum(usados.values())
    if total > 8 and len(usados) > 2 and max(usados.values()) / total > 0.7:
        achados.append({"codigo": "pouca_variedade", "texto": "Um único take ocupa mais de 70% do vídeo", "t": None})
    curtas = 0
    for b in blocos:
        for x in b.get("trechos") or []:
            if 0 < x.get("fim", 0) - x.get("ini", 0) < 0.5:
                curtas += 1
    if curtas >= 4:
        achados.append({"codigo": "cortes_rapidos", "texto": f"{curtas} cortes muito rápidos (menos de 0,5s)", "t": None})
    return achados


def _luminancia_media(arq):
    """Luminância média (0 a 255) de um quadro por segundo, pelo signalstats do FFmpeg."""
    r = subprocess.run(["ffmpeg", "-hide_banner", "-v", "error", "-i", str(arq), "-an", "-vf", "fps=1,scale=160:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file=-",
                        "-f", "null", "-"], capture_output=True, text=True, timeout=300)
    vals = [float(x) for x in re.findall(r"YAVG=([0-9.]+)", r.stdout + r.stderr)]
    return sum(vals) / len(vals) if vals else None


def corrigir_volume(arq, lufs_atual, alvo=-14.0):
    """Correção automática de volume: ajusta o ganho e segura picos, sem refazer a imagem. Devolve True se refez."""
    if lufs_atual is None or lufs_atual < -45:
        return False
    ganho = max(-18.0, min(18.0, alvo - lufs_atual))
    novo = Path(arq).with_suffix(".corrigido.mp4")
    r = subprocess.run(["ffmpeg", "-y", "-hide_banner", "-v", "error", "-i", str(arq), "-c:v", "copy",
                        "-af", f"volume={ganho:.2f}dB,alimiter=limit=0.89:level=disabled", "-c:a", "aac", "-b:a", "192k",
                        "-movflags", "+faststart", str(novo)], capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not novo.exists() or novo.stat().st_size < 10_000:
        novo.unlink(missing_ok=True)
        return False
    novo.replace(arq)
    return True


def aparar_pontas(arq, ini, fim):
    """Tira tela preta ou silêncio do começo e do fim. Refaz a imagem (precisa), então só é usado em trechos curtos."""
    novo = Path(arq).with_suffix(".aparado.mp4")
    cmd = ["ffmpeg", "-y", "-hide_banner", "-v", "error", "-ss", f"{ini:.2f}"]
    if fim:
        cmd += ["-to", f"{fim:.2f}"]
    cmd += ["-i", str(arq), "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p", "-c:a", "aac", "-b:a", "192k",
            "-movflags", "+faststart", str(novo)]
    r = subprocess.run(cmd, capture_output=True, text=True, timeout=900)
    if r.returncode != 0 or not novo.exists() or novo.stat().st_size < 10_000:
        novo.unlink(missing_ok=True)
        return False
    novo.replace(arq)
    return True


def revisar_e_corrigir(arq, esperado=None, estado=None, estilo_legenda=None, tentativas=1):
    """Verifica e corrige o que dá sozinho, com no máximo `tentativas` rodadas: volume (ganho + limitador) e pontas
    com tela preta ou silêncio. Depois verifica de novo. O que não dá para corrigir fica como bloqueio ou aviso."""
    res = verificar(arq, esperado, estado, estilo_legenda)
    res["correcoes"] = []
    for _ in range(tentativas):
        feito = False
        med = dict(res["medidas"])
        if not (esperado or {}).get("aparar_comeco", False):
            med.pop("aparar_ini", None)   # tirar o começo desalinharia o .srt e o pacote de edição: só o fim é aparado sozinho
        if "aparar_ini" in med or "aparar_fim" in med:
            if aparar_pontas(arq, med.get("aparar_ini", 0.0), med.get("aparar_fim")):
                res["correcoes"].append("começo ou fim sem imagem ou som foram aparados")
                if esperado and esperado.get("duracao"):
                    esperado = {**esperado, "duracao": None}   # a duração planejada não vale mais depois de aparar
                feito = True
        res2 = verificar(arq, esperado, estado, estilo_legenda) if feito else res
        vol = [b for b in res2["bloqueios"] if b["codigo"] in ("loudness", "clipping")]
        if vol and len(vol) == len(res2["bloqueios"]):
            alvo = (esperado or {}).get("lufs", -14)
            if corrigir_volume(arq, res2["medidas"].get("lufs"), alvo):
                res2 = verificar(arq, esperado, estado, estilo_legenda)
                res["correcoes"].append("volume ajustado automaticamente")
                feito = True
        if not feito:
            break
        res = {**res2, "correcoes": res["correcoes"]}
    return res
