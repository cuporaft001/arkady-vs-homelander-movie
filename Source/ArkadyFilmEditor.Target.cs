using UnrealBuildTool;
using System.Collections.Generic;

public class ArkadyFilmEditorTarget : TargetRules
{
    public ArkadyFilmEditorTarget(TargetInfo Target) : base(Target)
    {
        Type = TargetType.Editor;
        DefaultBuildSettings = BuildSettingsVersion.Latest;
        IncludeOrderVersion = EngineIncludeOrderVersion.Latest;
        ExtraModuleNames.Add("ArkadyFilm");
    }
}
