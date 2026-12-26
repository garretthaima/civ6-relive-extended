-- Testing only: Germany declares war on France on the 5th turn, to see whether America joins 25 turns later.
local function Id(civ) for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do if PlayerConfigurations[id]:GetCivilizationTypeName() == civ then return id end end end
GameEvents.OnGameTurnStarted.Add(function(turn)
	if turn ~= GameConfiguration.GetStartTurn() + 4 then return end
	local g, f = Id("CIVILIZATION_GERMANY"), Id("CIVILIZATION_FRANCE")
	if g and f then
		Players[g]:GetDiplomacy():DeclareWarOn(f, WarTypes.FORMAL_WAR, true)
		print("RATL_TESTWAR|" .. turn .. "|at war " .. tostring(Players[g]:GetDiplomacy():IsAtWarWith(f)))
	end
end)
