# Artina Forge Bot – Epic Seven (PT-BR + EN-US)

🇧🇷 [Português](#português) · 🇺🇸 [English](#english)

Automação do minigame **"Evoluindo Artina"** / **"Artena's Idle Forge"** do Epic Seven, no cliente de PC (Steam).
Automation for Epic Seven's **Artena's Idle Forge** minigame on the PC (Steam) client.

> ⚠️ Automatizar o jogo pode ir contra os termos de uso do Epic Seven. Use por sua conta e risco.
> Automating the game may go against Epic Seven's terms of service. Use at your own risk.

---

## Português

O bot lê os textos da tela, então escolha na janela a **bandeira do idioma do seu jogo**: 🇧🇷 Português (Brasil) ou 🇺🇸 Inglês.

### O que ele faz
| | Quando | Como |
|---|---|---|
| **Fever** | barra em 100% (texto "FEVER" laranja forte e anel vermelho), Fever ainda não ativo | aperta FEVER, confere se ativou, tenta de novo uma vez |
| **Venda programada** | a cada 1 min (com 5+ itens, Fever não ativo nem cheio) | **Vender em lote**: cada item vendido enche ~3% do Fever e o que passa de 100% se perde, então vender pouco e sempre dá muito mais Fevers |
| **Vender** | armazenamento ≥ 75% (duas leituras seguidas) | caixa do armazenamento → **Vender em lote** |
| **Missão de venda** | missão atual é "Venda X Equipamento(s)" e o armazenamento já tem itens suficientes | vende na hora, sem esperar os 75% |
| **Missão** (canto superior direito) | progresso X/Y completo | clica na caixa da missão e fecha a recompensa |
| **Desafiar** | os 4 pontinhos verdes | Desafiar → botão **Desafiar** de baixo (só se não estiver cinza) → espera o desafio e fecha o resultado |
| **Pedido** | enquanto os 5 cards da Entrega Diária não tiverem o ✔ verde | clica nos cards pendentes; quando tudo estiver pronto, espera até **07:05** (horário do PC) |
| **Melhoria** | a cada 2 min | percorre a lista inteira (rolando) e compra toda melhoria com preço ≤ sua prata; pula as "Desbloqueia no Nv." |
| **Virada do dia** *(em teste)* | o jogo te joga na taverna no reset diário | fecha os avisos/recompensas de login (nunca clica em comprar/loja/invocar), abre o Evoluindo Artina pela taverna e continua; salva prints de cada passo em `logs/screens` |

- Lê a janela do jogo direto e manda os cliques direto pra ela: **seu mouse não é usado** e você pode usar o PC normalmente, até com outras janelas por cima do jogo.
- **Nunca aperta Esc nem a seta de voltar** (que saem do minigame). Fecha pop-ups com "Fechar." ou com um clique fora do painel.
- Se não conseguir voltar pra tela da forja, ele se pausa sozinho.
- Se você estiver fora do minigame, ele **não clica em nada** e só espera você abrir o Evoluindo Artina.

### Como usar (.exe)
1. Abra o Epic Seven e entre no minigame Evoluindo Artina.
2. Dê dois cliques em **ArtinaForgeBot.exe** (baixe na aba *Releases*). A janela demora uns 20–30 segundos pra abrir.
3. Escolha a bandeira do idioma do jogo e clique em **Iniciar**. **F11** pausa/continua e **F12** para, mesmo com o jogo em foco.

Na janela dá pra:
- ligar/desligar cada automação, até com o bot rodando;
- mudar a % do armazenamento pra vender, de quantos em quantos minutos fazer a venda programada e a hora do reset do Pedido;
- ver o que o bot está lendo no jogo e o registro do que ele fez (também salvo na pasta `logs`);
- trocar entre modo claro e **modo escuro**.

Dica: um atalho para `ArtinaForgeBot.exe --iniciar` abre a janela e já inicia o bot.

Cuidados:
- **Não minimize** o jogo (pode deixar atrás de outras janelas).
- Não deixe o PC hibernar/bloquear a tela enquanto roda.
- F11/F12 são atalhos globais: apertar F11 (tela cheia) no navegador também pausa o bot.
- O Windows/antivírus pode avisar sobre o .exe por ele não ser assinado. Isso é comum em programas feitos com PyInstaller.

---

## English

The bot reads the text on screen, so pick the **flag of your game's language** in the window: 🇺🇸 English or 🇧🇷 Português (Brasil).

### What it does
| | When | How |
|---|---|---|
| **Fever** | gauge at 100% (bright orange "FEVER" label and red ring), Fever not running | presses FEVER, checks it started, retries once |
| **Timed sale** | every 1 min (with 5+ items, Fever not running or full) | **Sell All**: each item sold fills ~3% of the Fever bar and anything past 100% is lost, so small frequent sales give far more Fevers |
| **Sell** | storage ≥ 75% (two readings in a row) | storage box → **Sell All** |
| **Sell mission** | current mission is "Sell X Equipment" and storage already holds enough items | sells right away, without waiting for 75% |
| **Mission** (top right) | progress X/Y complete | clicks the mission box and closes the reward |
| **Challenge** | all 4 dots green | Challenge → bottom **Challenge** button (only if not grey) → waits for the challenge and closes the result |
| **Request** | while the 5 Daily Delivery cards don't all have the green ✔ | clicks the pending cards; when all are done, waits until **07:05** (PC time, changeable) |
| **Upgrade** | every 2 min | scrolls through the whole list and buys every upgrade priced ≤ your silver; skips "Unlocks at Lv." |
| **Daily reset** *(still in testing)* | the game throws you into the tavern at the daily reset | closes login rewards/notices (never clicks buy/shop/summon), opens Artena's Idle Forge from the tavern and carries on; saves screenshots of each step in `logs/screens` |

- It reads the game window directly and sends clicks straight to it: **your mouse is not used** and you can keep using your PC, even with windows on top of the game.
- It **never presses Esc or the back arrow** (they leave the minigame). Popups are closed with "Tap to close." or a click outside the panel.
- If it can't get back to the forge screen, it pauses itself.
- Outside the minigame it **clicks nothing** and waits for you to open Artena's Idle Forge.

### How to use (.exe)
1. Open Epic Seven and enter Artena's Idle Forge.
2. Double-click **ArtinaForgeBot.exe** (download it from *Releases*). The window takes about 20–30 seconds to appear.
3. Pick your game's language flag and click **Start**. **F11** pauses/resumes and **F12** stops, even with the game in focus.

In the window you can:
- switch each automation on or off, even while the bot runs;
- change the storage % to sell at, how often the timed sale runs, and the Daily Delivery reset hour (set it to your server's reset time);
- see what the bot reads from the game and a log of what it did (also saved in the `logs` folder);
- switch between light and **dark mode**.

Tip: a shortcut to `ArtinaForgeBot.exe --start` opens the window and starts the bot right away.

Cautions:
- **Don't minimize** the game (it can stay behind other windows).
- Don't let the PC sleep or lock the screen while it runs.
- F11/F12 are global hotkeys: pressing F11 (full screen) in a browser also pauses the bot.
- Windows or your antivirus may warn about the .exe because it isn't signed. That's common for programs built with PyInstaller.

---

## Python
```
pip install -r requirements.txt
python gui.py                 # window / janela
python forge_bot.py run       # console only / só console
python forge_bot.py status    # what the bot reads / o que o bot lê
```
Settings live in `config.json` (created on first run; the window saves to it too).

## Build the .exe / Gerar o .exe
```
pip install pyinstaller
python -m PyInstaller --onefile --windowed --name ArtinaForgeBot --icon assets/icon.ico --add-data "assets/icon.ico;assets" --collect-all winsdk --hidden-import pynput.keyboard._win32 --hidden-import pynput.mouse._win32 gui.py
```

Feito por mim e pelo Claude. / Made by me and Claude.
