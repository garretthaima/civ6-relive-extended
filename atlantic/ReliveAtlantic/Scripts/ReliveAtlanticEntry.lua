-- "Russia and the US join later": both start outside the teams. Once Germany or Italy has been at war with Britain, France, Russia, Poland
-- or Norway for some turns without a break, a computer-played Russia or USSR and then a computer-played US
-- declare war on that side. Each does so once. A Russia that is already in the war (on the Allied team) has nothing left to join.
local AXIS = { CIVILIZATION_GERMANY = true, CIVILIZATION_ROME = true }
local ALLIES = { CIVILIZATION_ENGLAND = true, CIVILIZATION_FRANCE = true, CIVILIZATION_RUSSIA = true, CIVILIZATION_RWW_POLAND = true, CIVILIZATION_NORWAY = true }
local JOIN = { { civ = "CIVILIZATION_RUSSIA", after = 15 }, { civ = "CIVILIZATION_RWW_USSR", after = 15 }, { civ = "CIVILIZATION_AMERICA", after = 25 } }

local function Civ(id) return PlayerConfigurations[id]:GetCivilizationTypeName() end
local function AtWar(a, b) return Players[a]:GetDiplomacy():IsAtWarWith(b) end

local function Check(turn)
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
		if since >= 0 then Game:SetProperty("RATL_WAR_SINCE", -1) end      -- peace: the count starts again with the next war
		return
	end
	if since < 0 then
		since = turn; Game:SetProperty("RATL_WAR_SINCE", turn); print("RATL_ENTRY|" .. turn .. "|war between the Axis and the Allies")
	end
	for _, j in ipairs(JOIN) do
		local key = "RATL_JOINED_" .. j.civ
		if turn - since >= j.after and not Game:GetProperty(key) then
			for _, id in ipairs(majors) do
				if Civ(id) == j.civ and not Players[id]:IsHuman() then
					local joined = true      -- a war the game refuses (a fresh peace, a friendship) is tried again next turn
					for _, a in ipairs(axis) do
						if Players[a]:GetTeam() ~= Players[id]:GetTeam() and not AtWar(id, a) then
							Players[id]:GetDiplomacy():DeclareWarOn(a, WarTypes.FORMAL_WAR, true)
							print("RATL_ENTRY|" .. turn .. "|" .. j.civ .. " declares war on " .. Civ(a) .. "|now at war " .. tostring(AtWar(id, a)))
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
