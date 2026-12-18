package justfatlard.past_echos.gametest;

import justfatlard.pandorical.gametest.Pictures;
import net.fabricmc.fabric.api.client.gametest.v1.FabricClientGameTest;
import net.fabricmc.fabric.api.client.gametest.v1.context.ClientGameTestContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerConnection;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestServerContext;
import net.fabricmc.fabric.api.client.gametest.v1.context.TestSingleplayerContext;
import net.minecraft.core.BlockPos;
import net.minecraft.core.Vec3i;
import net.minecraft.core.registries.Registries;
import net.minecraft.resources.Identifier;
import net.minecraft.resources.ResourceKey;
import net.minecraft.server.level.ServerLevel;
import net.minecraft.util.RandomSource;
import net.minecraft.world.level.block.Block;
import net.minecraft.world.level.block.Blocks;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructurePlaceSettings;
import net.minecraft.world.level.levelgen.structure.templatesystem.StructureTemplate;
import net.minecraft.world.phys.Vec3;

/**
 * The picture for the readme and the mod page: a stone cottage of the kind a player builds,
 * weathered as this mod weathers a ruin it places, standing half-fallen in a field.
 *
 * <p>A real echo comes out of somebody's old save, and a test has none. So the cottage is built
 * here, lifted into a template the way the preprocessor's cut is, and set back down through the
 * mod's own weathering, the processor list every echo is placed with.
 */
public final class Showcase implements FabricClientGameTest {
	private static final long SEED = 20261005L;
	private static final Identifier WEATHERED = Identifier.fromNamespaceAndPath("past-echos-justfatlard", "weathered");

	@Override
	public void runTest(ClientGameTestContext context) {
		// Only a picture comes of this, so without -Ppictures its world is not built at all.
		if (!Pictures.wanted()) return;
		try (TestSingleplayerContext world = Pictures.world(context, SEED)) {
			TestServerContext server = world.getServer();
			TestServerConnection connection = world.getConnection();
			Pictures.stage(context, server, Pictures.AFTERNOON);

			BlockPos spawn = server.computeOnServer(s -> connection.getServerPlayer().blockPosition());
			BlockPos plains = server.computeOnServer(s -> Pictures.flattest(s.overworld(), spawn, "minecraft:plains", 800, 48));
			check(plains != null, "no plains near spawn on seed " + SEED);
			server.runCommand("tp @a %d 200 %d".formatted(plains.getX(), plains.getZ()));
			Pictures.settle(context, connection);
			BlockPos at = server.computeOnServer(s -> Pictures.dryGround(s.overworld(), plains.getX(), plains.getZ(), 24));
			check(at != null, "no dry ground in the plains at " + plains);
			server.runOnServer(s -> Pictures.clearAround(s.overworld(), at, 20, 20));

			// A cottage: a cobblestone footing, stone brick walls with glass windows, a torch either
			// side of the door, a plank floor and a gabled roof of oak stairs.
			int x = at.getX(), y = at.getY(), z = at.getZ();
			int w = 9, d = 7;
			fill(server, x, y - 1, z, x + w - 1, y - 1, z + d - 1, "cobblestone");
			fill(server, x, y, z, x + w - 1, y + 3, z + d - 1, "stone_bricks");
			fill(server, x + 1, y, z + 1, x + w - 2, y + 3, z + d - 2, "air");
			fill(server, x + 1, y - 1, z + 1, x + w - 2, y - 1, z + d - 2, "spruce_planks");
			for (int corner : new int[] {x, x + w - 1}) {
				fill(server, corner, y, z, corner, y + 3, z, "cobblestone");
				fill(server, corner, y, z + d - 1, corner, y + 3, z + d - 1, "cobblestone");
			}
			for (int wx : new int[] {x + 2, x + 6}) {
				fill(server, wx, y + 1, z, wx, y + 2, z, "glass");
				fill(server, wx, y + 1, z + d - 1, wx, y + 2, z + d - 1, "glass");
			}
			fill(server, x, y + 1, z + 3, x, y + 2, z + 3, "glass");
			fill(server, x + w - 1, y + 1, z + 3, x + w - 1, y + 2, z + 3, "glass");
			server.runCommand("setblock %d %d %d minecraft:oak_door[facing=north,half=lower]".formatted(x + 4, y, z));
			server.runCommand("setblock %d %d %d minecraft:oak_door[facing=north,half=upper]".formatted(x + 4, y + 1, z));
			server.runCommand("setblock %d %d %d minecraft:wall_torch[facing=north]".formatted(x + 3, y + 2, z - 1));
			server.runCommand("setblock %d %d %d minecraft:wall_torch[facing=north]".formatted(x + 5, y + 2, z - 1));
			for (int step = 0; step < 4; step++) {
				int ry = y + 4 + step;
				fill(server, x - 1 + step, ry, z - 1, x - 1 + step, ry, z + d, "oak_stairs[facing=east]");
				fill(server, x + w - step, ry, z - 1, x + w - step, ry, z + d, "oak_stairs[facing=west]");
				if (step < 3) {
					fill(server, x + step, ry, z, x + step, ry, z, "stone_bricks");
					fill(server, x + w - 1 - step, ry, z, x + w - 1 - step, ry, z, "stone_bricks");
					fill(server, x + step, ry, z + d - 1, x + step, ry, z + d - 1, "stone_bricks");
					fill(server, x + w - 1 - step, ry, z + d - 1, x + w - 1 - step, ry, z + d - 1, "stone_bricks");
				}
			}
			fill(server, x + 3, y + 7, z, x + 5, y + 7, z + d - 1, "stone_bricks");
			fill(server, x + 3, y + 8, z - 1, x + 5, y + 8, z + d, "oak_slab");

			// Lifted out whole, the ground under it too, and set back down weathered.
			BlockPos from = new BlockPos(x - 1, y - 1, z - 1);
			Vec3i size = new Vec3i(w + 2, 10, d + 2);
			server.runOnServer(s -> {
				ServerLevel level = s.overworld();
				StructureTemplate cottage = StructureTemplate.createFromWorld(level, from, size, "", false, java.util.List.of());
				for (BlockPos pos : BlockPos.betweenClosed(from.above(), from.offset(size.getX() - 1, size.getY() - 1, size.getZ() - 1))) {
					level.setBlock(pos, Blocks.AIR.defaultBlockState(), Block.UPDATE_CLIENTS);
				}
				StructurePlaceSettings settings = new StructurePlaceSettings();
				level.registryAccess().lookupOrThrow(Registries.PROCESSOR_LIST)
					.get(ResourceKey.create(Registries.PROCESSOR_LIST, WEATHERED)).orElseThrow()
					.value().list().forEach(settings::addProcessor);
				cottage.placeInWorld(level, from, from, settings, RandomSource.create(SEED), Block.UPDATE_CLIENTS);
			});
			context.waitTicks(10);

			Vec3 middle = new Vec3(x + w / 2.0, y + 3, z + d / 2.0);
			Vec3 eye = server.computeOnServer(s -> Pictures.vantage(s.overworld(), middle, 17, 3, 200));
			check(eye != null, "nowhere in reach to see the cottage from");
			Pictures.look(server, eye, middle);
			Pictures.shoot(context, connection, "ruin");
		}
	}

	private static void fill(TestServerContext server, int x1, int y1, int z1, int x2, int y2, int z2, String block) {
		server.runCommand("fill %d %d %d %d %d %d minecraft:%s".formatted(x1, y1, z1, x2, y2, z2, block));
	}

	private static void check(boolean ok, String complaint) {
		if (!ok) throw new AssertionError(complaint);
	}
}
