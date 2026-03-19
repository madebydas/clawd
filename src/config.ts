import { config as loadEnv } from "dotenv";
import { z } from "zod";

loadEnv();

const ConfigSchema = z.object({
  anthropicApiKey: z.string().min(1),
  perplexityApiKey: z.string().optional(),
  heygenApiKey: z.string().optional(),
  elevenlabsApiKey: z.string().optional(),
  strapiUrl: z.string().url().default("http://localhost:1337"),
  strapiApiToken: z.string().optional(),
  metaAppId: z.string().optional(),
  metaAppSecret: z.string().optional(),
  metaAccessToken: z.string().optional(),
  metaPixelId: z.string().optional(),
  metaAdAccountId: z.string().optional(),
  makeWebhookUrl: z.string().optional(),
  defaultBrandName: z.string().optional(),
  defaultProductCategory: z.string().optional(),
  defaultTargetAov: z.coerce.number().default(50),
  defaultDailyTestBudget: z.coerce.number().default(100),
});

export type Config = z.infer<typeof ConfigSchema>;

export function loadConfig(): Config {
  return ConfigSchema.parse({
    anthropicApiKey: process.env.ANTHROPIC_API_KEY,
    perplexityApiKey: process.env.PERPLEXITY_API_KEY,
    heygenApiKey: process.env.HEYGEN_API_KEY,
    elevenlabsApiKey: process.env.ELEVENLABS_API_KEY,
    strapiUrl: process.env.STRAPI_URL,
    strapiApiToken: process.env.STRAPI_API_TOKEN,
    metaAppId: process.env.META_APP_ID,
    metaAppSecret: process.env.META_APP_SECRET,
    metaAccessToken: process.env.META_ACCESS_TOKEN,
    metaPixelId: process.env.META_PIXEL_ID,
    metaAdAccountId: process.env.META_AD_ACCOUNT_ID,
    makeWebhookUrl: process.env.MAKE_WEBHOOK_URL,
    defaultBrandName: process.env.DEFAULT_BRAND_NAME,
    defaultProductCategory: process.env.DEFAULT_PRODUCT_CATEGORY,
    defaultTargetAov: process.env.DEFAULT_TARGET_AOV,
    defaultDailyTestBudget: process.env.DEFAULT_DAILY_TEST_BUDGET,
  });
}
