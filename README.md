# Artina Forge Bot – Epic Seven (versão PT-BR)

Automação do minigame **"Evoluindo Artina"** (forja da Artina) do Epic Seven, no cliente de PC (Steam).

> ⚠️ **Esta é a versão PT-BR.** O bot lê os textos da tela ("Fechar", "Vender em lote", "Melhoria", "Venda…", "Desbloqueia no Nv."),
> então só funciona com o jogo em **português do Brasil**. Uma versão EN-US vai ser feita separadamente.

> ⚠️ Automatizar o jogo pode ir contra os termos de uso do Epic Seven. Use por sua conta e risco.

## O que ele faz
| | Quando | Como |
|---|---|---|
| **Fever** | barra em 100% (texto "FEVER" laranja forte e anel vermelho embaixo à direita), Fever ainda não ativo | aperta FEVER, confere se ativou, tenta de novo uma vez |
| **Vender** | armazenamento ≥ 75% (duas leituras seguidas) | caixa do armazenamento → **Vender em lote** |
| **Missão de venda** | missão atual é "Venda X Equipamento(s)" e o armazenamento já tem itens suficientes | vende na hora, sem esperar os 75% |
| **Missão** (canto superior direito) | progresso X/Y completo | clica na caixa da missão e fecha a recompensa |
| **Desafiar** | os 4 pontinhos verdes | Desafiar → botão **Desafiar** de baixo (só se não estiver cinza) → espera o desafio e fecha o resultado |
| **Pedido** | enquanto os 5 cards da Entrega Diária não tiverem o ✔ verde | clica nos cards pendentes; quando tudo estiver pronto, espera até **07:00** (horário do PC) |
| **Melhoria** | a cada 2 min | compra toda melhoria com preço visível e ≤ sua prata; pula as "Desbloqueia no Nv." |

- Lê a janela do jogo direto e manda os cliques direto pra ela: **seu mouse não é usado** e você pode usar o PC normalmente, até com outras janelas por cima do jogo.
- **Nunca aperta Esc nem a seta de voltar** (que saem do minigame). Fecha pop-ups com "Fechar." ou com um clique fora do painel.
- Se não conseguir voltar pra tela da forja, ele se pausa sozinho.
- Se você estiver fora do minigame, ele **não clica em nada** e só espera você abrir o Evoluindo Artina.

## Como usar (.exe)
1. Abra o Epic Seven e entre no minigame Evoluindo Artina.
2. Dê dois cliques em **ArtinaForgeBot.exe** (baixe na aba *Releases*). A janela demora uns 20–30 segundos pra abrir na primeira vez.
3. Clique em **Iniciar**. **F11** pausa/continua e **F12** para, mesmo com o jogo em foco.

Na janela dá pra:
- ligar/desligar cada automação (Fever, Vender, Missões, Desafiar, Pedido, Melhoria), até com o bot rodando;
- mudar a % do armazenamento pra vender e a hora do reset do Pedido;
- ver o que o bot está lendo no jogo (armazenamento, Fever, missão, requisitos do Desafiar, prata, Pedido);
- acompanhar o registro do que ele fez e o resumo do dia. O registro também fica salvo na pasta `logs`.

Dica: um atalho para `ArtinaForgeBot.exe --iniciar` abre a janela e já inicia o bot.

Cuidados:
- **Não minimize** o jogo (pode deixar atrás de outras janelas).
- Não deixe o PC hibernar/bloquear a tela enquanto roda.
- F11/F12 são atalhos globais: apertar F11 (tela cheia) no navegador também pausa o bot.
- O Windows/antivírus pode avisar sobre o .exe por ele não ser assinado. Isso é comum em programas feitos com PyInstaller.

## Como usar (Python)
```
pip install -r requirements.txt
python gui.py                 # abre a janela
python forge_bot.py run       # inicia o bot sem janela (só console)
python forge_bot.py status    # mostra o que o bot está lendo na tela
```

Configurações em `config.json` (criado na primeira execução, a janela também salva nele): automações ligadas, % para vender, hora do reset do Pedido, intervalos.

## Gerar o .exe
```
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name ArtinaForgeBot --collect-all winsdk --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 gui.py
```

Feito por mim e pelo Claude.
