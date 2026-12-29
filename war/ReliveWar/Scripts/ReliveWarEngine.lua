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
-- protectorate wars cause no grievances and leave no entry: see Reason below.
local WAR_TEXT, ALLY_TEXT = "LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED", "LOC_DIPLO_GRIEVANCE_LOG_WAR_DECLARED_ALLY"
local function Fits(tag, text)      -- the game's text with a name in it: everything around the name fits
	local whole, mark = Locale.Lookup(tag, "@@"), "@@"
	local from, to = whole:find(mark, 1, true)
	if not from or #text < #whole - #mark or #whole == #mark then return false end
	local head, tail = whole:sub(1, from - 1), whole:sub(to + 1)
	return text:sub(1, #head) == head and (tail == "" or text:sub(-#tail) == tail)
end
function WarEngine.WhoDeclared(a, b, since)      -- the attacker of the war between these two, and whether that was the declaration itself; nil if the list says nothing
	local by, ally
	for _, e in ipairs(Game.GetGameDiplomacy():GetGrievanceLogEntries(a, b) or {}) do
		if e.Turn and e.Turn >= since and e.Description and (e.Initiator == a or e.Initiator == b) then
			if e.Description == Locale.Lookup(WAR_TEXT) then by = e.Initiator elseif Fits(ALLY_TEXT, e.Description) then ally = e.Initiator end
		end
	end
	return by or ally, by ~= nil
end
-- Who had the right to a war without grievances (tried in Civ 6 on 29 December 2026; the game's timeline knows more, but scripts cannot read it).
-- Reconquest and liberation: a country that denounced the enemy at least 5 turns before, while the enemy holds a city that the country or a friend of it founded.
-- One turn less is asked for here, in case the game counts the first turn too. A denouncement is over after 30 turns.
-- Protectorate: the protector of a city-state that the enemy attacked. The list has that attack, and the city-state is still at war.
local DENOUNCED, CITY_STATE = "LOC_DIPLO_GRIEVANCE_LOG_DENOUNCED", "LOC_DIPLO_GRIEVANCE_LOG_CITY_STATE_WAR_DECLARED"
function WarEngine.Reason(by, against, now)      -- true if this country could have declared such a war on that one
	local denounced, attacked = false, false
	for _, e in ipairs(Game.GetGameDiplomacy():GetGrievanceLogEntries(by, against) or {}) do
		if e.Turn and e.Description then
			if e.Initiator == by and now - e.Turn >= 4 and now - e.Turn <= 31 and e.Description == Locale.Lookup(DENOUNCED) then denounced = true end
			if e.Initiator == against and Fits(CITY_STATE, e.Description) then attacked = true end
		end
	end
	if attacked then
		for _, m in ipairs(PlayerManager.GetAliveMinorIDs()) do
			if Players[m]:GetInfluence():GetSuzerain() == by and Players[m]:GetDiplomacy():IsAtWarWith(against) then return true end
		end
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
