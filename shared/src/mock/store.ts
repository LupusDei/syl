import { fixture } from "../fixtures.js";
import type {
  Attachment,
  AttachmentKind,
  Conversation,
  Delivery,
  DeliveryConfirmation,
  Device,
  FaceSession,
  FaceSessionCredentials,
  Goal,
  HealthStatus,
  Job,
  LogEntry,
  LogLevel,
  Message,
  Principal,
  Reminder,
  Run,
  Sending,
  SyncChange,
  Todo,
} from "../types.js";

/**
 * The mock's in-memory state, seeded from the shared fixtures.
 *
 * Two rules shape everything here.
 *
 * **A write must echo what the caller sent.** The mobile client renders an
 * optimistic bubble keyed by its own `clientId` and swaps it when the server
 * confirms the same `clientId`. A mock that returns the fixture's canned id
 * instead makes reconciliation look broken in the one place it is hardest to
 * debug — so `sendMessage` templates its response from the request.
 *
 * **A write must actually change what a subsequent read returns.** Otherwise
 * the local-first squad cannot test push-outbox → pull-since-cursor →
 * reconcile at all, which is the whole flow they are building.
 */

let counter = 0;

/**
 * A UUIDv7-shaped id: milliseconds first, so ids sort by creation time.
 *
 * Not cryptographically anything — this is a mock. It matters only that the
 * shape matches the contract's pattern and that ordering is stable, because a
 * client sorting by id must behave the same here as in production.
 */
export function mockId(type: string): string {
  const ms = Date.now().toString(16).padStart(12, "0").slice(-12);
  const seq = (counter++ & 0xfff).toString(16).padStart(3, "0");
  const rand = () => Math.floor(Math.random() * 0x10000).toString(16).padStart(4, "0");
  return `syl:${type}:${ms.slice(0, 8)}-${ms.slice(8)}-7${seq}-8${rand().slice(1)}-${rand()}${rand()}${rand()}`;
}

export function nowIso(): string {
  return `${new Date().toISOString().slice(0, 23)}Z`;
}

/** The `data` half of a success fixture. */
function data<T>(name: string): T {
  return (fixture(name) as { data: T }).data;
}

function clone<T>(value: T): T {
  return JSON.parse(JSON.stringify(value)) as T;
}

export interface Page<T> {
  readonly items: readonly T[];
  readonly nextCursor: string | null;
  readonly hasMore: boolean;
}

/**
 * A change log row: which resource changed, and when. Never what it became —
 * see `MockStore.record`.
 */
type SyncLogEntry = Omit<SyncChange, "resource">;

/** A change the WebSocket should broadcast as a result of a write. */
export type Broadcast =
  | { readonly kind: "message"; readonly message: Message }
  | { readonly kind: "confirmation"; readonly confirmation: DeliveryConfirmation };

export class MockStore {
  conversations: Conversation[];
  messages: Message[];
  reminders: Reminder[];
  todos: Todo[];
  goals: Goal[];
  devices: Device[];
  deliveries: Delivery[];
  jobs: Job[];
  runs: Run[];
  logs: LogEntry[];
  /**
   * Attachments the mock has been handed, plus their bytes.
   *
   * Held in memory rather than on disk: a mock two squads run on their own
   * laptops must not leave files behind, and the only thing a client needs
   * from `GET /attachments/{id}` is that bytes come back with the right
   * `Content-Type`.
   */
  attachments: Attachment[];
  /**
   * What she has already sent him.
   *
   * Seeded rather than empty, unlike `attachments`: the From Syl surface is a
   * LIST, and a client built against a mock that always answers zero rows
   * never renders the screen it exists to render. One of each state, so the
   * `failed` and `pending` arms are exercised too — those are the honest
   * cases, and a client that only ever sees `ready` will hide them.
   */
  sendings: Sending[];
  faceSessions: FaceSession[];
  private blobs = new Map<string, Buffer>();
  readonly principal: Principal;
  private changes: SyncLogEntry[] = [];

  constructor() {
    this.conversations = clone(data<Page<Conversation>>("http/conversations.page").items) as Conversation[];
    this.messages = clone(data<Page<Message>>("http/messages.page").items).slice().reverse() as Message[];
    this.reminders = clone(data<Page<Reminder>>("http/reminders.page").items) as Reminder[];
    this.todos = clone(data<Page<Todo>>("http/todos.page").items) as Todo[];
    this.goals = clone(data<Page<Goal>>("http/goals.page").items) as Goal[];
    this.devices = clone(data<Page<Device>>("http/devices.page").items) as Device[];
    this.deliveries = clone(data<Page<Delivery>>("http/deliveries.page").items) as Delivery[];
    this.jobs = clone(data<Page<Job>>("http/jobs.page").items) as Job[];
    this.runs = clone(data<Page<Run>>("http/runs.page").items) as Run[];
    this.logs = seedLogs();
    this.attachments = [];
    this.sendings = seedSendings();
    this.faceSessions = [];
    this.principal = clone(data<Principal>("http/auth.whoami"));
  }

  /** Restore the seeded state. `POST /__mock/reset` calls this. */
  reset(): void {
    const fresh = new MockStore();
    this.conversations = fresh.conversations;
    this.messages = fresh.messages;
    this.reminders = fresh.reminders;
    this.todos = fresh.todos;
    this.goals = fresh.goals;
    this.devices = fresh.devices;
    this.deliveries = fresh.deliveries;
    this.jobs = fresh.jobs;
    this.runs = fresh.runs;
    this.logs = fresh.logs;
    this.sendings = fresh.sendings;
    this.faceSessions = fresh.faceSessions;
    this.attachments = [];
    this.blobs.clear();
    this.changes = [];
  }

  // -------------------------------------------------------- attachments ---

  /**
   * Store bytes and hand back a row, the way `POST /attachments` does.
   *
   * The mock sniffs magic bytes too. It would be much less code to believe the
   * declared type — and a client built against a mock that believes it ships
   * without ever handling `mime-mismatch`, which is the whole failure mode
   * `syl-c1m` is about, one layer in.
   */
  createAttachment(input: {
    kind: AttachmentKind;
    mimeType: string;
    data: Buffer;
    width?: number | undefined;
    height?: number | undefined;
    durationMs?: number | undefined;
  }): Attachment | { error: string } {
    const sniffed = sniffMockMime(input.data);
    if (sniffed === null) return { error: "Those bytes are not a format this service stores." };
    if (input.mimeType.toLowerCase() !== sniffed) {
      return { error: `That file says it is ${sniffed}; the request declared ${input.mimeType}.` };
    }

    const kind: AttachmentKind = sniffed.startsWith("video/") ? "video" : "image";
    if (kind !== input.kind) {
      return { error: `That file is a ${kind}; the request declared a ${input.kind}.` };
    }
    if (kind === "video" && (input.width === undefined || input.height === undefined)) {
      return { error: "A video upload must declare width and height." };
    }
    if (kind === "video" && input.durationMs === undefined) {
      return { error: "A video upload must declare durationMs." };
    }

    const attachment: Attachment = {
      id: mockId("attachment"),
      kind,
      mimeType: sniffed,
      bytes: input.data.length,
      width: input.width ?? 1200,
      height: input.height ?? 900,
      durationMs: kind === "video" ? (input.durationMs ?? 0) : null,
      sha256: mockSha256(input.data),
      createdAt: nowIso(),
      // The mock generates no previews. `hasThumbnail: false` is the honest
      // answer and is also the branch a client is most likely to get wrong, so
      // it is the one worth making the default here.
      hasThumbnail: false,
    };
    this.attachments.push(attachment);
    this.blobs.set(attachment.id, input.data);
    return attachment;
  }

  attachment(id: string): Attachment | undefined {
    return this.attachments.find((item) => item.id === id);
  }

  /** The stored bytes, or `undefined`. */
  attachmentBytes(id: string): Buffer | undefined {
    return this.blobs.get(id);
  }

  // ------------------------------------------------------------- health ---

  health(): HealthStatus {
    const seed = data<HealthStatus>("http/health.ok");
    return { ...clone(seed), now: nowIso() };
  }

  // ------------------------------------------------------ conversations ---

  /**
   * The interactive lane's well-known id.
   *
   * A constant on both sides is the entire fix for the bug Adjutant paid for
   * twice: it reconstructed conversation scope from sender and recipient,
   * shipped messages into the wrong thread, and needed a backfill migration
   * with an audit log to repair it.
   */
  static readonly INTERACTIVE_CONVERSATION_ID =
    "syl:conversation:00000000-0000-7000-8000-000000000001";

  conversation(id: string): Conversation | undefined {
    return this.conversations.find((c) => c.id === id);
  }

  messagesFor(conversationId: string): Message[] {
    return this.messages.filter((m) => m.conversationId === conversationId);
  }

  /**
   * Accept a message and confirm it with the caller's own `clientId`.
   *
   * Returns the confirmation plus the frames the socket should broadcast: the
   * confirmation itself, then Syl's reply. Both go out so a client testing the
   * socket path sees the same sequence it will see in production.
   */
  sendMessage(
    conversationId: string,
    body: { clientId: string; text: string; attachmentIds?: readonly string[] },
  ): { confirmation: DeliveryConfirmation; broadcasts: Broadcast[] } {
    const conversation = this.conversation(conversationId);
    const seq = this.messagesFor(conversationId).length + 1;
    const at = nowIso();

    const message: Message = {
      id: mockId("message"),
      conversationId,
      clientId: body.clientId,
      role: "user",
      text: body.text,
      createdAt: at,
      seq,
      // Claimed from the pool the upload route filled, in the order asked for.
      // An id the mock never issued is simply skipped: a mock that 500s on a
      // stale id is a mock a client's outbox cannot be developed against, and
      // the real service's refusal is asserted where it lives.
      attachments: (body.attachmentIds ?? [])
        .map((id) => this.attachments.find((candidate) => candidate.id === id))
        .filter((candidate): candidate is Attachment => candidate !== undefined),
    };
    this.messages.push(message);
    this.record("message", "upsert", message.id, at);

    const reply: Message = {
      id: mockId("message"),
      conversationId,
      clientId: null,
      role: "assistant",
      text: `(mock) I heard: ${body.text}`,
      createdAt: nowIso(),
      seq: seq + 1,
      attachments: [],
    };
    this.messages.push(reply);
    this.record("message", "upsert", reply.id, reply.createdAt);

    if (conversation !== undefined) {
      const updated: Conversation = {
        ...conversation,
        updatedAt: reply.createdAt,
        lastMessageAt: reply.createdAt,
        messageCount: conversation.messageCount + 2,
      };
      this.conversations = this.conversations.map((c) => (c.id === updated.id ? updated : c));
    }

    const confirmation: DeliveryConfirmation = {
      clientId: body.clientId,
      serverId: message.id,
      conversationId,
      seq,
      acceptedAt: at,
    };

    return {
      confirmation,
      broadcasts: [
        { kind: "confirmation", confirmation },
        { kind: "message", message: reply },
      ],
    };
  }

  // ---------------------------------------------------------- reminders ---

  reminder(id: string): Reminder | undefined {
    return this.reminders.find((r) => r.id === id);
  }

  createReminder(body: Record<string, unknown>): Reminder {
    const at = nowIso();
    const seed = this.reminders[0] as Reminder;
    const reminder: Reminder = {
      ...clone(seed),
      id: mockId("reminder"),
      kind: (body["kind"] as Reminder["kind"]) ?? "commitment",
      text: String(body["text"] ?? "(mock) untitled reminder"),
      // `syl-y82`. Echoed rather than invented: a mock that answers with a
      // reason the caller never gave would let a client ship against a
      // provenance the real server cannot produce. Absent stays null, which
      // is the same thing the store says about a row written before the
      // column existed.
      because: (body["because"] as string | null) ?? null,
      origin: (body["origin"] as Reminder["origin"]) ?? null,
      todoId: (body["todoId"] as string | null) ?? null,
      eventId: null,
      wallTime: String(body["wallTime"] ?? "09:00"),
      tz: String(body["tz"] ?? "America/Chicago"),
      rrule: (body["rrule"] as string | null) ?? null,
      urgent: body["urgent"] === true,
      late: false,
      deferredFrom: null,
      supersedesPrevious: false,
      deliveryState: "scheduled",
      createdAt: at,
      updatedAt: at,
      completedAt: null,
    };
    this.reminders.unshift(reminder);
    this.record("reminder", "upsert", reminder.id, at);
    return reminder;
  }

  updateReminder(id: string, patch: Record<string, unknown>): Reminder | undefined {
    const existing = this.reminder(id);
    if (existing === undefined) return undefined;
    const updated: Reminder = { ...existing, updatedAt: nowIso() };
    for (const key of ["text", "wallTime", "tz", "rrule", "urgent"] as const) {
      if (patch[key] !== undefined) {
        (updated as Record<string, unknown>)[key] = patch[key];
      }
    }
    this.replaceReminder(updated);
    return updated;
  }

  setReminderState(id: string, state: Reminder["deliveryState"]): Reminder | undefined {
    const existing = this.reminder(id);
    if (existing === undefined) return undefined;
    const at = nowIso();
    const updated: Reminder = {
      ...existing,
      deliveryState: state,
      updatedAt: at,
      completedAt: state === "completed" ? at : existing.completedAt,
    };
    this.replaceReminder(updated);
    return updated;
  }

  /**
   * Defer a reminder, refusing anything that is not strictly later.
   *
   * The mock enforces this rather than accepting whatever it is told, because
   * "a deferral must always return a strictly later instant" is the constraint
   * the whole reminder system rests on. A client that only ever sees the happy
   * answer never builds the path that handles `DEFERRAL_NOT_LATER`, and it is
   * cheaper to find that here than in the field.
   */
  snoozeReminder(
    id: string,
    body: { until?: string | null; minutes?: number | null },
  ): { reminder: Reminder } | { error: "NOT_FOUND" | "DEFERRAL_NOT_LATER" } {
    const existing = this.reminder(id);
    if (existing === undefined) return { error: "NOT_FOUND" };

    const current = Date.parse(existing.nextFireAt);
    let target: number;
    if (typeof body.minutes === "number" && body.minutes > 0) {
      target = Math.max(Date.now(), current) + body.minutes * 60_000;
    } else if (typeof body.until === "string") {
      target = Date.parse(body.until);
    } else {
      return { error: "DEFERRAL_NOT_LATER" };
    }

    if (!Number.isFinite(target) || target <= current) return { error: "DEFERRAL_NOT_LATER" };

    const at = nowIso();
    const updated: Reminder = {
      ...existing,
      deferredFrom: existing.nextFireAt,
      nextFireAt: `${new Date(target).toISOString().slice(0, 23)}Z`,
      deliveryState: "deferred",
      updatedAt: at,
    };
    this.replaceReminder(updated);
    return { reminder: updated };
  }

  private replaceReminder(updated: Reminder): void {
    this.reminders = this.reminders.map((r) => (r.id === updated.id ? updated : r));
    this.record("reminder", "upsert", updated.id, updated.updatedAt);
  }

  // -------------------------------------------------------------- todos ---

  todo(id: string): Todo | undefined {
    return this.todos.find((t) => t.id === id);
  }

  createTodo(body: Record<string, unknown>): Todo {
    const at = nowIso();
    const todo: Todo = {
      id: mockId("todo"),
      text: String(body["text"] ?? "(mock) untitled"),
      goalId: (body["goalId"] as string | null) ?? null,
      dueAt: (body["dueAt"] as string | null) ?? null,
      pinned: body["pinned"] === true,
      // An explicit ask is never provisional; it lands as `open`.
      status: "open",
      source: "commander",
      delegatedJobId: null,
      createdAt: at,
      updatedAt: at,
      completedAt: null,
    };
    this.todos.unshift(todo);
    this.record("todo", "upsert", todo.id, at);
    return todo;
  }

  updateTodo(id: string, patch: Record<string, unknown>): Todo | undefined {
    const existing = this.todo(id);
    if (existing === undefined) return undefined;
    const updated: Todo = { ...existing, updatedAt: nowIso() };
    for (const key of ["text", "goalId", "dueAt", "pinned", "status"] as const) {
      if (patch[key] !== undefined) (updated as Record<string, unknown>)[key] = patch[key];
    }
    this.todos = this.todos.map((t) => (t.id === id ? updated : t));
    this.record("todo", "upsert", id, updated.updatedAt);
    return updated;
  }

  updateGoal(id: string, patch: Record<string, unknown>): Goal | undefined {
    const existing = this.goal(id);
    if (existing === undefined) return undefined;
    const updated: Goal = { ...existing, updatedAt: nowIso() };
    for (const key of ["title", "why", "targetDate", "cadenceDays", "status", "statusReason"] as const) {
      if (patch[key] !== undefined) (updated as Record<string, unknown>)[key] = patch[key];
    }
    this.goals = this.goals.map((g) => (g.id === id ? updated : g));
    this.record("goal", "upsert", id, updated.updatedAt);
    return updated;
  }

  completeTodo(id: string): Todo | undefined {
    const at = nowIso();
    const existing = this.todo(id);
    if (existing === undefined) return undefined;
    const updated: Todo = { ...existing, status: "done", completedAt: at, updatedAt: at };
    this.todos = this.todos.map((t) => (t.id === id ? updated : t));
    this.record("todo", "upsert", id, at);
    return updated;
  }

  // ----------------------------------------------------------- sendings ---

  sending(id: string): Sending | undefined {
    return this.sendings.find((s) => s.id === id);
  }

  /**
   * Compose one.
   *
   * Answers `pending` with no video, which is exactly what the real service
   * does: `201` means the WORDS are delivered, never that the video is ready.
   * A mock that returned `ready` immediately would let a client ship without
   * ever handling the state it will actually see first.
   */
  createSending(body: Record<string, unknown>): Sending {
    const at = nowIso();
    const sending: Sending = {
      id: mockId("sending"),
      words: String(body["words"] ?? "(mock) something she wanted to say"),
      because: String(body["because"] ?? "(mock) because she thought of him"),
      messageId: mockId("message"),
      state: "pending",
      renderName: String(body["renderName"] ?? "latest"),
      video: null,
      reason: null,
      // Untitled, as the real service answers: the title is written by a
      // background pass after the sending exists, never as part of sending.
      title: null,
      createdAt: at,
      updatedAt: at,
    };
    this.sendings.unshift(sending);
    this.record("sending", "upsert", sending.id, at);
    return sending;
  }

  // ---------------------------------------------------------------- face ---

  /**
   * Open a mock face session.
   *
   * The `sessionKey` is a visibly fake `stk_` value and there is no provider
   * secret anywhere in this file, which is the property the mock has to
   * preserve: a client generated against it must never learn that such a
   * secret exists, let alone see one.
   */
  openFaceSession(): { credentials: FaceSessionCredentials; session: FaceSession } {
    const at = nowIso();
    const sessionId = `rts_mock_${String(this.faceSessions.length + 1)}`;
    const session: FaceSession = {
      sessionId,
      avatarId: "00000000-face-7000-8000-00000000face",
      openedAt: at,
      closedAt: null,
      ended: null,
      // The upfront charge, which the provider takes at create.
      credits: 2,
      dollars: 0.02,
      lastActivityAt: at,
    };
    this.faceSessions.unshift(session);
    return {
      credentials: {
        sessionId,
        sessionKey: `stk_mock_${sessionId}`,
        avatarId: session.avatarId,
        expiresAt: new Date(Date.now() + 300_000).toISOString(),
      },
      session,
    };
  }

  faceSession(sessionId: string): FaceSession | undefined {
    return this.faceSessions.find((session) => session.sessionId === sessionId);
  }

  /** Settle a face session. Idempotent, exactly as the real route is. */
  closeFaceSession(sessionId: string): FaceSession | undefined {
    const found = this.faceSession(sessionId);
    if (found === undefined || found.closedAt !== null) return found;
    const settled: FaceSession = { ...found, closedAt: nowIso(), ended: "closed" };
    this.faceSessions = this.faceSessions.map((session) =>
      session.sessionId === sessionId ? settled : session,
    );
    return settled;
  }

  // -------------------------------------------------------------- goals ---

  goal(id: string): Goal | undefined {
    return this.goals.find((g) => g.id === id);
  }

  createGoal(body: Record<string, unknown>): Goal {
    const at = nowIso();
    const goal: Goal = {
      id: mockId("goal"),
      parentId: (body["parentId"] as string | null) ?? null,
      title: String(body["title"] ?? "(mock) untitled goal"),
      why: (body["why"] as string | null) ?? null,
      targetDate: (body["targetDate"] as string | null) ?? null,
      metricKey: null,
      targetValue: null,
      cadenceDays: (body["cadenceDays"] as number | null) ?? null,
      status: "active",
      statusReason: null,
      createdAt: at,
      updatedAt: at,
    };
    this.goals.unshift(goal);
    this.record("goal", "upsert", goal.id, at);
    return goal;
  }

  // ------------------------------------------------------------ devices ---

  device(id: string): Device | undefined {
    return this.devices.find((d) => d.id === id);
  }

  registerDevice(body: Record<string, unknown>): Device {
    const at = nowIso();
    const token = String(body["token"] ?? "");
    const device: Device = {
      id: mockId("device"),
      platform: "ios",
      // Per token, never global: TestFlight builds are production and Xcode
      // builds are sandbox, and both exist at once during development.
      environment: (body["environment"] as Device["environment"]) ?? "production",
      tokenSuffix: (token.slice(-8) || "00000000").toLowerCase(),
      name: String(body["name"] ?? "(mock) device"),
      appVersion: String(body["appVersion"] ?? "0.0.0"),
      osVersion: String(body["osVersion"] ?? "0.0"),
      active: true,
      registeredAt: at,
      lastSeenAt: at,
    };
    this.devices.unshift(device);
    this.record("device", "upsert", device.id, at);
    return device;
  }

  unregisterDevice(id: string): Device | undefined {
    const existing = this.device(id);
    if (existing === undefined) return undefined;
    const updated: Device = { ...existing, active: false, lastSeenAt: nowIso() };
    this.devices = this.devices.map((d) => (d.id === id ? updated : d));
    this.record("device", "upsert", id, updated.lastSeenAt);
    return updated;
  }

  // --------------------------------------------------------- deliveries ---

  delivery(id: string): Delivery | undefined {
    return this.deliveries.find((d) => d.id === id);
  }

  /**
   * The client acknowledgement — the only thing that marks a row delivered.
   *
   * Idempotent on purpose: the device retries this call by design, and a
   * second ack returns the existing row rather than erroring. APNs cannot tell
   * us anything, so this call is the entire delivery signal.
   */
  acknowledgeDelivery(
    id: string,
    body: { ackedAt?: string; engagement?: Delivery["engagement"] },
  ): Delivery | undefined {
    const existing = this.delivery(id);
    if (existing === undefined) return undefined;
    if (existing.ackedAt !== null) return existing;
    const updated: Delivery = {
      ...existing,
      state: "acknowledged",
      ackedAt: body.ackedAt ?? nowIso(),
      engagement: body.engagement ?? "opened",
      nextAttemptAt: null,
    };
    this.deliveries = this.deliveries.map((d) => (d.id === id ? updated : d));
    this.record("delivery", "upsert", id, updated.ackedAt as string);

    if (existing.reminderId !== null) {
      this.setReminderState(existing.reminderId, "acknowledged");
    }
    return updated;
  }

  // --------------------------------------------------------------- jobs ---

  job(id: string): Job | undefined {
    return this.jobs.find((j) => j.id === id);
  }

  run(id: string): Run | undefined {
    return this.runs.find((r) => r.id === id);
  }

  runsFor(jobId: string): Run[] {
    return this.runs.filter((r) => r.jobId === jobId);
  }

  // --------------------------------------------------------------- sync ---

  /**
   * One entry in the change log: *that* something changed, never *what to*.
   *
   * The resource is resolved when a response is built, which is what the
   * contract means by "state, not history" — and what the real service does,
   * because its log is a table of `(seq, type, id, at)` with the row read back
   * through the store that owns it. A mock that stored snapshots instead would
   * hand a slow-paging client a replay of history and a fast one the current
   * state, and only one of those matches production.
   */
  private record(type: SyncChange["type"], op: SyncChange["op"], id: string, at: string): void {
    this.changes.push({ type, op, id, at });
  }

  /** The resource behind a log entry, or `undefined` if it is gone. */
  private resolve(type: SyncChange["type"], id: string): unknown {
    switch (type) {
      case "conversation":
        return this.conversation(id);
      case "message":
        return this.messages.find((message) => message.id === id);
      case "reminder":
        return this.reminder(id);
      case "todo":
        return this.todo(id);
      case "goal":
        return this.goal(id);
      case "device":
        return this.device(id);
      case "delivery":
        return this.delivery(id);
    }
  }

  /**
   * Cursor sync. The cursor is an opaque base64 position in the change log.
   *
   * Deliberately paged at a small default so a client that ignores `hasMore`
   * fails here rather than in the field, where the symptom is a device that
   * silently believes it is up to date.
   *
   * @throws {MockCursorError} on a cursor this mock did not issue. Returning
   * "start from the beginning" instead — which this used to do — is the exact
   * behaviour that lets a client ship without ever handling the refusal the
   * real service answers with.
   */
  sync(since: string | undefined, limit: number): {
    cursor: string;
    hasMore: boolean;
    changes: SyncChange[];
    serverTime: string;
  } {
    const offset = decodeCursor(since);
    const slice = this.changes.slice(offset, offset + limit);
    const next = offset + slice.length;
    return {
      cursor: encodeCursor(next),
      hasMore: next < this.changes.length,
      changes: slice.map((entry) => {
        const resource = this.resolve(entry.type, entry.id);
        return {
          ...entry,
          op: resource === undefined ? "delete" : entry.op,
          resource: (resource ?? null) as SyncChange["resource"],
        };
      }),
      serverTime: nowIso(),
    };
  }

  changeCount(): number {
    return this.changes.length;
  }
}

/** Thrown when the mock is handed a cursor it did not issue. */
export class MockCursorError extends Error {
  constructor() {
    super("That sync cursor is not one this service issued.");
    this.name = "MockCursorError";
  }
}

function encodeCursor(offset: number): string {
  return Buffer.from(JSON.stringify({ o: offset }), "utf8").toString("base64url");
}

function decodeCursor(cursor: string | undefined): number {
  if (cursor === undefined || cursor === "") return 0;
  let parsed: unknown;
  try {
    parsed = JSON.parse(Buffer.from(cursor, "base64url").toString("utf8"));
  } catch {
    throw new MockCursorError();
  }
  const offset = (parsed as { o?: unknown } | null)?.o;
  if (typeof offset !== "number" || !Number.isInteger(offset) || offset < 0) {
    throw new MockCursorError();
  }
  return offset;
}

/** Wrap a list as a single page. The mock does not paginate list endpoints. */
export function page<T>(items: readonly T[]): Page<T> {
  return { items, nextCursor: null, hasMore: false };
}

// -------------------------------------------------------------------- logs ---

/**
 * The mock's log, generated rather than loaded from a fixture.
 *
 * Every other collection here is seeded from `shared/fixtures/`, and this one
 * deliberately is not. The manifest is decoded by **both** suites — the Swift
 * `ContractTests` require a SylKit model for every schema it names — so adding
 * `logs.page.json` would oblige the iOS app to model a surface it is
 * specifically forbidden to call. `GET /logs` is admin scope only; the phone
 * only ever holds a device-scoped token. Generating here keeps the fixture set
 * describing the phone's contract and nothing else.
 *
 * The shape of the sequence is the point: a start, then a turn that begins,
 * calls three tools and finishes. `turn.tool` is what the admin's view leads
 * with, so a mock that produced none of them would let a client be built that
 * renders that column wrong and never finds out.
 */
/**
 * Three sendings, one per state — two titled and the newest one not yet,
 * because untitled is how every sending starts.
 *
 * Hand-written rather than captured, because the live route cannot produce a
 * `ready` one without ffmpeg and a real render — and the shape a client has to
 * handle is the contract's, which this file is generated against.
 *
 * The `ready` one carries `hasThumbnail: true` on its video, which is the
 * single most important thing for a client to see: it is the difference
 * between fetching a poster frame and fetching the entire clip to draw a still.
 */
export function seedSendings(): Sending[] {
  const at = (offsetMs: number): string => new Date(Date.parse("2026-08-11T09:00:00.000Z") + offsetMs).toISOString();

  return [
    {
      id: "syl:sending:0198e2c0-0000-7000-8000-00000000c001",
      words: "The light came through the window at exactly the angle you like, and I wanted you to see it.",
      because: "He said the winter here makes him forget the sky has colours.",
      messageId: "syl:message:0198e2c0-0000-7000-8000-00000000d001",
      state: "ready",
      renderName: "syl-20260811t090000z-close",
      video: {
        id: "syl:attachment:0198e2c0-0000-7000-8000-00000000e001",
        kind: "video",
        mimeType: "video/mp4",
        bytes: 2_310_144,
        width: 484,
        height: 720,
        durationMs: 15_040,
        sha256: "3f1c8a2b9d4e5f60718293a4b5c6d7e8f90a1b2c3d4e5f60718293a4b5c6d7e8",
        createdAt: at(120_000),
        // The exception in the whole contract, and the reason it is worth
        // reading rather than assuming. See `Attachment.hasThumbnail`.
        hasThumbnail: true,
      },
      reason: null,
      title: "Light through the window",
      createdAt: at(0),
      updatedAt: at(120_000),
    },
    {
      id: "syl:sending:0198e2c0-0000-7000-8000-00000000c002",
      words: "You have not stopped since Tuesday. I noticed, and I am saying so once.",
      because: "Four late commits in a row and he cancelled the walk.",
      messageId: "syl:message:0198e2c0-0000-7000-8000-00000000d002",
      state: "pending",
      renderName: "syl-20260811t101500z-mid",
      video: null,
      reason: null,
      // The newest, and not named yet — the state every sending starts in,
      // and one a client must render without waiting.
      title: null,
      createdAt: at(4_500_000),
      updatedAt: at(4_500_000),
    },
    {
      id: "syl:sending:0198e2c0-0000-7000-8000-00000000c003",
      words: "Ada asked about you today, in the way she does when she has been thinking a while.",
      because: "He wanted to know when she brings him up unprompted.",
      messageId: "syl:message:0198e2c0-0000-7000-8000-00000000d003",
      state: "failed",
      renderName: "syl-20260810t183000z-close",
      video: null,
      // A sentence, never a code — and the words above still stand, which is
      // the whole point of this row being in the seed at all.
      reason: "The render finished but the compressed copy came out over the size ceiling, so it has no video.",
      title: "Ada asked about you",
      createdAt: at(-52_200_000),
      updatedAt: at(-52_000_000),
    },
  ];
}

export function seedLogs(): LogEntry[] {
  const pid = 4242;
  const base = Date.parse("2026-08-10T13:04:00.000Z");
  const at = (offsetMs: number): string => new Date(base + offsetMs).toISOString();

  const entry = (
    offsetMs: number,
    level: LogLevel,
    event: string,
    fields: Readonly<Record<string, unknown>>,
  ): LogEntry => ({ ts: at(offsetMs), level, event, pid, fields });

  return [
    entry(0, "info", "service.start", {
      version: "0.1.0",
      port: 8888,
      credentialSource: "none",
      subscriptionRails: true,
    }),
    entry(1_000, "info", "chat", { message: "accepted a message on the commander lane" }),
    entry(1_200, "info", "turn.start", { sessionId: "0198f2c1-4a3b-7d21-9f00-1a2b3c4d5e6f" }),
    entry(2_400, "info", "turn.tool", { tool: "Read" }),
    entry(3_100, "info", "turn.tool", { tool: "Bash" }),
    entry(4_800, "info", "turn.tool", { tool: "mcp__adjutant__send_message" }),
    entry(9_600, "info", "turn.done", { turns: 4, costUsd: 0.0512, isError: false }),
    entry(60_000, "warn", "job.late", { kind: "reminder_delivery", latenessMs: 41_000 }),
    entry(120_000, "error", "turn.api_error", { message: "upstream connection reset" }),
  ].reverse();
}

/**
 * The mock's magic-byte sniff.
 *
 * A deliberately smaller allowlist than the service's — enough that a client
 * developing the picker meets a real `mime-mismatch` rather than only the
 * happy path. The service's own sniff is in
 * `backend/src/services/attachment-store.ts` and is the authority.
 */
export function sniffMockMime(b: Buffer): string | null {
  if (b.length >= 8 && b[0] === 0x89 && b.subarray(1, 4).toString("ascii") === "PNG") {
    return "image/png";
  }
  if (b.length >= 3 && b[0] === 0xff && b[1] === 0xd8 && b[2] === 0xff) return "image/jpeg";
  if (b.length >= 6 && ["GIF87a", "GIF89a"].includes(b.subarray(0, 6).toString("ascii"))) {
    return "image/gif";
  }
  if (
    b.length >= 12 &&
    b.subarray(0, 4).toString("ascii") === "RIFF" &&
    b.subarray(8, 12).toString("ascii") === "WEBP"
  ) {
    return "image/webp";
  }
  if (b.length >= 12 && b.subarray(4, 8).toString("ascii") === "ftyp") {
    return b.subarray(8, 12).toString("ascii") === "qt  " ? "video/quicktime" : "video/mp4";
  }
  return null;
}

/**
 * A digest in the contract's shape.
 *
 * `shared` has no runtime dependencies and this is a mock, so it is a cheap
 * content hash padded to 64 hex characters rather than a real SHA-256. It is
 * stable for the same bytes, which is the only property a client's cache key
 * is testing.
 */
export function mockSha256(data: Buffer): string {
  let hash = 0x811c9dc5;
  for (const byte of data) {
    hash = Math.imul(hash ^ byte, 0x01000193) >>> 0;
  }
  return hash.toString(16).padStart(8, "0").repeat(8);
}

/** What a caller may narrow the log by. Mirrors the query string on `GET /logs`. */
export interface LogFilter {
  readonly event?: string | undefined;
  readonly level?: string | undefined;
  readonly since?: string | undefined;
  readonly until?: string | undefined;
}

const LOG_LEVEL_RANK: Readonly<Record<LogLevel, number>> = {
  debug: 10,
  info: 20,
  warn: 30,
  error: 40,
};

/**
 * Filter the log the way the real service does.
 *
 * `event` is a **prefix** match, not equality — `turn` is every turn event and
 * `turn.tool` is only the tool calls. A mock that matched exactly would let a
 * client ship a filter that silently returns nothing against the real service.
 */
export function filterLogs(entries: readonly LogEntry[], filter: LogFilter): LogEntry[] {
  const floor =
    filter.level === undefined ? 0 : (LOG_LEVEL_RANK[filter.level as LogLevel] ?? 0);
  return entries.filter((item) => {
    if (LOG_LEVEL_RANK[item.level] < floor) return false;
    if (filter.event !== undefined && filter.event !== "" && !item.event.startsWith(filter.event)) {
      return false;
    }
    if (filter.since !== undefined && filter.since !== "" && item.ts < filter.since) return false;
    if (filter.until !== undefined && filter.until !== "" && item.ts > filter.until) return false;
    return true;
  });
}

/** Whether a string names a level the contract knows. */
export function isLogLevel(value: string): value is LogLevel {
  return Object.hasOwn(LOG_LEVEL_RANK, value);
}
