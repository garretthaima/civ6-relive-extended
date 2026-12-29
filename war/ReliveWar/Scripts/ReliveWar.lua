-- Connects the rules to the game: watches wars, fights and cities, takes the players' choices, and carries out what a conference decides.
include "ReliveWarRules"
include "ReliveWarWorld"
include "ReliveWarCrisis"
include "ReliveWarHome"
include "ReliveWarEngine"
local SAVE = "RWAR_STATE"
local function Log(...) local t = { ... } for i = 1, select("#", ...) do t[i] = tostring(t[i]) end print("RWAR|" .. Game.GetCurrentGameTurn() .. "|" .. table.concat(t, "|")) end
local function Safe(what, f, ...)
	local ok, v = pcall(f, ...)
	if ok then return v end
	Log("ERROR", what, v)
end

local function Switches(s)      -- only in a new game: a save from before these parts existed keeps them off
	local parts, known = { "crisis", "home", "ambition", "revenge" }, false
	local function Value(part) return GameConfiguration.GetValue("RWAR_" .. part:upper()) end
	for _, part in ipairs(parts) do known = known or Value(part) ~= nil end      -- none of them: a saved setup from before the checkboxes existed; they are on by default
	for _, part in ipairs(parts) do
		local v = Value(part)
		if not known or v == 1 or v == true then s.on = s.on or {}; s.on[part] = true end
	end
	local v = Value("noloyalty")
	s.noloyalty = v == nil or v == 1 or v == true or nil      -- on by default, also for a saved setup from before this checkbox existed
	return s
end
local saved = Game:GetProperty(SAVE)
local S = War.Upgrade(saved and Safe("load", War.Unpack, saved) or Switches(War.New()))
local function Save() Game:SetProperty(SAVE, War.Pack(S)); Game:SetProperty("RWAR_ACTIVE", 1) end      -- RWAR_ACTIVE tells the map's script that joining is handled here

local world = {
	Turn = function() return Game.GetCurrentGameTurn() end,
	Majors = function() local ids = PlayerManager.GetAliveMajorIDs(); table.sort(ids); return ids end,
	Team = function(p) return Players[p]:GetTeam() end,
	Human = function(p) return Players[p]:IsHuman() end,
	Alive = function(p) return Players[p]:IsAlive() end,
	Civ = function(p) return PlayerConfigurations[p]:GetCivilizationTypeName() end,
	Distance = function(a, b, c, d) return Map.GetPlotDistance(a, b, c, d) end,
	CityOwner = function(x, y) local c = CityManager.GetCityAt(x, y); return c and c:GetOwner() or nil end,
	Capital = function(p) local c = Players[p]:GetCities():GetCapitalCity(); return c and (c:GetX() .. ":" .. c:GetY()) or nil end,
	Cities = function(p)
		local out = {}
		for _, c in Players[p]:GetCities():Members() do table.insert(out, { x = c:GetX(), y = c:GetY() }) end
		table.sort(out, function(a, b) if a.x ~= b.x then return a.x < b.x end return a.y < b.y end)
		return out
	end,
}
War.AddFacts(world)
local major = {}
local function IsMajor(p) if p == nil or p < 0 then return false end if major[p] == nil then major[p] = Players[p] ~= nil and Players[p]:IsMajor() end return major[p] end

local function EachPair(teamA, teamB, f)
	for _, a in ipairs(world.Majors()) do for _, b in ipairs(world.Majors()) do if world.Team(a) == teamA and world.Team(b) == teamB then f(a, b) end end end
end
local function Start(attacker, defender, joined, helped, promise, doubt)
	local w = War.Begin(S, world, attacker, defender, joined, helped, promise, doubt)
	Log(helped and "HELPS" or joined and "JOINED" or "WAR", w.id, world.Civ(attacker), world.Civ(defender), "goals so far " .. #w.goals .. ", tension " .. War.Tension(S) .. (w.uncounted and ", adds no tension" or ""))
	EachPair(w.teams[1], w.teams[2], function(x, y) Safe("block peace", WarEngine.BlockPeace, x, y) end)
end
-- Who attacked: the game's list of grievances says it for almost every war. When that is silent, it was a reconquest, liberation or protectorate war, and
-- mostly only one side had the right to it. Only when that says nothing either, the old way: a human's own screen reports it (DECLARED below). The rest are noticed when the next country's turn starts and count as the previous one's. If that one is in neither side (the map's own script
-- declares wars between turns, or all turns run at once), a war
-- with a human that no human reported counts as the computer's, and whoever is in more of the new wars counts as the one that started them.
-- The old way can be wrong, so such a war is UNSURE and never adds world tension to anyone.
local function HasHuman(p) for _, q in ipairs(world.Majors()) do if world.Team(q) == world.Team(p) and world.Human(q) then return true end end return false end
local function OnlyOne(teamA, teamB, what, f, turn)      -- the one of the two teams for which this is true of any pair; nil if it is true of both or neither
	local yes = {}
	for _, x in ipairs(world.Majors()) do for _, y in ipairs(world.Majors()) do
		local tx, ty = world.Team(x), world.Team(y)
		if tx == teamA and ty == teamB or tx == teamB and ty == teamA then
			local ok, v = pcall(f, x, y, turn)
			if not ok then Log("ERROR", what, v) return nil end
			yes[tx] = yes[tx] or v
		end
	end end
	if yes[teamA] and not yes[teamB] then return teamA elseif yes[teamB] and not yes[teamA] then return teamB end
end
local function Attacker(teamA, teamB)      -- the team that attacked, as the game wrote it down, how that is known, and "PULLED" if it was only a call for help; every pair of the two teams is asked, a declaration counts more than a call for help
	local found
	for _, x in ipairs(world.Majors()) do for _, y in ipairs(world.Majors()) do
		if world.Team(x) == teamA and world.Team(y) == teamB then
			local ok, by, direct = pcall(WarEngine.WhoDeclared, x, y, world.Turn() - 1)      -- a war can be noticed one turn late
			if not ok then Log("ERROR", "who declared", by) return found, "the game says so", "PULLED" end
			if by and direct then return world.Team(by), "the game says so" end
			found = found or by and world.Team(by)
		end
	end end
	if found then return found, "the game says so", "PULLED" end
	found = OnlyOne(teamA, teamB, "right to a war", WarEngine.Reason, world.Turn())
	return found, "only it had the right to a war without grievances"
end
local function Watch(actor, only)      -- only: look just at wars of the actor with this team
	local ids, fresh, count = world.Majors(), {}, {}
	for _, a in ipairs(ids) do for _, b in ipairs(ids) do
		local ta, tb = world.Team(a), world.Team(b)
		local wanted = not only or ta == only and tb == world.Team(actor) or tb == only and ta == world.Team(actor)
		if a < b and wanted and ta ~= tb and Players[a]:GetDiplomacy():IsAtWarWith(b) and not War.Between(S, world, a, b) then
			table.insert(fresh, { a, b })
			count[ta], count[tb] = (count[ta] or 0) + 1, (count[tb] or 0) + 1
		end
	end end
	local turn = actor and actor >= 0 and Players[actor] and world.Team(actor)
	local order, late = {}, {}      -- wars that were declared come before those of allies who were only called, see PULLED in War.Begin
	for _, pair in ipairs(fresh) do
		pair.known, pair.how, pair.doubt = Attacker(world.Team(pair[1]), world.Team(pair[2]))
		if not pair.known then pair.doubt = "UNSURE" end
		table.insert(pair.doubt == "PULLED" and late or order, pair)
	end
	for _, pair in ipairs(late) do table.insert(order, pair) end
	for _, pair in ipairs(order) do
		local a, b = pair[1], pair[2]
		local ta, tb = world.Team(a), world.Team(b)
		if not War.Between(S, world, a, b) then      -- a teammate's pair may have started it just now
			local known, how = pair.known, pair.how
			local swap = (known or turn) == tb
			if not known and turn ~= ta and turn ~= tb then
				if HasHuman(a) ~= HasHuman(b) then swap = HasHuman(a) else swap = count[tb] > count[ta] end
			end
			if swap then a, b = b, a end
			if turn == world.Team(a) and Players[actor]:GetDiplomacy():IsAtWarWith(b) then a = actor end      -- which one of a team declared it: the game writes it down for all of them, but only one of them had the turn
			Log("ATTACKER", world.Civ(a), "of " .. world.Civ(b), known and how or (turn == ta or turn == tb) and "it was its turn" or "a guess")
			Start(a, b, false, not War.Refused(S, world, a, b) and War.FriendAgainst(S, world, a, b) or nil, nil, pair.doubt)      -- a war after a refused demand is its own
		end
	end
	local left, alive = {}, {}
	for _, p in ipairs(ids) do alive[world.Team(p)] = true end
	for _, w in ipairs(S.wars) do
		local on = false
		EachPair(w.teams[1], w.teams[2], function(x, y) on = on or Players[x]:GetDiplomacy():IsAtWarWith(y) end)
		if on or w.conference or not (alive[w.teams[1]] and alive[w.teams[2]]) then table.insert(left, w)      -- the rules settle an open conference even if the peace is there already, and a war whose enemy is destroyed
		else Log("ENDED", w.id, "without a conference") end
	end
	S.wars = left
end
world.Peace = function(teamA, teamB)      -- the rules settle a conference only after the game has really made the peace
	local done = true
	EachPair(teamA, teamB, function(x, y) local ok = Safe("peace", WarEngine.MakePeace, x, y); Log("PEACE", world.Civ(x), world.Civ(y), ok); done = done and ok == true end)
	return done
end
local function Declare(a)      -- returns the first enemy it is really at war with now
	local against
	EachPair(world.Team(a.by), a.team, function(x, y) if Safe("declare", WarEngine.DeclareWar, x, y) and x == a.by then against = against or y end end)
	return against
end
local function Loyal(p) for _, c in ipairs(War.Loyal(S, world, p)) do Safe("loyal", WarEngine.MakeLoyal, c.x, c.y) end end
local DO = {
	PEACE = function() end,      -- made already, see above
	GIVE = function(a) Log("GIVE", a.x .. ":" .. a.y, world.Civ(a.to), Safe("give", WarEngine.GiveCity, a.x, a.y, a.to)) end,
	GOLD = function(a) Safe("gold", WarEngine.PayGold, a.from, a.to, a.amount) end,
	SPOILS = function(a) Log("SPOILS", a.war, world.Civ(a.to), a.amount); Safe("spoils", WarEngine.GiveGold, a.to, a.amount) end,
	RESULT = function(a) Log("RESULT", a.war, a.key, a.result, world.Civ(a.by), "against " .. world.Civ(a.from)) end,
	JOIN = function(a)
		local against = Declare(a)
		if not against then Log("JOIN", world.Civ(a.by), "refused by the game, tried again next turn")
		elseif not War.Between(S, world, a.by, against) then Start(a.by, against, true, nil, a.promise) end
	end,
	HELP = function(a)
		local against, helped = Declare(a), War.Get(S, a.war)
		if not against then Log("HELP", world.Civ(a.by), "refused by the game") return false end
		if helped and not War.Between(S, world, a.by, against) then Start(a.by, against, false, not War.Refused(S, world, a.by, against) and helped or nil) end      -- a war after a refused demand is its own
		return true
	end,
	OVER = function(a) Log("OVER", a.war) end,
	-- From the parts that can be switched on
	ATTACK = function(a)      -- a country starts a war of its own: after a refused demand
		if War.Between(S, world, a.by, a.against) then return end
		local against = Declare({ by = a.by, team = world.Team(a.against) })
		if not against then Log("ATTACK", world.Civ(a.by), "refused by the game")
		elseif not War.Between(S, world, a.by, against) then Start(a.by, against, false) end      -- its own war, also if a friend fights that country already
	end,
	CEDE = function(a)
		local ok = Safe("cede", WarEngine.GiveCity, a.x, a.y, a.to)
		Log("CEDE", a.x .. ":" .. a.y, world.Civ(a.from), world.Civ(a.to), ok)
		if ok then War.Ceded(S, world, a.to, a.from, a.x, a.y) end
	end,
	CHARGE = function(a) Safe("charge", WarEngine.GiveGold, a.from, -a.amount) end,
	PAY = function(a) Log("PAY", world.Civ(a.to), a.amount); Safe("pay", WarEngine.GiveGold, a.to, a.amount) end,
}
local function Bonus() if War.On(S, "home") then for _, p in ipairs(world.Majors()) do Safe("bonus", WarEngine.SetBonus, p, War.Strong(S, p)) end end end
local function OnTurn()
	local on = MapConfiguration.GetValue("ReliveAtlanticEntry")      -- the map's own checkbox for countries joining a war
	S.joining = on ~= false and on ~= 0
	Watch(S.actor)
	S.actor = nil
	local before = War.Pack(S)
	local acts = Safe("rules", War.Turn, S, world)
	if not acts then S, acts = War.Unpack(before), {} end      -- never go on with a half finished turn
	for _, a in ipairs(acts) do Safe(a.act, DO[a.act], a) end
	War.Returned(S, world)      -- a city that a conference has just given back lowers tension at once
	Loyal()
	Bonus()
	local scores = {}
	for _, p in ipairs(War.Keys(S.score)) do table.insert(scores, world.Civ(p) .. " " .. War.Score(S, p)) end
	Log("TENSION", War.Tension(S), #S.wars .. " wars", S.threat and "main threat " .. world.Civ(S.threat) or "no main threat", table.concat(scores, "; "))
	for _, w in ipairs(S.wars) do
		local text = {}
		for _, p in ipairs(War.Keys(w.points)) do table.insert(text, world.Civ(p) .. " " .. w.points[p] .. " points, fatigue " .. (S.fat[p] or 0)) end
		Log("STATE", w.id, "since " .. w.start, table.concat(text, "; "), w.conference and "conference open" or (w.broken[1] or w.broken[2]) and "one side is worn out" or "")
	end
	Save()
end
local function OnPlayer(p) Watch(S.actor); S.actor = p; Save() end

local function Dead(p, unit) local u = unit and unit >= 0 and Players[p]:GetUnits():FindID(unit); return u and (u:IsDead() or u:IsDelayedDeath()) end
local function OnCombat(attacker, attackerUnit, defender, defenderUnit)
	if not IsMajor(attacker) or not IsMajor(defender) then return end
	if not War.Between(S, world, attacker, defender) then Watch(attacker); Save() end      -- war can be declared and fought in the same turn; saved at once for a player who joins now
	local a, d = Dead(attacker, attackerUnit), Dead(defender, defenderUnit)
	if a then War.Kill(S, world, defender, attacker) end
	if d then War.Kill(S, world, attacker, defender) end
	if a or d then Save() end
end
local function OnCity(new, old, _, x, y) if IsMajor(new) and IsMajor(old) then if not War.Between(S, world, new, old) then Watch(new) end War.CityTaken(S, world, new, old, x, y); War.Returned(S, world); Loyal(); Save() end end

-- The players' choices. They come from the screen through the game's own synced command, so every computer runs them in the same order.
local COMMANDS = {
	DECLARED = function(p, k) if not IsMajor(k.Against) then return false end Watch(p, world.Team(k.Against)); return true end,
	GOAL = function(p, k) return War.AddGoal(S, world, p, k.War, k.Kind, k.Target, k.X, k.Y) end,
	NOGOAL = function(p, k) return War.RemoveGoal(S, world, p, k.War, k.Kind, k.Target, k.X, k.Y) end,
	ASK = function(p, k) return War.Ask(S, world, p, k.War, k.Free == 1) end,
	ANSWER = function(p, k) return War.Answer(S, world, p, k.War, k.Yes == 1) end,
	VOTE = function(p, k) return War.Vote(S, world, p, k.War, k.Key, k.More == 1, k.Votes) end,
	HELP = function(p, k) local a = War.Help(S, world, p, k.War); return a ~= nil and DO.HELP(a) end,
	KEEP = function(p, k) return War.Keep(S, world, p, k.War, k.Key, k.Keep == 1) end,
}
local function PartCommand(p, k)
	local c = k and War.Commands[k.Do]
	if not c or not War.On(S, c.part) then return false end
	local before = War.Pack(S)
	local done, ok, acts = pcall(c.f, S, world, p, k)
	if not done or not ok then      -- all or nothing
		if not done then Log("ERROR", k.Do, ok) end
		S = War.Unpack(before)
		return false
	end
	for _, a in ipairs(acts or {}) do Safe(a.act, DO[a.act], a) end
	Loyal(); Bonus()
	return true
end
local function OnCommand(p, k)
	local f = k and COMMANDS[k.Do] or PartCommand
	Log("COMMAND", world.Civ(p), k and k.Do, f(p, k) or false)
	Save()
end

GameEvents.OnGameTurnStarted.Add(function() Safe("turn", OnTurn) end)
GameEvents.PlayerTurnStarted.Add(function(p) Safe("player", OnPlayer, p) end)      -- OnPlayerTurnEnded exists too, but never comes
GameEvents.PlayerTurnStartComplete.Add(function(p) if IsMajor(p) then Safe("loyal", Loyal, p); if War.On(S, "home") then Safe("bonus", WarEngine.SetBonus, p, War.Strong(S, p)) end end end)      -- the game takes loyalty away while a country's turn begins, so it is filled up again after that
GameEvents.OnCombatOccurred.Add(function(...) Safe("combat", OnCombat, ...) end)
GameEvents.CityConquered.Add(function(...) Safe("city", OnCity, ...) end)
GameEvents.RWAR_Command.Add(function(p, k) Safe("command", OnCommand, p, k) end)
