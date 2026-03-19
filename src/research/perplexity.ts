import axios from "axios";

export interface PerplexitySearchResult {
  query: string;
  answer: string;
  sources: string[];
}

/**
 * Search Perplexity AI for customer language and pain points from Reddit.
 * Uses Perplexity's sonar model for web-grounded answers.
 */
export async function searchPerplexity(
  apiKey: string,
  queries: string[]
): Promise<PerplexitySearchResult[]> {
  const results: PerplexitySearchResult[] = [];

  for (const query of queries) {
    const response = await axios.post(
      "https://api.perplexity.ai/chat/completions",
      {
        model: "sonar",
        messages: [
          {
            role: "system",
            content:
              "You are a market research assistant. Extract verbatim customer language, pain points, and emotional triggers from online discussions. Always include exact quotes and phrases people use.",
          },
          { role: "user", content: query },
        ],
      },
      {
        headers: {
          Authorization: `Bearer ${apiKey}`,
          "Content-Type": "application/json",
        },
      }
    );

    const data = response.data;
    results.push({
      query,
      answer: data.choices[0].message.content,
      sources: data.citations ?? [],
    });
  }

  return results;
}

/**
 * Generate Reddit-focused research queries for a brand/category.
 */
export function buildResearchQueries(
  brand: string,
  category: string,
  competitors: string[] = []
): string[] {
  const queries = [
    `site:reddit.com "${category}" complaints OR frustrations OR "I hate" OR "I wish"`,
    `site:reddit.com "${brand}" reviews OR problems OR issues`,
    `site:reddit.com "switched from" "${category}" OR "${brand}" why`,
    `What should a VSL have in it about ${brand} ${category}?`,
    `What are the biggest frustrations people on Reddit express about ${category}?`,
    `What language do Reddit users use when describing why they bought or stopped buying ${category} products?`,
  ];

  for (const comp of competitors) {
    queries.push(
      `site:reddit.com "switched from ${comp}" OR "${comp} vs" "${category}"`
    );
  }

  return queries;
}
