# War add-on for Relive Atlantic (unfinished)
The plan is in `DESIGN.md`. `ReliveWar/` is the add-on: `ReliveWarRules.lua` holds all the rules and never calls Civ 6, `ReliveWarEngine.lua` holds the few calls that change the game (not tried in Civ 6 yet), and `ReliveWar.lua` connects the two. `UI/ReliveWarView.lua` decides what the war screen says and offers, and `UI/ReliveWarPanel` draws it. None of it has run in Civ 6 yet, so do not play with it. There is also a throwaway test, `tools/war-test`, which asks Civ 6 whether the script calls a war system needs really work with Relive loaded.

## Offline check
`python -I war/tools/check_test.py <64-bit lua51.dll>` plays the test against a pretend game, also with each call failing. It checks our logic, not Civ 6.
`python -I war/tools/check_war.py <64-bit lua51.dll>` does the same for the add-on itself: every rule, 300 made-up wars, saving and loading, and the screen by clicking its buttons. With a folder as second argument it also writes what the screen says there.

## Running it in Civ 6
1. Copy `tools/war-test` to the Mods folder as `ReliveWarTest` and enable it with Relive World Wars, YnAMP and Relive Atlantic. Do not enable the Relive Atlantic autoplay test as well.
2. New game on the Relive Atlantic map as Germany, no teams, at least 8 countries.
3. The computer plays 34 turns by itself. Do not reload in between.
4. Afterwards press "Give me a city" in the panel on the left, and note whether the game asks anything.
5. Read the `RWAR` and `RWAR_UI` lines in `Lua.log` (`SUMMARY` = the short list). `AI_Operation.csv` next to it shows the game's own view of the attack.
6. Remove `ReliveWarTest` from the Mods folder.

## Timetable (turns after the start)
| Turn | What happens |
|---|---|
| 0 | The screen sends a choice to the game script (4) |
| 1 | E gives F a city (3a); eight units appear for A |
| 2 | A declares war on B and six of the units are ordered to one city (1); C and D go to war with peace blocked |
| 5-6 | The city goes back (3b); E and F go to war without a block, for comparison |
| 12 | If the army did not go: second try with the wartime operation and the map revealed, judged on turn 24 |
| 18 | Was peace blocked (2a)? Then `NeverMakePeaceWith(id, false)` (2b) |
| 19-20 | C gives D a city during the war (3c), then the script makes peace despite the block (2c); C declares war again |
| 20 | E and F: peace, then war again at once (2e) |
| 32 | Does the old block count in the new war (2d)? |
| 33 | Summary |

## What is known about the calls
- `CityManager.TransferCity(city, playerID, CityTransferTypes.BY_GIFT)`, game script only. No script shipped with the game uses it, but its name is in the Gathering Storm engine and several public mods call it this way; one of them (ThePotatoTurtle/civ6-expeditionaries-mod) records it as confirmed in the game, also for a capital. The city gets a **new id**, so look it up again by its place. `TransferCityToFreeCities(city)` exists too.
- `NeverMakePeaceWith(id)`: no call to undo it is known. That is why the test also tries 2b, 2c and 2e.
- `UI.RequestPlayerOperation(player, PlayerOperations.EXECUTE_SCRIPT, { OnStart = "Name", ... })` runs `GameEvents.Name` in the game script. The Black Death scenario does this. One computer can show that it arrives; that it stays in sync needs a game with two.
- `StartScriptedOperationWithTargetAndRally` and `AddUnitToScriptedOperation` as in the Nubia scenario.
