# FUSE 2048

FUSE is a playable PyPrompt demo of how to turn a small Python game model into an animated app. Swipe to combine equal tiles and reach **2048**. Merge on three consecutive moves to earn a bonus **8** instead of the usual new tile.

**Try it first:** Open the cloned project in PyPrompt 2.6.0 or newer and press **Run**. Swipe **up**, then tap **Undo**. Those two actions demonstrate the central design: the game keeps immutable snapshots, while the screen reuses tile views to animate changes.

**On the Mac:** Move with the arrow keys or **W A S D**. In a dialog, **Return** or **Space** presses its first button, such as *Play again*.

**On Apple Watch:** The board fills the screen. The score is the window's title, and *New game* is the button in its toolbar, which asks first and offers *Undo* too. Swipe on the board. The Metal effects stay on the bigger screens.

## 1. How the app fits together

```mermaid
flowchart TD
    Main["__main__.py · Window"] -->|presents| UI["content_view.py · Console"]
    UI -->|apply a swipe or key| Rules["game.py · Game"]
    Rules -->|new snapshot and tile paths| UI
    UI -->|draw board, tiles and logo| Art["metal.py · images"]
    UI -->|apply visual effects| FX["lighting.py · ShaderLibrary"]
    FX -->|load shader functions| GPU["effects.metal · Metal"]
    UI -->|play a cue| Sound["sound.py · SoundBank"]
    Sound --> Player["audio.AudioPlayer"]
```

The arrows show **who calls whom and what comes back**, not just imports. [The entry point](src/_2048/__main__.py) opens a window. [Console](src/_2048/content_view.py) owns the current game, undo history and view tree. [Record](src/_2048/record.py) keeps the best score in a `Store`, which syncs with iCloud. [Game](src/_2048/game.py) knows nothing about windows, gestures, shaders or sound, so you can test the rules without launching the app.

## 2. Follow one swipe

```mermaid
sequenceDiagram
    actor User
    participant Pan as Pan gesture
    participant UI as Console
    participant Game as Game.slide
    participant Audio as SoundBank
    participant Board as Board views
    User->>Pan: Drag a finger and lift it
    Pan->>UI: on_end(translation)
    UI->>UI: From 18 points, choose the dominant axis
    UI->>Game: slide(vertical, reverse)
    alt Nothing moved
        Game-->>UI: Same snapshot and empty paths
        Note over UI: No spawn, history entry or streak change
    else Board changed
        Game-->>UI: New snapshot and source-to-destination paths
        UI->>UI: Save previous snapshot for Undo
        UI->>Audio: Play the move cue
        UI->>Board: Animate changes over 0.17 seconds
        Board->>Board: Move existing tiles, merge pairs, add spawn
        opt Win or no moves left
            UI->>Board: Show dialog and pause swipe handling
        end
    end
```

Start with `Console.swipe()`. `Pan` calls it once for each drag, with how far the finger moved, when it lifts. `Console.move()` chooses the direction. On the Mac, or with a keyboard, `inputs.on_key_down()` calls `Console.step()`, which makes the same move. In `Game.slide()`, `line_indices()` visits each row or column from the destination edge, so **one merge algorithm handles all four directions**.

### Try the rules without the UI

Run this snippet in the project's Python environment. Cells are numbered left to right, starting at zero in the upper-left corner.

```python
from _2048.game import Game

start = Game()
up, paths = start.slide(vertical=True, reverse=False)

# Both starting 2s move to the same destination: a merge.
assert paths[5] == paths[9] == 1
assert up.cells[1] == 4 and up.score == 4
print(paths)  # {5: 1, 9: 1, 6: 2, 10: 6}
```

The new tile spawns randomly, but it has no source and therefore never appears in `paths`. This makes the example repeatable. `Console.slide_tiles()` uses the same map to move existing views; `merge_tile()` replaces the surviving face, and `refresh()` adds the missing tile. Undo restores the previous `Game` rather than trying to reverse a merge or guess where the random tile appeared.

## 3. How the screen is drawn

```mermaid
flowchart TD
    Screen["Window"] --> Sky["Background · fills the window"]
    Screen --> Layout["VStack · game controls and board"]
    Sky --> Base["Night sky · bonus and win pulses"]
    Sky --> Edges["Top and bottom ribbons · continuous motion"]
    Layout --> Header["Logo, sound, help and score gauges"]
    Layout --> Board["Pan · swipe area"]
    Layout --> Footer["Streak meter, Undo and New game"]
    Board --> Frame["Board image with empty slots"]
    Frame --> Overlay["SizeContainer · board-relative coordinates"]
    Overlay --> Tiles["Tile transforms"]
    Overlay --> Sparks["Temporary merge bursts"]
    Board --> Dialog["Dialog overlay"]
```

| Feature to explore | Where to look | What to notice |
| --- | --- | --- |
| Responsive layout | [`build_layout()` and `offset()`](src/_2048/content_view.py) | `Percent` turns artwork dimensions into offsets relative to the board, not the phone screen. |
| Artwork | [`tile()` and `chassis()`](art/draw.py) | Pillow draws gradients, masks and numbers ahead of time into [`src/_2048/images`](src/_2048/images); the game only [loads the files](src/_2048/metal.py), so it starts faster and doesn't need Pillow. After a change, run `art/draw.py` in PyPrompt to write them again. |
| Animation and performance | [`animated_edges()`, `burst()` and `flash()`](src/_2048/lighting.py) | Only the two sky bands animate continuously. Bursts are short-lived and capped at three. The game still displays its artwork without Metal. |
| GPU effects | [`ribbon`, `aurora`, `forgeLight` and `impact`](src/_2048/effects.metal) | Compare `time` for continuous movement with `progress` for a pulse triggered by gameplay. |
| Best score | [`Record`](src/_2048/record.py) | A model in a `Store` is saved between launches and shared by your devices; assigning `best.score` stores it. |
| Synthesized sound | [`render()` and `SoundBank`](src/_2048/sound.py) | Python mixes sine waves into WAV data. Players are prepared at startup and reused for moves, merges and wins. |

## 4. Small experiments

- **Game rules:** Change `BONUS_STREAK` in `game.py` to `2`. Watch the meter adapt, then update the help text to match the new rule.
- **Animation:** Change the `animate(commit, duration=0.17)` duration in `Console.move()` to `0.5`. Follow a pair of tiles through a merge and compare it with Undo.
- **Artwork:** Change the first gradient in `palette` in `art/draw.py`, run that file, then the app. Both starting **2** tiles share the same image.
- **Audio:** Change the `bonus` pitches in `SoundBank` and earn a streak. Listen for how the note order changes the cue.
