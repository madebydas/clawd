/** A single customer pain point extracted from research */
export interface PainPoint {
  category: "functional" | "emotional" | "desired_outcome" | "language_pattern";
  description: string;
  verbatimPhrases: string[];
  source: string;
  intensity: "low" | "medium" | "high";
}

/** Structured research brief for a brand/product */
export interface ResearchBrief {
  brand: string;
  category: string;
  painPoints: PainPoint[];
  competitorMentions: string[];
  triggerEvents: string[];
  generatedAt: string;
}

/** A single ad angle derived from pain points */
export interface AdAngle {
  painPointRef: string;
  framework: "PAS" | "BAB" | "AIDA";
  hook: string;
  emotionalLever: "fear" | "aspiration" | "social_proof" | "urgency";
}

/** Ad copy variation ready for rendering */
export interface AdCopyVariation {
  id: string;
  headline: string;
  supportingCopy: string;
  ctaText: string;
  painPointAddressed: string;
  persuasionAngle: string;
  framework: "PAS" | "BAB" | "AIDA";
  format: "1080x1080" | "1080x1350" | "1080x1920";
}

/** Rendered ad creative file reference */
export interface RenderedCreative {
  variationId: string;
  filePath: string;
  width: number;
  height: number;
  fileSizeBytes: number;
}

/** Landing page content generated for a winning ad */
export interface LandingPageContent {
  adVariationId: string;
  slug: string;
  headline: string;
  subHeadline: string;
  heroImagePrompt: string;
  ctaText: string;
  ctaUrl: string;
  bodyContent: string;
  benefits: string[];
  socialProof: string[];
  metaTitle: string;
  metaDescription: string;
}

/** Meta campaign configuration */
export interface CampaignConfig {
  name: string;
  objective: "CONVERSIONS" | "TRAFFIC" | "REACH";
  dailyBudget: number;
  adSetCount: number;
  creativesPerAdSet: number;
  targetingType: "broad" | "interest" | "lookalike";
  placements: "automatic" | "manual";
}

/** Ad performance metrics for decision-making */
export interface AdMetrics {
  adId: string;
  impressions: number;
  clicks: number;
  spend: number;
  conversions: number;
  ctr: number;
  cpc: number;
  cpa: number;
  roas: number;
}

/** Kill/scale decision for an ad */
export interface AdDecision {
  adId: string;
  action: "kill" | "continue" | "scale";
  reason: string;
  metrics: AdMetrics;
}

/** Full pipeline run state */
export interface PipelineRun {
  id: string;
  brand: string;
  category: string;
  startedAt: string;
  status: "researching" | "generating_copy" | "rendering" | "creating_landing_pages" | "launching" | "testing" | "complete";
  researchBrief?: ResearchBrief;
  adAngles?: AdAngle[];
  adVariations?: AdCopyVariation[];
  renderedCreatives?: RenderedCreative[];
  landingPages?: LandingPageContent[];
  campaignConfig?: CampaignConfig;
  metrics?: AdMetrics[];
  decisions?: AdDecision[];
}
