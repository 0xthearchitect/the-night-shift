# The Night Shift — Game Design Document (GitHub Game Off 2026)

Version 1.1 · Concept and mechanics settled · Name: *The Night Shift*

Project

2D stealth and strategy game

Game jam

GitHub Game Off 2026

Theme

SHIFT

Engine

Godot 4 + GDScript

Deadline

\~1 month

## 1. Concept

Two thieves plan to rob a museum at night. One of them sneaks into the security room, takes out the watchman in charge of the cameras and takes his place. The other goes into the museum to steal the pieces.

The player is the thief in the security room, guiding their partner remotely through the CCTV cameras.

The catch? The other guards are still doing their rounds, and they can turn up at the security room to ask questions.

The player has to switch between guiding the partner through the museum and passing as a real guard, so that neither of them gets found out.

The core idea is simple:

Can you run a heist while pretending to be the person whose job is to stop it?

## 2. How the SHIFT theme fits

The theme shows up directly in the main mechanics:

- Camera Shift: switch freely between CCTV cameras to explore and watch different rooms.
- Perspective Shift: split your attention between guiding the partner and answering the guards in the security room.
- Identity Shift: the protagonist takes over the identity of the guard they knocked out.
- Risk Shift: every theft changes the museum's alert level and turns up the pressure.

It isn't just a visual theme: switching your attention is the heart of the game.

## 3. The museum

The museum is a single continuous hand-built 2D map with fixed architecture.

The space is split visually into rectangular CCTV blocks, a bit like the rooms in The Binding of Isaac.

Each block can have one to four connections: up, down, left and right.

Each block is what one security camera sees.

Ground rules:

- The player can pick any camera, even one that isn't next to the current one.
- Guards keep moving all over the museum whatever camera is on screen.
- The partner only moves when they're on the active camera and the player is steering them.
- When the partner walks into another block, the camera follows them automatically.
- If the player switches to a camera somewhere else, the partner stays put.

That last rule makes for a real choice: looking at another area means leaving the partner exposed for a while.

### Maps

- **`levels/museum.tscn`: the main map.** It follows the `mapa.png` sketch: 14 rooms on a 6×5 block grid (blocks with no room stay empty), with 7 guards, 2 reinforcements and 19 pieces. *(first version, to be tuned by playing)*

  ```
             [Jewel Vault]
  [Storage]-[Egypt]-[Great Gallery]-[Sculpture]-[Armory]
               |                        |
       [Natural History]-[Rotunda]-[Grand Hall]-[Modern Art]-[Loading Dock]
                            |           |
                       [Asian Art]---[Greek]
                                        |
                                     [Lobby]  <- entrance
  ```
  The partner starts in Storage (far left) and the exit is in the Loading Dock (far right). The entrance and the security room are in the Lobby. There are four dead ends: Jewel Vault, Storage, Armory and Loading Dock.
- **Empty blocks:** a block with nothing painted isn't a room. Cameras are numbered only by the rooms that exist, in reading order (CAM 01–14), and the CCTV map only draws those.
- **`levels/dev.tscn`: test map and future tutorial.** It's the original 3×2 block prototype. Here each guard has their own area, so when one goes to the security room their area is left empty, which is handy for teaching.
- Both maps inherit `main.tscn`, which has the rules and the HUD. A new map is just a new scene in `levels/`.
- **Painting a map:**
  - In the editor, open the level scene, select the **Walls** node (TileMapLayer) and paint in the TileMap panel at the bottom. You only need to mark what's wall and what's floor, with any tile (the placeholder atlas ones are fine).
  - Then run `python3 tools/tiles.py paint levels/<map>.tscn` with the scene closed in the editor: it picks the face, top, corners, carpet, shadows and paintings without changing what's wall or floor.
  - Each block is 30×17 tiles of 16 px, and the block grid is the scene's `grid` property.
  - A tile with a collision polygon (physics layer 0) is wall: it blocks movement and the flashlight, and guards walk around it. A tile without collision is floor.
  - **Doors work themselves out**: an opening painted in the double wall between two blocks connects them on the CCTV map and for the guard-nearby warning.
  - Pieces, guards, entrance, exit and security room are still nodes and scene properties.
- **Art:** the reference style is `art/museum_room.pxo`. The tileset is `art/tiles.tres`, with the atlas `art/tiles_museum.png` (editable source: `art/tiles_museum.pxo`) and the placeholder `art/placeholder_tiles.png`. Shadows, paintings and the rosette go on the **Decor** layer, with no collision. If you touch up the atlas in Pixelorama, export over the PNG and don't run `tools/tiles.py art`, which regenerates it and wipes your changes. Any tile you give collision to counts as wall.
- **Great Gallery test:** `levels/museum_gallery_test.tscn` is a copy of the museum with room (2,1) redone, medium night and a soft flashlight; its code and art live in `art/gallery_test/`, and the generator in `art/concepts/src/gallery.py`. Open it with `godot --path . levels/museum_gallery_test.tscn`. That's where we try things out: every room has its mock-up in `art/concepts/src/<room>.py` and goes into the test with `room_into_test.py`.
- **Since 2026-11-11 the game map is the test map:** `levels/museum.tscn` is a copy of `museum_gallery_test.tscn` with the 14 new rooms, plus the guard AI (`smart_guards`), their roles and the thief's starting point in Storage. The old map is kept in `levels/museum_classic.tscn`. To move changes from the test into the game: `python3 art/concepts/src/promote_test.py` (copies it and puts those three things back).
- **Tile checks (tests):**
  - no unpainted tiles inside the museum;
  - nothing painted outside the grid;
  - the outer wall is closed;
  - plus the layout rules below (reachable, patrols, coverage, pieces seen).
- Each room can have a name (`room_names`). The name shows on the map ("07 Greek"), in the HUD ("CAM 07 · Greek"), in the guard-nearby warning and in the "Have you seen X?" answers. The tests check that the name fits in its map cell and that the HUD text doesn't run over the suspicion bar.
- Layout rules, checked by the tests:
  - everything is reachable;
  - patrols never go through walls or display cases;
  - with the AI on, the vantage points see every tile, and the guards' memory matches what the flashlight sees;
  - every piece is seen by some patrol, otherwise stealing it would never be found out (in the museum, the AI has to find a stolen piece);
  - the partner standing still at the start is safe (in the museum, for the first 90 s).
- In the museum blocks, the middle row and column (the ones linking the doors) stay clear: they're the patrol corridors. The corners are for inner walls, pieces and hiding spots.

## 4. Exploring and the interface

### CCTV map

The player can open a map showing how the museum's blocks are laid out.

The map shows the connections between rooms, where the partner is and the service exit.

It doesn't show where the pieces to steal are.

Clicking a block switches straight to that camera and closes the map.

While the map is open the partner doesn't move, but the guards keep patrolling.

Placeholder key: `Tab`.

### Objectives list

At the start of each game, a set of pieces is picked at random from the objects in the museum.

The list shows the names of the pieces to steal, but not where they are.

On the cameras, each listed piece has a marker with its name above it.

When a piece is stolen, the objective is ticked off and the marker goes away.

Only the pieces on the list can be stolen. *(for now)*

The list is a corner panel that starts closed and doesn't freeze the partner (unlike the map). *(for now)*

Placeholder key: `L`.

## 5. Stealing the pieces

The partner walks up to a piece and presses an interact key to steal it.

Placeholder key: `E`.

The theft takes roughly 1.5 to 2 seconds, and the partner is stuck in an animation that can't be cancelled the whole time.

Guards keep moving as usual during that time.

If the player switches camera halfway, the theft carries on: the partner is already doing it and only needs help to move. *(for now)*

That turns every theft into a risky call: getting to the piece isn't enough, you have to pick the right moment to take it.

Stealing a piece doesn't set off an alarm by itself.

The trouble starts when someone notices it's gone.

## 6. Guards and detection

Guards patrol the museum on their own.

**Patrol AI (`guard_brain.gd`, on in the museum through `smart_guards`).** The guards share a memory of when each tile was last lit. They never know where the partner is, only what their flashlights have already seen.

- **Vantage points:** when the level loads, it works out a small set of spots that together see all the floor, doors and pieces. That's why nobody walks into a corner you can already see from the door. Everything comes from the tiles, so it keeps up with map changes.
- **Next vantage point:** each guard picks the one with the most to see per second spent getting there. Whatever another guard is already going to see doesn't count.
- **Overdue corners:** a tile's value grows very fast the longer it goes unseen, so a forgotten corner ends up beating a half-seen room.
- **At a vantage point:** the guard only sweeps the flashlight over what still needs looking at.
- **On the way:** if another guard has already seen everything this one was going to see, they change course.
- **One room, one guard searching:** when a guard goes to search a room, the others look elsewhere, and anyone already on the way changes course. Only the doorman goes in anyway, because their post is there.
- **Territories:** each guard only picks rooms no other guard is closer to (counted in doors, from the other guard's target). An overdue room calls the nearest guard, not all of them, so the museum never ends up with one corner packed with guards and the rest empty. Anyone with no work on their side goes to help where there is some. The inspector follows the listed pieces wherever they are, so they aren't tied to a territory, and the doorman always goes to their post.

**Guard roles** (`role` on each guard; values can be tuned in the lab):

| Role | In the museum | How they behave |
|---|---|---|
| **Balanced** (`balanced`) | Frank, Marge, Walt, Pearl | Does the normal round and covers the corners the others leave. |
| **Runner** (`runner`) | Gus, Rookie | Goes room to room in a straight line through the middle. Faster, narrower flashlight, doesn't stop to sweep. |
| **Inspector** (`inspector`) | Dolores, Night Owl | Slow and thorough, always comes back to the pieces the player wants to steal. Wider flashlight. |
| **Doorman** (`doorman`) | Big Tony | Switches between the entrance and the security room door (Lobby) and the exit (Loading Dock). Makes most of the visits to the security room. |

Guards with a role also have their own lines in `dialogue.json` (the `role` field). Reinforcements bring more specialists. The look of each role is still only a sketch: `art/concepts/guardas_funcoes.png`. Until that's settled, the game only changes the colour of the placeholder marker.

`levels/dev.tscn` keeps fixed patrols, because they're easier to read in a tutorial.

**Lab (`dev/guard_lab.tscn`, not in the web build).** Runs the real game with the whole museum in view: heat for every tile, vantage points, routes and live stats. Open it with F6 in the editor, or with `godot --path . res://dev/guard_lab.tscn`. Values are tuned with the sliders and the Save button writes `guard_tuning.json`, which the game reads. Without a window: `godot --headless -s tests/guard_sim.gd -- [--fixed] [--min=20] [--guards=7] [key=value]`.

**Alarm.** When a guard notices a piece is missing, the other valuable pieces and the paths between the entrance, the pieces and the exit become the most urgent thing, and the doorman goes to the exit. The value is `alarm`; 0 turns it off.

**Thief bots (`dev/thief_bot.gd`, not in the web build).** Six levels play the game by the player's rules: they only see the active camera, and the partner stops while they look at another room. The exception is `oraculo`, which sees every guard and their path, to measure the ceiling of what the guards let through. In the lab, the "Thief bot" menu has one play night after night and counts the wins. Without a window: `python3 dev/tournament.py [--games=40] [--bots=mestre,oraculo] [--fixed] [--role=Name:role] [key=value]`.

| Thief | Wins against the current team |
|---|---|
| `burro`, `novato`, `cauteloso` | 0 to 1% |
| `profissional` | about 8% |
| `mestre` | about 12% |
| `oraculo` | about 41% |

*(measured on 2026-11-05 with 240 to 400 games per thief, except the first three, with 80. The bots don't learn the guards' rhythm and don't replace testing with people.)*

Detection depends on which way the guards face, line of sight and obstacles.

Guards carry flashlights. The beam **is** the field of view: walls and obstacles cut it exactly like detection. There are no fake cones drawn on the floor; what you see lit is what the guard sees.

No corner is safe forever: a corner is only safe until its turn to be checked comes round. With 7 guards, the partner standing on a random tile lasts under a minute (median, mid-shift). *(to tune by playing: `revisit_floor` and the number of guards)*

When a guard gets close to the partner on a camera nobody is watching, the player gets a warning (the block flashes on the map / an icon in the corner / a sound). It only counts if the guard is in the same block or one connected by a door.

Guards never go through walls or display cases (there's a test that checks every patrol route).

Display cases are solid for the partner and the guards, but don't block sight. *(for now: if we want them as hiding spots, we just make them block the flashlight)*

If a guard spots the partner, it's an instant catch. There's no chase.

### Finding missing pieces

When a guard finds an empty display case:

1. Suspicion on the protagonist goes up a little.
2. A guard heads to the security room for an explanation.
3. Extra guards may arrive at the museum.
4. Patrols get more alert and move around more.

The alert climbs as more missing pieces are found.

If a while goes by with nothing happening, the guards can relax a little. Reinforcements who already arrived stay in the museum, though.

The alert never goes all the way back to where it started.

## 7. The security room

The protagonist sits in the security room, dressed as a guard.

Every so often guards turn up to ask questions, especially when something fishy happens.

The player picks dialogue answers to keep their cover.

### Two views (see `conceito_prespetivas.png`)

- **Cameras:** the protagonist looks at the monitors. This is where you guide the partner.
- **Room:** a 2D side view of the security room. The protagonist turns round in the chair to talk to the guard; the monitors are behind them.

### How a visit goes

1. The guard comes into the room → warning (door / footsteps).
2. The player stays on the cameras and chooses when to turn round. As long as they keep guiding the partner they're "talking to nobody" and ignoring the guard → suspicion goes up.
3. The player turns round → switches to the room view. **They can't see the cameras anymore.**
4. The museum keeps running in the background: guards patrol, the partner stays where they were left. The player sees none of it.
5. Conversation over → back to the cameras, on the partner's camera, to find out what happened in the meantime.

The player decides when to switch: tucking the partner somewhere safe first costs suspicion; turning round straight away leaves them exposed.

Conversations are short (2–3 exchanges), because the player is blind while talking.

Optional idea (after the prototype): the monitors in the back of the room view show a tiny version of the partner's camera, so you can see it out of the corner of your eye but can't act.

### Suspicion

There's a single global suspicion bar, shared by all the guards.

Suspicion goes up when:

- The player ignores a guard waiting in the room.
- The protagonist "talks to nobody": keeps guiding the partner (over the radio) with a guard in the room.
- The player picks unconvincing answers.
- A guard finds a missing piece.

Convincing answers can bring suspicion down a little.

When the bar hits 100%, both thieves are found out.

There are no timers on the answers. The pressure comes from the museum carrying on while you're busy talking.

## 8. Calling guards on the radio

The player can select a guard visible on a CCTV camera and use "Call on radio".

The guard drops what they're doing and heads to the security room.

That lets you, say, pull a guard out of a room before they spot an empty case.

But when the guard arrives, they want to know why they were called.

The player has to answer through dialogue, which can raise suspicion.

You can only call one guard at a time.

It's a way to steer the patrols, but it moves some of the risk from the museum to the security room.

## 9. Winning and losing

### Winning

The player has to:

1. Find and steal every piece on the list.
2. Guide the partner to the service exit.
3. Get out without the partner being caught or the protagonist's cover being blown.

The service exit is on the map from the start, but it only ends the heist once every piece has been stolen.

### Losing

Busted!

Both thieves get caught. It happens when suspicion hits 100%, or when the partner is caught while a guard is in the security room (the guard hears the alert on the radio and puts it all together).

Empty Pockets

The partner is caught while there's no conversation going on in the security room. The protagonist gets away, but with nothing.

## 10. Difficulty

| Difficulty                    | Objectives     | Guards                                   |
| ----------------------------- | -------------- | ---------------------------------------- |
| Like Taking Candy from a Baby | 1 piece        | Few, slow, predictable routes            |
| Just Another Tuesday          | 2–3 pieces     | Patrols with small variations and pauses |
| High Risk, High Reward        | More pieces    | Faster, sharper, move around more        |
| You're Gonna Need a Lawyer    | Hardest        | Tougher patrols and more pressure        |

The last difficulty is optional, depending on how much time we have.

The plan is one AI system with different parameters, not four separate ones.

**In the game (`DIFFICULTIES` in `main.gd`).** The game opens on the title screen (just the monitor, on standby); START shows the desk and the night picker. [R] restarts the same level, [D] at the end of the night goes back to the picker and [Esc] to the title. The listed pieces are drawn spread out (`apart`: minimum doors between the rooms of two pieces). With fewer guards, Pearl, Walt, Marge and Gus stay home first, so no role goes missing.

| Level | Pieces | Distance between pieces | Guards | Reinforcements | Speed / flashlight | Grace | Mestre wins | Profissional | Cauteloso |
|---|---|---|---|---|---|---|---|---|---|
| Like Taking Candy from a Baby | 1 | – | 4 | 0 | 80% / 85% | 0.3 s | 89% | 81% | 26% |
| Just Another Tuesday | 2 | different rooms | 5 | 1 | 90% / 90% | 0.2 s | 54% | 48% | 9% |
| High Risk, High Reward | 3 | one room in between | 5 | 1 | 90% / 90% | 0.1 s | 39% | 21% | 3% |
| You're Gonna Need a Lawyer | 3 | one room in between | 6 | 2 | 100% / 100% | 0 | 5% | 2% | 1% |

**Security room.** When the guard comes in there are 2 s of grace before suspicion starts climbing (`DOOR_GRACE`); after that it goes up 3/s for ignoring them and another 7/s for guiding the partner.

**Grace before a catch (`notice`).** A guard who gets the partner in the beam hasn't caught them yet: they stop, show a "?" and turn the flashlight to where they saw them. It's only a catch if the partner stays in the beam for the whole grace period. Without the guard stopping, even 0.25 s let the mestre win almost 80% on Tuesday.

What matters most is the number of pieces: with 4 pieces and 7 guards, not even the mestre got past 2%.

*(2026-11-16, with the flashlight turning with inertia instead of snapping at corners. On 2026-11-13 it was 88/82/37, 60/47/12, 41/29/2 and 11/4/0: the smooth light covers more floor when turning, and Lawyer is back near the 4% it had before the obstacles.)*

*(160 games per thief, 2026-11-13, with the pallets and the roll cage in the dock and the screen in the Asian room. Before these obstacles, on 2026-11-12, the mestre won 83%, 55%, 37% and 4%: with 160 games the difference is within chance, except on the last level, which got a bit easier. Still needs playing with people.)*

## 11. Art direction

[museum stardew valley | Stardew valley, Stardew valley tips, Stardew valley layout](https://images.openai.com/static-rsc-4/VImvqrgTy9nvKHWlo2Dr6oAYrI6SL2ctVlMSn8m6UwFIteZ0nT0gZEiebfM3an3IWDNSTrrKp2KLAIGHfsxynLdq_9sJBURtFyeW6tAK4eAcfhma6Q9QpFrbl6CeIp2XRYy79px_BRJ3Q79cG6gkfKqr6AtzDv8Hg4m8ZIz0eOg?purpose=inline)

Gameplay

Detailed but readable pixel art, with Stardew Valley as the reference for scale and readability.

[RPG Maker MZ - KR Art and History Museum Tileset on Steam](https://images.openai.com/static-rsc-4/twuWzQ0v-VEssalg_B0FU5cBmWX0EmXqwmFciNEUH_oOYtiAh1otiEtd8jyohxN5gohA7eQ6VeUgFsHiK-dT0ATrQjBRR98oRySrCUXaHzqPbMQujwfE2n5RyLQjXtuN4hVbyT9-uBj4sZpaas7v-ik_K9EIWrI_eF7OpjNmlbc?purpose=inline)

Setting

A classic museum, with big paintings, sculptures, gold frames, marble, dark wood and night lighting.

[ShelfLife: Art School Detective game revenue and stats on Steam – Steam Marketing Tool](https://images.openai.com/static-rsc-4/ZAXTV-1uMD3_GQpiKq5imYOIlNpcLTDKvdKIwx4C-iXaq8xBO-SeT4AuVX0Fb55Ekd1r_dNIbPTDju2aU4zneoni0GEs4BUkW7N_SDQhFFkd2rrgIjKu8VEruLb0tuQ23IkOoukWTM42qRrVHPqG7_M3eu8XjDyr4esQ1aUAb8s?purpose=inline)

Dialogue and cutscenes

2D cartoon style, with more expressive characters.

To fit the deadline: the room view is **one fixed background** with the two characters and a few poses. Intro and endings are 2–3 still images with text, not animated cutscenes.

The CCTV feed gets a slightly green filter to sell the surveillance feel, without hurting readability.

Detailed art direction, character design and the final look of the interface are left for the art phase.

## 12. Tech and implementation

Engine: Godot 4\
Language: GDScript\
Dimension: 2D\
Map: built by hand\
Replayability: random objectives, difficulty and patrol behaviour

One possible way to split the systems:

| System                | Job                               |
| --------------------- | --------------------------------- |
| Museum                | Map, rooms and objects            |
| CCTV Manager          | Picking and switching cameras     |
| Accomplice Controller | Movement, interaction and theft   |
| Guard AI              | Patrols, sight and reactions      |
| Alert System          | Discoveries, reinforcements, escalation |
| Security Room         | Questioning and radio             |
| Suspicion System      | Global suspicion bar              |
| Heist Manager         | Objectives, winning and endings   |

This is a suggested layout, not a required architecture.

### Web build (itch.io)

- **Export:** `godot --headless --export-release "Web" build/web/index.html` (or Project → Export → Web). Then zip the contents of `build/web/` and upload it to itch.
- **Preset:** single-threaded, so there's no need to turn on SharedArrayBuffer on itch. It includes `dialogue.json` by hand: it isn't a Godot resource and would otherwise be left out of the build.
- **`build/.gdignore`:** stops Godot from importing its own build as game resources.
- **Templates:** the 4.7.1 web ones are in `~/.local/share/godot/export_templates/4.7.1.stable/`.
- **Tested in Chromium (Nov 3):**
  - no console errors;
  - 60 FPS on an Intel Iris Xe GPU, playing and with the map open;
  - ~33 FPS with software rendering only;
  - the `.wasm` is 39 MB (10 MB compressed).
- **Size on itch:** `scale_mode = integer`, so the game only shows at 1×, 2×, 3×… without stretching. In the itch embed, use 960×544 (exactly 2×) and turn on the fullscreen button.

## 13. Priorities for a month of work

To get the game finished, I'd split the work into four stages.

WEEK

# 01

Playable prototype

Simple museum, partner movement, camera switching, guards with patrols and detection.

WEEK

# 02

Full heist

Stealable pieces, objectives list, CCTV map, service exit, winning and losing.

WEEK

# 03

Security room

Dialogue, suspicion, radio calls, theft discovery and alert escalation.

WEEK

# 04

Art, sound and polish

Final pixel art, cartoon illustrations, cutscenes, difficulty levels, testing, bug fixing and export.

This split is a starting point. What matters most is getting a full game running, even with placeholder art, before starting on the visual polish.

## 14. Still to decide

We don't need to solve everything before starting, but a few decisions are still open:

**Mechanics — decided:**

1. **Room visits:** every so often a guard leaves their patrol to check on the security room (on top of the visits for a missing piece and for radio calls). The room has a door on the map and the guard walks there.
2. **Arrival:** the guard knocks ("knock, knock"), ~3 s go by and they come in. From then on, ignoring them raises suspicion.
3. **Two guards at once:** the first to arrive goes in; the other sees someone's already on it and moves on (back to patrolling).
4. **Leaving mid-conversation:** not possible. The conversation has to finish.
5. **Convincing answers:** the questions are about what's going on in the museum ("Seen anyone in the east wing?"). If you've been watching the cameras you know the answer; if not, you take your chances.
6. **Finding stolen pieces:** the guard has to go into the piece's room and light up the empty case with the flashlight.
7. **Reinforcements:** come in through the main entrance, a fixed block on the map.

**Production — decided:**

- Language: English first (translations later, if there's time).
- Platform: web build for itch.io (Compatibility renderer).
- Art and sound: done by Samu. The first weeks focus on code, with free assets (e.g. Kenney, CC0) as placeholders.

**Week 3 — for now (to confirm by playing):**

- Turning to the guard: `Space`. Not possible yet during the "knock, knock" (3 s).
- Suspicion: 2 s of grace when the guard arrives; then +3/s with a guard waiting; an extra +7/s while guiding the partner ("talking to nobody"); +5 per piece found; answers between −5 and +15.
- Conversation: 2 questions — one about the reason (visit / radio / discovery) and one "Where's guard X?" (right answer = the camera they're on right now) or small talk. Lines are in `dialogue.json`.
- Routine visits: every 40–70 s, if nobody is in the room or on the way.
- Radio: click a guard visible on the active camera (any part of the sprite) → "Call X on radio" button. Busy while the called guard is on the way or in the room; the walkie-talkie on the desk shows who was called and the antenna blinks. The call counts as the routine visit (the visit clock restarts) and the called guard only says one line. Measured with the mestre (240 nights): it wins the same with and without the radio; still to see whether a person gets more out of it.
- Discovery: whoever finds it goes to the room to talk about the piece; if they were already going, the topic becomes the piece. Each discovery brings one reinforcement (there are 2 in reserve).
- Alert: each level adds +15% speed, +10% flashlight range and shorter pauses. After 30 s with nothing happening it drops 0.02/s, but never below 0.5 per discovery.
- Endings: guard at the door or in the room when the partner is caught → Busted; empty room → Empty Pockets; suspicion at 100% → Busted.

**Still open:**

- Final look of the characters and the interface.
- Number and layout of the museum's rooms.
- Exact number of guards and pieces per difficulty.
- Dialogue content and what it leads to.
- Intro and how the endings are shown.
- Music, sound effects and small ambience details.

## 15. Ideas saved to give the game more personality

*(2026-11-12. After playing: "it's cool, but very simple and always doing the same thing". Agreed in principle; the order and details come after other things are settled.)*

What makes the game unique is the double life: lying to the guards while running the heist. Right now the two halves barely touch: the conversation is a quiz that only moves suspicion, and the heist is always find, walk, steal, leave.

1. **Lies change the museum.** Answers become orders: "I saw a shadow near the east wing" really sends the guard to the east wing, and clears the way for the partner. Guards remember what they were told: if they went to the east wing and found nothing, or if Frank and Dolores heard different stories, suspicion goes up for real. Every conversation becomes a dilemma: lying buys room now but can come back to bite you. Uses what's already there (dialogue, suspicion, `guard_brain.gd`).
2. **One surprise per night.** One or two random surprises that force a change of plan: a broken camera (room in the dark), a 20 s blackout, a new guard who's suspicious from the start, the real watchman waking up in the locker (noises and a deadline).
3. **Pieces stolen in different ways.** A display case with an alarm you switch off at the desk console (one more thing to do at once), a heavy piece that slows the partner down, a painting that takes time to cut out of its frame.

Suggested order: 1, then 2. Each change measured with the thief bots so the tuned difficulty doesn't break.

*(2026-11-16, author's take.)* 3 is the favourite. 2 yes, but with light surprises that get a bit heavier with each difficulty. 1 should feel natural: guards react to what they're told, without it feeling like a separate system.

**Lies from idea 1 (2026-11-20, tested, only in the `levels/museum_mentiras.tscn` copy so far).** The code is in `art/gallery_test/mentiras_main.gd`.
- **Answers that are orders.** Some answers point to a camera: "Something moved on CAM 11 · Loading Dock. Take a look." The camera is always the room furthest from the partner, and the guard goes there after leaving the security room.
- **"Have you seen X?"** The guard goes looking for their colleague in the room you name. Getting it wrong costs 4 suspicion (it used to be 15), and the rest is collected later.
- **Settling up on the next visit.** If the order led nowhere, the news "Frank found nothing on CAM 11" comes up. On the next visit that guard starts by asking for an explanation, and every answer costs suspicion (5 to 15).
- **Contradictions.** A second "shadow" in another room while another guard is still chasing the first makes the guards compare stories over the radio: another 10 suspicion.

The planning bots (profissional and mestre) lie about 1 to 2 times a night. With 80 games per thief, lying made no difference you could tell from chance. With and without lies, the mestre wins 78/81% on Candy, 59/45% on Tuesday, 26/25% on High Risk and 1/1% on Lawyer. The difficulty ladder stays the same: lies are a tool for the player, not a shortcut.

**Surprises from idea 2 (2026-11-20, tested and kept, in the game).** They're in `art/gallery_test/imprevistos_main.gd` and `monitor_imprevistos.gd`. The `levels/museum_imprevistos.tscn` copy has F1–F4 to force each one.

| Weight | Surprise | What changes |
|---|---|---|
| Light | Broken camera | A room with no listed piece has a stuttering picture ("WEAK SIGNAL"). |
| Light | New guard | One of the night guards calls in sick and Rookie, who was a reinforcement, takes over their round. You start on 15% suspicion, and with Rookie at the door it rises 1.5 times faster. |
| Medium | Blackout | Somewhere between 45 and 120 s in, every camera turns to static for 20 s. Guards stop, but their flashlights keep seeing. |
| Heavy | The watchman wakes up | Somewhere between 60 and 120 s in, there's banging in locker 1, where his soles stick out. From then on you have 3 minutes (LOCKER in the corner of the feed); if they run out, you lose. If a guard is in the room when he bangs, suspicion goes up 8. |

Per night: none on Candy, one light on Tuesday, one light and one medium on High Risk, one medium and the watchman on Lawyer.

With 80 games per thief, the mestre, profissional and cauteloso win 54/36/8% on Tuesday and 30/14/1% on High Risk; without surprises it was 50/38/9 and 32/21/0. On Lawyer, with 160 games, the mestre wins 0% (2% without surprises). With 2 minutes in the locker, the watchman got out on 12% of nights, often with all three pieces already stolen, so the deadline went up to 3 minutes.

**Mini-games from idea 3 (2026-11-16, all six agreed in principle, no mock-ups yet).**

| Level | Mini-game | Piece | Who plays |
|---|---|---|---|
| Easy | C. Suction cup: 3 taps of E at the right moment | Display case | partner |
| Medium | B. Carry: walks slower, can put it down and come back | Heavy sculpture | partner |
| Medium | A. Cut the canvas: trace round the frame, the cut is kept | Painting | partner |
| Medium | D. The swap: fetch an object to put on the pedestal | Pedestal with sensor | partner |
| Hard | E. Console code: find the code, close the console before the guard comes in | Case with alarm | player |
| Hard | F. Safe: digits scattered across the cameras, partner waiting | Safe | both |

*(2026-11-20.)* The sculpture went from easy to medium: with the thief bots it was the one that hurt most (the cauteloso dropped from 50% to 3% wins).

Author's rule: hard mini-games only show up on the hard levels, never on the easy ones.

| Difficulty | Pieces | Mini-games |
|---|---|---|
| Candy | 1 | none or one easy |
| Tuesday | 2 | at least one easy or medium, never hard |
| High Risk | 3 | at least one hard and one easy or medium |
| Lawyer | 3 | mini-games only |

*(2026-11-20.)* They're in the game now: `levels/museum.tscn` has the six pieces from the test copy, and `SLOTS` in `art/gallery_test/minijogos_main.gd` draws, for each listed piece, first the level and then the piece. On Candy it's the dome half the time and a normal piece the other half. The `levels/museum_minijogos.tscn` copy still has all six at once (`all_minis`). Careful: `art/concepts/src/promote_test.py` rewrites `museum.tscn` from the Great Gallery test and would wipe the mini-games.

With the mini-games, the mestre, profissional and cauteloso win 80/75/19% on Candy, 50/38/9% on Tuesday, 32/21/0% on High Risk and 6/4/0% on Lawyer (80 games per thief). Before, it was 89/81/26, 54/48/9, 39/21/3 and 5/2/1. Everything gets a bit harder, but within chance, and the ladder between levels holds: nothing needed retuning.

Shared rules: every mini-game can be dropped and picked up again (a guard might knock); it lasts 3 to 8 s; failing makes noise or raises the alert; the same mini-game doesn't repeat in one night; the thief bots have to be able to play them, so the difficulty can be measured again.

## Summary

The game is a real-time stealth heist where the player guides a partner through CCTV cameras while posing as the guard in charge of watching the museum.

The challenge isn't just avoiding the guards: it's managing your own attention. Every time you focus on one part of the heist, you might be leaving another part wide open.

Remote control, camera switching, questioning, suspicion and dynamic patrols together give it a pretty clear mechanical identity.

The goal for the jam should be a short, complete, replayable and well-finished experience, not a gigantic museum.

With this, we have a solid enough base to start building the first prototype in Godot.
