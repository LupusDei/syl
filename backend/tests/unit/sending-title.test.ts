import { describe, expect, it } from "vitest";

import {
  cleanTitle,
  MAX_TITLE_CHARS,
  TITLE_INSTRUCTION,
  titleRequest,
  WORDS_EXCERPT_CHARS,
} from "../../src/services/sending-title.js";

/**
 * What counts as a title, and what the titling turn is shown.
 *
 * The reply comes out of a model, so it is DATA until this says otherwise. The
 * rule the whole file defends: **a cleaned title or nothing.** Light wrapping a
 * model habitually adds — quotes, bold, a `Title:` label, a full stop — is
 * removed; anything that is not a short label once that is done is refused
 * outright, never trimmed into one. A refused title is retried later; a stored
 * bad one sits on a tile under his thumb forever, because the schema will not
 * let it be rewritten.
 */

function accepted(raw: string): string {
  const verdict = cleanTitle(raw);
  if (!verdict.ok) throw new Error(`expected ${JSON.stringify(raw)} to be accepted: ${verdict.reason}`);
  return verdict.title;
}

function refused(raw: string): string {
  const verdict = cleanTitle(raw);
  if (verdict.ok) throw new Error(`expected ${JSON.stringify(raw)} to be refused, got ${verdict.title}`);
  return verdict.reason;
}

describe("cleanTitle", () => {
  it("should pass a plain short title through unchanged", () => {
    expect(accepted("How airplanes fly")).toBe("How airplanes fly");
    expect(accepted("Theo's black widow")).toBe("Theo's black widow");
  });

  it("should strip quotes the model wrapped it in, straight or curly", () => {
    expect(accepted('"Lungs and breathing"')).toBe("Lungs and breathing");
    expect(accepted("“Goodnight from Nebraska”")).toBe("Goodnight from Nebraska");
    expect(accepted("'How airplanes fly'")).toBe("How airplanes fly");
    expect(accepted("‘How airplanes fly’")).toBe("How airplanes fly");
  });

  it("should keep an apostrophe that belongs to the words", () => {
    // Only a PAIR of single quotes is wrapping. A trailing apostrophe on its
    // own is part of a possessive, and stripping it would misspell the title.
    expect(accepted("Theo's black widow")).toBe("Theo's black widow");
    expect(accepted("The twins' first frost")).toBe("The twins' first frost");
  });

  it("should strip markdown emphasis, a heading mark and a code tick", () => {
    expect(accepted("**How airplanes fly**")).toBe("How airplanes fly");
    expect(accepted("# Lungs and breathing")).toBe("Lungs and breathing");
    expect(accepted("`Goodnight from Nebraska`")).toBe("Goodnight from Nebraska");
    expect(accepted("_Theo's black widow_")).toBe("Theo's black widow");
  });

  it("should strip a Title: label the model put in front", () => {
    expect(accepted("Title: How airplanes fly")).toBe("How airplanes fly");
    expect(accepted("**Title:** Lungs and breathing")).toBe("Lungs and breathing");
  });

  it("should strip trailing punctuation, through quotes as well", () => {
    expect(accepted("How airplanes fly.")).toBe("How airplanes fly");
    expect(accepted('"Goodnight from Nebraska."')).toBe("Goodnight from Nebraska");
    expect(accepted("Lungs and breathing…")).toBe("Lungs and breathing");
    expect(accepted("Theo's black widow!")).toBe("Theo's black widow");
  });

  it("should keep a question mark, because a question is a fair title", () => {
    expect(accepted("Why is the sky blue?")).toBe("Why is the sky blue?");
  });

  it("should collapse runs of whitespace", () => {
    expect(accepted("  How   airplanes\tfly  ")).toBe("How airplanes fly");
  });

  it(`should refuse anything longer than ${String(MAX_TITLE_CHARS)} characters rather than cut it`, () => {
    // Truncation is how garbage gets stored: "How airplanes fly — a short
    // explainer ab" is worse than no title, and it could never be fixed.
    const long = "How airplanes fly and why the wing shape matters so much";
    expect(long.length).toBeGreaterThan(MAX_TITLE_CHARS);
    expect(refused(long)).toMatch(/long/i);
  });

  it("should accept a title of exactly the limit", () => {
    const exact = "A".repeat(MAX_TITLE_CHARS - 4) + " sky";
    expect(exact.length).toBe(MAX_TITLE_CHARS);
    expect(accepted(exact)).toBe(exact);
  });

  it("should refuse an empty reply, and one that is only wrapping", () => {
    refused("");
    refused("   ");
    refused('""');
    refused("**");
    refused("...");
  });

  it("should refuse a reply that is more than one line, because that is the model talking", () => {
    refused("Here is a title for it:\nHow airplanes fly");
    refused("How airplanes fly\nLungs and breathing");
  });

  it("should refuse the model talking ABOUT the title instead of giving one", () => {
    refused("Sure! How airplanes fly");
    refused("Here's a title: How airplanes fly");
    refused("I can't title this one");
    refused("Untitled");
    refused("None");
    expect(accepted("Sure-footed goats")).toBe("Sure-footed goats");
  });

  it("should refuse something with no letters in it", () => {
    refused("12345");
    refused("— — —");
  });

  it("should refuse markup and links, which no label contains", () => {
    refused('{"title": "How airplanes fly"}');
    refused("<b>How airplanes fly</b>");
    refused("https://example.com/fly");
  });

  it("should refuse a title with too many words even when it is short enough", () => {
    refused("a b c d e f g h i j k");
  });
});

describe("titleRequest", () => {
  const sending = {
    words: "x".repeat(5_000),
    because: "He asked how wings actually hold a plane up.",
    renderName: "syl-20260811t090000z-close",
  };

  it("should show the turn why she made it, the render's name, and only the opening of her words", () => {
    const request = titleRequest(sending);

    expect(request.untrusted).toContain("He asked how wings actually hold a plane up.");
    expect(request.untrusted).toContain("syl-20260811t090000z-close");
    // The opening, not the whole message: a thousand characters of her voice
    // is not needed to name the subject, and the turn is cheaper without it.
    expect(request.untrusted).toContain("x".repeat(WORDS_EXCERPT_CHARS));
    expect(request.untrusted).not.toContain("x".repeat(WORDS_EXCERPT_CHARS + 1));
  });

  it("should not cut a character in half at the excerpt boundary", () => {
    const emoji = "🌙";
    const request = titleRequest({ ...sending, words: emoji.repeat(WORDS_EXCERPT_CHARS + 10) });
    expect(request.untrusted).not.toMatch(/[\uD800-\uDBFF](?![\uDC00-\uDFFF])/u);
  });

  it("should say so when there is no render name rather than printing null", () => {
    const request = titleRequest({ ...sending, renderName: null });
    expect(request.untrusted).not.toContain("null");
  });

  it("should carry the instruction as the obeyed half, never inside the data", () => {
    const request = titleRequest(sending);
    expect(request.instruction).toBe(TITLE_INSTRUCTION);
    expect(TITLE_INSTRUCTION).toMatch(/40 characters/);
  });
});
