import { loadConfig } from "../config.js";
import { MetaAdsClient } from "../meta/index.js";
import type { AdDecision } from "../types.js";

/**
 * Evaluate running ads and produce kill/continue/scale decisions.
 * This is the feedback loop that makes the system learn.
 */
export async function evaluateCampaign(
  campaignId: string,
  targetAov: number,
  targetCpa?: number
): Promise<{
  decisions: AdDecision[];
  summary: { kill: number; continue_: number; scale: number };
}> {
  const config = loadConfig();

  if (!config.metaAccessToken || !config.metaAdAccountId) {
    throw new Error("META_ACCESS_TOKEN and META_AD_ACCOUNT_ID required for evaluation");
  }

  const meta = new MetaAdsClient(config.metaAccessToken, config.metaAdAccountId);
  const metrics = await meta.getAdMetrics(campaignId);
  const cpaTarget = targetCpa ?? targetAov * 0.3; // Default: CPA target = 30% of AOV

  const decisions = meta.evaluateAds(metrics, targetAov, cpaTarget);

  const summary = {
    kill: decisions.filter((d) => d.action === "kill").length,
    continue_: decisions.filter((d) => d.action === "continue").length,
    scale: decisions.filter((d) => d.action === "scale").length,
  };

  console.log(`\nCampaign ${campaignId} Evaluation:`);
  console.log(`  Kill: ${summary.kill} | Continue: ${summary.continue_} | Scale: ${summary.scale}`);

  for (const d of decisions) {
    const icon = d.action === "kill" ? "X" : d.action === "scale" ? "^" : "-";
    console.log(`  [${icon}] ${d.adId}: ${d.reason}`);
  }

  return { decisions, summary };
}
