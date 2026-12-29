# Civ 6 Relive Extended
Our own add-ons for Relive World Wars in Civilization VI: Gathering Storm. This repo holds only our own files.

## Relive Atlantic (`atlantic/`)
One map of eastern North America, the Atlantic and Europe, starting in 1911, with historical cities, districts and wonders for twelve countries.
Resources are the same in every game with the same countries. Setup steps, also for multiplayer: `atlantic/INSTALL.txt`.

Needs Rise and Fall, Gathering Storm and, from the Steam Workshop:
- Relive World Wars - GS - Official (2834491675)
- Yet (not) Another Maps Pack (871861883)

To install, copy `atlantic/ReliveAtlantic` to `Documents\My Games\Sid Meier's Civilization VI\Mods`. Everyone in a multiplayer game needs identical files.

`atlantic/tools/` has the offline checks, the balance simulations and a test-only autoplay add-on. None of it is needed to play.

## Relive War (`war/`)
A separate, optional add-on that gives wars a purpose. It is made for Relive Atlantic, and the map works without it.
- **War goals:** pick cities to capture or units to destroy. Goals and fighting earn points.
- **Peace conferences:** both sides spend their points on secret votes over cities and gold. This replaces the normal peace deal between countries.
- **World tension:** every country has its own score for attacks and conquests. The one clearly in the lead is the main threat, and more and more countries join against it.
- **Five checkboxes in Advanced Setup**, all on by default: crises, home front, ambitions, revenge and no loyalty.

**Early version:** it works in single-player tests, but has not been tested by two players.

Needs Rise and Fall, Gathering Storm and Relive World Wars - GS - Official (2834491675). To install, copy `war/ReliveWar` to the same `Mods` folder and start a new game.

The rules are in `war/DESIGN.md` and `war/PARTS.md`; checks and test helpers are in `war/tools/` and are not needed to play.

## Older
`mod/`, `tests/` and the `INSTALL.txt` next to this file belong to Relive 1911, the first attempt. It is not needed for Relive Atlantic.
