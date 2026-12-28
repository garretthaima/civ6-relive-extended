-- Facts about the game that only the parts that can be switched on need. The script and the war screen both add them to their "world".
local STEPS = { { tech = "TECH_RWW_MILITARY_TRAINING", price = 1000 }, { tech = "TECH_RWW_WAR_ENGINEERING", price = 400 } }      -- World War II and World War I infantry; the prices are about one and a half times what buying one costs
local FIRST_PRICE = 200
local function Speed(gold)      -- the game itself makes units dearer on slower speeds
	local speed = GameInfo.GameSpeeds[GameConfiguration.GetGameSpeedType()]
	return math.floor(gold * (speed and speed.CostMultiplier or 100) / 100)
end
function War.AddFacts(world)
	world.Gold = function(p) return math.floor(Players[p]:GetTreasury():GetGoldBalance()) end
	world.Met = function(a, b) return a == b or Players[a]:GetDiplomacy():HasMet(b) end
	world.Friends = function(a, b) local d = Players[a]:GetDiplomacy(); return d:HasDeclaredFriendship(b) or d:HasAllied(b) end      -- the game's own friendship or alliance
	world.Allied = function(a, b) return Players[a]:GetDiplomacy():HasAllied(b) end
	world.ClaimPrice = function(p)
		for _, step in ipairs(STEPS) do
			local tech = GameInfo.Technologies[step.tech]
			if tech and Players[p]:GetTechs():HasTech(tech.Index) then return Speed(step.price) end
		end
		return Speed(FIRST_PRICE)
	end
	world.Strength = function(p)      -- all fighting units: the best of their strengths times their health, in whole numbers
		local sum = 0
		for _, u in Players[p]:GetUnits():Members() do
			local info = GameInfo.Units[u:GetType()]
			if info and info.Combat > 0 then sum = sum + math.max(info.Combat, info.RangedCombat, info.Bombard) * (100 - u:GetDamage()) end
		end
		return math.floor(sum / 100)
	end
end
