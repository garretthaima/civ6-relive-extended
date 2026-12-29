-- Part of "Country bonuses": infantry of Russia and the USSR costs 1 gold a turn less. The game can lower upkeep only for all units of a country
-- at once, so this gives that gold back each turn. A unit that costs nothing, also because of a policy, gets nothing back.
local COUNTRIES = { CIVILIZATION_RUSSIA = true, CIVILIZATION_RWW_USSR = true }

local function Refund(turn)
	if (Game:GetProperty("RATL_UPKEEP_TURN") or -1) >= turn then return end      -- loading a save must not pay twice
	Game:SetProperty("RATL_UPKEEP_TURN", turn)
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		if COUNTRIES[PlayerConfigurations[id]:GetCivilizationTypeName()] then
			local treasury, gold, known = Players[id]:GetTreasury(), 0, false
			local discount = 0      -- what policies such as Conscription already take off each unit
			if treasury.GetMaintDiscountPerUnit then discount, known = treasury:GetMaintDiscountPerUnit() or 0, true end
			for _, unit in Players[id]:GetUnits():Members() do
				local info = GameInfo.Units[unit:GetType()]
				if info and info.PromotionClass == "PROMOTION_CLASS_INFANTRY" then gold = gold + math.max(0, math.min(1, info.Maintenance - discount)) end
			end
			if gold > 0 then treasury:ChangeGoldBalance(gold) end
			if turn % 10 == 1 then print("RATL_UPKEEP|" .. turn .. "|" .. PlayerConfigurations[id]:GetCivilizationTypeName() .. "|" .. gold .. " gold back|policies " .. (known and discount or "not readable")) end
		end
	end
end

GameEvents.OnGameTurnStarted.Add(function(turn)
	local ok, err = pcall(Refund, turn)
	if not ok then print("RATL_ERROR|upkeep|" .. turn .. "|" .. tostring(err)) end
end)
