# Making echoes

The ruins come from the `past-echos` command-line tool, which reads old worlds on your own machine. Making them takes three steps, and installing them a fourth.

**1. Find your worlds.**

```
past-echos inventory ~/old-saves backups.zip
```

Lists every world under the folders and archives you give it (zips, tars and tar.gz, archives inside archives too): what version made it, its seed, how many chunks it holds, and how its untouched terrain can be regenerated. It only reads.

**2. Diff a world against fresh terrain.**

```
past-echos diff ~/old-saves/MyWorld
```

Downloads Mojang's server for the version that made the world, runs it to regenerate the world's untouched terrain from its seed, and records every block where the saved world differs. Running Mojang's server this way accepts the [Minecraft EULA](https://aka.ms/MinecraftEULA). The result goes in `MyWorld-diff` beside the world.

- `--version 1.2.5`: worlds before 1.9 do not say which version made them, so give it.
- `--min-inhabited TICKS`: only chunks a player spent this long near, a minute by default, so land a player only passed through is skipped. Worlds before 1.6 do not record it and keep every chunk.
- `--reference OLDER`: diff against an untouched earlier copy of the same world instead of a regeneration. No regeneration noise, and it works for any version or mod, but chunks the copy lacks are skipped.
- `--saved-only`: no regeneration at all. Every visited block that is not natural counts, outside the structures the world records. Works for any version, seed or mod, but finds more that is not yours.
- `--heap 4G`: memory for the regenerating server, 3G by default.

**3. Cut out the builds.**

```
past-echos extract ~/old-saves/MyWorld
```

Sorts the diff into player work and the noise any regeneration has (trees, ore and lakes never grow back quite the same), and cuts each piece of work out of the saved world with the ground around it. It prints each echo's size and where it stood, and writes `echoes.gz` into the diff folder. Look over what `extract` prints before installing a world's echoes.

**4. Install them.** Copy the diff folder, or just its `echoes.gz`, into the `past-echos` folder beside the server's `mods` folder. The server makes that folder on its first start, and reads every `echoes.gz` under it, at any depth, each time it starts. Take a file away and ruins from it that have not been generated yet place nothing; ruins already standing stay.

### The tool

The `past-echos` tool is in this repository's `preprocessor` folder and needs Java 25. Build it with:

```
./gradlew :preprocessor:installDist
```

and run it as `preprocessor/build/install/past-echos/bin/past-echos`.
