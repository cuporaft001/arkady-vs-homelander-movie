using UnrealBuildTool;
using System.Collections.Generic;

public class ArkadyFilmTarget : TargetRules
{
    public ArkadyFilmTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Game;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("ArkadyFilm");
    }
}
