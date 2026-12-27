-- Testing only. Lets the computer play some turns in the human's place.
local function Play(turns)
	Controls.Status:SetText("War play: the computer plays")
	AutoplayManager.SetTurns(turns)
	AutoplayManager.SetReturnAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetObserveAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetActive(true)
end
Controls.One:RegisterCallback(Mouse.eLClick, function() Play(1) end)
Controls.Ten:RegisterCallback(Mouse.eLClick, function() Play(10) end)
-- The same signal as a click on a leader's picture, which remote-controlled clicks cannot reach in that corner of the screen.
local function Leader(civ)
	for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do
		if PlayerConfigurations[p]:GetCivilizationTypeName() == civ then LuaEvents.DiplomacyRibbon_OpenDiplomacyActionView(p) end
	end
end
Controls.Britain:RegisterCallback(Mouse.eLClick, function() Leader("CIVILIZATION_ENGLAND") end)
Controls.Enemy:RegisterCallback(Mouse.eLClick, function()
	local me = Game.GetLocalPlayer()
	for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do
		if p ~= me and Players[me]:GetDiplomacy():IsAtWarWith(p) then Leader(PlayerConfigurations[p]:GetCivilizationTypeName()) return end
	end
end)
-- Every heavy tank of the player attacks the nearest enemy city, with the same order as a right-click on it.
Controls.Storm:RegisterCallback(Mouse.eLClick, function()
	local me = Game.GetLocalPlayer()
	for _, unit in Players[me]:GetUnits():Members() do
		local kind = GameInfo.Units[unit:GetType()]
		if kind and kind.UnitType == "UNIT_HEAVY_TANK" and unit:GetX() >= 0 then
			local x, y, best
			for _, p in ipairs(PlayerManager.GetAliveMajorIDs()) do
				if p ~= me and Players[me]:GetDiplomacy():IsAtWarWith(p) then for _, c in Players[p]:GetCities():Members() do
					local d = Map.GetPlotDistance(unit:GetX(), unit:GetY(), c:GetX(), c:GetY())
					if not best or d < best then best, x, y = d, c:GetX(), c:GetY() end
				end end
			end
			if x then
				UI.LookAtPlot(x, y)
				UnitManager.RequestOperation(unit, UnitOperationTypes.MOVE_TO, { [UnitOperationTypes.PARAM_X] = x, [UnitOperationTypes.PARAM_Y] = y, [UnitOperationTypes.PARAM_MODIFIERS] = UnitOperationMoveModifiers.ATTACK })
				print("RWAR_PLAY|" .. Game.GetCurrentGameTurn() .. "|storm|" .. x .. ":" .. y .. "|distance " .. best)
			end
		end
	end
end)
ContextPtr:SetHide(false)
Events.LoadScreenClose.Add(function() UserConfiguration.SetValue("TutorialLevel", -1) end)
LuaEvents.AutoPlayEnd.Add(function() Controls.Status:SetText("War play: your turn"); print("RWAR_PLAY|" .. Game.GetCurrentGameTurn() .. "|autoplay finished") end)
