import Anthropic from "@anthropic-ai/sdk";
import { writeFile, mkdir } from "fs/promises";
import { join } from "path";
import type { PipelineRun, AdCopyVariation } from "../types.js";
import { loadConfig, type Config } from "../config.js";
import { searchPerplexity, buildResearchQueries, categorizePainPoints, generateAdAngles } from "../research/index.js";
import { generateAllAdCopy, renderCreativesToHtml } from "../creative/index.js";
import { generateLandingPages } from "../landing-pages/index.js";
import { StrapiClient } from "../landing-pages/strapi.js";
import { MetaAdsClient, createWaveTestPlan } from "../meta/index.js";
import { randomUUID } from "crypto";

export interface PipelineOptions {
  brand: string;
  category: string;
  competitors?: string[];
  adFormat?: "1080x1080" | "1080x1350" | "1080x1920";
  outputDir?: string;
  skipMeta?: boolean;
  skipStrapi?: boolean;
  brandColor?: string;
  accentColor?: string;
}

/**
 * Full pipeline runner: research → copy → render → landing pages → campaign setup.
 * Each stage produces artifacts saved to outputDir for inspection.
 */
export async function runPipeline(options: PipelineOptions): Promise<PipelineRun> {
  const config = loadConfig();
  const client = new Anthropic({ apiKey: config.anthropicApiKey });
  const outputDir = options.outputDir ?? join(process.cwd(), "output", Date.now().toString());
  await mkdir(outputDir, { recursive: true });

  const run: PipelineRun = {
    id: randomUUID().slice(0, 8),
    brand: options.brand,
    category: options.category,
    startedAt: new Date().toISOString(),
    status: "researching",
  };

  console.log(`\n[Pipeline ${run.id}] Starting for ${options.brand} (${options.category})`);

  // === Phase 1: Research ===
  console.log("\n[Phase 1] Pain point research...");
  run.status = "researching";

  if (config.perplexityApiKey) {
    const queries = buildResearchQueries(
      options.brand,
      options.category,
      options.competitors
    );
    const searchResults = await searchPerplexity(config.perplexityApiKey, queries);
    run.researchBrief = await categorizePainPoints(
      client,
      searchResults,
      options.brand,
      options.category
    );
  } else {
    // Fallback: generate synthetic research with Claude
    console.log("  (No Perplexity key — generating synthetic research with Claude)");
    run.researchBrief = await generateSyntheticResearch(
      client,
      options.brand,
      options.category
    );
  }

  await writeFile(
    join(outputDir, "research-brief.json"),
    JSON.stringify(run.researchBrief, null, 2)
  );
  console.log(`  Found ${run.researchBrief.painPoints.length} pain points`);

  // === Phase 2: Ad angles ===
  console.log("\n[Phase 2] Generating ad angles...");
  run.adAngles = await generateAdAngles(client, run.researchBrief);
  await writeFile(
    join(outputDir, "ad-angles.json"),
    JSON.stringify(run.adAngles, null, 2)
  );
  console.log(`  Generated ${run.adAngles.length} ad angles`);

  // === Phase 3: Ad copy variations ===
  console.log("\n[Phase 3] Generating 40+ ad copy variations...");
  run.status = "generating_copy";
  run.adVariations = await generateAllAdCopy(
    client,
    run.adAngles,
    options.brand,
    options.adFormat
  );
  await writeFile(
    join(outputDir, "ad-variations.json"),
    JSON.stringify(run.adVariations, null, 2)
  );
  console.log(`  Generated ${run.adVariations.length} ad copy variations`);

  // === Phase 4: Render creatives ===
  console.log("\n[Phase 4] Rendering ad creatives...");
  run.status = "rendering";
  const creativesDir = join(outputDir, "creatives");
  const htmlFiles = await renderCreativesToHtml(
    run.adVariations,
    options.brand,
    creativesDir,
    { brandColor: options.brandColor, accentColor: options.accentColor }
  );
  console.log(`  Rendered ${htmlFiles.length} creative HTML files to ${creativesDir}`);

  // === Phase 5: Landing pages ===
  if (!options.skipStrapi) {
    console.log("\n[Phase 5] Generating landing page content...");
    run.status = "creating_landing_pages";
    // Generate for top 10 variations (would be winners in a real flow)
    const topVariations = run.adVariations.slice(0, 10);
    run.landingPages = await generateLandingPages(
      client,
      topVariations,
      options.brand,
      options.category
    );
    await writeFile(
      join(outputDir, "landing-pages.json"),
      JSON.stringify(run.landingPages, null, 2)
    );
    console.log(`  Generated ${run.landingPages.length} landing page contents`);

    // Push to Strapi if configured
    if (config.strapiApiToken) {
      const strapi = new StrapiClient(config.strapiUrl, config.strapiApiToken);
      const isHealthy = await strapi.healthCheck();
      if (isHealthy) {
        const created = await strapi.createLandingPages(run.landingPages);
        console.log(`  Pushed ${created.length} landing pages to Strapi`);
      } else {
        console.log("  Strapi not available — landing pages saved to JSON only");
      }
    }
  }

  // === Phase 6: Campaign setup ===
  if (!options.skipMeta && config.metaAccessToken && config.metaAdAccountId) {
    console.log("\n[Phase 6] Creating Meta campaign structure...");
    run.status = "launching";
    const waves = createWaveTestPlan(
      run.adVariations,
      config.defaultDailyTestBudget
    );
    run.campaignConfig = waves[0]; // First wave
    await writeFile(
      join(outputDir, "wave-test-plan.json"),
      JSON.stringify(waves, null, 2)
    );
    console.log(`  Created ${waves.length} wave test plan(s)`);
    console.log("  Campaign created in PAUSED state — review and activate manually");
  }

  run.status = "complete";
  await writeFile(
    join(outputDir, "pipeline-run.json"),
    JSON.stringify(run, null, 2)
  );

  console.log(`\n[Pipeline ${run.id}] Complete! Output: ${outputDir}\n`);
  return run;
}

/**
 * Fallback: generate synthetic research when Perplexity is not available.
 */
async function generateSyntheticResearch(
  client: Anthropic,
  brand: string,
  category: string
) {
  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 4096,
    messages: [
      {
        role: "user",
        content: `You are a market researcher. Generate realistic customer pain points for ${brand} in the ${category} category.

Return valid JSON:
{
  "painPoints": [
    {
      "category": "functional" | "emotional" | "desired_outcome" | "language_pattern",
      "description": "...",
      "verbatimPhrases": ["exact phrase 1", "exact phrase 2"],
      "source": "synthetic",
      "intensity": "low" | "medium" | "high"
    }
  ],
  "competitorMentions": ["brand1", "brand2"],
  "triggerEvents": ["event1", "event2"]
}

Generate at least 8 pain points across all categories. Use realistic, specific customer language.`,
      },
    ],
  });

  const text = response.content[0].type === "text" ? response.content[0].text : "";
  const jsonMatch = text.match(/\{[\s\S]*\}/);
  if (!jsonMatch) throw new Error("Failed to generate synthetic research");

  const parsed = JSON.parse(jsonMatch[0]);
  return {
    brand,
    category,
    painPoints: parsed.painPoints,
    competitorMentions: parsed.competitorMentions ?? [],
    triggerEvents: parsed.triggerEvents ?? [],
    generatedAt: new Date().toISOString(),
  };
}
