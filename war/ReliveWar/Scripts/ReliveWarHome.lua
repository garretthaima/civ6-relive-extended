-- The home front and ambitions. See war/PARTS.md. Loaded after the rules and the crises, by the script and by the war screen; it only defines things.
local H = {
	-- Home front
	FATIGUE = 25, WAR_TURNS = 15,      -- measures are open from this fatigue, or after this many turns of war without a peace in between
	TURNS = 10,      -- how long each measure lasts
	CITY_GOLD = 5,      -- rationing: for each city, each turn
	PUSH_FATIGUE = 5, PUSH_STRENGTH = 2,      -- a push for victory: extra fatigue each turn for the country and its teammates. The strength itself is in ReliveWar.sql; here only for the screen.
	RELIEF = 15, FOUGHT = 10,      -- seeking peace: fatigue lost at once, and how long an enemy must have been fought to get a request
	AI_RATION = 25, AI_PUSH = 35, AI_PEACE = 75, AI_WINNING = 5,      -- computers: ration from, push below, seek peace from; winning is being this many points ahead: 1 for a destroyed unit, 5 for a city
	-- Ambitions
	OFFERS = 3, SWAP = 20, HOLD = 15, UNITS = 15, CITIES = 2,
	SMALL = 150, BIG = 300, POINTS = 10,      -- gold for a small and a big one; points a big one gives in the next war
	GUARD = 30,      -- how long Britain and France protect others after Germany or Italy got a city in a crisis
}
War.HOME = H
local MEASURES = { RATION = true, PUSH = true, PEACE = true }
-- In the order in which they are offered. own: made for this country's situation, so computers prefer it.
War.AMBITIONS = {
	{ key = "HISTORIC", big = true, own = true }, { key = "ALGIERS", big = true, own = true }, { key = "WEST", big = true, own = true }, { key = "TWO", big = true },
	{ key = "CRISIS" }, { key = "BACK", own = true }, { key = "PROTECT" }, { key = "FIFTEEN" },
}
local INFO, RANK = {}, {} for i, a in ipairs(War.AMBITIONS) do INFO[a.key], RANK[a.key] = a, i end
local HISTORIC = {      -- the same places as in ReliveWarCrisis.lua, which may be switched off
	CIVILIZATION_GERMANY = { 101, 46 }, CIVILIZATION_RUSSIA = { 101, 46 }, CIVILIZATION_RWW_USSR = { 101, 46 }, CIVILIZATION_ROME = { 92, 37 },
	CIVILIZATION_FRANCE = { 89, 45 }, CIVILIZATION_RWW_FREE_FRANCE = { 89, 45 }, CIVILIZATION_RWW_AUSTRIA_HUNGARY = { 86, 40 }, CIVILIZATION_OTTOMAN = { 117, 6 },
}
local ALGIERS = { 69, 23 }
local WEST = { CIVILIZATION_ENGLAND = true, CIVILIZATION_FRANCE = true, CIVILIZATION_RWW_FREE_FRANCE = true }
local AXIS = { CIVILIZATION_GERMANY = true, CIVILIZATION_ROME = true }

-- ===== Small helpers
local function Playing(world, p) for _, q in ipairs(world.Majors()) do if q == p then return true end end return false end
local function Wars(s, world, p) local n = 0 for _, w in ipairs(s.wars) do if War.Side(w, world, p) then n = n + 1 end end return n end
local function Row(s, p) s.home = s.home or {}; s.home[p] = s.home[p] or {}; return s.home[p] end      -- only for changes; whoever just looks uses Seen
local function Seen(s, p) return War.On(s, "home") and s.home and s.home[p] or {} end
local function Runs(s, p, kind) return Seen(s, p).kind == kind end
local function SideRuns(s, world, team, kind) for _, q in ipairs(War.Members(world, team)) do if Runs(s, q, kind) then return true end end return false end
local function Stop(h) h.kind, h.from, h.till, h.half, h.took = nil, nil, nil, nil, nil end
local function Worn(s, world, p)      -- notes a worn out side before relief can hide it, so that the last turns of the war are counted all the same
	for _, w in ipairs(s.wars) do
		local side = War.Side(w, world, p)
		if side and not w.broken[side] and War.Worst(s, world, w.teams[side]) >= War.R.BROKEN then w.broken[side] = world.Turn() end
	end
end
local function EndPeriod(h)      -- peace with everybody: all measures can be used again. The promise of whoever sought peace still holds until its time is over.
	h.used, h.since = nil, nil
	if h.kind ~= "PEACE" then Stop(h) end
end

-- ===== The home front
function War.Strong(s, p) return Runs(s, p, "PUSH") end
function War.RationPrice(world, p) return H.CITY_GOLD * #world.Cities(p) end
function War.CanMeasure(s, world, p, kind)
	if not War.On(s, "home") then return false, "OFF" end
	if type(kind) ~= "string" or not MEASURES[kind] then return false, "KIND" end
	if not Playing(world, p) then return false, "GONE" end
	local h = Seen(s, p)
	if h.kind == kind then return false, "RUNNING" end
	if Wars(s, world, p) == 0 then return false, "NOWAR" end
	if h.used and h.used[kind] then return false, "USED" end
	if h.kind then return false, "RUNNING" end
	if (s.fat[p] or 0) < H.FATIGUE and world.Turn() - (h.since or world.Turn()) < H.WAR_TURNS then return false, "EARLY" end
	if kind == "RATION" and world.Gold(p) < War.RationPrice(world, p) then return false, "GOLD" end
	return true
end
function War.Measure(s, p)      -- kind, from and till are nil if nothing runs; till is the first turn without it
	local h, used = Seen(s, p), {}
	for _, k in ipairs(War.Keys(h.used or {})) do used[k] = true end
	return { kind = h.kind, from = h.from, till = h.till, used = used }
end
local function Seek(s, world, p, h)
	Worn(s, world, p)
	h.took = math.min(H.RELIEF, s.fat[p] or 0)      -- what a broken promise costs again
	War.Tire(s, p, -H.RELIEF)
	for _, w in ipairs(s.wars) do
		local side = War.Side(w, world, p)
		if side then
			local ask, own = w.asks[3 - side], w.asks[side]
			if own and world.Turn() - w.start >= H.FOUGHT then      -- an older request of its own must not get in the way
				if own.answer == "NO" then w.asks[side] = nil; if not own.quiet and not own.unpaid then w.refused = w.refused or {}; w.refused[side] = own.turn end elseif not own.answer then own.quiet = true end
			end
			if ask and not ask.answer then War.Answer(s, world, p, w.id, true)      -- a request that is waiting already cannot be refused any more either
			elseif world.Turn() - w.start >= H.FOUGHT then War.Ask(s, world, p, w.id, false, true) end
		end
	end
end
local function Start(s, world, p, kind, acts)
	local ok, why = War.CanMeasure(s, world, p, kind)
	if not ok then return false, why end
	local h = Row(s, p)
	h.kind, h.from, h.till, h.used = kind, world.Turn(), world.Turn() + H.TURNS, h.used or {}
	h.used[kind] = true
	if kind == "RATION" then      -- each payment is for the time until the next one, so the first is due now
		local price = War.RationPrice(world, p)
		if price > 0 then table.insert(acts, { act = "CHARGE", from = p, amount = price }) end
	end
	War.Tell(s, { turn = world.Turn(), result = kind == "PEACE" and "SEEK" or kind, by = p })
	if kind == "PEACE" then Seek(s, world, p, h) end
	return true
end
War.Commands.MEASURE = { part = "home", f = function(s, world, p, k)
	local acts = {}
	return Start(s, world, p, k.Kind, acts), acts
end }

War.Hook("home", "fatigue", function(n, s, p)
	local h = Seen(s, p)
	if n <= 0 or h.kind ~= "RATION" then return n end
	n = n + (h.half or 0)      -- the half that was left over the last time
	h.half = n % 2
	return math.floor(n / 2)
end)
War.Hook("home", "mustagree", function(yes, s, world, w, side) return yes or SideRuns(s, world, w.teams[side], "PEACE") end)
War.Hook("home", "maydeclare", function(yes, s, world, p) return yes and not SideRuns(s, world, world.Team(p), "PEACE") end)
War.Hook("home", "begin", function(s, world, w)
	for side = 1, 2 do for _, p in ipairs(War.Members(world, w.teams[side])) do
		local h = Row(s, p)
		if Wars(s, world, p) == 1 then EndPeriod(h) end      -- the war before it ended since the last turn
		h.since = h.since or world.Turn()
		if side == 1 and not w.joined and h.kind == "PEACE" then      -- declared with the game's own button, which nothing can stop
			local back = h.took or 0
			Stop(h)
			War.Tire(s, p, back)
			Worn(s, world, p)
			War.Tell(s, { turn = world.Turn(), result = "BROKEWORD", by = p, from = w.who and w.who[2] })
		end
	end end
end)
War.Hook("home", "dawn", function(s, world)
	for _, p in ipairs(War.Keys(s.home or {})) do if not world.Alive(p) then s.home[p] = nil end end
	for _, p in ipairs(world.Majors()) do if Runs(s, p, "PUSH") then
		for _, q in ipairs(War.Members(world, world.Team(p))) do War.Tire(s, q, H.PUSH_FATIGUE) end      -- a teammate that rations halves this too
	end end
end)
War.Hook("home", "turn", function(s, world)
	for _, p in ipairs(War.Keys(s.home or {})) do
		local h = s.home[p]
		if h.kind and world.Turn() >= h.till then Stop(h) end
		if Wars(s, world, p) == 0 then EndPeriod(h); if not h.kind then s.home[p] = nil end end
	end
end)
local function Left(world, p, acts)      -- the gold a country has once everything planned for this turn is done
	local gold = world.Gold(p)
	for _, a in ipairs(acts) do
		if (a.act == "CHARGE" or a.act == "GOLD") and a.from == p then gold = gold - a.amount
		elseif (a.act == "PAY" or a.act == "SPOILS") and a.to == p then gold = gold + a.amount end
	end
	return gold
end
local function Winning(s, world, p)
	local n = 0
	for _, w in ipairs(s.wars) do
		local side = War.Side(w, world, p)
		if side and not w.conference then
			for _, q in ipairs(War.Keys(w.lost)) do n = n + (War.Side(w, world, q) == side and -1 or 1) * w.lost[q] end
			for _, k in ipairs(War.Keys(w.taken)) do
				local t = w.taken[k]
				local o = world.CityOwner(t.x, t.y)
				local holder, from = o and o >= 0 and War.Side(w, world, o), War.Side(w, world, t.from)
				if holder and holder ~= from then n = n + (holder == side and 5 or -5) end
			end
		end
	end
	return n >= H.AI_WINNING
end
local function Fighting(s, world, p) for _, w in ipairs(s.wars) do if War.Side(w, world, p) and not w.conference and not w.agreed then return true end end return false end
local function Marching(world, team, acts)      -- this side is about to start or join a war: a promise of peace in the same turn would be broken at once
	for _, a in ipairs(acts) do if (a.act == "JOIN" or a.act == "ATTACK" or a.act == "HELP") and world.Team(a.by) == team then return true end end
	return false
end
War.Hook("home", "join", function(s, world, acts)      -- the last place in a turn, so that what everybody else charges is known
	for _, p in ipairs(world.Majors()) do
		local h = Seen(s, p)
		if h.kind == "RATION" and h.from < world.Turn() then
			local price = War.RationPrice(world, p)
			if price > 0 and Left(world, p, acts) < price then
				Stop(h)
				War.Tell(s, { turn = world.Turn(), result = "NORATION", by = p })
			elseif price > 0 then table.insert(acts, { act = "CHARGE", from = p, amount = price }) end
		end
	end
	for _, p in ipairs(world.Majors()) do if not world.Human(p) and Fighting(s, world, p) then
		local fat, alone = s.fat[p] or 0, not War.HasHuman(world, world.Team(p))      -- with a player on its side it only rations: the other two bind or tire the player as well
		if not (alone and fat >= H.AI_PEACE and not Marching(world, world.Team(p), acts) and Start(s, world, p, "PEACE", acts)) and not (alone and fat < H.AI_PUSH and Winning(s, world, p) and Start(s, world, p, "PUSH", acts))
			and fat >= H.AI_RATION and Left(world, p, acts) >= H.TURNS * War.RationPrice(world, p) then Start(s, world, p, "RATION", acts) end
	end end
end)

-- ===== Ambitions
-- s.ambition: who[p] = the country's own row (key, since, n turns held, kills by war, reach = finished but not yet paid, done, bonus = points for the next war);
-- lost["x:y"][p] = p lost this city in a peace or a crisis; america[team] = America has fought this team; guard[team] = until when others are protected against it; watch = protected cities under attack
local function Book(s)
	s.ambition = s.ambition or {}
	local b = s.ambition
	b.who, b.lost, b.america, b.guard, b.watch = b.who or {}, b.lost or {}, b.america or {}, b.guard or {}, b.watch or {}
	return b
end
local function Mine(s, p) local b = Book(s); b.who[p] = b.who[p] or { done = {} }; return b.who[p] end
local NOBOOK = { who = {}, lost = {}, america = {}, guard = {}, watch = {} }
local function Look(s) return War.On(s, "ambition") and s.ambition or NOBOOK end      -- for whoever changes nothing
local function LookAt(s, p) return Look(s).who[p] or { done = {} } end
local function Drop(row) row.key, row.since, row.n, row.kills, row.reach = nil, nil, nil, nil, nil end

local function Claimed(s, world, p)      -- the place of a historic claim. A claim is not listed while the city is held, so the fixed list comes second.
	if War.Claims and War.On(s, "crisis") then for _, c in ipairs(War.Claims(s, world, p) or {}) do if c.kind == "HISTORIC" then return c.x, c.y end end end
	local c = HISTORIC[world.Civ(p)]
	if c then return c[1], c[2] end
end
local function LostCity(s, world, p)
	local lost = Look(s).lost
	for _, k in ipairs(War.Keys(lost)) do if lost[k][p] then
		local x, y = k:match("^(%-?%d+):(%-?%d+)$")
		x, y = tonumber(x), tonumber(y)
		if world.CityOwner(x, y) then return x, y end
	end end
end
local function Place(s, world, p, key)      -- the city an ambition is about, if it is about one
	if key == "HISTORIC" then return Claimed(s, world, p) elseif key == "ALGIERS" then return ALGIERS[1], ALGIERS[2] elseif key == "BACK" then return LostCity(s, world, p) end
end
local function Rival(world, p, cities, f)      -- somebody on another side with at least this many cities
	for _, q in ipairs(world.Majors()) do if world.Team(q) ~= world.Team(p) and #world.Cities(q) >= cities and (not f or f[world.Civ(q)]) then return true end end
	return false
end
local function Possible(s, world, p, key)
	local civ = world.Civ(p)
	if key == "HISTORIC" or key == "ALGIERS" then
		if key == "ALGIERS" and civ ~= "CIVILIZATION_ROME" then return false end
		local x, y = Place(s, world, p, key)
		return x ~= nil and world.CityOwner(x, y) ~= nil
	elseif key == "WEST" then return civ == "CIVILIZATION_GERMANY" and not Look(s).america[world.Team(p)] and Rival(world, p, 1, WEST)
	elseif key == "TWO" then
		for _, q in ipairs(world.Majors()) do if world.Team(q) ~= world.Team(p) then      -- one conference is with one side
			local n = 0
			for _, m in ipairs(War.Members(world, world.Team(q))) do n = n + #world.Cities(m) end
			if n >= H.CITIES then return true end
		end end
		return false
	elseif key == "CRISIS" then return War.On(s, "crisis") and Rival(world, p, 2)      -- a last city can't be demanded
	elseif key == "BACK" then return LostCity(s, world, p) ~= nil
	elseif key == "PROTECT" then return War.On(s, "crisis") and WEST[civ] == true and Rival(world, p, 0, AXIS)
	elseif key == "FIFTEEN" then return Rival(world, p, 0) end
	return false
end
local function Holds(s, world, p, key)      -- a teammate holding it is as good, so handing it around changes nothing
	local x, y = Place(s, world, p, key)
	local o = x and world.CityOwner(x, y)
	return o ~= nil and o >= 0 and world.Team(o) == world.Team(p)
end

function War.Ambition(s, p) local r = LookAt(s, p) return r.key, r.since end
function War.AmbitionsDone(s, p) local out = {} for _, k in ipairs(War.Keys(LookAt(s, p).done)) do out[k] = LookAt(s, p).done[k] end return out end
function War.AmbitionPoints(s, p) return LookAt(s, p).bonus or 0 end      -- waiting for the next war
function War.AmbitionOffers(s, world, p)
	local out, r = {}, LookAt(s, p)
	if not War.On(s, "ambition") or not Playing(world, p) then return out end
	local big, small = {}, {}
	for _, a in ipairs(War.AMBITIONS) do if a.key ~= r.key and not r.done[a.key] and Possible(s, world, p, a.key) and not ((a.key == "HISTORIC" or a.key == "ALGIERS") and Holds(s, world, p, a.key)) then      -- nothing for a city that is there already
		local x, y = Place(s, world, p, a.key)
		table.insert(a.big and big or small, { key = a.key, big = a.big or false, own = a.own or false, gold = a.big and H.BIG or H.SMALL, points = a.big and H.POINTS or 0, x = x, y = y })
	end end
	table.sort(small, function(a, b) if a.own ~= b.own then return a.own end return RANK[a.key] < RANK[b.key] end)      -- a lost city first
	for n = 1, #big do if #out < H.OFFERS - math.min(1, #small) then table.insert(out, big[n]) end end      -- always a small one too, if there is any
	for n = 1, #small do if #out < H.OFFERS then table.insert(out, small[n]) end end
	return out
end
function War.AmbitionProgress(s, world, p)      -- nil without an ambition
	local r = LookAt(s, p)
	if not r.key or not Playing(world, p) then return end
	local have, need, holds = 0, 1, nil
	if r.key == "HISTORIC" or r.key == "ALGIERS" then have, need, holds = r.n or 0, H.HOLD, Holds(s, world, p, r.key)
	elseif r.key == "TWO" then need = H.CITIES
	elseif r.key == "FIFTEEN" then need = H.UNITS; for _, id in ipairs(War.Keys(r.kills or {})) do have = math.max(have, r.kills[id]) end end
	if r.reach then have = need end
	local x, y = Place(s, world, p, r.key)
	return { key = r.key, since = r.since, have = math.min(have, need), need = need, holds = holds, x = x, y = y, possible = r.reach or Possible(s, world, p, r.key), swap = r.since + H.SWAP }
end
function War.CanSwap(s, world, p)      -- also true while there is none: may this country choose now?
	if not War.On(s, "ambition") then return false, "OFF" end
	if not Playing(world, p) then return false, "GONE" end
	local r = LookAt(s, p)
	if not r.key then return true end
	if r.reach then return false, "REACHED" end      -- it is paid at the start of the next turn
	if world.Turn() - r.since < H.SWAP and Possible(s, world, p, r.key) then return false, "EARLY" end      -- nobody has to wait with one that can't be reached any more
	return true
end
function War.SeesAmbition(s, world, me, p)
	if not War.On(s, "ambition") then return false end
	return world.Team(me) == world.Team(p) or not world.Human(p) and War.Between(s, world, me, p) ~= nil
end
local function Choose(s, world, p, key)
	if not War.CanSwap(s, world, p) then return false end
	for _, a in ipairs(War.AmbitionOffers(s, world, p)) do if a.key == key then
		local r = Mine(s, p)
		Drop(r)
		r.key, r.since = key, world.Turn()
		return true
	end end
	return false
end
War.Commands.AMBITION = { part = "ambition", f = function(s, world, p, k) return Choose(s, world, p, k.Key), {} end }

local function Reach(s, p, key) local r = LookAt(s, p); if r.key == key then r.reach = true end end      -- paid in "turn", because a fight or a captured city can't return actions
local function Kept(s, world, p, since)      -- has p protected somebody who kept the city, on turn "since" or later? The crisis part knows; without its word it is worked out below, for wars only.
	if not War.On(s, "crisis") then return false end
	if War.ProtectorKept then return War.ProtectorKept(s, world, p, since) end
	return War.KeptSafe ~= nil and War.KeptSafe(s, p, since)
end
local function Fought(s, world)      -- which protectors fight whoever attacked the country they protect
	for _, e in ipairs(Book(s).watch) do for _, p in ipairs(world.Majors()) do
		local foe = War.Members(world, e.team)[1]
		if foe and WEST[world.Civ(p)] and p ~= e.who and War.Between(s, world, p, foe) then e.by[p] = true end
	end end
end
War.Hook("ambition", "begin", function(s, world, w)
	local b = Book(s)
	for side = 1, 2 do for _, p in ipairs(War.Members(world, w.teams[side])) do
		local r = b.who[p]
		if r then
			if r.bonus then War.Earn(w, p, r.bonus); r.bonus = nil end
			if r.n then r.n = 0 end      -- also for a war that is over again before the next turn
		end
		if world.Civ(p) == "CIVILIZATION_AMERICA" then b.america[w.teams[3 - side]] = true end
	end end
	local team = w.teams[1]
	if War.On(s, "crisis") and not War.ProtectorKept and not War.KeptSafe and not w.joined and (b.guard[team] or 0) > world.Turn() then
		local seen = {}
		for _, p in ipairs(War.Members(world, team)) do
			local claims = War.Claims and War.Claims(s, world, p) or {}
			if not War.Claims then local x, y = Claimed(s, world, p); if x then claims = { { x = x, y = y } } end end
			for _, c in ipairs(claims) do
				local o, k = world.CityOwner(c.x, c.y), War.Key(c.x, c.y)
				if o and War.Side(w, world, o) == 2 and not seen[k] then seen[k] = true; table.insert(b.watch, { war = w.id, team = team, who = o, x = c.x, y = c.y, by = {} }) end
			end
		end
	end
	Fought(s, world)
end)
War.Hook("ambition", "kill", function(s, world, w, killer)
	local r = LookAt(s, killer)
	if r.key ~= "FIFTEEN" or w.conference then return end
	r.kills = r.kills or {}
	r.kills[w.id] = (r.kills[w.id] or 0) + 1      -- counted from the choice, each war for itself
	if r.kills[w.id] >= H.UNITS then r.reach = true end
end)
local function Lose(s, world, p, new, k) if p and world.Team(p) ~= world.Team(new) then local b = Book(s); b.lost[k] = b.lost[k] or {}; b.lost[k][p] = world.Turn() end end
War.Hook("ambition", "closed", function(s, world, w)
	local won, failed = {}, {}
	for _, d in ipairs(w.conference.demands) do
		local passed = War.Passes(d)
		for side = 1, 2 do for _, p in ipairs(d.votes[side]) do if passed ~= (side == d.side) then failed[p] = true end end end      -- paid for and lost, whether for or against
		if d.kind == "CITY" then
			if passed then
				won[d.by] = (won[d.by] or 0) + 1      -- it counts for the one who holds it, so once in a team
				if WEST[world.Civ(d.from)] and not Book(s).america[world.Team(d.by)] then Reach(s, d.by, "WEST") end
			end
			if passed or d.keep and not d.given then Lose(s, world, d.from, d.by, d.key); Lose(s, world, d.back, d.by, d.key) end
		end
	end
	for _, p in ipairs(War.Keys(won)) do if won[p] >= H.CITIES and not failed[p] then Reach(s, p, "TWO") end end
end)
War.Hook("ambition", "ceded", function(s, world, new, old, x, y)
	if world.Team(new) == world.Team(old) then return end
	Lose(s, world, old, new, War.Key(x, y))
	Reach(s, new, "CRISIS")
	if AXIS[world.Civ(new)] then Book(s).guard[world.Team(new)] = world.Turn() + H.GUARD end
end)
War.Hook("ambition", "dawn", function(s, world)      -- first thing in a turn: the wars are still those of the last turn, and all cities have changed hands
	local b = Book(s)
	for _, p in ipairs(War.Keys(b.who)) do if not world.Alive(p) then Drop(b.who[p]) end end
	for _, k in ipairs(War.Keys(b.lost)) do      -- a lost city that is back for good, not just captured in a war that still has its conference to come. Whoever did not have the ambition then has no lost city any more either.
		local x, y = k:match("^(%-?%d+):(%-?%d+)$")
		local o = world.CityOwner(tonumber(x), tonumber(y))
		for _, p in ipairs(War.Keys(b.lost[k])) do
			local open = false
			for _, w in ipairs(s.wars) do if w.taken[k] and War.Side(w, world, p) then open = true end end
			if o and o >= 0 and world.Team(o) == world.Team(p) and not open then b.lost[k][p] = nil; Reach(s, p, "BACK") end
		end
		if not o or next(b.lost[k]) == nil then b.lost[k] = nil end
	end
	for _, p in ipairs(world.Majors()) do
		local r = LookAt(s, p)
		if r.key == "HISTORIC" or r.key == "ALGIERS" then
			r.n = Wars(s, world, p) == 0 and Holds(s, world, p, r.key) and (r.n or 0) + 1 or 0
			if r.n >= H.HOLD then r.reach = true end
		elseif r.key == "PROTECT" and Kept(s, world, p, r.since + 1) then r.reach = true end      -- + 1: not for what happened just before the choice
	end
	Fought(s, world)
	local left = {}
	for _, e in ipairs(b.watch) do
		if War.Get(s, e.war) then table.insert(left, e)
		else
			local o = world.CityOwner(e.x, e.y)
			if o and o >= 0 and world.Alive(e.who) and world.Team(o) == world.Team(e.who) then for _, p in ipairs(War.Keys(e.by)) do Reach(s, p, "PROTECT") end end
		end
	end
	b.watch = left
end)
War.Hook("ambition", "turn", function(s, world, acts)
	for _, p in ipairs(world.Majors()) do
		local r = LookAt(s, p)
		if r.reach then
			local a = INFO[r.key]
			local gold = a.big and H.BIG or H.SMALL
			table.insert(acts, { act = "PAY", to = p, amount = gold })
			if a.big then r.bonus = (r.bonus or 0) + H.POINTS end
			r.done[a.key] = world.Turn()
			War.Tell(s, { turn = world.Turn(), result = "AMBITION", by = p, key = a.key, gold = gold })
			Drop(r)
		end
		for _, id in ipairs(War.Keys(r.kills or {})) do if not War.Get(s, id) then r.kills[id] = nil end end
	end
end)

-- Computers choose at once, and what they chose steers what they want. A player's choice never shows in what a computer does.
War.Hook("ambition", "join", function(s, world)
	for _, p in ipairs(world.Majors()) do if not world.Human(p) then
		local r, offers = LookAt(s, p), War.AmbitionOffers(s, world, p)
		if #offers > 0 and (not r.key or not r.reach and not Possible(s, world, p, r.key)) then
			local pick = offers[(p + #War.Keys(r.done)) % #offers + 1]      -- not the same for everybody
			for n = #offers, 1, -1 do if offers[n].own then pick = offers[n] end end
			Choose(s, world, p, pick.key)
		end
	end end
end)
War.Hook("ambition", "want", function(d, s, world, p, owner, x, y)
	local key = not world.Human(p) and LookAt(s, p).key
	if not key then return d end
	if key == "BACK" then local l = Look(s).lost[War.Key(x, y)]; return l and l[p] and math.min(d, -95) or d end
	local px, py = Place(s, world, p, key)
	if px then return px == x and py == y and math.min(d, -95) or d end
	if key == "WEST" and WEST[world.Civ(owner)] then return d - 20 end
	if key == "TWO" or key == "CRISIS" then return d - 10 end
	return d
end)
War.Hook("ambition", "vote", function(n, s, world, p, d)
	local key = not world.Human(p) and LookAt(s, p).key
	if not key or d.kind ~= "CITY" then return n end
	local x, y = Place(s, world, p, key)
	local l = Look(s).lost[d.key]
	if key == "BACK" and l and l[p] or x == d.x and y == d.y then return n + 3 end
	if d.by == p and (key == "TWO" or key == "WEST" and WEST[world.Civ(d.from)]) then return n + 2 end
	return n
end)
