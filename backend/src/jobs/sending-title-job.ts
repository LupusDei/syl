import { runReaderTurn, type ReaderInput, type ReaderTurnOptions } from "../harness/reader.js";
import { systemClock, type Clock } from "../services/clock.js";
import { systemTimers, type Timers } from "../services/job-runner.js";
import { SendingStoreError, type SendingStore } from "../services/sending-store.js";
import { cleanTitle, titleRequest } from "../services/sending-title.js";

/**
 * Naming her sendings for the grid, after the fact.
 *
 * "From Syl" shows one tile per sending: the date and a few words saying what
 * it is about. `0038_sending_titles.sql` added the column; this is what fills
 * it. It finds sendings with no title, asks a sealed reader turn for one,
 * cleans the reply, and writes it — or, if the reply is not a title, writes
 * nothing and tries again on a later pass.
 *
 * ## It never touches the act of sending
 *
 * A sending is complete without a title, and stays valid without one forever.
 * So nothing here is on the path of `SendingService.compose`: the composer only
 * NUDGES this (`onComposed`), the nudge only arms a timer, and every failure in
 * here is logged and swallowed. A title that never comes is a tile showing a
 * date alone. A sending that failed because its label did would be the injury
 * `0024` was written to make impossible, wearing a smaller hat.
 *
 * ## Why a reader turn
 *
 * Subscription rails only (constraint 1), and the official binary is what
 * talks to Anthropic (constraint 2) — so the model is reached the one way this
 * codebase reaches it to summarise text, which is `runReaderTurn`: `--tools ""`,
 * no MCP, no memory, never resumed, `ANTHROPIC_API_KEY` stripped and
 * `apiKeySource === "none"` asserted by `runTurn` underneath. Her words are not
 * attacker-written, but they QUOTE things that were — an article she read, a
 * message he pasted — and the reader is the shape that does not need anyone to
 * reason about which. It is also the cheapest turn there is: no soul, no
 * working memory, a few hundred tokens in, a few words out.
 *
 * ## Why not the job runner
 *
 * The runner's catalogue is closed in the contract AND in the database
 * (`JobKind`, `0007_jobs.sql`), and widening it costs every run record: a
 * `CHECK` cannot be altered in place and `runs.job_id` cascades on the
 * rebuild's implicit delete. The general-purpose kind, `maintenance`, is held
 * by the render review, and `ensureRenderReviewJob` finds its row by kind —
 * a second `maintenance` row would be a coin toss over which one it found.
 *
 * So this follows the other reader-turn passes instead — extraction and
 * digestion (`memory/extract.ts`, `memory/digest.ts`) — which also run beside
 * the runner rather than inside it, and for the same reason: they spend no
 * turn on his lane, reach nobody, and answer to no schedule he can see. The
 * runner's guarantees (leases, catch-up, never-drop) are for work with a
 * promise attached. This has none: missing a pass costs a tile its label for
 * ten more minutes.
 *
 * ## Bounded three ways
 *
 * - **A batch per pass** ({@link TITLE_BATCH}), one turn at a time, so the
 *   backlog of a hundred-odd sendings that predate titles drains over a couple
 *   of hours instead of a hundred cold spawns in a row on the one rate-limit
 *   pool he shares with the fleet.
 * - **One pass at a time.** A nudge during a pass marks the pass to be
 *   followed promptly rather than starting a second beside it.
 * - **A few attempts per sending per process** ({@link MAX_ATTEMPTS}). A
 *   sending whose name keeps coming back unusable is set aside until the next
 *   restart, so it cannot sit at the top of a newest-first query spending a
 *   turn every ten minutes forever. Untitled is a valid state; giving up on a
 *   label is not a dropped promise.
 *
 * ## Quiet hours do not apply
 *
 * They bound what may REACH him, never what may run (`CLAUDE.md`). A title is
 * not a notification: it lands on the sync feed as an ordinary update to the
 * sending, and his phone shows it whenever he next looks.
 */

/** How many sendings one pass names, at most. */
export const TITLE_BATCH = 10;

/**
 * How often a pass runs on its own.
 *
 * With {@link TITLE_BATCH}, this is what sets the backfill: 115 untitled
 * sendings at ten a pass is twelve passes, the first a minute after boot and
 * the rest ten minutes apart — about two hours. After that a pass finds
 * nothing, costs one indexed `SELECT`, and spends no turn.
 */
export const TITLE_INTERVAL_MS = 10 * 60_000;

/**
 * How long after boot the first pass waits.
 *
 * Not zero. A boot already starts the runner's catch-up, the keep-warm turn and
 * the render review; a backlog of cold reader spawns landing on top of those is
 * contention for nothing. And a service that is up for less than a minute —
 * every test that boots one — never spawns a titling turn at all.
 */
export const FIRST_PASS_DELAY_MS = 60_000;

/**
 * How soon after a sending is made it gets named.
 *
 * Short enough that the tile has its label by the time he opens the grid from
 * the notification; long enough that the turn does not compete with the
 * compression `compose` has just started.
 */
export const NUDGE_DELAY_MS = 30_000;

/** Attempts per sending per process before it is set aside. */
export const MAX_ATTEMPTS = 3;

/**
 * A titling turn's ceiling. A few words from a few hundred tokens; a turn
 * still going after this is wedged, and the reader kills it.
 */
export const TITLE_TURN_TIMEOUT_MS = 90_000;

/** The reader, substitutable so a test does not spawn. Defaults to {@link runReaderTurn}. */
export type TitleReader = (
  input: ReaderInput,
  options: ReaderTurnOptions,
) => Promise<{ readonly text: string }>;

export interface SendingTitlerOptions {
  readonly sendings: Pick<SendingStore, "untitled" | "setTitle">;
  readonly read?: TitleReader;
  /**
   * The CLI overrides the rest of the service's reader turns get — `claudeBin`
   * and `model` — and nothing else. Narrowed by type, so a `cwd` or a tool
   * surface cannot be handed through here by accident.
   */
  readonly turnOptions?: Pick<ReaderTurnOptions, "claudeBin" | "model">;
  readonly timers?: Timers;
  readonly clock?: Clock;
  readonly batch?: number;
  readonly intervalMs?: number;
  readonly firstPassDelayMs?: number;
  readonly nudgeDelayMs?: number;
  readonly maxAttempts?: number;
  /** Where a pass reports. A failed title is loud here and invisible to him. */
  readonly log?: (line: string, error?: unknown) => void;
}

/** What one pass did. */
export interface TitlePass {
  /** The sendings named this pass, in the order they were named. */
  readonly titled: readonly string[];
  /** Replies that were not a title, and were not stored. */
  readonly refused: number;
  /** Turns that threw — a wedged CLI, a capability refusal, a fence in her words. */
  readonly failed: number;
  /** Whether untitled sendings remain that a later pass will ask about. */
  readonly remaining: boolean;
}

const NOTHING: TitlePass = { titled: [], refused: 0, failed: 0, remaining: false };

export class SendingTitler {
  readonly #sendings: Pick<SendingStore, "untitled" | "setTitle">;
  readonly #read: TitleReader;
  readonly #turnOptions: Pick<ReaderTurnOptions, "claudeBin" | "model">;
  readonly #timers: Timers;
  readonly #clock: Clock;
  readonly #batch: number;
  readonly #intervalMs: number;
  readonly #firstPassDelayMs: number;
  readonly #nudgeDelayMs: number;
  readonly #maxAttempts: number;
  readonly #log: (line: string, error?: unknown) => void;

  /** Failed attempts per sending, this process. Forgotten on restart, on purpose. */
  readonly #attempts = new Map<string, number>();

  #pass: Promise<TitlePass> | null = null;
  #again = false;
  #started = false;
  #stopped = false;
  #handle: unknown = null;
  #dueAt = Number.POSITIVE_INFINITY;

  constructor(options: SendingTitlerOptions) {
    this.#sendings = options.sendings;
    this.#read = options.read ?? runReaderTurn;
    this.#turnOptions = options.turnOptions ?? {};
    this.#timers = options.timers ?? systemTimers;
    this.#clock = options.clock ?? systemClock;
    this.#batch = options.batch ?? TITLE_BATCH;
    this.#intervalMs = options.intervalMs ?? TITLE_INTERVAL_MS;
    this.#firstPassDelayMs = options.firstPassDelayMs ?? FIRST_PASS_DELAY_MS;
    this.#nudgeDelayMs = options.nudgeDelayMs ?? NUDGE_DELAY_MS;
    this.#maxAttempts = options.maxAttempts ?? MAX_ATTEMPTS;
    this.#log =
      options.log ??
      ((line, error) => {
        if (error === undefined) console.error(`[syl] ${line}`);
        else console.error(`[syl] ${line}`, error);
      });
  }

  /** Begin: one pass shortly after boot, then one every interval. */
  start(): void {
    if (this.#started || this.#stopped) return;
    this.#started = true;
    this.#arm(this.#firstPassDelayMs);
  }

  /**
   * A sending was just made — name it soon.
   *
   * Never throws and never runs a turn itself; it only brings the next pass
   * forward. Before `start` (a test that bootstraps without starting) and
   * after `stop`, it does nothing at all.
   */
  nudge(): void {
    if (!this.#started || this.#stopped) return;
    if (this.#pass !== null) {
      // The pass in flight read its batch before this sending existed.
      this.#again = true;
      return;
    }
    this.#arm(this.#nudgeDelayMs);
  }

  /** Arm nothing more, and wait for a pass in flight to finish its turn. */
  async stop(): Promise<void> {
    this.#stopped = true;
    if (this.#handle !== null) this.#timers.clear(this.#handle);
    this.#handle = null;
    if (this.#pass !== null) await this.#pass;
  }

  /**
   * One pass: name up to a batch of untitled sendings, newest first.
   *
   * Never rejects. A pass already in flight is joined rather than doubled, so
   * two callers cannot spend two turns naming one sending.
   */
  runOnce(): Promise<TitlePass> {
    if (this.#pass !== null) return this.#pass;
    const pass = this.#run()
      .catch((error: unknown): TitlePass => {
        this.#log("titling: the pass threw, and was abandoned", error);
        return NOTHING;
      })
      .finally(() => {
        this.#pass = null;
        // A sending made while this pass was running was not in its batch.
        if (this.#again) {
          this.#again = false;
          this.#arm(this.#nudgeDelayMs);
        }
      });
    this.#pass = pass;
    return pass;
  }

  // ------------------------------------------------------------ internals ---

  async #run(): Promise<TitlePass> {
    // Over-fetch by the rows set aside, so a handful of stuck sendings at the
    // top of the list cannot crowd the rest out of every batch.
    const setAside = new Set(
      [...this.#attempts].filter(([, count]) => count >= this.#maxAttempts).map(([id]) => id),
    );
    const candidates = this.#sendings
      .untitled(this.#batch + setAside.size + 1)
      .filter((sending) => !setAside.has(sending.id));
    const batch = candidates.slice(0, this.#batch);
    if (batch.length === 0) return NOTHING;

    const titled: string[] = [];
    let refused = 0;
    let failed = 0;

    for (const sending of batch) {
      if (this.#stopped) break;

      let reply: string;
      try {
        const result = await this.#read(titleRequest(sending), {
          ...this.#turnOptions,
          timeoutMs: TITLE_TURN_TIMEOUT_MS,
        });
        reply = result.text;
      } catch (error) {
        failed += 1;
        this.#missed(sending.id);
        this.#log(`titling: the turn for ${sending.id} failed; it stays untitled for now`, error);
        continue;
      }

      const verdict = cleanTitle(reply);
      if (!verdict.ok) {
        refused += 1;
        this.#missed(sending.id);
        this.#log(
          `titling: refused a reply for ${sending.id} (${verdict.reason}) — ` +
            `it stays untitled for now. Reply began: ${JSON.stringify(reply.slice(0, 120))}`,
        );
        continue;
      }

      try {
        this.#sendings.setTitle(sending.id, verdict.title);
        this.#attempts.delete(sending.id);
        titled.push(sending.id);
      } catch (error) {
        if (error instanceof SendingStoreError && error.kind === "already_titled") {
          // Named by someone else between the read and the write. Their title
          // stands — a title is never rewritten — and that is not a failure.
          continue;
        }
        failed += 1;
        this.#missed(sending.id);
        this.#log(`titling: could not store a title for ${sending.id}`, error);
      }
    }

    // Asked again rather than inferred from the batch: a row refused this pass
    // is still one a later pass will ask about, and one set aside is not.
    const remaining = this.#sendings
      .untitled(this.#batch + setAside.size + batch.length + 1)
      .some((sending) => (this.#attempts.get(sending.id) ?? 0) < this.#maxAttempts);

    this.#log(
      `titling: named ${String(titled.length)} of ${String(batch.length)}` +
        (refused > 0 ? `, refused ${String(refused)}` : "") +
        (failed > 0 ? `, ${String(failed)} failed` : "") +
        (remaining ? "; more remain" : ""),
    );

    return { titled, refused, failed, remaining };
  }

  #missed(id: string): void {
    this.#attempts.set(id, (this.#attempts.get(id) ?? 0) + 1);
  }

  /**
   * Have a pass run `ms` from now — unless one is already due sooner, in which
   * case that one stands. A nudge brings a pass forward; it never pushes one
   * back.
   */
  #arm(ms: number): void {
    if (this.#stopped) return;
    const dueAt = this.#clock() + ms;
    if (this.#handle !== null) {
      if (this.#dueAt <= dueAt) return;
      this.#timers.clear(this.#handle);
    }
    this.#dueAt = dueAt;
    this.#handle = this.#timers.set(() => {
      this.#handle = null;
      this.#dueAt = Number.POSITIVE_INFINITY;
      this.#fire();
    }, ms);
  }

  #fire(): void {
    // `#arm` keeps whichever is sooner, so a nudge that landed during the pass
    // (armed in `runOnce`'s `finally`) is not pushed back by the interval.
    void this.runOnce().then(() => {
      this.#arm(this.#intervalMs);
    });
  }
}
