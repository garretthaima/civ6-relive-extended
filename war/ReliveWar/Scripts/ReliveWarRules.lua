-- The rules of the war system: goals, points, fatigue, the peace conference and world tension. See war/DESIGN.md.
-- Nothing in here calls Civ 6. The game is reached through "world" (facts) and through the list of actions that Turn returns, so tests can play it alone.
-- Everything is worked out in a fixed order and without random numbers, so every computer in a multiplayer game gets the same result.
War = {}
local R = {
	GOALS_ATTACKER = 5, GOALS_DEFENDER = 2, GOAL_TURNS = 3,      -- how many goals, and how long there is to choose them
	CITY = 25, CAPITAL = 40, UNITS = 16, UNITS_NEEDED = 8,      -- what a goal is worth
	KILL = 1, RETAKE = 10, REFUSED = 3,      -- other points
	FIRST_CONFERENCE = 10, ASK_AGAIN = 10, TIRED = 50, JOINER_TIRED = 25, BROKEN = 100, LAST_TURNS = 5, PATIENCE = 3,      -- JOINER_TIRED: when a country that joined because of tension accepts peace without demands; PATIENCE: turns after which an unanswered request counts as refused; LAST_TURNS: how long a war goes on once one side is worn out
	FAT_TURN = 1, FAT_REST = -2, FAT_LOSS = 2, FAT_KILL = -1, FAT_CITY_LOST = 10, FAT_CAPITAL_LOST = 30, FAT_CITY_TAKEN = -5,
	VOTE = 10,      -- the first vote on a demand; each further one costs this much more
	GOLD = 10, GOLD_TURNS = 30,
	DID_KILL = 1, DID_CITY = 5, SPOILS = 10, SPOILS_MOST = 300,      -- war contribution: for a destroyed unit and a captured city; gold for each point of it at the peace, and the most one country gets
	-- World tension is the sum of what each country did. Counted in halves, because in peace a country loses half a point a turn: 200 halves are 100.
	HEAT_MOST = 200, HEAT_WAR = 20, HEAT_CITY = 12, HEAT_KEPT = 16, HEAT_REST = -1,
	THREAT = 30, THREAT_LEAST = 20, LEAD = 10,      -- in halves: the score that makes a country the main threat, the score below which it stops being that, and the lead over other teams this takes
	STAGE_GAP = 5, TRUCE = 10,      -- turns between two stages of joining, and after a conference before a country may join against the same side again
	LOYAL_BACK = 10,      -- turns a city stays fully loyal after its first owner got it back
	NEWS = 12, NEWS_PARTS = 20,      -- how many results the screen can look back on; the second with one of the newer parts switched on
}
War.R = R
-- Real claims as places on the Relive Atlantic map: the enemy city closest to one of them, if it is near enough, is a computer country's first goal.
local CLAIMS = {
	CIVILIZATION_FRANCE = { { 84, 47 } },      -- Alsace-Lorraine
	CIVILIZATION_RWW_FREE_FRANCE = { { 84, 47 } },      -- the same, under de Gaulle
	CIVILIZATION_ROME = { { 92, 37 } },      -- Trieste
	CIVILIZATION_GERMANY = { { 100, 55 } },      -- the Polish corridor
	CIVILIZATION_RUSSIA = { { 114, 28 } },      -- Constantinople
	CIVILIZATION_RWW_POLAND = { { 97, 47 } },      -- Silesia
}
local CLAIM_DISTANCE = 6
-- Who joins against the main threat, whichever country that is, and at what world tension. It starts once the main threat fights a war that it started; nobody joins against a victim.
local AXIS = { CIVILIZATION_GERMANY = true, CIVILIZATION_ROME = true }
War.STAGES = {
	{ at = 20, civs = { CIVILIZATION_ENGLAND = true, CIVILIZATION_FRANCE = true, CIVILIZATION_RWW_FREE_FRANCE = true } },
	{ at = 40, civs = { CIVILIZATION_RWW_POLAND = true, CIVILIZATION_NORWAY = true } },
	{ at = 60, civs = { CIVILIZATION_RUSSIA = true, CIVILIZATION_RWW_USSR = true } },
	{ at = 80, civs = { CIVILIZATION_AMERICA = true } },
}

-- ===== Saving. The state is a plain table; it is stored in the game as text, always written in the same order.
local function Order(a, b)
	if type(a) == type(b) then return a < b end
	return type(a) == "number"
end
local function Keys(t) local k = {} for x in pairs(t) do table.insert(k, x) end table.sort(k, Order) return k end
War.Keys = Keys
function War.Pack(v)
	local t = type(v)
	if t == "table" then
		local out = { "{" }
		for _, k in ipairs(Keys(v)) do table.insert(out, War.Pack(k)); table.insert(out, War.Pack(v[k])) end
		table.insert(out, "}")
		return table.concat(out)
	elseif t == "number" then return "n" .. string.format("%d", v) .. ";"
	elseif t == "boolean" then return v and "y" or "x"
	elseif t == "string" then return "s" .. #v .. ":" .. v end
	error("cannot save a " .. t)
end
function War.Unpack(text)
	local at = 1
	local function Read()
		local c = text:sub(at, at); at = at + 1
		if c == "{" then
			local t = {}
			while text:sub(at, at) ~= "}" do
				if at > #text then error("the saved war is cut off") end
				local k = Read(); t[k] = Read()
			end
			at = at + 1
			return t
		elseif c == "n" then local e = text:find(";", at, true); local v = tonumber(text:sub(at, e - 1)); at = e + 1; return v
		elseif c == "y" then return true elseif c == "x" then return false
		elseif c == "s" then local e = text:find(":", at, true); local n = tonumber(text:sub(at, e - 1)); at = e + 1 + n; return text:sub(e + 1, e + n) end
		error("the saved war cannot be read")
	end
	return Read()
end

-- ===== Parts that can be switched on: crisis, home, ambition, revenge (ReliveWarCrisis.lua and ReliveWarHome.lua).
-- S.on lists the ones that are on. It is only written when a new game starts, so older saves, and games with all four off, have no S.on and stay exactly as they were.
-- A part hangs its rules on the places below. Each one is asked in the order in which it was added, and only if its part is on.
local hooks = {}
War.Commands = {}      -- what a player can choose in a part: name -> { part, function(s, world, p, k) returning ok and a list of actions }
function War.On(s, part) return s.on ~= nil and s.on[part] == true end
function War.Hook(part, place, f) hooks[place] = hooks[place] or {}; table.insert(hooks[place], { part = part, f = f }) end
local function Fire(place, s, ...) if s.on then for _, h in ipairs(hooks[place] or {}) do if s.on[h.part] then h.f(s, ...) end end end end      -- something happened
local function Change(place, value, s, ...) if s.on then for _, h in ipairs(hooks[place] or {}) do if s.on[h.part] then value = h.f(value, s, ...) end end end return value end      -- a value that a part may change
War.Fire, War.Change = Fire, Change

-- ===== Small helpers
function War.New() return { wars = {}, fat = {}, caps = {}, pay = {}, nextId = 1, score = {}, took = {}, first = {}, joined = {}, stages = {}, truce = {}, joining = true } end
local function Key(x, y) return x .. ":" .. y end
local function Tire(s, p, n) n = Change("fatigue", n, s, p); s.fat[p] = math.max(0, math.min(R.BROKEN, (s.fat[p] or 0) + n)) end
local function Blame(s, p, n)      -- world tension that this country causes; below 0: that it makes good
	s.score = s.score or {}
	local v = math.max(0, math.min(R.HEAT_MOST, (s.score[p] or 0) + n))
	s.score[p] = v > 0 and v or nil
end
local function Heat(s) local sum = 0 for _, n in pairs(s.score or {}) do sum = sum + n end return math.min(R.HEAT_MOST, sum) end
function War.Tension(s) return math.floor(Heat(s) / 2) end
function War.Score(s, p) return math.floor(((s.score or {})[p] or 0) / 2) end
function War.Upgrade(s)      -- a save from before every country had its own score: tension starts from nothing
	if not s.score then s.score, s.heat = {}, nil end
	s.took = s.took or {}
	return s
end
local function Earn(w, p, n) w.points[p] = (w.points[p] or 0) + n end
function War.Side(w, world, p) local t = world.Team(p); return t == w.teams[1] and 1 or t == w.teams[2] and 2 or nil end
function War.Between(s, world, a, b)
	local ta, tb = world.Team(a), world.Team(b)
	for _, w in ipairs(s.wars) do if (w.teams[1] == ta and w.teams[2] == tb) or (w.teams[1] == tb and w.teams[2] == ta) then return w end end
end
function War.Get(s, id) for _, w in ipairs(s.wars) do if w.id == id then return w end end end
local function Members(world, team) local out = {} for _, p in ipairs(world.Majors()) do if world.Team(p) == team then table.insert(out, p) end end return out end
local function Worst(s, world, team) local f = 0 for _, p in ipairs(Members(world, team)) do f = math.max(f, s.fat[p] or 0) end return f end
local function HasHuman(world, team) for _, p in ipairs(Members(world, team)) do if world.Human(p) then return true end end return false end

local function Worn(s, world)      -- notes when a side is worn out; recovering later does not stop that clock
	for _, w in ipairs(s.wars) do for side = 1, 2 do if not w.broken[side] and Worst(s, world, w.teams[side]) >= R.BROKEN then w.broken[side] = world.Turn() end end end
end
local function Heir(w, world, p, side) return world.Alive(p) and p or Members(world, w.teams[side])[1] end      -- points of a destroyed country go to its teammate

local function Tell(s, item)
	s.news = s.news or {}
	table.insert(s.news, 1, item)
	while #s.news > (s.on and R.NEWS_PARTS or R.NEWS) do table.remove(s.news) end
end

War.Tire, War.Blame, War.Earn, War.Members, War.Worst, War.HasHuman, War.Tell, War.Key = Tire, Blame, Earn, Members, Worst, HasHuman, Tell, Key

-- Contribution: what a country did in a war. Unlike points it is never spent. When several fight together, each gets gold for its own at the peace.
local function Did(w, p, n) w.did = w.did or {}; w.did[p] = (w.did[p] or 0) + n end
function War.Spoils(w, p) return math.min(R.SPOILS_MOST, ((w.did or {})[p] or 0) * R.SPOILS) end
function War.Joint(w, world, side) return #Members(world, w.teams[side]) > 1 or (w.together or {})[side] == true end      -- a team of two, or somebody else fought the same enemy at the same time
local function Together(s)
	for _, w in ipairs(s.wars) do for _, v in ipairs(s.wars) do for side = 1, 2 do for other = 1, 2 do
		if w.teams[3 - side] == v.teams[3 - other] and w.teams[side] ~= v.teams[other] then w.together = w.together or {}; w.together[side] = true end
	end end end end
end
local function Reward(s, world, w, acts)
	for side = 1, 2 do if War.Joint(w, world, side) then for _, p in ipairs(Members(world, w.teams[side])) do
		local gold = War.Spoils(w, p)
		if gold > 0 then table.insert(acts, { act = "SPOILS", to = p, amount = gold, war = w.id }); Tell(s, { turn = world.Turn(), result = "SPOILS", by = p, gold = gold }) end
	end end end
end

-- ===== War goals
local function CountGoals(w, side) local n = 0 for _, g in ipairs(w.goals) do if g.side == side then n = n + 1 end end return n end
function War.Lost(w, world, side, x, y)      -- a city this side lost in this war: retaking it has its own reward, so it is no goal
	local t = w.taken[Key(x, y)]
	return t ~= nil and War.Side(w, world, t.from) == side
end
function War.Worth(s, world, p, target, x, y) return Change("worth", s.caps[target] == Key(x, y) and R.CAPITAL or R.CITY, s, world, p, target, x, y) end      -- of a city as a goal of p
function War.AddGoal(s, world, p, id, kind, target, x, y)
	local w = War.Get(s, id)
	local side = w and War.Side(w, world, p)
	if not side or w.set or War.Side(w, world, target) ~= 3 - side then return false end
	if CountGoals(w, side) >= (side == 1 and R.GOALS_ATTACKER or R.GOALS_DEFENDER) then return false end
	local g = { side = side, by = p, kind = kind, target = target }
	if kind == "CITY" then
		if world.CityOwner(x, y) ~= target or War.Lost(w, world, side, x, y) then return false end
		g.x, g.y = x, y
		g.worth = War.Worth(s, world, p, target, x, y)
	elseif kind == "UNITS" then g.worth = R.UNITS
	else return false end
	for _, o in ipairs(w.goals) do if o.side == side and o.kind == kind and o.target == target and o.x == g.x and o.y == g.y then return false end end
	table.insert(w.goals, g)
	return true
end
function War.RemoveGoal(s, world, p, id, kind, target, x, y)      -- named, not numbered: a second click must not hit the next goal
	local w = War.Get(s, id)
	if not w or w.set then return false end
	for n, g in ipairs(w.goals) do if g.by == p and g.kind == kind and g.target == target and g.x == x and g.y == y then table.remove(w.goals, n) return true end end
	return false
end
local function CloseGoals(w, world)      -- from now on they are fixed, and the other side gets its quarter
	w.set = true
	for _, g in ipairs(w.goals) do
		local to = Heir(w, world, g.target, 3 - g.side)
		if to then Earn(w, to, math.floor(g.worth / 4)) end
	end
end
function War.Done(w, world, g)
	if g.kind == "UNITS" then return (w.lost[g.target] or 0) >= R.UNITS_NEEDED end
	local o = world.CityOwner(g.x, g.y)
	return o ~= nil and o >= 0 and War.Side(w, world, o) == g.side
end

-- ===== What computer countries want
local function Targets(s, world, p, enemies)      -- enemy cities, the most wanted first
	local list, mine = {}, world.Cities(p)
	for _, e in ipairs(enemies) do for _, c in ipairs(world.Cities(e)) do
		local d = 999
		for _, m in ipairs(mine) do d = math.min(d, world.Distance(m.x, m.y, c.x, c.y)) end
		for _, k in ipairs(CLAIMS[world.Civ(p)] or {}) do local far = world.Distance(k[1], k[2], c.x, c.y); if far <= CLAIM_DISTANCE then d = math.min(d, far - 100) end end
		d = Change("want", d, s, world, p, e, c.x, c.y)
		table.insert(list, { owner = e, x = c.x, y = c.y, d = d })
	end end
	table.sort(list, function(a, b) if a.d ~= b.d then return a.d < b.d elseif a.x ~= b.x then return a.x < b.x end return a.y < b.y end)
	return list
end
local function ComputerGoals(s, world, w)
	for side = 1, 2 do
		local enemies = Members(world, w.teams[3 - side])
		if not HasHuman(world, w.teams[side]) then for _, p in ipairs(Members(world, w.teams[side])) do      -- a human team chooses by itself
			local n = 0
			for _, t in ipairs(Targets(s, world, p, enemies)) do
				if n >= (side == 1 and 2 or 1) or t.d > 15 then break end
				if War.AddGoal(s, world, p, w.id, "CITY", t.owner, t.x, t.y) then n = n + 1 end
			end
			if enemies[1] and n < 2 then War.AddGoal(s, world, p, w.id, "UNITS", enemies[1]) end
		end end
	end
end

-- ===== Beginning, fighting
-- joined: drawn in by world tension. That does not raise tension again, or one stage would set off the next. helped: the war of a friend, which already raised it.
-- doubt: "UNSURE": nobody knows for certain who attacked, so this war never adds tension to anyone (w.uncounted).
-- "PULLED": the defender only came to help an ally who was attacked. That attack has counted already; if it did not count, neither does this war.
function War.Begin(s, world, attacker, defender, joined, helped, promise, doubt)
	local w = { id = s.nextId, start = world.Turn(), teams = { world.Team(attacker), world.Team(defender) }, goals = {}, points = {}, lost = {}, taken = {}, retaken = {}, asks = {}, broken = {}, set = false, joined = joined and true or false, who = { attacker, defender } }
	if doubt == "UNSURE" then w.uncounted = true
	elseif doubt == "PULLED" then
		w.pulled, w.uncounted = true, true
		for _, v in ipairs(s.wars) do if v.teams[1] == w.teams[1] and not v.pulled and War.Started(v, 1) then w.uncounted = nil end end
	end
	if helped then
		w.helps, w.defends = helped.id, not War.Aggressor(helped, helped.teams[2] == w.teams[2] and helped.teams[1] or helped.teams[2])
	end
	if promise then w.promise = true end      -- joined for a reason of its own, a promise or revenge: that brings in nobody else
	s.nextId = s.nextId + 1
	table.insert(s.wars, w)
	if joined or helped then Tell(s, { turn = world.Turn(), result = "JOINED", by = attacker, b = w.teams[2] }) elseif not doubt then Blame(s, attacker, R.HEAT_WAR) end
	Together(s)
	Fire("begin", s, world, w)
	ComputerGoals(s, world, w)
	return w
end
function War.Kill(s, world, killer, victim)
	local w = War.Between(s, world, killer, victim)
	if not w then return end
	if not w.conference then Earn(w, killer, R.KILL); Did(w, killer, R.DID_KILL) end      -- what happens during a conference no longer counts in it
	w.lost[victim] = (w.lost[victim] or 0) + 1
	Tire(s, victim, R.FAT_LOSS); Tire(s, killer, R.FAT_KILL)
	Fire("kill", s, world, w, killer, victim)
	Worn(s, world)
end
local function Took(s, k, p, n)      -- tension for a captured city, noted with the city: once its first owner has it back, exactly this is taken off again
	if n == 0 then return end
	s.took = s.took or {}
	s.took[k] = s.took[k] or {}
	s.took[k][p] = (s.took[k][p] or 0) + n
	Blame(s, p, n)
end
function War.Started(w, side)      -- this side attacked, or helps a friend who attacked, or is fought by somebody who joined because of its attack: only its captured cities raise tension
	if w.uncounted then return false elseif side == 2 then return w.joined end
	return not w.joined and not w.defends
end
function War.KeepCost(w, side) return (w.uncounted or side == 1 and (w.joined or w.defends)) and 0 or R.HEAT_KEPT end      -- tension for keeping a city that was not won: also for a country that was attacked, but not for one that only came to help
function War.BackGain(s, k) local n = 0 for _, v in pairs((s.took or {})[k] or {}) do n = n + v end return n end      -- what giving this city back takes off, at most
function War.CityTaken(s, world, new, old, x, y)
	local w = War.Between(s, world, new, old)
	if not w then return end
	local k = Key(x, y)
	local was = w.taken[k]
	if w.conference then w.moved = w.moved or {}; if w.moved[k] == nil then w.moved[k] = old end end      -- who held it when the conference opened
	if s.first[k] == nil then s.first[k] = old end
	if s.origin and s.origin[k] == nil then s.origin[k] = old end
	if world.Team(s.first[k]) ~= world.Team(new) and War.Started(w, War.Side(w, world, new)) and not ((s.took or {})[k] or {})[new] then Took(s, k, new, R.HEAT_CITY) end      -- once, however often it changes hands; going back to its first owner lowers tension instead, see Returned
	if was and world.Team(was.from) == world.Team(new) then
		w.taken[k] = nil
		if not w.retaken[k] and not w.conference then w.retaken[k] = true; Earn(w, new, R.RETAKE) end      -- once for each city, or letting it fall again and again would pay
	elseif not was then w.taken[k] = { x = x, y = y, from = old, capital = s.caps[old] == k } end
	local once = War.Side(w, world, new) .. "/" .. k      -- each city counts once for each side
	w.counted = w.counted or {}
	if not w.counted[once] and not w.conference then w.counted[once] = true; Did(w, new, R.DID_CITY) end
	s.loyal = s.loyal or {}
	s.loyal[k] = s.loyal[k] or { x = x, y = y, from = old }
	Tire(s, old, R.FAT_CITY_LOST + (s.caps[old] == k and R.FAT_CAPITAL_LOST or 0))
	Tire(s, new, R.FAT_CITY_TAKEN)
	Fire("taken", s, world, w, new, old, x, y)
	Worn(s, world)
end

-- An occupied city stays loyal to whoever holds it, or it would rebel within a few turns. Back with its first owner it is loyal again too, for a while.
-- With the checkbox "War: no loyalty" that goes for every city of every country (S.noloyalty, only written when a new game starts).
function War.Loyal(s, world, only)      -- the cities that get full loyalty now; only: without loyalty, just this country's
	local out, major = {}, {}
	for _, p in ipairs(world.Majors()) do major[p] = true end
	for _, k in ipairs(Keys(s.loyal or {})) do
		local c = s.loyal[k]
		local o = world.CityOwner(c.x, c.y)
		if not o or not major[o] then s.loyal[k] = nil      -- gone, or no longer in anybody's hands
		else
			if world.Team(o) ~= world.Team(c.from) then c.back = nil elseif not c.back then c.back = world.Turn() end
			if c.back and world.Turn() - c.back >= R.LOYAL_BACK then s.loyal[k] = nil else table.insert(out, c) end
		end
	end
	if s.noloyalty then
		out = {}
		for _, p in ipairs(world.Majors()) do if not only or p == only then for _, c in ipairs(world.Cities(p)) do table.insert(out, c) end end end
	end
	return out
end

-- ===== The peace conference
function War.Votes(d, side) return #d.votes[side] end
function War.NextCost(d, side) return R.VOTE * (#d.votes[side] + 1) end
function War.FindDemand(w, key) for _, d in ipairs(w.conference and w.conference.demands or {}) do if d.key == key then return d end end end
function War.Vote(s, world, p, id, key, more, shown)      -- shown: how many votes the player saw, so a double click or a teammate's click does not buy a dearer one; the price rises for the whole team, so two players do not both get the cheap first vote
	local w = War.Get(s, id)
	local side = w and War.Side(w, world, p)
	local d = side and War.FindDemand(w, key)
	if not d or (d.given and side == d.side) then return false end      -- given: this side offered peace without demands
	local v = d.votes[side]
	if shown and shown ~= #v then return false end
	if more then
		local cost = War.NextCost(d, side)
		if (w.points[p] or 0) < cost then return false end
		Earn(w, p, -cost); table.insert(v, p)
	else
		if v[#v] ~= p then return false end      -- only the last vote can be taken back, by whoever bought it
		Earn(w, p, R.VOTE * #v); table.remove(v)
	end
	return true
end
function War.Keep(s, world, p, id, key, keep)      -- what to do with a city if it is not won
	local w = War.Get(s, id)
	local d = w and War.FindDemand(w, key)
	if not d or d.kind ~= "CITY" or d.given or d.by ~= p then return false end      -- only the holder chooses
	d.keep = keep and true or false
	return true
end
function War.Passes(d)
	return War.Votes(d, d.side) > War.Votes(d, 3 - d.side) + d.against
end
local function ComputerVotes(s, world, w, p)      -- uses only its own points and what is at stake, never the votes already cast by the other side
	local side, list = War.Side(w, world, p), {}
	for i, d in ipairs(w.conference.demands) do table.insert(list, { d = d, i = i, worth = Change("vote", d.kind == "CITY" and (d.capital and 4 or 2) or 1, s, world, p, d) }) end
	table.sort(list, function(a, b) if a.worth ~= b.worth then return a.worth > b.worth end return a.i < b.i end)
	local mood = (world.Turn() * 7 + w.id * 13 + p * 5) % 3      -- spread out, solid, or all on the best: not the same in every war
	for pass = 1, 2 do for n, e in ipairs(list) do
		local aim = (mood == 0 and 1 or mood == 1 and 2 or (n == 1 and 3 or 1)) + (e.d.side == side and e.d.against or 0) + pass - 1
		while War.Votes(e.d, side) < aim and War.Vote(s, world, p, w.id, e.d.key, true) do end
	end end
end
local function Open(s, world, w, noDemands)      -- noDemands: the side that asked for peace and wants nothing
	for _, g in ipairs(w.goals) do if War.Done(w, world, g) then g.done = true; Earn(w, Heir(w, world, g.by, g.side), g.worth) end end
	local c = { turn = world.Turn(), demands = {} }
	for _, k in ipairs(Keys(w.taken)) do
		local t = w.taken[k]
		local o = world.CityOwner(t.x, t.y)
		local side = o and o >= 0 and War.Side(w, world, o)
		if side and world.Alive(t.from) and War.Side(w, world, t.from) == 3 - side then
			local goal = false
			for _, g in ipairs(w.goals) do if g.kind == "CITY" and g.x == t.x and g.y == t.y and g.side == side then goal = true end end
			-- A capital, and a city that was not a war goal, each start with a vote against them.
			-- Until a player chooses otherwise a city is kept; computer countries give back what they did not win, so that votes against them count.
			local first = s.first[k]      -- a city freed from an occupier goes back to its own country, not to the occupier
			local back = first and world.Alive(first) and world.Team(first) ~= world.Team(o) and first or t.from
			table.insert(c.demands, { key = k, kind = "CITY", back = back, side = side, x = t.x, y = t.y, from = t.from, by = o, capital = t.capital, against = (t.capital and 1 or 0) + (goal and 0 or 1), keep = world.Human(o), given = side == noDemands, votes = { {}, {} } })
		end
	end
	for side = 1, 2 do
		local to, from = Members(world, w.teams[side])[1], Members(world, w.teams[3 - side])[1]
		if to and from and side ~= noDemands then table.insert(c.demands, { key = "GOLD" .. side, kind = "GOLD", side = side, from = from, by = to, against = 0, votes = { {}, {} } }) end
	end
	w.conference, w.asks = c, {}
	for side = 1, 2 do for _, p in ipairs(Members(world, w.teams[side])) do if not world.Human(p) then ComputerVotes(s, world, w, p) end end end
end
local function Pair(a, b) return math.min(a, b) .. ":" .. math.max(a, b) end
local function Close(s, world, w)      -- what the game has to do now. The cities held when the conference opened are what counts.
	local acts = { { act = "PEACE", a = w.teams[1], b = w.teams[2] } }
	local function Give(x, y, to)      -- not if somebody outside this war has the city by now
		local o = world.CityOwner(x, y)
		if o and o >= 0 and War.Side(w, world, o) and world.Alive(to) and world.Team(o) ~= world.Team(to) then table.insert(acts, { act = "GIVE", x = x, y = y, to = to }) end
	end
	for _, d in ipairs(w.conference.demands) do
		local won = War.Passes(d)
		local votes, against = War.Votes(d, d.side), War.Votes(d, 3 - d.side) + d.against
		local news = { turn = world.Turn(), by = d.by, from = d.from, votes = votes, against = against }
		if d.kind == "CITY" then
			local result = won and "WON" or (d.keep and not d.given) and "KEPT" or "BACK"
			local to = world.Alive(d.back) and d.back or d.from
			local o = world.CityOwner(d.x, d.y)
			if result == "KEPT" and o and o >= 0 and War.Side(w, world, o) then Took(s, d.key, d.by, War.KeepCost(w, d.side)) elseif result == "WON" then s.first[d.key] = nil; if s.took then s.took[d.key] = nil end end      -- a city that was won is the winner's own from now on
			Give(d.x, d.y, result == "BACK" and to or d.by)
			if result == "BACK" then news.from = to end
			table.insert(acts, { act = "RESULT", war = w.id, key = d.key, result = result, by = d.by, from = news.from })
			news.result, news.x, news.y, news.given = result, d.x, d.y, d.given or false
			Tell(s, news)
			Fire("demand", s, world, w, d, result)
		elseif won then
			table.insert(s.pay, { from = d.from, to = d.by, left = R.GOLD_TURNS })
			table.insert(acts, { act = "RESULT", war = w.id, key = d.key, result = "WON", by = d.by, from = d.from })
			news.result = "GOLD"; Tell(s, news)
			Fire("demand", s, world, w, d, "GOLD")
		elseif votes + against > 0 then news.result = "NOGOLD"; Tell(s, news); Fire("demand", s, world, w, d, "NOGOLD") end
	end
	for _, k in ipairs(Keys(w.moved or {})) do if not War.FindDemand(w, k) then
		local x, y = k:match("^(%-?%d+):(%-?%d+)$")
		Give(tonumber(x), tonumber(y), w.moved[k])
	end end
	s.truce[Pair(w.teams[1], w.teams[2])] = world.Turn() + R.TRUCE
	Tell(s, { turn = world.Turn(), result = "PEACE", a = w.teams[1], b = w.teams[2] })
	Fire("closed", s, world, w, acts)
	return acts
end

-- ===== Asking for peace
local function FriendDone(s, w) return w.helps ~= nil and War.Get(s, w.helps) == nil end      -- whoever only came to help a friend has no reason to fight on after the friend's peace
function War.TiredFrom(s, w, side, noDemands)      -- the fatigue from which a computer country agrees to talks
	if FriendDone(s, w) then return 0 end
	if not noDemands then return R.TIRED end
	return w.joined and side == 1 and R.JOINER_TIRED or 0      -- whoever joined is side 1
end
local function Agrees(s, world, w, side, noDemands) return Worst(s, world, w.teams[side]) >= War.TiredFrom(s, w, side, noDemands) end
function War.CanAsk(s, world, p, id)
	local w = War.Get(s, id)
	local side = w and War.Side(w, world, p)
	if not side or w.conference or w.agreed or world.Turn() - w.start < R.FIRST_CONFERENCE then return false end
	local last = w.asks[side]
	return not last or (last.answer == "NO" and (last.quiet or world.Turn() - last.turn >= R.ASK_AGAIN))      -- one open request at a time; the wait also stops anyone collecting points by asking
end
function War.Answer(s, world, p, id, yes)
	local w = War.Get(s, id)
	local side = w and War.Side(w, world, p)
	local ask = side and w.asks[3 - side]
	if not ask or ask.answer or w.conference or w.agreed then return false end
	if yes or Worst(s, world, w.teams[side]) >= R.BROKEN or Change("mustagree", false, s, world, w, side) then w.agreed = { free = ask.free and 3 - side or nil }      -- opens at the start of the next turn, so that everybody has a full turn for it
	else ask.answer, ask.turn = "NO", world.Turn(); if not ask.quiet and not ask.unpaid then Earn(w, ask.by, R.REFUSED) end end      -- quiet: from a part that asks everybody at once, so a refusal brings nothing and does not stand in the way of a real request
	return true
end
function War.Ask(s, world, p, id, noDemands, quiet)
	if not War.CanAsk(s, world, p, id) then return false end
	local w = War.Get(s, id)
	local side = War.Side(w, world, p)
	w.asks[side] = { by = p, turn = world.Turn(), free = noDemands and true or false, quiet = quiet and true or nil }
	local before = w.refused and w.refused[side]      -- a refusal whose wait a part has lifted: asking is free again, but brings points only after that wait
	if before and world.Turn() - before < R.ASK_AGAIN then w.asks[side].unpaid = true end
	local other = 3 - side
	local judge = Members(world, w.teams[other])[1]
	if Worst(s, world, w.teams[other]) >= R.BROKEN or Change("mustagree", false, s, world, w, other) then War.Answer(s, world, judge, id, true)
	elseif not HasHuman(world, w.teams[other]) then War.Answer(s, world, judge, id, Agrees(s, world, w, other, noDemands)) end
	return true
end

-- ===== World tension
function War.Returned(s, world)      -- a captured city that is back with its first owner, however that came about: retaken, freed by a friend, or given back
	for _, k in ipairs(Keys(s.first)) do
		local x, y = k:match("^(%-?%d+):(%-?%d+)$")
		local o = world.CityOwner(tonumber(x), tonumber(y))
		if not o then s.first[k] = nil; if s.took then s.took[k] = nil end      -- the city is gone
		elseif o >= 0 and world.Team(o) == world.Team(s.first[k]) then
			local took = (s.took or {})[k] or {}
			for _, p in ipairs(Keys(took)) do Blame(s, p, -took[p]) end
			s.first[k] = nil; if s.took then s.took[k] = nil end
		end
	end
end
function War.Listed(civ) for i, stage in ipairs(War.STAGES) do if stage.civs[civ] then return i end end end
function War.Aggressor(w, team) return w.teams[1] == team and War.Started(w, 1) or w.teams[2] == team and War.Started(w, 2) end      -- also one that is fought by those who joined against it; not one that helps a friend who was attacked
local function Attacks(s, team) for _, w in ipairs(s.wars) do if not w.promise and War.Aggressor(w, team) then return true end end return false end      -- it fights a war it started, or one against somebody who joined because of that
function War.Threat(s, world) return s.threat and world.Alive(s.threat) and s.threat or nil end      -- the country that is the main threat
function War.Foe(s, world)      -- the team that others join against: the main threat's, while it fights a war it started
	local p = War.Threat(s, world)
	return p and Attacks(s, world.Team(p)) and world.Team(p) or nil
end
local function Judge(s, world)      -- once a turn: who is the main threat
	local score, best = s.score or {}, {}
	for _, p in ipairs(Keys(score)) do if not world.Alive(p) then score[p] = nil end end
	for _, p in ipairs(world.Majors()) do      -- one name for each team: the higher score; the teammate that has the title keeps it until the other is clearly ahead
		local t, v = world.Team(p), score[p] or 0
		local b = best[t]
		if not b then best[t] = p elseif v > (score[b] or 0) then best[t] = p end
	end
	local old = War.Threat(s, world)
	if old and (score[best[world.Team(old)]] or 0) - (score[old] or 0) < R.LEAD then best[world.Team(old)] = old end
	local top, high, second = nil, 0, 0
	for _, t in ipairs(Keys(best)) do
		local v = score[best[t]] or 0
		if v > high then top, high, second = best[t], v, high elseif v > second then second = v end
	end
	local new
	if top and high >= R.THREAT and high - second >= R.LEAD then new = top
	elseif old and (score[old] or 0) >= R.THREAT_LEAST and high - (score[old] or 0) < R.LEAD then new = old end      -- it keeps the title until somebody else is clearly ahead, or it has calmed down
	if new ~= s.threat then Tell(s, { turn = world.Turn(), result = new and "THREAT" or "CALM", by = new or s.threat }) end
	s.threat = new
end
function War.MayDeclare(s, world, p) return Change("maydeclare", true, s, world, p) end      -- false while a part keeps this country from starting or joining a war
function War.TruceEnd(s, world, p, team) return s.truce[Pair(world.Team(p), team)] or 0 end
function War.CanJoin(s, world, p, team)      -- a computer country that is not in this war, was not in it before, and would not drag a player in
	if world.Allied then for _, q in ipairs(Members(world, team)) do if world.Allied(p, q) then return false end end end      -- the game would not let it, but it may come once the alliance is over
	return world.Team(p) ~= team and not HasHuman(world, world.Team(p)) and not s.joined[p .. ":" .. team] and War.MayDeclare(s, world, p)
end
-- Germany and Italy as friends in two different teams: one can come into the other's war. It gets a war of its own, with its own goals and conference.
function War.CanHelp(s, world, w, h)      -- returns the friend and the enemy team
	local team = world.Team(h)
	if not AXIS[world.Civ(h)] or not War.MayDeclare(s, world, h) or w.helps or w.conference or w.agreed or War.Side(w, world, h) then return end
	if not HasHuman(world, team) and Worst(s, world, team) >= R.TIRED then return end      -- too tired for another war
	for _, f in ipairs(world.Majors()) do
		local side = AXIS[world.Civ(f)] and War.Side(w, world, f)
		if side and not War.Between(s, world, h, f) then
			local enemy = w.teams[3 - side]
			local first = Members(world, enemy)[1]
			if first and not War.Between(s, world, h, first) and world.Turn() >= (s.truce[Pair(team, enemy)] or 0) then return f, enemy end
		end
	end
end
function War.FriendAgainst(s, world, h, enemy)      -- the war that a friend of h already has with this enemy: declaring war on it the game's own way is help too
	if not AXIS[world.Civ(h)] then return end
	for _, w in ipairs(s.wars) do for _, f in ipairs(world.Majors()) do
		local side = not w.helps and not w.conference and world.Team(f) ~= world.Team(h) and AXIS[world.Civ(f)] and War.Side(w, world, f)
		if side and w.teams[3 - side] == world.Team(enemy) then return w end
	end end
end
function War.Help(s, world, p, id)      -- p comes to help, or calls a friend that is a computer country; a human friend decides alone
	local w = War.Get(s, id)
	if not w then return end
	for _, h in ipairs(world.Majors()) do
		local friend, enemy = War.CanHelp(s, world, w, h)
		if friend and (h == p or world.Team(friend) == world.Team(p) and not HasHuman(world, world.Team(h))) then return { act = "HELP", by = h, team = enemy, war = id } end
	end
end
local function ComputerHelp(s, world, acts)      -- two computer friends: once the goals are fixed
	local asked = {}
	for _, w in ipairs(s.wars) do if w.set then for _, h in ipairs(world.Majors()) do
		local friend, enemy = War.CanHelp(s, world, w, h)
		if friend and not HasHuman(world, world.Team(h)) and not HasHuman(world, world.Team(friend)) and not asked[Pair(world.Team(h), enemy)] then
			asked[Pair(world.Team(h), enemy)] = true
			table.insert(acts, { act = "HELP", by = h, team = enemy, war = w.id })
		end
	end end end
end
local function Joiner(s, world, p)      -- still in a war that it joined because of tension: one such war at a time, also if the main threat has changed since
	for _, w in ipairs(s.wars) do if w.joined and not w.promise and w.teams[1] == world.Team(p) then return true end end
	return false
end
War.Joiner = Joiner
local function Join(s, world, acts)
	local team, now = War.Foe(s, world), world.Turn()
	for _, k in ipairs(Keys(s.joined)) do if not Attacks(s, tonumber(k:match(":(%-?%d+)$"))) then s.joined[k] = nil end end      -- peace with all of them: the next war starts afresh
	if not team then
		if not s.against or not Attacks(s, s.against) then s.stages, s.lastStage, s.against = {}, nil, nil end
		return
	end
	if s.against ~= team then s.stages, s.against = {}, team end      -- another main threat: from the first stage again, but the pause between two stages goes on
	for _, p in ipairs(world.Majors()) do      -- whoever was in it and made peace stays out
		for _, w in ipairs(s.wars) do local side = War.Side(w, world, p); if side and w.teams[3 - side] == team then s.joined[p .. ":" .. team] = true end end
	end
	if not s.joining then return end
	for i, stage in ipairs(War.STAGES) do
		local due, asked = {}, {}
		for _, p in ipairs(world.Majors()) do
			if stage.civs[world.Civ(p)] and War.CanJoin(s, world, p, team) and not Joiner(s, world, p) then table.insert(due, { act = "JOIN", by = p, team = team }) end
		end
		if not s.stages[i] and War.Tension(s) >= stage.at then
			if #due == 0 then s.stages[i] = now      -- nobody left to join: no reason to hold up the next stage
			elseif not s.lastStage or now - s.lastStage >= R.STAGE_GAP then s.stages[i], s.lastStage = now, now end
		end
		if not s.stages[i] then break end
		for _, a in ipairs(due) do      -- one the game refuses is tried again next turn, because it is still not at war then
			local pair = Pair(world.Team(a.by), a.team)
			if now >= War.TruceEnd(s, world, a.by, a.team) and not asked[pair] then asked[pair] = true; table.insert(acts, a) end
		end
	end
end

-- ===== For the parts that can be switched on
local function Count(s, world)      -- once a turn: who had each city first (s.origin, never changed by a peace), and how strong each country's armies are (s.power)
	s.origin, s.power = s.origin or {}, {}
	for _, k in ipairs(Keys(s.origin)) do
		local x, y = k:match("^(%-?%d+):(%-?%d+)$")
		if not world.CityOwner(tonumber(x), tonumber(y)) then s.origin[k] = nil end
	end
	for _, p in ipairs(world.Majors()) do
		s.power[p] = world.Strength(p)
		for _, c in ipairs(world.Cities(p)) do local k = Key(c.x, c.y); if s.origin[k] == nil then s.origin[k] = p end end
	end
end
function War.Ceded(s, world, new, old, x, y)      -- a city was handed over without a war: loyal to its new holder like a captured one
	s.loyal = s.loyal or {}
	s.loyal[Key(x, y)] = { x = x, y = y, from = old }
	if s.took then s.took[Key(x, y)] = nil end
	s.first[Key(x, y)] = nil      -- no longer a captured city, so it brings no second change of tension
	Fire("ceded", s, world, new, old, x, y)
end

-- ===== Once a turn. Returns what the game has to do, in order.
function War.Turn(s, world)
	local acts, atWar, left = {}, {}, {}
	Fire("dawn", s, world, acts)
	Together(s)      -- for saves from before this rule
	for _, w in ipairs(s.wars) do for side = 1, 2 do for _, p in ipairs(Members(world, w.teams[side])) do atWar[p] = true end end end
	for _, p in ipairs(world.Majors()) do
		Tire(s, p, atWar[p] and R.FAT_TURN or R.FAT_REST)
		s.caps[p] = world.Capital(p) or s.caps[p]
	end
	if s.on then Count(s, world) end
	for _, w in ipairs(s.wars) do
		if #Members(world, w.teams[1]) == 0 or #Members(world, w.teams[2]) == 0 then      -- one side is gone
			local winner, cities, raised = #Members(world, w.teams[1]) > 0 and 1 or 2, 0, 0
			for _, k in ipairs(Keys(w.taken)) do      -- without a conference every city still held counts as kept
				local o = world.CityOwner(w.taken[k].x, w.taken[k].y)
				if o and o >= 0 and War.Side(w, world, o) == winner and War.Side(w, world, w.taken[k].from) ~= winner then
					cities, raised = cities + 1, raised + War.KeepCost(w, winner)
					Took(s, k, o, War.KeepCost(w, winner))
				end
			end
			Reward(s, world, w, acts)
			table.insert(acts, { act = "OVER", war = w.id }); Tell(s, { turn = world.Turn(), result = "OVER", a = w.teams[winner], gone = w.who and w.who[3 - winner], cities = cities, raised = raised })
		elseif w.conference and world.Turn() > w.conference.turn and (not world.Peace or world.Peace(w.teams[1], w.teams[2])) then      -- if the game refuses the peace, the conference stays open and it is tried again next turn
			for _, a in ipairs(Close(s, world, w)) do table.insert(acts, a) end
			Reward(s, world, w, acts)
		else
			table.insert(left, w)
			if not w.set and world.Turn() - w.start >= R.GOAL_TURNS then CloseGoals(w, world) end
		end
	end
	s.wars = left
	Worn(s, world)
	for _, w in ipairs(s.wars) do
		for side = 1, 2 do
			local ask = w.asks[3 - side]
			if ask and not ask.answer then
				if Worst(s, world, w.teams[side]) >= R.BROKEN then War.Answer(s, world, Members(world, w.teams[side])[1], w.id, true)      -- too worn out to leave a request lying
				elseif world.Turn() - ask.turn >= R.PATIENCE then War.Answer(s, world, Members(world, w.teams[side])[1], w.id, false) end
			end
			local p = Members(world, w.teams[side])[1]
			if not HasHuman(world, w.teams[side]) and War.CanAsk(s, world, p, w.id) and (Worst(s, world, w.teams[side]) >= R.TIRED or side == 1 and FriendDone(s, w)) then War.Ask(s, world, p, w.id, false) end
		end
		-- A worn out side ends the war whether the winner wants it or not.
		local since = math.min(w.broken[1] or 9999, w.broken[2] or 9999)
		if not w.conference and (w.agreed or world.Turn() - since >= R.LAST_TURNS and world.Turn() - w.start >= R.FIRST_CONFERENCE) then
			Open(s, world, w, w.agreed and w.agreed.free); w.agreed = nil
		end
	end
	local pay = {}
	for _, d in ipairs(s.pay) do
		if world.Alive(d.from) and world.Alive(d.to) and not War.Between(s, world, d.from, d.to) then      -- a new war between them ends the payments
			table.insert(acts, { act = "GOLD", from = d.from, to = d.to, amount = R.GOLD })
			d.left = d.left - 1
			if d.left > 0 then table.insert(pay, d) end
		end
	end
	s.pay = pay
	for _, p in ipairs(world.Majors()) do if not atWar[p] then Blame(s, p, R.HEAT_REST) end end      -- each country for itself: what others do does not matter
	War.Returned(s, world)
	Fire("turn", s, world, acts)
	Judge(s, world)
	Join(s, world, acts)
	Fire("join", s, world, acts)
	ComputerHelp(s, world, acts)
	return acts
end
