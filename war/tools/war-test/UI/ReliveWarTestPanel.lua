-- Testing only. Sends one choice to the game script by itself, waits for the answer, then lets the computer play TURNS turns.
local TURNS, WAIT = 34, 15      -- turns, seconds
local waited, sent, started = 0, 0, false

local function Send(event)
	local p = { OnStart = event, Number = 7, Text = "FRANCE", Sender = Game.GetLocalPlayer() }
	UI.RequestPlayerOperation(Game.GetLocalPlayer(), PlayerOperations.EXECUTE_SCRIPT, p)
	print("RWAR_UI|sent " .. event)
end
local function Play()
	started = true
	ContextPtr:ClearUpdate()
	Controls.Status:SetText("War test: the computer plays")
	AutoplayManager.SetTurns(TURNS)
	AutoplayManager.SetReturnAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetObserveAsPlayer(Game.GetLocalPlayer())
	AutoplayManager.SetActive(true)
end
local function OnUpdate(dt)
	if started then return end
	waited = waited + dt
	local answer = Game:GetProperty("RWAR_CHOICE")
	if not answer and waited > 3 * (sent + 1) and sent < 3 then sent = sent + 1; Send("RWAR_Choice") end      -- sent too early (while the loading screen closes) it gets lost
	if answer or waited > WAIT then
		print("RWAR_UI|" .. (answer and "PASS|the screen can read the answer " .. answer or "FAIL|no answer after " .. WAIT .. " seconds"))
		Play()
	end
end
local function Start()
	if Game.GetLocalPlayer() < 0 then return end
	UserConfiguration.SetValue("TutorialLevel", -1)      -- the advisor's popups stop autoplay
	Controls.ChoiceButton:RegisterCallback(Mouse.eLClick, function() Send("RWAR_Choice") end)
	Controls.GiftButton:RegisterCallback(Mouse.eLClick, function() Send("RWAR_Gift") end)
	if Game.GetCurrentGameTurn() ~= GameConfiguration.GetStartTurn() then print("RWAR_UI|not a new game: no autoplay") return end
	ContextPtr:SetUpdate(OnUpdate)
end
ContextPtr:SetHide(false)      -- the game loads added windows hidden, and a hidden one gets no updates
Events.LoadScreenClose.Add(Start)
LuaEvents.AutoPlayEnd.Add(function() Controls.Status:SetText("War test: finished"); print("RWAR_UI|autoplay finished") end)
