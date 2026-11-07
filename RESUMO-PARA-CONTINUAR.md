# Gregio AutoEdit: resumo para continuar o projeto

Use este arquivo para continuar o projeto em outra conta do Claude. Mande ele no começo da conversa e diga "continue de onde parou".

Dono: Eduardo Gregio · eduardogregio38@gmail.com · GitHub: eduardogregio38-create
Atualizado em: 5 de novembro de 2026 (tarde)

## O que é
App de computador (Mac e Windows) que edita vídeos para Reels sozinho, no próprio computador da pessoa.
Qualquer pessoa baixa, entra com a própria conta Google e usa. Nada da Faculdade UNIGUAÇU (o projeto nasceu lá como "AutoEdit AI", mas foi totalmente desvinculado).

### Telas do app
- **Mídias**: "Vídeos para editar" (nome, título da capa, estilo da música, arrastar takes) + "Andamento" com etapa real, porcentagem e tempo que falta.
- **Entrevistas** (nova, código na v2.2.0, ainda não publicada): para takes que são todos fala. A pessoa coloca os vídeos, define a ordem (número de posição, setas e ✕) e o app respeita essa ordem, sem imagens por cima, sem descartar take repetido, sem embaralhar. Só corta pausas longas (mais de 0,9 s) e "hum" soltos. Música: "Sem música" por padrão, ou um estilo. Por dentro: o app numera os arquivos (01_, 02_...) ao enviar; `projeto.modo = "entrevista"` liga `cfg["entrevista"]`, que muda `selecao.montar_roteiro` (função `montar_entrevista`), `e_fala` e `completar_duracao`. O andamento da entrevista aparece na própria aba.
- **Cortar começo e final** (v2.3.0, código pronto): em cada vídeo da lista, nas abas Mídias e Entrevistas, o botão "✂ Cortar" abre um player. A pessoa marca "Começar daqui" e "Terminar aqui" (ou digita min:seg) para tirar um erro de fala no começo ou no final do take. O original não é mexido. Por dentro: a tela manda `cortes` em `/api/concluir` (nome do arquivo no servidor -> {ini, fim}), o servidor guarda em `projeto.cortes` (`limpar_cortes`), `analise.analisar(..., cortes=)` calcula `ini_util`/`fim_util` de cada take e descarta as palavras fora dele; `selecao` e `ritmo` respeitam essa faixa (falas, janelas de imagens do local e alongamento). Sem recodificar nada. Se o player não abrir o vídeo (ex.: formato que o computador não toca), dá para digitar os tempos.
- **Vídeos prontos**: vídeo + capa, botões Aprovar / Reprovar / Excluir. Aprovados vão para o Google Drive da pessoa e para a pasta local "Vídeos prontos".
- **Ajustes**: padrão da edição com + e −, músicas (a pessoa adiciona as dela por estilo), logo da capa e tela final opcionais, pasta no Drive, versão do app / procurar atualização, histórico do que o app aprendeu.
- Faixa no topo "Versão nova disponível · Atualizar agora" (atualiza sozinho sem perder arquivos).

### O que a edição faz
Separa fala (Whisper) de imagens sem fala; corta pausas, gaguejos e repetições; abertura e fechamento pela fala; alterna montagens com música e narração por cima;
cortes no ritmo da música (detecção de batidas); transição com desfoque entre cenas, corte seco entre imagens; vertical 1080x1920 com fundo desfocado para horizontais;
correção de HDR do iPhone; voz limpa (filtro FFT, EQ, compressão), música com ducking, -14 LUFS; capa automática neutra (melhor quadro + título, logo opcional);
legenda .srt; pacote para CapCut/Premiere/DaVinci. Mínimo 30 s.

### Aprendizado
Ao reprovar, a pessoa marca motivos (música alta/baixa, não combinou, imagens rápidas/lentas, de mais/de menos, cortou fala, pausas, longo/curto, transição lenta, capa, ordem).
Cada motivo ajusta um valor do padrão; "música não combinou" põe a faixa na lista de evitar; aprovar marca a música como boa. Tudo fica em `aprendizado.json` (local) e `_gregio_aprendizado.json` na pasta do Drive (vale em outros computadores).

## 2.7.0 (preparada em 7 de novembro de 2026, NÃO publicada)
Pedido: seguir o PROMPT_MESTRE_GREGIO_AUTOEDIT_2.6.1.md, priorizando qualidade editorial. Detalhes em `docs/CHANGELOG_2.7.0.md`, `docs/AUDITORIA_TECNICA.md`, `docs/TESTES_E_RESULTADOS.md`, `docs/INSTRUCOES_DEV_E_BUILD.md`.
- Edição determinística (semente por projeto + variação), justificativa por decisão no `estado.json`, ordem das imagens com continuidade visual.
- `motor/qualidade.py`: revisão técnica e editorial do vídeo final, correção automática de volume, selo no card.
- `motor/timeline.py` + tela "Abrir no editor" (`/api/timeline`): timeline não destrutiva, desfazer, autosave, aplicar.
- Editor visual de capa em canvas (`/api/capa_editor`, `capa_arte`, `capa_modelos`).
- Falta: análise semântica de imagem, perfis de produção, novos ajustes de cor/áudio/HDR, waveform e várias faixas no editor, build dos instaladores.
- Para publicar: `bash gregio/nova_versao.sh 2.7.0` (só com autorização).

## Onde está cada coisa
| O quê | Onde |
|---|---|
| Código (privado) | github.com/eduardogregio38-create/gregio-autoedit |
| Instaladores para download (público, só os arquivos) | github.com/eduardogregio38-create/gregio-autoedit-download (Releases) |
| Site (página inicial + privacidade + arquivo de verificação do Google) | repositório eduardogregio38-create.github.io → https://eduardogregio38-create.github.io/ |
| Login do Google | Google Cloud, projeto **gregio-autoedit** (conta eduardogregio38@gmail.com). Status: **Em produção**, escopos drive.file + email + profile. |
| Chave do seletor de pastas (Picker) | mesmo projeto; fica em `app/google.json` |
| Cliente OAuth "App para computador" | mesmo projeto; fica em `app/credentials.json` |
| Verificação do site no Google | Search Console (conta pessoal), propriedade https://eduardogregio38-create.github.io/, arquivo google4993f5c09077c18d.html |
| Terminal para publicar | Cloud Shell da conta pessoal (shell.cloud.google.com?authuser=1&project=gregio-autoedit), com `gh` logado no GitHub. Cópia do repositório em ~/gregio-autoedit |

### Estrutura do código
- `motor/` edição: analise.py (Whisper, qualidade de imagem), selecao.py (roteiro), render.py (FFmpeg), ritmo.py (batidas), capa.py, exportar.py (srt, xml, pacote), editor.py (orquestra; também linha de comando `--teste PASTA`).
- `app/` servidor.py (servidor local 127.0.0.1, fila de edição, projetos, músicas, aprendizado, Drive), gdrive.py (OAuth com PKCE e API do Drive sem bibliotecas extras), index.html (tela), picker.html (seletor de pasta do Drive, abre no navegador).
- `electron/` main.js (janela, sobe o motor), preload.js, atualizador.js (atualização automática), package.json (electron-builder: dmg + zip no Mac, NSIS no Windows).
- `build/` gregio.spec (PyInstaller do motor), preparar.py (baixa FFmpeg/FFprobe, modelo Whisper base, RNNoise), ícones, instalador.iss (não usado mais).
- `.github/workflows/instaladores.yml`: em cada tag `vX.Y.Z` gera Mac Intel (macos-15-intel), Mac Apple Silicon (macos-14) e Windows, testa a edição com takes de teste (voz sintética) e publica no repositório de download.
- `config_padrao.json`: padrão da edição.

### Pastas no computador de quem usa
- `~/Gregio AutoEdit/` → Projetos, Músicas/<estilo>, Vídeos prontos
- Dados do app (login, ajustes, logo, tela final, log): Mac `~/Library/Application Support/Gregio AutoEdit`, Windows `%APPDATA%\Gregio AutoEdit`

## Segurança (decisões)
- Código fechado (repositório privado); público só o repositório de instaladores e o site.
- Escopo `drive.file`: o app só vê a pasta "Gregio AutoEdit" que ele cria (no lugar que a pessoa escolhe pelo seletor do Google) e nada do resto do Drive. Isso evitou a revisão pesada do Google.
- Login salvo só no computador da pessoa; nenhum servidor nosso.
- Motor local escuta só em 127.0.0.1 com porta aleatória e chave nova a cada abertura; recusa pedidos sem a chave, de outros sites (Origin) ou com Host diferente.
- Electron com contextIsolation, sandbox, sem nodeIntegration, permissões bloqueadas.

## Como lançar uma versão nova
1. Alterar o código e gerar um zip com a pasta do projeto.
2. No Cloud Shell: Fazer upload do zip, descompactar e copiar por cima de ~/gregio-autoedit (sem apagar a pasta .git), depois:
   `git add -A && git commit -m "vX.Y.Z" && git push && git tag vX.Y.Z && git push origin vX.Y.Z`
3. O GitHub gera os instaladores (~30–40 min) e publica no repositório de download. Os apps instalados mostram "Atualizar agora".
(O script nova_versao.sh faz isso; o Cloud Shell não tem rsync, então ele usa find + cp.)

## Situação em 5/11/2026 (manhã)
- **Versão 2.1.0 pronta e publicada.** Os 3 instaladores (Mac chip Apple, Mac Intel, Windows) passaram no GitHub, com teste de edição incluído, e a release v2.1.0 está em gregio-autoedit-download com: Gregio-AutoEdit-mac-arm64.dmg e .zip, Gregio-AutoEdit-mac-x64.dmg e .zip, Gregio-AutoEdit-Windows-Instalador.exe. Os 3 links do site (releases/latest/download/...) respondem 200.
- Correções da madrugada: incluir `requests` no pacote do motor; trocar o filtro de ruído RNNoise por FFT (gerava valor inválido no Mac com chip Apple); trocar o runner macos-13 (desativado, ficava na fila para sempre) por macos-15-intel.
- Teste real no MacBook Pro Intel do Eduardo: o app instalou, abriu e mostrou a tela de login com o logo. Ainda NÃO testado: login com o Google, escolha da pasta no Drive e edição de vídeo real (ele testa depois, e vai medir o tempo).
- Aviso do Mac ao abrir: "A Apple não pode verificar se o item está livre de malware" (app sem assinatura paga). Solução para o usuário: Ajustes do Sistema > Privacidade e Segurança > "Abrir Mesmo Assim"; se o botão não aparecer, tentar abrir o app uma vez antes, ou no Terminal: `xattr -cr /Applications/Gregio\ AutoEdit.app`. **Falta colocar esse passo no site** (seção "Primeira vez abrindo" em site/index.html, hoje só fala do botão direito > Abrir, que não funciona em macOS novos). Publicar no repositório eduardogregio38-create.github.io (o usuário roda os comandos no Cloud Shell, o classificador bloqueia publicar daqui).
- Site no ar (https://eduardogregio38-create.github.io/) e verificado no Search Console. App do Google "Em produção".
- Logo do Google (Branding): arquivo logo-gregio-120.png; o Eduardo ainda precisa escolher o arquivo e clicar em Salvar (opcional, revisão do Google leva 2 a 5 dias úteis).
- A tag v2.0.0 falhou e não foi publicada (ignorar).
- Cloud Shell: o terminal só aceita digitar pela ação de teclas (`key`), no máximo 100 teclas por chamada.

## Pendente de publicar
- Versão 2.2.0 (aba Entrevistas) já foi enviada e o GitHub estava montando os instaladores. Versão 2.3.0 (cortes de começo e final, pacote gregio-autoedit-2.3.0.zip) criada em seguida, ainda NÃO enviada; ela inclui tudo da 2.2.0. Antes: conferir se a release v2.2.0 saiu certa. Testado aqui (2.2.0 e 2.3.0): montagem com takes simulados, cortes de começo e final conferidos no vídeo final, edição completa com transcrição simulada (ordem, corte de pausa e take sem palavras conferidos no vídeo final) e a tela com servidor falso. NÃO testado: transcrição real (Whisper) e o app empacotado. Para publicar: subir o zip no Cloud Shell, `cd ~ && rm -rf gregio && unzip -oq gregio-autoedit-2.3.0.zip && bash gregio/nova_versao.sh 2.3.0` (para a 2.2.0 foi o mesmo comando com 2.2.0).
- Anotado para a revisão do código: na legenda (.srt) uma frase pode juntar as últimas palavras de um take com as primeiras do seguinte, em vez de quebrar na troca de take.
- Nome/marca: pesquisa de 5/11/2026 no INPI não achou "Gregio AutoEdit". Há "GREGIO" (classe 35, relógios, pedido em análise) e "15 Sec. Auto Editor" da LG (classe 9, em vigor). Domínio gregioautoedit.com.br livre (R$ 40/ano). Antes de vender, fazer análise com agente de propriedade industrial e registrar nas classes 9 e 42.

## Próximos passos combinados
1. O Eduardo testa editando vídeos reais (3 a 5 diferentes), anota o que não gostou (corte, música, capa, erros) e guarda os vídeos. Medir o tempo da edição (meta 5 a 7 min).
2. **Revisão completa do código** para ficar 100% funcional e com vídeos bons para postar (casos de borda: vídeo longo, arquivo estranho, internet caindo no envio, login expirado, fechar o app no meio). Fazer em conversa nova, de preferência com o Opus. Lembrar: só testes com vídeos reais garantem a qualidade.
3. (feito e no ar) Site corrigido (passo a passo do aviso do Mac, requisito macOS 11+, script publicar_site.sh apontando para eduardogregio38-create.github.io).
4. **Dropbox** como opção de login/armazenamento além do Google Drive (registrar o app em dropbox.com/developers com a conta do Eduardo; "App folder").
5. **Preparar para vender**: modelo de cobrança (licença, assinatura ou compra única), verificação de pagamento no app, termos de uso (incluir que as músicas são de responsabilidade de cada pessoa), assinatura da Apple (US$ 99/ano) e certificado do Windows para tirar os avisos.
6. Melhorar a primeira página do app (tela de login), a combinar.
7. Opcional: domínio próprio (gregioautoedit.com.br no registro.br) + Cloudflare; Microsoft Store; versão para celular (conversar antes).
8. Sistema da Faculdade UNIGUAÇU (repositório autoedit-ia, na conta da empresa): continua separado e não foi alterado. Se quiser, levar para ele as melhorias do motor novo, depois que o app novo estiver testado e com autorização de quem for responsável na empresa.

## Preferências do Eduardo
Português do Brasil natural e simples, sem travessões e sem frases feitas. Explicar passo a passo quando ele precisar fazer algo. Ele prefere que o Claude faça tudo o que puder sozinho e só peça a ele o que exige a conta dele (pagamentos, aceites de termos, publicar algo público, uploads de arquivo).

## v2.3.0 (atualizado): botão Recarregar
- Botão "Recarregar" na barra superior (app/index.html). Após login Google, o app confere /api/estado (também ao voltar o foco da janela) e dá location.reload() sozinho; a chave fica no sessionStorage "gk". Electron com backgroundThrottling:false.

## v2.3.0: tudo do checklist aprovado (14h-15h, 5/nov)
Feito (código + testes no sandbox, sem vídeo real): C1 C2 C3 C4 C6 C7 C9, A1 A2 A3, M1 M2 M3 M4 M5 M6 M7, V4 V6 V8 V9, L1 L3 L5, K1 K2 K3 K4 K5 (+ capa por take/momento ou imagem própria), E1 E3 E4 E5, T1(parcial: trocar capa/música/legenda, sem linha do tempo de cenas) T2(parcial) T3 T4 T6, R1 R2 R3 R4 R5 R6(upload já retomava; login 401 volta à tela de login) R7 R8 R9, P5, U1 U2 U3 U5 U6 U7, N2 (termos.html novo).
Não feito / depende do Eduardo: A4 e V1 (precisam de gravações reais), N1 (modelo de cobrança), N7 (Microsoft Store: conta de desenvolvedor), P4 (Dropbox/OneDrive: app key), U4 (inglês/espanhol), N6 (preços e vídeo de demonstração), U1 vídeo de exemplo, T1 linha do tempo completa, T2 mais motivos.
Pontos de atenção: fontes divertidas são baixadas no build (build/preparar.py, URLs não verificadas); AJUDA_EMAIL em app/servidor.py; testes: testes/teste_cenarios.py (CI, continue-on-error).


## v2.3.2
- Regra de recomeços (tirar_recomecos) ficou conservadora: só tira repetição clara (3 palavras, ou 2 palavras coladas com pausa). Antes apagava trechos da fala normal.
- Ducking da música: release 400 ms -> 1200 ms (música não sobe nas pausas curtas).
- Pendente: fonte 'Made Out Sender' (Eduardo vai enviar o arquivo); layout novo do app na 2.4.
- Achado: no vídeo IMG_3077 o Eduardo só cortou o começo (1,3 s) e manteve a fala contínua; app deve respeitar fala corrida.


## v2.4.0
- Capa no estilo caixa (Canva): caixa de cor lisa, etiqueta opcional com qualquer texto, título, logo da pessoa dentro da caixa. Sem nada da Faculdade UNIGUAÇU. Painel com prévia ao vivo (/api/capa_teste).
- Pendente: fonte Made Out Sender (aguardando arquivo); editor estilo CapCut (2.5); novo layout.


## v2.4.1
- Achado no relatório do Fabio Corbari: tirar_recomecos apagava 'durante o semestre,' (agora corrigido na 2.3.2).
- Whisper base errava muito (legenda com erros). Agora: modelo small embutido (build/preparar.py baixa Systran/faster-whisper-small; fallback base), beam 5, cache de transcrição separado por modelo.
- VERSAO do servidor vem do Electron (GREGIO_VERSAO). Log sem ConnectionResetError.
- Para a 2.5: legenda por frase, estilos prontos, linha do tempo (só visual), desfazer/refazer, dividir/juntar frases, salvar estilo, arrastar legenda, atalhos; capas: mais modelos, paletas do logo, subtítulo, prévia da grade; checagem automática pós-edição.

## v2.5.0
- Tela nova "Editar legenda": lista por frases (busca, clique vai ate a frase, editar, Enter divide, apagar remove), abas Frases/Estilo, estilos prontos, fonte/tamanho/cores/posicao/maiusculas, salvar meu estilo, usar nos proximos videos, linha do tempo (legenda + musica) com cabeca de reproducao.
- Servidor: /api/legenda aceita "estilo", "para_todos", "salvar_como"; estilo por video em projeto.json (legenda_estilo).
- Vocabulario padrao + correcao sem acento (Estencao -> Extensao).
- Testado: video real IMG_3077 de ponta a ponta (43,2 s, 1,4 s cortado, -13 LUFS), 6 cenarios, UI com Playwright.

## v2.5.1 (em preparo)
- Corrigir legenda: o vídeo agora é trocado só quando o novo está inteiro (arquivo temporário + os.replace), o estado "editando" é marcado já no pedido (a tela não relê o vídeo antigo) e a versão do vídeo na tela vem da hora do arquivo (sem cache velho).
- GET /api/legenda devolve valores padrão (cor do texto, tamanho, posição) em vez de vazio, para a tela mostrar o que está de fato no vídeo.
- Novo teste de ponta a ponta: testes/teste_legenda.py (servidor de verdade, troca palavra/cor/tamanho/posição e confere que o quadro mudou).
- Pendente na 2.5.1: trocar o cliente OAuth do Google (segredo ficou exposto com o repo público), tirar credentials.json/google.json do repositório, restringir a chave de API.
- Domínio gregioautoedit.com.br pago (Registro.br), DNS criado (4 A + CNAME www) apontando para GitHub Pages; falta ligar "Enforce HTTPS" quando o GitHub terminar a verificação. Repo do código voltou a ser privado em 05/11/2026 depois do build #12 (2.5.0).
- Segurança 2.5.1: credentials.json e google.json saíram do repositório (.gitignore) e o build os cria a partir dos Secrets GOOGLE_CREDENCIAIS_JSON e GOOGLE_CFG_JSON (o build falha se faltarem). O código também aceita GREGIO_GOOGLE_CREDENCIAIS / GREGIO_GOOGLE_CFG por variável de ambiente. Upload só aceita vídeo/áudio/imagem, até 40 GB. Erros 500 não mostram texto técnico. Header Referrer-Policy. Pendente: criptografar token.json (hoje texto simples na pasta do usuário), CSP, limite de taxa, trocar o cliente OAuth antigo (o segredo continua no histórico do git).

## Para a versão depois da 2.5.1 (pedido do Eduardo em 06/11)
- Animações leves só em CSS: esqueleto de carregamento nas listas, entrada suave dos cards de vídeo (.25 s), abertura dos painéis com leve zoom (.18 s), tudo respeitando prefers-reduced-motion.
- Build do instalador parar se o teste falhar (tirar continue-on-error do passo de testes) e incluir testes/teste_legenda.py.
- Criptografar token.json do Google, CSP no servidor local, limite de pedidos.
- Criar issues no GitHub com a lista do que falta.
- Itens antigos: cortar na linha do tempo, desfazer/refazer, arrastar legenda, atalhos, mais modelos de capa, paleta do logo, subtítulo, prévia da grade do Instagram.
- Jurídico (INPI, CNPJ/MEI, revisão de Termos e Privacidade): Eduardo adiou em 06/11 ('só bem mais pra frente'). Não puxar o assunto, salvo se o app passar a coletar mais dados (analytics, cobrança).
- 2.6.0: botão "Apagar meus dados" nos Ajustes (Eduardo pediu em 06/11): hoje "Sair" só apaga token.json e conta.json; projetos, vídeos prontos, músicas, relatórios e preferências continuam e reaparecem no login seguinte. O botão deve: sair do Google, apagar pastas Projetos/Vídeos prontos/Músicas/Relatórios e a pasta de dados, abrir myaccount.google.com/permissions, pedir confirmação em duas etapas e oferecer manter os vídeos prontos. A pasta do Drive não é tocada.
- 2.6.0, tela nova "Configurações" (pedido do Eduardo em 06/11): botão com engrenagem na barra superior. Aba "Ajustes" fica SÓ com ajustes do vídeo (legenda, fontes, cores, música, cortes, capa). Configurações recebe o que é do app/pessoa: nome de usuário, e-mail Google e Sair, pastas (vídeos prontos, destino no Drive), versão/atualização/tutorial/Ajuda e relatório, limpeza de arquivos de trabalho e, no fim da página, "Apagar minha conta e meus dados" (o botão "Apagar meus dados" sai dos Ajustes e vai para cá).

## v2.5.2 (virou parte da 2.6.0): dados separados por conta do Google
- Cada e-mail tem a sua área: Contas/<email> dentro de DADOS e de PASTA (projetos, vídeos prontos, músicas, aprendizado, logo, encerramento, relatórios).
- Efeitos, fontes, log e acesso ao Google ficam na base (são do aplicativo).
- Sair da conta é bloqueado enquanto há vídeo em edição; ao sair, o app vai para uma área vazia.
- Arquivos da versão antiga migram uma única vez para a primeira conta que entrar (legado_migrado.json).
- Teste: testes/teste_contas.py. Limites ainda abertos: token.json sem criptografia (2.6.0), apagar conta (2.6.0).


## v2.6.0 (inclui tudo da 2.5.2)
Feito e testado (testes/teste_contas.py, teste_legenda.py, teste_cenarios.py, mais UI com Playwright):
- Dados por conta do Google (ver 2.5.2 acima). Sair/apagar conta bloqueados enquanto há vídeo em edição.
- Tela Configurações (engrenagem): nome, conta e Sair, pastas, Drive, versão/atualização, uso, ajuda/tutorial, espaço (limpar arquivos de trabalho de vídeos aprovados) e "Apagar minha conta e meus dados" (confirmação dupla, opção de guardar os vídeos prontos em "Vídeos guardados/<email>", revoga o acesso no Google, apaga o padrão aprendido no Drive; vídeos do Drive não são tocados).
- Segurança: token.json cifrado (Fernet; chave no Keychain/DPAPI via Electron safeStorage, env GREGIO_CHAVE_LOCAL; sem Electron usa chave_local.bin 0600), CSP no servidor (menos /picker), freio contra chave errada, permissões 0600. Dependência nova: cryptography (requirements.txt e gregio.spec).
- Build para se qualquer teste falhar (contas, legenda, cenários).
- Animações leves em CSS (entrada dos cartões, zoom dos painéis, esqueleto de carregamento), desligam com prefers-reduced-motion.
- Editor de legenda: arrastar a legenda no vídeo (pos_y livre, ASS), desfazer/refazer (Ctrl+Z, Ctrl+Shift+Z), atalhos (espaço, J, L, I, O, Esc, Ctrl+Enter), corte de trecho na linha do tempo (editor.cortar_trecho; legenda, efeitos, nomes, realces e fim da música acompanham; "Voltar ao original").
- Capas: estilos contorno, destaque, tarja e minimal; subtítulo; cores do logo (capa.paleta_do_logo); prévia da grade 3:4 do Instagram.
Não feito / ideias para a 2.7 (abrir como issues quando o repo estiver privado): reordenar cenas na linha do tempo, mais motivos de reprovação, inglês/espanhol, Dropbox/OneDrive, Microsoft Store, vídeo de exemplo, subtítulo da capa já na primeira edição, teste em Mac e Windows reais (só testado no Linux).
Cuidados: nunca testado com login real de dois e-mails; a cifra do token depende do Electron safeStorage nos Macs/Windows reais.

## v2.6.1 (correção)
- Vídeos do iPhone com imagens de apoio falhavam no Mac: o FFmpeg de lá recusa deshake com rx=24 ("rx must be a multiple of 16"). Agora usa rx=32:ry=32 e, se o filtro ainda falhar, refaz o bloco sem estabilização em vez de derrubar a edição. Teste: testes/teste_filtros.py (também no build).
