"""Quality gate: um vídeo bom passa e cada defeito plantado de propósito é pego. Uso: python testes/teste_qualidade.py"""
import shutil, subprocess, sys, tempfile
from pathlib import Path
RAIZ = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(RAIZ / "motor"))
import qualidade  # noqa: E402

S = Path(tempfile.mkdtemp(prefix="gregio_q_"))
def ff(*a):
    subprocess.run(["ffmpeg", "-v", "error", "-y", *a], check=True)
def gerar(nome, vf="null", af="anull", dur=6, tam="1080x1920", audio=True, v="testsrc2"):
    fonte = f"color=c=0x808080:s={tam}:r=30:d={dur}" if v == "cinza" else f"{v}=s={tam}:r=30:d={dur}"
    cmd = ["-f", "lavfi", "-i", fonte]
    if audio:
        cmd += ["-f", "lavfi", "-i", f"sine=f=220:d={dur}", "-af", af]
    cmd += ["-vf", vf, "-c:v", "libx264", "-pix_fmt", "yuv420p"] + (["-c:a", "aac"] if audio else ["-an"]) + [str(S / nome)]
    ff(*cmd)
    return S / nome
ESP = {"largura": 1080, "altura": 1920, "duracao": 6, "audio": True, "lufs": -14}
falhas = []
def conferir(nome, arq, codigo, esperado=ESP):
    r = qualidade.verificar(arq, esperado)
    cods = [b["codigo"] for b in r["bloqueios"]]
    ok = (codigo in cods) if codigo else r["ok"]
    print(("OK   " if ok else "FALHA"), nome, "->", cods or "sem bloqueios", [a["codigo"] for a in r["avisos"]])
    if not ok: falhas.append(nome)
    return r

# vídeo bom: seno a -14 LUFS aproximado (volume ajustado), imagem normal
bom = gerar("bom.mp4", af="volume=-4dB")
r = qualidade.verificar(bom, {**ESP, "lufs": qualidade.medir(bom)["lufs"]})
print("OK   " if r["ok"] else "FALHA", "vídeo bom passa:", r["bloqueios"], r["medidas"]); (not r["ok"]) and falhas.append("bom")
# defeitos plantados
conferir("arquivo truncado", (S/"trunc.mp4").write_bytes(bom.read_bytes()[: len(bom.read_bytes()) // 4]) and S/"trunc.mp4", "ilegivel")
conferir("sem áudio", gerar("mudo.mp4", audio=False), "sem_audio")
conferir("áudio mudo", gerar("silencio.mp4", af="volume=-90dB"), "mudo")
conferir("tamanho errado", gerar("pequeno.mp4", tam="540x960"), "resolucao")
conferir("tela preta no meio", gerar("preto.mp4", vf="drawbox=enable='between(t,2,4.5)':x=0:y=0:w=iw:h=ih:color=black:t=fill"), "preto")
conferir("imagem congelada", gerar("congelado.mp4", v="cinza"), "congelado")
conferir("clipping", gerar("clip.mp4", af="volume=19dB"), "clipping")
conferir("volume muito baixo", gerar("baixo.mp4", af="volume=-12dB"), "loudness")
conferir("duração truncada", gerar("curto.mp4", dur=3), "duracao")
conferir("silêncio no meio", gerar("meio_mudo.mp4", af="volume=enable='between(t,1.5,5)':volume=0"), "silencio")
# desalinhamento A/V: áudio mais curto que a imagem
ff("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=6", "-f", "lavfi", "-i", "sine=f=220:d=3", "-c:v", "libx264", "-pix_fmt", "yuv420p", "-c:a", "aac", str(S/"dessinc.mp4"))
conferir("áudio e imagem com durações diferentes", S/"dessinc.mp4", "sincronismo")
# correção automática do volume
alto = gerar("alto.mp4", af="volume=-2dB")
res = qualidade.revisar_e_corrigir(alto, {**ESP, "lufs": -14, "tolerancia_lufs": 2})
print("OK   " if res["ok"] and res["correcoes"] else "FALHA", "correção automática de volume:", res["correcoes"], res["medidas"].get("lufs"), [b["codigo"] for b in res["bloqueios"]])
(not (res["ok"] and res["correcoes"])) and falhas.append("correcao")
escuro = gerar("escuro.mp4", vf="eq=brightness=-0.7")
r = qualidade.verificar(escuro, ESP); cods = [a["codigo"] for a in r["avisos"]]
print("OK   " if "imagem_escura" in cods else "FALHA", "imagem muito escura vira aviso:", cods, r["medidas"].get("luminancia")); ("imagem_escura" not in cods) and falhas.append("escuro")
ff("-f", "lavfi", "-i", "testsrc2=s=1080x1920:r=30:d=3", "-f", "lavfi", "-i", "sine=f=220:d=3", "-vf", "format=yuv420p10le,setparams=color_trc=smpte2084:colorspace=bt2020nc:color_primaries=bt2020", "-c:v", "libx265", "-pix_fmt", "yuv420p10le", "-x265-params", "colorprim=bt2020:transfer=smpte2084:colormatrix=bt2020nc", "-c:a", "aac", "-tag:v", "hvc1", str(S/"hdr.mp4"))
conferir("final ainda em HDR", S/"hdr.mp4", "hdr", {**ESP, "duracao": 3})
# correção automática: 1,6 s de tela preta no começo e 2 s de silêncio no fim
pt = gerar("pontas.mp4", dur=8, vf="drawbox=enable='lt(t,1.6)':x=0:y=0:w=iw:h=ih:color=black:t=fill", af="volume=-4dB:enable='lt(t,6)',volume=0:enable='gte(t,6)'")
d0 = qualidade.medir(pt)
res = qualidade.revisar_e_corrigir(pt, {"largura": 1080, "altura": 1920, "audio": True, "lufs": -14, "tolerancia_lufs": 99, "aparar_comeco": True})
dn = float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "default=nw=1:nk=1", str(pt)], capture_output=True, text=True).stdout)
bons = any("aparados" in c for c in res["correcoes"]) and dn < 7.0 and not [b for b in res["bloqueios"] if b["codigo"] == "preto"]
print("OK   " if bons else "FALHA", "aparar tela preta no começo e silêncio no fim:", res["correcoes"], "duração %.2f" % dn, [b["codigo"] for b in res["bloqueios"]])
(not bons) and falhas.append("aparar")
# editorial
est = {"roteiro": [{"tipo": "fala", "item": "a.mp4", "trechos": [{"ini": 0, "fim": 20}]}, {"tipo": "fala", "item": "a.mp4", "trechos": [{"ini": 5, "fim": 9}]}]}
ed = qualidade.editorial(est)
print("OK   " if {"repeticao"} <= {a["codigo"] for a in ed} else "FALHA", "editorial pega repetição:", [a["codigo"] for a in ed])
shutil.rmtree(S, ignore_errors=True)
print("\n%d falha(s)" % len(falhas)); sys.exit(1 if falhas else 0)
