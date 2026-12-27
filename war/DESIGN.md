# War system: plan, draft 1 (2026-12-26)
Not approved and not built yet. All numbers are first guesses to be tuned by playing. With them, a country that is losing badly is worn out after about 25 turns, an even war after about 80, and in an ordinary war Britain and France join after about 8 turns and America after about 37.

## The idea in short
You declare war with goals. Goals and fighting earn points. The war ends in one peace conference, where both sides spend their points in secret, a little like votes in the World Congress. Unlike Hearts of Iron, the loser has a hand to play too.

## 1. War goals
- Whoever declares war picks 1 to 5 goals. The country attacked may then pick up to 2 goals of its own, so a defender can win something too.
- A goal is worth points when you complete it. The other side gets a quarter of that at once, just because you set it. Many goals you never finish therefore arm your enemy.

| Goal | You get | Enemy gets at once |
|---|---|---|
| Capture a chosen city | 20 | 5 |
| Capture the capital | 36 | 9 |
| Destroy 8 units of one country | 16 | 4 |

- Both sides also get 1 point for each enemy unit destroyed, and 10 for retaking a city of their own.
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

- No conference in the first 10 turns. After that a player can ask for one at any time.
- A computer country asks only from 50 fatigue, at most once every 10 turns. The request waits in our war screen: no pop-up, and only one open request for each country.
- A computer country below 50 fatigue refuses unless it is offered peace with no demands.
- Refusing costs something: the side that asked gets 3 points.
- At 100 fatigue a country can no longer refuse.
- The game's own peace offers are switched off, so this is the only way out. A conference always ends that war.

## 3. The peace conference
1. It opens at the start of a turn and closes at the start of the next one. The cities held when it opens are what counts.
2. Each side puts points on demands: a captured city, gold for 30 turns, or a resource for 30 turns.
3. Each side also puts points against the other side's demands. Nobody sees the other side's points before it closes. Points not spent are lost.
4. A demand passes if the points on it reach its price plus the points against it. Prices: city 10, capital 25, gold or a resource 8.
5. For every captured city that was not won, the holder chooses: **give it back**, and tension only rises at its normal rate, or **keep it**, and tension jumps.
6. Peace holds for at least 10 turns.

**Example.** Germany sets three goals against France: Lille, Nancy, and destroying 8 units.
- Germany takes both cities and destroys 6 units, so the third goal fails: 20 + 20 + 6 = **46 points**.
- France got 5 + 5 + 4 = 14 for the goals set against it, and destroyed 7 units: **21 points**.
- Germany puts 24 on Nancy and 22 on Lille. France puts all 21 against Nancy.
- Nancy would have needed 10 + 21 = 31, so it fails. Lille needed only 10, so Germany wins it.
- Germany must now choose: give Nancy back, or keep it and let tension jump.

## 4. Playing as a team
- Germany and Italy share war and peace. Each earns and spends its own points, and either may put points on the other's demands.
- Either player can start or accept a conference for both. The other one sees it at once and still has the full turn to spend points.
- Teams have not been tested yet.

## 5. World tension: who joins
One number for the whole world, 0 to 100.

| Event | Change |
|---|---|
| Declaring war on a major country | +5 |
| Each turn of war between major countries | +1 |
| A unit destroyed | +0.5 |
| A city captured | +5 |
| Keeping a city not won at the conference | +8 |
| Giving a captured city back to its first owner during a war | -5 |
| Each turn of world peace | -1 |

| Tension | Computer countries that join against Germany and Italy |
|---|---|
| 20 | Britain and France |
| 40 | Poland and Norway |
| 60 | Russia or the Soviet Union |
| 80 | America |

This replaces the map's fixed turns (5, 10, 15, 25). The map's own script stands down when this add-on is on. Human players always decide for themselves.

## 6. Computer players
- They send armies toward their goal cities, if the test shows that this works.
- At a conference they protect or demand the most valuable city first. They never look at a player's secret points.
- Everything is worked out the same way on both computers, with no hidden dice, so that a multiplayer game stays in step.

## 7. Building it in steps
1. War goals, points, fatigue and the conference, with one screen.
2. World tension and joining.
3. Computer armies leaning toward their goals.

Later, if wanted: switching sides, puppet states, more kinds of demands.

## What could still change the plan
None of this has been tried in Civ 6 with Relive. The test add-on (`tools/war-test`) must first show that
- a script can hand over a city, in peace and in war (without this there is no conference),
- the game's own peace can be blocked and then made by script,
- a choice on our screen reaches the game script,
- an army goes where it is sent (without this, step 3 is dropped).

It must also be repeated with Germany and Italy as a team, and a real game on two computers has to stay in step.
