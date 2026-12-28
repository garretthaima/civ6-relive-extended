-- "Countries join a war in stages": once Germany or Italy is at war with Britain, France, Russia (also as Free France or the USSR), Poland or Norway, the other computer-played
-- countries in JOIN declare war on that side, each after its number of turns. Each does so once per war: one that was in it and made peace stays
-- out, until there is peace with all five. A country that is already in the war has nothing left to join.
local AXIS = { CIVILIZATION_GERMANY = true, CIVILIZATION_ROME = true }
local ALLIES = { CIVILIZATION_ENGLAND = true, CIVILIZATION_FRANCE = true, CIVILIZATION_RWW_FREE_FRANCE = true, CIVILIZATION_RUSSIA = true,
	CIVILIZATION_RWW_USSR = true, CIVILIZATION_RWW_POLAND = true, CIVILIZATION_NORWAY = true }
local JOIN = {
	{ civ = "CIVILIZATION_ENGLAND", after = 5 }, { civ = "CIVILIZATION_FRANCE", after = 5 }, { civ = "CIVILIZATION_RWW_FREE_FRANCE", after = 5 },
	{ civ = "CIVILIZATION_RWW_POLAND", after = 10 }, { civ = "CIVILIZATION_NORWAY", after = 10 },
	{ civ = "CIVILIZATION_RUSSIA", after = 15 }, { civ = "CIVILIZATION_RWW_USSR", after = 15 },
	{ civ = "CIVILIZATION_AMERICA", after = 25 },
}

local function Civ(id) return PlayerConfigurations[id]:GetCivilizationTypeName() end
local function AtWar(a, b) return Players[a]:GetDiplomacy():IsAtWarWith(b) end

local function Check(turn)
	if Game:GetProperty("RWAR_ACTIVE") == 1 then return end      -- our war add-on brings the countries in itself; it may set this after this file loads, so ask every turn
	local majors, axis = PlayerManager.GetAliveMajorIDs(), {}
	for _, a in ipairs(majors) do
		if AXIS[Civ(a)] then
			for _, b in ipairs(majors) do
				if ALLIES[Civ(b)] and AtWar(a, b) then table.insert(axis, a); break end
			end
		end
	end
	local since = Game:GetProperty("RATL_WAR_SINCE") or -1
	if #axis == 0 then
		if since >= 0 then      -- peace: the count and the stages start again with the next war
			Game:SetProperty("RATL_WAR_SINCE", -1)
			for _, j in ipairs(JOIN) do Game:SetProperty("RATL_JOINED_" .. j.civ, false) end
		end
		return
	end
	if since < 0 then
		since = turn; Game:SetProperty("RATL_WAR_SINCE", turn); print("RATL_ENTRY|" .. turn .. "|war between the Axis and the Allies")
	end
	for _, j in ipairs(JOIN) do
		local key = "RATL_JOINED_" .. j.civ
		if not Game:GetProperty(key) then
			local due = turn - since >= j.after
			for _, id in ipairs(majors) do
				if Civ(id) == j.civ and not Players[id]:IsHuman() then
					local joined = true      -- a war the game refuses (a fresh peace, a friendship) is tried again next turn
					for _, a in ipairs(axis) do
						if Players[a]:GetTeam() ~= Players[id]:GetTeam() and not AtWar(id, a) then
							if due then
								Players[id]:GetDiplomacy():DeclareWarOn(a, WarTypes.FORMAL_WAR, true)
								print("RATL_ENTRY|" .. turn .. "|" .. j.civ .. " declares war on " .. Civ(a) .. "|now at war " .. tostring(AtWar(id, a)))
							end
							joined = joined and AtWar(id, a)
						end
					end
					if joined then Game:SetProperty(key, true) end
				end
			end
		end
	end
end

local function OnTurn(turn)
	local ok, err = pcall(Check, turn)
	if not ok then print("RATL_ERROR|entry|" .. turn .. "|" .. tostring(err)) end
end

local on = MapConfiguration.GetValue("ReliveAtlanticEntry")
if MapConfiguration.GetValue("MapName") == "ReliveAtlantic" and on ~= false and on ~= 0 then GameEvents.OnGameTurnStarted.Add(OnTurn) end
