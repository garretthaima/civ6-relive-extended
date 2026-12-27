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
function WarEngine.GiveCity(x, y, to)      -- the city gets a new id, so it is looked up again by its place.
	CityManager.TransferCity(CityManager.GetCityAt(x, y), to, CityTransferTypes.BY_GIFT)
	local c = CityManager.GetCityAt(x, y)
	return c ~= nil and c:GetOwner() == to
end
function WarEngine.MakeLoyal(x, y)      -- the game stops at the most a city can have
	CityManager.GetCityAt(x, y):ChangeLoyalty(100)
end
function WarEngine.GiveGold(to, amount) Players[to]:GetTreasury():ChangeGoldBalance(amount) end
function WarEngine.PayGold(from, to, amount)      -- never more than there is
	local n = math.floor(math.min(amount, Players[from]:GetTreasury():GetGoldBalance()))
	if n <= 0 then return end
	Players[from]:GetTreasury():ChangeGoldBalance(-n)
	Players[to]:GetTreasury():ChangeGoldBalance(n)
end
