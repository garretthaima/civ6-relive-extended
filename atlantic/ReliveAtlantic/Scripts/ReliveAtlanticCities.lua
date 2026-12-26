-- "Historical starting cities": each country below starts with these cities on turn 1 and one settler instead of three. After that the game is open.
-- Countries that are not listed start as usual. { x, y, people, name }, capital first and on the country's own start.
local CITIES = {
	CIVILIZATION_AMERICA = { { 17, 31, 5, "Washington" }, { 21, 35, 9, "New York" }, { 6, 36, 7, "Chicago" } },
	CIVILIZATION_GERMANY = { { 92, 54, 9, "Berlin" }, { 88, 57, 6, "Hamburg" }, { 89, 45, 5, "Munich" } },
	CIVILIZATION_ROME = { { 89, 30, 5, "Rome" }, { 86, 40, 5, "Milan" }, { 92, 26, 5, "Naples" } },
	CIVILIZATION_RWW_AUSTRIA_HUNGARY = { { 95, 42, 7, "Vienna" }, { 100, 40, 6, "Budapest" }, { 92, 37, 4, "Trieste" } },
	CIVILIZATION_OTTOMAN = { { 114, 28, 7, "Constantinople" }, { 111, 21, 4, "Smyrna" }, { 129, 11, 2, "Damascus" } },
	CIVILIZATION_ENGLAND = { { 75, 57, 9, "London" }, { 72, 61, 5, "Liverpool" }, { 117, 6, 3, "Alexandria" } },
	CIVILIZATION_FRANCE = { { 79, 48, 8, "Paris" }, { 78, 36, 4, "Marseille" }, { 69, 23, 3, "Algiers" } },
	CIVILIZATION_RUSSIA = { { 110, 67, 7, "St. Petersburg" }, { 123, 58, 6, "Moscow" }, { 117, 40, 4, "Odessa" } },
	CIVILIZATION_SPAIN = { { 63, 34, 5, "Madrid" }, { 67, 31, 4, "Valencia" } },
	CIVILIZATION_NORWAY = { { 92, 69, 4, "Kristiania" }, { 87, 70, 3, "Bergen" } },
}
local KEEP_SETTLERS = 1
local MIN_DISTANCE = GlobalParameters.CITY_MIN_RANGE + 1
local SETTLER = GameInfo.Units["UNIT_SETTLER"].Index
local NAMES = {}

local function Civ(id) return PlayerConfigurations[id]:GetCivilizationTypeName() end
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

local function Start()
	local majors, planned = PlayerManager.GetAliveMajorIDs(), {}
	for _, id in ipairs(majors) do
		for _, c in ipairs(CITIES[Civ(id)] or {}) do
			local free = true
			for _, other in ipairs(majors) do      -- another country in the game that starts here (Hungary at Budapest, for example) keeps its place
				if other ~= id and TooClose(Players[other]:GetStartingPlot(), c[1], c[2]) then
					free = false; print("RATL_CITY|skipped|" .. c[4] .. "|" .. Civ(other) .. " starts there")
				end
			end
			if free then table.insert(planned, { c[1], c[2], c[3], c[4], id }) end
		end
	end
	ClearCityStates(planned)
	local placed, capital = {}, {}
	for _, c in ipairs(planned) do
		local id = c[5]
		if capital[id] ~= false then      -- without its capital a country keeps its settlers and starts as usual
			local ok = Place(Players[id], c)
			if capital[id] == nil then capital[id] = ok end
			if ok then placed[id] = (placed[id] or 0) + 1 else print("RATL_ERROR|cities|could not place " .. c[4]) end
		end
	end
	for _, id in ipairs(majors) do
		if placed[id] then
			local settlers = Units(Players[id], true)
			for i = KEEP_SETTLERS + 1, #settlers do UnitManager.Kill(settlers[i]) end
			print("RATL_CITY|" .. Civ(id) .. "|" .. placed[id] .. " cities|" .. math.min(#settlers, KEEP_SETTLERS) .. " settlers")
		end
	end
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
end
