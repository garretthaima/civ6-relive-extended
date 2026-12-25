-- Relive 1911 tests, gameplay side. Every result line starts with "R1911TEST".
-- Turn 1: alliances. Turns 2-4: check they last. Turn 4: hand one country's cities to another.
local function Log(text) print("R1911TEST " .. text) end

local function Try(name, fn)
	local ok, result = pcall(fn)
	Log(name .. ": " .. (ok and "ok " or "FAILED ") .. tostring(result))
	return ok
end

local function Majors()
	local ids = {}
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do table.insert(ids, id) end
	return ids
end

local function Name(id) return id .. "=" .. PlayerConfigurations[id]:GetCivilizationTypeName() end

local function CityCount(id)
	local n = 0
	for _ in Players[id]:GetCities():Members() do n = n + 1 end
	return n
end

local function ReportPair(label, a, b)
	Try(label .. " " .. Name(a) .. " and " .. Name(b), function()
		local d = Players[a]:GetDiplomacy()
		return "allied=" .. tostring(d:HasAllied(b)) .. " war=" .. tostring(d:IsAtWarWith(b))
	end)
end

-- Pairs are kept with the game so a loaded save still reports on them.
local function SetUpAlliances()
	local m = Majors()
	Log("majors alive: " .. #m)
	if #m < 4 then Log("alliances: SKIPPED, needs at least 4 major countries") return end
	for i = 1, 4 do
		for j = i + 1, 4 do
			Try("meet " .. m[i] .. "," .. m[j], function() Players[m[i]]:GetDiplomacy():SetHasMet(m[j]) end)
		end
	end
	Try("SetHasAllied", function() Players[m[1]]:GetDiplomacy():SetHasAllied(m[2], true) end)
	Try("SetPermanentAlliance", function() Players[m[3]]:GetDiplomacy():SetPermanentAlliance(m[4]) end)
	for i = 1, 4 do Game:SetProperty("R1911T_P" .. i, m[i]) end
end

local function ReportAlliances(turn)
	local p = {}
	for i = 1, 4 do p[i] = Game:GetProperty("R1911T_P" .. i) end
	if not p[4] then return end
	ReportPair("turn " .. turn .. " normal alliance", p[1], p[2])
	ReportPair("turn " .. turn .. " permanent alliance", p[3], p[4])
end

-- The stand-in for Russia becoming the USSR: every city moves to another country.
local function HandOver()
	local m = Majors()
	local from, to
	for i = #m, 1, -1 do
		if not Players[m[i]]:IsHuman() and CityCount(m[i]) > 0 then
			if not from then from = m[i] elseif not to then to = m[i] end
		end
	end
	if not to then Log("hand over: SKIPPED, needs two computer countries with cities") return end
	Log("hand over before: " .. Name(from) .. " cities=" .. CityCount(from) .. ", " .. Name(to) .. " cities=" .. CityCount(to))
	local cities = {}
	for _, city in Players[from]:GetCities():Members() do table.insert(cities, city) end
	for _, city in ipairs(cities) do
		Try("CityManager.TransferCity", function()
			return CityManager.TransferCity(city, to, CityTransferTypes.BY_GIFT)
		end)
	end
	Log("hand over after: " .. Name(from) .. " cities=" .. CityCount(from) .. ", " .. Name(to) .. " cities=" .. CityCount(to))
end

local function OnGameTurnStarted(turn)
	local step = turn - GameConfiguration.GetStartTurn() + 1
	if step >= 1 and not Game:GetProperty("R1911T_P1") then SetUpAlliances() end
	if step >= 1 and step <= 6 then ReportAlliances(step) end
	if step == 4 and not Game:GetProperty("R1911T_DONE") then
		Game:SetProperty("R1911T_DONE", 1)
		HandOver()
	end
end

Log("gameplay tests loaded")
GameEvents.OnGameTurnStarted.Add(OnGameTurnStarted)
-- Turn 1 may have started before this script loaded.
LuaEvents.NewGameInitialized.Add(function() OnGameTurnStarted(Game.GetCurrentGameTurn()) end)
