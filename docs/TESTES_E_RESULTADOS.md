# Testes e resultados (2.7.0, terceira rodada, 7 de novembro de 2026, Linux, FFmpeg do ambiente)

| Teste | O que prova | Resultado | Tempo |
|---|---|---|---|
| `teste_filtros.py` | Filtro de estabilização (deshake) funciona | OK | 3 s |
| `teste_contas.py` | Isolamento por conta, token cifrado, apagar conta | OK | <1 s |
| `teste_editorial.py` | Justificativa em toda cena, descarte com vencedor, ordem com continuidade, motivos no `estado.json`, composição e horizonte medidos, penalidade de cena parecida com a apagada, perfis Evento/Institucional mudam o ritmo de verdade | 0 falhas (11 verificações) | <1 s |
| `teste_determinismo.py` | Mesmo projeto gera o mesmo roteiro; variações 1 a 5 geram roteiros diferentes | OK | 25 s |
| `teste_qualidade.py` | Vídeo bom passa; defeitos plantados são pegos (inclui HDR no final e imagem escura); correção de volume; aparar tela preta e silêncio nas pontas; checagens editoriais | 0 falhas | 60 s |
| `teste_timeline_ui.py` | Tela do editor no Chromium: tira de miniaturas, forma da onda, dividir, apagar, trocar take, Ctrl+Z, apoio arrastado na faixa e sobre o vídeo, prévia completa dentro do editor | 0 falhas | 27 s |
| `teste_timeline.py` | Inclui apoio por cima no intervalo certo, segunda faixa em tela cheia com áudio, aprendizado por clipe e 14 verificações das operações e da sessão (dividir, ripple, mover, aparar, velocidade, desfazer, autosave, arquivo estragado) e 14 pelo servidor (aplicar gera vídeo com a duração e as cores certas, legenda acompanha, troca de take, recusa de caminho fora dos takes, voltar ao original) | 0 falhas | 14 s |
| `teste_legenda.py` | Legenda, posição livre, corte de trecho, e a revisão técnica rodando depois da edição | OK | 13 s |
| `teste_capa_editor.py` | Endpoints do editor de capa e interação real no Chromium: camadas, arrastar, alça de rotação, estrela/triângulo/linha, zoom do recorte, Ctrl+Z, salvar modelo, usar como capa 1080x1920, reabrir | 0 falhas, sem erros de JavaScript | 11 s |
| `teste_cenarios.py` | Pipeline completo em 6 cenários (normal, legenda simples com gancho, entrevista, só imagens, horizontal com rotação e sem áudio, arquivo corrompido), com a revisão técnica no vídeo final de cada um | 6 cenários, 0 falhas | 295 s |

## Defeitos que os testes acharam durante o desenvolvimento
- Concat da timeline falhava quando o tamanho da montagem era diferente do formato de saída. Corrigido: todo clipe é escalado.
- Ajustes nos casos de `teste_qualidade` (clipping, volume baixo confundido com mudo).

## Limites desta validação
- Vídeos de teste são sintéticos (cor lisa, tom). Medem a mecânica, não o gosto da edição: a avaliação editorial real precisa de você assistindo takes de verdade.
- A prévia de reprodução do editor de vídeo foi exercitada no Chromium do ambiente, que pode não decodificar H.264. O que foi comprovado é a estrutura (clipes, miniaturas, operações) e o vídeo aplicado, medido por ffprobe e por cor do quadro.
- Não testado: Mac, Windows, vídeo longo de iPhone, HDR real, instaladores.
