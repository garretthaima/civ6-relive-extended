Automation.SetAutoStartEnabled(true)
GameConfiguration.SetToPreGame()
PlayerConfigurations[0]:SetSlotStatus(SlotStatus.SS_TAKEN)
UI.SetWorldRenderView(WorldRenderView.VIEW_3D) Events.SetGameEntryMethod("Create a Game") Network.HostGame(ServerType.SERVER_TYPE_NONE)
