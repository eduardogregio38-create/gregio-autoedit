# Gregio AutoEdit 2.7.0 (não publicada)

Versão preparada a partir da 2.6.1. Número de versão já ajustado em `electron/package.json`. Nenhuma tag, release ou instalador foi criado.

## Edição automática: qualidade editorial e confiabilidade

- **Mesmo projeto, mesma edição.** Todos os sorteios (ordem das falas, escolha de imagens, estilo de montagem, efeitos, música) passaram a usar uma semente calculada do conteúdo do projeto (nomes, tamanhos, configuração) mais um número de variação. Reprovar ou refazer aumenta a variação, então "outra versão" muda de verdade e um defeito pode ser reproduzido.
- **Cada decisão tem justificativa.** O `estado.json` agora guarda, para cada bloco, o motivo (nota visual, distância de cor da cena anterior, clareza e certeza da fala, hesitações removidas, gancho escolhido por pergunta/número/promessa, imagem extra por duração mínima do Reels) e, para cada take descartado por repetição, qual take ficou e com qual nota.
- **Continuidade visual.** As imagens de uma montagem não saem mais só "diferentes entre si": a ordem de exibição começa pela melhor imagem e busca, a cada corte, uma variação de cor/luz perto de um alvo (nem salto brusco, nem plano quase igual em seguida).
- **Revisão do vídeo renderizado inteiro** (`motor/qualidade.py`), depois de cada edição e de cada refação de música, legenda ou timeline:
  - Bloqueios: arquivo ilegível, sem vídeo, codec, resolução, duração fora do esperado, sem áudio, áudio fora de sincronia, mudo, volume fora de -14 LUFS ± 3, pico estourado, trecho preto, imagem congelada, silêncio longo.
  - Avisos: legenda fora da área segura, silêncio no começo ou fim, fps diferente.
  - Editorial (lido do `estado.json`): cena longa demais, repetição do mesmo take, pouca variedade, cortes rápidos demais.
  - Correção automática: volume (ganho + limitador, sem recodificar a imagem). O resto é apontado com horário.
  - O card do vídeo mostra "Passou na revisão técnica" ou "Revisão necessária" com os pontos.

## Editor do vídeo ("Abrir no editor")

- Timeline não destrutiva, salva em `timeline.json` (versionada, com migração), histórico em `timeline_hist.json`. Gravação atômica, arquivo estragado é guardado ao lado e o editor recomeça do original.
- Operações: dividir, aparar pelas bordas, apagar fechando o espaço ou deixando vazio, mover, duplicar, trocar por outro take, velocidade (0,5x a 2x), volume, entrada e saída suaves, apoio (imagem ou vídeo por cima, com posição, tamanho e duração), ajuste do volume da música, desfazer e refazer (até 100), voltar ao original.
- "Aplicar" renderiza a timeline com FFmpeg a partir da montagem original preservada (aplicar duas vezes dá o mesmo resultado), remapeia legenda e efeitos de áudio, refaz música, legenda e passa pela revisão técnica.
- Tela: player, régua com cursor, faixa de clipes com miniatura, faixa de apoio, painel de propriedades, zoom, grudar nas pontas, atalhos (espaço, S, Delete, Shift+Delete, Alt+setas, Ctrl+Z, Ctrl+Shift+Z).
- Projetos antigos abrem normalmente (a timeline nasce da montagem pronta). Se os arquivos de trabalho já foram limpos depois da aprovação, o app avisa e sugere Reprovar.

## Editor de capa

- Canvas 1080x1920 com camadas de texto (fonte do app, tamanho, cor, contorno, sombra, caixa, alinhamento), formas (retângulo, elipse), imagens e logo; mover, redimensionar pelo canto, girar, opacidade, ordem, duplicar, ocultar, apagar.
- Fundo a partir de quadro de um take, quadro do vídeo final, capa automática, imagem do computador ou cor lisa.
- Grade 3x3, recorte 4:5 do Instagram, área segura dos botões do Reels, guias que grudam no centro e nas margens.
- Desfazer e refazer, modelos salvos (JSON versionado, sem imagens do projeto), exportar PNG e JPEG, "Usar como capa" grava o JPEG 1080x1920 e o modelo no projeto (reabrir recupera as camadas).

## Outros

- `instaladores.yml` agora roda também os testes editorial, determinismo, qualidade e timeline.
- Servidor recusa caminhos fora da pasta de takes e das pastas de fontes nos endpoints novos.

## Segunda rodada (mesma versão): itens que estavam parciais

- **Editor de vídeo:** tira de miniaturas ao longo de cada clipe, forma da onda do áudio, apoio arrastável na faixa (instante e duração) e sobre o vídeo (posição).
- **Editor de capa:** alça de rotação, recorte de imagem (zoom e deslocamento, sem distorcer), formas triângulo, estrela e linha.
- **Revisão técnica:** apara sozinha tela preta ou silêncio no fim (até 3 s). Detecta vídeo final ainda em HDR (bloqueio) e imagem muito escura ou clara (aviso). O começo só é aparado se quem chamar pedir, porque isso desalinharia o .srt e o pacote de edição.
- **Nota das imagens do local:** passou a considerar composição (assunto concentrado, no centro ou nos terços, e não colado na borda) e horizonte torto, além de nitidez, exposição e estabilidade. Bônus de rosto só quando o OpenCV da instalação traz o arquivo Haar (não pôde ser validado neste ambiente).
- **Perfis de produção:** dois novos, "Evento (ritmo rápido)" e "Institucional (calmo)", que mudam duração das imagens, ritmo dos cortes, volume da música e transição. Somam-se a Padrão, Bastidores, Entrevista e Depoimento.

## Terceira rodada (mesma versão)

- **Aprendizado por clipe:** quando você aplica a timeline, as cenas do local que apagou ou trocou (mais de 60% do bloco) viram assinaturas de cor guardadas em `aprendizado.json`. Nas próximas edições, imagens parecidas perdem nota na escolha. Aparece no histórico do que o app aprendeu. Só aprende quando consegue ligar o trecho apagado a um bloco da edição (precisa do `audio_base.json` e do `estado.json`, que projetos novos têm).
- **Prévia completa:** botão "Ver prévia completa" no editor gera o vídeo com música, legenda e revisão técnica e toca dentro do editor, sem fechar. Como o render parte sempre da montagem original, dá para continuar editando e gerar de novo.
- **Segunda faixa de vídeo com som:** o apoio pode ser vídeo em tela cheia ou em janela, com o som dele (e volume), posição e tamanho. O botão "Para a faixa de apoio" move um clipe da faixa principal para a de cima, no mesmo instante, e deixa um espaço vazio embaixo.

## O que continua parcial ou fora

- Editor de vídeo: uma faixa principal e uma de apoio (que aceita vários apoios sobrepostos). Não há terceira faixa nem mover de volta da faixa de apoio para a principal.
- Sincronia fina dos cortes com a batida: continua como o `ritmo.py` já fazia.
- Cor e áudio: a cadeia existente foi auditada e mantida. Não há ajuste novo de grade de cor nem de mix. HDR continua tratado pelo tonemap existente e agora conferido no final.
- Detecção de rosto sem o arquivo Haar do OpenCV: não ativa. Não há modelo semântico próprio (ambiente, tipo de plano).
- Não validado aqui: instaladores Mac e Windows, takes reais de iPhone.
