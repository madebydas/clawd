import axios, { type AxiosInstance } from "axios";
import type { LandingPageContent } from "../types.js";

/**
 * Strapi CMS client for creating and managing landing pages.
 */
export class StrapiClient {
  private api: AxiosInstance;

  constructor(baseUrl: string, apiToken: string) {
    this.api = axios.create({
      baseURL: baseUrl,
      headers: {
        Authorization: `Bearer ${apiToken}`,
        "Content-Type": "application/json",
      },
    });
  }

  /**
   * Create a landing page entry in Strapi.
   */
  async createLandingPage(page: LandingPageContent): Promise<{ id: number; documentId: string }> {
    const response = await this.api.post("/api/landing-pages", {
      data: {
        title: page.headline,
        slug: page.slug,
        headline: page.headline,
        subHeadline: page.subHeadline,
        ctaText: page.ctaText,
        ctaUrl: page.ctaUrl,
        bodyContent: page.bodyContent,
        benefits: page.benefits,
        socialProof: page.socialProof,
        metaTitle: page.metaTitle,
        metaDescription: page.metaDescription,
        adVariationId: page.adVariationId,
        heroImagePrompt: page.heroImagePrompt,
      },
    });

    return {
      id: response.data.data.id,
      documentId: response.data.data.documentId,
    };
  }

  /**
   * Bulk create landing pages.
   */
  async createLandingPages(
    pages: LandingPageContent[]
  ): Promise<Array<{ id: number; documentId: string; slug: string }>> {
    const results = [];
    for (const page of pages) {
      const result = await this.createLandingPage(page);
      results.push({ ...result, slug: page.slug });
    }
    return results;
  }

  /**
   * Get all landing pages.
   */
  async getLandingPages(): Promise<LandingPageContent[]> {
    const response = await this.api.get("/api/landing-pages", {
      params: { "pagination[pageSize]": 100 },
    });
    return response.data.data.map((entry: any) => ({
      adVariationId: entry.adVariationId,
      slug: entry.slug,
      headline: entry.headline,
      subHeadline: entry.subHeadline,
      heroImagePrompt: entry.heroImagePrompt,
      ctaText: entry.ctaText,
      ctaUrl: entry.ctaUrl,
      bodyContent: entry.bodyContent,
      benefits: entry.benefits ?? [],
      socialProof: entry.socialProof ?? [],
      metaTitle: entry.metaTitle,
      metaDescription: entry.metaDescription,
    }));
  }

  /**
   * Check Strapi connectivity.
   */
  async healthCheck(): Promise<boolean> {
    try {
      await this.api.get("/api");
      return true;
    } catch {
      return false;
    }
  }
}

/**
 * Strapi content type schema for the LandingPage collection.
 * Use this to set up the collection type in Strapi admin.
 */
export const LANDING_PAGE_SCHEMA = {
  kind: "collectionType",
  collectionName: "landing_pages",
  info: {
    singularName: "landing-page",
    pluralName: "landing-pages",
    displayName: "Landing Page",
  },
  attributes: {
    title: { type: "string", required: true },
    slug: { type: "uid", targetField: "title", required: true },
    headline: { type: "string", required: true },
    subHeadline: { type: "string" },
    heroImagePrompt: { type: "text" },
    ctaText: { type: "string", required: true },
    ctaUrl: { type: "string", required: true },
    bodyContent: { type: "richtext" },
    benefits: { type: "json" },
    socialProof: { type: "json" },
    metaTitle: { type: "string" },
    metaDescription: { type: "text" },
    adVariationId: { type: "string" },
    campaignName: { type: "string" },
  },
};
