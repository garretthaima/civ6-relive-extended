-- Shows the terrain to every major country from the start. Units out of sight stay hidden.
local function Reveal()
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		PlayersVisibility[id]:RevealAllPlots()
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
