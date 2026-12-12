# UE5 Film Pipeline — first animation block

This is the Unreal Engine 5 project scaffold for Arkady vs Homelander, kept separate from UnityFilm and Blender previs.

## First shot
`Content/Python/create_first_shot.py` creates an 8-second, 24 fps rooftop confrontation block with proxy figures for Arkady, Homelander and Denis, rooftop/city massing, cinematic directional and rim lighting, a CineCameraActor and a Level Sequence at `/Game/Cinematics/LS_AVH_FirstConfrontation`.

These primitive meshes are blocking proxies, not final character models or final animation quality.

## Requirements
- Unreal Engine 5.4.
- Enable Python Editor Script Plugin, Sequencer Scripting and Movie Render Pipeline.
- Open the project, run the script from the UE Python console, then inspect the Level Sequence in Sequencer before rendering.

## Colab/GitHub bridge
Colab does not include Unreal Engine by default. The existing GitHub workflow can authenticate and provision a Colab runtime, but a real UE 5.4 editor binary and its Python/Sequencer support must be verified there before a UE render can run. This scaffold does not claim that UE5 is already installed in Colab.
