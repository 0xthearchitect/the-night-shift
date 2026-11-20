# The Night Shift — Game Design Document (GitHub Game Off 2026)

Versão 1.1 · Conceito e mecânicas definidos · Nome: *The Night Shift*

Projeto

Jogo 2D de furtividade e estratégia

Game jam

GitHub Game Off 2026

Tema

SHIFT

Engine

Godot 4 + GDScript

Prazo

\~1 mês

## 1. Conceito

Dois ladrões planeiam assaltar um museu durante a noite. Um deles infiltra-se na sala de segurança, neutraliza o vigilante responsável pelas câmaras e assume a sua identidade. O outro entra no museu para roubar as peças.

O jogador assume o papel do ladrão infiltrado na sala de segurança, controlando remotamente o seu cúmplice através das câmaras CCTV.

O problema? Os restantes seguranças continuam a fazer rondas e podem aparecer na sala de vigilância para fazer perguntas.

O jogador tem de alternar entre guiar o cúmplice pelo museu e fingir ser um segurança legítimo, evitando que qualquer um dos dois seja descoberto.

A premissa central é simples:

Consegues coordenar um assalto enquanto finges que és a pessoa responsável por o impedir?

## 2. Integração do tema SHIFT

O tema manifesta-se diretamente nas principais mecânicas:

- Camera Shift: alternar livremente entre as câmaras CCTV para explorar e vigiar diferentes salas.
- Perspective Shift: alternar a atenção entre controlar o cúmplice e responder aos seguranças na sala de vigilância.
- Identity Shift: o protagonista assume a identidade do segurança que neutralizou.
- Risk Shift: cada roubo altera o estado de alerta do museu e aumenta a pressão sobre o jogador.

Não é apenas um tema visual: a alternância de atenção é o centro da experiência.

## 3. Estrutura do museu

O museu é um único mapa 2D contínuo, construído manualmente, com arquitetura fixa.

O espaço é dividido visualmente em blocos retangulares CCTV, semelhantes à organização das salas de The Binding of Isaac.

Cada bloco pode ter uma a quatro ligações, nas direções cima, baixo, esquerda e direita.

Cada bloco corresponde à imagem de uma câmara de vigilância.

Regras fundamentais:

- O jogador pode selecionar qualquer câmara, mesmo que não seja adjacente à atual.
- Os guardas continuam a mover-se em todo o museu, independentemente da câmara selecionada.
- O cúmplice só se movimenta quando está na câmara ativa e o jogador o controla.
- Quando o cúmplice atravessa para outro bloco, a câmara acompanha-o automaticamente.
- Se o jogador mudar para uma câmara distante, o cúmplice permanece parado onde está.

Esta última regra cria uma escolha importante: observar outra zona significa deixar o cúmplice temporariamente vulnerável.

### Mapas

- **`levels/museum.tscn`: mapa principal.** É o esboço `mapa.png`: 14 salas numa grelha de 6×5 blocos (os blocos sem sala ficam vazios), com 7 guardas, 2 reforços e 19 peças. *(primeira versão, para afinar a jogar)*

  ```
             [Jewel Vault]
  [Storage]-[Egypt]-[Great Gallery]-[Sculpture]-[Armory]
               |                        |
       [Natural History]-[Rotunda]-[Grand Hall]-[Modern Art]-[Loading Dock]
                            |           |
                       [Asian Art]---[Greek]
                                        |
                                     [Lobby]  <- entrada
  ```
  O cúmplice começa no Storage (ponta esquerda) e a saída fica na Loading Dock (ponta direita). A entrada e a sala de segurança ficam no Lobby. Há quatro becos sem saída: Jewel Vault, Storage, Armory e Loading Dock.
- **Blocos vazios:** um bloco sem nada pintado não é sala. As câmaras são numeradas só pelas salas que existem, por ordem de leitura (CAM 01–14), e o mapa CCTV desenha só essas.
- **`levels/dev.tscn`: mapa de testes e futuro tutorial.** É o protótipo original de 3×2 blocos. Aqui cada guarda tem a sua zona, por isso quando um vai à sala a zona dele fica vazia, o que serve para ensinar.
- Os dois mapas herdam `main.tscn`, que tem as regras e o HUD. Um mapa novo é só uma cena nova em `levels/`.
- **Pintar um mapa:**
  - No editor, abre a cena do nível, seleciona o nó **Walls** (TileMapLayer) e pinta no painel TileMap, em baixo. Basta marcar o que é parede e o que é chão, com qualquer tile (os do atlas provisório servem).
  - Depois corre `python3 tools/tiles.py paint levels/<mapa>.tscn` com a cena fechada no editor: escolhe a face, o topo, os cantos, o tapete, as sombras e os quadros, sem mudar o que é parede ou chão.
  - Cada bloco tem 30×17 tiles de 16 px, e a grelha de blocos é a propriedade `grid` da cena.
  - Um tile com polígono de colisão (camada de física 0) é parede: bloqueia o movimento e a lanterna, e os guardas contornam-no. Um tile sem colisão é chão.
  - As **portas deduzem-se sozinhas**: uma abertura pintada na parede dupla entre dois blocos liga-os no mapa CCTV e no aviso de guarda perto.
  - Peças, guardas, entrada, saída e sala de segurança continuam a ser nós e propriedades da cena.
- **Arte:** o estilo de referência é `art/museum_room.pxo`. O tileset é o `art/tiles.tres`, com o atlas `art/tiles_museum.png` (fonte editável: `art/tiles_museum.pxo`) e o provisório `art/placeholder_tiles.png`. As sombras, os quadros e a rosácea ficam na camada **Decor**, sem colisão. Se retocares o atlas no Pixelorama, exporta por cima do PNG e não corras `tools/tiles.py art`, que o gera de novo e apaga os retoques. Qualquer tile a que dês colisão passa a contar como parede.
- **Teste da Great Gallery:** `levels/museum_gallery_test.tscn` é uma cópia do museu com a sala (2,1) refeita, noite média e lanterna suave; o código e a arte dela estão em `art/gallery_test/`, e o gerador em `art/concepts/src/gallery.py`. Abre-se com `godot --path . levels/museum_gallery_test.tscn`. É onde se experimenta: cada sala tem a maqueta em `art/concepts/src/<sala>.py` e entra no teste com `room_into_test.py`.
- **Desde 2026-11-11 o mapa do jogo é o teste aprovado:** `levels/museum.tscn` é uma cópia do `museum_gallery_test.tscn` com as 14 salas novas, mais a IA dos guardas (`smart_guards`), os papéis deles e o ponto de partida do ladrão na Storage. O mapa antigo ficou em `levels/museum_classic.tscn`. Para passar mudanças do teste para o jogo: `python3 art/concepts/src/promote_test.py` (copia e repõe essas três coisas).
- **Validações dos tiles (testes):**
  - não há tiles por pintar dentro do museu;
  - não há nada pintado fora da grelha;
  - o contorno exterior está fechado;
  - mais as regras de desenho abaixo (alcançável, patrulhas, cobertura, peças vistas).
- Cada sala pode ter um nome (`room_names`). O nome aparece no mapa ("07 Greek"), no HUD ("CAM 07 · Greek"), no aviso de guarda perto e nas respostas do "Have you seen X?". Os testes verificam que o nome cabe na célula do mapa e que o texto do HUD não pisa a barra de suspeita.
- Regras de desenho, verificadas pelos testes:
  - tudo é alcançável;
  - as patrulhas nunca atravessam paredes nem expositores;
  - com a IA ligada, as vigias veem todos os tiles, e a memória dos guardas bate certo com o que a lanterna vê;
  - todas as peças são vistas por alguma patrulha, senão roubá-las nunca seria descoberto (no museu, a IA tem de encontrar uma peça roubada);
  - o cúmplice parado no início está seguro (no museu, durante os primeiros 90 s).
- Nos blocos do museu, a linha e a coluna do meio (as que ligam as portas) ficam livres: são os corredores das patrulhas. Os cantos ficam para as paredes interiores, as peças e os esconderijos.

## 4. Exploração e interface

### Mapa CCTV

O jogador pode abrir um mapa com a disposição dos blocos do museu.

O mapa apresenta as ligações entre salas, a localização do cúmplice e a saída de serviço.

Não revela onde estão as peças a roubar.

Ao clicar num bloco, o jogador muda imediatamente para a respetiva câmara e o mapa fecha.

Enquanto o mapa está aberto, o cúmplice não se move, mas os guardas continuam as suas patrulhas.

Tecla provisória: `Tab`.

### Lista de objetivos

No início de cada partida, o jogo seleciona aleatoriamente um conjunto de peças entre os objetos disponíveis no museu.

A lista mostra os nomes das peças a roubar, mas não as suas localizações.

Nas câmaras, cada peça selecionada tem um marcador com o respetivo nome por cima.

Quando uma peça é roubada, o objetivo é marcado como concluído e o marcador desaparece.

Só as peças da lista podem ser roubadas. *(decisão provisória)*

A lista é um painel no canto, começa fechada e não congela o cúmplice (ao contrário do mapa). *(decisão provisória)*

Tecla provisória: `L`.

## 5. Roubo das peças

O cúmplice aproxima-se de uma peça e utiliza uma tecla de interação para a roubar.

Tecla provisória: `E`.

O roubo demora aproximadamente 1,5 a 2 segundos, durante os quais o cúmplice fica imóvel numa animação que não pode ser cancelada.

Os guardas continuam a mover-se normalmente durante esse período.

Se o jogador mudar de câmara a meio, o roubo continua: o cúmplice já está a fazê-lo e só precisa de ajuda para se mover. *(decisão provisória)*

Isto transforma cada roubo numa decisão de risco: não basta chegar à peça; é necessário escolher o momento certo para a retirar.

Roubar uma peça não desencadeia automaticamente um alarme.

O perigo começa quando alguém repara que a peça desapareceu.

## 6. Guardas e deteção

Os guardas patrulham o museu autonomamente.

**IA das rondas (`guard_brain.gd`, ligada no museu com `smart_guards`).** Os guardas partilham uma memória de quando cada tile foi iluminado. Nunca sabem onde está o cúmplice: só sabem o que as lanternas já viram.

- **Vigias:** ao carregar o nível, calcula-se um conjunto pequeno de sítios de onde se vê todo o chão, as portas e as peças. É por isto que ninguém entra num canto que já se vê da porta. Tudo é deduzido dos tiles, por isso acompanha as alterações ao mapa.
- **Próxima vigia:** cada guarda escolhe a que tem mais para ver por segundo gasto a lá chegar. O que outro guarda já vai ver não conta.
- **Cantos atrasados:** o valor de um tile cresce muito depressa com o tempo sem ser visto, por isso um canto esquecido acaba por ganhar a uma sala meio vista.
- **Na vigia:** o guarda só varre com a lanterna o que ainda precisa de ser visto.
- **A caminho:** se outro guarda já viu tudo o que ia ver, muda de destino.
- **Uma sala, um guarda de revista:** quando um guarda vai revistar uma sala, os outros procuram noutro sítio, e quem já ia a caminho muda de destino. Só o porteiro entra na mesma, porque é lá o posto dele.
- **Territórios:** cada guarda só escolhe salas de que nenhum outro esteja mais perto (conta-se em portas, a partir do destino do outro). Uma sala atrasada chama o guarda mais próximo, não todos, e assim o museu nunca fica com um canto cheio de guardas e o resto vazio. Quem não tem trabalho no seu lado vai ajudar onde houver. O detalhista segue as peças-alvo onde quer que estejam, por isso não fica preso a um território, e o porteiro vai sempre para o posto dele.

**Funções dos guardas** (`role` em cada guarda; valores afináveis no laboratório):

| Função | No museu | Como se comporta |
|---|---|---|
| **Equilibrado** (`balanced`) | Frank, Marge, Walt, Pearl | Faz a ronda normal e cobre os cantos que os outros deixam. |
| **Corredor** (`runner`) | Gus, Rookie | Vai de sala em sala em linha reta, pelo centro de cada uma. É mais rápido, tem a lanterna mais estreita e não para a varrer. |
| **Detalhista** (`inspector`) | Dolores, Night Owl | É lento e minucioso, e volta sempre às peças que o jogador quer roubar. Tem a lanterna mais aberta. |
| **Porteiro** (`doorman`) | Big Tony | Alterna entre a entrada e a porta da sala de segurança (Lobby) e a saída (Loading Dock). É ele quem faz a maioria das visitas à sala de segurança. |

Os guardas com função têm também falas próprias em `dialogue.json` (campo `role`). Os reforços trazem mais especialistas. O aspeto de cada função ainda é só um esboço: `art/concepts/guardas_funcoes.png`. Até ser aprovado, no jogo muda apenas a cor do marcador provisório.

O `levels/dev.tscn` continua com patrulhas fixas, porque são mais fáceis de ler num tutorial.

**Laboratório (`dev/guard_lab.tscn`, fora da build web).** Corre o jogo a sério com o museu inteiro à vista: calor de cada tile, vigias, rotas e medidas ao vivo. Abre com F6 no editor, ou com `godot --path . res://dev/guard_lab.tscn`. Os valores afinam-se nos sliders e o botão Guardar escreve `guard_tuning.json`, que o jogo lê. Sem janela: `godot --headless -s tests/guard_sim.gd -- [--fixed] [--min=20] [--guards=7] [chave=valor]`.

**Alarme.** Quando um guarda dá pela falta de uma peça, as outras peças valiosas e os caminhos entre a entrada, as peças e a saída passam a ser o mais urgente, e o porteiro vai para a saída. Valor em `alarm`; 0 desliga.

**Ladrões automáticos (`dev/thief_bot.gd`, fora da build web).** Seis níveis jogam o jogo com as regras do jogador: só veem a câmara ativa, e o cúmplice para enquanto olham para outra sala. A exceção é o `oraculo`, que vê todos os guardas e o caminho deles, para medir o limite do que os guardas deixam passar. No laboratório, o menu "Ladrão automático" põe um a jogar noite após noite e conta as vitórias. Sem janela: `python3 dev/tournament.py [--games=40] [--bots=mestre,oraculo] [--fixed] [--role=Nome:funcao] [chave=valor]`.

| Ladrão | Vitórias com a equipa atual |
|---|---|
| `burro`, `novato`, `cauteloso` | 0 a 1% |
| `profissional` | cerca de 8% |
| `mestre` | cerca de 12% |
| `oraculo` | cerca de 41% |

*(medido em 2026-11-05 com 240 a 400 jogos por ladrão, exceto os três primeiros, com 80. Os bots não aprendem o ritmo dos guardas nem substituem o teste com pessoas.)*

A deteção depende da direção para onde estão virados, da linha de visão e dos obstáculos existentes.

Os guardas andam de lanterna. O feixe de luz **é** o campo de visão: é cortado pelas paredes e obstáculos exatamente como a deteção. Não há cones artificiais desenhados no chão; o que se vê iluminado é o que o guarda vê.

Não há cantos seguros para sempre: um canto só é seguro até chegar a sua vez de ser revisto. Com 7 guardas, o cúmplice parado num tile ao calhas dura menos de 1 minuto (mediana, a meio do turno). *(a afinar a jogar: `revisit_floor` e o número de guardas)*

Quando um guarda se aproxima do cúmplice numa câmara que não está a ser vista, o jogador recebe um aviso (o bloco pisca no mapa / ícone no canto / som). Só conta se o guarda estiver no mesmo bloco ou num bloco ligado por porta.

Os guardas nunca atravessam paredes nem expositores (há um teste que verifica todas as rotas de patrulha).

Os expositores são sólidos para o cúmplice e para os guardas, mas não bloqueiam a visão. *(decisão provisória: se quisermos usá-los como esconderijo, basta pô-los a bloquear a lanterna)*

Se um guarda avistar o cúmplice, a captura é imediata. Não existe uma fase de perseguição.

### Descoberta de peças desaparecidas

Quando um guarda encontra um expositor vazio:

1. A suspeita sobre o protagonista aumenta ligeiramente.
2. Um segurança dirige-se à sala de vigilância para pedir explicações.
3. Podem chegar guardas adicionais ao museu.
4. As patrulhas tornam-se progressivamente mais atentas e móveis.

O alerta aumenta à medida que novas peças desaparecidas são descobertas.

Se passar algum tempo sem incidentes, os guardas podem ficar ligeiramente menos atentos. No entanto, os reforços que chegaram permanecem no museu.

O estado de alerta nunca regressa completamente ao inicial.

## 7. A sala de segurança

O protagonista está sentado na sala de vigilância, disfarçado de segurança.

Periodicamente, os seguranças podem aparecer para fazer perguntas, sobretudo quando algo suspeito acontece.

O jogador escolhe respostas em diálogos para manter o disfarce.

### Duas perspetivas (ver `conceito_prespetivas.png`)

- **Câmaras:** o protagonista olha para os monitores. É aqui que se guia o cúmplice.
- **Sala:** vista lateral 2D da sala de segurança. O protagonista vira-se na cadeira para falar com o guarda; os monitores ficam atrás dele.

### Sequência de uma abordagem

1. O guarda entra na sala → aviso (porta / passos).
2. O jogador continua nas câmaras e escolhe quando se vira. Enquanto continuar a guiar o cúmplice, está a "falar sozinho" e a ignorar o guarda → a suspeita sobe.
3. O jogador vira-se → passa para a vista da sala. **Deixa de ver as câmaras.**
4. O museu continua a correr em segundo plano: os guardas patrulham, o cúmplice fica parado onde ficou. O jogador não vê nada disto.
5. Fim da conversa → volta às câmaras, na câmara do cúmplice, e descobre o que aconteceu entretanto.

A mudança de perspetiva é decidida pelo jogador: arrumar o cúmplice num sítio seguro custa suspeita; virar-se logo deixa-o exposto.

As conversas são curtas (2–3 trocas), porque o jogador está cego enquanto fala.

Ideia opcional (depois do protótipo): os monitores ao fundo da vista da sala mostram em miniatura a câmara do cúmplice — vê-se de canto do olho, mas não se pode agir.

### Sistema de suspeita

Existe uma única barra global de suspeita, partilhada por todos os seguranças.

A suspeita aumenta quando:

- O jogador ignora um segurança que espera na sala.
- O protagonista "fala sozinho": continua a guiar o cúmplice (pelo rádio) com um guarda presente na sala.
- O jogador escolhe respostas pouco convincentes.
- Um guarda descobre uma peça desaparecida.

Respostas convincentes podem reduzir ligeiramente a suspeita.

Quando a barra atinge 100%, os dois ladrões são descobertos.

Não existem temporizadores para escolher respostas. A pressão vem do facto de o museu continuar em funcionamento enquanto o jogador está ocupado a conversar.

## 8. Chamar guardas pelo rádio

O jogador pode selecionar um guarda visível numa câmara CCTV e utilizar a opção «Chamar pelo rádio».

O guarda interrompe a sua atividade e dirige-se à sala de vigilância.

Isto permite, por exemplo, afastar um segurança de uma sala antes que descubra um expositor vazio.

Contudo, quando o guarda chega, espera uma justificação para ter sido chamado.

O jogador terá de responder através de diálogo, arriscando aumentar a suspeita.

Só é possível chamar um guarda de cada vez.

Esta mecânica permite manipular as patrulhas, mas transfere parte do risco do museu para a sala de segurança.

## 9. Condições de vitória e derrota

### Vitória

O jogador tem de:

1. Encontrar e roubar todas as peças da lista.
2. Guiar o cúmplice até à saída de serviço.
3. Sair sem que o cúmplice seja capturado nem o disfarce do protagonista descoberto.

A saída de serviço está assinalada no mapa desde o início, mas só permite concluir o assalto depois de todas as peças terem sido roubadas.

### Derrota

Busted!

Os dois ladrões são capturados. Acontece quando a suspeita chega a 100% ou quando o cúmplice é apanhado enquanto está um guarda na sala de vigilância (o guarda ouve o alerta pelo rádio e percebe tudo).

Empty Pockets

O cúmplice é capturado quando não há nenhuma conversa em curso na sala de vigilância. O protagonista consegue escapar, mas sem o saque.

## 10. Dificuldades

| Dificuldade                   | Objetivos      | Guardas                                   |
| ----------------------------- | -------------- | ----------------------------------------- |
| Like Taking Candy from a Baby | 1 peça         | Poucos, lentos, rotas previsíveis         |
| Just Another Tuesday          | 2–3 peças      | Patrulhas com pequenas variações e pausas |
| High Risk, High Reward        | Mais peças     | Mais rápidos, atentos e móveis            |
| You're Gonna Need a Lawyer    | Desafio máximo | Patrulhas e pressão mais exigentes        |

A última dificuldade é opcional, dependendo do tempo disponível.

A intenção é utilizar um único sistema de IA com parâmetros diferentes, em vez de programar quatro sistemas independentes.

**No jogo (`DIFFICULTIES` em `main.gd`).** O jogo abre no ecrã de título (só o monitor, em standby); START mostra a secretária e a escolha da noite. [R] recomeça no mesmo nível, [D] no fim da noite volta à escolha e [Esc] ao título. As peças-alvo sorteiam-se espalhadas (`apart`: portas mínimas entre as salas de duas peças). Com menos guardas, ficam em casa primeiro Pearl, Walt, Marge e Gus, para não faltar nenhuma função.

| Nível | Peças | Distância entre peças | Guardas | Reforços | Velocidade / lanterna | Margem | Mestre ganha | Profissional | Cauteloso |
|---|---|---|---|---|---|---|---|---|---|
| Like Taking Candy from a Baby | 1 | – | 4 | 0 | 80% / 85% | 0,3 s | 89% | 81% | 26% |
| Just Another Tuesday | 2 | salas diferentes | 5 | 1 | 90% / 90% | 0,2 s | 54% | 48% | 9% |
| High Risk, High Reward | 3 | uma sala pelo meio | 5 | 1 | 90% / 90% | 0,1 s | 39% | 21% | 3% |
| You're Gonna Need a Lawyer | 3 | uma sala pelo meio | 6 | 2 | 100% / 100% | 0 | 5% | 2% | 1% |

**Sala de segurança.** Quando o guarda entra, há 2 s de tolerância antes de a suspeita subir (`DOOR_GRACE`); depois sobe 3/s a ignorá-lo e mais 7/s a guiar o cúmplice.

**Margem antes da captura (`notice`).** O guarda que apanha o cúmplice no feixe ainda não o apanhou: para, mostra um "?" e vira a lanterna para onde o viu. Só é captura se o cúmplice continuar no feixe durante a margem. Sem o guarda parar, até 0,25 s fazia o mestre ganhar quase 80% em Tuesday.

O que mais pesa é o número de peças: com 4 peças e 7 guardas, nem o mestre passava dos 2%.

*(2026-11-16, com a lanterna a rodar com inércia em vez de saltar nas esquinas. A 2026-11-13 eram 88/82/37, 60/47/12, 41/29/2 e 11/4/0: a luz suave cobre mais chão ao virar, e o Lawyer voltou a ficar perto dos 4% de antes dos obstáculos.)*

*(160 jogos por ladrão, 2026-11-13, com as paletes e a gaiola na doca e o biombo na sala asiática. Antes destes obstáculos, a 2026-11-12, o mestre ganhava 83%, 55%, 37% e 4%: com 160 jogos a diferença está dentro do acaso, exceto no último nível, que ficou um pouco mais fácil. Falta jogar com pessoas.)*

## 11. Direção artística

[museum stardew valley | Stardew valley, Stardew valley tips, Stardew valley layout](https://images.openai.com/static-rsc-4/VImvqrgTy9nvKHWlo2Dr6oAYrI6SL2ctVlMSn8m6UwFIteZ0nT0gZEiebfM3an3IWDNSTrrKp2KLAIGHfsxynLdq_9sJBURtFyeW6tAK4eAcfhma6Q9QpFrbl6CeIp2XRYy79px_BRJ3Q79cG6gkfKqr6AtzDv8Hg4m8ZIz0eOg?purpose=inline)

Jogabilidade

Pixel art detalhada mas acessível, com Stardew Valley como referência de escala e legibilidade.

[RPG Maker MZ - KR Art and History Museum Tileset on Steam](https://images.openai.com/static-rsc-4/twuWzQ0v-VEssalg_B0FU5cBmWX0EmXqwmFciNEUH_oOYtiAh1otiEtd8jyohxN5gohA7eQ6VeUgFsHiK-dT0ATrQjBRR98oRySrCUXaHzqPbMQujwfE2n5RyLQjXtuN4hVbyT9-uBj4sZpaas7v-ik_K9EIWrI_eF7OpjNmlbc?purpose=inline)

Ambiente

Museu clássico, com grandes quadros, esculturas, molduras douradas, mármore, madeira escura e iluminação noturna.

[ShelfLife: Art School Detective game revenue and stats on Steam – Steam Marketing Tool](https://images.openai.com/static-rsc-4/ZAXTV-1uMD3_GQpiKq5imYOIlNpcLTDKvdKIwx4C-iXaq8xBO-SeT4AuVX0Fb55Ekd1r_dNIbPTDju2aU4zneoni0GEs4BUkW7N_SDQhFFkd2rrgIjKu8VEruLb0tuQ23IkOoukWTM42qRrVHPqG7_M3eu8XjDyr4esQ1aUAb8s?purpose=inline)

Diálogos e cutscenes

Estilo cartoon 2D, com personagens mais expressivas.

Para caber no prazo: a vista da sala é **um fundo fixo** com as duas personagens e poucas poses. Intro e finais são 2–3 imagens estáticas com texto, não cutscenes animadas.

As imagens CCTV terão um filtro ligeiramente esverdeado, para reforçar a sensação de vigilância, sem comprometer a legibilidade.

A direção artística detalhada, o desenho das personagens e o aspeto final da interface ficam para a fase de produção visual.

## 12. Tecnologia e implementação

Engine: Godot 4\
Linguagem: GDScript\
Dimensão: 2D\
Mapa: construído manualmente\
Rejogabilidade: seleção aleatória de objetivos, dificuldade e comportamento das patrulhas

Uma possível divisão dos sistemas seria:

| Sistema               | Responsabilidade                  |
| --------------------- | --------------------------------- |
| Museum                | Mapa, salas e objetos             |
| CCTV Manager          | Seleção e transição entre câmaras |
| Accomplice Controller | Movimento, interação e roubo      |
| Guard AI              | Patrulhas, visão e reações        |
| Alert System          | Descobertas, reforços e escalada  |
| Security Room         | Interrogatórios e rádio           |
| Suspicion System      | Barra global de suspeita          |
| Heist Manager         | Objetivos, vitória e finais       |

Esta é uma proposta de organização, não uma arquitetura obrigatória.

### Build web (itch.io)

- **Exportar:** `godot --headless --export-release "Web" build/web/index.html` (ou Project → Export → Web). Depois faz-se zip do conteúdo de `build/web/` e envia-se para o itch.
- **Preset:** single-threaded, por isso no itch não é preciso ativar o SharedArrayBuffer. Inclui o `dialogue.json` à mão: não é um recurso do Godot e ficaria de fora da build.
- **`build/.gdignore`:** impede o Godot de importar a própria build como recursos do jogo.
- **Templates:** os web do 4.7.1 estão em `~/.local/share/godot/export_templates/4.7.1.stable/`.
- **Testado no Chromium (3 nov):**
  - sem erros na consola;
  - 60 FPS na GPU Intel Iris Xe, a jogar e com o mapa aberto;
  - ~33 FPS só em renderização por software;
  - o `.wasm` tem 39 MB (10 MB comprimido).
- **Tamanho no itch:** `scale_mode = integer`, por isso o jogo só aparece a 1×, 2×, 3×… sem esticar. No embed do itch, usar 960×544 (2× exato) e ativar o botão de ecrã inteiro.

## 13. Prioridades para um mês de desenvolvimento

Para conseguirmos terminar o jogo, eu dividiria o trabalho em quatro etapas.

SEMANA

# 01

Protótipo jogável

Museu simples, movimento do cúmplice, troca de câmaras, guardas com patrulhas e deteção.

SEMANA

# 02

Assalto completo

Peças roubáveis, lista de objetivos, mapa CCTV, saída de serviço e condições de vitória e derrota.

SEMANA

# 03

Sala de segurança

Diálogos, suspeita, chamadas pelo rádio, descoberta de roubos e escalada de alerta.

SEMANA

# 04

Arte, som e acabamento

Pixel art final, ilustrações cartoon, cutscenes, dificuldades, testes, correção de erros e exportação.

Esta divisão é uma referência inicial. O mais importante é conseguir uma partida completa, mesmo com arte provisória, antes de começar o acabamento visual.

## 14. O que ainda falta definir

Não precisamos de resolver tudo antes de começar, mas ficam algumas decisões em aberto:

**Mecânica — decidido:**

1. **Visitas à sala:** de tempos a tempos, um guarda sai da patrulha e vai verificar a sala de segurança (além das visitas por peça desaparecida e por chamada de rádio). A sala tem uma porta no mapa e o guarda caminha até lá.
2. **Chegada:** o guarda bate à porta («knock, knock»), passam ~3 s e entra. A partir daí, ignorá-lo faz subir a suspeita.
3. **Dois guardas ao mesmo tempo:** entra o primeiro a chegar; o outro vê que alguém já está a tratar do assunto e segue caminho (volta à patrulha).
4. **Sair a meio de uma conversa:** não é possível. A conversa tem de acabar.
5. **Respostas convincentes:** as perguntas referem o que se passa no museu («Viste alguém na ala leste?»). Quem esteve atento às câmaras sabe responder; quem não esteve, arrisca.
6. **Descoberta de peças roubadas:** o guarda tem de entrar na sala da peça e iluminar o expositor vazio com a lanterna.
7. **Reforços:** entram pela entrada principal, um bloco fixo do mapa.

**Produção — decidido:**

- Língua: inglês primeiro (traduções depois, se houver tempo).
- Plataforma: build web para itch.io (renderer Compatibility).
- Arte e som: feitos pelo Samu. Nas primeiras semanas o foco é o código; usam-se assets livres (ex.: Kenney, CC0) como provisórios.

**Semana 3 — decisões provisórias (a confirmar a jogar):**

- Virar para o guarda: `Space`. Durante o «knock, knock» (3 s) ainda não dá.
- Suspeita: 2 s de tolerância quando o guarda chega; depois +3/s com um guarda à espera; +7/s extra enquanto se guia o cúmplice ("falar sozinho"); +5 por peça descoberta; respostas entre −5 e +15.
- Conversa: 2 perguntas — uma do motivo (visita / rádio / descoberta) e outra «Onde está o guarda X?» (certa = câmara onde ele está agora) ou conversa de circunstância. Textos em `dialogue.json`.
- Visitas de rotina: a cada 40–70 s, se ninguém estiver na sala nem a caminho.
- Rádio: clicar num guarda visível na câmara ativa (qualquer parte do boneco) → botão «Call X on radio». Ocupado enquanto o chamado vai a caminho ou está na sala; o walkie-talkie da secretária mostra quem foi chamado e a antena pisca. A chamada conta como a visita de rotina (o relógio das visitas recomeça) e o chamado só diz uma fala. Medido com o mestre (240 noites): ganha o mesmo com e sem rádio; falta ver se uma pessoa tira mais partido dele.
- Descoberta: quem descobre vai à sala falar da peça; se já ia, o assunto passa a ser a peça. Cada descoberta traz um reforço (há 2 na reserva).
- Alerta: cada nível dá +15% velocidade, +10% alcance da lanterna e pausas mais curtas. Após 30 s sem incidentes desce 0,02/s, mas nunca abaixo de 0,5 por descoberta.
- Finais: guarda à porta ou dentro da sala quando o cúmplice é apanhado → Busted; sala vazia → Empty Pockets; suspeita a 100% → Busted.

**Ainda em aberto:**

- Aspeto definitivo das personagens e da interface.
- Quantidade e disposição das salas do museu.
- Número exato de guardas e peças por dificuldade.
- Conteúdo dos diálogos e respetivas consequências.
- Introdução e apresentação dos finais.
- Música, efeitos sonoros e pequenos detalhes de ambiente.

## 15. Ideias guardadas para dar mais identidade ao jogo

*(2026-11-12. Depois de jogar: "está fixe, mas muito simples e sempre a fazer a mesma coisa". Aprovadas em princípio; a ordem e os pormenores ficam para depois de definir outras coisas.)*

O que torna o jogo único é a vida dupla: mentir aos guardas enquanto se guia o roubo. Hoje as duas metades quase não se tocam: a conversa é um questionário que só mexe na suspeita, e o assalto é sempre procurar, andar, roubar, sair.

1. **As mentiras mudam o museu.** As respostas passam a ser ordens: «I saw a shadow near the east wing» manda mesmo o guarda à ala leste, e abre caminho ao cúmplice. Os guardas lembram-se do que lhes foi dito: se foram à ala leste e não havia nada, ou se o Frank e a Dolores ouviram histórias diferentes, a suspeita sobe a sério. Cada conversa passa a ser um dilema: mentir dá espaço agora, mas pode cobrar-se depois. Usa o que já existe (diálogo, suspeita, `guard_brain.gd`).
2. **Um imprevisto por noite.** Uma ou duas surpresas sorteadas que obrigam a mudar de plano: uma câmara avariada (sala às escuras), uma falha de luz de 20 s, um guarda novo que desconfia desde o início, o vigia verdadeiro a acordar no armário (barulhos e um prazo).
3. **Peças que se roubam de maneiras diferentes.** Vitrine com alarme que se desliga na consola da secretária (mais uma coisa para fazer ao mesmo tempo), peça pesada que abranda o cúmplice, quadro que demora a cortar da moldura.

Ordem proposta: 1, depois 2. Cada mudança medida com os ladrões automáticos para não estragar a dificuldade afinada.

*(2026-11-16, opinião do autor.)* A 3 é a favorita. A 2 sim, mas com imprevistos ligeiros, que ficam um pouco mais pesados a cada dificuldade. A 1 deve parecer natural: os guardas reagem ao que se lhes diz, sem parecer um sistema à parte.

**Mentiras da ideia 1 (2026-11-20, testadas, ainda só na cópia `levels/museum_mentiras.tscn`).** O código está em `art/gallery_test/mentiras_main.gd`.
- **Respostas que são ordens.** Algumas respostas apontam uma câmara: "Something moved on CAM 11 · Loading Dock. Take a look." A câmara é sempre a sala mais longe do cúmplice, e o guarda vai lá ao sair da sala de segurança.
- **"Have you seen X?"** O guarda vai procurar o colega à sala que se disser. Errar custa 4 de suspeita (antes eram 15), e o resto cobra-se depois.
- **Contas na visita seguinte.** Se a ordem deu em nada, sai a notícia "Frank found nothing on CAM 11". Na visita seguinte, esse guarda começa por pedir contas, e todas as respostas custam suspeita (5 a 15).
- **Contradições.** Uma segunda "sombra" noutra sala, enquanto outro guarda ainda procura a primeira, faz os guardas compararem as histórias pelo rádio: mais 10 de suspeita.

Os bots que planeiam (profissional e mestre) mentem cerca de 1 a 2 vezes por noite. Com 80 jogos por ladrão, mentir não mudou nada que se distinga do acaso. Com e sem mentiras, o mestre ganha 78/81% no Candy, 59/45% no Tuesday, 26/25% no High Risk e 1/1% no Lawyer. A escada de dificuldade fica igual: as mentiras são uma ferramenta para quem joga, não um atalho.

**Imprevistos da ideia 2 (2026-11-20, testados e aprovados, já no jogo).** Estão em `art/gallery_test/imprevistos_main.gd` e `monitor_imprevistos.gd`. A cópia `levels/museum_imprevistos.tscn` tem F1–F4 para forçar cada um.

| Peso | Imprevisto | O que muda |
|---|---|---|
| Leve | Câmara avariada | Uma sala sem peça-alvo tem a imagem aos soluços ("WEAK SIGNAL"). |
| Leve | Guarda novo | Um guarda da noite mete baixa e o Rookie, que era reforço, fica com a ronda dele. Começa-se com 15% de suspeita, e com o Rookie à porta ela sobe 1,5 vezes mais depressa. |
| Médio | Falha de luz | Entre os 45 e os 120 s, durante 20 s, todas as câmaras ficam em neve. Os guardas param, mas as lanternas continuam a ver. |
| Pesado | O vigia acorda | Entre os 60 e os 120 s há pancadas no cacifo 1, onde estão as solas dele. A partir daí há 3 minutos (LOCKER no canto do feed); se acabarem, perde-se. Se um guarda estiver na sala quando ele bate, a suspeita sobe 8. |

Por noite: Candy nenhum, Tuesday um leve, High Risk um leve e um médio, Lawyer um médio e o vigia.

Com 80 jogos por ladrão, o mestre, o profissional e o cauteloso ganham 54/36/8% no Tuesday e 30/14/1% no High Risk; sem imprevistos eram 50/38/9 e 32/21/0. No Lawyer, com 160 jogos, o mestre ganha 0% (2% sem imprevistos). Com 2 minutos no cacifo, o vigia saía em 12% das noites, muitas vezes com as três peças já roubadas, por isso o prazo passou a 3 minutos.

**Mini-jogos da ideia 3 (2026-11-16, aprovados os seis em princípio, ainda sem maquetes).**

| Nível | Mini-jogo | Peça | Quem joga |
|---|---|---|---|
| Fácil | C. Ventosa: 3 toques de E no momento certo | Vitrine | cúmplice |
| Médio | B. Carregar: anda mais devagar, pode largar e voltar | Escultura pesada | cúmplice |
| Médio | A. Cortar a tela: contornar a moldura, o corte fica guardado | Quadro | cúmplice |
| Médio | D. A troca: buscar um objeto para pôr no pedestal | Pedestal com sensor | cúmplice |
| Difícil | E. Código na consola: achar o código, fechar a consola antes de o guarda entrar | Vitrine com alarme | jogador |
| Difícil | F. Cofre: algarismos espalhados pelas câmaras, cúmplice à espera | Cofre | os dois |

*(2026-11-20.)* A escultura passou de fácil a média: nos ladrões automáticos era a que mais castigava (o cauteloso desceu de 50% para 3% de vitórias).

Regra do autor: os mini-jogos difíceis só aparecem nos níveis difíceis, e nunca nos fáceis.

| Dificuldade | Peças | Mini-jogos |
|---|---|---|
| Candy | 1 | nenhum ou um fácil |
| Tuesday | 2 | pelo menos um fácil ou médio, nunca difícil |
| High Risk | 3 | pelo menos um difícil e um fácil ou médio |
| Lawyer | 3 | só mini-jogos |

*(2026-11-20.)* Já estão no jogo: `levels/museum.tscn` tem as seis peças da cópia de teste, e `SLOTS` em `art/gallery_test/minijogos_main.gd` sorteia, para cada peça-alvo, primeiro o nível e depois a peça. No Candy sai metade das vezes a redoma e metade uma peça normal. A cópia `levels/museum_minijogos.tscn` continua com as seis de uma vez (`all_minis`). Cuidado: `art/concepts/src/promote_test.py` reescreve o `museum.tscn` a partir da Great Gallery de teste e apagaria os mini-jogos.

Com os mini-jogos, o mestre, o profissional e o cauteloso ganham 80/75/19% no Candy, 50/38/9% no Tuesday, 32/21/0% no High Risk e 6/4/0% no Lawyer (80 jogos por ladrão). Antes eram 89/81/26, 54/48/9, 39/21/3 e 5/2/1. Fica tudo um pouco mais difícil, mas dentro do acaso, e a escada entre níveis mantém-se: não foi preciso afinar nada.

Regras comuns: cada mini-jogo pode-se largar e retomar (o guarda pode bater à porta); dura 3 a 8 s; falhar faz barulho ou alerta; não se repete o mesmo mini-jogo na mesma noite; os ladrões automáticos têm de os saber jogar, para se voltar a medir a dificuldade.

## Resumo final

O jogo é um assalto furtivo em tempo real, em que o jogador coordena um cúmplice através de câmaras CCTV enquanto se faz passar pelo segurança responsável pela vigilância do museu.

O desafio não é apenas evitar os guardas: é gerir a própria atenção. Cada vez que o jogador se concentra numa parte do assalto, pode estar a deixar outra desprotegida.

A combinação entre controlo remoto, mudança de câmaras, interrogatórios, suspeita e patrulhas dinâmicas dá-nos uma identidade mecânica bastante clara.

O objetivo para a game jam deve ser uma experiência curta, completa, rejogável e bem acabada — não um museu gigantesco.

Com isto, já temos uma base suficientemente definida para começar a desenvolver o primeiro protótipo em Godot.
