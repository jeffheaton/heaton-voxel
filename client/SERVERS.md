# Disposable server handoff

Only the owner or a separately authorized operator runs this procedure. P0 used
synthetic inputs and a mocked process. It never started a real server. Each edition
gets a new private OS temporary directory, a fixed seed of 260401, normal survival,
loopback binding, an enforced allowlist, online mode, no command blocks, query or
RCON, and no plugins. Keep the console separate from gameplay. These servers may
make outbound requests for libraries and online authentication. Keep local logs,
worlds, user files, screenshots and credentials out of Git and agent inputs.

## Obtain a build outside the checkout

1. Read the [Minecraft server download terms](https://www.minecraft.net/en-us/download/server)
   and [EULA](https://aka.ms/MinecraftEULA) first. Mojang treats the download as
   agreement. Only the owner decides whether to proceed. No script downloads
   Vanilla or writes an acceptance. Paper can fetch Vanilla on first launch.
2. For Vanilla, after agreement, obtain the [26.4.1 server jar](https://piston-data.mojang.com/v1/objects/20079a472e74225dc17f924ae69eb7710b372f58/server.jar)
   from the official launcher manifest's `downloads.server`. Save as
   `vanilla-26.4.1.jar`. Its size is 64,187,408 bytes and its published SHA-1 is
   `20079a472e74225dc17f924ae69eb7710b372f58`. Use the trusted HTTPS source.
3. For Paper, [the official build list](https://fill.papermc.io/v3/projects/paper/versions/26.4.1/builds)
   had **no stable build** at P0. The test pin is **26.4.1 build 94, BETA**,
   55,765,464 bytes, SHA-256
   `63ed116cc87ad2741044ee235b12f1bbcceddbf5699dfbfda6b528e2acf64010`.
   For isolated testing only. Use the [PaperMC download service](https://docs.papermc.io/misc/downloads-service/)
   from a private directory outside Git. Never substitute a different release automatically.

```sh
curl -fS -A 'heaton-voxel-p0/0.1 (https://github.com/jeffheaton/heaton-voxel)' \
  'https://fill-data.papermc.io/v1/objects/63ed116cc87ad2741044ee235b12f1bbcceddbf5699dfbfda6b528e2acf64010/paper-26.4.1-94.jar' \
  -o paper-26.4.1-94.jar
```

## Prepare, start and stop

Use a local Java 25 runtime. Verify `"$JAVA" -version` first. Set `JAVA` to its absolute
executable path and `JARS` to the private directory above. From the checkout root
choose one edition. Use a private system temp location outside repositories and
saves. Never point these commands at a real server or an existing world.

```sh
edition=vanilla
jar="$JARS/vanilla-26.4.1.jar"
# For Paper instead set edition=paper and jar="$JARS/paper-26.4.1-94.jar"
run=$(python client/harness.py prepare "$edition")
printf '%s\n' "$run"
```

Review `server.properties`. Only if the owner agrees, the owner manually creates
`eula.txt` in that exact directory with the single line `eula=true`. The harness
checks all three input files and the jar against the pin. It refuses extra files,
changed settings and reused directories. Use the fresh directory immediately.

```sh
python client/harness.py start "$edition" "$run" "$jar" --java "$JAVA"
```

Wait for the console's ready message. If startup fails, leave the directory for
private diagnosis. Verify the actual listener is loopback only, port **25581** for
Vanilla or **25582** for Paper. If anything differs, stop immediately. Use
`whitelist add <dedicated-test-profile>` at the server console only. Do not grant
operator status. The owner supplies a legitimate, separate Minecraft profile via
a later approved sign-in flow in the authentication provider. Never put credentials
in chat, command arguments, environment dumps, Git, fixtures or the harness.
No P0 sign-in path exists. Missing profile or authorization blocks the live gate.

Type `stop` in the foreground console, wait for a clean process exit, verify the
listener closed and record build, seed, exit code and redacted test outcome.
Do not run two instances of the same edition at once. For reset, after shutdown
use `run=$(python client/harness.py reset "$edition")` and repeat manual review
and start. Reset returns a fresh path and leaves the old run untouched. Dispose of
only the owner-verified temporary directories when their logs are no longer needed.
No hosted server, real player world or privileged data is part of these tests.
