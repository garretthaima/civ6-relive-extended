-- Relive 1911: load check only.
local function Marker(name)
	local row = GameInfo.GlobalParameters[name]
	return row and tostring(row.Value) or "MISSING"
end

print("Relive1911 loaded, version " .. Marker("R1911_VERSION"))
print("Relive1911 sees Relive civs: " .. Marker("R1911_SEES_RELIVE") .. " (expect 1)")
print("Relive1911 sees YnAMP starts: " .. Marker("R1911_SEES_YNAMP") .. " (expect more than 0)")
