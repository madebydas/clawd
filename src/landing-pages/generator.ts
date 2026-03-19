import Anthropic from "@anthropic-ai/sdk";
import type { AdCopyVariation, LandingPageContent } from "../types.js";

const LANDING_PAGE_PROMPT = `You are a conversion-focused landing page copywriter. Generate landing page content that MESSAGE-MATCHES the ad creative provided. The headline MUST closely mirror the ad headline for consistency — this is the #1 conversion lever.

Output valid JSON matching this schema:
{
  "slug": "url-friendly-slug",
  "headline": "matches the ad headline closely",
  "subHeadline": "expands on the promise",
  "heroImagePrompt": "description for AI image generation",
  "ctaText": "action button text",
  "ctaUrl": "#",
  "bodyContent": "2-3 paragraphs of persuasive copy in markdown",
  "benefits": ["benefit 1", "benefit 2", "benefit 3", "benefit 4"],
  "socialProof": ["testimonial or stat 1", "testimonial or stat 2"],
  "metaTitle": "SEO title under 60 chars",
  "metaDescription": "SEO description under 155 chars"
}`;

/**
 * Generate message-matched landing page content for ad variations.
 */
export async function generateLandingPageContent(
  client: Anthropic,
  variation: AdCopyVariation,
  brand: string,
  category: string
): Promise<LandingPageContent> {
  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 2048,
    messages: [
      {
        role: "user",
        content: `${LANDING_PAGE_PROMPT}

Brand: ${brand}
Category: ${category}

Ad creative to match:
- Headline: ${variation.headline}
- Supporting copy: ${variation.supportingCopy}
- CTA: ${variation.ctaText}
- Pain point: ${variation.painPointAddressed}
- Angle: ${variation.persuasionAngle}
- Framework: ${variation.framework}`,
      },
    ],
  });

  const text = response.content[0].type === "text" ? response.content[0].text : "";
  const jsonMatch = text.match(/\{[\s\S]*\}/);
  if (!jsonMatch) throw new Error("Failed to parse landing page content");

  const parsed = JSON.parse(jsonMatch[0]);
  return {
    ...parsed,
    adVariationId: variation.id,
  } as LandingPageContent;
}

/**
 * Generate landing pages for multiple ad variations (typically winners).
 */
export async function generateLandingPages(
  client: Anthropic,
  variations: AdCopyVariation[],
  brand: string,
  category: string
): Promise<LandingPageContent[]> {
  const pages: LandingPageContent[] = [];

  for (const variation of variations) {
    const page = await generateLandingPageContent(client, variation, brand, category);
    pages.push(page);
  }

  return pages;
}
