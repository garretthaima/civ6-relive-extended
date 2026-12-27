-- Relive's own script (Suk_ResourceGenerator.lua) swaps all sea luxuries for random ones after the map is made. This puts one recorded set back:
-- { x, y, x, y, ... }, as Relive itself placed them once on this map. Runs once, when a new game starts, before the cities are placed.
local SEA = {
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
