/**
 * What a sending's title is, and what the turn that writes one is shown.
 *
 * "From Syl" is a grid now, and a tile has room for a date and a few words —
 * *"How airplanes fly"*, *"Lungs and breathing"*, *"Theo's black widow"*. Her
 * `words` are a paragraph and her `because` is a sentence, so neither is a
 * name. `title` is the name (`0038_sending_titles.sql`), and this file is the
 * pure half of making one: the request a sealed reader turn is given, and the
 * gate its reply has to pass before anything is stored.
 *
 * ## A cleaned title or nothing
 *
 * The reply is model output, so it is DATA until {@link cleanTitle} says
 * otherwise. Wrapping a model habitually adds — quotes, bold, a `Title:` label,
 * a full stop — is removed, because refusing *"How airplanes fly."* over a
 * period would retry forever for nothing. Anything that is still not a short
 * label after that is **refused, never trimmed into one**. Truncation is how
 * garbage gets stored, and stored is permanent: once a title is written the
 * schema refuses to rewrite it, so a bad one would sit on a tile under his
 * thumb for good. A refusal costs a retry on the next pass; a sending with no
 * title is a valid state forever.
 */

/** The longest title a tile is promised. Two lines of a small grid cell. */
export const MAX_TITLE_CHARS = 40;

/**
 * More words than this is a sentence, not a label.
 *
 * The prompt asks for two to six. This is wider so a seven-word title that is
 * still under forty characters — *"What the moon does to tides"* — is not
 * thrown away for being one word over a number nobody will count.
 */
export const MAX_TITLE_WORDS = 8;

/**
 * How much of her words the turn sees.
 *
 * The opening is where the subject is: she says what this is about in the
 * first breath and spends the rest saying it. A median sending is about a
 * thousand characters, so this is most of a typical one and a small slice of a
 * long one — and the turn is cheaper and less distracted for not having the
 * rest.
 */
export const WORDS_EXCERPT_CHARS = 800;

/**
 * The obeyed half of the reader prompt.
 *
 * Asks for the SUBJECT, plainly — a label on a drawer — rather than a headline
 * or a summary, because the tile sits beside dozens of others and the thing he
 * scans for is what each one is about. The examples are his own register,
 * taken from the request that commissioned the grid.
 */
export const TITLE_INSTRUCTION = [
  "Name this short video message for a tile in a grid of videos.",
  "Syl recorded it for the person she looks after. Below are why she made it, the",
  "opening of what she said in it, and the render's file name.",
  "",
  "Write a title that names the SUBJECT plainly, like a label: 2 to 6 words, at",
  "most 40 characters, sentence case, no quotation marks, no emoji, no full stop.",
  "The register to match: How airplanes fly / Lungs and breathing /",
  "Goodnight from Nebraska / Theo's black widow.",
  "",
  "Reply with the title alone, on one line, and nothing else.",
].join("\n");

/** What the turn needs from a sending. Three fields, and never the id. */
export interface TitleSource {
  readonly words: string;
  readonly because: string;
  readonly renderName: string | null;
}

/**
 * The reader's input shape, restated rather than imported. This module is
 * pure — it builds text and judges text — and the only file that reaches the
 * reader is the job, which is the one named as a caller in US4's door check.
 */
export interface TitleRequest {
  readonly instruction: string;
  readonly untrusted: string;
}

/** Build the reader input for one sending. */
export function titleRequest(sending: TitleSource): TitleRequest {
  // By code point, not UTF-16 unit, so a cut never leaves half an emoji — a
  // lone surrogate is invalid UTF-8 on the way to the CLI's stdin.
  const points = Array.from(sending.words.trim());
  const excerpt =
    points.length > WORDS_EXCERPT_CHARS
      ? `${points.slice(0, WORDS_EXCERPT_CHARS).join("")}…`
      : points.join("");

  return {
    instruction: TITLE_INSTRUCTION,
    untrusted: [
      `Render file: ${sending.renderName ?? "(none named)"}`,
      `Why she made it: ${sending.because.trim()}`,
      "What she said (opening):",
      excerpt,
    ].join("\n"),
  };
}

/** The gate's answer: a title fit to store, or why there is none. */
export type TitleVerdict =
  | { readonly ok: true; readonly title: string }
  | { readonly ok: false; readonly reason: string };

/** A pair of characters that only ever WRAP a title, never belong to it. */
const DOUBLE_QUOTES: readonly (readonly [string, string])[] = [
  ['"', '"'],
  ["“", "”"],
  ["«", "»"],
  ["„", "“"],
];

/**
 * Single quotes, stripped only as a PAIR. A trailing apostrophe on its own is a
 * possessive (*"The twins' first frost"* ends on one if the model drops the
 * noun), and removing it would misspell the title rather than unwrap it.
 */
const SINGLE_QUOTES: readonly (readonly [string, string])[] = [
  ["'", "'"],
  ["‘", "’"],
];

/** Wrapping that stands alone at either end: emphasis and code marks. */
const EDGE_MARKS = /^[*_`~]+|[*_`~]+$/gu;

/** A full stop, comma, colon, ellipsis or bang at the end. Never `?`. */
const TRAILING_PUNCTUATION = /[\s.,;:!…—–-]+$/u;

/** A heading mark or a list bullet at the start. */
const LEADING_MARKER = /^(?:#{1,6}\s*|[-*•]\s+)/u;

/** `Title:` and its relatives — the model labelling its own answer. */
const LABEL = /^(?:suggested\s+)?(?:tile\s+)?title\s*[:\-–—]\s*/iu;

/**
 * The model talking about the title instead of giving one. Anchored at the
 * start, and each word must END there — `(?![\w'’-])` rather than `\b`, since
 * `\b` matches before a hyphen and would refuse *"Sure-footed goats"*, a real
 * title that merely begins with one of these words.
 */
const META =
  /^(?:(?:here(?:'s|’s| is| are)|sure|certainly|okay|ok|sorry|as an ai|i (?:can't|can’t|cannot|won't|won’t|am unable|'m unable|’m unable)|no title)(?![\w'’-])|(?:untitled|none|n\/a)$)/iu;

/** Characters no label contains: markup, JSON, a link. */
const NOT_A_LABEL = /[{}<>[\]|\\]|:\/\/|untrusted content/iu;

function unwrapOnce(text: string): string {
  let out = text.trim();
  out = out.replace(LEADING_MARKER, "");
  out = out.replace(EDGE_MARKS, "").trim();
  out = out.replace(LABEL, "");

  for (const [open, close] of DOUBLE_QUOTES) {
    if (out.startsWith(open)) out = out.slice(open.length);
    if (out.endsWith(close)) out = out.slice(0, -close.length);
  }
  for (const [open, close] of SINGLE_QUOTES) {
    if (out.length >= 2 && out.startsWith(open) && out.endsWith(close)) {
      out = out.slice(open.length, -close.length);
    }
  }

  return out.replace(TRAILING_PUNCTUATION, "").trim();
}

/**
 * Turn a model's reply into a title, or refuse it.
 *
 * Pure and total: never throws, and the same input always gives the same
 * verdict, so a refusal is a fact about the reply rather than about the run.
 */
export function cleanTitle(raw: string): TitleVerdict {
  const lines = raw
    .split(/\r?\n/u)
    .map((line) => line.trim())
    .filter((line) => line !== "");

  if (lines.length === 0) return { ok: false, reason: "The reply was empty." };
  if (lines.length > 1) {
    // One line was asked for. Two is the model explaining itself, and picking
    // the "right" line out of an explanation is guessing.
    return { ok: false, reason: "The reply was more than one line." };
  }

  // Inner emphasis first (`**Title:** x`), then peel the edges until nothing
  // changes — `"How airplanes fly."` needs the quotes off before the stop.
  let text = (lines[0] ?? "").replace(/\*\*|__|`/gu, "");
  for (let pass = 0; pass < 4; pass += 1) {
    const next = unwrapOnce(text);
    if (next === text) break;
    text = next;
  }
  text = text.replace(/\s+/gu, " ").trim();

  if (text === "") return { ok: false, reason: "Nothing was left once the wrapping was removed." };
  if (!/\p{L}/u.test(text)) return { ok: false, reason: "The reply had no letters in it." };
  if (META.test(text)) return { ok: false, reason: "The reply talked about a title instead of giving one." };
  if (NOT_A_LABEL.test(text)) return { ok: false, reason: "The reply carried markup or a link." };
  if (text.length > MAX_TITLE_CHARS) {
    return {
      ok: false,
      reason: `The title was ${String(text.length)} characters long; the limit is ${String(MAX_TITLE_CHARS)}.`,
    };
  }
  if (text.split(" ").length > MAX_TITLE_WORDS) {
    return { ok: false, reason: `The title was more than ${String(MAX_TITLE_WORDS)} words.` };
  }

  return { ok: true, title: text };
}
