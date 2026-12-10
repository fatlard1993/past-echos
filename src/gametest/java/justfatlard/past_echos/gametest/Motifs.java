package justfatlard.past_echos.gametest;

import com.google.gson.JsonElement;
import com.google.gson.JsonObject;
import com.google.gson.JsonParser;
import java.io.IOException;
import java.io.Reader;
import java.nio.file.Files;
import java.nio.file.Path;
import java.util.ArrayList;
import java.util.List;
import java.util.stream.Stream;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.loader.api.FabricLoader;
import net.minecraft.resources.Identifier;

/**
 * Each of this mod's structures has a few notes of its own for a Pandorical player's first visit:
 * {@code composed/motif/<path>.json}, or a family's with a trailing {@code _suffix} cut off, the way
 * Pandorical looks them up. Each has to be there, be a short phrase, and name only sounds the game
 * has. Read straight from the client's resources, so it holds with or without Pandorical installed;
 * where Pandorical is, it also has to have parsed each one. No world needed, so it runs at every level.
 */
public final class Motifs implements FabricClientGameTest {
	private static final String MOD = "past-echos-justfatlard";
	private static final String NAMESPACE = "past-echos-justfatlard";
	/** Two seconds: a first-visit motif is a phrase, not a tune. */
	private static final int LAST_NOTE = 40;

	@Override
	public void runTest(ClientGameTestContext context) {
		List<String> structures = structures();
		if (structures.isEmpty()) throw new AssertionError(MOD + " has no structures to give motifs: the test is testing nothing");
		for (String structure : structures) {
			Identifier motif = context.computeOnClient(client -> {
				for (String path = structure; !path.isEmpty(); path = path.contains("_") ? path.substring(0, path.lastIndexOf('_')) : "") {
					Identifier id = Identifier.fromNamespaceAndPath(NAMESPACE, "composed/motif/" + path + ".json");
					if (client.getResourceManager().getResource(id).isPresent()) return id;
				}
				return null;
			});
			if (motif == null) throw new AssertionError(NAMESPACE + ":" + structure + " has no motif, so a first visit plays only the plain chime");
			JsonObject json = context.computeOnClient(client -> {
				try (Reader reader = client.getResourceManager().getResourceOrThrow(motif).openAsReader()) {
					return JsonParser.parseReader(reader).getAsJsonObject();
				} catch (IOException | RuntimeException e) {
					throw new AssertionError(motif + " does not read as JSON", e);
				}
			});
			List<String> sounds = new ArrayList<>();
			if (json.has("sound")) sounds.add(json.get("sound").getAsString());
			if (json.has("layers")) for (JsonElement layer : json.getAsJsonArray("layers")) {
				if (layer.getAsJsonObject().has("sound")) sounds.add(layer.getAsJsonObject().get("sound").getAsString());
			}
			if (sounds.isEmpty()) throw new AssertionError(motif + " names no sound, so it plays nothing");
			for (String sound : sounds) {
				Identifier id = Identifier.tryParse(sound);
				if (id == null || context.computeOnClient(client -> client.getSoundManager().getSoundEvent(id)) == null) {
					throw new AssertionError(motif + " names " + sound + ", which the game has no sound for");
				}
			}
			if (!json.has("pattern") || json.getAsJsonArray("pattern").isEmpty()) throw new AssertionError(motif + " has no notes in its pattern");
			int last = 0;
			for (JsonElement step : json.getAsJsonArray("pattern")) last = Math.max(last, step.getAsJsonObject().get("delay").getAsInt());
			if (last > LAST_NOTE) throw new AssertionError(motif + " runs " + last + " ticks, past a short phrase");
			if (FabricLoader.getInstance().isModLoaded("pandorical")) {
				String path = motif.getPath().substring("composed/".length(), motif.getPath().length() - ".json".length());
				Object parsed = context.computeOnClient(client -> composed(Identifier.fromNamespaceAndPath(NAMESPACE, path)));
				if (parsed == null) throw new AssertionError("Pandorical did not load " + motif + " as a composed sound");
			}
		}
	}

	/** The structure ids this mod's own data declares, read from its jar. */
	private static List<String> structures() {
		var mod = FabricLoader.getInstance().getModContainer(MOD).orElseThrow(() -> new AssertionError(MOD + " is not loaded"));
		var folder = mod.findPath("data/" + NAMESPACE + "/worldgen/structure");
		if (folder.isEmpty()) return List.of();
		try (Stream<Path> files = Files.list(folder.get())) {
			return files.map(file -> file.getFileName().toString()).filter(name -> name.endsWith(".json"))
				.map(name -> name.substring(0, name.length() - ".json".length())).sorted().toList();
		} catch (IOException e) {
			throw new AssertionError("could not list " + MOD + "'s structures", e);
		}
	}

	/** Pandorical's client classes are not on this test's compile path, so it is asked by name. */
	private static Object composed(Identifier id) {
		try {
			return Class.forName("justfatlard.pandorical.client.ambience.Strands").getMethod("composed", Identifier.class).invoke(null, id);
		} catch (ReflectiveOperationException e) {
			throw new AssertionError("could not ask Pandorical for its composed sounds", e);
		}
	}
}
