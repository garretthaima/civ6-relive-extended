-- Testing only. On the second turn two wars start, each with a strong army beside the nearest enemy city, so that Relive War has something to count.
local WARS = { { "CIVILIZATION_GERMANY", "CIVILIZATION_RWW_POLAND" }, { "CIVILIZATION_ROME", "CIVILIZATION_RWW_AUSTRIA_HUNGARY" } }
local ARMY = { "UNIT_GW_INFANTRY", "UNIT_GW_INFANTRY", "UNIT_GW_INFANTRY", "UNIT_GW_INFANTRY", "UNIT_FIELD_GUN", "UNIT_FIELD_GUN" }
local function Log(...) print("RWAR_PLAY|" .. Game.GetCurrentGameTurn() .. "|" .. table.concat({ ... }, "|")) end
local function Find(civ) for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do if PlayerConfigurations[p]:GetCivilizationTypeName() == civ then return p end end end
local function Nearest(a, b)
	local best
	for _, x in Players[a]:GetCities():Members() do for _, y in Players[b]:GetCities():Members() do
		local d = Map.GetPlotDistance(x:GetX(), x:GetY(), y:GetX(), y:GetY())
		if not best or d < best.d then best = { d = d, x = y:GetX(), y = y:GetY() } end
	end end
	return best
end
local function Begin()
	for _, w in ipairs(WARS) do
		local a, b = Find(w[1]), Find(w[2])
		local c = a and b and Nearest(a, b)
		if not c then Log("NO WAR", w[1], w[2]) else
			Players[a]:GetDiplomacy():DeclareWarOn(b, WarTypes.FORMAL_WAR, true)
			for _, kind in ipairs(ARMY) do UnitManager.InitUnitValidAdjacentHex(a, kind, c.x, c.y, 1) end
			Log("WAR", w[1], w[2], "army at " .. c.x .. ":" .. c.y, "at war " .. tostring(Players[a]:GetDiplomacy():IsAtWarWith(b)))
		end
	end
end
-- Early script peace, and a war with a city-state.
local function State(what, a, b)
	local d = Players[a]:GetDiplomacy()
	Log(what, "at war " .. tostring(d:IsAtWarWith(b)), "normal peace possible " .. tostring(d:CanMakePeaceWith(b)))
end
local function Extra(n)
	local a, b, g, m = Find("CIVILIZATION_SPAIN"), Find("CIVILIZATION_NORWAY"), Find("CIVILIZATION_GERMANY"), PlayerManager.GetAliveMinorIDs()[1]
	if n == 1 then
		Players[a]:GetDiplomacy():DeclareWarOn(b, WarTypes.FORMAL_WAR, true)
		if m then Players[g]:GetDiplomacy():DeclareWarOn(m, WarTypes.FORMAL_WAR, true) end
	end
	if n == 4 then Players[a]:GetDiplomacy():MakePeaceWith(b) end
	if n <= 6 or n >= 11 and n <= 15 then State("SPAIN-NORWAY", a, b); if m then State("GERMANY-CITY-STATE", g, m) end end
	if n == 13 and m then Players[g]:GetDiplomacy():MakePeaceWith(m); State("AFTER CITY-STATE PEACE", g, m) end
end
GameEvents.OnGameTurnStarted.Add(function(turn)
	local n = turn - GameConfiguration.GetStartTurn()
	if n >= 1 and n <= 15 then local ok, err = pcall(Extra, n); if not ok then Log("ERROR", tostring(err)) end end
	if n ~= 1 then return end
	local ok, err = pcall(Begin)
	if not ok then Log("ERROR", tostring(err)) end
end)
GameEvents.CityConquered.Add(function(new, old, _, x, y) Log("CITY TAKEN", "by " .. new, "from " .. old, x .. ":" .. y) end)
