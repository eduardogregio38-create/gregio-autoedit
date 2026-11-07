# Auditoria técnica do Gregio AutoEdit (base 2.6.1, trabalho em 2.7.0)

Feita lendo o código da 2.6.1 e rodando os testes que já existiam antes de qualquer mudança (linha de base em `docs/_baseline.txt`).

## 1. Arquitetura

| Camada | Arquivos | O que faz |
|---|---|---|
| Janela | `electron/` | Electron para Mac e Windows. Abre o servidor local, guarda a chave local cifrada (safeStorage) e mostra `app/index.html`. |
| Servidor local | `app/servidor.py` | `ThreadingHTTPServer` em 127.0.0.1, chave de sessão em todo `/api`, checagem de Host e Origin, CSP. Fila de projetos, contas, Drive, configurações, aprendizado. |
| Motor | `motor/analise.py` | Sonda arquivos, transcrição (faster-whisper), nitidez/exposição/tremor por segundo, assinatura de cor, energia do áudio. |
| | `motor/selecao.py` | Escolhe falas, imagens do local, ordem, gancho e duração. |
| | `motor/ritmo.py` | BPM da música, ponto inicial e cortes na batida. |
| | `motor/editor.py` | Orquestra planejar, renderizar, refazer final, cortar trecho. Grava `estado.json`. |
| | `motor/render.py` | FFmpeg: blocos, transições, cadeia de áudio, música, legenda queimada, HDR. |
| | `motor/exportar.py`, `motor/capa.py` | Legenda ASS/SRT, capa automática e fontes. |
| | `motor/qualidade.py` (novo) | Revisão técnica e editorial do arquivo final. |
| | `motor/timeline.py` (novo) | Timeline não destrutiva. |

Dados ficam por conta em `Contas/<email>` (projetos, configurações, token do Google cifrado). Nada sai do computador, exceto o envio ao Drive que a pessoa aprova.

## 2. Fluxo de uma edição

1. Takes copiados para o projeto (`takes/`), análise (voz, imagem, áudio).
2. `selecao.montar_roteiro`: separa fala de imagem do local, remove take repetido, escolhe janelas de imagem por nota visual e variedade de cor, define abertura, miolo e fechamento, gancho opcional.
3. Música escolhida com semente do projeto, cortes alinhados à batida.
4. `render.py` gera cada bloco, junta com transições, mixa (voz, música com ducking, efeitos), queima legenda.
5. Capa gerada.
6. **Novo:** `servidor.revisar_video` mede o arquivo final inteiro, tenta corrigir o que dá (volume) e grava o resultado no projeto. O card mostra o selo.
7. Pessoa aprova, reprova (nova variação) ou ajusta (legenda, música, corte, **editor**, **editor de capa**).

## 3. Endpoints (todos exigem a chave de sessão)

Existentes: `abrir, abrir_picker, acao, ajuda, ajuste, apagar_conta, aprendizado, arquivo, aviso_musica, avisos, capa_imagem, capa_previa, capa_teste, concluir, configuracoes, destino, enviar_musica, estado, estatisticas, legenda, limpar_agora, login, logo, logo_paleta, marca, musica, musicas, nome, novo, ouvir, picker, preferencias, projetos, quadro, relatorio, sair, takes, tutorial`.

Novos na 2.7.0: `timeline` (GET/POST), `timeline_video`, `timeline_quadro`, `capa_editor`, `capa_arte`, `capa_modelos`, `fonte`, `quadro_final`.

## 4. Formatos aceitos e dependências

Vídeo: `.mp4 .mov .mkv .avi .m4v .mts .3gp .webm`. Áudio de música: `.mp3 .wav .m4a .aac .ogg .flac`. FFmpeg e ffprobe são baixados em `build/preparar.py` (BtbN no Windows, martin-riedl/evermeet no macOS). Whisper por faster-whisper. HDR: `render._tonemap()` usa `zscale` quando existe.

Cadeia de áudio já existente: high-pass, redução de ruído (afftdn/arnndn), EQ, de-esser, compressor, sidechain para o ducking da música, `loudnorm` em -14 LUFS, TP -1,5 no mix final.

## 5. Problemas encontrados e o que foi feito

| # | Achado | Gravidade | Situação na 2.7.0 |
|---|---|---|---|
| 1 | Sorteios sem semente (6 pontos: seleção, efeitos, música). O mesmo projeto gerava edições diferentes e um defeito não era reproduzível. | Alta | **Corrigido.** Semente por conteúdo do projeto + número de variação (muda só em Reprovar/Refazer). `teste_determinismo.py`. |
| 2 | Nenhuma verificação do arquivo final. O app entregava vídeo mudo, estourado ou com trecho preto sem avisar. | Alta | **Corrigido.** `qualidade.py` (14 bloqueios e avisos medidos com ffprobe/ffmpeg) + correção automática de volume + selo no card. |
| 3 | Decisões de edição sem justificativa registrada. | Média | **Corrigido.** Cada bloco do roteiro e cada take descartado traz `motivo` no `estado.json`. |
| 4 | Imagens de uma montagem escolhidas por variedade, mas ordenadas sem olhar continuidade (podia saltar de escuro para claro ou repetir plano parecido). | Média | **Corrigido.** `ordenar_continuidade`. |
| 5 | Edição fina só por "cortar trecho". Sem dividir, reordenar, trocar take. | Média | **Implementado.** Timeline + tela "Abrir no editor". |
| 6 | Capa só por estilos fixos. | Média | **Implementado.** Editor visual de capa em camadas. |
| 7 | Estabilização (deshake) falhava no Mac. | Alta | Corrigido na 2.6.1 (rx=32 + fallback). Mantido. |
| 8 | Dados misturados entre contas. | Alta | Corrigido na 2.6.0 (perfis por conta, token cifrado). Mantido. |
| 9 | Testes do workflow não incluíam determinismo, qualidade, editorial e timeline. | Baixa | **Corrigido** em `instaladores.yml`. |

## 6. Riscos que continuam

- Transcrição com vídeo de iPhone longo em máquina fraca pode demorar. Não medido nesta rodada.
- A revisão técnica corrige volume e tela preta ou silêncio no fim. Preto no meio, congelado, mudo e outros são apontados, mas não corrigidos sozinhos.
- A análise de imagem mede nitidez, exposição, tremor, cor, composição e horizonte. Rosto só com o Haar do OpenCV disponível. Não há reconhecimento de ambiente ou tipo de plano.
- O editor tem uma faixa principal e uma de apoio.
- Instaladores Mac/Windows não foram gerados nesta rodada (a regra era não publicar).

## 7. Prioridades usadas

P0 confiabilidade e qualidade editorial, P1 timeline, P2 capa, P3 inteligência. O que coube e o que não coube está em `CHANGELOG_2.7.0.md`.
