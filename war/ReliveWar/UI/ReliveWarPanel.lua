-- Draws the war screen. Choices go to the game script through the game's own synced command; nothing is changed here.
include "ReliveWarRules"
include "ReliveWarWorld"
include "ReliveWarCrisis"
include "ReliveWarHome"
include "ReliveWarView"
include "ReliveWarViewParts"
local PAUSE = 0.5      -- seconds between two looks at the state
local shown, waited, seen, hidden = nil, 0, {}, false

local world = {
	Turn = function() return Game.GetCurrentGameTurn() end,
	Majors = function() local ids = PlayerManager.GetAliveMajorIDs(); table.sort(ids); return ids end,
	Team = function(p) return Players[p]:GetTeam() end,
	Civ = function(p) return PlayerConfigurations[p]:GetCivilizationTypeName() end,
	Human = function(p) return Players[p]:IsHuman() end,
	Name = function(p) return Locale.Lookup(PlayerConfigurations[p]:GetCivilizationShortDescription()) end,
	Alive = function(p) return Players[p]:IsAlive() end,
	Distance = function(a, b, c, d) return Map.GetPlotDistance(a, b, c, d) end,
	Capital = function(p) local c = Players[p]:GetCities():GetCapitalCity(); return c and (c:GetX() .. ":" .. c:GetY()) or nil end,
	CityOwner = function(x, y) local c = CityManager.GetCityAt(x, y); return c and c:GetOwner() or nil end,
	CityName = function(x, y) local c = CityManager.GetCityAt(x, y); return c and Locale.Lookup(c:GetName()) or "a lost city" end,
	Seen = function(x, y) return PlayersVisibility[Game.GetLocalPlayer()]:IsRevealed(x, y) end,
	Cities = function(p)
		local out = {}
		for _, c in Players[p]:GetCities():Members() do table.insert(out, { x = c:GetX(), y = c:GetY() }) end
		table.sort(out, function(a, b) if a.x ~= b.x then return a.x < b.x end return a.y < b.y end)
		return out
	end,
}
War.AddFacts(world)
local function State(a, b)      -- HasAllied and HasDeclaredFriendship exist in the game script only; the game's own screens ask this
	local row = GameInfo.DiplomaticStates[Players[a]:GetDiplomaticAI():GetDiplomaticStateIndex(b)]
	return row and row.StateType
end
world.Allied = function(a, b) return a ~= b and State(a, b) == "DIPLO_STATE_ALLIED" end
world.Friends = function(a, b) return world.Allied(a, b) or a ~= b and State(a, b) == "DIPLO_STATE_DECLARED_FRIEND" end
local function Send(command)
	local p = { OnStart = "RWAR_Command" }
	for k, v in pairs(command) do p[k] = v end
	UI.RequestPlayerOperation(Game.GetLocalPlayer(), PlayerOperations.EXECUTE_SCRIPT, p)
end
local function Draw(S, me)
	local at = Controls.Scroll:GetScrollValue()      -- a click redraws the list; stay where the player was reading
	Controls.Rows:DestroyAllChildren()
	for _, row in ipairs(View.Rows(S, world, me)) do
		local c = {}
		ContextPtr:BuildInstanceForControl(row.title and "TitleRow" or row.buttons and "ButtonRow" or "TextRow", c, Controls.Rows)
		c.Text:SetText(row.text)
		for i, b in ipairs(row.buttons or {}) do
			-- One button alone sits at the right edge.
			local button = c["Button" .. (#row.buttons == 1 and 2 or i)]
			button:SetHide(false); button:SetText(b[1]); button:SetDisabled(b.off == true)
			if b[2] then button:RegisterCallback(Mouse.eLClick, function() Send(b[2]) end) end
		end
	end
	Controls.Rows:CalculateSize()
	Controls.Scroll:CalculateSize()
	Controls.Scroll:SetScrollValue(at)
end
local function Look()
	local me = Game.GetLocalPlayer()
	local text = Game:GetProperty("RWAR_STATE")
	if me < 0 or not text then Controls.OpenButton:SetHide(true) return end
	local mark = me .. "|" .. Game.GetCurrentGameTurn() .. "|" .. world.Gold(me) .. "|" .. text      -- gold: some buttons cost some
	if mark == shown then return end
	shown = mark
	local S = War.Unpack(text)
	local n, open = View.Waiting(S, world, me)
	Controls.OpenButton:SetHide(hidden)
	Controls.OpenButton:SetText(n > 0 and "War (" .. n .. ")" or "War")
	for _, id in ipairs(open) do local key = me .. ":" .. id if not seen[key] then seen[key] = true; Controls.Window:SetHide(false); Controls.Scroll:SetScrollValue(0) end end
	Draw(S, me)
end
local function OnUpdate(dt)
	waited = waited + dt
	if waited < PAUSE then return end
	waited = 0
	local ok, err = pcall(Look)
	if not ok then print("RWAR_UI|ERROR|" .. tostring(err)) end
end
local function Close() Controls.Window:SetHide(true) end
local function OnInput(msg, key)
	if msg == KeyEvents.KeyUp and key == Keys.VK_ESCAPE and not Controls.Window:IsHidden() then Close() return true end
	return false
end
Controls.OpenButton:RegisterCallback(Mouse.eLClick, function() Controls.Window:SetHide(not Controls.Window:IsHidden()) end)
Controls.CloseButton:RegisterCallback(Mouse.eLClick, Close)
ContextPtr:SetHide(false)      -- the game loads added windows hidden, and a hidden one gets no updates
ContextPtr:SetInputHandler(OnInput)
ContextPtr:SetUpdate(OnUpdate)
Events.DiplomacyDeclareWar.Add(function(by, against)      -- the script cannot see who declared a war, so the one who did it reports it
	if by == Game.GetLocalPlayer() and Players[against]:IsMajor() then Send({ Do = "DECLARED", Against = against }) end
end)
LuaEvents.DiplomacyActionView_HideIngameUI.Add(function() hidden = true; Controls.OpenButton:SetHide(true); Close() end)
LuaEvents.DiplomacyActionView_ShowIngameUI.Add(function() hidden = false; shown = nil end)
