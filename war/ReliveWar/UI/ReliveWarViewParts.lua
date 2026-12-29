-- What the war screen says about the parts that can be switched on, in the same plain rows as ReliveWarView.lua. With all of them off nothing in here is used.
local Plural, Join, Team = View.Plural, View.Join, View.Team
local N, H = War.CRISIS, War.HOME
local function Who(world, p, me) return p == me and "you" or world.Name(p) end
local function Big(text) return text:sub(1, 1):upper() .. text:sub(2) end
local function Has(p, me, one, many) return p == me and many or one end
local function Ours(world, p, me) return world.Team(p) == world.Team(me) end
local function Left(world, ends) return Plural(math.max(0, ends - world.Turn()), "turn") end
local function Add(rows, text, ...) local b = { ... }; table.insert(rows, { text = text, buttons = #b > 0 and b or nil }) end
local function Title(rows, text) table.insert(rows, { title = true, text = text }) end

-- ===== Everything that waits for an answer, with the time left and what happens without one
local BACK_DOWN = "you can't demand it again for " .. N.OFF .. " turns, and its owner starts with " .. N.FAVOUR .. " points if you fight within " .. N.FAVOUR_TURNS .. " turns"
function View.Answers(S, world, me)
	local rows = {}
	for _, w in ipairs(S.wars) do
		local side = War.Side(w, world, me)
		if side then
			local foe = Team(world, w.teams[3 - side], me)
			local ask, goals = w.asks[3 - side], 0
			for _, g in ipairs(w.goals) do if g.side == side then goals = goals + 1 end end
			if w.conference then Add(rows, "Peace conference with " .. foe .. ": vote below before you end this turn. Points you do not spend are lost.")
			elseif ask and not ask.answer and not w.agreed then
				local bound = War.Change("mustagree", false, S, world, w, side)
				local text = world.Name(ask.by) .. " asks for a peace conference" .. (ask.free and " and demands nothing" or "") .. ". "
				if bound then text = text .. "Your side seeks peace, so it can't refuse."
				else text = text .. Big(Left(world, ask.turn + War.R.PATIENCE)) .. " left. No answer counts as refusing" .. ((ask.quiet or ask.unpaid) and "." or ", which gives it " .. Plural(War.R.REFUSED, "point") .. ".") end
				Add(rows, text, { "Accept", { Do = "ANSWER", War = w.id, Yes = 1 } }, not bound and { "Refuse", { Do = "ANSWER", War = w.id, Yes = 0 } } or nil)
			end
			if not w.conference and not w.set and goals == 0 then Add(rows, "Choose war goals against " .. foe .. " below. " .. Left(world, w.start + War.R.GOAL_TURNS) .. " left. Without a goal you get no points for one.") end
		end
	end
	for _, c in ipairs(War.Crises(S)) do
		local city = world.CityName(c.x, c.y)
		if c.state == "ASKED" and Ours(world, c.owner, me) then
			Add(rows, world.Name(c.by) .. " demands " .. city .. " from " .. Who(world, c.owner, me) .. ". " .. Left(world, c.ends) .. " left. If you give in, the city is gone next turn and there is a truce of " .. N.TRUCE .. " turns. If you refuse or don't answer, " .. world.Name(c.by) .. " can declare war.",
				{ "Give in", { Do = "YIELD", Id = c.id } }, { "Refuse", { Do = "REFUSE", Id = c.id } })
		elseif c.state == "REFUSED" and Ours(world, c.by, me) then
			Add(rows, world.Name(c.owner) .. " refuses to give up " .. city .. ". " .. Left(world, c.ends) .. " left to declare war. If you back down or do nothing, " .. BACK_DOWN .. ".",
				War.MayDeclare(S, world, me) and { "Declare war", { Do = "FIGHT", Id = c.id } } or { "Declare war", off = true }, { "Back down", { Do = "BACKDOWN", Id = c.id } })
		elseif c.state == "WAR" and Ours(world, c.by, me) then
			Add(rows, "The game has not let your war over " .. city .. " begin yet. It is tried again every turn.", { "Back down", { Do = "BACKDOWN", Id = c.id } })
		end
	end
	if War.On(S, "ambition") and not War.Ambition(S, me) and #War.AmbitionOffers(S, world, me) > 0 then Add(rows, "Pick an ambition below. There is no deadline, but only what happens after you pick it counts.") end
	return rows
end

-- ===== Crises, claims and revenge
local MOOD = { REFUSE = "will refuse", EITHER = "could go either way", GIVE = "will give in" }
local KIND = { HISTORIC = "historic claim", REVENGE = "revenge claim", BUILT = "built claim" }
local function WhyNot(S, world, me, c, code)
	local last = S.crisis or {}
	local owner, mine = world.Name(c.owner), world.Team(me)
	if code == "TRUCE" or code == "LOST" or code == "AGAIN" or code == "OFFLIMITS" then      -- several can hold at once: show the one that ends last
		local text, till = "not possible now", 0
		for _, e in ipairs({
			{ War.TruceEnd(S, world, me, world.Team(c.owner)), "there is a truce" },
			{ last.lost and last.lost[c.owner] and last.lost[c.owner] + N.LOST or 0, owner .. " lost a city not long ago" },
			{ last.asked and last.asked[mine] and last.asked[mine] + N.AGAIN or 0, "your side made a demand not long ago" },
			{ last.off and last.off[mine .. "/" .. War.Key(c.x, c.y)] or 0, "you backed down" },
		}) do if e[1] > till then text, till = e[2] .. "; possible from turn " .. e[1], e[1] end end
		return text
	end
	if code == "CAPITAL" then return "it is a capital" elseif code == "LAST" then return "it is " .. owner .. "'s last city" elseif code == "UNMET" then return "you have not met " .. owner
	elseif code == "FRIEND" then return "your side and " .. owner .. " are friends or allies"
	elseif code == "WAR" then return "your side is at war" elseif code == "OWNERWAR" then return owner .. " is at war"
	elseif code == "EARLY" then return last.began and "demands start on turn " .. last.began + N.EARLY or "it is too early in the game"
	elseif code == "RUNNING" then return "there is a crisis about it already" elseif code == "FULL" then return "two crises are running already" end
	return "not possible now"
end
function View.CrisisRows(rows, S, world, me)
	local crisis, revenge = War.On(S, "crisis"), War.On(S, "revenge")
	if not crisis and not revenge then return end
	Title(rows, crisis and "Crises and claims" or "Claims")
	for _, c in ipairs(War.Crises(S)) do
		local by, owner, city = Who(world, c.by, me), Who(world, c.owner, me), world.CityName(c.x, c.y)
		local text = c.state == "ASKED" and "waiting for the answer" or c.state == "YIELDED" and owner .. (c.owner == me and " give" or " gives") .. " in, and the city changes hands at the start of the next turn"
			or c.state == "REFUSED" and owner .. (c.owner == me and " refuse. " or " refuses. ") .. Big(by) .. " must declare war or back down" or "war is declared"
		Add(rows, "Crisis: " .. by .. Has(c.by, me, " demands ", " demand ") .. city .. " from " .. owner .. "; " .. text .. ".")
	end
	local claims = War.Claims(S, world, me)
	for _, c in ipairs(claims) do
		local text = world.CityName(c.x, c.y) .. " (" .. world.Name(c.owner) .. "): your " .. KIND[c.kind] .. (c.ends and ", " .. Left(world, c.ends) .. " left" or "") .. "."
		if crisis then
			local ok, code = War.CanDemand(S, world, me, c.x, c.y)
			if ok then Add(rows, text .. " " .. world.Name(c.owner) .. (world.Human(c.owner) and " is a player and decides alone." or " " .. MOOD[War.CrisisMood(S, world, me, c.x, c.y) or "EITHER"] .. "."), { "Demand", { Do = "DEMAND", X = c.x, Y = c.y } })
			else Add(rows, text .. " No demand now: " .. WhyNot(S, world, me, c, code) .. ".") end
		else Add(rows, text) end
	end
	if #claims == 0 then Add(rows, "You have no claim on a city.") end
	if #claims > 0 then Add(rows, "As a war goal, a claimed city is worth " .. N.WORTH .. " points instead of " .. War.R.CITY .. ".") end
	for _, m in ipairs(world.Majors()) do if m ~= me and Ours(world, m, me) then for _, c in ipairs(War.Claims(S, world, m)) do
		Add(rows, world.Name(m) .. " has a claim on " .. world.CityName(c.x, c.y) .. " (" .. world.Name(c.owner) .. ").")
	end end end
	if crisis then
		local b = War.ClaimBuilding(S, world, me)
		if b then Add(rows, "You are building a claim on " .. world.CityName(b.x, b.y) .. ", ready in " .. Left(world, b.ready) .. ".")
		else
			local price, any = math.floor(world.ClaimPrice(me)), false
			for _, o in ipairs(world.Majors()) do if not Ours(world, o, me) then for _, c in ipairs(world.Cities(o)) do
				local ok, code = War.CanBuildClaim(S, world, me, c.x, c.y)
				if (ok or code == "GOLD") and world.Seen(c.x, c.y) then
					if not any then any = true; Add(rows, "You can build a claim on a nearby city. It takes " .. N.BUILD .. " turns, then lasts " .. N.BUILT .. ", and costs " .. price .. " gold. You have " .. world.Gold(me) .. ".") end
					Add(rows, "Claim " .. world.CityName(c.x, c.y) .. " (" .. world.Name(o) .. ")", ok and { "Claim (" .. price .. ")", { Do = "CLAIM", X = c.x, Y = c.y } } or { "Claim (" .. price .. ")", off = true })
				end
			end end end
		end
		local groups, order = {}, {}
		for _, g in ipairs(War.Protected(S, world)) do
			local allied, human = false, false      -- an ally of the attacker stays out, a player is asked nothing
			for _, m in ipairs(world.Majors()) do
				allied = allied or world.Team(m) == g.team and world.Allied(g.by, m)
				human = human or Ours(world, m, g.by) and world.Human(m)
			end
			if not allied then
				local k = g.of .. "/" .. g.team .. "/" .. g.ends .. (human and "/human" or "")
				if not groups[k] then groups[k] = { g = g, by = {}, human = human }; table.insert(order, k) end
				table.insert(groups[k].by, Who(world, g.by, me))
			end
		end
		for _, k in ipairs(order) do
			local g, by = groups[k].g, groups[k].by
			if groups[k].human then Add(rows, Big(Join(by)) .. " promised to protect " .. Who(world, g.of, me) .. " against " .. Team(world, g.team, me) .. " for " .. Left(world, g.ends) .. " more. A player decides alone whether to join.")
			else Add(rows, Join(by) .. (#by == 1 and " protects " or " protect ") .. Who(world, g.of, me) .. " against " .. Team(world, g.team, me) .. " for " .. Left(world, g.ends) .. " more. " .. (#by == 1 and "It joins" or "They join") .. " at once if " .. (g.of == me and "you are" or world.Name(g.of) .. " is") .. " attacked.") end
		end
	end
	if revenge then for _, p in ipairs(world.Majors()) do
		local at = War.RevengeAt(S, world, p, world.Team(me))
		if at then
			local cities = {}
			for _, c in ipairs(War.Claims(S, world, p)) do if c.kind == "REVENGE" and Ours(world, c.owner, me) then table.insert(cities, world.CityName(c.x, c.y)) end end
			Add(rows, world.Name(p) .. " wants " .. Join(cities) .. " back. If your side is the main threat and attacks a country, it joins against you from " .. at .. " tension.")
		end
	end end
end

-- ===== The home front
local MEASURE = {
	{ "RATION", "Ration", function(world, me) return "all fatigue you gain is halved for " .. H.TURNS .. " turns. Costs " .. War.RationPrice(world, me) .. " gold each turn and stops if you can't pay" end },
	{ "PUSH", "Push for victory", function() return "your units get +" .. H.PUSH_STRENGTH .. " strength for " .. H.TURNS .. " turns. You and your teammate each get " .. H.PUSH_FATIGUE .. " more fatigue a turn" end },
	{ "PEACE", "Seek peace", function() return H.RELIEF .. " less fatigue now. Every enemy you have fought for " .. H.FOUGHT .. " turns is asked for talks. For " .. H.TURNS .. " turns your side can't refuse talks or declare war; if you declare war anyway, the fatigue comes back" end },
}
local NAMES = {} for _, m in ipairs(MEASURE) do NAMES[m[1]] = m[2] end
function View.HomeRows(rows, S, world, me)
	if not War.On(S, "home") then return end
	local war = false
	for _, w in ipairs(S.wars) do war = war or War.Side(w, world, me) ~= nil end
	local lines = {}
	for _, p in ipairs(world.Majors()) do if Ours(world, p, me) then
		local m = War.Measure(S, p)
		if m.kind then Add(lines, Big(Who(world, p, me)) .. ": " .. NAMES[m.kind]:lower() .. ", " .. Left(world, m.till) .. " left.") end
	end end
	if war then
		local open, later = {}, false
		for _, m in ipairs(MEASURE) do
			local ok, code = War.CanMeasure(S, world, me, m[1])
			later = later or code == "EARLY"
			if ok or code == "GOLD" then Add(open, m[2] .. ": " .. m[3](world, me) .. ".", ok and { "Start", { Do = "MEASURE", Kind = m[1] } } or { "Start", off = true })
			elseif code == "USED" then Add(open, m[2] .. ": used in this war already.") end
		end
		if later then Add(lines, "From " .. H.FATIGUE .. " fatigue, or after " .. H.WAR_TURNS .. " turns of war, you can ration, push for victory or seek peace.")
		else for _, r in ipairs(open) do table.insert(lines, r) end; Add(lines, "Each can be used once until you have peace with every country, and only one at a time.") end
	end
	if #lines == 0 then return end
	Title(rows, "Home front")
	for _, r in ipairs(lines) do table.insert(rows, r) end
end

-- ===== Ambitions
local GOALS = {
	HISTORIC = function(city) return "hold " .. (city or "your historic claim") .. " through " .. H.HOLD .. " turns of peace" end,
	ALGIERS = function() return "hold Algiers through " .. H.HOLD .. " turns of peace" end,
	WEST = function() return "win a city from Britain or France at a conference before America joins" end,
	TWO = function() return "win at least two cities at one conference and lose no vote you paid for" end,
	CRISIS = function() return "get a city through a crisis" end,
	BACK = function(city) return "get back " .. (city or "a city you lost") end,
	PROTECT = function() return "protect a country that then keeps its city" end,
	FIFTEEN = function() return "destroy " .. H.UNITS .. " units in one war" end,
}
local function Goal(world, a) return GOALS[a.key](a.x and world.CityName(a.x, a.y)) end
function View.AmbitionRows(rows, S, world, me)
	if not War.On(S, "ambition") then return end
	Title(rows, "Ambitions")
	local a = War.AmbitionProgress(S, world, me)
	if a then
		local text = "Your ambition: " .. Goal(world, a) .. "."
		if not a.possible then text = text .. " This is no longer possible, so you can choose another."
		elseif a.need > 1 and a.key ~= "TWO" then text = text .. " So far " .. a.have .. " of " .. a.need .. (a.holds == false and "; you do not have the city" or "") .. "." end
		Add(rows, text)
	end
	if War.CanSwap(S, world, me) then for _, o in ipairs(War.AmbitionOffers(S, world, me)) do
		Add(rows, Big(Goal(world, o)) .. ". Reward: " .. o.gold .. " gold" .. (o.points > 0 and " and " .. o.points .. " points in your next war" or "") .. ".", { a and "Swap" or "Choose", { Do = "AMBITION", Key = o.key } })
	end elseif a and a.possible then Add(rows, "You can swap it from turn " .. a.swap .. ".") end
	local bonus = War.AmbitionPoints(S, me)
	if bonus > 0 then Add(rows, "You start your next war with " .. Plural(bonus, "point") .. ".") end
	for _, p in ipairs(world.Majors()) do if p ~= me and War.SeesAmbition(S, world, me, p) then
		local o = War.AmbitionProgress(S, world, p)
		if o then Add(rows, world.Name(p) .. (Ours(world, p, me) and " (your teammate)" or " (enemy)") .. ": " .. Goal(world, o):gsub(" your ", " its "):gsub(" you ", " it ") .. ".") end
	end end
end

-- ===== News
local function City(world, n) return world.CityName(n.x, n.y) end
View.NEWS = {
	CRISIS_ASKED = function(n, by, from, world) return by .. " demanded " .. City(world, n) .. " from " .. from end,
	CRISIS_YIELDED = function(n, by, from, world) return by .. " gave in and will hand " .. City(world, n) .. " to " .. from end,
	CRISIS_REFUSED = function(n, by, from, world) return by .. " refused to give " .. City(world, n) .. " to " .. from end,
	CRISIS_BACKED = function(n, by, _, world) return by .. " backed down over " .. City(world, n) end,
	CRISIS_WAR = function(n, by, from, world) return by .. " went to war with " .. from .. " over " .. City(world, n) end,
	CRISIS_OVER = function(n, _, _, world) return "the crisis over " .. City(world, n) .. " ended without a result" end,
	CRISIS_CEDED = function(n, by, from, world) return by .. " got " .. City(world, n) .. " from " .. from .. " without a war" end,
	TRUCE_BROKEN = function(n, by, from) return by .. " broke the truce with " .. from .. ", which " .. (n.uncounted and "" or "raises tension by " .. N.HEAT_BROKEN / 2 .. " and ") .. "gives " .. from .. " " .. N.FAVOUR .. " points" end,
	CLAIM_READY = function(n, by, _, world, me) return by .. Has(n.by, me, " has", " have") .. " finished a claim on " .. City(world, n) end,
	PROTECTS = function(n, _, _, world, me) return "Britain and France are alarmed and now protect countries that " .. Team(world, world.Team(n.from), me) .. " may want cities from" end,
	PROTECT_CALL = function(n, by, from, world, me) return from .. " attacked " .. Who(world, n.of, me) .. ", which " .. by .. " promised to protect" end,
	REVENGE_CLAIM = function(n, by, from, world, me) return by .. Has(n.by, me, " wants ", " want ") .. City(world, n) .. " back from " .. from end,
	RATION = function(_, by) return by .. " started rationing" end,
	PUSH = function(_, by) return by .. " started a push for victory" end,
	SEEK = function(_, by) return by .. " started seeking peace" end,
	NORATION = function(_, by) return by .. " ran out of gold and stopped rationing" end,
	BROKEWORD = function(n, by, from, _, me) return by .. " sought peace, but went to war with " .. (from or "another country") .. " and lost what that had brought" end,
	AMBITION = function(n, by, _, _, me) return by .. " reached an ambition: " .. (n.by == me and GOALS[n.key]() or GOALS[n.key]():gsub(" your ", " its "):gsub(" you ", " it ")) .. " (" .. n.gold .. " gold)" end,
}
function View.PartNews(n, world, me) return View.NEWS[n.result](n, Who(world, n.by, me), n.from and Who(world, n.from, me), world, me) end
