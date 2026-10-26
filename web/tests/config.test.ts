import { afterEach, describe, expect, it, vi } from "vitest";

async function load(env: Record<string, string>) {
  vi.resetModules();
  for (const [k, v] of Object.entries(env)) vi.stubEnv(k, v);
  return import("../lib/config");
}

afterEach(() => vi.unstubAllEnvs());

describe("config", () => {
  it("treats empty, placeholder and malformed values as not configured", async () => {
    const { config, missingRequired } = await load({
      NEXT_PUBLIC_REPLY_EMAIL: "{{REPLY_EMAIL}}",
      PERSONA_NAME: "  ",
      CONTACT_EMAIL: "not-an-email",
      NEXT_PUBLIC_STRIPE_PAYMENT_LINK: "buy.stripe.com/x",
      BUSINESS_ADDRESS: "",
      SITE_URL: "http://stiphq.com",
      NEXT_PUBLIC_INTAKE_ENDPOINT: "{{INTAKE_ENDPOINT}}",
    });
    expect(config).toEqual({
      replyEmail: null,
      personaName: null,
      contactEmail: null,
      stripePaymentLink: null,
      businessAddress: null,
      siteUrl: null,
      intakeEndpoint: null,
    });
    expect(missingRequired()).toHaveLength(3);
  });
  it("reads valid values and derives the endpoint origin", async () => {
    const { config, endpointOrigin, missingRequired } = await load({
      NEXT_PUBLIC_REPLY_EMAIL: "drafts@stiphq.com",
      PERSONA_NAME: "Sam",
      CONTACT_EMAIL: "sam@stiphq.com",
      NEXT_PUBLIC_STRIPE_PAYMENT_LINK: "https://buy.stripe.com/test_123",
      BUSINESS_ADDRESS: "1 Example St, Austin, TX 78701",
      SITE_URL: "https://stiphq.com/",
      NEXT_PUBLIC_INTAKE_ENDPOINT: "https://intake.example.com/v1/drafts",
    });
    expect(config.personaName).toBe("Sam");
    expect(config.contactEmail).toBe("sam@stiphq.com");
    expect(config.siteUrl).toBe("https://stiphq.com");
    expect(config.intakeEndpoint).toBe("https://intake.example.com/v1/drafts");
    expect(endpointOrigin()).toBe("https://intake.example.com");
    expect(missingRequired()).toEqual([]);
  });
});

describe("opening-soon mode", () => {
  it("is closed unless NEXT_PUBLIC_STIP_OPEN is exactly 1", async () => {
    const { isOpen } = await load({});
    expect(isOpen(undefined)).toBe(false);
    expect(isOpen("")).toBe(false);
    expect(isOpen("0")).toBe(false);
    expect(isOpen("true")).toBe(false);
    expect(isOpen(" 1 ")).toBe(true);
    expect((await load({ NEXT_PUBLIC_STIP_OPEN: "1" })).open).toBe(true);
    expect((await load({ NEXT_PUBLIC_STIP_OPEN: "" })).open).toBe(false);
  });
});
