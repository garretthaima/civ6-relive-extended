# The four parts: crises, revenge, home front, ambitions

What each part does, and how it connects to the rules. All numbers live in a table at the top of the part's file. `DESIGN.md` describes the wars themselves.

"Your side" is a team. Points are spent at a peace conference. Tension is stored in halves and belongs to a country: `War.Blame(s, p, 4)` adds 2 to the score of p. World tension is the sum (`DESIGN.md`, section 6).

## Rules: crises (`crisis`, in ReliveWarCrisis.lua)

**Claims.** Only a claimed city can be demanded. A claimed city is worth 35 as a war goal instead of 25 (a capital stays 40), with or without a crisis.
- Historic, by place: Germany and Russia (also the USSR) Krakow 101:46; Italy Trieste 92:37; France (also Free France) Munich 89:45; Austria-Hungary Milan 86:40; Ottomans Alexandria 117:6. No claim while the country's own side holds the city.
- Revenge: see below.
- Built: costs `world.ClaimPrice(p)` gold and takes 10 turns, one at a time per country, on a city within 5 tiles of one of p's cities; then lasts 30 turns.

**No demand** if the city is a capital or its country's last city; the owner is a teammate, `world.Friends`, not `world.Met`, or there is a truce between the sides; either side is at war with a major country (exception: a revenge claim can be pressed while the holder is at war, but not while the one who demands is at war with the holder); the owner lost a city in a peace or crisis in the last 20 turns; it is before turn 15 (turns since the game began); your side made a demand in the last 20 turns; the city is off limits to your side after backing down; 2 crises are running, or it is a computer's demand and a computer's crisis is running already.

**Course.** The demand: +2 tension for the country that makes it; the owner has 3 turns.
- Gives in: at the start of the next turn the city changes hands and stays loyal. +8 tension for its new holder, a 10-turn truce (attacking in spite of it is possible, but costs the attacker +8 tension and gives the owner 10 points), and (with `revenge` on) a revenge claim for the city's first owner.
- Refuses, or a human does not answer in time: the one who demanded has 3 turns to declare war or back down. Either teammate may decide.
- Backs down, or waits too long: the city is off limits to that side for 30 turns, and the owner gets 10 points in its next war with that side if it begins within 30 turns.
- War: a normal war with the usual +10 tension for the attacker.
- The crisis ends without result if the city leaves the owner's side (a teammate who gets it takes over the crisis), one of the two is gone, or their sides are at war for another reason.

**Will the owner give in?** Strength is the whole side's `s.power`, plus the protectors of the owner. A computer refuses below 1.5 times, gives in from 2.5 times; in between each country has a fixed hidden breaking point. The screen says "will refuse", "could go either way" or "will give in".

**Protection.** When Germany or Italy gets a city through a crisis, Britain and France (also Free France) protect for 30 turns every country that holds a city the winner's side has a claim on, against that side only. If that side attacks a protected country, the protectors join on the next turn whatever the tension, and are tried again if the game refuses. If one of the two is the owner, the other can protect it. Claims that come later in those 30 turns are covered as well. A protector with a truce comes when it ends. It stays out if it is allied to the attacker or is human (a human protector gets a message and decides alone). Their joining does not bring in anybody else. A protector whose protected country keeps its city after a demand that was dropped or a war has "protected" it, for its ambition.

**Computer countries** demand if their side is at least 1.3 times as strong as the owner's (1.0 for a revenge claim), and after a refusal declare war if that is still true, else back down. They also build claims now and then if they are rich. They never demand anything while tired of war.

## Rules: revenge (`revenge`, in ReliveWarCrisis.lua)

- If after a peace (won or kept) or a crisis another side holds a city whose first owner (`s.origin`) is alive, that first owner gets a revenge claim for 50 turns. Only first owners ever do. It ends when the first owner's side has the city back.
- With `crisis` on, a computer demands it back from equal strength, also while the holder is fighting somebody else.
- While it has a claim against the side of the main threat, whichever country that is, a computer country joins any war in which that side attacked a major country (`War.Aggressor`), at half its usual tension: Britain and France 10, Poland and Norway 20, Russia 30, America 40, countries not on the list 40. It does not wait for the stages before it, and its joining alone does not bring in the others. It respects truces (`War.TruceEnd`), and nobody joins against a side that was attacked.
- Without `crisis`, a revenge claim still makes the city worth 35 and still brings its owner into wars.

## Rules: home front (`home`, in ReliveWarHome.lua)

Available from 25 fatigue or after 15 turns of war with a major country.

| Measure | Good | Bad |
|---|---|---|
| Ration, 10 turns | all fatigue gained is halved | 5 gold for each city each turn; stops if the country can't pay |
| Push for victory, 10 turns | own units +2 strength | the country and its teammates get 5 more fatigue each turn |
| Seek peace | fatigue -15 now | every enemy fought for at least 10 turns gets a request for talks, and a refusal brings no points and does not keep the side from asking or offering peace again (after an earlier refusal, a new one only brings points once 10 turns have passed); for 10 turns this side can't refuse talks or start or join a war |

- Each once per war period (until the country is at peace with every major country), one at a time. Each country chooses for itself.
- At 100 fatigue no measure stops the countdown.
- The game cannot stop a player from declaring war with its own button. If a side that seeks peace does it anyway, whoever sought peace gets the 15 fatigue back and the measure ends.
- Computers ration from 25 fatigue if they can pay for 10 turns, push while they are winning and below 35, and seek peace from 75.

## Rules: ambitions (`ambition`, in ReliveWarHome.lua)

Offered: up to three that are still possible, always the same ones for the same state, at least one of them small if there is any; a city that is held already is not offered. One at a time; after finishing one the next can be chosen; an unfinished one can be swapped after 20 turns. Each can be finished once per game by each country. Small: 150 gold. Big: 300 gold and 10 points in the country's next war (it begins with them).

| Key | Ambition | Who | Size |
|---|---|---|---|
| HISTORIC | Hold your historic claim through 15 turns of peace | countries with one | big |
| ALGIERS | Hold Algiers (69:23) through 15 turns of peace | Italy | big |
| WEST | Win a city from Britain or France at a conference before America joins | Germany | big |
| TWO | Win at least two cities at one conference and lose no vote you paid for | anyone | big |
| CRISIS | Get a city through a crisis | anyone, only with `crisis` on | small |
| BACK | Get back a city you lost in a peace or a crisis | whoever lost one | small |
| PROTECT | Protect a country that then keeps its city | Britain, France, only with `crisis` on | small |
| FIFTEEN | Destroy 15 units in one war | anyone | small |

A teammate sees it, enemies do not: never write a choice to the log or to `s.news` before it is finished. A computer's ambition steers its demands, goals and votes, and is shown to a player who is at war with it.

## How a part connects

- Load order: ReliveWarRules, ReliveWarWorld, ReliveWarCrisis, ReliveWarHome. The war screen loads the same files, so a part must only define things when it is loaded. Nothing in a part calls Civ 6.
- **Deterministic.** Every computer runs the same code. Go through tables with `ipairs` or `War.Keys`, never `pairs` where order matters. No random numbers, no time. Whole numbers only (`War.Pack` cuts fractions off).
- **Saved state** goes in one table per part in `s`: `s.crisis`, `s.revenge`, `s.home`, `s.ambition`, made when first needed. Only strings, numbers, booleans and tables. The key of a table must be a string or a number.
- `War.On(s, part)`: is it switched on? Hooks and commands of a part that is off are never called. A part that looks at another part's state must cope with it being off.
- `War.Hook(part, place, f)`:

| Place | f gets | When |
|---|---|---|
| `dawn` | s, world, acts | first thing each turn, before fatigue |
| `turn` | s, world, acts | each turn, after peace and payments, before the main threat is worked out and anybody joins |
| `join` | s, world, acts | each turn, after the usual joining (look in `acts` for what is planned already) |
| `begin` | s, world, w | a war began; `w.joined` and `w.helps` say how; before computers choose goals |
| `kill` | s, world, w, killer, victim | a unit was destroyed |
| `taken` | s, world, w, new, old, x, y | a city was captured |
| `demand` | s, world, w, d, result | a conference settled one demand: WON, KEPT, BACK, GOLD, NOGOLD |
| `closed` | s, world, w, acts | a conference is over; the cities change hands right after (see GIVE in acts) |
| `ceded` | s, world, new, old, x, y | a city was handed over by CEDE |
| `fatigue` | n, s, p -> n | a change of p's fatigue |
| `worth` | n, s, world, p, target, x, y -> n | what a city is worth as p's goal |
| `want` | d, s, world, p, owner, x, y -> d | how much a computer wants a city: smaller is more, under 15 is wanted, historic goals are below -90 |
| `vote` | n, s, world, p, d -> n | how much a demand matters to a computer |
| `mustagree` | yes, s, world, w, side -> yes | this side can't refuse talks |
| `maydeclare` | yes, s, world, p -> yes | this country may start or join a war |

- `War.Commands.NAME = { part = "crisis", f = function(s, world, p, k) return ok, acts end }`: a player's choice. `k` holds only strings and numbers and comes from a screen: check everything. If ok is false or f fails, nothing changes.
- **Actions** a hook or command can return: `ATTACK` (by, against: a country), `JOIN` (by, team: against this team, because of tension or a promise; raises no tension; `promise = true`: for a reason of its own, so it does not make others join either), `CEDE` (x, y, from, to), `CHARGE` (from, amount), `PAY` (to, amount). The game can refuse ATTACK, JOIN and CEDE. Then the war or `ceded` never comes: be ready to try again.
- **Helpers:** `War.Tire(s, p, n)`, `War.Heat(s, halves)`, `War.Earn(w, p, points)`, `War.Members(world, team)`, `War.Worst(s, world, team)`, `War.HasHuman(world, team)`, `War.Tell(s, item)`, `War.Key(x, y)`, `War.Between(s, world, a, b)`, `War.Side(w, world, p)`, `War.Aggressor(w, team)`, `War.Listed(civ)`, `War.STAGES`, `War.TruceEnd(s, world, p, team)`, `s.truce["low:high"]` by team, `War.MayDeclare`, `War.Ask(s, world, p, id, free, quiet)`.
- **Kept for you** while any part is on: `s.origin["x:y"]` = the country that had the city first; `s.power[p]` = army strength, once a turn; `s.caps[p]` = capital.
- **world** has: Turn, Majors, Team, Human, Alive, Civ, Distance, CityOwner, Capital, Cities, Gold, Met, Friends, Allied, ClaimPrice, Strength (script only; use `s.power`).
- **News:** `War.Tell(s, { turn = world.Turn(), result = "CODE", by = p, from = q, x = x, y = y })`. News is seen by everybody. Every code needs a line in ReliveWarView.lua.
- **Pretend world for tests:** `war/tools/pretend.py`.
