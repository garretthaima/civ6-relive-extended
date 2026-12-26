-- Testing only. Hands the whole game to the computer once it has loaded; gives it back after TURNS turns.
local TURNS = 30
local function Start()
	if Game.GetLocalPlayer() < 0 then return end
	print("RATL_AUTOPLAY|start, turn " .. Game.GetCurrentGameTurn() .. ", for " .. TURNS)
	AutoplayManager.SetTurns(TURNS)
	AutoplayManager.SetReturnAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetObserveAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetActive(true)
end
Events.LoadScreenClose.Add(Start)
