-- Shows the terrain to the human players from the start. Units out of sight stay hidden.
-- Not to the computer players: they then send every settler to the far end of the map, because some Relive leaders like distant sites.
local function Reveal()
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		if Players[id]:IsHuman() then PlayersVisibility[id]:RevealAllPlots() end
	end
	print("Relive Atlantic: terrain revealed")
end

local function OnTurn(turn)
	if turn == GameConfiguration.GetStartTurn() then Reveal() end
end

local reveal = MapConfiguration.GetValue("ReliveAtlanticReveal")
if MapConfiguration.GetValue("MapName") == "ReliveAtlantic" and reveal ~= false and reveal ~= 0 then
	LuaEvents.NewGameInitialized.Add(Reveal)
	GameEvents.OnGameTurnStarted.Add(OnTurn)
end
