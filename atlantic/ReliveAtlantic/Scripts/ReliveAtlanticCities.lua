-- "Historical starting cities": each country below starts with these cities, their districts and one settler instead of three. After that the game is open.
-- Countries that are not listed here or in SAME start as usual. { x, y, people, name }, capital first and on the country's own start.
local CITIES = {
	CIVILIZATION_AMERICA = { { 17, 31, 5, "Washington" }, { 21, 35, 9, "New York" }, { 6, 36, 7, "Chicago" }, { 14, 34, 5, "Pittsburgh" }, { 10, 38, 4, "Detroit" } },
	CIVILIZATION_GERMANY = { { 92, 54, 9, "Berlin" }, { 88, 57, 6, "Hamburg" }, { 89, 45, 5, "Munich" } },
	CIVILIZATION_ROME = { { 89, 30, 5, "Rome" }, { 86, 40, 4, "Milan" }, { 92, 26, 5, "Naples" } },
	CIVILIZATION_RWW_AUSTRIA_HUNGARY = { { 95, 42, 7, "Vienna" }, { 100, 40, 6, "Budapest" }, { 92, 37, 4, "Trieste" } },
	CIVILIZATION_OTTOMAN = { { 114, 28, 7, "Constantinople" }, { 111, 21, 4, "Smyrna" }, { 129, 11, 2, "Damascus" } },
	CIVILIZATION_ENGLAND = { { 75, 57, 9, "London" }, { 72, 61, 5, "Liverpool" }, { 117, 6, 3, "Alexandria" } },
	CIVILIZATION_FRANCE = { { 79, 48, 8, "Paris" }, { 78, 36, 4, "Marseille" }, { 69, 23, 3, "Algiers" } },
	CIVILIZATION_RUSSIA = { { 110, 67, 7, "St. Petersburg" }, { 123, 58, 6, "Moscow" }, { 117, 40, 4, "Odessa" } },
	CIVILIZATION_SPAIN = { { 63, 34, 5, "Madrid" }, { 67, 31, 4, "Valencia" } },
	CIVILIZATION_NORWAY = { { 92, 69, 4, "Kristiania" }, { 87, 70, 4, "Bergen" } },
	CIVILIZATION_RWW_POLAND = { { 104, 50, 7, "Warsaw" }, { 101, 46, 4, "Krakow" } },
	CIVILIZATION_RWW_FINLAND = { { 106, 71, 5, "Helsinki" }, { 107, 78, 3, "Oulu" } },
}
-- To Relive these are different countries, one for each leader. They share one list of cities: the first of them that is in the game gets it,
-- except a city where another of them starts, which goes to that one (Moscow to the USSR if Russia plays too, Valencia to Republican Spain).
-- Their start may lie away from the capital; it is always in or next to land of their own, so the settler simply begins there.
local SAME = {
	{ "CIVILIZATION_SPAIN", "CIVILIZATION_RWW_SPAIN_REPUBLIC", "CIVILIZATION_RWW_NATIONALIST_SPAIN" },
	{ "CIVILIZATION_FRANCE", "CIVILIZATION_RWW_VICHY_FRANCE", "CIVILIZATION_RWW_FREE_FRANCE" },
	{ "CIVILIZATION_RUSSIA", "CIVILIZATION_RWW_USSR" },
}
-- Buildings only imperial Russia may own, and what the USSR gets instead (false: nothing).
local INSTEAD = { CIVILIZATION_RWW_USSR = { BUILDING_RWW_ART_INSTITUTE = "BUILDING_MUSEUM_ART", BUILDING_RWW_REGIMENT_CHURCH = false } }
-- What stands in those cities already: { district, site, buildings, toward = the real place to lean to }, or { wonder, site }.
-- Every city also gets a sewer, a water mill if it is on a river, and every capital gets walls.
local WORKS = { "BUILDING_WORKSHOP", "BUILDING_FACTORY" }
local LIBRARY, LIGHTHOUSE, MARKET, MUSEUM, BARRACKS = { "BUILDING_LIBRARY" }, { "BUILDING_LIGHTHOUSE" }, { "BUILDING_MARKET" }, { "BUILDING_MUSEUM_ART" }, { "BUILDING_BARRACKS" }
local KITS = {
	["Washington"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS, toward = { 13, 37 } }, { "DISTRICT_ENCAMPMENT", "any", { "BUILDING_RWW_QUONSET" } } },      -- towards the coal and iron
	["New York"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_HARBOR", "port", LIGHTHOUSE }, { "BUILDING_STATUE_LIBERTY", "bay" } },
	["Chicago"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", { "BUILDING_WORKSHOP" } } },
	["Pittsburgh"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", { "BUILDING_WORKSHOP" } } },
	["Detroit"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", { "BUILDING_WORKSHOP" } } },
	["Berlin"] = { { "DISTRICT_HANSA", "industry", WORKS } },
	["Hamburg"] = { { "DISTRICT_HANSA", "ruhr", {}, toward = { 85, 52 } }, { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },      -- the Ruhr; the works there are for the player to build
	["Munich"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "BUILDING_NEUSCHWANSTEIN", "alps" } },
	["Rome"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS }, { "DISTRICT_THEATER", "town", MUSEUM } },
	["Milan"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY } },
	["Naples"] = { { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },
	["Vienna"] = { { "DISTRICT_IMPERIAL_COUNCIL", "town", {} }, { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS }, { "DISTRICT_ENCAMPMENT", "any", { "BUILDING_RWW_ARSENAL" } } },
	["Budapest"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", { "BUILDING_WORKSHOP" } }, { "BUILDING_ORSZAGHAZ", "river" } },
	["Trieste"] = { { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },
	["Constantinople"] = { { "DISTRICT_COMMERCIAL_HUB", "trade", { "BUILDING_MARKET", "BUILDING_GRAND_BAZAAR" } }, { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS } },
	["Smyrna"] = { { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },
	["London"] = { { "DISTRICT_COMMERCIAL_HUB", "trade", MARKET }, { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "BUILDING_BIG_BEN", "river" }, { "BUILDING_RWW_UNDER", "centre" } },
	["Liverpool"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS, toward = { 74, 61 } }, { "DISTRICT_ROYAL_NAVY_DOCKYARD", "port", LIGHTHOUSE }, { "DISTRICT_CAMPUS", "campus", LIBRARY } },      -- Manchester
	["Alexandria"] = { { "DISTRICT_ROYAL_NAVY_DOCKYARD", "port", LIGHTHOUSE } },
	["Paris"] = { { "BUILDING_EIFFEL_TOWER", "flat" }, { "DISTRICT_COMMERCIAL_HUB", "trade", MARKET }, { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_THEATER", "town", MUSEUM } },
	["Marseille"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS }, { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },
	["Algiers"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY } },
	["St. Petersburg"] = { { "BUILDING_HERMITAGE", "river" }, { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS }, { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_THEATER", "town", { "BUILDING_RWW_ART_INSTITUTE" } }, { "BUILDING_RWW_REGIMENT_CHURCH", "centre" } },
	["Moscow"] = { { "DISTRICT_COMMERCIAL_HUB", "trade", MARKET }, { "DISTRICT_CAMPUS", "campus", LIBRARY } },
	["Odessa"] = { { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },
	["Madrid"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS }, { "DISTRICT_ENTERTAINMENT_COMPLEX", "any", { "BUILDING_RWW_BULL_RING" } } },
	["Valencia"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },
	["Kristiania"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS } },
	["Bergen"] = { { "DISTRICT_HARBOR", "port", LIGHTHOUSE }, { "DISTRICT_ENCAMPMENT", "any", BARRACKS } },
	["Warsaw"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS }, { "DISTRICT_ENCAMPMENT", "any", BARRACKS } },
	["Krakow"] = { { "DISTRICT_INDUSTRIAL_ZONE", "industry", { "BUILDING_WORKSHOP" }, toward = { 97, 47 } } },      -- Silesia
	["Helsinki"] = { { "DISTRICT_CAMPUS", "campus", LIBRARY }, { "DISTRICT_INDUSTRIAL_ZONE", "industry", WORKS } },
	["Oulu"] = { { "DISTRICT_HARBOR", "port", LIGHTHOUSE } },
}
local GOLD, GOLD_NO_WONDER = 100, 300      -- on top of the usual gold; the second for countries that start without a wonder
local KEEP_SETTLERS, FULL_START = 1, 3      -- one settler, or more for a country with a single city, so that nobody starts with fewer than three cities and settlers together
local MIN_DISTANCE = GlobalParameters.CITY_MIN_RANGE + 1
local SETTLER = GameInfo.Units["UNIT_SETTLER"].Index
local NAMES = {}

local function Civ(id) return PlayerConfigurations[id]:GetCivilizationTypeName() end
local function Family(id)      -- the name its list of cities goes by, and its turn to get it
	for _, group in ipairs(SAME) do
		for turn, civ in ipairs(group) do if civ == Civ(id) then return group[1], turn end end
	end
	return Civ(id), 1
end
local function TooClose(plot, x, y) return plot ~= nil and Map.GetPlotDistance(plot:GetX(), plot:GetY(), x, y) < MIN_DISTANCE end

local function Units(player, settlersOnly)      -- a list first: removing units while walking through them is not safe
	local list = {}
	for _, unit in player:GetUnits():Members() do
		if not settlersOnly or unit:GetType() == SETTLER then table.insert(list, unit) end
	end
	return list
end

-- City-states that would start on top of one of the cities leave the game, so nobody has to untick them in the setup.
local function ClearCityStates(planned)
	for _, id in ipairs(PlayerManager.GetAliveMinorIDs()) do
		local player = Players[id]
		if player:GetCities():GetCount() == 0 then
			local at, units, hit = player:GetStartingPlot(), Units(player), nil
			for _, c in ipairs(planned) do
				if TooClose(at, c[1], c[2]) then hit = c[4] end
				for _, u in ipairs(units) do
					if u:GetType() == SETTLER and TooClose(Map.GetPlot(u:GetX(), u:GetY()), c[1], c[2]) then hit = c[4] end
				end
			end
			if hit and #units > 0 then
				for _, u in ipairs(units) do UnitManager.Kill(u) end
				print("RATL_CITY|city-state left out|" .. Civ(id) .. "|makes room for " .. hit)
			end
		end
	end
end

local function Place(player, c)
	local plot = Map.GetPlot(c[1], c[2])
	local feature = plot:GetFeatureType()
	if feature ~= -1 and not plot:IsNaturalWonder() then TerrainBuilder.SetFeatureType(plot, -1) end      -- a wood can make Create fail
	NAMES[plot:GetIndex()] = { player:GetID(), c[4] }
	local city = player:GetCities():Create(c[1], c[2])
	if not city then return false end
	city:SetName(c[4])
	if c[3] > city:GetPopulation() then city:ChangePopulation(c[3] - city:GetPopulation()) end
	return true
end

-- Districts, wonders and buildings ---------------------------------------------------------------------------------------------
local CENTRES, TODO = {}, {}      -- all placed cities; what is still missing in them

local function Around(x, y, range)      -- always in the same order, so that both computers of a multiplayer game agree
	local list = {}
	for py = y - range, y + range do for px = x - range - 1, x + range + 1 do
		local plot = Map.GetPlot(px, py)
		if plot and Map.GetPlotDistance(x, y, px, py) <= range and not (px == x and py == y) then table.insert(list, plot) end
	end end
	return list
end

local function Resource(plot) return GameInfo.Resources[plot:GetResourceType()] end
local function Feature(plot) local f = GameInfo.Features[plot:GetFeatureType()] return f and f.FeatureType or "" end
local function Shore(plot) return plot:IsWater() and not plot:IsLake() and GameInfo.Terrains[plot:GetTerrainType()].TerrainType == "TERRAIN_COAST" end

local function Free(plot, id, x, y)
	if (plot:GetOwner() ~= -1 and plot:GetOwner() ~= id) or plot:IsMountain() or plot:IsNaturalWonder() or plot:IsCity() then return false end
	if plot:GetDistrictType() ~= -1 or (plot.GetWonderType and plot:GetWonderType() ~= -1) or plot:GetResourceType() ~= -1 or Feature(plot):find("FLOODPLAINS") then return false end
	local d = Map.GetPlotDistance(x, y, plot:GetX(), plot:GetY())
	for _, c in ipairs(CENTRES) do if Map.GetPlotDistance(c[1], c[2], plot:GetX(), plot:GetY()) < d then return false end end
	return true
end

-- How good a tile is for something, by Relive's own bonuses for neighbouring tiles. nil: not possible there.
local function Worth(plot, site, german)
	local n = { mountain = 0, nature = 0, jungle = 0, strategic = 0, any = 0, sea = 0, district = 0, centre = 0, harbor = 0, hub = 0, land = 0, river = 0 }
	for _, p in ipairs(Around(plot:GetX(), plot:GetY(), 1)) do
		local r, f, d = Resource(p), Feature(p), GameInfo.Districts[p:GetDistrictType()]
		if p:IsMountain() then n.mountain = n.mountain + 1 end
		if f == "FEATURE_REEF" or f == "FEATURE_GEOTHERMAL_FISSURE" or f == "FEATURE_PAMUKKALE" then n.nature = n.nature + 1 end
		if f == "FEATURE_JUNGLE" then n.jungle = n.jungle + 1 end
		if r then
			n.any = n.any + 1
			if r.ResourceClassType == "RESOURCECLASS_STRATEGIC" then n.strategic = n.strategic + 1 end
			if p:IsWater() then n.sea = n.sea + 1 end
		end
		if d or p:IsCity() then n.district = n.district + 1 end
		if p:IsCity() then n.centre = 1 end
		if d and (d.DistrictType == "DISTRICT_HARBOR" or d.DistrictType == "DISTRICT_ROYAL_NAVY_DOCKYARD") then n.harbor = n.harbor + 1 end
		if d and d.DistrictType == "DISTRICT_COMMERCIAL_HUB" then n.hub = 1 end
		if not p:IsWater() then n.land = n.land + 1 end
		if not p:IsWater() and not p:IsMountain() and p:IsRiver() and p:GetResourceType() == -1 then n.river = n.river + 1 end
	end
	local near = n.district * 0.5
	if site == "port" then return Shore(plot) and n.land > 0 and n.centre * 2 + n.sea * 2 + near or nil end
	if site == "bay" then return Shore(plot) and n.land > 0 and n.harbor * 3 or nil end
	if plot:IsWater() then return nil end
	if site == "campus" then return n.mountain + n.nature * 2 + math.floor(n.jungle / 2) + near end
	if site == "industry" then return (german and n.any or n.strategic) + near end
	if site == "ruhr" then return n.river > 0 and n.any + near + math.min(n.river, 2) * 0.2 or nil end      -- Ruhr Valley needs a river tile beside it
	if site == "trade" then return (plot:IsRiver() and 2 or 0) + n.centre * 2 + n.harbor * 2 + near end
	if site == "town" then return n.centre * 2 + near end
	if site == "river" then return plot:IsRiver() and n.hub * 2 - n.any * 0.2 or nil end
	if site == "alps" then return plot:IsHills() and n.mountain > 0 and n.mountain * 0.1 or nil end
	if site == "flat" then return not plot:IsHills() and n.centre == 1 and 0 or nil end
	return -n.any * 0.2 - n.mountain * 0.2      -- "any": leave the good tiles for something else
end

local function Sites(id, x, y, item)
	local list = {}
	for _, plot in ipairs(Around(x, y, 3)) do
		local worth = Free(plot, id, x, y) and Worth(plot, item[2], Civ(id) == "CIVILIZATION_GERMANY")
		if worth then
			worth = worth - 0.6 * (Map.GetPlotDistance(x, y, plot:GetX(), plot:GetY()) - 1)
			if item.toward then worth = worth - 0.15 * Map.GetPlotDistance(item.toward[1], item.toward[2], plot:GetX(), plot:GetY()) end
			table.insert(list, { plot, worth, #list })
		end
	end
	table.sort(list, function(a, b) if a[2] ~= b[2] then return a[2] > b[2] end return a[3] < b[3] end)
	return list
end

local function Claim(plot, city)      -- the tile, and what lies between it and the city
	local x, y = city:GetX(), city:GetY()
	while plot and Map.GetPlotDistance(x, y, plot:GetX(), plot:GetY()) > 0 do
		if plot:GetOwner() == -1 then WorldBuilder.CityManager():SetPlotOwner(plot:GetX(), plot:GetY(), city:GetOwner(), city:GetID()) end
		local d, step = Map.GetPlotDistance(x, y, plot:GetX(), plot:GetY()), nil
		for _, p in ipairs(Around(plot:GetX(), plot:GetY(), 1)) do
			if Map.GetPlotDistance(x, y, p:GetX(), p:GetY()) < d and (p:GetOwner() == -1 or p:GetOwner() == city:GetOwner()) and (not step or p:GetOwner() == city:GetOwner()) then step = p end
		end
		plot = step
	end
end

local function Clear(plot)
	local f = Feature(plot)
	-- Kelp and tribal villages stand at random and keep a district out, so they go too: the same tile then works in every game.
	if f == "FEATURE_FOREST" or f == "FEATURE_JUNGLE" or f == "FEATURE_MARSH" or f == "FEATURE_SUK_KELP" then TerrainBuilder.SetFeatureType(plot, -1) end
	local i = GameInfo.Improvements[plot:GetImprovementType()]
	if i and i.ImprovementType == "IMPROVEMENT_GOODY_HUT" then ImprovementBuilder.SetImprovementType(plot, -1, -1) end
end

local function Build(city, building, plot)
	local row = GameInfo.Buildings[building]
	if not row then return false end
	if city:GetBuildings():HasBuilding(row.Index) then return true end
	pcall(function() city:GetBuildQueue():CreateIncompleteBuilding(row.Index, plot:GetIndex(), 100) end)
	if not city:GetBuildings():HasBuilding(row.Index) then pcall(function() WorldBuilder.CityManager():CreateBuilding(city, row.Index, 100, plot:GetIndex()) end) end
	return city:GetBuildings():HasBuilding(row.Index)
end

local function District(city, id, item)
	local row = GameInfo.Districts[item[1]]
	if not row then return nil end
	for _, plot in ipairs(Around(city:GetX(), city:GetY(), 3)) do      -- already there from the first try
		if plot:GetDistrictType() == row.Index and plot:GetOwner() == id then
			local nearest = true
			for _, c in ipairs(CENTRES) do
				if Map.GetPlotDistance(c[1], c[2], plot:GetX(), plot:GetY()) < Map.GetPlotDistance(city:GetX(), city:GetY(), plot:GetX(), plot:GetY()) then nearest = false end
			end
			if nearest then return plot end
		end
	end
	for i, s in ipairs(Sites(id, city:GetX(), city:GetY(), item)) do
		if i > 8 then break end
		local plot = s[1]
		Claim(plot, city) Clear(plot)
		pcall(function() WorldBuilder.CityManager():CreateDistrict(city, row.Index, 100, plot:GetIndex()) end)
		if plot:GetDistrictType() ~= row.Index then pcall(function() city:GetBuildQueue():CreateIncompleteDistrict(row.Index, plot:GetIndex(), 100) end) end
		if plot:GetDistrictType() == row.Index then return plot end
	end
end

local function Finish(id, c, last)      -- true when nothing is missing any more
	local city = CityManager.GetCityAt(c[1], c[2])
	if not city or city:GetOwner() ~= id then return true end
	local here, done, missing, instead = Map.GetPlot(c[1], c[2]), {}, {}, INSTEAD[Civ(id)] or {}
	local function Own(b) if instead[b] == nil then return b end return instead[b] end
	local function Note(ok, what) table.insert(ok and done or missing, what) end
	for _, item in ipairs(KITS[c[4]] or {}) do
		if item[1]:find("^DISTRICT_") then
			local plot = District(city, id, item)
			Note(plot, item[1]:sub(10) .. (plot and "@" .. plot:GetX() .. ":" .. plot:GetY() or ""))
			if plot then for _, b in ipairs(item[3]) do b = Own(b) if b then Note(Build(city, b, plot), b:sub(10)) end end end
		elseif item[2] == "centre" then local b = Own(item[1]) if b then Note(Build(city, b, here), b:sub(10)) end
		else
			local ok, row = false, GameInfo.Buildings[item[1]]
			if row and city:GetBuildings():HasBuilding(row.Index) then ok = true
			else for i, s in ipairs(Sites(id, c[1], c[2], item)) do
				if i > 8 or ok then break end
				Claim(s[1], city) Clear(s[1])
				ok = Build(city, item[1], s[1])
			end end
			Note(ok, item[1]:sub(10))
		end
	end
	Note(Build(city, "BUILDING_SEWER", here), "SEWER")
	if here:IsRiver() then Note(Build(city, "BUILDING_WATER_MILL", here), "WATER_MILL") end
	if c.capital then Note(Build(city, "BUILDING_WALLS", here), "WALLS") end
	print("RATL_BUILD|" .. c[4] .. "|" .. table.concat(done, " ") .. "|missing " .. table.concat(missing, " "))
	if last and #missing > 0 then print("RATL_ERROR|buildings|" .. c[4] .. " lacks " .. table.concat(missing, " ")) end
	return #missing == 0
end

local function FinishAll(last)
	local rest = {}
	for _, t in ipairs(TODO) do
		local ok, result = pcall(Finish, t[1], t[2], last)
		if not ok then print("RATL_ERROR|buildings|" .. t[2][4] .. "|" .. tostring(result)) end
		if not (ok and result) then table.insert(rest, t) end
	end
	TODO = rest
end

local function Start()
	local majors, planned, holder, best = PlayerManager.GetAliveMajorIDs(), {}, {}, {}
	for _, id in ipairs(majors) do
		local name, turn = Family(id)
		if not best[name] or turn < best[name] then holder[name], best[name] = id, turn end
	end
	for _, id in ipairs(majors) do
		local name = Family(id)
		for _, c in ipairs(holder[name] == id and CITIES[name] or {}) do
			local free, owner = true, id
			for _, other in ipairs(majors) do      -- another country in the game that starts here (Hungary at Budapest, for example) keeps its place
				if other ~= id and TooClose(Players[other]:GetStartingPlot(), c[1], c[2]) then
					if Family(other) == name then owner = other
					else free = false; print("RATL_CITY|skipped|" .. c[4] .. "|" .. Civ(other) .. " starts there") end
				end
			end
			if free then table.insert(planned, { c[1], c[2], c[3], c[4], owner }) end
		end
	end
	ClearCityStates(planned)
	local placed, capital, wonder = {}, {}, {}
	for _, c in ipairs(planned) do
		local id = c[5]
		if capital[id] ~= false then      -- without its capital a country keeps its settlers and starts as usual
			local ok = Place(Players[id], c)
			c.capital = capital[id] == nil
			if c.capital then capital[id] = ok end
			if ok then
				placed[id] = (placed[id] or 0) + 1
				table.insert(CENTRES, c) table.insert(TODO, { id, c })
				for _, item in ipairs(KITS[c[4]] or {}) do if item[1]:find("^BUILDING_") and item[2] ~= "centre" then wonder[id] = true end end
			else print("RATL_ERROR|cities|could not place " .. c[4]) end
		end
	end
	for _, id in ipairs(majors) do
		if placed[id] then
			local settlers, keep = Units(Players[id], true), math.max(KEEP_SETTLERS, FULL_START - placed[id])
			for i = keep + 1, #settlers do UnitManager.Kill(settlers[i]) end
			print("RATL_CITY|" .. Civ(id) .. "|" .. placed[id] .. " cities|" .. math.min(#settlers, keep) .. " settlers")
			Players[id]:GetTreasury():ChangeGoldBalance(wonder[id] and GOLD or GOLD_NO_WONDER)
		end
	end
	FinishAll(false)
end

-- YnAMP renames new cities a moment later, so the name is set once more after that. Later renaming by a player is left alone.
local function OnCityInitialized(owner, cityID, x, y)
	local plot = Map.GetPlot(x, y)
	local name = plot and NAMES[plot:GetIndex()]
	if name and name[1] == owner then
		NAMES[plot:GetIndex()] = nil
		local city = CityManager.GetCity(owner, cityID)
		if city then city:SetName(name[2]) end
	end
end

local on = GameConfiguration.GetValue("RELIVE_ATLANTIC_CITIES")
if MapConfiguration.GetValue("MapName") == "ReliveAtlantic" and on ~= false and on ~= 0 then
	LuaEvents.NewGameInitialized.Add(function()
		local ok, err = pcall(Start)
		if not ok then print("RATL_ERROR|cities|" .. tostring(err)) end
	end)
	Events.CityInitialized.Add(OnCityInitialized)
	-- Anything the game did not accept while it was still starting is tried once more on the first turn.
	GameEvents.OnGameTurnStarted.Add(function() if #TODO > 0 then FinishAll(true) TODO = {} end end)
end
