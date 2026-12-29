-- The only calls into Civ 6 that change the world. All of them were tried in Civ 6 with war/tools/war-test and war/tools/war-play.
WarEngine = {}
function WarEngine.BlockPeace(a, b)      -- no more peace offers from computer countries, in either direction. CanMakePeaceWith ignores it, and so does the scripts' own peace.
	Players[a]:GetDiplomacy():NeverMakePeaceWith(b)
	Players[b]:GetDiplomacy():NeverMakePeaceWith(a)
end
function WarEngine.MakePeace(a, b)      -- works in Civ 6 in spite of the block, but not in a war's first 10 turns (DIPLOMACY_WAR_MIN_TURNS)
	if Players[a]:GetDiplomacy():IsAtWarWith(b) then Players[a]:GetDiplomacy():MakePeaceWith(b) end
	return not Players[a]:GetDiplomacy():IsAtWarWith(b)
end
function WarEngine.DeclareWar(a, b)
	if not Players[a]:GetDiplomacy():IsAtWarWith(b) then Players[a]:GetDiplomacy():DeclareWarOn(b, WarTypes.FORMAL_WAR, true) end
	return Players[a]:GetDiplomacy():IsAtWarWith(b)
end
-- The game's own list of grievances says who declared a war, already in the same moment and the same on every computer (measured in Civ 6 on 28 December 2026).
-- Its entries carry a text in the player's language, so they are compared with the game's own text on this computer. A country that was pulled in to defend its
-- ally has an entry "declared on ally" by the real attacker. "Declared on friend" says nothing about a war between these two. Reconquest, liberation and
-- protectorate wars cause no grievances and leave no entry: see Justified and Reason below.
local WAR_TEXT, ALLY_TEXT = "LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED", "LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED_ALLY"
local function OnAlly(text)      -- the text around the ally's name fits
	local whole, mark = Locale.Lookup(ALLY_TEXT, "@@"), "@@"
	local from, to = whole:find(mark, 1, true)
	if not from or #text < #whole - #mark or #whole == #mark then return false end
	local head, tail = whole:sub(1, from - 1), whole:sub(to + 1)
	return text:sub(1, #head) == head and (tail == "" or text:sub(-#tail) == tail)
end
function WarEngine.WhoDeclared(a, b, since)      -- the attacker of the war between these two, and whether that was the declaration itself; nil if the list says nothing
	local by, ally
	for _, e in ipairs(Game.GetGameDiplomacy():GetGrievanceLogEntries(a, b) or {}) do
		if e.Turn and e.Turn >= since and e.Description and (e.Initiator == a or e.Initiator == b) then
			if e.Description == Locale.Lookup(WAR_TEXT) then by = e.Initiator elseif OnAlly(e.Description) then ally = e.Initiator end
		end
	end
	return by or ally, by ~= nil
end
-- The game's timeline notes every war with a cause: who declared it, on whom, and the kind of war. Only the three kinds the list leaves out count here.
function WarEngine.Justified(by, against, since)      -- true if the timeline says that this country declared such a war on that one
	if not Game.GetHistoryManager then return false end
	for _, m in ipairs(Game.GetHistoryManager():GetAllMomentsData(by, 1) or {}) do
		local info = m.Turn and m.Turn >= since and GameInfo.Moments[m.Type]
		if info and info.MomentType == "MOMENT_WAR_DECLARED_USING_CASUS_BELLI" and (m.ActingPlayer == nil or m.ActingPlayer == by) then
			local target, kind
			for _, d in ipairs(m.ExtraData or {}) do
				if d.DataType == MomentDataTypes.MOMENT_DATA_TARGET_PLAYER then target = d.DataValue elseif d.DataType == MomentDataTypes.MOMENT_DATA_WAR then kind = d.DataValue end
			end
			if target == against and kind and (kind == WarTypes.RECONQUEST_WAR or kind == WarTypes.LIBERATION_WAR or kind == WarTypes.PROTECTORATE_WAR) then return true end
		end
	end
	return false
end
-- The game allows a reconquest or liberation war only to a country that denounced the enemy at least 5 turns before, and only while the enemy holds a city that
-- country, or a friend of it, founded. One turn less is asked for here, in case the game counts the first turn too. A denouncement is over after 30 turns.
local DENOUNCED = "LOC_DIPLO_GRIEVANCE_LOG_DENOUNCED"
function WarEngine.Reason(by, against, now)      -- true if this country could have declared such a war on that one
	local denounced = false
	for _, e in ipairs(Game.GetGameDiplomacy():GetGrievanceLogEntries(by, against) or {}) do
		if e.Initiator == by and e.Turn and now - e.Turn >= 4 and now - e.Turn <= 31 and e.Description == Locale.Lookup(DENOUNCED) then denounced = true end
	end
	if not denounced then return false end
	local d = Players[by]:GetDiplomacy()
	for _, c in Players[against]:GetCities():Members() do
		local first = c:GetOriginalOwner()
		if first == by then return true end
		if first and first >= 0 and first ~= against and Players[first] and Players[first]:IsMajor() and Players[first]:GetTeam() ~= Players[against]:GetTeam()
			and (Players[first]:GetTeam() == Players[by]:GetTeam() or d:HasDeclaredFriendship(first) or d:HasAllied(first)) then return true end
	end
	return false
end
function WarEngine.GiveCity(x, y, to)      -- the city gets a new id, so it is looked up again by its place.
	CityManager.TransferCity(CityManager.GetCityAt(x, y), to, CityTransferTypes.BY_GIFT)
	local c = CityManager.GetCityAt(x, y)
	return c ~= nil and c:GetOwner() == to
end
function WarEngine.MakeLoyal(x, y)      -- the game stops at the most a city can have
	CityManager.GetCityAt(x, y):ChangeLoyalty(100)
end
-- For the parts that can be switched on. The strength bonus is an ability from ReliveWar.sql that every fighting unit can have; it is off until it is counted up here.
function WarEngine.SetBonus(p, on)      -- also for units built or given since the last time
	local want = on and 1 or 0
	for _, u in Players[p]:GetUnits():Members() do
		local ability = GameInfo.Units[u:GetType()].Combat > 0 and u:GetAbility()
		if ability then
			local has = ability:GetAbilityCount("ABILITY_RWAR_PUSH")
			if has ~= want then ability:ChangeAbilityCount("ABILITY_RWAR_PUSH", want - has) end
		end
	end
end
function WarEngine.GiveGold(to, amount) Players[to]:GetTreasury():ChangeGoldBalance(amount) end
function WarEngine.PayGold(from, to, amount)      -- never more than there is
	local n = math.floor(math.min(amount, Players[from]:GetTreasury():GetGoldBalance()))
	if n <= 0 then return end
	Players[from]:GetTreasury():ChangeGoldBalance(-n)
	Players[to]:GetTreasury():ChangeGoldBalance(n)
end
