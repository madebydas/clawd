import Anthropic from "@anthropic-ai/sdk";
import type { PainPoint, ResearchBrief, AdAngle } from "../types.js";
import type { PerplexitySearchResult } from "./perplexity.js";

const CATEGORIZE_PROMPT = `You are a direct-response advertising researcher. Analyze the following customer research data and extract structured pain points.

For each pain point, provide:
- category: one of "functional", "emotional", "desired_outcome", "language_pattern"
- description: what the pain point is
- verbatimPhrases: exact phrases customers use (minimum 2 per pain point)
- source: where this was found
- intensity: "low", "medium", or "high" based on frequency and emotional charge

Also extract:
- competitorMentions: brands/products mentioned as alternatives
- triggerEvents: life events or moments that trigger purchase consideration

Return valid JSON matching this schema:
{
  "painPoints": [PainPoint],
  "competitorMentions": [string],
  "triggerEvents": [string]
}`;

const ANGLE_GENERATION_PROMPT = `You are a direct-response copywriter. For each pain point below, write 3 ad hooks using these frameworks:
1. PAS (Problem-Agitate-Solution)
2. BAB (Before-After-Bridge)
3. AIDA (Attention-Interest-Desire-Action)

Use the customer's EXACT language from the verbatim phrases. Each hook should be 1-2 sentences max.

Return valid JSON as an array of objects:
{
  "painPointRef": "description of the pain point",
  "framework": "PAS" | "BAB" | "AIDA",
  "hook": "the ad hook text",
  "emotionalLever": "fear" | "aspiration" | "social_proof" | "urgency"
}`;

export async function categorizePainPoints(
  client: Anthropic,
  researchData: PerplexitySearchResult[],
  brand: string,
  category: string
): Promise<ResearchBrief> {
  const combinedResearch = researchData
    .map((r) => `Query: ${r.query}\nFindings: ${r.answer}\nSources: ${r.sources.join(", ")}`)
    .join("\n\n---\n\n");

  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 4096,
    messages: [
      {
        role: "user",
        content: `${CATEGORIZE_PROMPT}\n\nBrand: ${brand}\nCategory: ${category}\n\nResearch Data:\n${combinedResearch}`,
      },
    ],
  });

  const text = response.content[0].type === "text" ? response.content[0].text : "";
  const jsonMatch = text.match(/\{[\s\S]*\}/);
  if (!jsonMatch) throw new Error("Failed to parse pain point categorization response");

  const parsed = JSON.parse(jsonMatch[0]);

  return {
    brand,
    category,
    painPoints: parsed.painPoints as PainPoint[],
    competitorMentions: parsed.competitorMentions ?? [],
    triggerEvents: parsed.triggerEvents ?? [],
    generatedAt: new Date().toISOString(),
  };
}

export async function generateAdAngles(
  client: Anthropic,
  brief: ResearchBrief
): Promise<AdAngle[]> {
  const painPointSummary = brief.painPoints
    .map(
      (pp) =>
        `- [${pp.category}] ${pp.description}\n  Verbatim: ${pp.verbatimPhrases.map((p) => `"${p}"`).join(", ")}`
    )
    .join("\n");

  const response = await client.messages.create({
    model: "claude-sonnet-4-20250514",
    max_tokens: 4096,
    messages: [
      {
        role: "user",
        content: `${ANGLE_GENERATION_PROMPT}\n\nBrand: ${brief.brand}\nCategory: ${brief.category}\n\nPain Points:\n${painPointSummary}`,
      },
    ],
  });

  const text = response.content[0].type === "text" ? response.content[0].text : "";
  const jsonMatch = text.match(/\[[\s\S]*\]/);
  if (!jsonMatch) throw new Error("Failed to parse ad angles response");

  return JSON.parse(jsonMatch[0]) as AdAngle[];
}
