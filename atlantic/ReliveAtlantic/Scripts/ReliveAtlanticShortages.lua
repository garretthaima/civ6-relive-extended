-- Part of "Country bonuses", for computer players only. Nobody gets units or resources from it.
-- 1. The conditions of the strategies in Data/Shortages.sql. The game asks them for each computer player; they only count units and turns.
-- 2. Mines and oil wells. Computer players leave strategic resources on their own land unused for a whole game, with builders standing idle: Germany
--    had two iron, five coal and an oil field like that at turn 100 of a test game, and ran out of iron for its submarines. Here a builder walks
--    to one and is used up for the mine or well, whatever it had left. One for each kind of resource, and not more often than every WAIT turns.
--    Britain's coal comes before everything: the computer starts a ship that burns coal only while its own mines bring in more than its ships burn.
--    A stock, or coal from the dockyards, does not count (tested), and without a mine no battleship was ever built.

local WANTED = {      -- how many of a kind of ship a country wants, once it can build the first one named here
	RATL_NeedsSubmarines = { class = "PROMOTION_CLASS_SUBMARINE", first = "UNIT_GW_SUBMARINE", CIVILIZATION_GERMANY = 4 },
}
-- America wants more warships as long as it has fewer than this: 10 at turn 60, 18 at turn 120, 28 at turn 200.
local SHIPS = { CIVILIZATION_AMERICA = function(turn) return 2 + math.floor(turn * 2 / 15) end }
local COAL_FIRST = { CIVILIZATION_ENGLAND = true }
local WORKS = { { "RESOURCE_IRON", "IMPROVEMENT_MINE" }, { "RESOURCE_COAL", "IMPROVEMENT_MINE" }, { "RESOURCE_OIL", "IMPROVEMENT_OIL_WELL" }, { "RESOURCE_ALUMINUM", "IMPROVEMENT_MINE" } }
-- PATIENCE: turns a builder may take before it is let go. AGAIN: the computer sometimes clears a mine for a colony it then cannot found, and builds the mine
-- anew a turn or two later. So the same tile gets no second mine from here for that many turns.
local BUILDER_RANGE, KEEP_BUILDERS, WAIT, PATIENCE, AGAIN = 10, 1, 10, 15, 50

local function Civ(player) return PlayerConfigurations[player]:GetCivilizationTypeName() end
local function Knows(player, tech) return not tech or Players[player]:GetTechs():HasTech(GameInfo.Technologies[tech].Index) end
local function Needs(name)
	return function(player)
		local want = WANTED[name]
		local missing = want[Civ(player)]
		if not missing or not Knows(player, GameInfo.Units[want.first].PrereqTech) then return false end
		for _, unit in Players[player]:GetUnits():Members() do
			local info = GameInfo.Units[unit:GetType()]
			if info and info.PromotionClass == want.class then missing = missing - 1 - unit:GetMilitaryFormation() end      -- a fleet is 2 ships, an armada 3
		end
		return missing > 0
	end
end
local function WantsShips(player)
	local want = SHIPS[Civ(player)]
	if not want then return false end
	local ships = 0
	for _, unit in Players[player]:GetUnits():Members() do
		local info = GameInfo.Units[unit:GetType()]
		if info and info.Domain == "DOMAIN_SEA" and info.Combat > 0 then ships = ships + 1 + unit:GetMilitaryFormation() end
	end
	return ships < want(Game.GetCurrentGameTurn())
end

local function Uses(improvement, resource)      -- does this improvement bring the resource in?
	for row in GameInfo.Improvement_ValidResources() do
		if row.ResourceType == resource and row.ImprovementType == improvement then return true end
	end
	return false
end

-- For each resource of WORKS the country knows: its free tiles, or nothing if one tile is in use already, working or pillaged.
local function Sites(player)
	local kinds, sites = {}, {}
	for n, work in ipairs(WORKS) do
		local resource, improvement = GameInfo.Resources[work[1]], GameInfo.Improvements[work[2]]
		if Knows(player, resource.PrereqTech) and Knows(player, improvement.PrereqTech) then kinds[resource.Index], sites[n] = n, {} end
	end
	for i = 0, Map.GetPlotCount() - 1 do
		local plot = Map.GetPlotByIndex(i)
		local n = plot:GetOwner() == player and kinds[plot:GetResourceType()]
		if n and sites[n] then
			local there = GameInfo.Improvements[plot:GetImprovementType()]
			if there then
				if Uses(there.ImprovementType, WORKS[n][1]) then sites[n] = nil end
			elseif plot:GetDistrictType() == -1 and Game.GetCurrentGameTurn() >= (plot:GetProperty("RATL_DUG") or -AGAIN) + AGAIN and ImprovementBuilder.CanHaveImprovement(plot, GameInfo.Improvements[WORKS[n][2]].Index, player) then
				table.insert(sites[n], plot)
			end
		end
	end
	return sites
end

local function Nearest(builders, sites)      -- the same pair on every computer of a multiplayer game: ties go to the first site and the lowest unit number
	local best, bestSite, bestDistance = nil, nil, BUILDER_RANGE + 1
	for _, site in ipairs(sites) do
		for _, unit in ipairs(builders) do
			local from = Map.GetPlot(unit:GetX(), unit:GetY())
			if from and from:GetArea():GetID() == site:GetArea():GetID() then
				local distance = Map.GetPlotDistance(from:GetIndex(), site:GetIndex())
				if distance < bestDistance or distance == bestDistance and best and site == bestSite and unit:GetID() < best:GetID() then
					best, bestSite, bestDistance = unit, site, distance
				end
			end
		end
	end
	return best, bestSite, bestDistance
end

local function Dig(player)
	local turn, wait, since = Game.GetCurrentGameTurn(), "RATL_DIG_WAIT_" .. player, "RATL_DIG_SINCE_" .. player
	if turn < (Game:GetProperty(wait) or 0) then return end
	local builders = {}
	for _, unit in Players[player]:GetUnits():Members() do
		local info = GameInfo.Units[unit:GetType()]
		if info and info.UnitType == "UNIT_BUILDER" then table.insert(builders, unit) end
	end
	if #builders == 0 then return end
	local sites, order = Sites(player), COAL_FIRST[Civ(player)] and { 2, 1, 3, 4 } or { 1, 2, 3, 4 }
	for _, n in ipairs(order) do
		local urgent = n == 2 and COAL_FIRST[Civ(player)]
		if sites[n] and (urgent or #builders > KEEP_BUILDERS) then
			local unit, site, distance = Nearest(builders, sites[n])
			if unit then
				local begun = Game:GetProperty(since) or -1
				if begun < 0 then begun = turn Game:SetProperty(since, turn) end
				if distance > 0 and turn - begun < PATIENCE then UnitManager.MoveUnit(unit, site:GetX(), site:GetY()) return end
				Game:SetProperty(since, -1)
				Game:SetProperty(wait, turn + WAIT)
				if distance > 0 then return end      -- it does not get there
				ImprovementBuilder.SetImprovementType(site, GameInfo.Improvements[WORKS[n][2]].Index, player)
				site:SetProperty("RATL_DUG", turn)
				UnitManager.Kill(unit)
				print("RATL_DIG|" .. turn .. "|" .. Civ(player) .. "|" .. WORKS[n][1]:sub(10) .. " at " .. site:GetX() .. "," .. site:GetY())
				return
			end
		end
	end
	Game:SetProperty(since, -1)
end

local function Safe(name, action)
	return function(player)
		local ok, result = pcall(action, player)
		if not ok then print("RATL_ERROR|" .. name .. "|" .. tostring(player) .. "|" .. tostring(result)) end
		return ok and result or false
	end
end
GameEvents.RATL_NeedsSubmarines.Add(Safe("submarines", Needs("RATL_NeedsSubmarines")))
GameEvents.RATL_WantsShips.Add(Safe("ships", WantsShips))

local dig = Safe("dig", Dig)
-- Not at the start of the game turn: units cannot walk yet then.
GameEvents.PlayerTurnStartComplete.Add(function(player)
	local who = Players[player]
	if not who or not who:IsMajor() or who:IsHuman() then return end
	local key, turn = "RATL_DIG_TURN_" .. player, Game.GetCurrentGameTurn()
	if (Game:GetProperty(key) or -1) >= turn then return end      -- not twice after loading a save
	Game:SetProperty(key, turn)
	dig(player)
end)
