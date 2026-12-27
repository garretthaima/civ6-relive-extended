-- Testing only. On the second turn two wars start, each with a strong army beside the enemy capital, so that Relive War has something to count.
local WARS = { { "CIVILIZATION_GERMANY", "CIVILIZATION_RWW_POLAND" }, { "CIVILIZATION_ROME", "CIVILIZATION_RWW_AUSTRIA_HUNGARY" } }
local ARMY = { "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK" }
local function Log(...) print("RWAR_PLAY|" .. Game.GetCurrentGameTurn() .. "|" .. table.concat({ ... }, "|")) end
local function Find(civ) for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do if PlayerConfigurations[p]:GetCivilizationTypeName() == civ then return p end end end
local function Capital(p) local c = Players[p]:GetCities():GetCapitalCity(); return c and { x = c:GetX(), y = c:GetY() } end
local function Begin()
	for _, w in ipairs(WARS) do
		local a, b = Find(w[1]), Find(w[2])
		local c = a and b and Capital(b)
		if not c then Log("NO WAR", w[1], w[2]) else
			w.a, w.x, w.y = a, c.x, c.y
			Players[a]:GetDiplomacy():DeclareWarOn(b, WarTypes.FORMAL_WAR, true)
			for _, kind in ipairs(ARMY) do UnitManager.InitUnitValidAdjacentHex(a, kind, c.x, c.y, 1) end
			Log("WAR", w[1], w[2], "army at " .. c.x .. ":" .. c.y, "at war " .. tostring(Players[a]:GetDiplomacy():IsAtWarWith(b)))
		end
	end
end
-- The two capitals lose their walls and garrison every turn until they fall, so that the tanks can really take them.
local function Weaken()
	for _, w in ipairs(WARS) do
		local city = w.a and CityManager.GetCityAt(w.x, w.y)
		if city and city:GetOwner() ~= w.a then
			local d = CityManager.GetDistrictAt(w.x, w.y)
			for _, kind in ipairs({ DefenseTypes.DISTRICT_OUTER, DefenseTypes.DISTRICT_GARRISON }) do local most = d:GetMaxDamage(kind); if most > 1 then d:SetDamage(kind, most - 1) end end
			Log("WEAKENED", w.x .. ":" .. w.y)
		end
	end
end
GameEvents.OnGameTurnStarted.Add(function(turn)
	local n = turn - GameConfiguration.GetStartTurn()
	if n >= 2 then local ok, err = pcall(Weaken); if not ok then Log("ERROR", tostring(err)) end end
	if n ~= 1 then return end
	local ok, err = pcall(function() Begin(); Weaken() end)
	if not ok then Log("ERROR", tostring(err)) end
end)
-- Norway attacks Spain in its own turn: the war must count as Norway's, although Spain comes first in the list of countries.
-- This script loads after Relive War (see the modinfo), which has already noted that Norway is playing.
GameEvents.PlayerTurnStarted.Add(function(p)
	if Game.GetCurrentGameTurn() ~= GameConfiguration.GetStartTurn() + 1 or p ~= Find("CIVILIZATION_NORWAY") then return end
	Players[p]:GetDiplomacy():DeclareWarOn(Find("CIVILIZATION_SPAIN"), WarTypes.FORMAL_WAR, true)
end)
GameEvents.CityConquered.Add(function(new, old, _, x, y) Log("CITY TAKEN", "by " .. new, "from " .. old, x .. ":" .. y) end)
-- Which signals arrive, and when? Only the first turns, to keep the log short.
for _, name in ipairs({ "OnWarDeclared", "OnPlayerTurnEnded", "OnGameTurnEnded", "PlayerTurnStarted" }) do
	pcall(function() GameEvents[name].Add(function(...)
		if Game.GetCurrentGameTurn() > GameConfiguration.GetStartTurn() + 3 and name ~= "OnWarDeclared" then return end
		local t = { ... }
		for i = 1, select("#", ...) do t[i] = tostring(t[i]) end
		Log("SIGNAL", name, table.concat(t, ","))
	end) end)
end
