-- The only calls into Civ 6 that change the world. The ones marked UNTESTED are what war/tools/war-test tries out; if one fails, this is the file to change.
WarEngine = {}
function WarEngine.BlockPeace(a, b)      -- UNTESTED: switches off the game's own peace between two countries
	Players[a]:GetDiplomacy():NeverMakePeaceWith(b)
	Players[b]:GetDiplomacy():NeverMakePeaceWith(a)
end
function WarEngine.MakePeace(a, b)      -- UNTESTED: works in spite of the block?
	Players[a]:GetDiplomacy():MakePeaceWith(b)
	return not Players[a]:GetDiplomacy():IsAtWarWith(b)
end
function WarEngine.DeclareWar(a, b)      -- the same call as the map's own script uses; not tried in Civ 6 yet
	if not Players[a]:GetDiplomacy():IsAtWarWith(b) then Players[a]:GetDiplomacy():DeclareWarOn(b, WarTypes.FORMAL_WAR, true) end
	return Players[a]:GetDiplomacy():IsAtWarWith(b)
end
function WarEngine.GiveCity(x, y, to)      -- UNTESTED with Relive. The city gets a new id, so it is looked up again by its place.
	CityManager.TransferCity(CityManager.GetCityAt(x, y), to, CityTransferTypes.BY_GIFT)
	local c = CityManager.GetCityAt(x, y)
	return c ~= nil and c:GetOwner() == to
end
function WarEngine.PayGold(from, to, amount)      -- never more than there is
	local n = math.floor(math.min(amount, Players[from]:GetTreasury():GetGoldBalance()))
	if n <= 0 then return end
	Players[from]:GetTreasury():ChangeGoldBalance(-n)
	Players[to]:GetTreasury():ChangeGoldBalance(n)
end
