import { Command } from "commander";
import { runPipeline } from "./pipeline/index.js";
import { evaluateCampaign } from "./pipeline/evaluate.js";

const program = new Command();

program
  .name("das-ads")
  .description("AI-powered Meta ads system: research → creative → landing pages → testing")
  .version("0.1.0");

program
  .command("pipeline")
  .description("Run the full pipeline: research → ad copy → render → landing pages → campaign")
  .requiredOption("-b, --brand <name>", "Brand name")
  .requiredOption("-c, --category <category>", "Product category")
  .option("--competitors <names...>", "Competitor brand names")
  .option("--format <format>", "Ad format: 1080x1080, 1080x1350, 1080x1920", "1080x1080")
  .option("-o, --output <dir>", "Output directory")
  .option("--skip-meta", "Skip Meta campaign creation")
  .option("--skip-strapi", "Skip Strapi landing page creation")
  .option("--brand-color <hex>", "Brand primary color", "#1a1a2e")
  .option("--accent-color <hex>", "Accent/CTA color", "#e94560")
  .action(async (opts) => {
    await runPipeline({
      brand: opts.brand,
      category: opts.category,
      competitors: opts.competitors,
      adFormat: opts.format as "1080x1080" | "1080x1350" | "1080x1920",
      outputDir: opts.output,
      skipMeta: opts.skipMeta,
      skipStrapi: opts.skipStrapi,
      brandColor: opts.brandColor,
      accentColor: opts.accentColor,
    });
  });

program
  .command("research")
  .description("Run pain point research only")
  .requiredOption("-b, --brand <name>", "Brand name")
  .requiredOption("-c, --category <category>", "Product category")
  .option("--competitors <names...>", "Competitor brand names")
  .option("-o, --output <dir>", "Output directory")
  .action(async (opts) => {
    await runPipeline({
      brand: opts.brand,
      category: opts.category,
      competitors: opts.competitors,
      outputDir: opts.output,
      skipMeta: true,
      skipStrapi: true,
    });
  });

program
  .command("generate-ads")
  .description("Generate ad copy variations (requires existing research brief)")
  .requiredOption("-b, --brand <name>", "Brand name")
  .requiredOption("-c, --category <category>", "Product category")
  .option("--format <format>", "Ad format", "1080x1080")
  .option("-o, --output <dir>", "Output directory")
  .action(async (opts) => {
    await runPipeline({
      brand: opts.brand,
      category: opts.category,
      adFormat: opts.format as "1080x1080" | "1080x1350" | "1080x1920",
      outputDir: opts.output,
      skipMeta: true,
      skipStrapi: true,
    });
  });

program
  .command("evaluate")
  .description("Evaluate running campaign and produce kill/continue/scale decisions")
  .requiredOption("--campaign-id <id>", "Meta campaign ID")
  .option("--aov <amount>", "Average order value", "50")
  .option("--target-cpa <amount>", "Target CPA (default: 30% of AOV)")
  .action(async (opts) => {
    await evaluateCampaign(
      opts.campaignId,
      parseFloat(opts.aov),
      opts.targetCpa ? parseFloat(opts.targetCpa) : undefined
    );
  });

program.parse();
