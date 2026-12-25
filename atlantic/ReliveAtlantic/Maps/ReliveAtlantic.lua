-- Relive Atlantic: eastern North America, the Atlantic and Europe on one map.
-- Europe is YnAMP's "Play Europe Again" (by Hormigas, brought to Civ 6 by Gedemon). It is loaded from the
-- installed YnAMP mod and moved east here, so none of its data is copied into this mod.
include "PlayEuropeAgain"
include "AtlanticAmerica"

local GetEurope = GetMap
local EUROPE_WIDTH, HEIGHT = 108, 98
local SHIFT = ATLANTIC_AMERICA_WIDTH
local WIDTH = SHIFT + EUROPE_WIDTH

-- The Europe data numbers its continents by an old list, so they are named here instead.
local EUROPE_CONTINENTS = { [0] = "CONTINENT_AFRICA", [5] = "CONTINENT_ASIA" }
local AMERICA_CONTINENTS = { n = "CONTINENT_NORTH_AMERICA", a = "CONTINENT_AFRICA", e = "CONTINENT_EUROPE" }
local FIRST_WATER = 15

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
		for y = 0, HEIGHT - 1 do
			local tile = europe[x][y]
			tile[3] = tile[1] < FIRST_WATER and (EUROPE_CONTINENTS[tile[3]] or "CONTINENT_EUROPE") or -1
		end
	end
	return map
end

function GetNaturalWonders()
	return {
		[GameInfo.Features["FEATURE_CLIFFS_DOVER"].Index] = { X = SHIFT + 30, Y = 59 },
		[GameInfo.Features["FEATURE_DEAD_SEA"].Index] = { X = SHIFT + 83, Y = 10 },
	}
end

function GenerateMap()
	print("Relive Atlantic: generating " .. WIDTH .. "x" .. HEIGHT)
	GenerateImportedMap(GetMap(), GetCiv6DataToConvert(), GetNaturalWonders(), WIDTH, HEIGHT)
	-- The Nile delta flows north.
	for x = SHIFT + 71, SHIFT + 76 do
		for y = 6, 12 do
			local plot = Map.GetPlot(x, y)
			if plot then MakeRiverFlowToNorth(plot) end
		end
	end
	print("Relive Atlantic: done")
end
