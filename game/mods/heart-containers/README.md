# Heart containers (`system/heart-containers`)

A system mod.

Counts how many of the eight boss heart containers Link has taken. The game keeps only the pieces of heart Link holds
now (0 to 3), so Inhale makes the total he found from his hearts, those pieces and this count: it is what
`player.state()`'s `heartPieces` and the Discord status's `{heart_pieces}` show. The containers' ids are read once, the
first time Link is in play, from the player's own map files (on Inhale's reader thread, 512 actors a frame); their
flags are read every 2 s after. While it is off, or before the ids are read, the pieces of heart are not known.

## Settings and keys

None. No keys.

## API and permissions

- `inhale/romfs`'s `load`, under **`romfs.read`**: the player's own map files, to find the containers' ids. The BYML
  reader is `src/byml.ts`, the count `src/containers.ts`.
- `inhale/game`'s flags, under **`state.read`**: which containers are taken.
- `inhale/player`'s `provideStat("heartContainers")`, under **`state.write`**: gives Inhale the count.
- `inhale/time`, `inhale/log`.

## Sites and hooks

None.

## Testing

```sh
Inhale.exe mod test game/mods/heart-containers
Inhale.exe mod check game/mods/heart-containers
```

## Why it is built in

Inhale's own heart pieces count needs it, in every profile. It was a native mod; `test/parity.test.ts` holds it to the old count.
