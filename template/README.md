# Mod template

1. Copy `mod.json` and fill it in (`id`: lowercase letters, digits, `-` or `_`; `category`: `Gameplay`,
   `Characters`, `Maps`, `Skins`, `Weapons`, `Music`, `Audio`, `Interface` or `Other`).
2. Add `preview.jpg` (or `preview.png`): a 16:9 picture of the mod, at least 640 x 360, under 2 MB.
3. Add your files, in the folders they have in the game's `mods` folder, for example
   `characters\my-fighter.ini` or `maps\my-arena\map.ini`.
4. Zip the three together, so that `mod.json` is at the top of the `.zip`:

   ```
   my-mod.zip
   ├── mod.json
   ├── preview.jpg
   └── characters\my-fighter.ini
   ```

5. Try it in HighGround's launcher: **Mods > Installed > Install a mod from a file**.
6. [Submit it](../../../issues/new?template=submit-a-mod.yml).

Only `mod.json`, the picture and your files belong in the `.zip`: leave this `README.md` out.
