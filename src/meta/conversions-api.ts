import axios from "axios";
import { createHash } from "crypto";

/**
 * Meta Conversions API client for server-side event tracking.
 * Sends purchase, lead, and custom events directly to Meta — more reliable than pixel-only.
 */
export class ConversionsApiClient {
  private pixelId: string;
  private accessToken: string;

  constructor(pixelId: string, accessToken: string) {
    this.pixelId = pixelId;
    this.accessToken = accessToken;
  }

  /**
   * Send a purchase event to Meta Conversions API.
   */
  async sendPurchaseEvent(params: {
    email?: string;
    phone?: string;
    value: number;
    currency?: string;
    orderId: string;
    sourceUrl: string;
    fbc?: string; // Facebook click ID from _fbc cookie
    fbp?: string; // Facebook browser ID from _fbp cookie
  }): Promise<void> {
    await this.sendEvent({
      event_name: "Purchase",
      event_time: Math.floor(Date.now() / 1000),
      event_source_url: params.sourceUrl,
      action_source: "website",
      user_data: {
        em: params.email ? [this.hash(params.email.toLowerCase())] : undefined,
        ph: params.phone ? [this.hash(params.phone)] : undefined,
        fbc: params.fbc,
        fbp: params.fbp,
      },
      custom_data: {
        value: params.value,
        currency: params.currency ?? "USD",
        order_id: params.orderId,
      },
    });
  }

  /**
   * Send a lead/signup event.
   */
  async sendLeadEvent(params: {
    email?: string;
    sourceUrl: string;
    leadType?: string;
    fbc?: string;
    fbp?: string;
  }): Promise<void> {
    await this.sendEvent({
      event_name: "Lead",
      event_time: Math.floor(Date.now() / 1000),
      event_source_url: params.sourceUrl,
      action_source: "website",
      user_data: {
        em: params.email ? [this.hash(params.email.toLowerCase())] : undefined,
        fbc: params.fbc,
        fbp: params.fbp,
      },
      custom_data: {
        lead_event_source: params.leadType ?? "landing_page",
      },
    });
  }

  /**
   * Send a custom event (e.g., event_scheduled for Calendly).
   */
  async sendCustomEvent(params: {
    eventName: string;
    sourceUrl: string;
    email?: string;
    customData?: Record<string, unknown>;
    fbc?: string;
    fbp?: string;
  }): Promise<void> {
    await this.sendEvent({
      event_name: params.eventName,
      event_time: Math.floor(Date.now() / 1000),
      event_source_url: params.sourceUrl,
      action_source: "website",
      user_data: {
        em: params.email ? [this.hash(params.email.toLowerCase())] : undefined,
        fbc: params.fbc,
        fbp: params.fbp,
      },
      custom_data: params.customData,
    });
  }

  private async sendEvent(eventData: Record<string, unknown>): Promise<void> {
    await axios.post(
      `https://graph.facebook.com/v21.0/${this.pixelId}/events`,
      {
        data: [eventData],
        access_token: this.accessToken,
      }
    );
  }

  private hash(value: string): string {
    return createHash("sha256").update(value).digest("hex");
  }
}
