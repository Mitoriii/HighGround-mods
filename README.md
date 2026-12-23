# HighGround-mods

The mods approved for [HighGround](https://github.com/Mitoriii/HighGround), the PC port of *Star Wars:
Episode III - Revenge of the Sith*. HighGround's launcher reads the list in this repository
([`mods.json`](mods.json)) and shows it on its **Mods** page, where a mod is installed or removed in one click.

## Installing a mod

Start `swrots.exe`, open **Mods**, and press **Install** on the mod you want. The launcher downloads it,
checks that it is exactly the file that was approved here (its SHA-256), and installs it in the
`mods` folder next to the game, in a folder of its own. **Remove** deletes it again, and **Turn off** keeps
it without the game reading it. Mods take effect the next time the game starts.

A mod that is not listed here can be installed from its `.zip` with **Installed > Install a mod from a
file**. Nobody has checked such a mod: install only what you trust.

## Making a mod

A mod is a `.zip` (see [`template/`](template)) that holds:

| | |
|---|---|
| `mod.json` | The mod's description (below) |
| `preview.jpg` or `preview.png` | A 16:9 picture, at least 640 x 360, under 2 MB (optional but much nicer) |
| everything else | The mod's files, laid out as they go into the game's `mods` folder |

```json
{
  "id": "my-mod",
  "name": "My mod",
  "version": "1.0",
  "author": "Your name",
  "category": "Characters",
  "description": "What it changes, in a sentence or two."
}
```

- `id`: 2 to 48 lowercase letters, digits, `-` or `_`. It names the mod for good: a new version keeps it.
- `category`: `Gameplay`, `Characters`, `Maps`, `Skins`, `Weapons` (hilts, blasters), `Music`, `Audio` (voices
  and sounds), `Interface` (menus, HUD, fonts) or `Other`. HighGround 0.1.0 lists the three newer ones
  (`Weapons`, `Music`, `Interface`) under Other.
- `version`: raise it with every new `.zip`; the launcher then offers **Update**.

How the game reads the `mods` folder, and how to make characters, maps, textures and music, is in
HighGround's [modding guide](https://github.com/Mitoriii/HighGround/tree/main/docs/modding).

Try your `.zip` with **Install a mod from a file** before you send it.

## Proposing a mod

Open a [**Submit a mod**](../../issues/new?template=submit-a-mod.yml) issue with the `.zip` (up to 25 MB
attached to the issue; for a larger one, a link to a release of your own repository) and a picture. Once it
has been looked at and approved, it is added to this repository and appears in the launcher for everyone.

### Rules

- **Your own work only.** A mod must not contain the game's own files (models, textures, sounds, text taken
  from the disc), nor anyone else's work without their permission. A mod that changes one of the game's
  files is shared as a tool that makes the result from the player's own copy, not as the changed file.
- **Game data only.** No programs or scripts: the launcher refuses a `.zip` that contains `.exe`, `.dll`,
  `.bat`, `.cmd`, `.ps1`, `.vbs`, `.js`, `.msi`, `.lnk`, `.reg` and the like.
- **It works**, with the current release of HighGround, on both supported releases of the game unless its
  description says otherwise.
- **An honest description and picture**, in English, suitable for everyone.
- When two mods change the same file, the one higher in the launcher's **Installed** list wins (HighGround
  0.1.0 installs only one of the two). Say in the description which mods yours overlaps with.

## For the maintainer

Approving a mod, after trying it: put the **`approved`** label on its issue. The *Approve a mod* action then
downloads the `.zip` named under "The mod" (a file attached to the issue, or a release file on github.com),
checks it as the launcher does, adds it to `mods.json`, pushes, says so on the issue and closes it. If the
`.zip` is refused, the action says why on the issue and takes the label off. A `.zip` over 25 MB must be a
release file; it then stays where it is published and only its address and SHA-256 are recorded.

The same by hand, from a `.zip` on your computer:

```
python tools/catalogue.py add path/to/the-mod.zip            # or: --featured
python tools/catalogue.py check
```

`add` checks the `.zip` as the launcher does, copies it to `mods/<id>/<id>-<version>.zip` (the folder is made
when the first mod is added) with its picture as
`mods/<id>/preview.<ext>`, and writes its entry (size, SHA-256, today's date) into `mods.json`, replacing an
older version's. For a `.zip` too large for the repository (over 25 MB), attach it to a release here and
give its address: `add the-mod.zip --download https://github.com/Mitoriii/HighGround-mods/releases/download/<tag>/<file>`.
Commit and push: the launcher shows the mod at its next refresh. `check` (also run on every push) verifies
every entry, file and SHA-256. To withdraw a mod, `python tools/catalogue.py remove <id>`.

### The catalogue

`mods.json` is `{ "format": 1, "mods": [ ... ] }`, each mod being:

| Key | |
|---|---|
| `id`, `name`, `version`, `author`, `category`, `description` | As in the mod's `mod.json` |
| `download` | The `.zip`: a path in this repository, or an `https://github.com/...` address |
| `sha256`, `size` | Of the `.zip`; the launcher refuses a download that does not match |
| `image` | The picture: a path in this repository (`.jpg` or `.png`) |
| `added` | The date it was first published here, `YYYY-MM-DD` |
| `updated` | The date of its newest version, once it has had more than one |
| `featured` | `true` to list it first |

The launcher only downloads over HTTPS from GitHub (`github.com`, `raw.githubusercontent.com` and GitHub's
own storage).
