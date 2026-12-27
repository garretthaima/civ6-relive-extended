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
Controls.Spain:RegisterCallback(Mouse.eLClick, function() Leader("CIVILIZATION_SPAIN") end)
Controls.Poland:RegisterCallback(Mouse.eLClick, function() Leader("CIVILIZATION_RWW_POLAND") end)
ContextPtr:SetHide(false)
Events.LoadScreenClose.Add(function() UserConfiguration.SetValue("TutorialLevel", -1) end)
LuaEvents.AutoPlayEnd.Add(function() Controls.Status:SetText("War play: your turn"); print("RWAR_PLAY|" .. Game.GetCurrentGameTurn() .. "|autoplay finished") end)
