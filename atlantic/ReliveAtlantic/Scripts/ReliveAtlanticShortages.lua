-- Part of "Country bonuses", for computer players only. Nobody gets units or resources from it.
-- 1. The condition of the strategy in Data/Shortages.sql. The game asks it for each computer player; it only counts units.
-- 2. Britain's coal mine. The computer starts a ship that burns coal only while its own mines bring in more than its ships burn: a stock, or coal
--    from the dockyards, does not count (tested). Britain has a coal field near Liverpool, but its builders always had something better to do,
--    so no battleship was ever built. Here the nearest builder walks there and is used up for the mine, whatever it had left.

local SUBMARINES = { CIVILIZATION_GERMANY = 4 }      -- how many such a country wants
local COAL_BURNERS = { CIVILIZATION_ENGLAND = true }
local BUILDER_RANGE = 10

local function Civ(player) return PlayerConfigurations[player]:GetCivilizationTypeName() end
local function Knows(player, tech) return Players[player]:GetTechs():HasTech(GameInfo.Technologies[tech].Index) end
local function NeedsSubmarines(player)
	local wanted = SUBMARINES[Civ(player)]
	if not wanted or not Knows(player, GameInfo.Units.UNIT_GW_SUBMARINE.PrereqTech) then return false end
	for _, unit in Players[player]:GetUnits():Members() do
		local info = GameInfo.Units[unit:GetType()]
		if info and info.PromotionClass == "PROMOTION_CLASS_SUBMARINE" then wanted = wanted - 1 end
	end
	return wanted > 0
end

local function MineCoal(player)
	local coal, mine = GameInfo.Resources.RESOURCE_COAL, GameInfo.Improvements.IMPROVEMENT_MINE.Index
	if not Knows(player, coal.PrereqTech) then return end
	local sites, best, bestSite, bestDistance = {}, nil, nil, BUILDER_RANGE + 1
	for i = 0, Map.GetPlotCount() - 1 do
		local plot = Map.GetPlotByIndex(i)
		if plot:GetResourceType() == coal.Index and plot:GetOwner() == player then
			if plot:GetImprovementType() ~= -1 then return end      -- it has one, working or pillaged
			if plot:GetFeatureType() == -1 and plot:GetDistrictType() == -1 and ImprovementBuilder.CanHaveImprovement(plot, mine, player) then table.insert(sites, plot) end
		end
	end
	for _, site in ipairs(sites) do
		for _, unit in Players[player]:GetUnits():Members() do
			local from = Map.GetPlot(unit:GetX(), unit:GetY())
			if GameInfo.Units[unit:GetType()].UnitType == "UNIT_BUILDER" and from and from:GetArea():GetID() == site:GetArea():GetID() then
				local distance = Map.GetPlotDistance(from:GetIndex(), site:GetIndex())
				if distance < bestDistance or distance == bestDistance and best and site == bestSite and unit:GetID() < best:GetID() then
					best, bestSite, bestDistance = unit, site, distance
				end
			end
		end
	end
	if not best then return end
	if bestDistance > 0 then UnitManager.MoveUnit(best, bestSite:GetX(), bestSite:GetY()) return end
	ImprovementBuilder.SetImprovementType(bestSite, mine, player)
	UnitManager.Kill(best)
	print("RATL_COAL|" .. Game.GetCurrentGameTurn() .. "|" .. Civ(player) .. "|mine at " .. bestSite:GetX() .. "," .. bestSite:GetY())
end

local function Safe(name, action)
	return function(player)
		local ok, result = pcall(action, player)
		if not ok then print("RATL_ERROR|" .. name .. "|" .. tostring(player) .. "|" .. tostring(result)) end
		return ok and result or false
	end
end
GameEvents.RATL_NeedsSubmarines.Add(Safe("submarines", NeedsSubmarines))

local mineCoal = Safe("coal", MineCoal)
-- Not at the start of the game turn: units cannot walk yet then.
GameEvents.PlayerTurnStartComplete.Add(function(player)
	local config = PlayerConfigurations[player]
	if not config or not COAL_BURNERS[config:GetCivilizationTypeName()] or Players[player]:IsHuman() then return end
	local key, turn = "RATL_COAL_TURN_" .. player, Game.GetCurrentGameTurn()
	if (Game:GetProperty(key) or -1) >= turn then return end      -- not twice after loading a save
	Game:SetProperty(key, turn)
	mineCoal(player)
end)
