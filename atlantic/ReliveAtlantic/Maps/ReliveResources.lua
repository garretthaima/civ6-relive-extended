-- Relive's strategic resources at their real sites, about 1910 to 1945.
-- X and Y count on the full 153x98 map, before its edges are trimmed. Each one goes on the nearest suitable tile.
local SITES = {
	RESOURCE_COAL = {
		{14,36},{13,33},{17,39},{12,37},     -- Appalachians
		{6,26},{4,37},{32,46},               -- Alabama, Illinois, Nova Scotia
		{70,62},{75,69},{74,66},{72,72},     -- South Wales, Newcastle, Yorkshire, Scotland
		{80,56},{82,55},                     -- northern France, Belgium
		{85,56},{86,57},{84,53},{91,55},     -- Ruhr, Saar, Saxony
		{97,51},{98,51},{94,51},             -- Silesia, Bohemia
		{126,49},{128,49},{127,50},          -- Donbas
		{62,44},{119,32},{123,58},           -- Asturias, Zonguldak, Tula
		{145,65},{142,91},                   -- Urals, Pechora
	},
	RESOURCE_IRON = {
		{2,53},{6,49},{7,25},{21,45},{40,54},     -- Lake Superior, Michigan, Alabama, Adirondacks, Newfoundland
		{74,64},{75,68},                          -- Northamptonshire, Cleveland
		{82,53},{83,53},{74,54},{66,43},          -- Lorraine, Normandy, Bilbao
		{86,55},{89,58},{93,45},                  -- Siegerland, Salzgitter, Styria
		{102,89},{102,87},{97,75},{109,93},       -- Kiruna, Gallivare, Bergslagen, Kirkenes
		{121,46},{122,47},{124,41},{146,57},      -- Kryvyi Rih, Kerch, Magnitogorsk
		{80,22},{130,28},                         -- Ouenza, Divrigi
	},
	RESOURCE_OIL = {
		{15,41},{11,39},{12,43},{5,36},           -- Pennsylvania, Ohio, Ontario, Illinois
		{2,20},{1,22},{3,18},{1,26},              -- Louisiana, Arkansas
		{109,40},{110,40},{108,40},               -- Ploiesti
		{146,37},{145,37},{146,38},{145,38},      -- Baku
		{138,42},{137,42},{130,42},               -- Grozny, Maikop
		{145,20},{144,21},                        -- Kirkuk
		{105,49},{95,47},{95,43},{99,32},         -- Galicia, Zistersdorf, Nagykanizsa, Devoll
		{88,59},{144,59},{75,64},                 -- Hannover, Ishimbay, Eakring
	},
	RESOURCE_ALUMINUM = {
		{1,27},{2,26},{10,24},                    -- Arkansas, Georgia
		{80,41},{79,42},{75,41},                  -- Provence, Herault
		{97,44},{98,45},{97,37},{98,36},          -- Hungary, Yugoslavia
		{94,32},{93,40},{103,26},                 -- Gargano, Istria, Parnassus
		{114,69},{146,63},                        -- Tikhvin, Urals
		{69,70},{87,54},                          -- Antrim, Vogelsberg
	},
	RESOURCE_CHROMIUM = {
		{132,27},{133,26},{116,23},{116,29},      -- Guleman, Fethiye, Bursa
		{102,33},{101,31},{103,28},               -- Macedonia, Albania, Thessaly
		{18,37},{24,47},{146,69},{147,55},        -- Pennsylvania and Maryland, Quebec, Urals, Khromtau
	},
	RESOURCE_TUNGSTEN = {
		{57,39},{58,40},{58,41},{60,44},{61,43},  -- Portugal, Galicia
		{68,59},{91,54},{74,46},                  -- Cornwall, Ore Mountains, Massif Central
		{15,30},{28,49},{134,41},                 -- North Carolina, New Brunswick, Tyrnyauz
	},
	RESOURCE_URANIUM = {
		{92,53},{17,47},{58,42},{105,36},         -- Jachymov, Ontario, Urgeirica, Bukhovo
	},
	RESOURCE_NITER = {
		{10,33},{8,30},{15,34},                   -- Kentucky, Tennessee, Virginia
		{90,57},{83,50},{91,74},{73,39},          -- Stassfurt, Alsace, Rjukan, Catalonia
		{54,22},{81,20},{120,12},                 -- Moroccan and Tunisian phosphates, Egypt
		{146,71},{126,50},{74,68},                -- Solikamsk, Horlivka, Billingham
	},
	-- Real rubber came from outside this map. These stand in for overseas colonies and home-grown attempts.
	RESOURCE_RUBBER = {
		{10,5},{14,5},{18,4},{12,13},             -- Caribbean, Florida
		{47,6},{49,6},{51,7},{48,9},{50,9},       -- West Africa
		{70,26},{77,26},                          -- Algeria
		{131,38},{135,35},                        -- Black Sea coast
	},
}
-- Every major country gets one of each of these near home.
local HOME = { "RESOURCE_COAL", "RESOURCE_IRON", "RESOURCE_HORSES", "RESOURCE_NITER" }
local HOME_RANGE, SITE_RANGE = 5, 4

-- Tribal villages stand at random. Relive's colony script fails on a resource under one, so the village goes.
local function Put(plot, index)
	if plot:GetImprovementType() ~= -1 then ImprovementBuilder.SetImprovementType(plot, -1, -1) end
	ResourceBuilder.SetResourceType(plot, index, 1)
end

local function Nearest(x, y, range, resource, starts)
	local center, best, bestScore = Map.GetPlot(x, y), nil, nil
	for dy = -range, range do
		for dx = -range, range do
			local plot = Map.GetPlot(x + dx, y + dy)
			if plot and not starts[plot:GetIndex()] and plot:GetResourceCount() == 0
				and not plot:IsWater() and not plot:IsMountain() and not plot:IsNaturalWonder() then
				local distance = Map.GetPlotDistance(center:GetIndex(), plot:GetIndex())
				-- A tile where the resource does not normally occur counts as two tiles further away.
				local score = distance + (ResourceBuilder.CanHaveResource(plot, resource) and 0 or 2)
				if distance <= range and (not best or score < bestScore) then best, bestScore = plot, score end
			end
		end
	end
	return best
end

function PlaceReliveResources(bottom)
	local starts, names = {}, {}
	for i = 0, Map.GetPlotCount() - 1 do
		local plot = Map.GetPlotByIndex(i)
		if plot:GetResourceType() ~= -1 then ResourceBuilder.SetResourceType(plot, -1) end
	end
	local majors = PlayerManager.GetAliveMajorIDs()
	for _, id in ipairs(PlayerManager.GetAliveIDs()) do
		local plot = Players[id]:GetStartingPlot()
		if plot then starts[plot:GetIndex()] = true end
	end
	-- Sorted, so every computer in a multiplayer game does the same thing in the same order.
	-- Luxuries, food, horses and the like first: the same places in every game (ReliveLayout.lua).
	for name in pairs(RELIVE_LAYOUT) do names[#names + 1] = name end
	table.sort(names)
	for _, name in ipairs(names) do
		local spots = RELIVE_LAYOUT[name]
		for i = 1, #spots, 2 do
			local plot = Map.GetPlot(spots[i], spots[i + 1])
			if plot and not starts[plot:GetIndex()] and not plot:IsMountain() and not plot:IsNaturalWonder() then Put(plot, GameInfo.Resources[name].Index) end
		end
	end
	names = {}
	for name in pairs(SITES) do names[#names + 1] = name end
	table.sort(names)
	for _, name in ipairs(names) do
		local index = GameInfo.Resources[name].Index
		for _, site in ipairs(SITES[name]) do
			local plot = Nearest(site[1], site[2] - bottom, SITE_RANGE, index, starts)
			if plot then Put(plot, index)
			else print("Relive Atlantic: WARNING no room for " .. name .. " at " .. site[1] .. "," .. site[2]) end
		end
	end
	for _, id in ipairs(majors) do
		local start = Players[id]:GetStartingPlot()
		if start then
			for _, name in ipairs(HOME) do
				local index, found = GameInfo.Resources[name].Index, false
				for dy = -HOME_RANGE, HOME_RANGE do
					for dx = -HOME_RANGE, HOME_RANGE do
						local plot = Map.GetPlot(start:GetX() + dx, start:GetY() + dy)
						if plot and plot:GetResourceType() == index and Map.GetPlotDistance(start:GetIndex(), plot:GetIndex()) <= HOME_RANGE then found = true end
					end
				end
				if not found then
					local plot = Nearest(start:GetX(), start:GetY(), HOME_RANGE, index, starts)
					if plot then Put(plot, index) end
					print("Relive Atlantic: player " .. id .. " gets " .. name .. " near home")
				end
			end
		end
	end
end
