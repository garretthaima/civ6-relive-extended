local p={Location=SaveLocations.LOCAL_STORAGE,Type=SaveTypes.SINGLE_PLAYER,FileType=SaveFileTypes.GAME_CONFIGURATION,IsAutosave=false,IsQuicksave=false,Directory=SaveDirectories.DEFAULT,Name="WarPlay"}
GameConfiguration.SetToDefaults()
print("load", Network.LoadGame(p, ServerType.SERVER_TYPE_NONE))
