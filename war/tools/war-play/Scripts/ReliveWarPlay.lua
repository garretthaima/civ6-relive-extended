-- Testing only. Sets up wars that try out the rules of Relive War: Poland and Norway attack Germany in the second turn, so nobody may join against
-- Germany although tension passes 20. Germany gets tanks beside both capitals (see the Storm button). Poland loses its other cities four turns later.
local ATTACKERS = { CIVILIZATION_RWW_POLAND = true, CIVILIZATION_NORWAY = true }
local ARMY = { "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK", "UNIT_HEAVY_TANK" }
local function Log(...) print("RWAR_PLAY|" .. Game.GetCurrentGameTurn() .. "|" .. table.concat({ ... }, "|")) end
local function Civ(p) return PlayerConfigurations[p]:GetCivilizationTypeName() end
local function Find(civ) for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do if Civ(p) == civ then return p end end end
local function Turn() return Game.GetCurrentGameTurn() - GameConfiguration.GetStartTurn() end
local function Safe(f) local ok, err = pcall(f); if not ok then Log("ERROR", tostring(err)) end end
local function Cities(p) local out = {} for _, c in Players[p]:GetCities():Members() do table.insert(out, { x = c:GetX(), y = c:GetY() }) end return out end

-- Each attacker declares war in its own turn. This script loads after Relive War (see the modinfo), which has already noted who is playing.
GameEvents.PlayerTurnStarted.Add(function(p) Safe(function()
	if Turn() ~= 1 or p < 0 or not Players[p]:IsMajor() or not ATTACKERS[Civ(p)] then return end
	local g, home = Find("CIVILIZATION_GERMANY"), Players[p]:GetCities():GetCapitalCity()
	Players[p]:GetDiplomacy():DeclareWarOn(g, WarTypes.FORMAL_WAR, true)
	for _, kind in ipairs(ARMY) do UnitManager.InitUnitValidAdjacentHex(g, kind, home:GetX(), home:GetY(), 1) end
	Log("WAR", Civ(p), "attacks Germany", "at war " .. tostring(Players[p]:GetDiplomacy():IsAtWarWith(g)))
end) end)
GameEvents.OnGameTurnStarted.Add(function() Safe(function()
	local g = Find("CIVILIZATION_GERMANY")
	for civ in pairs(ATTACKERS) do
		local p = Find(civ)
		if p and Players[p]:GetDiplomacy():IsAtWarWith(g) then for _, c in ipairs(Cities(p)) do      -- no walls and no garrison, so that the tanks can really take them
			local d = CityManager.GetDistrictAt(c.x, c.y)
			for _, kind in ipairs({ DefenseTypes.DISTRICT_OUTER, DefenseTypes.DISTRICT_GARRISON }) do local most = d:GetMaxDamage(kind); if most > 1 then d:SetDamage(kind, most - 1) end end
		end end
	end
	local poland, spain = Find("CIVILIZATION_RWW_POLAND"), Find("CIVILIZATION_SPAIN")
	if Turn() == 5 and poland and spain then
		for _, c in ipairs(Cities(poland)) do CityManager.TransferCity(CityManager.GetCityAt(c.x, c.y), spain, CityTransferTypes.BY_GIFT); Log("GIVEN AWAY", c.x .. ":" .. c.y) end
	end
	if Turn() == 6 then Log("POLAND ALIVE", tostring(Find("CIVILIZATION_RWW_POLAND") ~= nil)) end
end) end)
-- From turn 13 on: Norway gets its first city back if that has rebelled (once), and Krakow, so that it survives losing two cities. Fresh tanks
-- stand beside its first city, and once that has fallen beside its other cities but Krakow (to take one during a conference).
local OSLO, KRAKOW = { 92, 69 }, { 101, 46 }
local given = false
local function Give(at, to)
	local c = CityManager.GetCityAt(at[1], at[2])
	if c and c:GetOwner() ~= to and c:GetOwner() ~= Find("CIVILIZATION_GERMANY") then CityManager.TransferCity(c, to, CityTransferTypes.BY_GIFT); Log("GIVEN TO NORWAY", at[1] .. ":" .. at[2]) end
end
GameEvents.OnGameTurnStarted.Add(function() Safe(function()
	local g, n = Find("CIVILIZATION_GERMANY"), Find("CIVILIZATION_NORWAY")
	if Turn() < 13 or not n or not Players[n]:GetDiplomacy():IsAtWarWith(g) then return end
	if not given then given = true; Give(OSLO, n); Give(KRAKOW, n) end
	local first = CityManager.GetCityAt(OSLO[1], OSLO[2]):GetOwner() == n
	for _, c in ipairs(Cities(n)) do if c.x == OSLO[1] or not first and c.x ~= KRAKOW[1] then
		for _, kind in ipairs(ARMY) do UnitManager.InitUnitValidAdjacentHex(g, kind, c.x, c.y, 1) end
		Log("TANKS", c.x .. ":" .. c.y)
	end end
end) end)
GameEvents.CityConquered.Add(function(new, old, _, x, y) Log("CITY TAKEN", "by " .. new, "from " .. old, x .. ":" .. y) end)
