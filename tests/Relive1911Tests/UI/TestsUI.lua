-- Relive 1911 tests, screen side: the calendar, and whether a leader can be swapped mid-game.
local function Log(text) print("R1911TEST " .. text) end

local function Try(name, fn)
	local ok, result = pcall(fn)
	Log(name .. ": " .. (ok and "ok " or "FAILED ") .. tostring(result))
end

local function DateText(turn)
	return Calendar.MakeYearStr(turn) .. " | "
		.. Calendar.MakeDateStr(turn, GameConfiguration.GetCalendarType(), GameConfiguration.GetGameSpeedType(), false)
end

local function ReportCalendar()
	local start = GameConfiguration.GetStartTurn()
	for _, offset in ipairs({ 0, 1, 11, 12, 43, 415 }) do
		Try("date of turn " .. (offset + 1), function() return DateText(start + offset) end)
	end
end

local function LeaderOf(id)
	local c = PlayerConfigurations[id]
	return c:GetCivilizationTypeName() .. "/" .. c:GetLeaderTypeName()
end

-- Tried on the last computer country only. Expected to fail or change nothing.
local function TryLeaderSwap()
	local id
	for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do
		if not Players[p]:IsHuman() then id = p end
	end
	if not id then Log("leader swap: SKIPPED, no computer country") return end
	Log("leader swap before: " .. LeaderOf(id))
	Try("SetLeaderTypeName", function()
		local wanted
		for row in GameInfo.CivilizationLeaders() do
			if row.CivilizationType == "CIVILIZATION_RWW_USSR" then wanted = row.LeaderType end
		end
		if not wanted then return "no USSR leader found" end
		PlayerConfigurations[id]:SetLeaderTypeName(wanted)
		return "asked for " .. wanted
	end)
	Log("leader swap after: " .. LeaderOf(id))
end

local function OnTurnBegin(turn)
	Try("shown date now, turn " .. turn, function() return DateText(turn) end)
	-- Turn 6, after the other tests have finished, because it may upset the game.
	if turn - GameConfiguration.GetStartTurn() + 1 == 6 then TryLeaderSwap() end
end

Log("screen tests loaded")
Events.LoadScreenClose.Add(ReportCalendar)
Events.TurnBegin.Add(OnTurnBegin)
