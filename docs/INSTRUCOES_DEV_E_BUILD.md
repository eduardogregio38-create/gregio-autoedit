# Desenvolver e gerar os instaladores

## Rodar em desenvolvimento
1. Python 3.11+ e FFmpeg/ffprobe no PATH. `pip install -r requirements.txt`.
2. Servidor: `GREGIO_TOKEN=tok GREGIO_PORTA=47999 python app/servidor.py` e abra `http://127.0.0.1:47999/#tok`.
3. Electron: `cd electron && npm install && npm start`.
4. Só o motor, em linha de comando: `python motor/editor.py <pasta de takes> --musica musica.mp3`.

## Testes (rodam antes de cada instalador)
```
python testes/teste_filtros.py
python testes/teste_contas.py
python testes/teste_editorial.py
python testes/teste_determinismo.py
python testes/teste_qualidade.py
python testes/teste_timeline.py
python testes/teste_legenda.py
python testes/teste_cenarios.py
python testes/teste_timeline_ui.py   # precisa de Playwright com Chromium; fica fora do workflow
python testes/teste_capa_editor.py   # idem
```

## Build (quando você autorizar)
No Cloud Shell: `bash gregio/nova_versao.sh 2.7.0`. Ele sobe o código e dispara `.github/workflows/instaladores.yml`: 3 jobs (Mac Apple Silicon, Mac Intel, Windows), testes antes de gerar e publicação no fim. As credenciais do Google vêm dos Secrets do GitHub, nunca do código.
Manualmente: `python build/preparar.py` (baixa FFmpeg, modelo de voz, arnndn), PyInstaller para o motor, `electron-builder` em `electron/`.
Nada disso foi executado nesta rodada.
