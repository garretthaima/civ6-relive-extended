-- Relive Atlantic: eastern North America, the Atlantic and Europe on one map.
-- Europe is YnAMP's "Play Europe Again" (by Hormigas, brought to Civ 6 by Gedemon). It is loaded from the
-- installed YnAMP mod and moved east here, so none of its data is copied into this mod.
include "PlayEuropeAgain"
include "AtlanticAmerica"
include "ReliveLayout"
include "ReliveResources"

local GetEurope = GetMap
-- Europe's data is 108x98. At the full 153x98 Civ 6 crashed while loading, so the edges are trimmed:
-- 5 columns in the east (the map still reaches Baku and Kirkuk), 4 rows of Sahara and 2 of Arctic Ocean.
-- Everything below counts on the full map until Trim.
local EUROPE_WIDTH, FULL_HEIGHT, BOTTOM, HEIGHT = 103, 98, 4, 92
local SHIFT = ATLANTIC_AMERICA_WIDTH
local WIDTH = SHIFT + EUROPE_WIDTH

-- The Europe data numbers its continents by an old list, so they are named here instead.
local EUROPE_CONTINENTS = { [0] = "CONTINENT_AFRICA", [5] = "CONTINENT_ASIA" }
local AMERICA_CONTINENTS = { n = "CONTINENT_NORTH_AMERICA", a = "CONTINENT_AFRICA", e = "CONTINENT_EUROPE" }
local FIRST_WATER = 15
local JUNGLE = 2
local PLAINS, DESERT, DESERT_HILLS = 3, 6, 7

-- Relive's rubber only grows in rainforest, and neither half of the map has any. { x1, y1, x2, y2 }
local RAINFOREST = {
	{ 6, 0, 22, 8 }, { 11, 9, 16, 13 },   -- Cuba and southern Florida
	{ 128, 32, 139, 38 },                 -- the Black Sea coast of Georgia and Turkey
	{ 66, 25, 82, 28 },                   -- coastal Algeria
}
-- Tropical West Africa lies south of this map. This corner of the Sahara stands in for it.
local WEST_AFRICA = { 45, 4, 52, 10 }

-- Cuba lies on the rows that are trimmed off, so it moves 3 rows north.
local function MoveCuba(map)
	for x = 0, 30 do
		for y = 8, 3, -1 do map[x][y] = map[x][y - 3] end
	end
end

local function Trim(map)
	for x = 0, WIDTH - 1 do
		local column = {}
		for y = 0, HEIGHT - 1 do column[y] = map[x][y + BOTTOM] end
		map[x] = column
	end
	return map
end

function GetMapInitData(worldSize)
	return { Width = WIDTH, Height = HEIGHT, WrapX = false, WrapY = false }
end

function GetMap()
	local map = {}
	for x = 0, SHIFT - 1 do
		map[x] = {}
		local y = 0
		for terrain, feature, continent, ne, w, nw in string.gmatch(ATLANTIC_AMERICA[x], "(%d+),(%-?%d+),(%a),(.)(.)(.)") do
			local function River(flow) return flow == "-" and { 0, -1 } or { 1, tonumber(flow) } end
			map[x][y] = { tonumber(terrain), tonumber(feature), AMERICA_CONTINENTS[continent] or -1,
				{ River(ne), River(w), River(nw) }, { -1, 0 }, { 0, 0, 0 } }
			y = y + 1
		end
	end
	local europe = GetEurope()
	for x = 0, EUROPE_WIDTH - 1 do
		map[x + SHIFT] = europe[x]
		for y = 0, FULL_HEIGHT - 1 do
			local tile = europe[x][y]
			tile[3] = tile[1] < FIRST_WATER and (EUROPE_CONTINENTS[tile[3]] or "CONTINENT_EUROPE") or -1
		end
	end
	MoveCuba(map)
	for x = WEST_AFRICA[1], WEST_AFRICA[3] do
		for y = WEST_AFRICA[2], WEST_AFRICA[4] do
			local tile = map[x][y]
			if tile[1] == DESERT or tile[1] == DESERT_HILLS then
				tile[1] = tile[1] - DESERT + PLAINS
				tile[2] = JUNGLE
			end
		end
	end
	for _, box in ipairs(RAINFOREST) do
		for x = box[1], box[3] do
			for y = box[2], box[4] do
				local tile = map[x][y]
				-- Terrain 0 and 1 are grassland, 3 and 4 plains (flat, hills). Rainforest stands on plains.
				if (tile[1] == 0 or tile[1] == 1 or tile[1] == 3 or tile[1] == 4) and (tile[2] == -1 or tile[2] == 3) then
					tile[1] = tile[1] < 3 and tile[1] + 3 or tile[1]
					tile[2] = JUNGLE
				end
			end
		end
	end
	return Trim(map)
end

function GetNaturalWonders()
	return {
		[GameInfo.Features["FEATURE_CLIFFS_DOVER"].Index] = { X = SHIFT + 30, Y = 59 - BOTTOM },
		[GameInfo.Features["FEATURE_DEAD_SEA"].Index] = { X = SHIFT + 83, Y = 10 - BOTTOM },
		[GameInfo.Features["FEATURE_MATTERHORN"].Index] = { X = SHIFT + 39, Y = 45 - BOTTOM },
	}
end

function GenerateMap()
	print("Relive Atlantic: generating " .. WIDTH .. "x" .. HEIGHT)
	-- YnAMP remembers the rivers it numbered. After "Restart" it would think they are all done and leave the map without rivers.
	local rivers = ExposedMembers and ExposedMembers.YnAMP and ExposedMembers.YnAMP.RiverMap or {}
	for node in pairs(rivers) do rivers[node] = nil end
	GenerateImportedMap(GetMap(), GetCiv6DataToConvert(), GetNaturalWonders(), WIDTH, HEIGHT)
	-- The Nile delta flows north.
	for x = SHIFT + 71, SHIFT + 76 do
		for y = 6 - BOTTOM, 12 - BOTTOM do
			local plot = Map.GetPlot(x, y)
			if plot then MakeRiverFlowToNorth(plot) end
		end
	end
	local historical = MapConfiguration.GetValue("ReliveAtlanticResources")
	if historical ~= false and historical ~= 0 and MapConfiguration.GetValue("ResourcesPlacement") == "PLACEMENT_DEFAULT" then
		PlaceReliveResources(BOTTOM)
	end
	-- Counts for Lua.log, to show that Relive's own resources were placed.
	local west, east = {}, {}
	for i = 0, Map.GetPlotCount() - 1 do
		local plot = Map.GetPlotByIndex(i)
		local resource = plot:GetResourceType()
		local side = plot:GetX() < SHIFT and west or east
		side[resource] = (side[resource] or 0) + 1
	end
	for row in GameInfo.Resources() do
		if row.ResourceClassType == "RESOURCECLASS_STRATEGIC" then
			print("Relive Atlantic: " .. row.ResourceType .. " America " .. (west[row.Index] or 0) .. ", Europe " .. (east[row.Index] or 0))
		end
	end
	print("Relive Atlantic: done")
end
