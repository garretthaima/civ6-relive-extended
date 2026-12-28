# Testing through the game's own console
Civ 6 listens on this PC only (port 4318) when `EnableTuner` is 1 in `AppOptions.txt`. It is read at the start, and it switches achievements off, so set it back to 0 afterwards.

1. Start the game. `python -I direct.py <this folder> friends` waits for the main menu, loads the setup `WarPlay` from the saved setups, and starts it. `team` instead of `friends` puts Germany and Italy in one team.
2. Once the map is there, run `python -I keep.py <this folder>` and leave it running. It holds the one connection to the game. A connection made in the main menu dies when the map loads, so never carry one over, and never open several.
3. `python -I c.py <room> "<lua>"` runs Lua in the game, `@file` runs a file, `--states` lists the rooms. `ReliveWar` is the mod's own script, `InGame` the screen, `ReliveWarPanel` the war window.

A city moved with `CityTransferTypes.BY_COMBAT` does not send `CityConquered`; call it by hand, or attack with units. The window for keeping a city, leaders and disaster films stop the turn until they are closed.

Hosting a saved setup from the console skips the setup screen, so checkboxes the setup does not know have no value: the scripts then count them as on, but `Data/Agendas.sql` and `Data/NoLoyalty.sql` are not loaded. Set them first, e.g. `GameConfiguration.SetValue("RWAR_NOLOYALTY", 1)`, and look for `RWAR_NO_LOYALTY` in `Modding.log`.
