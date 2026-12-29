# War system: plan, draft 3 (2026-12-26)

Crises, revenge, the home front and ambitions came later. They can be switched off one by one and are described in `PARTS.md`; this file is about the wars themselves.
Draft 1 was approved in general; draft 2 added rising vote costs and lower tension for returned cities; draft 3 stops the winner from dragging a war on, makes cities that were no war goal harder to win, and says exactly how tension counts. Steps 1 and 2 (rules, war screen, world tension and joining) are built and work in a single-player test game with Relive; two players and teams are not tested yet. All numbers are first guesses to be tuned by playing. With them, a country that is losing badly is worn out after about 25 turns and an even war after about 80. When others join depends on what the main threat does (section 6).

## The idea in short
You declare war with goals. Goals and fighting earn points. The war ends in one peace conference, where both sides buy votes with their points in secret, as in the World Congress. Unlike Hearts of Iron, the loser has a hand to play too.

## 1. War goals
- Whoever declares war picks 1 to 5 goals. The country attacked may then pick up to 2 goals of its own, so a defender can win something too.
- A goal is worth points when you complete it. The other side gets a quarter of that at once, just because you set it. Goals can be chosen and changed for 3 turns; then they are fixed and the enemy gets its share. Many goals you never finish therefore arm your enemy.

| Goal | You get | Enemy gets at once |
|---|---|---|
| Capture a chosen city | 25 | 6 |
| Capture the capital | 40 | 10 |
| Destroy 8 units of one country | 16 | 4 |

- Both sides also get 1 point for each enemy unit destroyed, and 10 for retaking a city of their own, once for each city.
- A goal city must still be yours when the conference opens.
- Computer countries pick goals from a list of real claims: France wants Alsace-Lorraine, Italy wants Trieste, Germany wants the Polish corridor. Players choose freely.

## 2. War fatigue: when a war can end
Each country at war has a fatigue bar from 0 to 100.

| Event | Change |
|---|---|
| Each turn at war | +1 |
| Losing a unit | +2 |
| Losing a city | +10 |
| Losing the capital | +30 more |
| Destroying an enemy unit | -1 |
| Capturing a city | -5 |

- In peace, fatigue falls by 2 a turn.
- No conference in the first 10 turns. After that a player can ask for one. After a refusal the one who asked has to wait 10 turns before asking again, so nobody can collect points by asking over and over. A request nobody answers for 3 turns counts as refused.
- A computer country asks only from 50 fatigue, at most once every 10 turns. The request waits in our war screen: no pop-up, and only one open request for each country.
- A computer country below 50 fatigue refuses unless it is offered peace with no demands. One that joined because of world tension accepts even that only from 25 fatigue.
- Refusing costs something: the side that asked gets 3 points.
- At 100 fatigue a country can no longer refuse.
- Once a country has reached 100, the other side has 5 turns left to finish what it is doing. Then the conference opens by itself, whether the winner wants it or not. Recovering a little does not stop that clock.
- The game's own peace offers are switched off, so this is the only way out. A conference always ends that war.

## 3. The peace conference
1. It opens at the start of a turn and closes at the start of the next one. The cities held when it opens are what counts: a city taken during that turn goes back, and fighting in it earns no points.
2. Each side buys votes for its demands: a captured city, or 10 gold a turn for 30 turns. (Resources come later.)
3. Each side also buys votes against the other side's demands. Nobody sees the other side's votes before it closes. Points not spent are lost.
4. On each demand the first vote costs 10 points, the second 20 more, the third 30 more, and so on. A demand passes if it has more votes for than against; a tie fails. A capital starts with one vote against, and so does a captured city that was not one of your war goals (a capital that was no goal has two).
5. For every captured city that was not won, the holder chooses: **give it back**, and what it had added to tension is taken off, or **keep it**, and the score of its holder rises by 8. Until a player chooses, the city is kept. Computer countries always give back what they did not win, so blocking their demand works. A city freed from an occupier goes back to its own country. Afterwards the screen shows the votes of both sides.
6. Peace holds for at least 10 turns.

**Example.** Germany sets three goals against France: Lille, Nancy, and destroying 8 units.
- Germany takes both cities and destroys 6 units, so the third goal fails: 25 + 25 + 6 = **56 points**.
- France got 6 + 6 + 4 = 16 for the goals set against it, and destroyed 7 units: **23 points**.
- Germany buys two votes for Nancy (10 + 20) and one for Lille (10). The 16 points left are not enough for another vote.
- France buys one vote against each city (10 + 10).
- Nancy passes with 2 to 1. Lille is a 1 to 1 tie and fails.
- Germany must now choose: give Lille back and lower tension, or keep it and let tension jump.

## 4. Occupied cities
- A city captured in a war between countries stays fully loyal to whoever holds it, during the war and after the peace. It does not rebel, and it keeps working for its holder.
- When its first owner gets it back, by force or at the conference, it is fully loyal to them at once and cannot rebel for 10 turns. After that the game's normal rules apply.
- With the checkbox "War: no loyalty" (on by default) every city of every country is filled up to full loyalty each turn, so no city rebels or changes sides through loyalty. City-states and free cities are left alone. Games saved before this existed keep loyalty. Tried in Civ 6 for 29 turns: cities that would lose up to 11 a turn stayed at 100, also after loading. The game still counted with its own numbers then, so it warned of rebellion (false alarm). Since 0.2 `Data/NoLoyalty.sql` also sets the pressure between cities to 0 and gives every country's cities +50 a turn, so the city panel shows a gain and no warning. Tried in Civ 6 for 21 turns: Milan rose 51 a turn, a city given to a far-away country rose 57, and no city fell or got a warning. With the checkbox off the file stays out and such a city loses up to 11 a turn. A free city then stays free until somebody takes it.
- The war screen lists what each side occupies.

## 5. Fighting together
**As a team**
- Germany and Italy share war and peace. Each earns and spends its own points, and either may help pay for the other's demands. Votes on one demand get dearer for the team as a whole, so two players do not each get the cheap first vote.
- Either player can start or accept a conference for both. The other one sees it at once. The conference opens at the start of the next turn, so both have a full turn to spend points. Only the one who holds a city decides whether it is kept.
- A team of one player and one computer country works in the real game. Two players have not been tested yet.

**As friends in two different teams**
- When Germany is at war, Italy can join on its side, and the other way round. A player decides with a button on the war screen. A computer friend comes when it is called, unless it is at 50 fatigue or more, or has a truce with that enemy. Two computer friends help each other after 3 turns.
- The friend gets a war of its own, with its own goals and its own conference. This does not raise tension again.
- Helping a friend who was attacked does not make you an attacker, and adds nothing to your score. In a war for a friend who attacked, the cities you capture count for you.
- Once the friend you helped has peace, computer enemies agree at once to talks with you too, so nobody is left behind in a war.

**War contribution**
- Every country's own part in a war is counted: 1 for each enemy unit destroyed, 5 for each city captured (each city once). It is separate from the points and is never spent.
- At the peace, everybody who fought together gets 10 gold for each point of it, at most 300, also without winning any demand. Together means a team of two, or several countries that fought the same enemy at the same time. This holds for computer countries too. The gold comes from nobody's treasury. A country that fought alone gets none.

## 6. World tension: who joins
New in 0.3; it needs a new game. Every major country has its own score. World tension is the sum of all scores, at most 100. The War window shows the scores, the main threat and who joins next.

| Event | Score of the country that does it |
|---|---|
| Attacking a major country | +10 |
| Capturing a city in a war it started, once for each city | +6 |
| Demanding a city in a crisis | +2 |
| Getting that city without a war | +8 |
| Breaking the truce after a crisis | +8 |
| Keeping a city not won at the conference, or of a country that was wiped out | +8 |
| A captured city is back with its first owner | takes off what that city had added (6, 8 or 14) |
| Each turn at peace | -0.5 |

Time passing in a war and destroyed units add nothing.

**The main threat** is the country with at least 15 points that is 5 ahead of every other team. It is announced to everybody and can be any country. In a tie, or with a smaller lead, there is none. Whoever has the title keeps it until another team is 5 ahead or its own score is below 10, so it does not jump back and forth. Teammates have separate scores; the one with more is named, and the other takes over only when 5 ahead.

| World tension | Computer countries that join against the main threat |
|---|---|
| 20 | Britain and France |
| 40 | Poland and Norway |
| 60 | Russia or the Soviet Union |
| 80 | America |

- They join only while the main threat fights a war that it started, whoever the victim is, or still fights somebody who joined because of that. If the main threat is only being attacked, nobody joins.
- The main threat and its teammates never join, nor does a country allied to it while the alliance lasts. Human players always decide for themselves.
- Cities that the attacker takes from countries that joined against it count too: that fight comes from its own attack.
- No score for the war or its cities: a country that joins against the main threat, that is called in to help an ally, or that helps a friend who was attacked. A country that was attacked gets none for its conquests either, but does for keeping a city it did not win. Retaking a city of the own team never counts.
- If the main threat changes in the middle of a war, countries that joined stay in their war. New ones go against the new main threat, from the first group again. A country fights only one war of this kind at a time.
- The groups come at least 5 turns apart, also if tension is already high.
- A country that made peace stays out until that side has peace with everyone it attacked and everyone who joined. After a conference the same two sides also have 10 turns of truce.
- A country that joins counts as the attacker in its own war with the main threat, with its own goals and conference; the main threat's side can pick 2 goals against it.
- The city counts as given back when its first owner has it again, also if a friend freed it.
- The score of a destroyed country is gone.

**Who attacked** comes from the game's own list of grievances. It names the real attacker, also in a joint war and when an ally was pulled in. A war against an ally that was only called in adds nothing by itself: the attack has counted already. The list is silent for reconquest, liberation and protectorate wars, because they cause no grievances. For those the mod checks which side had the right to such a war: it denounced the other 4 to 31 turns before and the other holds a city that it, a teammate or a friend founded, or it protects a city-state that the other attacked. If both or neither had it, the war is listed as started by the country whose turn it was, or by a guess. **Such an unclear war adds no tension to anyone** and brings nobody in. The log line ATTACKER says which way it was, and the line TENSION lists the scores.

How it grows, from `tools/tension.py` (real rules, wars written down there; the rise at the end of a war is for cities that were kept):

| Tension on turn | 10 | 20 | 30 | 40 | 50 | 60 | Main threat | Joins (turn) |
|---|---|---|---|---|---|---|---|---|
| one attack, no city taken | 10 | 10 | 10 | 10 | 10 | 10 | none | nobody |
| one war, Poland falls (2 cities) | 16 | 22 | 22 | 22 | 22 | 38 | Germany | France 16, Britain 16 |
| two fronts, 5 cities | 16 | 22 | 28 | 34 | 40 | 56 | Germany | France 16, Britain 16, Norway 43 |
| the same, 3 cities given back on turn 45 | 16 | 22 | 28 | 34 | 22 | 38 | Germany | France 16, Britain 16, Norway 43 |
| Germany 2 wars, Italy 1, 6 cities | 26 | 38 | 54 | 60 | 66 | 82 | Germany | France 11, Britain 11, Russia 36, America 57 |
| a large aggressor: 4 wars, 9 cities | 22 | 54 | 66 | 72 | 84 | 100 | Germany | France 11, Britain 11, Russia 27, America 51 |
| Russia instead: 2 wars, 4 cities | 16 | 32 | 38 | 44 | 44 | 38 | Russia | France 15, Britain 15, Poland 37, Norway 37 |

If tension falls, countries that already joined stay in their war until it ends; it only decides who joins next.

This replaces the map's fixed turns (5, 10, 15, 25). The map's own script has to stand down when this add-on is on (it can see the game property RWAR_ACTIVE). The map's checkbox for joining switches this off too. Human players always decide for themselves.

## 7. Computer players
- They start with real claims on this map: France the city nearest Alsace-Lorraine, Italy Trieste, Germany the Polish corridor, Poland Silesia, Russia Constantinople. Otherwise they want the nearest enemy city.
- Their armies are steered by Civ 6 alone: the test showed that the script orders for this do nothing.
- At a conference they protect or demand the most valuable city first. They never look at a player's secret votes.
- Everything is worked out the same way on both computers, with no hidden dice, so that a multiplayer game stays in step.

## 8. Building it in steps
1. War goals, points, fatigue and the conference, with one screen.
2. World tension and joining.
3. Computer armies leaning toward their goals: the planned way does not work in Civ 6, so this needs another idea or is dropped.

Later, if wanted: switching sides, puppet states, more kinds of demands.

## Tested in Civ 6 so far (single player, 27 December 2026)
Works: declaring war is noticed with the right attacker, goals, points, fatigue, tension and joining, capturing a goal city, asking for and refusing talks, voting, giving a city back, peace made by the script, a gold demand, saving and loading.

Tested through the game's console (see `tools/console/README.md`), three games of up to 25 turns: a stormed city stays at full loyalty while the game would take 13 to 21 a turn, keeps working, stays loyal after the peace and grows again; a city back with its owner is loyal at once; computer-played Italy comes when called, without more tension, and gets out of its war one turn after Germany; gold for the war contribution, as friends and as a team; Germany and Italy as one team, with Italy played by the computer.

Attacker from the list of grievances, 29 December 2026, two games: right in all 11 wars the list covers (a joint war that computers declared themselves, script wars in both directions, a pulled-in ally, a declaration by a player). A reconquest war is not in the list and was guessed wrong. A save made with the version before still loads.

Wars without grievances, 29 December 2026: the check of who had the right to the war was right in all 4 (two reconquest wars, a liberation war, a protectorate war), two of them against Germany in Germany's own turn, where the turn alone blames Germany. The wars were started by script, with cities moved by script and denouncements the game wrote itself. Germany's own protectorate war, declared as a player does, showed that the list notes the attack on the city-state. Not tried: a reconquest war over a city taken by units. The game's timeline cannot be read by scripts.

World tension with a score for each country (0.3), 29 December 2026, one new game of 29 turns with Germany and Italy as a team: an attack adds 10 and a taken city 6; an ally who is only pulled in adds nothing; a city given back takes its 6 off, also at a peace conference; a country at peace loses half a point a turn; time and fighting alone add nothing. The Ottomans became the main threat and Britain joined against them; then Germany took the title. Norway joined after the pause between two groups, Britain once its first war was over, the Soviet Union at 60. Saving and loading keep the scores. A save made with 0.2 loads with its wars and goals, and all scores start at 0. Most wars were started by script and all cities were moved by script. Not seen in Civ 6: an attacker that stays unclear, a demand, a broken truce, a city kept without winning it, America joining at 80.

Not tested: two computers staying in step, a second player's screen, the Call and Join buttons by mouse, declaring war the normal way as help. A real game of two needs the first two.
