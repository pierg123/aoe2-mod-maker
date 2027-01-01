# Script functions that have been used

109 functions of the game's script language (XS), written down from the scripts of real mods. All of them have run in the game; those in part 10 only in a script that records matches. Values in [brackets] may be left out. The names of attributes, resources and colors with their numbers are in starter/ref/constants.xs.

Not listed here does not mean it does not exist: the game knows about 290. The game's own folder resources/_common/xs holds Constants.xs (all constants) and Effects.xs (the functions its technologies call, good examples of the makers' own style); its xs.txt holds nothing. mod/lint.sh checks every call against the game's list, names and types of the values included.

## 1. Arrays

| function | notes |
|---|---|
| int xsArrayCreateInt(int size, [int first], [string name]) | gives the number of the array. Every name only once in a match. Also ...Float and ...String |
| int xsArrayGetInt(int array, int index) | also ...Float, ...String. In engine.xs simply name[index] |
| bool xsArraySetInt(int array, int index, int value) | also ...Float, ...String. In engine.xs name[index] = value; |
| int xsArrayGetSize(int array) | |

## 2. Units on the map

A unit has a number of its own; the kind of unit has an object number (74 is a Militia).

| function | notes |
|---|---|
| int xsCreateUnit(int object, int player, vector place, [bool foundation], [bool sound], [bool lookForRoom]) | the new unit's number, or -1. We pass false three times |
| bool xsDoesUnitExist(int unit) | we also ask for its health, see lives() in engine.xs |
| float xsGetUnitHitpoints(int unit), bool xsSetUnitHitpoints(int unit, float health) | |
| vector xsGetUnitPosition(int unit), bool xsSetUnitPosition(int unit, vector place, [bool lookForRoom]) | moves at once, also to a hidden corner |
| int xsGetUnitOwner(int unit), bool xsSetUnitOwner(int unit, int player, [bool flash]) | |
| int xsGetUnitObjectId(int unit) | what kind it is |
| bool xsRemoveUnit(int unit) | only works in the unit's first second |
| bool xsSetUnitName(int unit, string name), string xsGetUnitName(int unit, [bool internal]) | Do not use it on a unit whose values change later: from then on it keeps its attack, armor, speed and maximum health for good, whatever xsEffectAmount or a technology does to its type. A caption is harmless |
| bool xsSetUnitCaption(int unit, string text) | text above the head. Keep it to a few letters |
| float xsGetUnitProperty(int unit, int property, [int]), bool xsSetUnitProperty(int unit, int property, float value, [int]) | cUnitStance (0 to 3), cUnitSelectable, cUnitTargetable, cUnitAttackable, cUnitDeletable |
| bool xsTaskUnits(int array, int action, [vector place], [int target], ...) | orders for all units in an array. cActionTypeMove, cActionTypeAttackMove, cActionTypeDefault (like a right click), cActionTypeKill. Target -1 for none |
| bool xsStopUnit(int unit) | |
| int xsGetUnitTargetUnitId(int unit) | whom it is busy with, or -1 |
| vector xsGetUnitMoveTarget(int unit) | where it is going |
| float xsGetUnitBuildPoints(int unit) | how far a building is |
| int xsGetPlayerUnitIds(int player, int objectOrClass, [int array]) | fills the array and gives it back. We always pass an array of our own |
| bool xsFlashUnit(int unit, [int player], [int sound]) | draws the eye to it |
| bool xsTrainObject(int building, int object, int count) | orders units in a building, by the unit's number of the building |

## 3. Kinds of units and technologies

| function | notes |
|---|---|
| void xsEffectAmount(int effect, int object, int attribute, float value, [int player], [int]) | the workhorse: changes a kind of unit for one player, also those already standing. See part 7 of the facts for the effects |
| float xsGetObjectAttribute(int player, int object, int attribute, [int class]) | reads the same values. The class is for attack and armor |
| int xsGetObjectCount(int player, int objectOrClass) | how many are alive |
| int xsGetObjectCountTotal(int player, int objectOrClass) | with foundations and those in training |
| bool xsSetObjectDescription(int player, int object, string text) | the text on its button |
| bool xsResearchTechnology(int tech, bool force, bool available, int player) | ask xsGetTechState first |
| int xsGetTechState(int tech, int player) | 3 means done |
| int xsGetObjectTaskCount(int object, int player), bool xsObjectTaskAmount(int object, int player, int index) | how many tasks a kind of unit has; loads one of them |
| void xsResetTaskAmount(), void xsTaskAmount(int field, float value), void xsTask(int object, int kind, int target, int player) | gives a kind of unit an ability: empty the form, fill in the fields, hand it in. Kinds: 152 riding damage, 154 plunder, 155 aura, 157 what happens to whoever is hit, 105 healing. Target -1 for everybody. Ready functions in extras.xs. The checker calls xsTask old, it works |
| bool xsModifyObjectTasks(int object, int player, int index, [bool edit]) | the newer way. Load a task from a unit that has it with xsObjectTaskAmount, change single fields, insert it at 0. With fields filled in by hand it did nothing |
| float xsGetTaskAmount(int field) | reads a field of the loaded task |
| bool xsModifyObjectTasks(int object, int player, int index, [bool change]) | writes the loaded task back. 0 - (index + 1) removes one. one mod takes work away from villagers this way |

## 4. Players

| function | notes |
|---|---|
| float xsPlayerAttribute(int player, int resource), void xsSetPlayerAttribute(int player, int resource, float value) | cAttributeFood, Wood, Stone, Gold, PopulationCap and several hundred more |
| string xsGetPlayerName(int player), string xsGetPlayerColorTag(int player) | the tag only at the very start of a line |
| bool xsSetPlayerName(int player, string name) | changes a row of the score box at any time, up to 105 letters. The way to keep lines of text on the screen |
| bool xsSetPlayerColor(int player, int color) | |
| int xsGetPlayerType(int player) | cPlayerTypeHuman, cPlayerTypeComputer |
| bool xsGetPlayerInGame(int player) | false when he is out |
| int xsGetPlayerCivilization(int player), string xsGetPlayerCivName(int player, [bool localized]) | |
| bool xsSetDiplomacy(int from, int to, int stance, [bool both]) | cDiplomacyAlly, cDiplomacyEnemy |
| void xsDeclareVictory(int player, [bool won]) | |
| int xsGetWorldPlayerId(int scenarioPlayer) | the place in the lobby that belongs to a player of the scenario |

## 5. Text, screen and sound

| function | notes |
|---|---|
| void xsChatData(string text, [int]) | to everybody |
| bool xsSendChat(string text, [int player], [bool silent]) | we use it to tell something to one player only |
| bool xsDisplayInstructions(string text, int seconds, int from, [int iconObject], [int panel], [bool], [bool], [string sound], [int player]) | cPanelTop, cPanelBottom. The last value says who sees it |
| bool xsClearInstructions([int panel], [int player]) | |
| bool xsDisplayTimer(int timer, string text, int time, [int unit], [bool restart], [int player]) | "<TIMER>" in the text becomes the time. Numbers 0 to 9. Nothing of it was to be seen in the game on the one PC where it was tried, in eight variants: show a countdown as a variable in an objective instead, and lines that stay through xsSetPlayerName |
| bool xsClearTimer(int timer, [int player]) | |
| bool xsSetViewPosition(int player, vector place, [int]) | moves the camera |
| bool xsPlaySound(string event, [int player], ...) | names in ref/sound_events.json |
| bool xsSetColorMood(int mood, [int seconds]) | hardly visible on some PCs |

## 6. Triggers and time

| function | notes |
|---|---|
| void xsSetTriggerVariable(int variable, int value), int xsTriggerVariable(int variable) | whole numbers only. How the script and triggers talk, and how numbers get onto the screen |
| int xsGetGameTime() | seconds |
| int xsGetWorldTime() | thousandths of a second |
| int xsGetVictoryCondition() | |

## 7. The record of a match

| function | notes |
|---|---|
| bool xsCreateFile([bool append]) | opens <scenario name>.xsdat in the player's profile folder. false starts it anew |
| bool xsWriteInt(int value), bool xsCloseFile() | see logw() in engine.xs and sim/readlog.py |

## 8. Several people

| function | notes |
|---|---|
| void xsResetNetData(), int xsWriteNetInt(int value), bool xsSendNetData(string function) | puts numbers in an envelope and calls the named function with them on every PC |
| int xsReadNetInt() | reads them there |
| int xsUnsyncGetLocalPlayerId() | who sits at this PC. For the screen only |
| int xsUnsyncGetPlayerSelectedUnitIds([int array], [int player]) | what he has selected. Send it on, never act on it directly |

## 9. Numbers

| function | notes |
|---|---|
| vector xsVectorSet(float x, float y, float z), float xsVectorGetX(vector v), float xsVectorGetY(vector v) | |
| int xsCeilToInt(float value) | xsCeilToInt(x - 0.5) rounds |
| int xsGetRandomNumberMax(int below), int xsGetRandomNumberLH(int from, int below) | for matches that must be repeatable use dice() of the starter |

## 10. Used only for recording matches

xsDisableSelf(), xsEnableRule(string rule), xsGetDiplomacy(int from, int to), xsGetGarrisonedInUnitId(int unit), xsGetMapWidth(), xsGetMapHeight(), xsGetMapID(), xsGetMapName(bool extension), xsGetMapTileAttribute(int x, int y, int attribute), xsGetNumPlayers(), xsGetPlayerNumberOfTechs(int player), xsGetTechAttribute(int player, int tech, int attribute, int index), xsGetTechName(int tech, int player, [bool internal]), xsGetUnitAttributeHeld(int unit, [int resource]), xsGetUnitCharge(int unit), xsIsObjectValid(int object, int player), xsOpenFile(string name), xsReadInt(), xsWriteString(string text), xsUnsyncIsSandboxMode().

## 11. Used by the game's own scripts, not by us yet [files]

Read in resources/_common/xs/Effects.xs and ailib of December 2026.

| function | what the game does with it |
|---|---|
| float xsGetHandicapMultiplier(int player) | 1 without a handicap. The game multiplies health, work rate and carry capacity of whole classes by it and divides training times |
| string xsGetString(int textNumber, bool localized) | the text behind a number of the game's texts, for a message |
| int xsGetPlayerNumberOfObjects(int player) | how many kinds of units the data file has, to go through all of them: `for (id = 0; <= xsGetPlayerNumberOfObjects(p))`. A loop may so end with `<=` |
| int xsGetVictoryType() | compared with cVictoryTypeConquest |
| bool xsArrayResizeInt(int array, int size) | makes a list longer or shorter |
| int xsGetGoal(int id), void xsSetGoal(int id, int value) | the goals of a computer player's own script, in ailib |

## 12. Announced for the update after the public preview of November 2026 [reported]

Not seen in a game yet. The first script that calls one shows whether a game has them; mod/lint.sh does not know them.

| function | what the notes say |
|---|---|
| bool xsSetObjectName(int player, int object, string name) | a name for a kind of unit |
| void xsCreateDecision(int id, int player, string text, string option1, string option2) | a panel that asks one player to choose between two answers |
| int xsGetDecisionChoice(int id), bool xsClearDecision(int id) | read the answer, close the panel |
| int xsGetNumUnitsOnTile(vector v), int xsGetUnitOnTile(vector v, int index), int xsGetUnitsOnTile(vector v, int array) | who stands on a tile |
| int bitLogRsh(int value, int by) | shifts bits to the right and fills with zeros |

Also announced: `ord()` and `chr()` know all letters, a script file may be included more than once, and the trigger effect Modify Attribute can choose its units with a script function of our own.
