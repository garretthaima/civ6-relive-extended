-- What the war screen says and which buttons it has, as plain rows: { text, title = true?, buttons = { { label, command } or { label, off = true } } }.
-- It only reads the state. Drawing is done in ReliveWarPanel.lua, so this file can be checked without Civ 6.
View = {}
local R = War.R
local function Join(list) return table.concat(list, " and ") end
local function Plural(n, word) return n .. " " .. word .. (n == 1 and "" or "s") end
local function Team(world, team, me)
	local out = {}
	for _, p in ipairs(world.Majors()) do if world.Team(p) == team then table.insert(out, p == me and "you" or world.Name(p)) end end
	return #out > 0 and Join(out) or "a country that is gone"
end
View.Join, View.Plural, View.Team = Join, Plural, Team      -- for ReliveWarViewParts.lua
local BROKEN = "This part of the screen can't be shown. The rest still works."
local function Part(f, ...)      -- an error in a newer part must never take the war goals and the peace off the screen
	local ok, result = pcall(f, ...)
	if ok then return result or true end
	print("RWAR|ERROR|screen|" .. tostring(result))
end
local function Goal(world, g) return g.kind == "UNITS" and "destroy " .. R.UNITS_NEEDED .. " units of " .. world.Name(g.target) or "capture " .. world.CityName(g.x, g.y) end

local function Points(rows, S, world, w, me, side)
	for _, s in ipairs({ side, 3 - side }) do      -- your own side always comes first
		local mine, text = s == side, {}
		for _, p in ipairs(world.Majors()) do if world.Team(p) == w.teams[s] then
			-- During a conference the enemy's points stay hidden: watching them fall would give away the secret votes.
			local points = (mine or not w.conference) and Plural(w.points[p] or 0, "point") .. ", " or ""
			table.insert(text, (p == me and "You" or world.Name(p)) .. ": " .. points .. "fatigue " .. (S.fat[p] or 0) .. " of " .. R.BROKEN)
		end end
		table.insert(rows, { text = (mine and "Your side.  " or "Enemy.  ") .. table.concat(text, ";  ") })
	end
end
local function Contribution(rows, world, w, me, side)
	if not War.Joint(w, world, side) then return end
	local text = {}
	for _, p in ipairs(world.Majors()) do if world.Team(p) == w.teams[side] then table.insert(text, (p == me and "you " or world.Name(p) .. " ") .. ((w.did or {})[p] or 0) .. " (" .. War.Spoils(w, p) .. " gold)") end end
	table.insert(rows, { text = "War contribution, paid in gold at the peace: " .. table.concat(text, ", ") .. "." })
end
local function Goals(rows, S, world, w, me, side)
	local enemies, used, chosen = {}, 0, {}
	for _, g in ipairs(w.goals) do
		if g.side == side then
			used = used + 1
			chosen[g.kind == "UNITS" and "U" .. g.target or g.x .. ":" .. g.y] = true
			local progress = War.Done(w, world, g) and "  (done)" or g.kind == "UNITS" and "  (" .. (w.lost[g.target] or 0) .. " so far)" or ""
			table.insert(rows, { text = "Goal: " .. Goal(world, g) .. ", worth " .. g.worth .. progress, buttons = not w.set and g.by == me and { { "Remove", { Do = "NOGOAL", War = w.id, Kind = g.kind, Target = g.target, X = g.x, Y = g.y } } } or nil })
		else table.insert(enemies, Goal(world, g)) end
	end
	if #enemies > 0 then table.insert(rows, { text = "The enemy wants to " .. table.concat(enemies, ", ") .. "." }) end
	if w.set then return end
	local most = side == 1 and R.GOALS_ATTACKER or R.GOALS_DEFENDER
	table.insert(rows, { text = "Choose your war goals: " .. used .. " of " .. most .. ", " .. Plural(math.max(1, R.GOAL_TURNS - (world.Turn() - w.start)), "turn") .. " left. For each goal the enemy gets a quarter of its worth at once." })
	if used >= most then return end
	for _, p in ipairs(world.Majors()) do if world.Team(p) == w.teams[3 - side] then
		if not chosen["U" .. p] then table.insert(rows, { text = "Destroy " .. R.UNITS_NEEDED .. " units of " .. world.Name(p) .. ", worth " .. R.UNITS, buttons = { { "Add goal", { Do = "GOAL", War = w.id, Kind = "UNITS", Target = p } } } }) end
		for _, c in ipairs(world.Cities(p)) do if world.Seen(c.x, c.y) and not chosen[c.x .. ":" .. c.y] and not War.Lost(w, world, side, c.x, c.y) then
			local capital = S.caps[p] == c.x .. ":" .. c.y
			table.insert(rows, { text = "Capture " .. world.CityName(c.x, c.y) .. (capital and " (capital)" or "") .. ", worth " .. War.Worth(S, world, me, p, c.x, c.y), buttons = { { "Add goal", { Do = "GOAL", War = w.id, Kind = "CITY", Target = p, X = c.x, Y = c.y } } } })
		end end
	end end
end
local function Peace(rows, S, world, w, me, side, listed)
	local theirs, ours, now = w.asks[3 - side], w.asks[side], world.Turn()
	if w.agreed then table.insert(rows, { text = "Peace talks are agreed. The conference opens at the start of the next turn." .. (w.agreed.free and (w.agreed.free == side and " You demand nothing." or " The enemy demands nothing.") or "") }) return end
	if theirs and not theirs.answer and not listed then      -- with the newer parts it is in the list at the top, unless that list failed
		table.insert(rows, { text = world.Name(theirs.by) .. " asks for a peace conference" .. (theirs.free and " and demands nothing" or "") .. "." .. ((theirs.quiet or theirs.unpaid) and "" or " If you refuse, it gets " .. Plural(R.REFUSED, "point") .. ".") .. " No answer for " .. R.PATIENCE .. " turns counts as refusing.", buttons = { { "Accept", { Do = "ANSWER", War = w.id, Yes = 1 } }, { "Refuse", { Do = "ANSWER", War = w.id, Yes = 0 } } } })
	end
	for s = 1, 2 do if w.broken[s] then
		table.insert(rows, { text = (s == side and "Your side is" or "The enemy is") .. " worn out. The conference opens by itself in " .. Plural(math.max(1, w.broken[s] + R.LAST_TURNS - now, w.start + R.FIRST_CONFERENCE - now), "turn") .. " at the latest." })
	end end
	if War.CanAsk(S, world, me, w.id) then
		local tired = War.TiredFrom(S, w, 3 - side, false)
		table.insert(rows, { text = "Ask for a peace conference. A computer country " .. (tired > 0 and "agrees from " .. tired .. " fatigue." or "agrees at once, because your side only came to help a friend who has peace now."), buttons = { { "Ask", { Do = "ASK", War = w.id, Free = 0 } } } })
		local cities, easy = {}, War.TiredFrom(S, w, 3 - side, true)
		for _, k in ipairs(War.Keys(w.taken)) do
			local t = w.taken[k]
			local o = world.CityOwner(t.x, t.y)
			if o and o >= 0 and War.Side(w, world, o) == side then table.insert(cities, world.CityName(t.x, t.y)) end
		end
		table.insert(rows, { text = "Or offer peace and demand nothing. A computer country " .. (easy > 0 and "that joined because of world tension agrees from " .. easy .. " fatigue. " or "always agrees. ") .. (#cities > 0 and "You give back " .. Join(cities) .. "." or "You have no captured city to give back."), buttons = { { "Offer peace", { Do = "ASK", War = w.id, Free = 1 } } } })
	elseif now - w.start < R.FIRST_CONFERENCE then table.insert(rows, { text = "A peace conference is possible in " .. Plural(R.FIRST_CONFERENCE - (now - w.start), "turn") .. "." })
	elseif ours and not ours.answer then table.insert(rows, { text = "You have asked for a peace conference and are waiting for the answer." })
	elseif ours then table.insert(rows, { text = "Your request was refused. You can ask again in " .. Plural(R.ASK_AGAIN - (now - ours.turn), "turn") .. "." }) end
end
local function Occupied(rows, S, world, w, side)      -- what each side holds of the other
	local held = { {}, {} }
	for _, k in ipairs(War.Keys(w.taken)) do
		local t = w.taken[k]
		local o = world.CityOwner(t.x, t.y)
		local by = o and o >= 0 and War.Side(w, world, o)
		if by and world.Team(o) ~= world.Team(t.from) then table.insert(held[by], world.CityName(t.x, t.y)) end      -- not one that is back with its owner
	end
	if #held[side] > 0 then table.insert(rows, { text = "Occupied by your side: " .. table.concat(held[side], ", ") .. ". Occupied cities stay loyal and do not rebel." }) end
	if #held[3 - side] > 0 then table.insert(rows, { text = "Occupied by the enemy: " .. table.concat(held[3 - side], ", ") .. "." }) end
end
local function Friends(rows, S, world, w, me, side)      -- Germany or Italy, when it is not in the same team
	for _, h in ipairs(world.Majors()) do
		local friend = War.CanHelp(S, world, w, h)
		if friend and world.Team(friend) == world.Team(me) then
			if world.Human(h) then table.insert(rows, { text = world.Name(h) .. " can join on your side. That player decides on their own war screen." })
			else table.insert(rows, { text = world.Name(h) .. " can join on your side, in a war of its own with its own goals and peace.", buttons = { { "Call", { Do = "HELP", War = w.id } } } }) end
		end
	end
end
local function Conference(rows, S, world, w, me, side)
	table.insert(rows, { text = "The peace conference is open until the end of this turn. The enemy's votes stay secret, and points you do not spend are lost. A demand needs more votes for it than against it; a tie fails. You have " .. Plural(w.points[me] or 0, "point") .. "." })
	for _, d in ipairs(w.conference.demands) do
		local mine = d.side == side
		local what = d.kind == "CITY" and world.CityName(d.x, d.y) or R.GOLD .. " gold a turn for " .. R.GOLD_TURNS .. " turns"
		local text = mine and "You demand " .. what or "The enemy demands " .. what
		if d.against > 0 then text = text .. " (" .. Plural(d.against, "vote") .. " against from the start)" end
		if d.given and mine then table.insert(rows, { text = what .. " goes back: you offered peace without demands." })
		else
			local n, cost = War.Votes(d, side), War.NextCost(d, side)
			local buttons = { (w.points[me] or 0) >= cost and { "Vote (" .. cost .. ")", { Do = "VOTE", War = w.id, Key = d.key, More = 1, Votes = n } } or { "Vote (" .. cost .. ")", off = true } }
			-- On the left, so that "Vote" stays where it was and a second click does not undo the first.
			if d.votes[side][n] == me then table.insert(buttons, 1, { "Take back", { Do = "VOTE", War = w.id, Key = d.key, More = 0, Votes = n } }) end
			table.insert(rows, { text = text .. ". Your side's votes " .. (mine and "for" or "against") .. ": " .. n, buttons = buttons })
			if mine and d.kind == "CITY" then
				local you = d.by == me
				local cost, gain = War.KeepCost(w, side), War.BackGain(S, d.key)
				local text = "If you do not win " .. what .. ", " .. (you and "you " or world.Name(d.by) .. " ") .. (d.keep and (you and "keep" or "keeps") .. " it" .. (cost > 0 and ", which adds " .. cost / 2 .. " to " .. (you and "your" or "its") .. " tension score." or ".") or (you and "give" or "gives") .. " it back to " .. world.Name(d.back) .. (gain > 0 and ", which takes up to " .. gain / 2 .. " off the tension." or "."))
				table.insert(rows, { text = text, buttons = you and { d.keep and { "Give back", { Do = "KEEP", War = w.id, Key = d.key, Keep = 0 } } or { "Keep it", { Do = "KEEP", War = w.id, Key = d.key, Keep = 1 } } } or nil })
			elseif d.kind == "CITY" then
				table.insert(rows, { text = "If you block this, " .. world.Name(d.by) .. (world.Human(d.by) and " can still keep " .. what .. (War.KeepCost(w, d.side) > 0 and ", but that adds " .. War.KeepCost(w, d.side) / 2 .. " to its tension score." or ".") or " gives " .. what .. " back to " .. (d.back == me and "you" or world.Name(d.back)) .. ".") })
			end
		end
	end
end
local RESULTS = { WON = "%s won %s from %s", KEPT = "%s kept %s without winning it from %s", BACK = "%s gave %s back to %s" }
local function News(rows, S, world, me, title, fresh)      -- fresh: only what this turn brought; otherwise only the older things
	local first = true
	local function Who(p) return p == me and "you" or world.Name(p) end
	for _, n in ipairs(S.news or {}) do if (n.turn == world.Turn()) == fresh then
		if first then table.insert(rows, { text = title, title = true }); first = false end
		local count = n.votes and not n.given and " (" .. n.votes .. " votes to " .. n.against .. ")" or ""
		local text
		if n.result == "PEACE" then text = "Peace between " .. Team(world, n.a, me) .. " and " .. Team(world, n.b, me)
		elseif n.result == "OVER" then text = (n.gone and world.Name(n.gone) or "The enemy") .. " is destroyed, so its war with " .. Team(world, n.a, me) .. " ends without a conference" .. ((n.raised or 0) > 0 and ". Keeping " .. Plural(n.cities, "captured city"):gsub("citys$", "cities") .. " raised world tension by " .. n.raised / 2 or "")
		elseif n.result == "THREAT" then text = Who(n.by) .. (n.by == me and " are" or " is") .. " now the main threat to world peace"
		elseif n.result == "CALM" then text = Who(n.by) .. (n.by == me and " are" or " is") .. " no longer the main threat, and nobody else is"
		elseif n.result == "JOINED" then text = Who(n.by) .. " joined the war against " .. Team(world, n.b, me)
		elseif n.result == "SPOILS" then text = Who(n.by) .. " got " .. n.gold .. " gold for " .. (n.by == me and "your" or "its") .. " part in the war"
		elseif n.result == "GOLD" then text = Who(n.from) .. (n.from == me and " pay" or " pays") .. " gold to " .. Who(n.by) .. count
		elseif n.result == "NOGOLD" then text = Who(n.by) .. " did not win gold from " .. Who(n.from) .. count
		elseif View.NEWS and View.NEWS[n.result] then text = View.PartNews(n, world, me)
		else text = RESULTS[n.result]:format(Who(n.by), world.CityName(n.x, n.y), Who(n.from)) .. count end
		table.insert(rows, { text = "Turn " .. n.turn .. ": " .. text:sub(1, 1):upper() .. text:sub(2) .. "." })
	end end
end
local function Tension(rows, S, world, me)
	local threat, foe, now = War.Threat(S, world), War.Foe(S, world), War.Tension(S)
	local team = threat and world.Team(threat)
	local function Who(p) return p == me and "you" or world.Name(p) end
	local list, causes = {}, {}
	for _, p in ipairs(world.Majors()) do if War.Score(S, p) > 0 then table.insert(list, p) end end
	table.sort(list, function(a, b) if S.score[a] ~= S.score[b] then return S.score[a] > S.score[b] end return a < b end)
	for _, p in ipairs(list) do table.insert(causes, Who(p) .. " " .. War.Score(S, p)) end
	table.insert(rows, { text = "World tension: " .. now .. " of " .. R.HEAT_MOST / 2 .. "." .. (#causes > 0 and " Caused by " .. table.concat(causes, ", ") .. "." or "") })
	local text = threat and "Main threat: " .. Who(threat) .. "." or "No country is the main threat. That takes a score of " .. R.THREAT / 2 .. " and a lead of " .. R.LEAD / 2 .. "."
	if S.joining then
		local held = {}
		if foe then for _, p in ipairs(world.Majors()) do      -- only a truce still holds these back
			local stage, ends = War.Listed(world.Civ(p)), War.TruceEnd(S, world, p, foe)
			if stage and now >= War.STAGES[stage].at and ends > world.Turn() and War.CanJoin(S, world, p, foe) and not War.Joiner(S, world, p) then
				held[p] = true
				text = text .. " " .. world.Name(p) .. " can join the war against " .. Team(world, foe, me) .. " from turn " .. ends .. ", when its truce ends."
			end
		end end
		local passed = foe and S.against == foe and S.stages or {}      -- another main threat starts from the first group again
		for i, stage in ipairs(War.STAGES) do if not passed[i] then      -- only the next group that still has somebody in it
			local names = {}
			for _, p in ipairs(world.Majors()) do
				local already = War.HasHuman(world, world.Team(p)) or team and world.Team(p) == team or foe and (S.joined[p .. ":" .. foe] or War.Between(S, world, p, threat) or War.Joiner(S, world, p))
				if stage.civs[world.Civ(p)] and not already and not held[p] then table.insert(names, world.Name(p)) end
			end
			if #names > 0 then
				local s, soon = #names == 1 and "s" or "", now >= stage.at      -- high enough already: only the pause between two groups is left
				if foe then text = text .. (soon and " " or " At " .. stage.at .. ", ") .. Join(names) .. (soon and " will soon join" or " join" .. s) .. " the war against " .. Team(world, foe, me) .. "."
				elseif threat then text = text .. " If " .. Team(world, team, me) .. (#War.Members(world, team) == 1 and team ~= world.Team(me) and " attacks" or " attack") .. " a country, " .. Join(names) .. " join" .. s .. " against " .. (team == world.Team(me) and "your side" or "it") .. " at " .. stage.at .. "."
				else text = text .. " If the main threat attacks a country, " .. Join(names) .. " join" .. s .. " against it at " .. stage.at .. "." end
				break
			end
		end end
	end
	table.insert(rows, { text = text })
end
function View.Rows(S, world, me)
	local rows, any, listed = {}, false, false
	Tension(rows, S, world, me)
	if S.on then
		local answers = Part(View.Answers, S, world, me)
		listed = answers ~= nil
		answers = answers or { { text = BROKEN } }
		if #answers > 0 then table.insert(rows, { text = "Needs your answer", title = true }) end
		for _, row in ipairs(answers) do table.insert(rows, row) end
	end
	News(rows, S, world, me, "This turn", true)
	local function Rank(w) return w.conference and 1 or w.asks[3 - (War.Side(w, world, me) or 1)] and not w.asks[3 - (War.Side(w, world, me) or 1)].answer and 2 or not w.set and 3 or 4 end
	local wars = {}
	for _, w in ipairs(S.wars) do table.insert(wars, w) end
	table.sort(wars, function(a, b) local x, y = Rank(a), Rank(b) if x ~= y then return x < y end return a.id < b.id end)      -- what needs a decision comes first
	for _, w in ipairs(wars) do
		local side = War.Side(w, world, me)
		if side then
			any = true
			table.insert(rows, { title = true, text = "War with " .. Team(world, w.teams[3 - side], me) .. ", turn " .. (world.Turn() - w.start + 1) })
			Points(rows, S, world, w, me, side)
			Contribution(rows, world, w, me, side)
			Occupied(rows, S, world, w, side)
			if w.conference then Conference(rows, S, world, w, me, side)
			else Goals(rows, S, world, w, me, side); Friends(rows, S, world, w, me, side); Peace(rows, S, world, w, me, side, listed) end
		end
	end
	for _, w in ipairs(wars) do
		local friend, enemy = War.CanHelp(S, world, w, me)
		if friend then
			table.insert(rows, { title = true, text = "War between " .. world.Name(friend) .. " and " .. Team(world, enemy, me) })
			table.insert(rows, { text = "You can join on the side of " .. world.Name(friend) .. ". You get a war of your own, with your own goals and peace.", buttons = { { "Join", { Do = "HELP", War = w.id } } } })
		end
	end
	if not any then table.insert(rows, { text = "You are not at war. Your war fatigue is " .. (S.fat[me] or 0) .. " of " .. R.BROKEN .. "." }) end
	if S.on then for _, f in ipairs({ View.HomeRows, View.CrisisRows, View.AmbitionRows }) do if not Part(f, rows, S, world, me) then table.insert(rows, { text = BROKEN }) end end end
	News(rows, S, world, me, "What happened before", false)
	return rows
end
-- How many things wait for this player, and the open conferences and news about this player's own wars
-- (the window opens by itself once for each: a conference lasts one turn, and a new enemy leaves three turns to choose goals).
function View.Waiting(S, world, me)
	local n, open = 0, {}
	for _, w in ipairs(S.wars) do
		local side = War.Side(w, world, me)
		if side then
			if w.conference then n = n + 1; table.insert(open, w.id)
			else
				local ask, goals = w.asks[3 - side], 0
				for _, g in ipairs(w.goals) do if g.side == side then goals = goals + 1 end end
				if ask and not ask.answer then n = n + 1 end
				if not w.set and goals == 0 then n = n + 1 end
			end
		end
	end
	for _, item in ipairs(S.news or {}) do
		local mine = world.Team(me)
		if item.turn == world.Turn() and (item.result == "THREAT" or item.result == "JOINED" and item.b == mine or item.result == "PEACE" and (item.a == mine or item.b == mine)) then table.insert(open, "news" .. item.turn) break end
	end
	if S.on then
		local answers = Part(View.Answers, S, world, me)
		if answers then n = #answers end      -- if that list failed, the count from above stays
		for _, c in ipairs(War.Crises(S)) do if c.state == "ASKED" and world.Team(c.owner) == world.Team(me) then table.insert(open, "crisis" .. c.id) end end
	end
	return n, open
end
