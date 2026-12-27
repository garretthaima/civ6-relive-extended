-- Relive's own script (Suk_ResourceGenerator.lua) swaps all sea luxuries for random ones after the map is made. This puts one recorded set back:
-- { x, y, x, y, ... }, as Relive itself placed them once on this map. Runs once, when a new game starts, before the cities are placed.
local SEA = {
	RESOURCE_AMBER = { 42,24, 54,31, 54,33, 56,36, 56,39, 56,41, 58,42, 60,43, 61,59, 61,62, 63,42, 64,42, 64,59, 65,41, 66,27, 66,59, 67,51, 68,59, 69,63, 70,64, 71,52, 72,52, 75,54, 77,55, 79,55, 81,27, 81,56, 82,28, 82,31, 82,78, 84,58, 86,69, 87,66, 90,22, 92,35, 92,36, 95,30, 96,31, 98,62, 99,61, 102,61, 125,40, 129,35, 130,34 },
	RESOURCE_DYES = { 146,47 },
	RESOURCE_PEARLS = { 124,18, 147,46 },
	RESOURCE_SUK_LOBSTER = { 0,76, 2,10, 7,13, 7,85, 7,89, 8,70, 9,13, 10,8, 13,78, 15,56, 19,8, 19,30, 24,34, 29,51, 30,41, 31,53, 32,17, 32,77, 33,74, 33,78, 35,53, 36,51, 40,59, 41,0, 41,89, 54,21, 61,24, 71,25, 77,23, 81,22 },
	RESOURCE_SUK_RAYS = { 41,23, 52,87, 53,32, 61,44, 62,26, 63,58, 66,54, 67,49, 67,54, 68,41, 68,57, 68,62, 69,28, 69,48, 70,32, 70,33, 70,66, 72,64, 75,73, 76,52, 77,62, 77,76, 78,61, 80,35, 81,63, 81,76, 82,59, 82,63, 83,37, 84,62, 85,67, 85,72, 86,72, 87,31, 87,59, 87,63, 89,28, 90,21, 90,79, 91,18, 91,23, 91,63, 91,79, 92,18, 92,34, 94,25, 98,59, 103,75, 116,30, 125,39, 142,41, 143,39 },
	RESOURCE_SUK_SHARK = { 0,11, 0,75, 1,67, 1,68, 1,72, 2,47, 2,76, 3,71, 3,78, 4,10, 4,12, 4,14, 4,68, 5,13, 5,37, 5,39, 5,40, 5,48, 5,49, 5,67, 5,74, 5,78, 5,80, 6,14, 6,43, 6,50, 6,70, 6,71, 6,76, 6,77, 7,1, 7,43, 7,66, 7,87, 8,47, 8,82, 8,83, 9,4, 9,9, 9,11, 9,45, 9,64, 9,74, 9,76, 10,4, 10,67, 10,68, 10,73, 10,77, 10,86, 10,88, 10,89, 11,43, 11,63, 11,77, 11,85, 11,86, 12,4, 12,43, 12,68, 12,89, 13,42, 13,57, 13,60, 13,66, 13,70, 13,71, 13,75, 13,82, 14,60, 14,64, 15,77, 16,72, 16,77, 17,72, 18,4, 18,31, 18,78, 21,31, 22,33, 25,35, 26,35, 27,40, 28,51, 28,75, 29,41, 31,39, 32,49, 33,16, 33,17, 33,49, 34,42, 34,48, 35,42, 35,51, 36,44, 36,46, 37,55, 38,45, 38,62, 38,63, 40,2, 40,57, 40,88, 41,1, 41,4, 41,49, 41,51, 41,53, 41,54, 41,90, 42,46, 54,23, 56,24, 60,25, 65,24, 67,25, 68,25, 72,24, 73,24, 78,22, 79,22, 83,20, 84,19, 84,20 },
}

local function Fix()
	local luxury, names = {}, {}
	for row in GameInfo.Resources() do
		if row.ResourceClassType == "RESOURCECLASS_LUXURY" and row.SeaFrequency > 0 then luxury[row.Index] = true end
	end
	for i = 0, Map.GetPlotCount() - 1 do
		local plot = Map.GetPlotByIndex(i)
		if plot:IsWater() and luxury[plot:GetResourceType()] then ResourceBuilder.SetResourceType(plot, -1) end
	end
	for name in pairs(SEA) do names[#names + 1] = name end
	table.sort(names)      -- the same order on every computer
	local count = 0
	for _, name in ipairs(names) do
		for i = 1, #SEA[name], 2 do
			local plot = Map.GetPlot(SEA[name][i], SEA[name][i + 1])
			if plot:IsWater() and plot:GetResourceType() == -1 then ResourceBuilder.SetResourceType(plot, GameInfo.Resources[name].Index, 1) count = count + 1 end
		end
	end
	print("Relive Atlantic: " .. count .. " sea luxuries in their fixed places")
end

local on = MapConfiguration.GetValue("ReliveAtlanticResources")
if MapConfiguration.GetValue("MapName") == "ReliveAtlantic" and on ~= false and on ~= 0 and MapConfiguration.GetValue("ResourcesPlacement") == "PLACEMENT_DEFAULT" and next(SEA) then
	LuaEvents.NewGameInitialized.Add(function()
		local ok, err = pcall(Fix)
		if not ok then print("RATL_ERROR|sea|" .. tostring(err)) end
	end)
end
