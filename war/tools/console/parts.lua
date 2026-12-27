-- For the room "ReliveWar", in a test game without wars: tries what the four parts need from Civ 6 and prints what really happened. Run it on two different turns; the second time shows whether the bonus and the peace held.
local function try(what, f, ...) local ok, a, b = pcall(f, ...); print("PARTS|" .. what .. "|" .. (ok and "ok" or "FAILED") .. "|" .. tostring(a) .. "|" .. tostring(b)) return ok and a end
local ids = PlayerManager.GetAliveMajorIDs()
local facts = {} ; War.AddFacts(facts)
for _, p in ipairs(ids) do
	try("strength " .. p, facts.Strength, p); try("gold " .. p, facts.Gold, p); try("claim price " .. p, facts.ClaimPrice, p)
	for _, q in ipairs(ids) do if p < q then try("met " .. p .. "/" .. q, facts.Met, p, q); try("friends " .. p .. "/" .. q, facts.Friends, p, q) end end
end
local function Count(p) local n, all = 0, 0 for _, u in Players[p]:GetUnits():Members() do if GameInfo.Units[u:GetType()].Combat > 0 then all = all + 1; n = n + u:GetAbility():GetAbilityCount("ABILITY_RWAR_PUSH") end end return n .. " of " .. all end
try("bonus before", Count, ids[1])
try("bonus on", WarEngine.SetBonus, ids[1], true); try("bonus after on", Count, ids[1])
try("agendas", function() local n = 0 for _ in GameInfo.RandomAgendasInEra() do n = n + 1 end return n end)
for _, part in ipairs({ "CRISIS", "HOME", "AMBITION", "REVENGE" }) do try("switch " .. part, function() return GameConfiguration.GetValue("RWAR_" .. part) end) end
