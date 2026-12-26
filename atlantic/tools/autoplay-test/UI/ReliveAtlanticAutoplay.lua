-- Testing only. Hands the whole game to the computer once it has loaded; gives it back after TURNS turns.
local TURNS = 30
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

local function Start()
	if Game.GetLocalPlayer() < 0 or MapConfiguration.GetValue("MapName") ~= "ReliveAtlantic" then return end
	local ok, err = pcall(function() Probe(); Room() end); if not ok then print("RATL_ERROR|probe|" .. tostring(err)) end
	print("RATL_AUTOPLAY|start, turn " .. Game.GetCurrentGameTurn() .. ", for " .. TURNS)
	AutoplayManager.SetTurns(TURNS)
	AutoplayManager.SetReturnAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetObserveAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetActive(true)
end
Events.LoadScreenClose.Add(Start)
LuaEvents.AutoPlayEnd.Add(function() local ok, err = pcall(function() Probe(); Room() end); if not ok then print("RATL_ERROR|probe|" .. tostring(err)) end end)
