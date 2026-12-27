-- Testing only. Tries the calls a war system would need and prints RWAR lines to Lua.log; see ../../README.md for the timetable.
-- Six computer countries take part: A attacks B; C and D are at war with peace blocked; E and F first swap a city, then are at war without a block.
local ARMY = { UNIT_GW_INFANTRY = 6, UNIT_FIELD_GUN = 2 }
local ARMY_ORDER = { "UNIT_GW_INFANTRY", "UNIT_FIELD_GUN" }
local SPARE = { CIVILIZATION_GERMANY = true, CIVILIZATION_ROME = true }      -- a war with these starts Relive Atlantic's own Russia/America clock
local NAMES = { "1 ARMY GOES TO THE CITY", "2a PEACE BLOCKED", "2b BLOCK LIFTED BY CALL", "2c SCRIPT PEACE DESPITE BLOCK", "2d BLOCK AFTER A NEW WAR", "2e PEACE UNDONE BY NEW WAR",
	"3a CITY GIVEN", "3b CITY GIVEN BACK", "3c CITY GIVEN IN WAR", "4 SCREEN CHOICE" }
local LAST = 33
local start = GameConfiguration.GetStartTurn()
local results, S = {}, {}      -- S: who and what the test uses; only kept in memory, so do not reload during the test

local function Log(...) local t = { ... } for i = 1, select("#", ...) do t[i] = tostring(t[i]) end print("RWAR|" .. Game.GetCurrentGameTurn() .. "|" .. table.concat(t, "|")) end
local function Result(name, verdict, text) results[name] = verdict; Log("RESULT", name, verdict, text or "") end
local function Try(what, f, ...)      -- the value, or nil and a line in the log
	local ok, v = pcall(f, ...)
	if ok then return v end
	Log("ERROR", what, v)
end
local function Civ(id) return (PlayerConfigurations[id]:GetCivilizationTypeName():gsub("CIVILIZATION_", "")) end
local function Diplo(id) return Players[id]:GetDiplomacy() end
local function AtWar(a, b) return Diplo(a):IsAtWarWith(b) end
local function CanPeace(a, b) return Try("CanMakePeaceWith", function() return Diplo(a):CanMakePeaceWith(b) end) end
local function War(a, b)
	Try("DeclareWarOn", function() Diplo(a):DeclareWarOn(b, WarTypes.FORMAL_WAR, true) end)
	Log("WAR", Civ(a), Civ(b), "at war now", AtWar(a, b))
end
local function Block(a, b) Try("NeverMakePeaceWith", function() Diplo(a):NeverMakePeaceWith(b); Diplo(b):NeverMakePeaceWith(a) end) end
local function Dist(x1, y1, x2, y2) return Map.GetPlotDistance(x1, y1, x2, y2) end
local function Area(x, y) return Map.GetPlot(x, y):GetArea():GetID() end

local function Cities(id)      -- always in the same order, for every computer in the game
	local out = {}
	for _, c in Players[id]:GetCities():Members() do table.insert(out, { x = c:GetX(), y = c:GetY(), id = c:GetID(), name = c:GetName() }) end
	table.sort(out, function(a, b) return a.id < b.id end)
	return out
end
local function SpareCity(id)      -- a city that is not the capital
	local capital = Players[id]:GetCities():GetCapitalCity()
	for _, c in ipairs(Cities(id)) do if not capital or c.id ~= capital:GetID() then return c end end
end

-- ===== 3: handing over a city. It gets a new id, so it is always looked up by its place.
local function Describe(x, y)
	local c = CityManager.GetCityAt(x, y)
	if not c then return { owner = -1, text = "no city" } end
	local d = { owner = c:GetOwner(), id = c:GetID(), people = c:GetPopulation(), buildings = 0, districts = 0, tiles = 0, units = 0 }
	Try("buildings", function() for b in GameInfo.Buildings() do if c:GetBuildings():HasBuilding(b.Index) then d.buildings = d.buildings + 1 end end end)
	Try("tiles", function()
		for i = 0, Map.GetPlotCount() - 1 do local p = Map.GetPlotByIndex(i); if p:GetOwner() == d.owner and Dist(p:GetX(), p:GetY(), x, y) <= 3 then
			d.tiles = d.tiles + 1
			if p:GetDistrictType() >= 0 then d.districts = d.districts + 1 end      -- a script cannot list a city's districts, but the map knows them
		end end
	end)
	for _, u in Players[d.owner]:GetUnits():Members() do if u:GetX() == x and u:GetY() == y then d.units = d.units + 1 end end
	d.text = Civ(d.owner) .. " id " .. d.id .. " people " .. d.people .. " buildings " .. d.buildings .. " districts " .. d.districts .. " tiles " .. d.tiles .. " owner's units inside " .. d.units
	return d
end
local function Give(what, x, y, to)
	local before = Describe(x, y)
	Log("CITY", what, x .. ":" .. y, "before", before.text)
	Try("TransferCity", function() CityManager.TransferCity(CityManager.GetCityAt(x, y), to, CityTransferTypes.BY_GIFT) end)
	local after = Describe(x, y)
	Log("CITY", what, x .. ":" .. y, "after", after.text)
	return before, after
end
local function JudgeGift(name, before, now, to)
	if now.owner ~= to then return Result(name, "FAIL", "the owner is " .. now.text) end
	local lost = {}
	for _, k in ipairs({ "people", "buildings", "districts" }) do if now[k] < before[k] then table.insert(lost, k .. " " .. before[k] .. " -> " .. now[k]) end end
	Result(name, #lost == 0 and "PASS" or "PARTIAL", #lost == 0 and "new owner " .. now.text or "new owner, but lost " .. table.concat(lost, ", "))
end

-- ===== 1: an army sent to a chosen city.
local function PickAttack(list)      -- about nine tiles over land, if possible to a city that is not the nearest one, so that going there means something
	local best
	for _, a in ipairs(list) do for _, b in ipairs(list) do if a ~= b and not AtWar(a, b) and Players[a]:GetTeam() ~= Players[b]:GetTeam() then
		for _, s in ipairs(Cities(a)) do
			local near = 999
			for _, t in ipairs(Cities(b)) do near = math.min(near, Dist(s.x, s.y, t.x, t.y)) end
			for _, t in ipairs(Cities(b)) do
				local d = Dist(s.x, s.y, t.x, t.y)
				local score = math.abs(d - 9) - (d > near and 3 or 0)
				if d >= 5 and d <= 20 and Area(s.x, s.y) == Area(t.x, t.y) and (not best or score < best.score) then best = { a = a, b = b, from = s, to = t, score = score, d = d, nearer = d > near } end
			end
		end
	end end end
	return best
end
local function Ids(id) local out = {} for _, u in Players[id]:GetUnits():Members() do out[u:GetID()] = true end return out end
local function Spawn()
	local w, had = S.attack, Ids(S.attack.a)
	for _, kind in ipairs(ARMY_ORDER) do
		for _ = 1, ARMY[kind] do Try("spawn " .. kind, function() UnitManager.InitUnitValidAdjacentHex(w.a, kind, w.from.x, w.from.y, 1) end) end
	end
	local new = {}
	for id in pairs(Ids(w.a)) do if not had[id] then table.insert(new, id) end end
	table.sort(new)
	w.sent, w.free = {}, {}      -- one in four gets no order, to compare with
	for i, id in ipairs(new) do table.insert(i % 4 == 0 and w.free or w.sent, { id = id, best = 999 }) end
	Log("ARMY", Civ(w.a) .. " attacks " .. Civ(w.b), "from " .. w.from.x .. ":" .. w.from.y .. " to " .. w.to.x .. ":" .. w.to.y .. " " .. w.to.name, "distance " .. w.d, "a nearer enemy city exists " .. tostring(w.nearer), "with orders " .. #w.sent, "without " .. #w.free)
end
local function Order(try)
	local w = S.attack
	local kind = try == 1 and "Attack Enemy City" or "Wartime Attack Enemy City"
	if try == 2 then
		Try("RevealAllPlots", function() PlayersVisibility[w.a]:RevealAllPlots() end)
		for _, u in ipairs(w.sent) do u.best = 999 end
	end
	local ai = Try("GetAi_Military", function() return Players[w.a]:GetAi_Military() end)
	local op = ai and Try(kind, function() return ai:StartScriptedOperationWithTargetAndRally(kind, w.b, Map.GetPlot(w.to.x, w.to.y):GetIndex(), Map.GetPlot(w.from.x, w.from.y):GetIndex()) end)
	local n = 0
	if op and op ~= -1 then
		for _, u in ipairs(w.sent) do
			if Players[w.a]:GetUnits():FindID(u.id) and Try("AddUnitToScriptedOperation", function() ai:AddUnitToScriptedOperation(op, u.id) return true end) then n = n + 1 end
		end
	end
	w.try, w.since, w.op = try, Game.GetCurrentGameTurn(), op
	Log("ORDER", "try " .. try, kind, "operation " .. tostring(op), "units added " .. n)
end
local function Measure(group)
	local w, sum, n = S.attack, 0, 0
	for _, u in ipairs(group) do
		local unit = Players[w.a]:GetUnits():FindID(u.id)
		if unit then local d = Dist(unit:GetX(), unit:GetY(), w.to.x, w.to.y); u.best = math.min(u.best, d); sum = sum + d; n = n + 1; u.first = u.first or d end
	end
	return n > 0 and sum / n or -1, n
end
local function WatchArmy(r)
	local w = S.attack
	if not w or w.done or not w.try then return end
	local sent, alive = Measure(w.sent)
	local free, freeAlive = Measure(w.free)
	local c = CityManager.GetCityAt(w.to.x, w.to.y)
	local taken = c and c:GetOwner() == w.a
	local close, moved = 0, 0
	for _, u in ipairs(w.sent) do if u.best <= 3 then close = close + 1 end; if u.first and u.best <= u.first * 0.6 then moved = moved + 1 end end
	Log("MARCH", "try " .. w.try, string.format("with orders: %.1f tiles away, %d alive", sent, alive), string.format("without: %.1f, %d alive", free, freeAlive), "have been within 3 tiles " .. close .. " of " .. #w.sent, "city owner " .. (c and Civ(c:GetOwner()) or "nobody"))
	local text = "try " .. w.try .. ", " .. close .. " of " .. #w.sent .. " units got within 3 tiles, city taken " .. tostring(taken) .. ", a nearer enemy city existed " .. tostring(w.nearer)
	if taken or (#w.sent > 0 and close * 2 >= #w.sent) then w.done = true; Result(NAMES[1], "PASS", text)
	elseif w.try == 1 and r >= 12 then w.again = true
	elseif w.try == 2 and r >= 24 then w.done = true; Result(NAMES[1], moved * 2 >= #w.sent and #w.sent > 0 and "PARTIAL" or "FAIL", text) end
end

-- ===== The timetable. r = turns since the start.
local function Setup()
	local list = {}
	local teams = {}
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		local team = Players[id]:GetTeam()
		if teams[team] then Log("WARNING", "teams are set: " .. Civ(id) .. " and " .. Civ(teams[team])) end
		teams[team] = id
		if not Players[id]:IsHuman() and not SPARE["CIVILIZATION_" .. Civ(id)] and Players[id]:GetCities():GetCount() > 0 then table.insert(list, id) end
	end
	table.sort(list)
	S.attack = PickAttack(list)
	local rest, givers, others = {}, {}, {}
	for _, id in ipairs(list) do if not S.attack or (id ~= S.attack.a and id ~= S.attack.b) then table.insert(rest, id) end end
	for _, id in ipairs(rest) do table.insert(#givers < 2 and SpareCity(id) and givers or others, id) end
	if givers[1] and others[1] then S.c, S.d = givers[1], others[1] end
	if givers[2] and others[2] then S.e, S.f = givers[2], others[2] end
	Log("SETUP", "army " .. (S.attack and Civ(S.attack.a) .. " against " .. Civ(S.attack.b) or "NONE"), "blocked war " .. (S.c and Civ(S.c) .. " and " .. Civ(S.d) or "NONE"), "open war " .. (S.e and Civ(S.e) .. " and " .. Civ(S.f) or "NONE"))
	if S.attack then Spawn() else Result(NAMES[1], "SKIPPED", "no two computer countries close enough by land") end
	if not S.c then for i = 2, 5 do Result(NAMES[i], "SKIPPED", "not enough computer countries") end Result(NAMES[9], "SKIPPED", "not enough computer countries") end
	if not S.e then for _, i in ipairs({ 6, 7, 8 }) do Result(NAMES[i], "SKIPPED", "not enough computer countries") end end
end

local function Peace(r)
	if S.c and r >= 3 and r <= 18 and not S.broken then
		local can = CanPeace(S.c, S.d) or CanPeace(S.d, S.c)
		if can or not AtWar(S.c, S.d) then S.broken = "turn " .. r .. ": peace possible " .. tostring(can) .. ", at war " .. tostring(AtWar(S.c, S.d)) end
	end
	if S.e and r >= 7 and r <= 18 and not S.open and (CanPeace(S.e, S.f) or not AtWar(S.e, S.f)) then S.open = r; Log("PEACE", "the open war could end on turn " .. r) end
	if r >= 2 and r <= LAST then
		Log("PEACE", "blocked war: at war " .. tostring(S.c and AtWar(S.c, S.d)) .. ", peace possible " .. tostring(S.c and CanPeace(S.c, S.d)), "open war: at war " .. tostring(S.e and AtWar(S.e, S.f)) .. ", peace possible " .. tostring(S.e and CanPeace(S.e, S.f)))
	end
end

local plan = {
	[1] = function()
		Setup()
		if S.e then S.gift = SpareCity(S.e); S.before, S.after = Give("gift", S.gift.x, S.gift.y, S.f) end
	end,
	[2] = function()
		if S.attack then War(S.attack.a, S.attack.b); S.order = 1 end
		if S.c then War(S.c, S.d); Block(S.c, S.d) end
	end,
	[5] = function()
		if S.e then
			local now = Describe(S.gift.x, S.gift.y)
			Log("CITY", "gift", "four turns later", now.text)
			JudgeGift(NAMES[7], S.before, now, S.f)
			if now.owner == S.f then S.before2 = Give("give back", S.gift.x, S.gift.y, S.e) else Result(NAMES[8], "SKIPPED", "the first gift did not hold") end
		end
	end,
	[6] = function()
		if S.before2 then JudgeGift(NAMES[8], S.before2, Describe(S.gift.x, S.gift.y), S.e) end
		if S.e then War(S.e, S.f) end
	end,
	[18] = function()
		if not S.c then return end
		if S.broken then Result(NAMES[2], "FAIL", S.broken)
		elseif S.open then Result(NAMES[2], "PASS", "blocked for 16 turns; the open war could end on turn " .. S.open)
		else Result(NAMES[2], "UNCLEAR", "blocked, but the war without a block could not end either") end
		Try("NeverMakePeaceWith false", function() Diplo(S.c):NeverMakePeaceWith(S.d, false); Diplo(S.d):NeverMakePeaceWith(S.c, false) end)
		S.lifted = CanPeace(S.c, S.d)
	end,
	[19] = function()
		if S.c then
			local can = S.lifted or CanPeace(S.c, S.d)
			Result(NAMES[3], S.broken and "UNCLEAR" or can and "PASS" or "FAIL", "after NeverMakePeaceWith(id, false) peace possible " .. tostring(can))
			Block(S.c, S.d)
			S.prize = SpareCity(S.c)
			if S.prize then S.before3 = Give("in war", S.prize.x, S.prize.y, S.d) else Result(NAMES[9], "SKIPPED", "no city left to give") end
			S.wasWar = AtWar(S.c, S.d)
			Try("MakePeaceWith", function() Diplo(S.c):MakePeaceWith(S.d) end)
			Log("PEACE", "after MakePeaceWith on the blocked war: at war " .. tostring(AtWar(S.c, S.d)))
		end
	end,
	[20] = function()
		if S.c then
			Result(NAMES[4], not S.wasWar and "UNCLEAR" or AtWar(S.c, S.d) and "FAIL" or "PASS", "was at war " .. tostring(S.wasWar) .. ", one turn after MakePeaceWith " .. tostring(AtWar(S.c, S.d)))
			if S.before3 then JudgeGift(NAMES[9], S.before3, Describe(S.prize.x, S.prize.y), S.d) end
			War(S.c, S.d)      -- a new war with no new block: does the old one still count?
			S.again = AtWar(S.c, S.d)
		end
		if S.e then
			if not AtWar(S.e, S.f) then War(S.e, S.f) end
			local w1 = AtWar(S.e, S.f)
			Try("MakePeaceWith", function() Diplo(S.e):MakePeaceWith(S.f) end)
			local p = not AtWar(S.e, S.f)
			War(S.e, S.f)
			Result(NAMES[6], not (w1 and p) and "UNCLEAR" or AtWar(S.e, S.f) and "PASS" or "FAIL", "war " .. tostring(w1) .. ", then peace " .. tostring(p) .. ", then war again " .. tostring(AtWar(S.e, S.f)))
		end
	end,
	[32] = function()
		if S.c then
			if not S.again then Result(NAMES[5], "UNCLEAR", "the second war was refused")
			else
				local can, war = CanPeace(S.c, S.d), AtWar(S.c, S.d)
				Result(NAMES[5], "INFO", (can or not war) and "the old block is gone after a new war" or "the old block still counts in a new war")
			end
		end
	end,
	[LAST] = function()
		for _, n in ipairs(NAMES) do Log("SUMMARY", n, results[n] or "NO ANSWER") end
		Log("SUMMARY", "END")
	end,
}

local function OnTurn(turn)
	local r = turn - start
	if r < 1 or r > LAST then return end
	Try("army", WatchArmy, r)
	Try("peace", Peace, r)
	if S.attack and S.attack.again then S.attack.again = nil; S.order = 2 end
	if plan[r] then Try("turn " .. r, plan[r]) end
end
local function OnPlayer(id)      -- orders are given in the attacker's own turn, as the Nubia scenario does
	if S.order and S.attack and id == S.attack.a then local try = S.order; S.order = nil; Try("order", Order, try) end
end

-- ===== 4: a choice from the screen. The game sends it to every computer and then runs this on each.
local received = 0
local function OnChoice(player, p)
	received = received + 1
	local good = p and p.Number == 7 and p.Text == "FRANCE" and p.Sender == player
	Log("CHOICE", "from player " .. tostring(player), "number " .. tostring(p and p.Number), "text " .. tostring(p and p.Text), "times received " .. received)
	if not results[NAMES[10]] or not good then Result(NAMES[10], good and "PASS" or "FAIL", "arrived in the game script" .. (good and " unchanged" or " but changed")) end
	Game:SetProperty("RWAR_CHOICE", player .. "|" .. tostring(p and p.Number) .. "|" .. tostring(p and p.Text) .. "|" .. received)
end
local function OnGift(player)      -- the button: does the game ask a human anything when a city arrives this way?
	for _, id in ipairs(PlayerManager.GetAliveMajorIDs()) do
		local c = id ~= player and not Players[id]:IsHuman() and SpareCity(id)
		if c then Give("to the human", c.x, c.y, player) return end
	end
	Log("CITY", "to the human", "no city to give")
end

for _, f in ipairs({ { "CityManager", CityManager, "TransferCity" }, { "CityManager", CityManager, "TransferCityToFreeCities" }, { "CityTransferTypes", CityTransferTypes, "BY_GIFT" } }) do
	Log("CALL", f[1] .. "." .. f[3], f[2] and f[2][f[3]] ~= nil)
end
GameEvents.OnGameTurnStarted.Add(OnTurn)
GameEvents.PlayerTurnStartComplete.Add(function(id) Try("player", OnPlayer, id) end)
GameEvents.RWAR_Choice.Add(function(player, p) Try("choice", OnChoice, player, p) end)
GameEvents.RWAR_Gift.Add(function(player) Try("gift", OnGift, player) end)
