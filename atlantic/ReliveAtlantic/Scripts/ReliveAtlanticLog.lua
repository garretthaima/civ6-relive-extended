-- Writes one line per country to Logs\Lua.log every 10 turns. Only prints; it never changes the game.
-- RATL|turn|country|leader|cities|people|land units|land strength|ships|ship strength|aircraft|gold|techs|harbours|at war with
local EVERY = 10
local HARBOURS = {}
for d in GameInfo.Districts() do
	if d.DistrictType == "DISTRICT_HARBOR" or d.DistrictType == "DISTRICT_ROYAL_NAVY_DOCKYARD" then table.insert(HARBOURS, d.Index) end
end

local function Count(player)
	local r = { cities = 0, people = 0, land = 0, landCS = 0, sea = 0, seaCS = 0, air = 0, harbours = 0 }
	for _, city in player:GetCities():Members() do
		r.cities = r.cities + 1
		r.people = r.people + city:GetPopulation()
		for _, d in ipairs(HARBOURS) do
			local ok, has = pcall(function() return city:GetDistricts():HasDistrict(d, true) end)
			if ok and has then r.harbours = r.harbours + 1 end
		end
	end
	for _, unit in player:GetUnits():Members() do
		local u = GameInfo.Units[unit:GetType()]
		local cs = u and math.max(u.Combat, u.RangedCombat, u.Bombard) or 0
		if cs > 0 then
			if u.Domain == "DOMAIN_SEA" then r.sea = r.sea + 1; r.seaCS = r.seaCS + cs
			elseif u.Domain == "DOMAIN_AIR" then r.air = r.air + 1
			else r.land = r.land + 1; r.landCS = r.landCS + cs end
		end
	end
	return r
end

local function Name(id) return (PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", "")) end

local function Report(turn)
	local majors = PlayerManager.GetAliveMajorIDs()
	for _, id in ipairs(majors) do
		local p = Players[id]
		local r, techs, wars = Count(p), 0, {}
		for t in GameInfo.Technologies() do if p:GetTechs():HasTech(t.Index) then techs = techs + 1 end end
		for _, o in ipairs(majors) do if o ~= id and p:GetDiplomacy():IsAtWarWith(o) then table.insert(wars, Name(o)) end end
		print(table.concat({ "RATL", turn, Name(id), PlayerConfigurations[id]:GetLeaderTypeName(), r.cities, r.people, r.land, r.landCS, r.sea, r.seaCS,
			r.air, math.floor(p:GetTreasury():GetGoldBalance()), techs, r.harbours, table.concat(wars, " ") }, "|"))
	end
end

-- Does a new Royal Navy Dockyard really bring a free ship? One line whenever Britain's harbours increase.
local last = {}
local function WatchBritain(turn)
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		if Name(id) == "ENGLAND" then
			local r = Count(Players[id])
			if last[id] and r.harbours > last[id].harbours then
				print("RATL_DOCKYARD|" .. turn .. "|harbours " .. last[id].harbours .. " to " .. r.harbours .. "|ships " .. last[id].sea .. " to " .. r.sea)
			end
			last[id] = r
		end
	end
end

local function OnTurn(turn)
	local ok, err = pcall(function()
		if turn % EVERY == 0 or turn <= GameConfiguration.GetStartTurn() + 1 then Report(turn) end
		WatchBritain(turn)
	end)
	if not ok then print("RATL_ERROR|" .. turn .. "|" .. tostring(err)) end
end

if MapConfiguration.GetValue("MapName") == "ReliveAtlantic" then
	print("RATL_START|country bonuses " .. (GameInfo.Modifiers["RATL_ENG_SHIPS"] and "on" or "off"))
	GameEvents.OnGameTurnStarted.Add(OnTurn)
end
