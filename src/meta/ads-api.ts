import axios, { type AxiosInstance } from "axios";
import type { AdCopyVariation, CampaignConfig, AdMetrics, AdDecision } from "../types.js";

/**
 * Meta Marketing API client for campaign creation and management.
 * Implements the wave testing methodology: ABO for testing, CBO/ASC for scaling.
 */
export class MetaAdsClient {
  private api: AxiosInstance;
  private adAccountId: string;

  constructor(accessToken: string, adAccountId: string) {
    this.adAccountId = adAccountId;
    this.api = axios.create({
      baseURL: "https://graph.facebook.com/v21.0",
      params: { access_token: accessToken },
    });
  }

  /**
   * Create a testing campaign with ABO structure.
   * Each ad set gets equal, guaranteed spend for clean comparison.
   */
  async createTestCampaign(config: CampaignConfig): Promise<string> {
    const response = await this.api.post(`/${this.adAccountId}/campaigns`, {
      name: `[TEST] ${config.name}`,
      objective: "OUTCOME_SALES",
      status: "PAUSED",
      special_ad_categories: [],
      // ABO: no campaign-level budget — budget set per ad set
    });

    return response.data.id;
  }

  /**
   * Create ad sets within a campaign, each with its own budget (ABO).
   * Keeps 3-6 creatives per ad set as recommended.
   */
  async createTestAdSets(
    campaignId: string,
    config: CampaignConfig,
    pixelId: string
  ): Promise<string[]> {
    const adSetIds: string[] = [];
    const budgetPerAdSet = Math.round(
      (config.dailyBudget / config.adSetCount) * 100
    ); // cents

    for (let i = 0; i < config.adSetCount; i++) {
      const response = await this.api.post(`/${this.adAccountId}/adsets`, {
        campaign_id: campaignId,
        name: `Ad Set ${i + 1}`,
        status: "PAUSED",
        daily_budget: budgetPerAdSet,
        billing_event: "IMPRESSIONS",
        optimization_goal: "OFFSITE_CONVERSIONS",
        bid_strategy: "LOWEST_COST_WITHOUT_CAP",
        targeting: this.buildTargeting(config),
        promoted_object: {
          pixel_id: pixelId,
          custom_event_type: "PURCHASE",
        },
      });

      adSetIds.push(response.data.id);
    }

    return adSetIds;
  }

  /**
   * Create ads from creative variations and assign to ad sets.
   * Distributes creatives evenly across ad sets (3-6 per ad set).
   */
  async createAds(
    adSetIds: string[],
    variations: AdCopyVariation[],
    pageId: string,
    landingPageUrls: Map<string, string>
  ): Promise<string[]> {
    const adIds: string[] = [];
    const creativesPerAdSet = Math.ceil(variations.length / adSetIds.length);

    for (let i = 0; i < adSetIds.length; i++) {
      const adSetVariations = variations.slice(
        i * creativesPerAdSet,
        (i + 1) * creativesPerAdSet
      );

      for (const variation of adSetVariations) {
        const landingUrl =
          landingPageUrls.get(variation.id) ?? landingPageUrls.values().next().value;

        // Create ad creative
        const creativeResponse = await this.api.post(
          `/${this.adAccountId}/adcreatives`,
          {
            name: `Creative ${variation.id}`,
            object_story_spec: {
              page_id: pageId,
              link_data: {
                message: variation.supportingCopy,
                link: landingUrl,
                name: variation.headline,
                call_to_action: {
                  type: "LEARN_MORE",
                  value: { link: landingUrl },
                },
              },
            },
          }
        );

        // Create ad
        const adResponse = await this.api.post(`/${this.adAccountId}/ads`, {
          adset_id: adSetIds[i],
          creative: { creative_id: creativeResponse.data.id },
          name: `Ad ${variation.id} - ${variation.framework}`,
          status: "PAUSED",
        });

        adIds.push(adResponse.data.id);
      }
    }

    return adIds;
  }

  /**
   * Fetch performance metrics for ads in a campaign.
   */
  async getAdMetrics(campaignId: string): Promise<AdMetrics[]> {
    const response = await this.api.get(`/${campaignId}/insights`, {
      params: {
        level: "ad",
        fields:
          "ad_id,impressions,clicks,spend,actions,ctr,cpc,cost_per_action_type",
        time_range: JSON.stringify({
          since: new Date(Date.now() - 7 * 86400000).toISOString().split("T")[0],
          until: new Date().toISOString().split("T")[0],
        }),
      },
    });

    return (response.data.data ?? []).map((row: any) => {
      const conversions =
        row.actions?.find((a: any) => a.action_type === "offsite_conversion.fb_pixel_purchase")
          ?.value ?? 0;
      const revenue =
        row.action_values?.find(
          (a: any) => a.action_type === "offsite_conversion.fb_pixel_purchase"
        )?.value ?? 0;

      return {
        adId: row.ad_id,
        impressions: parseInt(row.impressions ?? "0"),
        clicks: parseInt(row.clicks ?? "0"),
        spend: parseFloat(row.spend ?? "0"),
        conversions: parseInt(conversions),
        ctr: parseFloat(row.ctr ?? "0"),
        cpc: parseFloat(row.cpc ?? "0"),
        cpa: conversions > 0 ? parseFloat(row.spend) / conversions : Infinity,
        roas: parseFloat(row.spend) > 0 ? revenue / parseFloat(row.spend) : 0,
      };
    });
  }

  /**
   * Evaluate ads and produce kill/continue/scale decisions.
   * Rules:
   * - Spent 3x AOV with 0 conversions → kill
   * - 10K+ impressions with CTR < 0.5% → kill
   * - 4-5 days with CPA > 2x target → kill
   * - Strong metrics → scale
   */
  evaluateAds(metrics: AdMetrics[], targetAov: number, targetCpa: number): AdDecision[] {
    return metrics.map((m) => {
      // Kill: spent 3x AOV with zero conversions
      if (m.spend >= targetAov * 3 && m.conversions === 0) {
        return {
          adId: m.adId,
          action: "kill" as const,
          reason: `Spent $${m.spend.toFixed(2)} (3x AOV) with 0 conversions`,
          metrics: m,
        };
      }

      // Kill: 10K impressions with CTR below 0.5%
      if (m.impressions >= 10000 && m.ctr < 0.5) {
        return {
          adId: m.adId,
          action: "kill" as const,
          reason: `${m.impressions} impressions with ${m.ctr.toFixed(2)}% CTR (below 0.5% threshold)`,
          metrics: m,
        };
      }

      // Kill: CPA more than 2x target
      if (m.conversions > 0 && m.cpa > targetCpa * 2) {
        return {
          adId: m.adId,
          action: "kill" as const,
          reason: `CPA $${m.cpa.toFixed(2)} exceeds 2x target ($${targetCpa})`,
          metrics: m,
        };
      }

      // Scale: has conversions and CPA is at or below target
      if (m.conversions >= 3 && m.cpa <= targetCpa) {
        return {
          adId: m.adId,
          action: "scale" as const,
          reason: `CPA $${m.cpa.toFixed(2)} at/below target, ${m.conversions} conversions`,
          metrics: m,
        };
      }

      return {
        adId: m.adId,
        action: "continue" as const,
        reason: "Insufficient data for decision",
        metrics: m,
      };
    });
  }

  /**
   * Update ad status (ACTIVE, PAUSED, DELETED).
   */
  async updateAdStatus(adId: string, status: "ACTIVE" | "PAUSED" | "DELETED"): Promise<void> {
    await this.api.post(`/${adId}`, { status });
  }

  /**
   * Scale a winning ad: increase budget by 20-30%.
   */
  async scaleAdSet(adSetId: string, increasePercent: number = 20): Promise<void> {
    const current = await this.api.get(`/${adSetId}`, {
      params: { fields: "daily_budget" },
    });

    const currentBudget = parseInt(current.data.daily_budget);
    const newBudget = Math.round(currentBudget * (1 + increasePercent / 100));

    await this.api.post(`/${adSetId}`, { daily_budget: newBudget });
  }

  private buildTargeting(config: CampaignConfig): object {
    // Broad targeting as recommended — let Meta's algorithm find the audience
    const base = {
      geo_locations: { countries: ["US"] },
      age_min: 18,
      age_max: 65,
      publisher_platforms: ["facebook", "instagram"],
    };

    if (config.targetingType === "broad") {
      return base;
    }

    return base;
  }
}

/**
 * Create a wave testing plan for 40+ creatives.
 * Batches into waves of 5-8 ad sets, each running 3-5 days.
 */
export function createWaveTestPlan(
  variations: AdCopyVariation[],
  dailyBudget: number,
  creativesPerAdSet: number = 5
): CampaignConfig[] {
  const totalAdSets = Math.ceil(variations.length / creativesPerAdSet);
  const adSetsPerWave = Math.min(8, totalAdSets);
  const waveCount = Math.ceil(totalAdSets / adSetsPerWave);

  const waves: CampaignConfig[] = [];

  for (let w = 0; w < waveCount; w++) {
    waves.push({
      name: `Wave ${w + 1} Test`,
      objective: "CONVERSIONS",
      dailyBudget,
      adSetCount: Math.min(
        adSetsPerWave,
        totalAdSets - w * adSetsPerWave
      ),
      creativesPerAdSet,
      targetingType: "broad",
      placements: "automatic",
    });
  }

  return waves;
}
