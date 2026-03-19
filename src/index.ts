// AI-powered Meta Ads System for DAS
// Full pipeline: pain-point mining → ad creative generation → landing pages → scaled testing

export { loadConfig } from "./config.js";
export type { Config } from "./config.js";
export * from "./types.js";

// Research pipeline
export {
  searchPerplexity,
  buildResearchQueries,
  categorizePainPoints,
  generateAdAngles,
} from "./research/index.js";

// Creative generation
export {
  generateAdCopyBatch,
  generateAllAdCopy,
  generateAdHtml,
  renderCreativesToPng,
  renderCreativesToHtml,
} from "./creative/index.js";

// Landing pages
export {
  generateLandingPageContent,
  generateLandingPages,
  StrapiClient,
  LANDING_PAGE_SCHEMA,
} from "./landing-pages/index.js";

// Meta Ads
export {
  MetaAdsClient,
  createWaveTestPlan,
  ConversionsApiClient,
} from "./meta/index.js";

// Pipeline orchestration
export { runPipeline, type PipelineOptions } from "./pipeline/index.js";
export { evaluateCampaign } from "./pipeline/index.js";
