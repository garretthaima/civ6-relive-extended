-- Crises and revenge: claims on cities, demands without a war, protection, and what losers do later. See war/PARTS.md.
-- s.crisis: began, nextId, list (running crises), claims (built), asked[team], lost[p], off["team/x:y"], favour["p/team"] (points promised after backing down),
--   truce["low:high"] (after a crisis, by team), alarm[team] (until when Britain and France are alarmed), guards (who protects whom), calls (protected countries under attack), got and saved. s.revenge: claims["x:y"], was["p:team"] (made peace in this round of wars).
-- "ends" is the first turn on which something no longer holds ("until" is a reserved word in Lua).
-- For the ambitions, newest first and never changed later:
--   s.crisis.got = { { by, from, x, y, turn } }: by got the city through a crisis. It is written before the "ceded" event reaches ReliveWarHome.lua, and only crises cause that event.
--   s.crisis.saved = { { by, of, team, turn, how } }: by protected the country "of" against that team, and it kept its cities.
--     how: BACKDOWN (the team gave up its demand), WAR (by fought for it, and the war is over).
--   War.GotCity(s, p, since) and War.KeptSafe(s, p, since) look there: true if it happened on turn "since" or later.
local R = War.R
local N = {
	WORTH = 35, WANT = -50,      -- a claimed city as a war goal; WANT: how much a computer wants it (see "want" in PARTS.md): after the claims it starts with, before everything else
	BUILD = 10, BUILT = 30, REACH = 5, REVENGE = 50,      -- turns to build a claim and how long it lasts; how far from an own city; how long a revenge claim lasts
	EARLY = 15, AGAIN = 20, LOST = 20, MOST = 2,      -- first turn with demands; turns between two demands of a side; how long an owner is left alone after losing a city; crises at a time
	ANSWER = 3, TRIES = 10,      -- turns to answer and to decide; how long something the game refuses is tried before the crisis ends without result, or it would block the others forever
	OFF = 30, FAVOUR = 10, FAVOUR_TURNS = 30, TRUCE = 10, GUARD = 30,
	HEAT_ASK = 4, HEAT_CEDED = 16, HEAT_BROKEN = 16,      -- in halves; BROKEN: attacking in spite of the truce after a crisis, on top of the war itself
	REFUSE = 150, GIVE = 250, DARE = 130, DARE_REVENGE = 100,      -- strength in percent of the owner's side
	DAYS = 12, STEP = 5,      -- a computer country looks for a demand once in 12 turns, each on another turn
	RICH = 3, BUILD_AGAIN = 40,      -- a computer builds a claim if it has three times the price, and 40 turns after the last one
	UNLISTED = 80, HISTORY = 24,      -- UNLISTED: usual tension for a country that is in no stage; HISTORY: how many entries got and saved keep
}
War.CRISIS = N
local HISTORIC = {
	CIVILIZATION_GERMANY = { 101, 46 }, CIVILIZATION_RUSSIA = { 101, 46 }, CIVILIZATION_RWW_USSR = { 101, 46 },      -- Krakow
	CIVILIZATION_ROME = { 92, 37 },      -- Trieste
	CIVILIZATION_FRANCE = { 89, 45 }, CIVILIZATION_RWW_FREE_FRANCE = { 89, 45 },      -- Munich
	CIVILIZATION_RWW_AUSTRIA_HUNGARY = { 86, 40 },      -- Milan
	CIVILIZATION_OTTOMAN = { 117, 6 },      -- Alexandria
}
War.HISTORIC = HISTORIC
local AXIS = { CIVILIZATION_GERMANY = true, CIVILIZATION_ROME = true }
local PROTECTORS = { CIVILIZATION_ENGLAND = true, CIVILIZATION_FRANCE = true, CIVILIZATION_RWW_FREE_FRANCE = true }
local RANK = { REVENGE = 3, HISTORIC = 2, BUILT = 1 }

-- ===== Small helpers
local Key, Members, HasHuman = War.Key, War.Members, War.HasHuman
local function Lives(world, p) for _, m in ipairs(world.Majors()) do if m == p then return true end end return false end
local function Whole(...) for i = 1, select("#", ...) do local v = select(i, ...) if type(v) ~= "number" or v ~= math.floor(v) then return false end end return true end
local function Holder(world, x, y) local o = world.CityOwner(x, y) return o and o >= 0 and Lives(world, o) and o or nil end      -- only if a living major country has it
local function Any(list, f) for _, v in ipairs(list) do if f(v) then return true end end return false end
local function Keep(list, f) local out = {} for _, v in ipairs(list) do if f(v) then table.insert(out, v) end end return out end
local function Note(list, item) table.insert(list, 1, item) while #list > N.HISTORY do table.remove(list) end end
local function State(s, world)
	s.crisis = s.crisis or { began = world.Turn(), nextId = 1, list = {}, claims = {}, built = {}, asked = {}, lost = {}, off = {}, favour = {}, truce = {}, alarm = {}, guards = {}, calls = {}, got = {}, saved = {} }
	return s.crisis
end
local function Grudges(s) s.revenge = s.revenge or { claims = {}, was = {} } return s.revenge end
local function Crisis(s) return War.On(s, "crisis") and s.crisis or nil end
local function News(s, world, code, by, from, x, y, more)
	local item = { turn = world.Turn(), result = code, by = by, from = from, x = x, y = y }
	for k, v in pairs(more or {}) do item[k] = v end
	War.Tell(s, item)
end
local function AtWar(s, world, team) return Any(s.wars, function(w) return w.teams[1] == team or w.teams[2] == team end) end
local function Against(s, world, a, b) return Any(s.wars, function(w) return w.teams[1] == a and w.teams[2] == b or w.teams[1] == b and w.teams[2] == a end) end      -- by team
local function Pairs(world, a, b, f)      -- does this hold for any two members of the two teams?
	return Any(Members(world, a), function(p) return Any(Members(world, b), function(q) return f(p, q) end) end)
end
local function Moves(acts, x, y) return Any(acts, function(a) return (a.act == "GIVE" or a.act == "CEDE") and a.x == x and a.y == y end) end      -- this turn's list already hands the city over
local function Planned(world, acts, a, b)      -- a war between the two teams, or a city handed over between them, is already in this turn's list
	return Any(acts, function(e)
		local one, two
		if e.act == "JOIN" or e.act == "HELP" then one, two = world.Team(e.by), e.team
		elseif e.act == "ATTACK" then one, two = world.Team(e.by), world.Team(e.against)
		elseif e.act == "CEDE" then one, two = world.Team(e.from), world.Team(e.to) end
		return one == a and two == b or one == b and two == a
	end)
end

-- ===== Claims
local function ClaimOf(s, world, p, x, y)      -- p's own claim on this place, whoever holds it: the best kind, and when it ends
	local now = world.Turn()
	local r = War.On(s, "revenge") and s.revenge and s.revenge.claims[Key(x, y)]
	if r and r.by == p and now < r.ends then return "REVENGE", r.ends end
	if not War.On(s, "crisis") then return end
	local h = HISTORIC[world.Civ(p)]
	if h and h[1] == x and h[2] == y then return "HISTORIC" end
	local last
	for _, c in ipairs(s.crisis and s.crisis.claims or {}) do if c.by == p and c.x == x and c.y == y and now >= c.ready and now < c.ends then last = math.max(last or 0, c.ends) end end
	if last then return "BUILT", last end
end
function War.Claims(s, world, p)      -- valid now: { x, y, owner, kind, ends }; each city once; ends is nil for a historic claim. The city is in the hands of another side.
	local out, seen, places = {}, {}, {}
	if not Lives(world, p) then return out end
	if War.On(s, "revenge") and s.revenge then for _, k in ipairs(War.Keys(s.revenge.claims)) do table.insert(places, s.revenge.claims[k]) end end
	if War.On(s, "crisis") then
		local h = HISTORIC[world.Civ(p)]
		if h then table.insert(places, { x = h[1], y = h[2] }) end
		for _, c in ipairs(s.crisis and s.crisis.claims or {}) do table.insert(places, c) end
	end
	for _, c in ipairs(places) do
		local k, kind, ends = Key(c.x, c.y), ClaimOf(s, world, p, c.x, c.y)
		local o = kind and not seen[k] and Holder(world, c.x, c.y)
		if o and world.Team(o) ~= world.Team(p) then seen[k] = true; table.insert(out, { x = c.x, y = c.y, owner = o, kind = kind, ends = ends }) end
	end
	return out
end
function War.HasClaim(s, world, team, x, y)      -- true and the best kind, if anybody in this team has a claim on the city
	local o = Holder(world, x, y)
	if not o or world.Team(o) == team then return false end
	local best
	for _, p in ipairs(Members(world, team)) do local kind = ClaimOf(s, world, p, x, y); if kind and (not best or RANK[kind] > RANK[best]) then best = kind end end
	return best ~= nil, best
end
function War.ClaimBuilding(s, world, p)      -- the claim p is working on: { x, y, ready }, or nil
	for _, c in ipairs(Crisis(s) and s.crisis.claims or {}) do if c.by == p and world.Turn() < c.ready then return { x = c.x, y = c.y, ready = c.ready } end end
end
function War.CanBuildClaim(s, world, p, x, y)
	if not War.On(s, "crisis") then return false, "OFF" end
	if not Whole(x, y) or not Lives(world, p) then return false, "GONE" end
	local o = Holder(world, x, y)
	if not o then return false, "GONE" end
	if world.Team(o) == world.Team(p) then return false, "OWN" end
	if War.ClaimBuilding(s, world, p) then return false, "BUILDING" end      -- one at a time; also stops a double click
	if War.HasClaim(s, world, world.Team(p), x, y) then return false, "HAVE" end
	for _, m in ipairs(Members(world, world.Team(p))) do local b = War.ClaimBuilding(s, world, m); if b and b.x == x and b.y == y then return false, "HAVE" end end      -- a teammate is working on it
	if world.Capital(o) == Key(x, y) then return false, "CAPITAL" end      -- it would bring nothing: a capital cannot be demanded and is worth more anyway
	if not Any(world.Cities(p), function(c) return world.Distance(c.x, c.y, x, y) <= N.REACH end) then return false, "FAR" end
	if world.Gold(p) < math.floor(world.ClaimPrice(p)) then return false, "GOLD" end
	return true
end
local function Build(s, world, p, x, y)
	local c, now = State(s, world), world.Turn()
	table.insert(c.claims, { by = p, x = x, y = y, ready = now + N.BUILD, ends = now + N.BUILD + N.BUILT })
	c.built[p] = now
	return { act = "CHARGE", from = p, amount = math.floor(world.ClaimPrice(p)) }
end

-- ===== Protection and strength
local function StaysOut(s, world, by, team)      -- the reasons for which a protector does not come
	return HasHuman(world, world.Team(by)) or Any(Members(world, team), function(q) return world.Allied(by, q) end)
end
function War.Protected(s, world)      -- { by = protector, of = protected country, team = against this team, ends }
	local out = {}
	for _, g in ipairs(s.joining and Crisis(s) and s.crisis.guards or {}) do
		if world.Turn() < g.ends and Lives(world, g.by) and Lives(world, g.of) then table.insert(out, { by = g.by, of = g.of, team = g.team, ends = g.ends }) end
	end
	return out
end
local function Strengths(s, world, team, owner)      -- the side that demands, and the owner's side with the protectors that would come
	local mine, theirs, power = 0, 0, s.power or {}
	for _, p in ipairs(Members(world, team)) do mine = mine + (power[p] or 0) end
	for _, p in ipairs(Members(world, world.Team(owner))) do theirs = theirs + (power[p] or 0) end
	for _, g in ipairs(War.Protected(s, world)) do if g.of == owner and g.team == team and not StaysOut(s, world, g.by, team) and world.Turn() >= War.TruceEnd(s, world, g.by, team) then theirs = theirs + (power[g.by] or 0) end end
	return mine, theirs
end
local function Enough(s, world, team, owner, percent) local a, b = Strengths(s, world, team, owner) return a > 0 and a * 100 >= b * percent end
local function Holds(world, of, held)      -- does this country's side still have all these cities?
	return Any(held, function() return true end) and not Any(held, function(c) local o = Holder(world, c.x, c.y) return not o or world.Team(o) ~= world.Team(of) end)
end
local function Saved(s, world, g, how) Note(s.crisis.saved, { by = g.by, of = g.of, team = g.team, turn = world.Turn(), how = how }) end
local function Watch(s, world, team)      -- protects everybody who holds a city this team has a claim on, until the alarm is over. Asked again every turn, because claims can come later. Returns the first protector.
	local c, owners, held = State(s, world), {}, {}
	for _, m in ipairs(Members(world, team)) do for _, claim in ipairs(War.Claims(s, world, m)) do
		local o = claim.owner
		if not held[o] then held[o] = {}; table.insert(owners, o) end
		if not Any(held[o], function(h) return h.x == claim.x and h.y == claim.y end) then table.insert(held[o], { x = claim.x, y = claim.y }) end
	end end
	table.sort(owners)
	local first
	for _, by in ipairs(world.Majors()) do if PROTECTORS[world.Civ(by)] and world.Team(by) ~= team then for _, of in ipairs(owners) do if world.Team(of) ~= world.Team(by) then
		c.guards = Keep(c.guards, function(g) return g.by ~= by or g.of ~= of or g.team ~= team or g.ends > c.alarm[team] end)
		local list = {} for _, h in ipairs(held[of]) do table.insert(list, { x = h.x, y = h.y }) end
		if not Any(c.guards, function(g) return g.by == by and g.of == of and g.team == team end) then table.insert(c.guards, { by = by, of = of, team = team, ends = c.alarm[team], held = list }) end
		first = first or by
	end end end end
	return first
end
local function Protect(s, world, winner)      -- after Germany or Italy got a city through a crisis
	if not AXIS[world.Civ(winner)] or not s.joining then return end
	State(s, world).alarm[world.Team(winner)] = world.Turn() + N.GUARD
	local first = Watch(s, world, world.Team(winner))
	if first then News(s, world, "PROTECTS", first, winner) end      -- one line for all of them; War.Protected has the details
end

-- ===== Demands
function War.Refused(s, world, a, b)      -- has b's side just refused a demand of a's side?
	return s.crisis ~= nil and Any(s.crisis.list, function(c) return (c.state == "REFUSED" or c.state == "WAR") and world.Team(c.by) == world.Team(a) and world.Team(c.owner) == world.Team(b) end)
end
function War.Crises(s)      -- { id, by, owner, x, y, turn, state, since, ends }. state: ASKED (the owner has to answer), YIELDED, REFUSED (the one who demanded has to decide), WAR (declared, but the game has not started it yet); ends: when the time to answer or decide is over
	local out = {}
	for _, c in ipairs(Crisis(s) and s.crisis.list or {}) do
		table.insert(out, { id = c.id, by = c.by, owner = c.owner, x = c.x, y = c.y, turn = c.turn, state = c.state, since = c.since, ends = (c.state == "ASKED" or c.state == "REFUSED") and c.since + N.ANSWER or nil })
	end
	return out
end
function War.CanDemand(s, world, p, x, y)
	if not War.On(s, "crisis") then return false, "OFF" end
	if not Whole(x, y) or not Lives(world, p) then return false, "GONE" end
	local o = Holder(world, x, y)
	if not o then return false, "GONE" end
	local c, now, mine, theirs = s.crisis, world.Turn(), world.Team(p), world.Team(o)
	if mine == theirs then return false, "OWN" end
	local claimed, kind = War.HasClaim(s, world, mine, x, y)
	if not claimed then return false, "NOCLAIM" end
	if world.Capital(o) == Key(x, y) then return false, "CAPITAL" end
	if #world.Cities(o) <= 1 then return false, "LAST" end
	if not world.Met(p, o) then return false, "UNMET" end
	if Pairs(world, mine, theirs, world.Friends) then return false, "FRIEND" end      -- also a teammate's friendship: it would be a war of the whole side
	if now < War.TruceEnd(s, world, p, theirs) then return false, "TRUCE" end
	if AtWar(s, world, mine) then return false, "WAR" end
	if kind ~= "REVENGE" and AtWar(s, world, theirs) then return false, "OWNERWAR" end
	if not c or now - c.began < N.EARLY then return false, "EARLY" end
	if c.lost[o] and now - c.lost[o] < N.LOST then return false, "LOST" end
	if c.asked[mine] and now - c.asked[mine] < N.AGAIN then return false, "AGAIN" end
	if now < (c.off[mine .. "/" .. Key(x, y)] or 0) then return false, "OFFLIMITS" end
	if Any(c.list, function(e) return e.x == x and e.y == y end) then return false, "RUNNING" end
	if #c.list >= N.MOST or not HasHuman(world, mine) and Any(c.list, function(e) return e.computer end) then return false, "FULL" end
	return true
end
function War.CrisisMood(s, world, p, x, y)      -- what the screen may say; nil if there is nobody to ask
	local o = Holder(world, x, y)
	if not o or world.Team(o) == world.Team(p) then return nil end
	if HasHuman(world, world.Team(o)) then return "EITHER" end
	if not Enough(s, world, world.Team(p), o, N.REFUSE) then return "REFUSE" end
	return Enough(s, world, world.Team(p), o, N.GIVE) and "GIVE" or "EITHER"
end
local function Breaking(c)      -- the hidden breaking point between the two limits: the same on every computer and fixed for this crisis, but no player can read it off the screen
	local h = 20011
	for _, v in ipairs({ c.owner, c.by, c.x, c.y, c.id, c.turn, 7, 11 }) do h = (h * 48271 + v * 7919 + 13) % 2147483647 end
	return N.REFUSE + 1 + math.floor(h / 64) % (N.GIVE - N.REFUSE - 1)
end
local function Drop(s, c) s.crisis.list = Keep(s.crisis.list, function(e) return e.id ~= c.id end) end
local function Over(s, world, c) Drop(s, c); News(s, world, "CRISIS_OVER", c.by, c.owner, c.x, c.y) end      -- without result
local function Void(s, world, c)      -- passing the city to a teammate is no way out: the crisis goes with it
	return not Lives(world, c.by) or not Lives(world, c.owner) or not Holder(world, c.x, c.y) or world.Team(world.CityOwner(c.x, c.y)) ~= world.Team(c.owner) or Against(s, world, world.Team(c.by), world.Team(c.owner))
end
local function Core(world, c) return world.Capital(c.owner) == Key(c.x, c.y) or #world.Cities(c.owner) <= 1 end      -- it may have become the capital or the last city since the demand
local function Leaving(world, acts, o)      -- one of the country's cities goes to somebody else this turn: only next turn is it known what it has left
	return Any(world.Cities(o), function(t) return Moves(acts, t.x, t.y) end)
end
local function Voted(s, c) return Any(s.wars, function(w) return w.conference and Any(w.conference.demands, function(d) return d.key == Key(c.x, c.y) end) end) end
local function Reply(s, world, c, yes)
	c.state, c.since = yes and "YIELDED" or "REFUSED", world.Turn()
	News(s, world, yes and "CRISIS_YIELDED" or "CRISIS_REFUSED", c.owner, c.by, c.x, c.y)
end
local function Judge(s, world, c) Reply(s, world, c, Enough(s, world, world.Team(c.by), c.owner, Breaking(c))) end      -- a computer owner answers at once
local function Demand(s, world, p, x, y)
	local c, now, team = State(s, world), world.Turn(), world.Team(p)
	local _, kind = War.HasClaim(s, world, team, x, y)
	local e = { id = c.nextId, by = p, owner = world.CityOwner(x, y), x = x, y = y, turn = now, since = now, state = "ASKED", computer = not HasHuman(world, team), revenge = kind == "REVENGE" }
	c.nextId, c.asked[team] = c.nextId + 1, now
	table.insert(c.list, e)
	War.Blame(s, p, N.HEAT_ASK)
	News(s, world, "CRISIS_ASKED", p, e.owner, x, y)
	if not HasHuman(world, world.Team(e.owner)) then Judge(s, world, e) end
end
local function BackDown(s, world, e)
	local c, now, team = s.crisis, world.Turn(), world.Team(e.by)
	c.off[team .. "/" .. Key(e.x, e.y)] = now + N.OFF
	c.favour[e.owner .. "/" .. team] = now + N.FAVOUR_TURNS
	for _, g in ipairs(War.Protected(s, world)) do if g.of == e.owner and g.team == team then Saved(s, world, g, "BACKDOWN") end end
	Drop(s, e)
	News(s, world, "CRISIS_BACKED", e.by, e.owner, e.x, e.y)
end
local function Fight(world, e, p)      -- the crisis stays in the list until the war has really begun
	e.state, e.since, e.who = "WAR", world.Turn(), p
	return { act = "ATTACK", by = p, against = e.owner }
end

-- ===== The players' choices
local function Mine(s, world, p, k, side, ...)      -- the crisis with this number, if p is on that side of it and it is in one of these states
	if not Crisis(s) or not Whole(k.Id) or not Lives(world, p) then return end
	for _, e in ipairs(s.crisis.list) do if e.id == k.Id and world.Team(e[side]) == world.Team(p) and not Void(s, world, e) then
		for _, state in ipairs({ ... }) do if e.state == state then return e end end
	end end
end
local function Command(name, f) War.Commands[name] = { part = "crisis", f = f } end
Command("DEMAND", function(s, world, p, k) if not War.CanDemand(s, world, p, k.X, k.Y) then return false end Demand(s, world, p, k.X, k.Y) return true, {} end)
Command("CLAIM", function(s, world, p, k) if not War.CanBuildClaim(s, world, p, k.X, k.Y) then return false end return true, { Build(s, world, p, k.X, k.Y) } end)
Command("YIELD", function(s, world, p, k) local e = Mine(s, world, p, k, "owner", "ASKED") if not e then return false end Reply(s, world, e, true) return true, {} end)
Command("REFUSE", function(s, world, p, k) local e = Mine(s, world, p, k, "owner", "ASKED") if not e then return false end Reply(s, world, e, false) return true, {} end)
Command("FIGHT", function(s, world, p, k) local e = Mine(s, world, p, k, "by", "REFUSED") if not e or not War.MayDeclare(s, world, p) then return false end return true, { Fight(world, e, p) } end)
Command("BACKDOWN", function(s, world, p, k) local e = Mine(s, world, p, k, "by", "REFUSED", "WAR") if not e then return false end BackDown(s, world, e) return true, {} end)      -- WAR: the game has not let the war begin, so there is still time

-- ===== Each turn
local function Calls(s, world)      -- protected countries under attack: who really fought for them, and what came of it
	local now = world.Turn()
	s.crisis.calls = Keep(s.crisis.calls, function(c)
		if not Lives(world, c.by) or not Lives(world, c.of) then return false end
		if Against(s, world, world.Team(c.by), c.team) then c.fought = true end
		if War.Get(s, c.war) then return true end
		if not c.over then c.over = now return c.fought end      -- the cities change hands only after this, so look again next turn
		if Holds(world, c.of, c.held) then Saved(s, world, c, "WAR") end
		return false
	end)
end
local function Guards(s, world)
	local now = world.Turn()
	s.crisis.guards = Keep(s.crisis.guards, function(g)
		if not Lives(world, g.by) or not Lives(world, g.of) then return false end
		return now < g.ends      -- time that just ran out is nothing to be proud of: only a demand or an attack that failed counts as protecting
	end)
end
local function Tidy(s, world)
	local c, now = s.crisis, world.Turn()
	for _, t in ipairs({ c.off, c.favour, c.truce }) do for _, k in ipairs(War.Keys(t)) do if now >= t[k] then t[k] = nil end end end
	c.claims = Keep(c.claims, function(e)
		if now >= e.ends or not Lives(world, e.by) or not world.CityOwner(e.x, e.y) then return false end
		if now == e.ready then News(s, world, "CLAIM_READY", e.by, Holder(world, e.x, e.y), e.x, e.y) end
		return true
	end)
end
local function Best(s, world, p, list)      -- what p wants most; an ambition can change that through "want"
	for _, e in ipairs(list) do e.d = War.Change("want", 50, s, world, p, e.owner, e.x, e.y) end
	table.sort(list, function(a, b) if a.d ~= b.d then return a.d < b.d elseif a.x ~= b.x then return a.x < b.x end return a.y < b.y end)
	return list[1]
end
local function Computer(s, world, p, acts)      -- one demand or one claim
	local c, now, team = s.crisis, world.Turn(), world.Team(p)
	if HasHuman(world, team) or now - c.began < N.EARLY or (now - c.began + p * N.STEP) % N.DAYS ~= 0 then return end
	if War.Worst(s, world, team) >= R.TIRED or not War.MayDeclare(s, world, p) then return end
	local list = Keep(War.Claims(s, world, p), function(e)
		return not Moves(acts, e.x, e.y) and War.CanDemand(s, world, p, e.x, e.y) and Enough(s, world, team, e.owner, e.kind == "REVENGE" and N.DARE_REVENGE or N.DARE)
	end)
	local e = Best(s, world, p, list)
	if e then Demand(s, world, p, e.x, e.y) return end
	if AtWar(s, world, team) or c.built[p] and now - c.built[p] < N.BUILD_AGAIN or world.Gold(p) < N.RICH * world.ClaimPrice(p) then return end
	for _, o in ipairs(world.Majors()) do
		if world.Team(o) ~= team and world.Met(p, o) and #world.Cities(o) > 1 and not Pairs(world, team, world.Team(o), world.Friends) and Enough(s, world, team, o, N.DARE) then
			for _, t in ipairs(world.Cities(o)) do if not Moves(acts, t.x, t.y) and War.CanBuildClaim(s, world, p, t.x, t.y) then table.insert(list, { owner = o, x = t.x, y = t.y }) end end
		end
	end
	e = Best(s, world, p, list)
	if e then table.insert(acts, Build(s, world, p, e.x, e.y)) end
end
War.Hook("crisis", "turn", function(s, world, acts)
	local now = world.Turn()
	local c = State(s, world)
	Tidy(s, world); Calls(s, world); Guards(s, world)
	if s.joining then for _, team in ipairs(War.Keys(c.alarm)) do if now < c.alarm[team] then Watch(s, world, team) else c.alarm[team] = nil end end end
	for _, e in ipairs(s.crisis.list) do      -- a crisis that ends is taken out of a new list, so this one stays whole
		local waited, team = now - e.since, world.Team(e.by)
		if not Void(s, world, e) then e.owner = world.CityOwner(e.x, e.y) end
		if Void(s, world, e) or (e.state == "ASKED" or e.state == "YIELDED") and Core(world, e) or (e.state == "YIELDED" or e.state == "WAR") and waited >= N.TRIES then Over(s, world, e)
		elseif e.state == "ASKED" then
			if not HasHuman(world, world.Team(e.owner)) then Judge(s, world, e) elseif waited >= N.ANSWER then Reply(s, world, e, false) end      -- the first: its player left the game
		elseif e.state == "YIELDED" then
			if not Leaving(world, acts, e.owner) and not Voted(s, e) then table.insert(acts, { act = "CEDE", x = e.x, y = e.y, from = e.owner, to = e.by }) end
		elseif e.state == "REFUSED" then
			if HasHuman(world, team) then if waited >= N.ANSWER then BackDown(s, world, e) end
			elseif waited > 0 then
				if War.MayDeclare(s, world, e.by) and Enough(s, world, team, e.owner, e.revenge and N.DARE_REVENGE or N.DARE) then table.insert(acts, Fight(world, e, e.by)) else BackDown(s, world, e) end
			end
		elseif e.state == "WAR" and not Planned(world, acts, team, world.Team(e.owner)) then
			local p = Lives(world, e.who) and e.who or e.by
			if War.MayDeclare(s, world, p) then table.insert(acts, { act = "ATTACK", by = p, against = e.owner }) end
		end
	end
	for _, p in ipairs(world.Majors()) do Computer(s, world, p, acts) end
end)
War.Hook("crisis", "taken", function(s, world, w, new, old, x, y)
	State(s, world)
	for _, e in ipairs(s.crisis.list) do if e.x == x and e.y == y then Over(s, world, e) end end
end)
War.Hook("crisis", "demand", function(s, world, w, d, result) if result == "WON" or result == "KEPT" then State(s, world).lost[d.from] = world.Turn() end end)
War.Hook("crisis", "ceded", function(s, world, new, old, x, y)
	local c, now = State(s, world), world.Turn()
	for _, e in ipairs(c.list) do if e.state == "YIELDED" and e.x == x and e.y == y and e.by == new then
		local a, b = world.Team(new), world.Team(old)
		local pair = math.min(a, b) .. ":" .. math.max(a, b)
		Drop(s, e)
		s.truce[pair] = math.max(s.truce[pair] or 0, now + N.TRUCE)
		c.truce[pair] = now + N.TRUCE
		c.lost[old] = now
		Note(c.got, { by = new, from = old, x = x, y = y, turn = now })
		War.Blame(s, new, N.HEAT_CEDED)
		News(s, world, "CRISIS_CEDED", new, old, x, y)
		Protect(s, world, new)
	end end
end)
War.Hook("crisis", "begin", function(s, world, w)
	local c, now, a, b = State(s, world), world.Turn(), w.teams[1], w.teams[2]
	for _, e in ipairs(c.list) do
		local by, owner = world.Team(e.by), world.Team(e.owner)
		if by == a and owner == b and not w.joined and (e.state == "WAR" or e.state == "REFUSED") then Drop(s, e); News(s, world, "CRISIS_WAR", e.by, e.owner, e.x, e.y)      -- REFUSED: declared with the game's own button
		elseif by == a and owner == b or by == b and owner == a then Over(s, world, e) end
	end
	local pair = math.min(a, b) .. ":" .. math.max(a, b)
	if not w.joined and now < (c.truce[pair] or 0) then      -- the game can't stop a player from attacking the country that has just given in, so it costs something
		if not w.uncounted then War.Blame(s, w.who[1], N.HEAT_BROKEN) end
		local p = Lives(world, w.who[2]) and w.who[2] or Members(world, b)[1]
		if p then War.Earn(w, p, N.FAVOUR) end
		News(s, world, "TRUCE_BROKEN", w.who[1], w.who[2], nil, nil, { uncounted = w.uncounted })
	end
	c.truce[pair] = nil
	for side = 1, 2 do for _, p in ipairs(Members(world, w.teams[side])) do      -- what somebody who backed down owes
		local k = p .. "/" .. w.teams[3 - side]
		if c.favour[k] then if now < c.favour[k] then War.Earn(w, p, N.FAVOUR) end c.favour[k] = nil end
	end end
	if not w.joined and not w.defends then for _, g in ipairs(War.Protected(s, world)) do if g.team == a and world.Team(g.of) == b then      -- an attack on a protected country. The promise holds now, even if the protection runs out before the protector gets into the war.
		local held = {}
		for _, e in ipairs(c.guards) do if e.by == g.by and e.of == g.of and e.team == g.team then for _, h in ipairs(e.held) do table.insert(held, { x = h.x, y = h.y }) end end end
		table.insert(c.calls, { by = g.by, of = g.of, team = a, war = w.id, held = held, fought = false })
		if HasHuman(world, world.Team(g.by)) then News(s, world, "PROTECT_CALL", g.by, w.who[1], nil, nil, { of = g.of }) end
	end end end
end)
War.Hook("crisis", "join", function(s, world, acts)
	if not s.joining then return end
	for _, c in ipairs(State(s, world).calls) do
		local w, own = War.Get(s, c.war), world.Team(c.by)
		if w and not c.fought and not c.stays and not w.conference and not w.agreed and not HasHuman(world, own) then
			if StaysOut(s, world, c.by, c.team) or Against(s, world, own, world.Team(c.of)) then c.stays = true      -- for this war
			elseif world.Turn() >= War.TruceEnd(s, world, c.by, c.team) and War.MayDeclare(s, world, c.by) and not Planned(world, acts, own, c.team) then table.insert(acts, { act = "JOIN", by = c.by, team = c.team, promise = true }) end      -- again next turn if the game refuses
		end
	end
end)

-- ===== Revenge
local function Grudge(s, world, holder, x, y)      -- the first owner of a city that another side has after a peace or a crisis
	local k = Key(x, y)
	local first = s.origin and s.origin[k]
	if not first or not Lives(world, first) or world.Team(first) == world.Team(holder) then return end
	local claims = Grudges(s).claims
	if not claims[k] then News(s, world, "REVENGE_CLAIM", first, holder, x, y) end
	claims[k] = { by = first, x = x, y = y, ends = world.Turn() + N.REVENGE }
end
War.Hook("revenge", "demand", function(s, world, w, d, result) if d.kind == "CITY" and (result == "WON" or result == "KEPT") then Grudge(s, world, d.by, d.x, d.y) end end)
War.Hook("revenge", "ceded", function(s, world, new, old, x, y) Grudge(s, world, new, x, y) end)
War.Hook("revenge", "turn", function(s, world, acts)
	local claims = Grudges(s).claims
	for _, k in ipairs(War.Keys(claims)) do
		local c = claims[k]
		local o = world.CityOwner(c.x, c.y)
		local back = o and o >= 0 and world.Team(o) == world.Team(c.by) and not Any(s.wars, function(w) return w.taken[k] ~= nil end) and not Moves(acts, c.x, c.y)      -- a city that is only occupied can still be given away at the conference, or in this very turn
		if not o or back or world.Turn() >= c.ends or not Lives(world, c.by) then claims[k] = nil end
	end
end)
function War.RevengeAt(s, world, p, team)      -- the tension from which p joins a war that this team started, because of its revenge claim, if a country of that team is the main threat; nil if p has no claim, or never joins by itself
	if not War.On(s, "revenge") or not s.joining or not Lives(world, p) or world.Team(p) == team or HasHuman(world, world.Team(p)) then return end
	if not Any(War.Claims(s, world, p), function(c) return c.kind == "REVENGE" and world.Team(c.owner) == team end) then return end
	local i = War.Listed(world.Civ(p))
	return math.floor((i and War.STAGES[i].at or N.UNLISTED) / 2)
end
War.Hook("revenge", "join", function(s, world, acts)
	local was, now, seen, threat = Grudges(s).was, world.Turn(), {}, War.Threat(s, world)
	for _, a in ipairs(world.Majors()) do local team = world.Team(a); if not seen[team] then
		seen[team] = true
		local attacks, open = false, false
		for _, w in ipairs(s.wars) do if War.Aggressor(w, team) then attacks = true; open = open or not (w.conference or w.agreed) end end
		for _, p in ipairs(world.Majors()) do
			local k = p .. ":" .. team
			if not attacks then was[k] = nil      -- everybody has peace: the next war starts afresh
			elseif Against(s, world, world.Team(p), team) then was[k] = true      -- whoever was in it and made peace stays out
			elseif open and not was[k] and threat and world.Team(threat) == team then
				local at = War.RevengeAt(s, world, p, team)
				if at and War.Tension(s) >= at and now >= War.TruceEnd(s, world, p, team) and War.CanJoin(s, world, p, team) and not Planned(world, acts, world.Team(p), team)
					and Any(War.Claims(s, world, p), function(c) return c.kind == "REVENGE" and world.Team(c.owner) == team and not Moves(acts, c.x, c.y) end)      -- not over a city that goes back this very turn
					and not Pairs(world, world.Team(p), team, world.Allied) then table.insert(acts, { act = "JOIN", by = p, team = team, promise = true }) end
			end
		end
	end end
end)

-- ===== For both parts: a claimed city as a war goal. Asked twice if both are on, so the second time must change nothing.
for _, part in ipairs({ "crisis", "revenge" }) do
	War.Hook(part, "worth", function(n, s, world, p, target, x, y) return War.HasClaim(s, world, world.Team(p), x, y) and math.max(n, N.WORTH) or n end)
	War.Hook(part, "want", function(d, s, world, p, owner, x, y) return War.HasClaim(s, world, world.Team(p), x, y) and math.min(d, N.WANT) or d end)
end
-- For the ambitions, see the top
function War.GotCity(s, p, since) return Any(Crisis(s) and s.crisis.got or {}, function(g) return g.by == p and g.turn >= since end) end
function War.KeptSafe(s, p, since) return Any(Crisis(s) and s.crisis.saved or {}, function(g) return g.by == p and g.turn >= since end) end
