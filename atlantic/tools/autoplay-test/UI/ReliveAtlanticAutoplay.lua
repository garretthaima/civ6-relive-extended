-- Testing only. Hands the whole game to the computer once it has loaded; gives it back after TURNS turns.
local TURNS = 35
UserConfiguration.SetValue("TutorialLevel", -1)      -- the advisor's popups stop autoplay; only for this session, not saved

-- Asks the game what the bonuses really do: production speed by kind of unit (cost / turns), growth, and a pretend attack on a unit at home.
local KINDS = { "UNIT_SETTLER", "UNIT_RWW_BATTLESHIP", "UNIT_RWW_SUBMARINE", "UNIT_RWW_UBOOT", "UNIT_ROCKETU", "UNIT_RAILROAD_ARTILLERY", "UNIT_GUSTAV", "UNIT_LANDSTURM", "UNIT_JU88" }
local function Probe()
	local majors = PlayerManager.GetAliveMajorIDs()
	for _, id in ipairs(majors) do
		local p, name = Players[id], PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", "")
		local city = p:GetCities():GetCapitalCity()
		if city then
			local q, out = city:GetBuildQueue(), {}
			for _, k in ipairs(KINDS) do
				local u = GameInfo.Units[k]
				if u then local t = q:GetTurnsLeft(u.UnitType); table.insert(out, k:gsub("UNIT_", "") .. " cost " .. q:GetUnitCost(u.Index) .. " turns " .. tostring(t)) end
			end
			print("RATL_PROBE|" .. name .. "|production " .. string.format("%.1f", city:GetYield(YieldTypes.PRODUCTION)) .. "|" .. table.concat(out, "; ") .. "|now building: modifier " .. tostring(q:GetCurrentProductionTypeModifier()) .. "|growth: other " .. tostring(city:GetGrowth():GetOtherGrowthModifier()))
		end
		for _, unit in p:GetUnits():Members() do
			local u, plot = GameInfo.Units[unit:GetType()], Map.GetPlot(unit:GetX(), unit:GetY())
			if u.Combat > 0 and u.Domain == "DOMAIN_LAND" and plot then
				local foe; for _, o in ipairs(majors) do if o ~= id and not foe then for _, x in Players[o]:GetUnits():Members() do if GameInfo.Units[x:GetType()].Combat > 0 then foe = x break end end end end
				local r = foe and CombatManager.SimulateAttackVersus(foe:GetComponentID(), unit:GetComponentID(), CombatTypes.MELEE)
				local d = r and r[CombatResultParameters.DEFENDER]
				local text = {}
				if d then for _, line in ipairs(d[CombatResultParameters.PREVIEW_TEXT_MODIFIER] or {}) do table.insert(text, line) end end
				print("RATL_DEFEND|" .. name .. "|" .. u.UnitType .. "|" .. (plot:GetOwner() == id and "own land" or "outside") .. "|bonus " .. tostring(d and d[CombatResultParameters.STRENGTH_MODIFIER]) .. "|" .. table.concat(text, " / "))
			end
		end
	end
end


-- Free city sites (dry, passable, nobody's, more than CITY_MIN_RANGE from every city) near each capital, and where the settlers are.
local function Room()
	local cities, min = {}, tonumber(GameInfo.GlobalParameters["CITY_MIN_RANGE"].Value)
	for _, p in ipairs(PlayerManager.GetAlive()) do for _, c in p:GetCities():Members() do table.insert(cities, { c:GetX(), c:GetY() }) end end
	local free = {}
	for i = 0, Map.GetPlotCount() - 1 do
		local plot = Map.GetPlotByIndex(i)
		if not plot:IsWater() and not plot:IsImpassable() and plot:GetOwner() == -1 then
			local ok = true
			for _, c in ipairs(cities) do if Map.GetPlotDistance(plot:GetX(), plot:GetY(), c[1], c[2]) <= min then ok = false break end end
			if ok then table.insert(free, plot) end
		end
	end
	print("RATL_ROOM|all|cities " .. #cities .. "|free sites on the map " .. #free)
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		local city, name = Players[id]:GetCities():GetCapitalCity(), PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", "")
		if city then
			local n = { 0, 0, 0 }
			for _, plot in ipairs(free) do
				local d = Map.GetPlotDistance(plot:GetX(), plot:GetY(), city:GetX(), city:GetY())
				for i, r in ipairs({ 8, 12, 20 }) do if d <= r then n[i] = n[i] + 1 end end
			end
			local at = {}
			for _, u in Players[id]:GetUnits():Members() do if GameInfo.Units[u:GetType()].FoundCity then table.insert(at, u:GetX() .. ":" .. u:GetY()) end end
			print("RATL_ROOM|" .. name .. "|capital " .. city:GetX() .. ":" .. city:GetY() .. "|free sites within 8: " .. n[1] .. ", 12: " .. n[2] .. ", 20: " .. n[3] .. "|settlers at " .. table.concat(at, " "))
		end
	end
end

-- Every 10 turns: each country's cities, army, ships by type, harbours and wars.
local function Snapshot()
	local majors, turn = PlayerManager.GetAliveMajorIDs(), Game.GetCurrentGameTurn()
	for _, id in ipairs(majors) do
		local p, land, air, ships, sea, ports, wars, names = Players[id], 0, 0, {}, 0, 0, {}, {}
		for _, u in p:GetUnits():Members() do
			local r = GameInfo.Units[u:GetType()]
			if r.Domain == "DOMAIN_SEA" and (r.Combat > 0 or r.RangedCombat > 0) then sea = sea + 1; ships[r.UnitType] = (ships[r.UnitType] or 0) + 1
			elseif r.Domain == "DOMAIN_AIR" then air = air + 1
			elseif r.Domain == "DOMAIN_LAND" and (r.Combat > 0 or r.RangedCombat > 0) then land = land + 1 end
		end
		for k, n in pairs(ships) do table.insert(names, k:gsub("UNIT_", "") .. " " .. n) end
		for _, c in p:GetCities():Members() do
			for _, d in c:GetDistricts():Members() do local r = GameInfo.Districts[d:GetType()]; if r and d:IsComplete() and (r.DistrictType == "DISTRICT_HARBOR" or r.DistrictType == "DISTRICT_ROYAL_NAVY_DOCKYARD") then ports = ports + 1 end end
		end
		for _, o in ipairs(PlayerManager.GetAliveIDs()) do if o ~= id and o < 62 and p:GetDiplomacy():IsAtWarWith(o) then table.insert(wars, (PlayerConfigurations[o]:GetCivilizationTypeName():gsub("CIVILIZATION_", ""))) end end
		print("RATL_SNAP|" .. turn .. "|" .. PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", "") .. "|cities " .. p:GetCities():GetCount() .. "|land " .. land .. "|air " .. air .. "|sea " .. sea .. "|harbours " .. ports .. "|" .. table.concat(names, ", ") .. "|at war with " .. table.concat(wars, ", "))
	end
end
local function OnTurn()
	if MapConfiguration.GetValue("MapName") ~= "ReliveAtlantic" or Game.GetCurrentGameTurn() % 10 ~= 0 then return end
	local ok, err = pcall(Snapshot); if not ok then print("RATL_ERROR|snapshot|" .. tostring(err)) end
end
Events.TurnBegin.Add(OnTurn)

-- Every city with people, housing and food, and each country's settlers.
local function Cities(when)
	for _, id in ipairs(PlayerManager.GetAliveIDs()) do
		local p, out, settlers = Players[id], {}, 0
		if id < 62 then
			for _, c in p:GetCities():Members() do
				local g = c:GetGrowth()
				table.insert(out, Locale.Lookup(c:GetName()) .. " " .. c:GetX() .. ":" .. c:GetY() .. (c:IsCapital() and "*" or "") .. " people " .. c:GetPopulation() .. " housing " .. tostring(g:GetHousing()) .. " food " .. string.format("%.1f", g:GetFoodSurplus()))
			end
			for _, u in p:GetUnits():Members() do if GameInfo.Units[u:GetType()].FoundCity then settlers = settlers + 1 end end
			print("RATL_LIST|" .. when .. "|" .. PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", "") .. "|settlers " .. settlers .. "|units " .. p:GetUnits():GetCount() .. "|" .. table.concat(out, "; "))
		end
	end
end

-- What really stands in each city (districts with their neighbour bonus, buildings), gold, and which countries the game lets build each wonder.
local function Works(when)
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		local p, name = Players[id], PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", "")
		print("RATL_GOLD|" .. when .. "|" .. name .. "|" .. tostring(p:GetTreasury():GetGoldBalance()) .. "|per turn " .. tostring(p:GetTreasury():GetGoldYield() - p:GetTreasury():GetTotalMaintenance()) .. "|science " .. tostring(p:GetTechs():GetScienceYield()))
		for _, c in p:GetCities():Members() do
			local ds, bs = {}, {}
			for _, d in c:GetDistricts():Members() do
				local r, a = GameInfo.Districts[d:GetType()], {}
				for y in GameInfo.Yields() do local v = d:GetAdjacencyYield(y.Index); if v and v > 0 then table.insert(a, "+" .. v .. " " .. y.YieldType:gsub("YIELD_", "")) end end
				table.insert(ds, r.DistrictType:gsub("DISTRICT_", "") .. "@" .. d:GetX() .. ":" .. d:GetY() .. (d:IsComplete() and "" or " UNFINISHED") .. " " .. table.concat(a, " "))
			end
			for b in GameInfo.Buildings() do if c:GetBuildings():HasBuilding(b.Index) then table.insert(bs, (b.BuildingType:gsub("BUILDING_", ""))) end end
			print("RATL_WORKS|" .. when .. "|" .. name .. "|" .. Locale.Lookup(c:GetName()) .. "|" .. table.concat(ds, ", ") .. "|" .. table.concat(bs, " "))
		end
	end
	for b in GameInfo.Buildings() do if b.IsWonder then
		local can = {}
		for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
			for _, c in Players[id]:GetCities():Members() do if c:GetBuildQueue():CanProduce(b.Hash, true) then table.insert(can, (PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", ""))) break end end
		end
		print("RATL_WONDER|" .. when .. "|" .. b.BuildingType:gsub("BUILDING_", "") .. "|" .. table.concat(can, " "))
	end end
end
local function TryWorks(when) local ok, err = pcall(Works, when); if not ok then print("RATL_ERROR|works|" .. tostring(err)) end end

local function Start()
	if Game.GetLocalPlayer() < 0 or MapConfiguration.GetValue("MapName") ~= "ReliveAtlantic" then return end
	local out = {}      -- every resource once all scripts have run, for comparing two games
	for i = 0, Map.GetPlotCount() - 1 do
		local plot = Map.GetPlotByIndex(i)
		local r = GameInfo.Resources[plot:GetResourceType()]
		if r then table.insert(out, r.ResourceType:sub(10) .. "," .. plot:GetX() .. "," .. plot:GetY() .. (plot:IsWater() and "w" or "")) end
		if #out == 60 or i == Map.GetPlotCount() - 1 then print("RATL_FINAL|" .. table.concat(out, ";")) out = {} end
	end
	local ok, err = pcall(function() Cities("start"); Probe(); Room(); Snapshot() end); if not ok then print("RATL_ERROR|probe|" .. tostring(err)) end
	TryWorks("start")
	print("RATL_AUTOPLAY|start, turn " .. Game.GetCurrentGameTurn() .. ", for " .. TURNS)
	AutoplayManager.SetTurns(TURNS)
	AutoplayManager.SetReturnAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetObserveAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetActive(true)
end
Events.LoadScreenClose.Add(Start)
LuaEvents.AutoPlayEnd.Add(function() TryWorks("end") local ok, err = pcall(function() Cities("end"); Probe(); Room(); Snapshot() end); if not ok then print("RATL_ERROR|probe|" .. tostring(err)) end end)
