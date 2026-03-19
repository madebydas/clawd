import Anthropic from "@anthropic-ai/sdk";
import type { AdAngle, AdCopyVariation } from "../types.js";
import { randomUUID } from "crypto";

const SYSTEM_PROMPT = `You are an elite direct-response copywriter specializing in Meta (Facebook/Instagram) ads for CPG, wellness, and luxury brands.

Rules:
- Headlines: max 27 characters for Facebook, 40 for Instagram. Default to 27.
- Supporting copy: 50-150 characters. Punchy, benefit-driven.
- CTA text: 2-4 words. Action-oriented.
- Use the customer's own language whenever possible.
- Each variation should feel distinct — vary tone, angle, and structure.

Output valid JSON as an array of objects matching this schema:
{
  "headline": string,
  "supportingCopy": string,
  "ctaText": string,
  "painPointAddressed": string,
  "persuasionAngle": string,
  "framework": "PAS" | "BAB" | "AIDA",
  "format": "1080x1080"
}`;

/**
 * Generate a batch of ad copy variations from ad angles.
 * Produces ~10 variations per batch, designed to be called 4x for 40+ total.
 */
export async function generateAdCopyBatch(
  client: Anthropic,
  angles: AdAngle[],
  brand: string,
  batchIndex: number,
  format: "1080x1080" | "1080x1350" | "1080x1920" = "1080x1080"
): Promise<AdCopyVariation[]> {
  const emotionalFocus = (["fear", "aspiration", "social_proof", "urgency"] as const)[
    batchIndex % 4
  ];

  const anglesText = angles
    .map((a) => `- [${a.framework}] ${a.hook} (lever: ${a.emotionalLever})`)
    .join("\n");

  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 4096,
    system: SYSTEM_PROMPT,
    messages: [
      {
        role: "user",
        content: `Generate 10 ad copy variations for ${brand}.
Format: ${format}
Emotional focus for this batch: ${emotionalFocus}
Batch ${batchIndex + 1} of 4 — make these distinct from other batches.

Ad angles to draw from:
${anglesText}

Return a JSON array of 10 variations.`,
      },
    ],
  });

  const text = response.content[0].type === "text" ? response.content[0].text : "";
  const jsonMatch = text.match(/\[[\s\S]*\]/);
  if (!jsonMatch) throw new Error(`Failed to parse ad copy batch ${batchIndex}`);

  const variations = JSON.parse(jsonMatch[0]) as Omit<AdCopyVariation, "id">[];
  return variations.map((v) => ({
    ...v,
    id: randomUUID().slice(0, 8),
    format,
  }));
}

/**
 * Generate all 40+ ad copy variations across 4 batches.
 */
export async function generateAllAdCopy(
  client: Anthropic,
  angles: AdAngle[],
  brand: string,
  format: "1080x1080" | "1080x1350" | "1080x1920" = "1080x1080"
): Promise<AdCopyVariation[]> {
  const allVariations: AdCopyVariation[] = [];

  for (let i = 0; i < 4; i++) {
    const batch = await generateAdCopyBatch(client, angles, brand, i, format);
    allVariations.push(...batch);
  }

  return allVariations;
}
