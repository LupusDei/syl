import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import type { ReaderInput, ReaderTurnOptions } from "../../src/harness/reader.js";
import {
  FIRST_PASS_DELAY_MS,
  NUDGE_DELAY_MS,
  SendingTitler,
  TITLE_BATCH,
  TITLE_INTERVAL_MS,
  TITLE_TURN_TIMEOUT_MS,
  type TitleReader,
} from "../../src/jobs/sending-title-job.js";
import type { Timers } from "../../src/services/job-runner.js";
import { AttachmentStore } from "../../src/services/attachment-store.js";
import type { Clock } from "../../src/services/clock.js";
import { IN_MEMORY, INTERACTIVE_CONVERSATION_ID, openDatabase, type SylDatabase } from "../../src/services/database.js";
import { MessageStore } from "../../src/services/message-store.js";
import { SendingStore } from "../../src/services/sending-store.js";
import { TITLE_INSTRUCTION, WORDS_EXCERPT_CHARS } from "../../src/services/sending-title.js";
import { flagValue, loadFixture, makeFakeClaude, type FakeClaude } from "../helpers/fake-claude.js";

/**
 * Naming the sendings, after the fact.
 *
 * The properties this file holds the job to, in the order they matter:
 *
 * 1. **It never touches a sending except to add a title.** Nothing about
 *    sending waits on it, and a sending with no title is a valid state forever.
 * 2. **A bad reply is refused, not stored** — and tried again on a later pass,
 *    because once stored a title can never be rewritten.
 * 3. **It is bounded.** A batch per pass, a pass at a time, a few attempts per
 *    row per process — so a backlog of a hundred drains over a few passes and
 *    one row that always comes back wrong cannot spend a turn every ten
 *    minutes forever.
 * 4. **It reads through the sealed reader** — no tools, no MCP, no memory —
 *    which is the one path in this codebase that summarises text on the
 *    subscription rails without a hand on anything.
 */

interface Call {
  readonly input: ReaderInput;
  readonly options: ReaderTurnOptions;
}

/** A reader that answers from a script, keyed by what the sending said. */
function scriptedReader(answer: (input: ReaderInput) => string | Error): {
  readonly read: TitleReader;
  readonly calls: Call[];
} {
  const calls: Call[] = [];
  const read: TitleReader = (input, options) => {
    calls.push({ input, options });
    const reply = answer(input);
    return reply instanceof Error ? Promise.reject(reply) : Promise.resolve({ text: reply });
  };
  return { read, calls };
}

/** Timers a test fires by hand, so nothing here waits on a clock. */
class HandTimers implements Timers {
  readonly armed = new Map<number, { readonly callback: () => void; readonly ms: number }>();
  #next = 0;

  set(callback: () => void, ms: number): unknown {
    this.#next += 1;
    this.armed.set(this.#next, { callback, ms });
    return this.#next;
  }

  clear(handle: unknown): void {
    this.armed.delete(handle as number);
  }

  /** The delays currently armed. */
  delays(): number[] {
    return [...this.armed.values()].map((timer) => timer.ms);
  }

  /** Fire everything armed right now, once. */
  fire(): void {
    const due = [...this.armed.entries()];
    this.armed.clear();
    for (const [, timer] of due) timer.callback();
  }
}

describe("SendingTitler", () => {
  let database: SylDatabase;
  let blobDir: string;
  let messages: MessageStore;
  let sendings: SendingStore;
  let now: number;
  const clock: Clock = () => now;
  const logged: string[] = [];
  const log = (line: string): void => {
    logged.push(line);
  };

  /** Make a sending whose words open with `about`, a second after the last. */
  function made(about: string, renderName: string | null = `syl-${about.replace(/\W+/gu, "-")}`): string {
    now += 1_000;
    const text = `${about}. ${"And then she went on for a while. ".repeat(60)}`;
    const messageId = messages.append({
      conversationId: INTERACTIVE_CONVERSATION_ID,
      clientId: null,
      role: "assistant",
      text,
    }).message.id;
    return sendings.create({ words: text, because: `Because of ${about}.`, messageId, renderName }).id;
  }

  /** The opening of the words a turn was shown, which is how a call names its sending. */
  function subject(input: ReaderInput): string {
    return /What she said \(opening\):\n([^.]+)\./u.exec(input.untrusted)?.[1] ?? "";
  }

  beforeEach(() => {
    blobDir = mkdtempSync(join(tmpdir(), "syl-sending-titles-"));
    now = Date.parse("2026-10-15T09:00:00.000Z");
    database = openDatabase({ path: IN_MEMORY });
    const attachments = new AttachmentStore({ db: database.handle, blobDir, clock, thumbnailer: () => false });
    messages = new MessageStore({ db: database.handle, clock, attachments });
    sendings = new SendingStore({ db: database.handle, clock, attachments });
    logged.length = 0;
  });

  afterEach(() => {
    database.close();
    rmSync(blobDir, { recursive: true, force: true });
  });

  describe("a pass", () => {
    it("should name every untitled sending it reaches, newest first, one sealed turn each", async () => {
      const airplanes = made("How airplanes fly");
      const lungs = made("Lungs and breathing");
      const { read, calls } = scriptedReader((input) => subject(input));
      const titler = new SendingTitler({ sendings, read, log, clock });

      const pass = await titler.runOnce();

      expect(calls.map((call) => subject(call.input))).toEqual(["Lungs and breathing", "How airplanes fly"]);
      expect(pass.titled).toEqual([lungs, airplanes]);
      expect(sendings.get(airplanes)?.title).toBe("How airplanes fly");
      expect(sendings.get(lungs)?.title).toBe("Lungs and breathing");
    });

    it("should show the turn the reason, the render name and only the opening of her words", async () => {
      made("How airplanes fly", "syl-20261015t090000z-close");
      const { read, calls } = scriptedReader(() => "How airplanes fly");

      await new SendingTitler({ sendings, read, log, clock }).runOnce();

      const [call] = calls;
      expect(call?.input.instruction).toBe(TITLE_INSTRUCTION);
      expect(call?.input.untrusted).toContain("Because of How airplanes fly.");
      expect(call?.input.untrusted).toContain("syl-20261015t090000z-close");
      // The words are ~2000 characters; the turn sees the opening and an ellipsis.
      const said = call?.input.untrusted.split("What she said (opening):\n")[1] ?? "";
      expect(Array.from(said).length).toBe(WORDS_EXCERPT_CHARS + 1);
    });

    it("should pass the CLI overrides through and nothing else, with a short ceiling", async () => {
      made("How airplanes fly");
      const { read, calls } = scriptedReader(() => "How airplanes fly");

      await new SendingTitler({
        sendings,
        read,
        log,
        clock,
        turnOptions: { claudeBin: "/fake/claude", model: "a-model" },
      }).runOnce();

      // No `cwd`: a turn with no tools has no use for a directory, and the
      // reader's whitelist is what keeps its options from growing.
      expect(calls[0]?.options).toEqual({
        claudeBin: "/fake/claude",
        model: "a-model",
        timeoutMs: TITLE_TURN_TIMEOUT_MS,
      });
    });

    it("should spend no turn at all when everything already has a title", async () => {
      const id = made("How airplanes fly");
      sendings.setTitle(id, "How airplanes fly");
      const { read, calls } = scriptedReader(() => "unused");

      const pass = await new SendingTitler({ sendings, read, log, clock }).runOnce();

      expect(calls).toHaveLength(0);
      expect(pass.titled).toEqual([]);
      expect(pass.remaining).toBe(false);
    });

    it(`should take at most a batch per pass, and say there is more`, async () => {
      for (let i = 0; i < TITLE_BATCH + 3; i += 1) made(`Subject number ${String(i)}`);
      const { read, calls } = scriptedReader((input) => subject(input));
      const titler = new SendingTitler({ sendings, read, log, clock });

      const first = await titler.runOnce();
      expect(calls).toHaveLength(TITLE_BATCH);
      expect(first.remaining).toBe(true);

      const second = await titler.runOnce();
      expect(calls).toHaveLength(TITLE_BATCH + 3);
      expect(second.remaining).toBe(false);
      expect(sendings.untitled(100)).toEqual([]);
    });

    it("should refuse a reply that is not a title, leave the sending untitled, and try again next pass", async () => {
      const id = made("How airplanes fly");
      let reply = "Here is a title for this video:\nHow airplanes fly, explained for a curious mind";
      const { read, calls } = scriptedReader(() => reply);
      const titler = new SendingTitler({ sendings, read, log, clock });

      const first = await titler.runOnce();
      expect(first.refused).toBe(1);
      expect(sendings.get(id)?.title).toBeNull();
      expect(logged.join("\n")).toMatch(/refused/i);

      reply = "How airplanes fly";
      await titler.runOnce();
      expect(calls).toHaveLength(2);
      expect(sendings.get(id)?.title).toBe("How airplanes fly");
    });

    it("should clean light wrapping rather than refuse it", async () => {
      const id = made("Theo's black widow");
      const { read } = scriptedReader(() => '**"Theo\'s black widow."**');

      await new SendingTitler({ sendings, read, log, clock }).runOnce();

      expect(sendings.get(id)?.title).toBe("Theo's black widow");
    });

    it("should survive a turn that throws, and still name the rest of the batch", async () => {
      const broken = made("This one breaks");
      const fine = made("Lungs and breathing");
      const { read } = scriptedReader((input) =>
        subject(input) === "This one breaks" ? new Error("the CLI fell over") : subject(input),
      );

      const pass = await new SendingTitler({ sendings, read, log, clock }).runOnce();

      expect(pass.failed).toBe(1);
      expect(sendings.get(broken)?.title).toBeNull();
      expect(sendings.get(fine)?.title).toBe("Lungs and breathing");
    });

    it("should stop asking about a sending that keeps coming back wrong, without blocking the others", async () => {
      // Newest first means a stuck row at the top would otherwise be the first
      // thing every pass spends a turn on, forever.
      const older = made("Goodnight from Nebraska");
      const stuck = made("Always garbage");
      const { read, calls } = scriptedReader((input) =>
        subject(input) === "Always garbage" ? "" : subject(input),
      );
      const titler = new SendingTitler({ sendings, read, log, clock, batch: 1, maxAttempts: 2 });

      await titler.runOnce(); // stuck, attempt 1
      await titler.runOnce(); // stuck, attempt 2 — now set aside
      await titler.runOnce(); // the older one, at last
      await titler.runOnce(); // nothing left it will ask about

      expect(calls.map((call) => subject(call.input))).toEqual([
        "Always garbage",
        "Always garbage",
        "Goodnight from Nebraska",
      ]);
      expect(sendings.get(older)?.title).toBe("Goodnight from Nebraska");
      expect(sendings.get(stuck)?.title).toBeNull();
    });

    it("should run one pass at a time, so two callers do not title one sending twice", async () => {
      made("How airplanes fly");
      let release: () => void = () => undefined;
      const gate = new Promise<void>((resolve) => {
        release = resolve;
      });
      const calls: ReaderInput[] = [];
      const read: TitleReader = async (input) => {
        calls.push(input);
        await gate;
        return { text: "How airplanes fly" };
      };
      const titler = new SendingTitler({ sendings, read, log, clock });

      const first = titler.runOnce();
      const second = titler.runOnce();
      release();
      await Promise.all([first, second]);

      expect(calls).toHaveLength(1);
    });

    it("should not throw when the row was titled by someone else mid-pass", async () => {
      const id = made("How airplanes fly");
      const read: TitleReader = () => {
        sendings.setTitle(id, "Named elsewhere");
        return Promise.resolve({ text: "How airplanes fly" });
      };

      const pass = await new SendingTitler({ sendings, read, log, clock }).runOnce();

      expect(pass.titled).toEqual([]);
      expect(sendings.get(id)?.title).toBe("Named elsewhere");
    });
  });

  describe("scheduling", () => {
    function titlerWith(timers: HandTimers): { titler: SendingTitler; calls: Call[] } {
      const { read, calls } = scriptedReader((input) => subject(input));
      return { titler: new SendingTitler({ sendings, read, log, clock, timers }), calls };
    }

    /** Let a fired pass's promise chain settle. */
    async function settle(): Promise<void> {
      for (let i = 0; i < 20; i += 1) await Promise.resolve();
    }

    it("should do nothing at all until it is started", () => {
      const timers = new HandTimers();
      const { titler } = titlerWith(timers);

      titler.nudge();

      expect(timers.delays()).toEqual([]);
    });

    it("should run its first pass shortly after start, then on an interval", async () => {
      made("How airplanes fly");
      const timers = new HandTimers();
      const { titler, calls } = titlerWith(timers);

      titler.start();
      expect(timers.delays()).toEqual([FIRST_PASS_DELAY_MS]);

      timers.fire();
      await settle();
      expect(calls).toHaveLength(1);
      expect(timers.delays()).toEqual([TITLE_INTERVAL_MS]);

      await titler.stop();
    });

    it("should come round sooner when a sending has just been made", async () => {
      const timers = new HandTimers();
      const { titler, calls } = titlerWith(timers);
      titler.start();
      timers.fire();
      await settle();

      made("Lungs and breathing");
      titler.nudge();

      expect(timers.delays()).toEqual([NUDGE_DELAY_MS]);
      timers.fire();
      await settle();
      expect(calls.map((call) => subject(call.input))).toEqual(["Lungs and breathing"]);

      await titler.stop();
    });

    it("should come back promptly for a sending made while a pass was already running", async () => {
      made("How airplanes fly");
      const timers = new HandTimers();
      let release: () => void = () => undefined;
      const gate = new Promise<void>((resolve) => {
        release = resolve;
      });
      const titler = new SendingTitler({
        sendings,
        read: async (input) => {
          await gate;
          return { text: subject(input) };
        },
        log,
        clock,
        timers,
      });
      titler.start();
      timers.fire(); // the pass starts and waits on its turn

      made("Lungs and breathing");
      titler.nudge(); // mid-pass: nothing armed yet, but it is remembered
      release();
      await settle();

      expect(timers.delays()).toEqual([NUDGE_DELAY_MS]);
      await titler.stop();
    });

    it("should not push an imminent pass further away when nudged", () => {
      const timers = new HandTimers();
      const short = new SendingTitler({
        sendings,
        read: () => Promise.resolve({ text: "x" }),
        log,
        clock,
        timers,
        firstPassDelayMs: 5_000,
      });

      short.start();
      short.nudge();

      expect(timers.delays()).toEqual([5_000]);
    });

    it("should arm nothing more once stopped", async () => {
      const timers = new HandTimers();
      const { titler } = titlerWith(timers);
      titler.start();

      await titler.stop();
      titler.nudge();

      expect(timers.delays()).toEqual([]);
    });
  });

  describe("through the real sealed reader", () => {
    const fakes: FakeClaude[] = [];

    function fakeReplying(text: string): FakeClaude {
      const lines = loadFixture("auto-memory-disabled").map((line) => {
        if (!line.includes('"type":"result"')) return line;
        const parsed: unknown = JSON.parse(line);
        return JSON.stringify({ ...(parsed as Record<string, unknown>), result: text });
      });
      const fake = makeFakeClaude({ after: lines, exitCode: 0 });
      fakes.push(fake);
      return fake;
    }

    afterEach(() => {
      for (const fake of fakes.splice(0)) fake.cleanup();
    });

    it("should spawn with NO TOOLS and NO MCP, and store what came back", async () => {
      const id = made("How airplanes fly");
      const claude = fakeReplying("How airplanes fly");

      await new SendingTitler({ sendings, log, clock, turnOptions: { claudeBin: claude.bin } }).runOnce();

      const argv = claude.invocations()[0]?.argv ?? [];
      expect(flagValue(argv, "--tools")).toBe("");
      expect(argv).toContain("--strict-mcp-config");
      expect(argv).not.toContain("--mcp-config");
      expect(argv).not.toContain("--resume");
      expect(claude.invocations()[0]?.sawApiKey).toBe(false);
      expect(sendings.get(id)?.title).toBe("How airplanes fly");
    });
  });
});
