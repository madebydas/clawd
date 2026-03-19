import { writeFile, mkdir } from "fs/promises";
import { join } from "path";
import type { AdCopyVariation, RenderedCreative } from "../types.js";

const FORMAT_DIMENSIONS: Record<string, { width: number; height: number }> = {
  "1080x1080": { width: 1080, height: 1080 },
  "1080x1350": { width: 1080, height: 1350 },
  "1080x1920": { width: 1080, height: 1920 },
};

/**
 * Generate the HTML for a single ad creative.
 * Uses inline styles for reliable rendering across environments.
 */
export function generateAdHtml(
  variation: AdCopyVariation,
  brandName: string,
  brandColor: string = "#1a1a2e",
  accentColor: string = "#e94560"
): string {
  const { width, height } = FORMAT_DIMENSIONS[variation.format] ?? { width: 1080, height: 1080 };

  return `<!DOCTYPE html>
<html>
<head>
<meta charset="utf-8">
<style>
  @import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;600;700;900&display=swap');
  * { margin: 0; padding: 0; box-sizing: border-box; }
  body { width: ${width}px; height: ${height}px; overflow: hidden; }
</style>
</head>
<body>
<div style="
  width: ${width}px;
  height: ${height}px;
  background: linear-gradient(135deg, ${brandColor} 0%, ${adjustColor(brandColor, 30)} 100%);
  display: flex;
  flex-direction: column;
  justify-content: center;
  align-items: center;
  padding: ${Math.round(width * 0.08)}px;
  font-family: 'Inter', sans-serif;
  color: #ffffff;
  position: relative;
">
  <!-- Brand logo area -->
  <div style="
    position: absolute;
    top: ${Math.round(height * 0.05)}px;
    left: ${Math.round(width * 0.08)}px;
    font-size: ${Math.round(width * 0.03)}px;
    font-weight: 600;
    letter-spacing: 2px;
    text-transform: uppercase;
    opacity: 0.8;
  ">${escapeHtml(brandName)}</div>

  <!-- Headline -->
  <h1 style="
    font-size: ${Math.round(width * 0.07)}px;
    font-weight: 900;
    text-align: center;
    line-height: 1.1;
    margin-bottom: ${Math.round(height * 0.03)}px;
    max-width: 90%;
  ">${escapeHtml(variation.headline)}</h1>

  <!-- Supporting copy -->
  <p style="
    font-size: ${Math.round(width * 0.035)}px;
    font-weight: 400;
    text-align: center;
    line-height: 1.4;
    opacity: 0.9;
    margin-bottom: ${Math.round(height * 0.05)}px;
    max-width: 80%;
  ">${escapeHtml(variation.supportingCopy)}</p>

  <!-- CTA Button -->
  <div style="
    background: ${accentColor};
    color: #ffffff;
    padding: ${Math.round(height * 0.02)}px ${Math.round(width * 0.08)}px;
    border-radius: ${Math.round(width * 0.06)}px;
    font-size: ${Math.round(width * 0.035)}px;
    font-weight: 700;
    text-transform: uppercase;
    letter-spacing: 1px;
  ">${escapeHtml(variation.ctaText)}</div>

  <!-- Angle badge -->
  <div style="
    position: absolute;
    bottom: ${Math.round(height * 0.04)}px;
    right: ${Math.round(width * 0.06)}px;
    font-size: ${Math.round(width * 0.02)}px;
    opacity: 0.4;
  ">${variation.id} · ${variation.framework}</div>
</div>
</body>
</html>`;
}

/**
 * Render ad creatives to PNG using Puppeteer.
 */
export async function renderCreativesToPng(
  variations: AdCopyVariation[],
  brandName: string,
  outputDir: string,
  options: { brandColor?: string; accentColor?: string } = {}
): Promise<RenderedCreative[]> {
  // Dynamic import to allow the module to load even without puppeteer installed
  const puppeteer = await import("puppeteer");
  const browser = await puppeteer.default.launch({
    headless: true,
    args: ["--no-sandbox", "--disable-setuid-sandbox"],
  });

  await mkdir(outputDir, { recursive: true });
  const results: RenderedCreative[] = [];

  try {
    const page = await browser.newPage();

    for (const variation of variations) {
      const { width, height } = FORMAT_DIMENSIONS[variation.format] ?? {
        width: 1080,
        height: 1080,
      };

      await page.setViewport({ width, height, deviceScaleFactor: 2 });

      const html = generateAdHtml(
        variation,
        brandName,
        options.brandColor,
        options.accentColor
      );
      await page.setContent(html, { waitUntil: "networkidle0" });

      const filePath = join(outputDir, `ad-${variation.id}-${variation.format}.png`);
      await page.screenshot({ path: filePath, type: "png" });

      const stats = await import("fs/promises").then((fs) => fs.stat(filePath));
      results.push({
        variationId: variation.id,
        filePath,
        width: width * 2,
        height: height * 2,
        fileSizeBytes: stats.size,
      });
    }
  } finally {
    await browser.close();
  }

  return results;
}

/**
 * Export ad creative HTML files (no Puppeteer dependency needed).
 */
export async function renderCreativesToHtml(
  variations: AdCopyVariation[],
  brandName: string,
  outputDir: string,
  options: { brandColor?: string; accentColor?: string } = {}
): Promise<string[]> {
  await mkdir(outputDir, { recursive: true });
  const files: string[] = [];

  for (const variation of variations) {
    const html = generateAdHtml(
      variation,
      brandName,
      options.brandColor,
      options.accentColor
    );
    const filePath = join(outputDir, `ad-${variation.id}-${variation.format}.html`);
    await writeFile(filePath, html, "utf-8");
    files.push(filePath);
  }

  return files;
}

function escapeHtml(text: string): string {
  return text
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function adjustColor(hex: string, amount: number): string {
  const num = parseInt(hex.replace("#", ""), 16);
  const r = Math.min(255, ((num >> 16) & 0xff) + amount);
  const g = Math.min(255, ((num >> 8) & 0xff) + amount);
  const b = Math.min(255, (num & 0xff) + amount);
  return `#${((r << 16) | (g << 8) | b).toString(16).padStart(6, "0")}`;
}
