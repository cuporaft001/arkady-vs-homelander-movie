# ARKADY PAROVOZOV vs HOMELANDER
## Production Bible v2.0 — screenplay lock

**Runtime:** 30:00 (post-credit portal beat included)  
**Format:** 9:16 vertical, 24 fps master; Russian dialogue; no music in this build.  
**Delivery target:** cinematic scene clips, separate dialogue stems, clean effects/ambience stem, final master with an empty music bus for the user's soundtrack.

## Core premise
Denis Orlov, a former Vought surveillance contractor, witnesses Homelander murder a laboratory employee and conceal the incident. Denis copies the original security recording and escapes. Homelander tracks him to a small railway station to erase the only independent evidence. Arkady Parovozov hears Denis's cry for help from his home on the Moon and reaches Earth in seconds.

The story is not a fair fight. Arkady is canonically stronger than Homelander. His near-light speed, spaceflight, cosmic durability, telescopic vision, super-hearing and superhuman strength make him overwhelmingly superior in a direct confrontation. Homelander's danger comes from cruelty, intimidation, hostage-taking and his willingness to endanger bystanders—not from being physically stronger than Arkady.

## Theme
Power is not permission. The strongest person in the room is the one who can protect others without needing applause.

## Canon ability lock — Arkady
- Flies in atmosphere and open space without a suit; can travel between the Moon and Earth in seconds.
- Near-light speed; can outrun lightning.
- Telescopic vision and extraordinary hearing over planetary distances.
- Superhuman strength, flight control and reflexes.
- Unharmed by vacuum and extreme cosmic conditions; can catch lightning with bare hands.
- Instantly understands emergency response and first aid.
- Breaks the fourth wall at the end to address the audience.
- Never arbitrarily forgets or loses these abilities to manufacture suspense.

## Homelander
He retains his recognizable powers, including flight, super-strength, durability and heat vision. Do not nerf him with a random weakness. His attacks can destroy buildings and threaten ordinary people, but cannot meaningfully injure Arkady. His psychological weakness is his need to control the room and be adored.

## Denis Orlov
An ordinary human, not a secret super-soldier and not a fighter. A former Vought surveillance contractor who knows how to preserve evidence and read security systems. He is frightened, but chooses to release the recording because the dead employee deserves the truth. Visual constants: dark practical jacket, muted shirt, jeans, cross-body evidence bag, phone and a small encrypted storage device.

## Visual identity
- Arkady: stylized 3D cartoon hero faithful to the supplied reference: massive friendly build, ginger curls, stone/sky-blue suit, red cape, railway-warning emblem, gloves and boots. Warm key light.
- Homelander: cinematic live-action realism, The Boys-inspired likeness and costume: swept blond hair, navy textured suit, gold eagle shoulder pieces, red gloves and cape details. Cold, hard-edged light.
- Denis: grounded realistic human design; natural proportions and restrained wardrobe.
- Keep the two visual worlds separate but physically integrated: shared shadows, reflections, dust, glass and lighting. Do not morph one character's art style into the other's.
- All shots 9:16, keep faces and action readable in a vertical frame. No generated captions, logos, watermarks or fake text.

## Story structure and exact runtime
| Time | Sequence | Story function |
|---|---|---|
| 00:00–02:30 | The recording | Denis witnesses the cover-up, copies the original evidence and escapes. |
| 02:30–04:30 | The station | Homelander finds Denis; civilians are threatened. |
| 04:30–09:00 | The arrival | Arkady's Moon home, bayan, flight, rescue and first confrontation. |
| 09:00–12:30 | City pursuit | Homelander tries to use crowds as leverage; Arkady evacuates and protects them. |
| 12:30–16:00 | Above the clouds | Homelander takes the fight skyward; Arkady survives effortlessly and dominates the exchange. |
| 16:00–22:00 | Industrial zone | Homelander endangers workers and infrastructure; Arkady saves everyone and Denis transmits the proof. |
| 22:00–24:30 | The last threat | Homelander tries one final hostage play; Arkady neutralizes every danger. |
| 24:30–28:15 | The decisive fight | Arkady defeats and restrains Homelander directly. No train trick and no unexplained weakness. |
| 28:15–29:20 | The truth and the lesson | Denis's recording is public; Arkady reassures the survivors. |
| 29:20–29:50 | Rhymed disclaimer | Arkady summarizes the lesson in a warm, child-friendly verse. |\n| 29:50–30:00 | Portal stinger | The green portal opens; only Arkady's silent visual reaction is shown. No voice, silhouette, dialogue or portal closure. |

## Staging rules
1. Arkady always prioritizes civilians. His pauses are deliberate rescue decisions, not inability to fight.
2. Homelander can create danger quickly, but Arkady can detect and reach victims immediately. Tension comes from choices, not fake power parity.
3. Arkady wins the final fight with clear physical superiority. He does not kill Homelander or humiliate civilians.
4. Denis contributes the evidence and makes the moral choice to publish it. He never suddenly gains combat skills.
5. The green portal appears only after Arkady's rhymed disclaimer. After it opens, show only Arkady noticing and turning toward it. No voice, dialogue, silhouette, portal closure or explanatory insert.
6. No music is generated or mixed. Keep dialogue, foley and ambience on separate tracks so the user can add music later.

## Audio
Voice map:
- ARKADY: 887a410da8fa40b1902115a56779bbcc
- HOMELANDER: 10f399ed80e64739bb0e713416a66d6e
- WITNESS (Denis Orlov): 0a690dbeb3984a9f88cd39353880775f

Dialogue is Russian. Every spoken line uses Fish Audio S3 free-form bracket directions plus per-line prosody (speed and volume) to shape performance. The authoritative script is `SCREENPLAY_30MIN_FINAL.md`; legacy files in `script/` are retained as earlier drafts and must not be mixed into the final voice pass. Character lines must never be replaced with silence when strict TTS is requested. Keep music absent.

**Authoritative screenplay:** `SCREENPLAY_30MIN_FINAL.md`. The old `script/scene_*.md` files are legacy drafts; do not feed them into the final audio build.\n\n## Production pipeline
1. Lock this story and character continuity.
2. Generate Russian dialogue as separate character stems, plus a timing manifest and subtitles.
3. Generate cinematic shots from the shot list using character reference images and matching 3D assets where accepted by the video model.
4. Review continuity, faces, costumes, geography and the Arkady/Homelander power hierarchy.
5. Assemble generated shots with dialogue and sound effects; leave music absent.
6. Validate duration, frame size, frame rate, audio sync and missing shots before delivery.

**Important:** a voice animatic or dialogue-card video is not the finished film. The final film must contain moving cinematic scenes.
