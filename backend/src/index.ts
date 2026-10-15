import { createServer, type Server } from "node:http";
import { mkdirSync, readFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

import express, {
  Router,
  type ErrorRequestHandler,
  type Express,
  type RequestHandler,
} from "express";

import type { Job, PushEnvironment } from "@syl/shared";

import {
  createNightlyDreamHandler,
  createYieldSignal,
  describeDream,
  ensureNightlyDreamJob,
  type NightDreamer,
} from "./jobs/dream-job.js";
import { LaneContextSizes, recordLaneContext } from "./harness/compaction.js";
import {
  createHeartbeatHandler,
  describeHeartbeat,
  ensureHeartbeatJob,
} from "./jobs/heartbeat-job.js";
import {
  createRenderReviewHandler,
  describeRenderReview,
  ensureRenderReviewJob,
  FIRST_LOOK_MS,
  RENDER_REVIEW_KIND,
} from "./jobs/render-review-job.js";
import {
  createMorningAgendaHandler,
  describeAgenda,
  ensureMorningAgendaJob,
} from "./jobs/agenda-job.js";
import {
  unattendedContributor,
  UNATTENDED_KINDS,
  UNATTENDED_RUN_DEPTH,
} from "./jobs/unattended-contributor.js";
import { createDeliveryRuntime, describeRuntime, type DeliveryRuntime } from "./jobs/runtime.js";
import { SendingTitler } from "./jobs/sending-title-job.js";
import { AdjutantClient } from "./agents/adjutant-client.js";
import { AgentAnswers } from "./agents/answers.js";
import { RepliesSeen } from "./agents/replies-seen.js";
import { loadConfig, type SylConfig } from "./config.js";
import {
  createContentIngestionHandler,
  ensureContentIngestionJob,
  IntakeQueue,
} from "./connections/intake-job.js";
import { createIntakeRouter } from "./connections/intake-route.js";
import { ADMIN_BASE_PATH, createAdminRouter } from "./routes/admin.js";
import { FACE_PAGE_PATH, createFacePageRouter } from "./routes/face-page.js";
import { describeAdmin, inspectAdminBundle } from "./ops/admin-bundle.js";
import { readBuildInfo, selfBuildStampPath } from "./ops/build-info.js";
import { MemoryGraft } from "./connections/graft.js";
import { ArticleIntake } from "./connections/intake.js";
import { IntakeStore } from "./connections/intake-store.js";
import { anyAuthenticatedDevice, requireBearerToken } from "./middleware/auth.js";
import { logRequests } from "./middleware/request-log.js";
import { createAttachmentRouter, UPLOAD_BODY_LIMIT_BYTES } from "./routes/attachments.js";
import { createAuthRouter } from "./routes/auth.js";
import { createConversationRouter } from "./routes/conversations.js";
import { createDeliveryRouter } from "./routes/deliveries.js";
import { createDeviceRouter } from "./routes/devices.js";
import { ApiFailure, sendFailure } from "./routes/envelope.js";
import {
  assertPushEnvironment,
  assessPushEnvironment,
  describePushEnvironment,
  pushEnvironmentProbe,
  type PushEnvironmentAssertion,
} from "./ops/apns-environment.js";
import { assertContainer, describeContainer } from "./ops/container.js";
import { createLogger, toolArgumentsForLog, type Logger } from "./ops/logging.js";
import { assessPower, describePower } from "./ops/power.js";
import { installShutdownHandlers } from "./ops/shutdown.js";
import { tailnetCertProbe } from "./ops/tailnet-cert.js";
import { RenderService } from "./render/render-service.js";
import { downsampleHealth } from "./health/downsample.js";
import { HealthReview } from "./health/review.js";
import { HealthCharacteristics } from "./health/characteristics.js";
import { HealthSamples } from "./health/samples.js";
import { RenderVerdicts } from "./render/verdicts.js";
import { SelfDescription } from "./render/description.js";
import { Wardrobe } from "./render/wardrobe.js";
import { RunwayClient } from "./render/runway.js";
import { ensureOpening, ensureReference, studioAt, studioRootFrom } from "./render/studio.js";
import { createGoalRouter } from "./routes/goals.js";
import { createHealthRouter, databaseProbe, type HealthProbe } from "./routes/health.js";
import { createJobRouter } from "./routes/jobs.js";
import { createLogRouter } from "./routes/logs.js";
import { createMemoryRouter, type MemoryViews } from "./routes/memory.js";
import { createReminderRouter } from "./routes/reminders.js";
// His body, as opposed to the service's. Two files share the `/health` prefix and
// nothing else: `routes/health.ts` is LIVENESS, the one unauthenticated route in
// the contract. See the header of `routes/health-data.ts`.
import { createHealthDataRouter } from "./routes/health-data.js";
import { createFaceRuntime, type FaceRuntime } from "./face/face-runtime.js";
import { createRunwayFaceTransport } from "./face/rpc-transport.js";
import { createFaceRouter } from "./routes/face.js";
import { createRenderRouter } from "./routes/renders.js";
import { EpisodeService, type StartEpisodeInput, type StartEpisodeResult } from "./episodes/episode-service.js";
import { dataUriOf, loadEpisodeAssets } from "./episodes/assets.js";
import { mediaRunner } from "./episodes/media.js";
import { createSendingRouter } from "./routes/sendings.js";
import { createSyncRouter } from "./routes/sync.js";
import { createTellingRouter } from "./routes/tellings.js";
import { createTodoRouter } from "./routes/todos.js";
import {
  fileSessionStore,
  LANES,
  LANES_WITH_HANDS,
  memorySessionStore,
  SylAgent,
  type Lane,
} from "./harness/agent.js";
import { createLaneWarmer } from "./harness/keep-warm.js";
import type { WarmStatus } from "./harness/persistent-session.js";
import { type TurnOptions, type TurnRunner } from "./harness/session.js";
import type { Contributor } from "./harness/turn-context.js";
import { WarmLanes } from "./harness/warm-lanes.js";
import {
  mcpToolName,
  toolConfigPath,
  writeToolConfig,
  writeTurnMessage,
} from "./tools/config.js";
import { advertisedToolNames } from "./tools/server.js";
import { autoMemoryOff } from "./memory/auto-memory.js";
import { DreamJudge } from "./memory/dream/judge.js";
import { DreamLog } from "./memory/dream/log.js";
import { DreamSweep } from "./memory/dream/sweep.js";
import { ConversationDigester, DigestionStore } from "./memory/digest-apply.js";
import { ConversationExtractor, ExtractionStore } from "./memory/extract-apply.js";
import { MemoryGraph } from "./memory/graph.js";
import { HerOwnMemory } from "./memory/remember.js";
import { ENTITY_NODE_KINDS } from "./memory/schema.js";
import { WorkingMemory } from "./memory/working.js";
import { MemoryMetrics } from "./memory/metrics.js";
import { EdgeWeights } from "./memory/weights.js";
import { withMemoryIndex } from "./memory/index-guarantee.js";
import { apnsCredentialsFromEnv } from "./services/apns-service.js";
import { ensureAgentKey, type AgentCredential } from "./services/agent-key.js";
import { ApiKeyService } from "./services/api-key-service.js";
import { AttachmentStore } from "./services/attachment-store.js";
import { systemClock, type Clock } from "./services/clock.js";
import { ConversationService } from "./services/conversation-service.js";
import { IN_MEMORY, openDatabase, type SylDatabase } from "./services/database.js";
import type { Timers } from "./services/job-runner.js";
import { DeviceTokenService } from "./services/device-token-service.js";
import { GoalService } from "./services/goal-service.js";
import { IdempotencyStore } from "./services/idempotency.js";
import { JobStore } from "./services/job-store.js";
import { MemoryRuntime } from "./services/memory-runtime.js";
import { MessageStore } from "./services/message-store.js";
import { Outbox } from "./services/outbox.js";
import { PresenceService } from "./services/presence.js";
import { ReminderService } from "./services/reminder-service.js";
import { SendingService } from "./services/sending-service.js";
import { TellingService } from "./services/telling-service.js";
import { RenderWatchStore } from "./services/render-watch-store.js";
import { SendingStore } from "./services/sending-store.js";
import { SyncService, type SyncResolvers } from "./services/sync-service.js";
import { TodoService } from "./services/todo-service.js";
import { SylSocketServer, WS_PATH } from "./services/ws-server.js";

/**
 * The Syl HTTP service.
 *
 * `createApp` and `startServer` are separate on purpose: the app is a pure
 * function of its configuration and dependencies and can be driven over a
 * socket in tests without any process-level state, and the listening server is
 * the only thing that has to be torn down.
 *
 * Everything is mounted under `/api/v1`, which is the base path in
 * `shared/openapi.yaml`. Two clients are being written against that spec right
 * now; serving the same routes one path segment away would be a silent
 * incompatibility that only appears at integration time.
 */

/**
 * JSON bodies larger than this are refused.
 *
 * This used to say "Syl exchanges text, not uploads", and for every route but
 * one it still does. `POST /attachments` is the exception and it is mounted
 * with its own, larger parser at its own path — see `createApp`. Keeping the
 * general limit at one megabyte is the point: an upload surface that widened
 * the ceiling for `POST /reminders` at the same time would be a surface that
 * had quietly changed what every other endpoint accepts.
 */
const MAX_BODY_BYTES = "1mb";

/** The contract's base path. Not configurable — it is part of the contract. */
export const API_BASE_PATH = "/api/v1";

/**
 * What this process was built from, read once when the module loads.
 *
 * Module scope rather than per-app, because it describes the *artifact* and
 * cannot change while the process lives. Reading it per request would mean
 * asking the working tree instead of the build, which is precisely the mistake
 * the stamp exists to make impossible. `null` under `tsx` and in every test —
 * that is what "not a build" correctly looks like.
 */
const SELF_BUILD = readBuildInfo(selfBuildStampPath(), {
  onWarn: (message) => {
    console.warn(`[syl] ${message}`);
  },
});

/**
 * Pull a client-error status off a thrown value.
 *
 * `express.json()` rejects a malformed body by throwing an error carrying
 * `status: 400`, and refuses an oversized one with `413`. Anything without a
 * 4xx status is our bug, not the caller's.
 *
 * @returns the status, or `null` if this was not the client's fault.
 */
export function clientErrorStatus(error: unknown): number | null {
  if (typeof error !== "object" || error === null) return null;
  // Safe assertion: guarded by the `in` check, and the value is re-tested.
  const candidate = ("status" in error ? error.status : undefined) as unknown;
  if (typeof candidate === "number" && candidate >= 400 && candidate < 500) {
    return candidate;
  }
  return null;
}

/**
 * Turn anything thrown into a failure with a place in the contract.
 *
 * Every response body Syl emits is one of the contract's two envelopes,
 * including the ones Express would otherwise render itself. A client that
 * cannot parse one of the two is entitled to conclude it is not talking to Syl
 * at all — which is only a useful conclusion if it is true.
 */
export function toFailure(error: unknown): ApiFailure {
  if (error instanceof ApiFailure) return error;

  const status = clientErrorStatus(error);
  if (status === null) return new ApiFailure("INTERNAL", "The service failed to handle that request.");
  if (status === 413) {
    return new ApiFailure("VALIDATION_FAILED", "That request body is larger than this service accepts.");
  }
  return new ApiFailure("VALIDATION_FAILED", "That request could not be parsed.");
}

/**
 * What the terminal 404 says, as a constant.
 *
 * This is a **discriminator**, not a message. Every mounted route answers
 * *something* — a typed refusal, an authentication failure, a page — and only
 * an unmounted path falls all the way through to here. That makes this exact
 * string the one reliable way to ask "is this path routed at all?" over HTTP,
 * which is what `contract-conformance.test.ts` walks the whole contract
 * asking. Exported so the guard matches the service's own value rather than a
 * copy of its prose: a test that asserts on a string it also authored proves
 * nothing about the service (`syl-c1m`).
 */
export const NO_ROUTE_MESSAGE = "No route on this service matches that request.";

/** Anything unmatched is a contract 404, not an HTML page. */
export const notFound: RequestHandler = (_request, response) => {
  sendFailure(response, new ApiFailure("NOT_FOUND", NO_ROUTE_MESSAGE));
};

/**
 * Terminal error handler.
 *
 * Express's default renders a stack trace outside production. Syl's responses
 * go to a phone and to logs the Commander reads, so the body is always a code
 * and never internals; the detail goes to stderr where it belongs.
 */
export const onError: ErrorRequestHandler = (error, _request, response, _next) => {
  const failure = toFailure(error);
  if (failure.code === "INTERNAL") {
    console.error("[syl] unhandled request error", error);
  }
  sendFailure(response, failure);
};

/**
 * What `createApp` needs that configuration cannot supply.
 *
 * Every field here is destructured in full by `createApp`. That is not a
 * style choice: `noUnusedLocals` is on, so a dependency declared here and
 * never handed to a router is a **compile error** rather than something a
 * reader has to notice. Three separate seams in this service were "constructed
 * and connected to nothing" at once (`syl-1o7`, `syl-c5q`, and idempotency
 * reaching three routers of five); a convention that bootstrap should wire
 * everything is what allowed all three, so this is a rule the compiler holds.
 */
export interface AppDependencies {
  /** Bearer tokens. Required: an app with no auth is not a thing Syl ships. */
  readonly keys: ApiKeyService;
  /** Conversation history, for reading it. */
  readonly messages: MessageStore;
  /**
   * Conversation history, for writing to it — and the only path by which Syl
   * ever says anything. See `services/conversation-service.ts`.
   */
  readonly chat: ConversationService;
  /** Registered push targets. */
  readonly devices: DeviceTokenService;
  /** The delivery outbox — where the never-drop guarantee lives. */
  readonly outbox: Outbox;
  /** Reminders, and the deferral invariant. */
  readonly reminders: ReminderService;
  /** To-dos: what *he* must do, as opposed to what Syl must do. */
  readonly todos: TodoService;
  /** Goals, and the tree they self-nest into. */
  readonly goals: GoalService;
  /** The change feed a device that has been offline catches up from. */
  readonly sync: SyncService;
  /** Scheduled work, its runs, and the lateness of each. */
  readonly jobs: JobStore;
  /** The ledger that makes every write safe to retry. */
  readonly idempotency: IdempotencyStore;
  /** Article intake: submission, and the resumable ladder behind it. */
  readonly intake: ArticleIntake;
  /**
   * The memory graph, the weight law, the derived panel and the dream log.
   *
   * One field rather than four, because they are one surface: the admin's
   * memory viewer reads all four and writes through two of them, and splitting
   * them here would put four names in `createApp`'s destructure for one
   * feature. See `routes/memory.ts`.
   */
  readonly memory: MemoryViews;
  /**
   * Images and video: the bytes on disk and the rows that describe them.
   *
   * Also handed to `MessageStore`, which is what makes `Message.attachments`
   * anything other than an empty array. Two references to one object rather
   * than two stores over one table — the row-to-wire mapping lives in exactly
   * one file.
   */
  readonly attachments: AttachmentStore;
  /**
   * Her renders of herself, and the ledger of what they cost.
   *
   * Not a store: the records live in the toolkit checkout beside the videos
   * they describe, because `assets/*.mp4` is gitignored here for a reason and a
   * sidecar that is not beside its video is a sidecar somebody moves the video
   * away from. A machine with no `RUNWAYML_API_SECRET` still gets one of these
   * — it refuses with a sentence rather than being absent, which is the same
   * decision `ToolContext.fleet` makes about a missing Adjutant.
   */
  readonly renders: RenderService;
  /**
   * What she made of a render after looking at it (`syl-b0i`).
   *
   * Beside the memory graph rather than in it, on the Commander's ruling: these
   * are verdicts on her own face, not facts about his life, and the exercise
   * ends once she settles on a likeness.
   */
  readonly renderVerdicts: RenderVerdicts;
  /**
   * Her live face: the broker, the ceiling, the ledger, the reaper and the
   * `ask_syl` gate, assembled (`face/face-runtime.ts`).
   *
   * One field rather than five because the parts are deliberately unaware of
   * each other and this is the only place that has to know all of them.
   */
  /**
   * The episode engine (`syl-8tts`): many scenes in her voice, heard and
   * assembled into one render. Optional, so every caller that builds an app
   * without it (most tests) still mounts; absent means the route refuses.
   */
  readonly episodes?: {
    start: (input: StartEpisodeInput) => StartEpisodeResult;
    guide: () => string;
  };
  readonly face: FaceRuntime;
  /**
   * His health observations. Deliberately NOT reachable from the memory graph —
   * there is no path, by construction. See `0032_health_observations.sql`.
   */
  readonly health: HealthSamples;
  /**
   * His date of birth, his sex and his height — `syl-8ys9.4`.
   *
   * Beside `health` rather than inside it, because they are not measurements
   * and must never acquire the things a measurement has: a fabricated
   * `startedAt`, a watermark, a baseline computed from one row. They reach the
   * memory graph through `remember()` and they cannot reach `health_samples` —
   * this object holds no sample store, which is the enforcement.
   */
  readonly characteristics: HealthCharacteristics;
  /**
   * Every face she has adopted and every opening she can choose (`syl-ate`).
   *
   * In her home beside the pictures rather than in the database, because the
   * file that must be right is the one next to the thing it describes — the
   * same argument the sidecars are built on — and because her home travels as a
   * unit. See `render/wardrobe.ts`.
   */
  readonly wardrobe: Wardrobe;
  /**
   * The sentence every render of her opens with, as a thing she writes
   * (`syl-hll6`).
   *
   * Beside the wardrobe and in her home for the same reasons, and separate from
   * it because the two answer different questions — *which picture is her
   * likeness*, and *what the words say*. See `render/description.ts`.
   */
  readonly description: SelfDescription;
  /**
   * The things she chose to give him: her words, and the video of her saying
   * them.
   *
   * Two objects rather than one, and the split is the feature. `sendings` is
   * the store every read goes through; `composer` is the only thing that can
   * make one, and it delivers the words before it looks at a render. Handing a
   * route the store alone makes it structurally unable to compose, which is
   * what keeps the ordering out of reach of a future caller.
   */
  readonly sendings: SendingStore;
  readonly composer: SendingService;
  /**
   * Her unprompted voice with nothing attached to it — `syl-0x1h`.
   *
   * The same delivery `composer` uses, minus the video leg: `SendingService`
   * builds one of these internally and composes through it, so a sending and a
   * telling reach his conversation and his phone by one code path. This one is
   * on `AppDeps` because `POST /tellings` needs it directly.
   */
  readonly teller: TellingService;
  /**
   * The promises to come back and look at a render she started.
   *
   * On `AppDeps` rather than kept inside the boot function because the render
   * review job reads it, and because a promise nobody can enumerate is a
   * promise nobody can tell was dropped.
   */
  readonly renderWatches: RenderWatchStore;
  /** Extra health probes. The billing check is always present. */
  readonly probes?: readonly HealthProbe[];
  /**
   * The clock every store in this app was built on. Omit for the real one.
   *
   * It reaches exactly one route, and that route is the reason it is here:
   * `GET /health` reports `now`, and `now` was `systemClock` no matter what the
   * rest of the service was running on. A frozen store beside a live health
   * endpoint is two clocks in one process, and `syl-009` made that visible
   * rather than merely untidy — the tool server has no clock of its own and
   * asks Syl what time it is, so "the service's now" became a load-bearing
   * answer instead of a line on a status page.
   */
  readonly clock?: Clock;
  /**
   * Where one line per request goes. Omit and the service serves requests
   * without writing down that it did.
   *
   * **Optional because a unit test must not write into the file the running
   * service writes into**, not because the live service may go without: `main`
   * builds the logger, `startSyl` hands it here, and the one line in
   * `createApp` that mounts `logRequests` is the whole wiring.
   *
   * It exists because of the three days in August 2026 when the Commander's
   * to-do completions stopped arriving and this service could say *nothing* —
   * not that they had arrived and failed, not that they had never come. The
   * log's silence meant both. See `middleware/request-log.ts` for what a line
   * may carry, which is deliberately much less than what one could.
   */
  readonly log?: Logger;
}

/**
 * Everything `bootstrap` constructs: the app's dependencies, plus the ones only
 * the live socket has a use for.
 *
 * Split from {@link AppDependencies} so the exhaustive destructure in
 * `createApp` stays exhaustive. `presence` has no HTTP surface — it exists to
 * put frames on the WebSocket — so listing it there would force `createApp` to
 * name a dependency it cannot use, which would defeat the check.
 */
export interface ServiceDependencies extends AppDependencies {
  /**
   * Syl's character, derived from facts the service already owns.
   *
   * Constructed here rather than inside `startServer` because it is state: it
   * holds `since`, the affect window and the delighted-once-a-day interval,
   * and a socket server that restarts must not reset what Syl was doing.
   */
  readonly presence: PresenceService;
  /**
   * Which intake source is advanced next.
   *
   * Not an HTTP concern — it is the `content_ingestion` job's work list, and
   * the route only ever puts things into it via `intake.submit`.
   */
  readonly intakeQueue: IntakeQueue;
  /**
   * The half of memory that needs `vec0` and a model: the store, the retriever,
   * the semantic proposer — plus the supersession ledger, which needs neither.
   *
   * Not an HTTP concern today. It exists here because `syl-63n` was a whole
   * epic with no call site: the tables migrated, the triggers fired, and
   * nothing ever wrote a node. See `services/memory-runtime.ts` for why the
   * searchable half is built lazily and this one is not simply four more lines
   * beside `MemoryViews`.
   */
  readonly memoryRuntime: MemoryRuntime;
}

/** Build the Express application. */
export function createApp(config: SylConfig, deps: AppDependencies): Express {
  // Destructured in full, and reached through the names below rather than
  // through `deps.` — see the note on `AppDependencies`. Removing a use here
  // without removing the field does not compile.
  const {
    keys,
    messages,
    chat,
    devices,
    outbox,
    reminders,
    todos,
    goals,
    sync,
    jobs,
    idempotency,
    intake,
    memory,
    attachments,
    renders,
    renderVerdicts,
    episodes,
    face,
    health,
    characteristics,
    wardrobe,
    description,
    sendings,
    composer,
    teller,
    probes,
    clock,
    log,
  } = deps;
  const app = express();

  // Nothing gains from telling the world which framework to look up CVEs for.
  app.disable("x-powered-by");

  // FIRST, ahead of the body parsers and every route, so that it sees the
  // requests those refuse: a malformed body is a 400 and an oversized one a
  // 413, both raised by `express.json()` below, and a log mounted after it
  // would show a phone sending something this build cannot parse as a phone
  // that never called. It also sees the terminal 404, which is the line that
  // answers "his device is calling a path this build does not serve".
  //
  // `/health` is named here rather than inside the middleware because it is a
  // contract path and that module must not know the contract. It drops to
  // `debug` — the watchdog polls it every thirty seconds forever, and a log
  // that is 95% liveness is a log nobody reads.
  if (log !== undefined) {
    app.use(logRequests({ log, quiet: [`${API_BASE_PATH}/health`] }));
  }
  // The upload path, and only the upload path, accepts more than text. Mounted
  // FIRST and scoped to its own prefix: body-parser marks a request it has
  // already read, so the general parser below sees this one as done and never
  // applies its own smaller limit. Written as two visible lines in bootstrap
  // rather than as a condition inside one parser, because "which routes may
  // receive thirteen megabytes" is a question worth answering by reading the
  // mount order.
  app.use(`${API_BASE_PATH}/attachments`, express.json({ limit: UPLOAD_BODY_LIMIT_BYTES }));
  app.use(express.json({ limit: MAX_BODY_BYTES }));

  // One authenticated chokepoint for the whole contract, and the agent
  // confinement rides inside it — see `middleware/auth.ts`. The base path is
  // passed rather than imported because that module cannot import this one.
  const authenticate = requireBearerToken({ keys, basePath: API_BASE_PATH });

  // Mounted onto one router so the base path appears exactly once, and so a
  // route added later cannot land outside it by forgetting the prefix.
  const api = Router();
  // `build` is read once, here, from the stamp inside the `dist/` this process
  // was loaded from. Never from git at request time: the running service must
  // report what it was BUILT FROM, and the working tree is a different — and
  // in the stale-build case, contradictory — question.
  api.use(
    createHealthRouter({
      config,
      ...(probes === undefined ? {} : { probes }),
      // The service's own clock, so `now` is the instant the stores are
      // stamping rows with rather than whatever the wall says. Her tool server
      // is a separate process and reads its clock from here — see
      // `tools/server.ts` — so a second clock in this process is a reminder
      // scheduled against a different "now" than the one it will fire on.
      ...(clock === undefined ? {} : { clock }),
      build: SELF_BUILD,
      turnsInFlight: () => chat.pending,
    }),
  );
  // Every write router takes `idempotency`. `syl-ux1` — `POST /auth/pair` and
  // `POST /conversations/{id}/messages` were the two that did not, and a lost
  // response to the first consumed the pairing code and left the device
  // permanently unpairable.
  api.use(createAuthRouter({ keys, idempotency, authenticate }));
  api.use(createConversationRouter({ messages, chat, idempotency, authenticate }));
  // Mounted before the routes that reference an attachment id, though nothing
  // depends on that ordering: both live under distinct prefixes.
  api.use(createAttachmentRouter({ attachments, idempotency, authenticate }));
  api.use(createDeviceRouter({ devices, idempotency, authenticate }));
  api.use(createDeliveryRouter({ outbox, reminders, idempotency, authenticate }));
  api.use(createReminderRouter({ reminders, idempotency, authenticate }));
  api.use(createTodoRouter({ todos, idempotency, authenticate }));
  api.use(createGoalRouter({ goals, idempotency, authenticate }));
  // Her own face. On `AGENT_SURFACE` deliberately — see `middleware/auth.ts`
  // for the argument, which is that this is the first surface she reaches for
  // herself rather than for him, and that it reaches nothing of his.
  api.use(
    createRenderRouter({
      renders,
      idempotency,
      authenticate,
      verdicts: renderVerdicts,
      wardrobe,
      description,
      ...(episodes === undefined ? {} : { episodes }),
    }),
  );
  // Her live face. NOT on `AGENT_SURFACE`, and that absence is the guard: a
  // face costs about $0.20 a minute, so an assistant able to open one can spend
  // his money unprompted. `confineAgent` refuses her key here by default and
  // keeps refusing it until somebody adds an entry on purpose.
  api.use(
    createFaceRouter({
      broker: face.broker,
      sessions: face.sessions,
      guard: face.guard,
      ingress: face.ingress,
      // What the page drawing her says became of it (`0037`).
      reports: face.reports,
      idempotency,
      authenticate,
      attachRpc: (input) => face.transport.attach(input),
      // The runtime's own sink, so the attach line lands beside every other
      // face line rather than on stdout. See `FaceRuntime.log`.
      log: face.log,
    }),
  );
  // His body, as opposed to the service's. Auth is mounted on the three data
  // routes BY NAME inside this router, never on the `/health` prefix, so a
  // bearer check can never land in front of liveness.
  api.use(
    createHealthDataRouter({
      health,
      // The three that are facts, on their own seam. See `AppDependencies`.
      characteristics,
      idempotency,
      authenticate,
      // The SAME clock every store above was built on. A second one here is two
      // clocks in one process, which syl-009 already made visible once.
      clock: deps.clock ?? systemClock,
      tz: config.quietHours.tz,
    }),
  );
  // What she has already given him. Unlike `/renders` this is his surface, so
  // it takes an ordinary `device` token.
  api.use(createSendingRouter({ sendings, composer, idempotency, authenticate }));
  // The same reach with no render on it. `messages` is here for the read-back,
  // not for a read route: there is no `GET /tellings`, deliberately — see
  // `routes/tellings.ts`.
  api.use(createTellingRouter({ teller, messages, idempotency, authenticate }));
  // Read-only, so no idempotency ledger: there is nothing here to run twice.
  api.use(createSyncRouter({ sync, authenticate }));
  api.use(createJobRouter({ jobs, authenticate }));
  // The one route in the contract that a paired phone may not call. Both
  // middlewares are named here rather than hidden inside the router, so the
  // service's own bootstrap shows that the log is gated and by what. See
  // `routes/logs.ts` for why this surface is different from every other read.
  api.use(
    createLogRouter({
      logDirectory: config.logDirectory,
      authenticate,
      requireAdmin: anyAuthenticatedDevice,
    }),
  );
  // The graph, the sky the phone draws from it, and the surface that corrects
  // it. **Authenticated, and nothing further** — the Commander's ruling of
  // 2026-08-10 removed the second key from this surface, because the view he
  // asked for specifically, so he could judge the inferred engine, was one he
  // could not open from the device he actually carries. Both middlewares named
  // here rather than hidden inside the router, so the bootstrap shows what is
  // required and by what. See `routes/memory.ts` for the full argument and for
  // what the old one was.
  api.use(
    createMemoryRouter({
      memory,
      idempotency,
      authenticate,
      authorize: anyAuthenticatedDevice,
    }),
  );
  // The service's clock, not the router's default. The reading ceiling is
  // counted over a rolling window, so a test that holds time still has to be
  // able to hold this still too.
  api.use(
    createIntakeRouter({
      intake,
      idempotency,
      authenticate,
      ...(clock === undefined ? {} : { clock }),
    }),
  );

  app.use(API_BASE_PATH, api);

  // The admin, AFTER the contract and scoped to its own prefix. Static serving
  // is strictly additive: the SPA's history fallback lives inside this router,
  // so Express cannot dispatch to it for a URL outside `/admin` — which is what
  // stops a catch-all answering `/api/v1/anything` with an HTML page. See
  // `routes/admin.ts`, and the ordering cases in `tests/unit/admin.test.ts`.
  app.use(ADMIN_BASE_PATH, createAdminRouter({ root: config.adminDir }));

  // The page her live face is drawn on, on the same terms and for the same
  // reasons: after the contract, scoped to its own prefix, and unauthenticated
  // because the document holds nothing. The `WKWebView` that opens it has no
  // device token by design — see `routes/face-page.ts`.
  app.use(FACE_PAGE_PATH, createFacePageRouter());

  app.use(notFound);
  app.use(onError);

  return app;
}

/** A listening service: HTTP and the WebSocket that shares its port. */
export interface RunningService {
  readonly server: Server;
  readonly sockets: SylSocketServer;
  /** Stop both, and stop the character's timer. */
  close(): Promise<void>;
}

/**
 * The port a listener actually got.
 *
 * Asked of the socket rather than read from the configuration, because the
 * configuration says `0` for every test — "give me whatever is free" — and the
 * answer is the kernel's. Her hands are declared against this number, so
 * reading the wrong one is a tool server that connects to nothing.
 */
function portOf(service: RunningService): number {
  const address = service.server.address();
  if (address === null || typeof address === "string") {
    throw new Error(
      "The service is listening on something that is not a TCP port, so Syl's own API has no " +
        "address to be reached at and her tools cannot be declared.",
    );
  }
  return address.port;
}

/**
 * Start listening.
 *
 * Resolves only once the socket is accepting connections, and rejects instead
 * of hanging if the port is taken — a promise that settles either way is what
 * makes this safe to `await` in a test.
 *
 * The WebSocket shares the HTTP server rather than binding a second port. Same
 * origin, same bearer token, one thing to expose over the tunnel.
 */
export async function startServer(
  config: SylConfig,
  deps: ServiceDependencies,
): Promise<RunningService> {
  // `presence` named, everything else forwarded. A field added to
  // `ServiceDependencies` and not named here lands in `createApp`, which
  // destructures exhaustively and will not compile without a use for it.
  const { presence, ...app } = deps;

  const server = createServer(createApp(config, app));
  const sockets = new SylSocketServer({
    server,
    keys: app.keys,
    chat: app.chat,
    // The socket tells presence that somebody arrived...
    presence,
  });
  // ...and presence tells the socket what to say about it. Two directions, one
  // join, made here because this is the first moment both halves exist. Every
  // presence frame the Commander will ever see passes through these two lines;
  // without them both components work perfectly and no frame is ever sent
  // (`syl-c5q`).
  presence.setSink((frame) => {
    sockets.announcePresence(frame);
  });
  // The conversation service needs no line here: `SylSocketServer` subscribes
  // to it in its own constructor, because that direction has exactly one
  // possible publisher and a join nobody has to remember is a join that cannot
  // be forgotten. See the note there.

  await new Promise<void>((resolve, reject) => {
    server.once("error", reject);
    server.listen(config.port, config.host, () => {
      server.removeListener("error", reject);
      resolve();
    });
  });

  return {
    server,
    sockets,
    close: async () => {
      // The sink goes first. `sockets.close()` drops every client, which is a
      // presence change, and settling it into a socket server that is halfway
      // through closing is not a frame anybody wants.
      presence.setSink(null);
      presence.close();
      // Before the socket closes, not after: a turn that is one second from
      // finishing should still reach the clients that are still attached. The
      // drain is bounded well under launchd's twenty-second kill clock, and
      // `sockets.close()` is what unsubscribes it afterwards.
      await app.chat.close();
      await sockets.close();
      await new Promise<void>((resolve, reject) => {
        server.close((error) => (error ? reject(error) : resolve()));
      });
    },
  };
}

/**
 * The lines to print once the service is up.
 *
 * Separated from `main` so the two pieces of judgement in the bootstrap — that
 * a stray credential variable deserves a loud warning, and that a service with
 * no paired device must say how to pair one — are things tests can hold onto
 * rather than things only a human reading a terminal would notice were
 * missing.
 */
export function describeStartup(
  config: SylConfig,
  options: { readonly pairingCode?: string } = {},
): readonly string[] {
  const lines = [
    `[syl] v${config.version} listening on http://${config.host}:${config.port}${API_BASE_PATH} (${config.nodeEnv})`,
    `[syl] websocket on ws://${config.host}:${config.port}${WS_PATH}`,
    // The credential source, on the startup line, always — not only when it is
    // wrong. It is the one invariant that costs real money if it quietly stops
    // being true, and "it says none every morning" is a thing a person notices
    // stopping. A warning that only appears on failure is a warning nobody has
    // ever seen and therefore does not miss.
    `[syl] credentials: ${config.credentialSource} ` +
      `(${config.subscriptionRails ? "claude.ai subscription" : "METERED API"})`,
  ];

  if (!config.subscriptionRails) {
    lines.push(
      `[syl] WARNING: ${config.credentialSource} is set in this environment. ` +
        `The harness strips it before spawning claude, but anything that reaches ` +
        `the CLI another way will bill the metered API instead of the subscription.`,
    );
  }

  // Stated on every boot rather than only when it is on, for the same reason
  // the credential source is: "she cannot reach anyone" is a fact about what
  // she can do today, and a line that only appears in one of the two states is
  // a line nobody reads as an answer.
  lines.push(
    config.adjutant === null
      ? "[syl] fleet: off. She cannot reach other agents. Set SYL_ADJUTANT_URL to change that."
      : `[syl] fleet: ${config.adjutant.baseUrl} as "${config.adjutant.agentId}" — ` +
          `never as the Commander.`,
  );

  if (options.pairingCode !== undefined) {
    lines.push(
      `[syl] No device is paired. Pairing code: ${options.pairingCode} ` +
        `(POST ${API_BASE_PATH}/auth/pair). It expires shortly and is consumed on use.`,
    );
  } else {
    // The line that matters on every boot *after* the first. A code is printed
    // only while nothing is paired, which used to leave no way at all to pair a
    // second device or re-pair a reinstalled one — the service had already
    // decided not to offer a code and nothing could ask it for another.
    lines.push("[syl] To pair another device, run `npm run pair` on this machine.");
  }

  return lines;
}

/**
 * Whether this machine still needs to be told how to pair a phone.
 *
 * The question is **"is a DEVICE paired"**, not "is any key live", and the
 * difference became load-bearing the moment the service started minting its own
 * `agent` credential at boot. The old spelling — every key in the table is
 * revoked — was correct while every key was a phone. With Syl's own key present
 * from the first boot, a brand-new machine would have concluded that something
 * was already paired, printed no code, and left the Commander looking at a
 * service he had no way into. Nothing would have failed; there would simply
 * have been no line.
 *
 * Exported so that is a test rather than a line in a startup function nobody
 * can call.
 */
export function needsPairingCode(keys: ApiKeyService): boolean {
  return keys.liveKeysWithScope("device").length === 0;
}

/**
 * The repo root, from `backend/src/index.ts`.
 *
 * `SOUL.md`, `.mcp.json` and `.syl/` live at the root of the monorepo rather
 * than inside the backend workspace, and `npm run ping` reaches them the same
 * way.
 */
const REPO_ROOT = join(dirname(fileURLToPath(import.meta.url)), "..", "..");

/**
 * Syl's standing orders, appended to the system prompt on every turn.
 *
 * Optional by design: a service with no `SOUL.md` is a service with a
 * characterless assistant, which is a degraded Syl rather than a broken one.
 * Refusing to start over a missing markdown file would be the wrong trade.
 */
export function readSoul(root: string = REPO_ROOT): string | undefined {
  try {
    const soul = readFileSync(join(root, "SOUL.md"), "utf8").trim();
    return soul === "" ? undefined : soul;
  } catch {
    return undefined;
  }
}

/**
 * Where each lane's Claude Code session id lives between turns.
 *
 * Beside the operational store, so a deployment that points `SYL_DB_PATH` at a
 * backed-up directory gets its conversational continuity backed up with it. An
 * in-memory database is a test, and a test that wrote session files into the
 * repo would leak state between runs.
 */
/**
 * The directory Syl takes her turns in.
 *
 * Deliberately NOT the source tree. Claude Code reads the working directory it
 * is given — project instructions, SessionStart hooks, memories — so launching
 * her turns from the repository handed her an engineering brief and a beads
 * workflow on top of her own soul, and she reported herself accordingly.
 *
 * Derived from the database path so it follows `SYL_DB_PATH` rather than being
 * a second thing to configure, and created if absent because a cwd that does
 * not exist fails the spawn rather than falling back.
 *
 * In-memory (tests) keeps the process cwd: a temp home would leave directories
 * behind and the tests do not spawn a real CLI anyway.
 */
export function sylHome(config: SylConfig): string | undefined {
  if (config.databasePath === IN_MEMORY) return undefined;
  const home = dirname(config.databasePath);
  mkdirSync(home, { recursive: true });
  return home;
}

export function sessionStoreFor(config: SylConfig): ReturnType<typeof memorySessionStore> {
  if (config.databasePath === IN_MEMORY) return memorySessionStore();
  return fileSessionStore(join(dirname(config.databasePath), "sessions"));
}

/** What `bootstrap` may be told that the configuration cannot say. */
export interface BootstrapOptions {
  /**
   * Where a turn's life gets written down.
   *
   * Omitted, the service was a BLACK BOX: it logged startup and failures and
   * nothing in between. The Commander asked her a question from his phone,
   * watched the logs, and saw no message arrive, no turn begin, and no tool
   * run — because none of that was ever written. `ConversationService` took an
   * optional `log` and `bootstrap` never passed one.
   *
   * An assistant that acts on your machine with a pre-authorised session is
   * exactly the thing you must be able to watch. "It is working, trust me" is
   * not a property; it is the absence of one.
   */
  readonly logger?: Logger;
  /**
   * The clock every store runs on. Omit for the real one.
   *
   * `syl-md5`: `bootstrap` took no clock, so `startLiveService` could not use
   * it for any story about *when* something happens and kept a second copy of
   * this constructor list instead. A duplicated wiring list guarded by a test
   * that compares field names catches a *missing* store and cannot catch a
   * differently-*configured* one, which is the failure that matters.
   */
  readonly clock?: Clock;
  /**
   * Options forwarded to every conversational turn.
   *
   * The one a test always supplies is `claudeBin`, pointed at the fake in
   * `tests/helpers/fake-claude.ts`. Nothing in the suite may reach the real
   * CLI: it costs money, it needs a login, and it is not deterministic.
   */
  readonly turn?: TurnOptions;
  /**
   * What actually runs a turn. Defaults to the warm-lane router — real
   * subprocesses, one held open for the Commander's lane.
   *
   * The seam exists because a turn is the one dependency in this service that
   * is a *process*: most suites want Syl present and answering nothing, and
   * paying a node spawn per message across a hundred test files is how a suite
   * acquires load-dependent flakiness. The tests that are about her answering
   * use `turn.claudeBin` and the real runner instead, so the wire format is
   * still exercised against a captured transcript.
   *
   * **Supplying one takes the warm path out of the picture entirely** — there
   * is then no live process for anything to be warm *about*, which is why the
   * face's cold-lane predicate is only wired when this is absent. See there.
   */
  readonly runner?: TurnRunner;
  /** Standing orders. Defaults to `SOUL.md` at the repo root, when there is one. */
  readonly soul?: string;
  /**
   * The environment the boot reads configuration out of. Defaults to the real one.
   *
   * Exists for `RUNWAYML_API_SECRET`, and the reason is worth stating: that
   * variable is the only one in this bootstrap whose presence causes the
   * service to construct something that can **spend metered money**. A test
   * that wants a service with no way to render says so here rather than hoping
   * the machine it runs on has no grant configured.
   */
  readonly env?: NodeJS.ProcessEnv;
}

/** What `bootstrap` produces: the store, the services, and Syl's own key. */
export interface Bootstrapped {
  readonly database: SylDatabase;
  readonly deps: ServiceDependencies;
  /**
   * Syl herself, on her default lane.
   *
   * Returned rather than reachable only through `chat` so that a test can take
   * a turn on **every** lane and check what it carried. The container is a
   * property of each turn's options, and `ConversationService` only ever drives
   * the commander lane — so without this the heartbeat, agenda and
   * consolidation lanes could only be asserted about by rebuilding the wiring
   * in the test, which is the one thing a wiring test must not do.
   */
  readonly agent: SylAgent;
  /**
   * What each lane's last turn cost to replay, learned from the turns
   * themselves.
   *
   * Exposed for the same reason `agent` is: the hourly ping is constructed
   * outside `bootstrap` and is the job that sweeps his thread. See
   * `harness/compaction.ts` — this lane reached 861,739 tokens unnoticed,
   * which is why her face could never answer inside Runway's 8s ceiling.
   */
  readonly laneSizes: LaneContextSizes;
  /**
   * The warm-lane router, and therefore **a process to close** — `syl-u72z`.
   *
   * Returned rather than hidden because it is the one thing `bootstrap` builds
   * that can outlive the process that built it. `WarmLanes` spawns lazily, so a
   * caller that never takes a warm turn owns nothing; a caller that does and
   * never calls `close()` leaves a resident `claude` on the Commander's machine
   * with nothing on this side holding it. `startSyl` closes it after the chat
   * has drained.
   *
   * It is also what the face's cold-lane precondition reads (`status`), and
   * what an admin view can ask how many turns a live process has served — the
   * number that says whether the lane is warm in name only.
   *
   * **NOT a field on `ServiceDependencies`**, for the reason `agentKey` is not:
   * everything there is destructured into routers, and the authority to end her
   * conversation's process is not a route's business.
   */
  readonly warmLanes: WarmLanes;
  /**
   * Syl's own credential, minted here and held nowhere else.
   *
   * **Deliberately NOT a field on `ServiceDependencies`.** Every field there is
   * destructured by `createApp` and handed to a router; putting the agent token
   * in that bag would make it something a route could reach, which is the exact
   * property this credential exists to not have. It is returned beside the
   * dependencies instead, so the only callers are `startSyl` and a test.
   *
   * See `services/agent-key.ts` for why it cannot be obtained over the network.
   */
  readonly agentKey: AgentCredential;
  /**
   * The MCP declaration the commander lane was actually given, or `undefined`.
   *
   * The resolved value — `options.turn.mcpConfig` if a caller overrode it, the
   * path under her home otherwise — and therefore the same string that reaches
   * `TurnOptions.mcpConfig` and `--mcp-config`. It is `undefined` for an
   * in-memory store, which has no home to put a declaration in.
   *
   * Returned so the boot notice can be a FUNCTION of it (`syl-009.9`). The one
   * line that states her tool surface at startup said "no MCP" as a constant,
   * and went on saying it after `syl-009.3` handed her hands — a false security
   * claim in the only place that makes one. `startSyl` passes this to
   * `describeContainer`, so the notice and the turn cannot disagree.
   *
   * NOT a field on `ServiceDependencies`, for the same reason `agentKey` is
   * not: everything there is handed to a router, and which lane holds the tools
   * is not a route's business.
   */
  readonly hands: string | undefined;
  /**
   * How she reaches the rest of the fleet, or `undefined` because she may not.
   *
   * **`undefined` is the default**, and nothing here waits on Adjutant or asks
   * whether it is running: constructing this opens no connection. She is the
   * Commander's assistant first and a fleet client second, so a machine with no
   * Adjutant boots exactly as it did before this existed.
   *
   * Returned beside the dependencies rather than in them, for now, because
   * `ServiceDependencies` is destructured straight into routers and nothing
   * routes here yet. `syl-014.2` gives it its first consumer and can move it
   * then — an unused field in that bag would be a capability every route could
   * reach for no reason.
   */
  readonly adjutant: AdjutantClient | undefined;
  /**
   * The pass that names sendings for the "From Syl" grid
   * (`jobs/sending-title-job.ts`). Built here, because the composer has to be
   * able to nudge it; STARTED by `startSyl`, so a test that only bootstraps
   * never spawns a titling turn — an unstarted titler ignores every nudge.
   */
  readonly titler: SendingTitler;
}

/** Open the store and build the services the app needs. */
export function bootstrap(config: SylConfig, options: BootstrapOptions = {}): Bootstrapped {
  // BEFORE THE DATABASE IS OPENED, because a refusal has to be a refusal — and
  // because a service that opens a store, binds a port and only then declines
  // is a service somebody restarts until it works.
  //
  // Skipped for an in-memory store, which means a test: there is no `~/.syl`
  // then, `cwd` stays at `process.cwd()`, and that is this repository. Asserting
  // would fail every test in the suite for a container that does not exist. The
  // live service always has a real path.
  const home = sylHome(config);
  // Where her hands are declared, decided here and nowhere else. Under her
  // home, absolute, derived from configuration — see `tools/config.ts`, and
  // `ops/container.ts` for the boot that refuses anything else.
  //
  // `undefined` for an in-memory store, which means a test: there is no home
  // to put it in, so no lane is given hands and every existing suite keeps the
  // surface it had. The live service always has a real path.
  const handsPath = home === undefined ? undefined : toolConfigPath(home);
  if (home !== undefined) {
    // The MCP config is checked alongside the directory because it is the one
    // door that is deliberately going to be opened. `--tools ""` empties the
    // built-ins and nothing else — an MCP server attached to a turn keeps every
    // tool it exposes — so when `syl-009` hands her a narrow named surface, the
    // file declaring it must live under her home rather than in this source
    // tree. A capability read from a checked-out branch is a capability that
    // changes when somebody switches branches.
    //
    // The path checked is the path the commander lane is actually given —
    // `options.turn` may override it, and an override that pointed into the
    // repository has to be refused for the same reason ours would be.
    assertContainer(home, {
      ...(() => {
        const declared = options.turn?.mcpConfig ?? handsPath;
        return declared === undefined ? {} : { mcpConfig: declared };
      })(),
    });
  }
  const clock = options.clock ?? systemClock;
  // `allowExtension` must be asked for at CONSTRUCTION — `node:sqlite` offers no
  // way to turn it on later. Without it this connection can never load `vec0`,
  // so the memory store's vector half would simply be absent on the running
  // service while every unit test stayed green, because the tests open their own
  // connection and do pass the flag. Silent, and invisible from the test suite:
  // `syl-63n`. Granting it is not loading anything — `memory/store.ts` still has
  // to call `enableLoadExtension(true)` immediately before, and re-disables it
  // once `vec0` is in.
  const database = openDatabase({ path: config.databasePath, allowExtension: true });
  const keys = new ApiKeyService({ db: database.handle, clock });
  // Her hands, before anything that might want them. A boot that reached the
  // listening socket without a credential would answer every request and
  // quietly be unable to act — the failure `syl-act1` is about.
  const agentKey = ensureAgentKey({ keys });

  // Before `MessageStore`, which takes it: a message's pictures are read
  // through this object, so the wiring is one direction and there is no cycle
  // to break later.
  const attachments = new AttachmentStore({
    db: database.handle,
    clock,
    blobDir: config.attachmentDir,
  });
  const messages = new MessageStore({ db: database.handle, clock, attachments });
  // The rows behind "From Syl". Built here beside the two stores it joins; the
  // service that COMPOSES a sending is built further down, because it needs the
  // render service and that needs the studio.
  const sendings = new SendingStore({ db: database.handle, clock, attachments });
  const devices = new DeviceTokenService({ db: database.handle, clock });
  const idempotency = new IdempotencyStore({ db: database.handle, clock });
  // From the config, not from `process.env`. `loadConfig` has already refused
  // an unusable window, so nothing here can hand the outbox a quiet window
  // that throws the first time the delivery handler defers something.
  const outbox = new Outbox({ db: database.handle, clock, quietHours: config.quietHours });
  const reminders = new ReminderService({ db: database.handle, clock });
  const todos = new TodoService({ db: database.handle, clock });
  const goals = new GoalService({ db: database.handle, clock });
  const jobs = new JobStore({ db: database.handle, clock });
  // The sync feed reads every resource through the store that owns it, rather
  // than mapping rows a second time. A second mapping is a second place for
  // the wire shape to drift, and drift between the contract and the service is
  // the bug this whole endpoint was blocked behind (`syl-c1m`).
  const sync = new SyncService({ db: database.handle, clock, resolvers: syncResolvers({ messages, reminders, todos, goals, devices, outbox, sendings }) });
  // One zone for the whole service, and the one `loadConfig` has already
  // checked is a place rather than an offset. The quiet *window* stays
  // presence's own: `absent` is about whether Syl shows a character, which
  // starts later than the hour the outbox stops sending notifications.
  const presence = new PresenceService({ clock, timeZone: config.quietHours.tz });

  // Syl herself, and the seam that lets her answer. `SylAgent` opts into
  // `bypassPermissions` because this is the Commander's own trusted
  // conversation; anything that reads fetched content goes through
  // `runReaderTurn` instead and never comes near this object.
  const soul = options.soul ?? readSoul();
  const log = options.logger;

  // What she is DOING, as it happens.
  //
  // The harness already emits an event per step of a turn; nothing was
  // listening. So a turn that took nine seconds and called three tools looked,
  // from the logs, exactly like a turn that never happened. Tool calls matter
  // most: this session runs pre-authorised, so `turn.tool` is the record of
  // what she actually did on the machine — and the only way to notice her
  // reaching for something she should not.
  //
  // A caller-supplied `onEvent` still wins; this composes rather than replaces,
  // because tests pass their own and would otherwise lose it.
  const observe = (event: Parameters<NonNullable<TurnOptions["onEvent"]>>[0]): void => {
    options.turn?.onEvent?.(event);
    if (log === undefined) return;
    // THE ARGUMENTS, not only the name (`syl-009.5.1`). "She called remind_me"
    // is not a record of what she did on his machine — what she did is *the
    // arguments*: what the reminder says, when it fires, whether it claimed
    // urgency, and the reason she attached. Without them the log can tell him
    // that something happened and never what, which is the same shape of
    // uselessness as a service that logged nothing between startup and failure.
    //
    // Through `toolArgumentsForLog`, because the destination is a file HE READS
    // (`syl-009.5`). The credential handed to `secrets` is the one this process
    // actually minted a few lines up rather than a pattern that might match it
    // — the same "derive the claim from the thing itself" the container check
    // and `harness/capability.ts` are built on — so there is no second copy of
    // the secret to keep in step, and a field name nobody predicted is covered
    // because the guard is on the VALUE.
    if (event.kind === "tool_use") {
      log.info("turn.tool", {
        tool: event.name,
        arguments: toolArgumentsForLog(event.input, { secrets: [agentKey.token] }),
      });
    }
    else if (event.kind === "init") log.info("turn.start", { sessionId: event.sessionId });
    else if (event.kind === "api_error") log.error("turn.api_error", { message: event.message });
    else if (event.kind === "result") {
      log.log(event.isError ? "error" : "info", "turn.done", {
        turns: event.numTurns,
        costUsd: event.costUsd,
        isError: event.isError,
      });
    }
  };

  // The graph and the projection over it. Constructed before the agent because
  // the agent's `recall` closes over the projection: what she remembers has to
  // exist before the thing that speaks from it.
  const memoryGraph = new MemoryGraph({ db: database.handle, clock });
  // What she remembers about him, distilled nightly from the graph's hot region.
  // Constructed here rather than inside SylAgent because the consolidation job
  // regenerates it and the admin reads it — one owner, three readers.
  const workingMemory = new WorkingMemory({ db: database.handle, graph: memoryGraph, clock });

  // Pulled out of the caller's overrides rather than spread with the rest,
  // because it is the ONE option that must not reach every lane. A test that
  // supplies one is asking for the commander lane to have hands; it is not
  // asking for the dream to have them, and a plain spread cannot tell those
  // apart. See `tests/integration/mcp-config-wiring.test.ts`.
  const { mcpConfig: overriddenHands, ...turnOverrides } = options.turn ?? {};
  const commanderHands = overriddenHands ?? handsPath;

  /**
   * **THE WARM PATH, CONSTRUCTED AT LAST** — `syl-u72z`.
   *
   * `syl-per1` built `WarmLanes` and deliberately did not wire it, which was the
   * right call for that commit and left the third instance of this epic's
   * recurring defect: a component that is complete, unit-tested, and reached by
   * nothing. `face.start()`/`face.stop()` was the second.
   *
   * What it changes: the Commander's lane — his conversation and the three
   * unattended turns that now resume it — runs on ONE `claude` process instead
   * of one per turn. Every other lane is untouched, and `runReaderTurn` cannot
   * reach here at all (it imports `runTurn` directly and takes no runner).
   *
   * Why it stopped being optional: her live face rides on this lane, and
   * Runway's `BackendRPCTool` caps `timeoutSeconds` at **8**. A cold spawn with
   * the real turn shape measured 8,073ms — over the ceiling before the network
   * and Runway's own round trip. A cold face does not answer late, it does not
   * answer.
   *
   * **The wrappers go OUTSIDE this, not around its fallback.** That is what
   * `WarmLanesOptions.fallback` is for and it is the whole reason this line is
   * where it is: `withMemoryIndex` and `recordHisWords` must apply to warm and
   * cold turns alike, and a guarantee holding on only half the turns would be
   * worse than none — `recordHisWords` is the sole structural protection on his
   * sleep, and it protects nothing if his own lane slips past it.
   *
   * Lifecycle: this object owns processes, so whoever constructs it must
   * `close()` it. `startSyl` does, after the chat has drained. A `bootstrap`
   * caller that takes warm turns and never closes leaks a resident CLI.
   */
  /**
   * What his thread costs to replay, learned from every turn and read by the
   * hourly ping so it can sweep the thread while he sleeps. See
   * `harness/compaction.ts`: this lane reached 861,739 tokens unnoticed, which
   * is why her face could never answer inside Runway's 8-second ceiling.
   */
  const laneSizes = new LaneContextSizes();

  const warmLanes = new WarmLanes();

  /**
   * The declaration a lane is given by name, or nothing at all.
   *
   * The list lives in `harness/agent.ts`, beside the lanes it names, so that
   * this wiring and the boot notice in `ops/container.ts` cannot disagree about
   * which lanes can act. Widening it is a one-line edit there with the argument
   * attached, and two canaries go red until it is made deliberately.
   */
  const handsFor = (lane: Lane): string | undefined =>
    LANES_WITH_HANDS.includes(lane) ? commanderHands : undefined;

  /**
   * Write down what he said, for the one check that cannot be made without it.
   *
   * `harness/urgency.ts` decides whether a reminder may pierce quiet hours by
   * comparing the phrase she quoted to what he actually wrote. The tool server
   * is a different process and is deliberately unable to read the conversation
   * — `AGENT_SURFACE` excludes `/conversations` exactly so she cannot author
   * messages as him — so his words have to travel to it, and this is the only
   * seam that has both the message and the knowledge that this turn has hands.
   *
   * Only for a turn carrying a declaration, so no lane without hands leaves a
   * trace of his messages on disk for a reader that does not exist.
   *
   * **And only when HE ACTUALLY SPOKE.** This condition has now been wrong
   * twice, in the same way both times, and the shape is worth keeping:
   *
   *  1. `mcpConfig !== undefined` — exactly true while the commander lane was
   *     the only tooled one, and silently wrong the moment a second lane got
   *     hands.
   *  2. `lane === LANES.commander` — exactly true while every unattended turn
   *     had a lane of its own, and silently wrong the moment the Commander
   *     merged the hour, the render review and the morning brief onto his lane
   *     (2026-08-11). *Nothing about that merge mentions quiet hours.* It would
   *     have repealed his sleep's only structural protection as a side effect,
   *     which is why the condition is no longer a proxy for anything.
   *
   * So it asks the question directly: `TurnOptions.hisWords`, set by
   * `SylAgent` from `AskOptions.hisWords`, which only
   * `services/conversation-service.ts` passes — the one seam holding a message
   * he actually sent. Absent means no, so a path that forgets to say anything
   * is a path that grants nothing.
   *
   * Writing an unattended turn's prompt here would be two failures at once. She
   * could quote the prompt she was woken with to satisfy `harness/urgency.ts`
   * and wake him at 03:00 with words he never said — and an hourly write would
   * clobber his real message, so an urgent reminder he genuinely asked for
   * could be refused because a background turn landed in the same second.
   *
   * So an unattended turn leaves this file alone, and the tool server therefore
   * reads whatever he last actually said. That is the *safe* direction and it
   * is what makes "she cannot reach him during quiet hours" structural rather
   * than instructed: the Outbox already holds every non-urgent notification
   * until the window ends, and urgency is the only way past it.
   */
  const recordHisWords =
    (runner: TurnRunner): TurnRunner =>
    async (prompt, turnOptions) => {
      // TEMPORARY INSTRUMENT — `syl-chzl.4.8`. Remove once the stall is named.
      //
      // 4,466ms was measured between an `ask_syl` beginning and the CLI's init
      // frame (which is what `turn.start` logs), on a warm lane, on one ask and
      // not the next. This marks the handoff from the wrappers to the runner,
      // which splits that window into "before the runner" and "inside it" —
      // the one bit that decides whether to look at `ConversationService`/
      // `SylAgent` or at `PersistentSession`.
      //
      // Guarded because this sits on the path that makes her answer, and a
      // logger that throws would turn a measurement into her going silent.
      try {
        log?.info("turn.stage", { stage: "runner-entry", lane: turnOptions.lane });
      } catch {
        /* Never let an instrument be the reason she says nothing. */
      }
      if (home !== undefined && turnOptions.hisWords === true) {
        writeTurnMessage(home, prompt);
      }
      return runner(prompt, turnOptions);
    };

  /**
   * The return leg for `ask_agent` (`syl-j8fa.5`), assigned further down.
   *
   * Declared here because the contributor below closes over it and the fleet
   * client it needs is built after the agent. `undefined` on every machine with
   * no Adjutant, which is the ordinary case.
   */
  let answers: AgentAnswers | undefined;

  const agent = new SylAgent({
    store: sessionStoreFor(config),
    // Read fresh on every turn, not captured here: the projection is rebuilt
    // each night and this service outlives the night. It is composed UNDER the
    // soul so it arrives as memory she holds rather than as a briefing she was
    // handed — the distinction that had her answering "what is your
    // personality?" by describing her own configuration file.
    recall: () => workingMemory.preamble(),
    // OFF, and this is the second half of `--tools ""` rather than a separate
    // decision. Auto-memory is Claude Code's OWN subsystem: pointing it at a
    // directory injects instructions to READ and MAINTAIN memory files, and
    // those instructions require the very tools we removed.
    //
    // Instructed to act and given nothing to act with, the model performs the
    // tool call in prose. Measured, three runs of three, asked only "who are
    // you?": she emitted a fabricated `Read`, then a fabricated `ls` output
    // listing a directory that does not exist. With this one line flipped and
    // nothing else changed, she answered as herself. See `syl-010.4.5`.
    //
    // Two flags decided by two tracks on the same day, each correct alone and
    // incoherent together. The lesson is cheap to state and was not cheap to
    // find: REMOVING A CAPABILITY IS NOT DONE UNTIL EVERY INSTRUCTION THAT
    // ASSUMED IT IS ALSO GONE. An order she cannot obey does not fail loudly;
    // it gets acted out.
    //
    // Nothing is lost. `memory/extraction.ts` replaced this path deliberately:
    // the model proposes, the SERVICE writes, and the writing needs no tool in
    // her hands. That is strictly better than trusting a turn to maintain its
    // own memory file, because the authority to write now lives with the code
    // that can be tested.
    autoMemory: autoMemoryOff(),
    ...(soul === undefined ? {} : { soul }),
    /**
     * What she did while nobody was watching — on HIS lane, and no other.
     *
     * The lanes used to keep her unattended turns out of his transcript, and
     * that separation was total in both directions: a reminder the hourly turn
     * filed at 07:04 was something the Syl he talks to had never heard of, and
     * she said so when he asked. Nothing she does is meant to be invisible;
     * this was invisible to her.
     *
     * **Kept after the merge, and mostly redundant is not the same as
     * redundant.** Those turns are now in this very transcript, so in the
     * ordinary case the block restates what the thread already shows. Two
     * things are still only true of the runs table. A resumed session is not
     * guaranteed — `SylAgent` starts a clean one when a stored id is gone, and
     * `agent.reset()` exists — and a transcript that has been dropped takes
     * every unattended turn in it, while the runs table is unaffected. And the
     * table is where `Run.spoke` lives, which is what makes this *the turns
     * that reached him* rather than everything she thought.
     *
     * It is cheap and it fails safe: bounded bytes, only the runs that spoke,
     * and the failure mode of keeping it is a paragraph he can already see
     * rather than an hour he cannot account for.
     *
     * Read fresh on every turn, from the runs table rather than from a second
     * store — `jobs/unattended-contributor.ts` decides what fits and what it
     * says about the rest.
     */
    contributors: (lane: Lane): readonly Contributor[] => {
      if (lane !== LANES.commander) return [];
      const record = unattendedContributor(
        // Filtered by KIND, not merely paged. Runs are ordered by time across
        // the whole catalogue and `reminder_delivery` wakes every minute, so an
        // unfiltered page of this depth is a hundred deliveries and not one
        // hour of hers.
        jobs.listRuns({ kinds: UNATTENDED_KINDS, limit: UNATTENDED_RUN_DEPTH }).items,
        { now: clock(), tz: config.quietHours.tz },
      );

      /**
       * WHAT THE FLEET SAID BACK — `syl-j8fa.5`, the return leg.
       *
       * Two calls in two directions and the order between them is the design.
       *
       * `surface()` SHOWS what a previous poll already staged, and records
       * exactly that much as seen. It touches no network, so composing a prompt
       * cannot be made slow — or made to fail — by Adjutant being unwell.
       *
       * `refresh()` READS, and is deliberately **not awaited**. She must never
       * block waiting for an answer: her turns are subprocess-bounded and an
       * answer may take hours, so what this poll finds lands on the NEXT turn.
       * That is not a compromise, it is the shape of the thing — and it is why
       * the poll runs on every turn including the hourly one, so an answer
       * arriving while the Commander is asleep is waiting when he wakes up
       * rather than waiting for him to speak first.
       *
       * `refresh` de-duplicates its own in-flight poll and never rejects, so
       * this is a fire-and-forget that cannot pile up and cannot take a turn
       * down with it.
       */
      const fromTheFleet = answers?.surface();
      void answers?.refresh();

      return [
        ...(record === undefined ? [] : [record]),
        ...(fromTheFleet === undefined ? [] : [fromTheFleet]),
      ];
    },
    // Both halves are load-bearing and neither survives alone: `onEvent` is how
    // the service observes a turn at all, and the index wrapper is what makes a
    // written memory findable again.
    // HER OWN DIRECTORY, not wherever the service happened to be launched.
    //
    // cwd defaulted to process.cwd(), which is this repository, and Claude Code
    // loads what it finds there: CLAUDE.md's engineering instructions, the
    // SessionStart hook that injects the beads workflow, and the beads
    // memories. Asked who she was, she answered "running as Claude Code inside
    // /Users/Reason/code/ai/syl... an engineer on this codebase" — which was
    // not confusion, it was an accurate description of where she was standing.
    // No soul file out-argues the room. `~/.syl` is already her home: her
    // database, her sessions and her memory all live there.
    //
    // A FUNCTION OF THE LANE, because the tool surface is (`syl-009.3.3`). See
    // `handsFor` below: the commander lane is handed a declaration and the
    // other three are handed nothing, and one shared options object could not
    // say that.
    turnOptions: (lane: Lane): TurnOptions => {
      const hands = handsFor(lane);
      return {
        ...turnOverrides,
        ...(home === undefined ? {} : { cwd: home }),
        // HER HANDS, ON THE LANES THAT WERE DECLARED TO HAVE THEM AND NO OTHER.
        //
        // The dream must not be able to write a reminder while judging what
        // matters, and the extraction turn is a sealed reader that never comes
        // near this object at all. Those are not separate decisions — they are
        // one, `LANES_WITH_HANDS` states it, and this is where it is applied.
        //
        // `strictMcpConfig` is redundant beside a config (`runTurn` adds
        // `--strict-mcp-config` whenever one is set) and is stated anyway: it
        // is what makes "she was handed the reminder verbs" mean "she was
        // handed the reminder verbs AND NOTHING ELSE", and the last time it
        // was left implicit she answered the Commander through Adjutant.
        ...(hands === undefined ? {} : { mcpConfig: hands, strictMcpConfig: true }),
        // NO BUILT-IN TOOLS. The Commander's call, 2026-08-10, after she twice
        // described herself as an engineer on this codebase: everything she
        // owns — to-dos, goals, reminders, the daily rhythm — runs through the
        // service, so her turns need to think and speak, not act.
        //
        // `--tools ""`, not `--allowedTools`: the latter pre-approves names on
        // a surface that still exists; only the former makes a turn incapable
        // of acting. It also bounds what `bypassPermissions` can reach, which
        // CLAUDE.md has had as the outstanding follow-up for a while.
        //
        // KNOWN COST, measured not assumed: Claude Code's auto-memory is
        // written BY THE MODEL through the Write tool. With no tools she cannot
        // write one — verified live: `--tools ""` yields `tools: []`, the model
        // makes no tool call when told to remember something, and no file
        // appears. So conversational memory does not accumulate while this
        // holds. Reversing it is this one line.
        tools: "",
        // NONE OF THE MACHINE'S SETTINGS. `cwd` and `tools` were two thirds of
        // the container; this is the third, and it is the one that was still
        // open after the other two were fixed. Hooks and plugins are not read
        // from the working directory, so moving her home did nothing to them:
        // a live turn in `~/.syl` with an empty tool surface still had
        // `bd prime` and the "Adjutant Agent Protocol" injected at SessionStart
        // from the *user-level* settings and an installed plugin. See
        // `TurnOptions.settingSources` for the captures.
        settingSources: "",
        onEvent: observe,
      };
    },
    // What she is TOLD she can do, derived from what she was actually handed.
    // `--tools ""` empties the built-ins only, so without this the lane holding
    // `remind_me` would be told it has no way to act — `NO_HANDS_YET` becoming
    // the exact lie it was written to prevent.
    hands: (lane: Lane) =>
      handsFor(lane) === undefined ? [] : advertisedToolNames().map(mcpToolName),
    // Wrapped, never bypassed — including when a test substitutes the runner,
    // because "was the index maintained?" is a question about the service and
    // not about which runner ran. Whether a memory can be found again is a
    // guarantee this service holds; leaving it to the model lost the
    // Commander's canary on a haiku turn (`syl-03d`).
    // OUTSIDE the router, for the same reason `recordHisWords` is: the warm
    // path is the Commander's own lane, and that is the ONLY lane large enough
    // for compaction to matter. Wrapped round the router's fallback instead,
    // the one thread this measurement exists for would be the one thread never
    // measured — and `harness/compaction.ts` refuses on an unknown size, so the
    // sweep would simply never happen, silently, with nothing red.
    runner: recordLaneContext(laneSizes)(withMemoryIndex(recordHisWords(options.runner ?? warmLanes.runner))),
  });
  // How conversation becomes graph.
  //
  // Auto-memory used to do this — Claude Code writes what a turn learned into
  // `MEMORY.md` — and it is written BY THE MODEL through the Write tool. With
  // `tools: ""` above there is no Write tool, so there is no auto-memory, so
  // nothing filled the graph and the nightly dream swept an empty one. The
  // answer is not to give the hands back; it is the split this project uses
  // everywhere else: the model judges what matters, the service writes it.
  // Hoisted so `MemoryViews` can read provenance from the SAME store the
  // extractor writes it to (`syl-9ro`). Two stores over one table would be two
  // answers to "where did this come from".
  const extractionStore = new ExtractionStore({ db: database.handle, graph: memoryGraph, clock });
  const extractor = new ConversationExtractor({
    store: extractionStore,
    // The extraction turn is a READER turn — no tools, no MCP, no
    // pre-authorisation, auto-memory off, session never resumed — because a
    // conversation contains whatever he pasted into it. It needs the same
    // `claudeBin`/`model` overrides the tests give every other turn, and
    // nothing else: `cwd` is deliberately NOT forwarded, since a turn with no
    // tools cannot read the directory it stands in.
    turnOptions: {
      ...(options.turn?.model === undefined ? {} : { model: options.turn.model }),
      ...(options.turn?.claudeBin === undefined ? {} : { claudeBin: options.turn.claudeBin }),
    },
    // Closes the loop the same day. `regenerate` costs no tokens and writes
    // only when the digest moved, so rebuilding here rather than waiting for
    // the nightly consolidation is free — and without it a fact he states at
    // ten in the morning does not reach her prompt until midnight.
    onGraphChanged: () => {
      workingMemory.regenerate();
    },
    ...(log === undefined
      ? {}
      : {
          log: (line: string, detail?: unknown) => {
            if (detail === undefined) log.info("memory", { message: line });
            else log.error("memory", { message: line, error: String(detail) });
          },
        }),
  });

  // What she noticed becomes what she CONNECTED.
  //
  // Extraction files nodes and one provenance edge each, which is why the live
  // graph on 2026-08-11 was a dandelion: thirty nodes, twenty-nine edges, every
  // one of them `stated` from a single hub, and zero edges between two real
  // memories. Digestion is the pass that answers the two questions extraction
  // deliberately does not — who is who, and what connects to what — and it
  // writes the OTHER species of edge, `inferred`, with reasoning and a
  // scheduled fading, so a conclusion of hers can never be mistaken for
  // something he said.
  //
  // Its deterministic half needs no turn at all: five of six `person` nodes
  // carried the relationship in the label text (`"Ada — his wife"`), so most of
  // the work is moving prose into a column that can be queried. The model turn
  // is for the rest, and a failed one costs a logged miss rather than the
  // connections that were already written down.
  const digester = new ConversationDigester({
    store: new DigestionStore({ db: database.handle, graph: memoryGraph, clock }),
    graph: memoryGraph,
    // A reader turn, for extraction's reasons exactly: node bodies are written
    // from transcripts, and a transcript contains whatever he pasted into it.
    turnOptions: {
      ...(options.turn?.model === undefined ? {} : { model: options.turn.model }),
      ...(options.turn?.claudeBin === undefined ? {} : { claudeBin: options.turn.claudeBin }),
    },
    onGraphChanged: () => {
      workingMemory.regenerate();
    },
    ...(log === undefined
      ? {}
      : {
          log: (line: string, detail?: unknown) => {
            if (detail === undefined) log.info("memory", { message: line });
            else log.error("memory", { message: line, error: String(detail) });
          },
        }),
  });

  const chat = new ConversationService({
    messages,
    agent,
    presence,
    // After the reply is persisted and on the wire, never before: his answer
    // must not wait on filing, and a failed extraction must not fail his
    // conversation. `ConversationExtractor.extract` never rejects.
    afterExchange: (exchange) =>
      extractor
        .extract({
          conversationId: exchange.conversationId,
          transcript: [
            { id: exchange.prompt.id, role: "user", text: exchange.prompt.text },
            { id: exchange.reply.id, role: "assistant", text: exchange.reply.text },
          ],
        })
        // AFTER extraction, never beside it: digestion reads the graph, so it
        // has to run once the nodes this exchange produced are actually in it.
        // Sequential rather than concurrent for the same reason — and because
        // two writers to one SQLite handle interleaving at an `await` is the
        // one concurrency hazard this path has (see `digest-apply.ts`).
        // `ConversationDigester.digest` never rejects either.
        .then(() => digester.digest({ conversationId: exchange.conversationId }))
        .then(() => undefined),
    // Was omitted entirely, so the only thing that ever reached a file was a
    // failure — and only via a default that writes to stderr.
    ...(log === undefined
      ? {}
      : {
          log: (line: string, error?: unknown) => {
            if (error === undefined) log.info("chat", { message: line });
            else log.error("chat", { message: line, error: String(error) });
          },
        }),
  });

  // Intake, wired end to end: the store the migration now creates, the queue
  // that is `ArticleIntake`'s long-missing scheduler, and the ladder itself.
  // `fetch` is left at its default — `safeFetch`, the SSRF guard — because the
  // only reason that parameter exists is so a test can drive the ladder
  // without a network, and a production caller substituting it would have
  // removed the control that stops a hostile link reaching the tailnet.
  // The memory surface the admin reads and corrects. Every one of these is a
  // thin object over the same handle — `MemoryMetrics` in particular is a
  // derived view that writes nothing — so building them here costs a
  // constructor and keeps the route free of store construction.
  // The rest of `syl-005`, which had no call site at all until `syl-63n`: the
  // hybrid store, the retriever, the embedder and the supersession ledger.
  //
  // Only the ledger is built here and now. Everything else is behind
  // `MemoryRuntime.searchable()`, and the reason is the boot path: the store
  // needs `vec0` — a native extension `sqlite-vec` ships as a per-platform
  // OPTIONAL dependency, so "absent" is a state `npm install` reports success
  // for — and the retriever needs a 300M-parameter model. Neither may be
  // allowed to decide whether this service starts. Syl holds reminder-delivery
  // guarantees; a `/health` that waits on model weights, or a boot that fails
  // because a machine has no `vec0` binary, has broken something considerably
  // more important than search. `services/memory-runtime.ts` has the argument
  // in full.
  const memoryRuntime = new MemoryRuntime({
    db: database.handle,
    graph: memoryGraph,
    clock,
    ...(log === undefined
      ? {}
      : {
          warn: (line: string, error: unknown) =>
            log.error("memory", { message: line, error: String(error) }),
        }),
  });

  // Hoisted out of the object below because TWO surfaces write through it and
  // they must be the same object: her own `remember` verb, and the health
  // characteristics that reach the graph by exactly that door and no other.
  const herOwnMemory = new HerOwnMemory({ db: database.handle, graph: memoryGraph, clock });
  const memory: MemoryViews = {
    graph: memoryGraph,
    weights: new EdgeWeights({ graph: memoryGraph, clock }),
    metrics: new MemoryMetrics({ db: database.handle, clock }),
    dreams: new DreamLog({ db: database.handle, clock }),
    // The projection she reads every turn, so `GET /memory/recall` can open
    // what it could not fit. Same instance the nightly regeneration writes, so
    // there is one admission rule and not two.
    working: workingMemory,
    // A THUNK over `trySearchable`, resolved per request. Three properties fall
    // out of that and each is deliberate: no native extension on the boot path;
    // a machine with no `vec0` degrades to a sentence rather than a dead route;
    // and a machine that acquires one — an `npm install` that finally landed
    // the binary — starts working without a restart, because the failure is not
    // memoised.
    recall: () => memoryRuntime.trySearchable()?.retriever ?? null,
    // Her one write into her own memory (`syl-016.7`). Eager and unconditional:
    // it is prepared statements over a handle that already exists, needs no
    // `vec0` and no model, and a machine that cannot SEARCH memory must still
    // let her keep a thought — losing search is bad, losing the thought is what
    // she was already working around by hiding insights in goals.
    hers: herOwnMemory,
    // Read-only by construction: a thunk over the one method, so this surface
    // cannot reach the write path that files an extraction.
    provenance: (nodeId: string) => extractionStore.provenanceFor(nodeId),
  };

  // The fleet, if he has turned it on. `config.adjutant` is `null` unless
  // `SYL_ADJUTANT_URL` is set, so this is `undefined` on every machine that has
  // not asked for it — and a set-but-unusable value never reaches here, because
  // `loadConfig` refused the start. Nothing is connected, probed or awaited:
  // the client is stateless until its first call, which is what makes "Adjutant
  // is down" a sentence she says rather than a boot that fails.
  const adjutant =
    config.adjutant === null
      ? undefined
      : new AdjutantClient({
          baseUrl: config.adjutant.baseUrl,
          agentId: config.adjutant.agentId,
          clock,
          ...(config.adjutant.projectRoot === undefined
            ? {}
            : { projectRoot: config.adjutant.projectRoot }),
        });

  // The return leg. `ask_agent` could speak and could not hear: she sent
  // questions and, in her own words, had never received an answer, because
  // nothing tied a reply to the question that provoked it.
  //
  // Assigned rather than declared, because the contributor above closes over
  // it. `undefined` without a fleet — she cannot be answered by agents she
  // cannot reach, and the contributor simply contributes nothing.
  answers =
    adjutant === undefined
      ? undefined
      : new AgentAnswers({
          fleet: adjutant,
          // The exactly-once ledger, and the ONLY durable state the return leg
          // has. What she asked lives in Adjutant, beside the answers; what she
          // has already been shown is the one fact Adjutant does not know.
          seen: new RepliesSeen({ db: database.handle, clock }),
          clock,
          ...(log === undefined
            ? {}
            : {
                log: (line: string, error?: unknown) => {
                  if (error === undefined) log.info("fleet", { message: line });
                  else log.error("fleet", { message: line, error: String(error) });
                },
              }),
        });

  // Her renders. The secret is read once, here, and lives nowhere else in the
  // process: `RunwayClient` holds it and never puts it in a message, a log line
  // or a sidecar. **Absent is the ordinary case** — a machine with no Runway
  // grant is not misconfigured, it is a machine where she cannot render — so
  // this degrades to a service that refuses with a sentence rather than to a
  // boot that fails. Same decision as a missing Adjutant.
  const runwaySecret = (options.env ?? process.env)["RUNWAYML_API_SECRET"]?.trim() ?? "";
  // Her renders go in HER home — `sylHome`, the same answer her turns and her
  // hands are given, rather than a second one computed here. The Commander's
  // ruling of 2026-08-11: *"her videos should be generated and placed within
  // her context I think. certainly not in temp or in the runway project."*
  // `render/studio.ts` has the rest of why.
  const studio = studioAt(studioRootFrom(options.env ?? process.env, home));
  if (home !== undefined) {
    // Her likeness, placed on first boot and never overwritten after. It is
    // what a shot of her face anchors on — sent as the last frame of a close
    // portrait, so the model copies a face instead of inventing one — and it
    // must not live in a checkout that belongs to a different project.
    const placed = ensureReference(studio);
    if (placed === "unplaced") {
      console.warn(
        `[syl] WARNING: there is no reference picture at ${studio.reference()} and none could ` +
          `be placed — she will refuse a shot of her own face rather than render somebody ` +
          `else. The framings that show no face are unaffected.`,
      );
    }
    // The ribbon her clips open on, placed the same way. This is the one that
    // reaches Runway: it is `promptImage`, and `promptImage` is frame one. A
    // machine without it cannot render at all, which is why the warning is
    // stronger than the one above.
    const opening = ensureOpening(studio);
    if (opening === "unplaced") {
      console.warn(
        `[syl] WARNING: there is no opening ribbon at ${studio.opening()} and none could be ` +
          `placed — she will refuse to render, because it is the first frame of every clip.`,
      );
    }
  }
  // The promises to come back and look, one per render (`0026_render_watches.sql`).
  // Built before the render service, because the render service is handed the
  // seam that writes into it.
  const renderWatches = new RenderWatchStore({ db: database.handle, clock });
  // What she made of a render after looking at it (`syl-b0i`, `0030`). Its own
  // store and not the memory graph, on the Commander's ruling: a verdict on her
  // own face is not a fact about his life, and the search ENDS once she likes
  // the likeness. Isolated so that it drops in one migration when it does.
  const renderVerdicts = new RenderVerdicts({ db: database.handle, clock });
  const health = new HealthSamples({ db: database.handle, clock });
  // Her live face (`syl-chzl.3`). Built AFTER `chat`, because a face turn runs
  // through the same seam every other turn uses -- that is the whole of
  // `syl-chzl.4.2`, and taking a second path to `SylAgent` here would be how
  // `SOUL.md`, her memory and the reader fence stop applying to the one surface
  // that has a voice.
  //
  // THE TRANSPORT IS THE REAL ONE (`syl-chzl.7.5`). It dials OUT to the
  // session's LiveKit room and registers `ask_syl` on our own participant, so
  // the avatar has something to call and there is still no inbound exposure.
  // The vendor package is imported lazily the first time a face opens — see
  // `face/rpc-transport.ts` for why, and for what a machine missing it looks
  // like (a face that appears and is mute, logged as `face.rpc.attach_failed`).
  //
  // AND IT IS FINALLY GIVEN THE THREE SEAMS IT HAS ALWAYS DECLARED
  // (`syl-chzl.2.2`, `syl-chzl.2.3`). `isLaneWarm`, `laneRail` and the warmer
  // are the face's whole relationship with the warm lane, and until `syl-u72z`
  // none of them could be supplied because there was no warm lane to ask —
  // `FaceRuntimeOptions` named `WarmLanes.status(commander)` in its own doc
  // comment and no call site passed anything. So the cold-lane refusal never
  // fired in the live service and the per-turn rail check on a face turn never
  // ran. They land together with the wiring, and they have to: the predicate
  // alone would refuse every face (the lane is cold until something warms it),
  // and the warmer alone would warm a lane nothing was gating on.
  //
  // ONLY WHEN THE WARM PATH IS ACTUALLY IN USE. A caller that supplied its own
  // runner has routed past `WarmLanes` entirely, so "is her lane warm?" has no
  // subject — the honest answer is not "no", it is that the question does not
  // apply, and answering "no" would refuse every face in every suite that
  // injects a runner. Absence of the predicate means "do not check", which is
  // exactly the behaviour those callers had before this line existed.
  const warmPath = options.runner === undefined;
  const commanderWarmth = (): WarmStatus | undefined => warmLanes.status(LANES.commander);
  //
  // AND ITS LOGGING GOES TO THE STRUCTURED LOG, WHICH IT NEVER DID BEFORE.
  // Every face component defaults `log` to `console.info`, so until this line
  // the entire subsystem — opened, ended, reaped, attached, warmed, refused —
  // wrote to stdout and therefore to `launchd-core.log`, while `syl.log` and
  // `GET /logs` (the surfaces an operator and an agent actually read) had
  // nothing about her face in them at all. That is not a missing line, it is a
  // missing SUBSYSTEM, and it is the mechanical reason ninety cents on
  // 2026-08-23 could not be accounted for.
  const face = createFaceRuntime({
    db: database.handle,
    conversations: chat,
    clock,
    ...(log === undefined
      ? {}
      : {
          log: (event, fields): void => {
            log.info(event, fields);
          },
          logError: (event, fields): void => {
            log.error(event, fields);
          },
        }),
    ...(warmPath
      ? {
          isLaneWarm: (): boolean => commanderWarmth()?.warm === true,
          laneRail: (): string | undefined => commanderWarmth()?.apiKeySource,
          // One cheap turn at the moment the long press opens a session, so the
          // first real question does not pay the cold cost. Preferred over a
          // background ping on the bead's own reasoning: a ping running all day
          // to serve a feature used twice is waste.
          warmLane: createLaneWarmer({
            voice: agent,
            isWarm: (): boolean => commanderWarmth()?.warm === true,
            lane: LANES.commander,
            ...(log === undefined
              ? {}
              : {
                  log: (event, fields): void => {
                    log.info(event, fields);
                  },
                }),
          }),
        }
      : {}),
    transport: ({ ingress, broker }) =>
      createRunwayFaceTransport({
        ingress,
        // Through the broker, so `RunwayClient` stays the one holder of the org
        // secret and the RPC library only ever sees a room-scoped token.
        connectBackend: (sessionId) => broker.connectBackend(sessionId),
        // Its own line, because the transport is constructed here rather than
        // by `createFaceRuntime` and would otherwise keep its console default:
        // `face.rpc.attached`, `connected`, `disconnected` and `error` are the
        // four lines that say whether the avatar ever had anything to call.
        ...(log === undefined
          ? {}
          : {
              log: (event, fields): void => {
                log.info(event, fields);
              },
            }),
      }),
  });
  // His date of birth, his sex and his height. Built from the GRAPH and her own
  // write verb, and from no sample store at all — that absence is what makes
  // "a characteristic never lands in `health_samples`" a property of the wiring
  // rather than a rule somebody has to keep. See `health/characteristics.ts`.
  const characteristics = new HealthCharacteristics({
    graph: memoryGraph,
    hers: herOwnMemory,
    clock,
  });
  // Every face she has adopted and every opening she can choose (`syl-ate`).
  // One instance, shared with the render service, so the picture a render is
  // anchored on and the picture the wardrobe route calls current are answered
  // by the same reader of the same log.
  const wardrobe = new Wardrobe({ studio, clock });
  // How she describes herself (`syl-hll6`). One instance, shared with the render
  // service, so the sentence a render is prefixed with and the sentence
  // `/renders/description` calls current are answered by the same reader of the
  // same log.
  const description = new SelfDescription({ studio, clock });
  // ONE client for her renders and her episodes: one secret, one place a
  // credit leaves from.
  const runway = runwaySecret === "" ? null : new RunwayClient({ secret: runwaySecret });
  const renders = new RenderService({
    studio,
    wardrobe,
    description,
    backend: runway,
    clock,
    // HER WAKE-UP, ARRANGED AT THE MOMENT THE RENDER STARTS. The Commander's
    // ruling, 2026-08-11: nothing reaches him when a render is asked for, and
    // five minutes later she comes back, looks at what came out, and decides.
    // A row rather than a timer, so the promise survives the restart that a
    // deploy inside that five-minute window would otherwise cost.
    watch: (record) => {
      renderWatches.watch({
        renderName: record.name,
        // Her own reason, carried forward: the review happens on a fresh thread
        // that remembers nothing, and without it she is handed a
        // machine-generated name and asked to have an opinion.
        because: record.because,
        checkAt: clock() + FIRST_LOOK_MS,
      });
    },
  });
  // A render the last process was mid-poll on. Without this the sidecar says
  // `rendering` forever and she tells him something is coming that never was —
  // constraint 4 wearing a different hat.
  renders.resume();

  // Her episodes (`syl-8tts`): many scenes in her own voice, heard and
  // assembled into one render. What they are made WITH lives in her home,
  // `episodes/`, read on every start, so a file put in place needs no restart.
  // The binaries are resolved on PATH, as every other ffmpeg this service runs
  // is (`ops/launchd.ts` puts /usr/local/bin on it).
  const episodes = new EpisodeService({
    renders,
    studio,
    backend: runway,
    assets: () => loadEpisodeAssets(studio.root),
    media: { ffmpeg: "ffmpeg", ffprobe: "ffprobe", whisper: "whisper-cli", run: mediaRunner },
    dataUri: (path) => dataUriOf(path),
    onError: (error, name) => {
      log?.log("error", "episode.failed", { name, error: error instanceof Error ? error.message : String(error) });
    },
  });
  // An episode the last process was making is SETTLED, never resumed: its takes
  // were being followed by a process that no longer exists.
  episodes.resume();

  // Composing a sending needs the renders (to find the clip), the attachments
  // (to store the compressed copy) and the outbox (to carry her sentence), so
  // it is built last. `workDir` is under her home and is NEVER the studio
  // directory: the compressed copy is derived and regenerable, the render is
  // the record, and writing one next to the other invites a cleanup job that
  // cannot tell them apart.
  // Names each sending for its grid tile, after the fact. A READER turn, for
  // extraction's reasons and on extraction's overrides: the input is her words,
  // which quote whatever she read, and the output is data until `cleanTitle`
  // says otherwise. Never on the path of sending — see the module header.
  const titler = new SendingTitler({
    sendings,
    turnOptions: {
      ...(options.turn?.model === undefined ? {} : { model: options.turn.model }),
      ...(options.turn?.claudeBin === undefined ? {} : { claudeBin: options.turn.claudeBin }),
    },
    clock,
    ...(log === undefined
      ? {}
      : {
          log: (line: string, detail?: unknown) => {
            if (detail === undefined) log.info("sendings", { message: line });
            else log.error("sendings", { message: line, error: String(detail) });
          },
        }),
  });

  const composer = new SendingService({
    sendings,
    // Her words go out through the same object the socket subscribes to, so a
    // sending appears in an open chat window the moment it is composed.
    chat,
    attachments,
    outbox,
    renders,
    workDir: join(config.attachmentDir, "sendings"),
    // A new sending is named on the next pass rather than the next interval.
    // A nudge only arms a timer; it cannot delay or fail the sending.
    onComposed: () => {
      titler.nudge();
    },
  });
  // A sending the last process was mid-video on. The promise chasing the clip
  // lived in that process's memory, so without this the row says `pending`
  // forever while her words have already told him something is coming —
  // constraint 4, one noun along from `renders.resume()` above.
  composer.resume();

  // The same reach, minus the video leg — `syl-0x1h`. Built from the same two
  // objects `composer` is, and there is nothing to resume: a telling has
  // nothing outstanding the moment it is written.
  const teller = new TellingService({ chat, outbox });

  const intakeQueue = new IntakeQueue();
  const intakeStore = new IntakeStore({ db: database.handle, clock });
  // **The graft sink, supplied at last (`syl-022`).** Without it `ArticleIntake` ran
  // the whole ladder — fetch, read, extract — then marked the source `done` and left the
  // extracts in their own table, so every article she ingested was work she could not
  // afterwards recall. The interface had existed all along with a comment explaining the
  // gap: "the memory graph is child A's and does not exist yet". It does now.
  const intake = new ArticleIntake({
    store: intakeStore,
    clock,
    scheduler: intakeQueue,
    graft: new MemoryGraft({ graph: memoryGraph }),
  });
  // Everything mid-ladder when the process died is due again now. Every step
  // is idempotent, so re-running one is safe; skipping one is not.
  intakeQueue.recover(intake, clock());

  return {
    database,
    agent,
    laneSizes,
    agentKey,
    warmLanes,
    // What was decided, not what was intended — the boot notice is derived from
    // this and from nothing else. See `Bootstrapped.hands` and `syl-009.9`.
    hands: commanderHands,
    adjutant,
    titler,
    deps: {
      keys,
      messages,
      chat,
      devices,
      outbox,
      reminders,
      todos,
      goals,
      sync,
      jobs,
      idempotency,
      intake,
      memory,
      memoryRuntime,
      attachments,
      renders,
      renderVerdicts,
      episodes,
      face,
      health,
      characteristics,
      wardrobe,
      description,
      sendings,
      composer,
      teller,
      renderWatches,
      presence,
      intakeQueue,
      // The same clock every store above was built on — not a second one. See
      // the field on `AppDependencies` for what a second one costs.
      clock,
      probes: [databaseProbe(database.handle)],
      // The same sink her turns and her tool calls go to, so "what did the
      // phone ask for" and "what did she then do about it" are two lines of one
      // file in one order. `undefined` in a test, which is what stops a unit
      // test writing into the running service's log.
      ...(log === undefined ? {} : { log }),
    },
  };
}

/** The stores `GET /sync` reads each resource type through. */
export interface SyncSources {
  readonly messages: MessageStore;
  readonly sendings: SendingStore;
  readonly reminders: ReminderService;
  readonly todos: TodoService;
  readonly goals: GoalService;
  readonly devices: DeviceTokenService;
  readonly outbox: Outbox;
}

/**
 * Point each resource type at the store that owns it.
 *
 * Exported so a test can assert the map is **total** — `SyncResolvers` is a
 * `Record` over the contract's `SyncResourceType`, so a type added to the
 * contract without a source here does not compile, and one wired to the wrong
 * store is what the round-trip test in `sync-service.test.ts` catches.
 *
 * Every function returns the resource's wire shape or `null`, and `null` is
 * what `op: "delete"` is derived from.
 */
export function syncResolvers(sources: SyncSources): SyncResolvers {
  const { messages, reminders, todos, goals, devices, outbox, sendings } = sources;
  // Safe assertion: each store returns the contract type for that resource,
  // and `SyncChange.resource` is that same object seen as an open record.
  const as = <T>(value: T | null): Record<string, unknown> | null =>
    value === null ? null : (value as unknown as Record<string, unknown>);

  return {
    conversation: (id) => as(messages.conversation(id)),
    message: (id) => as(messages.get(id)),
    reminder: (id) => as(reminders.get(id)),
    todo: (id) => as(todos.get(id)),
    goal: (id) => as(goals.get(id)),
    device: (id) => as(devices.get(id)),
    delivery: (id) => as(outbox.get(id)),
    // `job` and `run` were here and are gone (`syl-020`, migration `0031`).
    // They were 98% of the change log and no client ever stored one: the admin
    // reads `/jobs` and `/runs` directly, which is the operator's live view,
    // and the phone discarded them on arrival. A producer with no consumer,
    // pushing his to-dos behind a cursor that pages 500 changes at a time.
    // On the feed because a sending CHANGES after its message is written: the
    // video lands minutes later and nothing about the message moves when it
    // does. Without this a device that had already synced the words would
    // never learn the video arrived.
    sending: (id) => as(sendings.get(id)),
  };
}

/**
 * Overrides for the delivery runtime alone.
 *
 * The runtime is the one component that talks to a third party on a timer, so
 * it is the one component whose *destination* and *cadence* a test has to be
 * able to redirect. Everything else here is a function of the config.
 */
export interface DeliveryOverrides {
  /**
   * The runtime's own clock, when it must differ from the stores'.
   *
   * A story about *when* a reminder fires needs the stores frozen — so that
   * what an HTTP write records is deterministic — while the loop that decides
   * whether anything is due walks forward. That asymmetry is the whole shape of
   * a timing test, and it is the reason this is separate from `clock`.
   */
  readonly clock?: Clock;
  readonly timers?: Timers;
  readonly origins?: Readonly<Record<PushEnvironment, string>>;
  readonly env?: NodeJS.ProcessEnv;
  readonly warn?: (line: string) => void;
  readonly onError?: (error: unknown, job: Job | null) => void;
}

export interface StartSylOptions extends BootstrapOptions {
  readonly delivery?: DeliveryOverrides;
}

/**
 * The dreamer, assembled at the moment a night actually starts.
 *
 * **Built per run rather than at boot**, because a `DreamSweep` needs the
 * semantic proposer and that needs `vec0` loaded and (on first use) a model.
 * Doing it here means a machine that cannot load the extension gets a failed,
 * retried, visible run — not a service that would not start. `null` is exactly
 * that case, and `createNightlyDreamHandler` turns it into a recorded failure.
 *
 * Four things about this wiring are load-bearing and none of them is obvious:
 *
 * 1. **The yield signal is the Commander's own conversation queue.**
 *    `DreamJudge` takes `shouldYield` and, until now, nothing drove it — so the
 *    dream would have kept judging while he was talking to her at 03:00, on the
 *    one rate-limit pool they share. `ConversationService` is the only path an
 *    interactive turn takes, and the dream's own turns do not take it.
 * 2. **No `cwd` is passed.** The judge runs on the `consolidation` lane, which
 *    is in `MEMORYLESS_LANES`, and it already sends `autoMemoryOff()` — the
 *    lane must not be handed a writable memory directory or the dream reads its
 *    own reflections back as experience (QA finding C1, and constraint 7's
 *    spirit).
 * 3. **Every turn is `runTurn`**, which strips `ANTHROPIC_API_KEY` and asserts
 *    `apiKeySource === "none"`. A night is many turns and every one of them
 *    stays on subscription rails (constraint 1).
 * 4. **A substituted turn runner reaches the dream too.** `DreamJudge` imports
 *    the real `runTurn` when it is given none, so a caller that replaced the
 *    runner everywhere else — every test that boots the service — would have
 *    had exactly one path left that spawns the real CLI, and it is the one that
 *    spawns it a hundred and eighty times a night.
 */
function buildDreamJudge(
  config: SylConfig,
  deps: ServiceDependencies,
  clock: Clock,
  options: StartSylOptions,
  database: SylDatabase,
): NightDreamer | null {
  const searchable = deps.memoryRuntime.trySearchable();
  if (searchable === null) return null;

  const sweep = new DreamSweep({
    graph: deps.memory.graph,
    log: deps.memory.dreams,
    weights: deps.memory.weights,
    semantic: searchable.semantic,
    clock,
  });

  const claudeBin = options.turn?.claudeBin;

  return new DreamJudge({
    sweep,
    log: deps.memory.dreams,
    clock,
    // His health, reviewed at the top of the night, in this session and under
    // this ceiling (`syl-t9tj.4.5`). Not a second nightly loop: there is one
    // rate-limit pool and one job runner, and a second loop would know about
    // neither. It declares its share, stands aside when the night cannot afford
    // it, and books what it spends against `subject = 'health'`.
    nightlyReview: buildHealthReview(config, deps, clock, options, database),
    sessionStore: sessionStoreFor(config),
    // Both bounds. The Commander talking pauses it; the quiet window closing
    // ENDS it — and that second one is what keeps a six-hour night off the
    // concurrency-one job runner, which reminder delivery shares (`syl-ncx`).
    shouldYield: createYieldSignal({
      conversations: deps.chat,
      clock,
      window: { tz: config.quietHours.tz, quiet: config.quietHours.quiet },
    }),
    // Unwrapped by `withMemoryIndex`, unlike the agent's: a judgment turn runs
    // with `--tools ""` and cannot write a memory, so there is no index to
    // maintain and nothing for the wrapper to do.
    ...(options.runner === undefined ? {} : { runTurn: options.runner }),
    ...(claudeBin === undefined ? {} : { turnOptions: { claudeBin } }),
  });
}

/**
 * The nightly health review, wired to the stores it reads and the one verb it
 * writes through.
 *
 * `syl-t9tj.4`. Three deliberate choices are visible here and each is argued at
 * length in `health/review.ts`:
 *
 *  - **`deps.memory.hers`, and nothing else.** The only path into the graph is
 *    `remember()`, which hard-codes `kind: "memory"`. There is no argument at
 *    this call site that could make a conclusion into a `fact`.
 *  - **The entity labels are fetched per night**, not snapshotted at boot: the
 *    graph moves, and `Get back to 170 pounds` being in it is the whole reason
 *    a weight conclusion has anything to attach to.
 *  - **The 60-day fold rides along** (`syl-t9tj.2.7`). It costs no turn and
 *    wants the same moment — the small hours, when the phone is not uploading.
 */
function buildHealthReview(
  config: SylConfig,
  deps: ServiceDependencies,
  clock: Clock,
  options: StartSylOptions,
  database: SylDatabase,
): HealthReview {
  const claudeBin = options.turn?.claudeBin;
  return new HealthReview({
    samples: deps.health,
    hers: deps.memory.hers,
    log: deps.memory.dreams,
    tz: config.quietHours.tz,
    clock,
    entities: () => entityLabels(database),
    fold: () => {
      downsampleHealth({ db: database.handle, tz: config.quietHours.tz, clock });
    },
    ...(options.runner === undefined ? {} : { runTurn: options.runner }),
    ...(claudeBin === undefined ? {} : { turnOptions: { claudeBin } }),
  });
}

/**
 * The things she may say a conclusion is *about*, as the graph spells them.
 *
 * Entity kinds only — `remember()` resolves `about` against those and refuses
 * to hang a conclusion off another claim, because a claim about a claim builds
 * a chain of inference nobody can read back. Bounded, because this is text that
 * goes into a prompt and a graph of ten thousand nodes must not become a
 * ten-thousand-line one.
 */
function entityLabels(database: SylDatabase): readonly string[] {
  const rows = database.handle
    .prepare(
      `SELECT label FROM memory_nodes
        WHERE tier = 'hot' AND kind IN (${ENTITY_NODE_KINDS.map(() => "?").join(", ")})
        ORDER BY updated_at DESC, id LIMIT 200`,
    )
    .all(...ENTITY_NODE_KINDS);
  return rows.map((row) => (row as unknown as { label: string }).label);
}

/** Syl, up: the store, the socket, and the loop that makes reminders arrive. */
export interface RunningSyl {
  readonly database: SylDatabase;
  readonly deps: ServiceDependencies;
  /**
   * Syl's own credential for this process's lifetime.
   *
   * Carried here so the tool wiring can reach it and nothing else can. It is
   * deliberately absent from `startupFields` and `startupLines`: a token in the
   * rotated JSON log is a token on disk, which is the one place this credential
   * is never allowed to be.
   */
  readonly agentKey: AgentCredential;
  readonly service: RunningService;
  readonly runtime: DeliveryRuntime;
  /** The lines to print. Returned rather than printed, so a test can read them. */
  readonly startupLines: readonly string[];
  /**
   * The same start, as fields rather than prose.
   *
   * This is the record that goes into the rotated JSON log, and it is what
   * anyone will actually query six months from now. `credentialSource` is in
   * here for the reason given on `describeStartup`.
   */
  readonly startupFields: Readonly<Record<string, unknown>>;
  /** What the APNs environment assertion concluded. */
  readonly push: PushEnvironmentAssertion;
  /** Stop the loop, then the socket. Leaves the database open. */
  close(): Promise<void>;
}

/**
 * Start the whole of Syl.
 *
 * **This is what `main` is.** `syl-md5`: the six lines that decide whether
 * reminders run on the Commander's machine used to live inside `main`, which
 * reads `process.env`, binds the real port and returns nothing — so no test
 * could call it, and the most critical path in the system could only ever run
 * for the first time in front of him. They are here now, and every journey
 * boots through this function.
 *
 * Order is load-bearing and each step is here rather than in `bootstrap`
 * because it needs the one before it:
 *
 * 1. the socket, so the service can answer before it starts working;
 * 2. `ensureContentIngestionJob`, **before** the first tick, so that tick
 *    already sees whatever was mid-ladder when the process last died;
 * 3. `runner.start()`, awaited — awaiting it means every instant that passed
 *    while the machine was down has been considered before the service claims
 *    to be up. A runner that starts scheduling before it has looked at what it
 *    missed silently swallows whatever was due.
 */
export async function startSyl(
  config: SylConfig,
  options: StartSylOptions = {},
): Promise<RunningSyl> {
  const { database, deps: bootstrapped, agent, agentKey, hands, warmLanes, laneSizes, titler } =
    bootstrap(config, options);
  const delivery = options.delivery ?? {};
  const clock = delivery.clock ?? options.clock ?? systemClock;

  // Before the port is bound, because a refusal has to be a refusal. A service
  // that binds, answers health checks and then declines to push is exactly the
  // silent failure this assertion exists to prevent.
  //
  // `pushConfigured` is read from the same environment the runtime will read,
  // not from `process.env`, so a test that redirects APNs is asserting about
  // the credentials it actually supplied.
  const deliveryEnv = delivery.env ?? process.env;
  let push: PushEnvironmentAssertion;
  let deps: ServiceDependencies;
  try {
    const pushConfigured = apnsCredentialsFromEnv(deliveryEnv) !== null;
    push = assertPushEnvironment(
      assessPushEnvironment({
        declared: config.pushEnvironment,
        nodeEnv: config.nodeEnv,
        pushConfigured,
        allowSandbox: config.allowSandboxPush,
        registered: bootstrapped.devices.targets(),
      }),
    );
    deps = {
      ...bootstrapped,
      probes: [
        ...(bootstrapped.probes ?? []),
        pushEnvironmentProbe({
          environment: push.environment,
          pushConfigured,
          targets: () => bootstrapped.devices.targets(),
        }),
        tailnetCertProbe({ path: config.certStatusPath, now: () => clock() }),
      ],
    };
  } catch (error) {
    // The store was opened by `bootstrap` a few lines up. Leaving it open on a
    // refused start leaks a WAL and, in a test suite, a file handle per case.
    database.close();
    // Nothing has taken a turn yet, so there is no child to kill — but the
    // router is closed anyway rather than relying on that remaining true. A
    // refused start is exactly where a half-built service gets abandoned.
    await warmLanes.close();
    throw error;
  }

  const service = await startServer(config, deps);

  // HER HANDS, DECLARED — and this is the earliest moment it can be done.
  //
  // The declaration has to carry two things nothing knew a moment ago: the
  // PORT, which is the kernel's answer and is `0` in the configuration of every
  // test, and her CREDENTIAL, which `agent-key.ts` mints fresh on every boot
  // because the previous plaintext died with the previous process. So the file
  // is written after the listener exists and before anything can take a turn —
  // `bootstrap` decided the path, this decides the contents, and the commander
  // lane was handed the path rather than the file.
  //
  // `127.0.0.1` rather than `config.host`: she talks to loopback whatever the
  // service binds. Her credential must never leave the machine it was minted
  // on, not even to the tailnet, which is not a boundary between his own
  // devices. `tools/client.ts` refuses a non-loopback base at construction;
  // this is the same rule where the value is chosen.
  const handsHome = sylHome(config);
  if (handsHome !== undefined) {
    writeToolConfig({
      home: handsHome,
      baseUrl: `http://127.0.0.1:${String(portOf(service))}${API_BASE_PATH}`,
      token: agentKey.token,
      tz: config.quietHours.tz,
    });
  }

  ensureContentIngestionJob(deps.jobs, clock());
  // The dream, on a clock at last (`syl-cbb`). One row, a `wall_clock` trigger
  // in the Commander's own zone, and a `once_per_window` catch-up over the
  // quiet window — so it runs in the gap and, if it is missed, waits for the
  // next gap rather than spending turns at breakfast.
  const dreamSchedule = { tz: config.quietHours.tz, quiet: config.quietHours.quiet };
  const dreamJob = ensureNightlyDreamJob(deps.jobs, dreamSchedule, clock());
  // The hourly self-ping, on the Commander's own lane since his ruling of
  // 2026-08-11. An interval rather than a wall clock, so it never
  // becomes a third fixed slot beside the morning agenda and the evening review.
  const heartbeatSchedule = { tz: config.quietHours.tz, quiet: config.quietHours.quiet };
  const heartbeatJob = ensureHeartbeatJob(deps.jobs, heartbeatSchedule, clock());
  // The morning brief, which nothing had ever scheduled. A `wall_clock` trigger
  // in his own zone, a quarter of an hour ahead of the note that announces it,
  // so the brief exists before he is told it does.
  const agendaSchedule = { tz: config.quietHours.tz, quiet: config.quietHours.quiet };
  const agendaJob = ensureMorningAgendaJob(deps.jobs, agendaSchedule, clock());
  // Coming back to look at a render she started. Scheduled from NOW rather than
  // an interval out: its trigger is an event and computes no instant of its
  // own, so a row defined without one is a row `due` never returns — and a
  // render started in the first minutes of a boot would be stranded with
  // nothing anywhere to notice.
  const renderReviewJob = ensureRenderReviewJob(deps.jobs, clock());

  const runtime = createDeliveryRuntime({
    jobs: deps.jobs,
    reminders: deps.reminders,
    outbox: deps.outbox,
    devices: deps.devices,
    // The third presence seam, and the last one made here (`syl-8l7`). The
    // socket says whether anyone is watching, the conversation service says
    // whether a turn is open, and the delivery loop is the only thing that
    // knows a notification actually broke through to him.
    presence: deps.presence,
    handlers: new Map([
      [
        "content_ingestion",
        createContentIngestionHandler({ intake: deps.intake, queue: deps.intakeQueue }),
      ],
      [
        "nightly_consolidation",
        createNightlyDreamHandler({
          log: deps.memory.dreams,
          ...dreamSchedule,
          judge: () => buildDreamJudge(config, deps, clock, options, database),
        }),
      ],
      [
        "heartbeat",
        createHeartbeatHandler({
          // HIS THREAD, resumed — the Commander's ruling of 2026-08-11, argued
          // where `LANES` is declared. The hour decides whether to say
          // something to him and what it should sound like when it arrives, and
          // both of those are read out of the conversation.
          //
          // `agent` itself rather than a lane view: this agent's default lane
          // IS `commander`, and a view of it would be a second object standing
          // for the same thread.
          voice: agent,
          // WHAT HIS THREAD COSTS, so the hour can sweep it while he sleeps.
          //
          // The hour is the scheduled visitor to his lane and therefore the
          // place a 104-second compaction can be taken without anybody waiting
          // on it. `harness/compaction.ts` holds every gate — over budget,
          // quiet hours, idle lane — and refuses on an unknown size.
          contextSizes: laneSizes,
          // The ledger is the runs table: how often she has reached him today
          // is a query over runs of this very job, in his zone, resetting with
          // the local day for free. No new store, and nothing to migrate.
          jobs: deps.jobs,
          ...heartbeatSchedule,
          // A failed hour is silent to him and loud here.
          ...(options.logger === undefined ? {} : { log: options.logger }),
        }),
      ],
      [
        RENDER_REVIEW_KIND,
        createRenderReviewHandler({
          // HIS THREAD, resumed. Same ruling as the hour: whether a clip is
          // worth him stopping for, and what she says when she sends it, are
          // judgements made out of the conversation.
          voice: agent,
          watches: deps.renderWatches,
          // Two readers, never the service: a pass deciding whether the last
          // render was any good must not be able to start another one.
          renders: deps.renders,
          // The idempotency guard. A wake that sent and then died comes back to
          // a render he already has, and this is what stops it sending twice.
          sendings: deps.sendings,
          // The ledger, shared with the hour: a render she sends spends from
          // the same day's allowance an hour that reaches him does.
          jobs: deps.jobs,
          tz: config.quietHours.tz,
          quiet: config.quietHours.quiet,
          // A review that died, and one that was given up on, are reported
          // here and nowhere near him.
          ...(options.logger === undefined ? {} : { log: options.logger }),
        }),
      ],
      [
        "morning_agenda",
        createMorningAgendaHandler({
          // HIS THREAD, resumed — *"the morning routine update should also be
          // on the same lane for now"*, the Commander, 2026-08-11, extending
          // the same ruling to the brief.
          voice: agent,
          ...agendaSchedule,
          // A morning that composed nothing, and a morning that died, are both
          // reported here and nowhere near him.
          ...(options.logger === undefined ? {} : { log: options.logger }),
        }),
      ],
    ]),
    clock,
    ...(delivery.timers === undefined ? {} : { timers: delivery.timers }),
    ...(delivery.origins === undefined ? {} : { origins: delivery.origins }),
    ...(delivery.env === undefined ? {} : { env: delivery.env }),
    ...(delivery.warn === undefined ? {} : { warn: delivery.warn }),
    ...(delivery.onError === undefined ? {} : { onError: delivery.onError }),
  });
  await runtime.runner.start();

  // Naming sendings for the grid: a minute from now, then every ten minutes,
  // and sooner after each new one. Beside the runner rather than in it — the
  // job catalogue is closed in the database, and `jobs/sending-title-job.ts`
  // says why that is the right trade for a label rather than a promise.
  titler.start();

  // HER FACE'S OWN LIFECYCLE, WHICH NOTHING HAD EVER STARTED. `createFaceRuntime`
  // has exposed `start()`/`stop()` since `syl-chzl.3`, and no call site called
  // either — so in the live service the idle reaper never ran and the guard
  // never learned what today had already cost. It mattered less while the
  // transport was `NO_TRANSPORT` and there was no room to leave; with a real
  // one (`syl-chzl.7.5`) the reaper is the backstop that actually disconnects,
  // and the ledger seed is what stops a restart re-opening the day's budget.
  //
  // The backstop, not the mechanism: the phone closes the session when he
  // leaves, and everything the reaper catches billed for the length of its
  // interval.
  deps.face.start();

  // A pairing code is only printed when there is nothing paired. Printing one
  // on every boot would train the Commander to ignore it, and a code shown
  // repeatedly is a code that is eventually shown to somebody else.
  const startup = needsPairingCode(deps.keys)
    ? describeStartup(config, { pairingCode: deps.keys.issuePairingCode().code })
    : describeStartup(config);

  const power = assessPower();
  // Looked at once, for the startup lines. The route re-checks per request, so
  // this is a report rather than a decision — a build that lands while the
  // service is running still serves.
  const admin = inspectAdminBundle(config.adminDir);

  return {
    database,
    deps,
    agentKey,
    service,
    runtime,
    push,
    startupLines: [
      ...startup,
      // Where she thinks and what she can reach from there, said out loud, once
      // per boot — and BOTH halves derived. `hands` is the declaration
      // `bootstrap` resolved and gave the commander lane, so the notice cannot
      // drift from the turn the way the old constant "no MCP" did (`syl-009.9`).
      ...describeContainer(sylHome(config), hands),
      ...describeRuntime(runtime),
      // Re-read: `ensureNightlyDreamJob` returns the row as it was found, and
      // the runner's first tick has already run since then.
      ...describeDream(deps.jobs.get(dreamJob.id) ?? dreamJob, dreamSchedule),
      // Re-read for the same reason the dream is: the runner's first tick has
      // already run since `ensureHeartbeatJob` returned the row.
      ...describeHeartbeat(deps.jobs.get(heartbeatJob.id) ?? heartbeatJob, heartbeatSchedule),
      // Re-read for the same reason.
      ...describeAgenda(deps.jobs.get(agendaJob.id) ?? agendaJob, agendaSchedule),
      // Re-read for the same reason.
      ...describeRenderReview(deps.jobs.get(renderReviewJob.id) ?? renderReviewJob),
      ...describePushEnvironment(push, { pushConfigured: runtime.pushEnabled }),
      ...describePower(power),
      ...describeAdmin(admin),
    ],
    startupFields: {
      version: config.version,
      nodeEnv: config.nodeEnv,
      host: config.host,
      port: config.port,
      databasePath: config.databasePath,
      // The room she thinks in, as a field rather than as prose — this is the
      // one a log query six months from now can group on, and the one whose
      // absence meant nobody could answer "where do her turns run?" without
      // reading a launchd plist.
      turnHome: sylHome(config) ?? process.cwd(),
      credentialSource: config.credentialSource,
      subscriptionRails: config.subscriptionRails,
      timeZone: config.quietHours.tz,
      quietHours: `${config.quietHours.quiet.start}-${config.quietHours.quiet.end}`,
      pushEnabled: runtime.pushEnabled,
      pushEnvironment: push.environment,
      pushEnvironmentDeclared: push.declared,
      powerOk: power.ok,
      adminDir: admin.root,
      adminBundlePresent: admin.present,
    },
    close: async () => {
      // The loop first. A tick that begins while the socket is closing has
      // nothing to gain and a database underneath it that may be going away.
      await runtime.stop();
      // The titler next, for the same reason: a pass mid-turn finishes that
      // turn and writes nothing more, before the database goes away.
      await titler.stop();
      // Then her face: stop the reaper and LEAVE EVERY ROOM. A shutdown that
      // leaves a participant of ours in a live LiveKit room is the idle leak
      // wearing its last hat — nothing on this machine is holding it any more,
      // and only the provider's cap would end it.
      await deps.face.stop();
      await service.close();
      // HER WARM PROCESS, LAST — `syl-u72z`. Order is the whole of it: the line
      // above drains the chat, so a turn that is one second from finishing
      // still finishes. Killing the process first would fail his last message
      // to save two seconds of shutdown.
      //
      // And it must happen at all. A `claude` held open across turns is a child
      // of THIS process; without this line a stop leaves it resident on his
      // machine, reparented to init, holding his conversation, answering
      // nobody — and launchd's `KeepAlive` starts another service beside it a
      // moment later. One leak per restart, invisible to every check we have.
      await warmLanes.close();
    },
  };
}

/**
 * Process entry point.
 *
 * Everything interesting is in `startSyl`, which a test can call. What is left
 * here is the three things that are genuinely process-level and cannot be:
 * opening the log file, honouring `SIGTERM`, and deciding what an unstartable
 * configuration does to the exit code.
 *
 * `EX_CONFIG` (78) rather than 1 on a bad configuration, because launchd's
 * `KeepAlive` will restart this immediately and forever; a distinct code is
 * what tells the difference between "it crashed" and "it will crash again in
 * ten seconds until somebody edits a plist" when reading `launchctl print`.
 */
export async function main(options: { readonly logger?: Logger } = {}): Promise<RunningSyl> {
  const config = loadConfig();
  const logger = options.logger ?? createLogger({ directory: config.logDirectory });

  /**
   * What a shutdown closes, late-bound — because the HANDLERS have to be
   * installed before there is anything to close.
   *
   * This used to run after `startSyl`, which was a real hole rather than a
   * stylistic detail. `startSyl` starts the HTTP listener, so between it
   * returning and this line the service ANSWERED HEALTH CHECKS while a
   * `SIGTERM` still took Node's default action and killed it outright.
   * Readiness advertised a guarantee that was not yet true.
   *
   * It showed up as `expected 143 to be +0` in the process-level test —
   * intermittently, and only under load, because load is what widens the
   * window. Installing first collapses it: by the time anything can observe
   * the service at all, the signal is already honoured.
   *
   * A signal arriving while `startSyl` is still constructing therefore finds a
   * no-op close and exits promptly, which is correct — there is no in-flight
   * work to drain, and exiting 0 beats dying by signal.
   */
  let close = async (): Promise<void> => undefined;

  installShutdownHandlers({
    close: () => close(),
    log: (event, fields) => {
      logger.log(event === "shutdown.complete" || event === "shutdown.begin" ? "info" : "error", event, fields);
    },
  });

  const syl = await startSyl(config, { logger });

  close = async () => {
    await syl.close();
    syl.database.close();
    // The logger is deliberately left open. Closing it here closed the file
    // descriptor *before* `shutdown.complete` was written, so the log ended
    // at `shutdown.begin` and every clean stop was indistinguishable from a
    // hang. Found by the process-level test, which is the only place it was
    // visible. `process.exit` flushes and closes it a moment later.
  };

  logger.info("service.start", { ...syl.startupFields, logPath: logger.path });
  for (const line of syl.startupLines) {
    const level = line.includes("WARNING") ? "warn" : "info";
    logger.log(level, "service.notice", { message: line });
  }

  return syl;
}

/** Run `main`, and turn anything it throws into an exit code and a line. */
async function runAsEntryPoint(): Promise<void> {
  try {
    await main();
  } catch (error) {
    // Straight to stderr rather than through the logger: the failures that land
    // here are configuration failures, and `loadConfig` throwing is the reason
    // there is no logger to use.
    console.error(error instanceof Error ? error.message : String(error));
    process.exit(78);
  }
}

// Run only when executed directly, so importing this module in a test starts
// nothing.
if (process.argv[1] !== undefined && process.argv[1] === fileURLToPath(import.meta.url)) {
  await runAsEntryPoint();
}
