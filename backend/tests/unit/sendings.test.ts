import { mkdtempSync, rmSync, writeFileSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import type { ApiError, Sending } from "@syl/shared";
import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { createApp, type AppDependencies } from "../../src/index.js";
import type { RenderRecord } from "../../src/render/render-service.js";
import type { SylDatabase } from "../../src/services/database.js";
import { SendingService, type RenderSource } from "../../src/services/sending-service.js";
import { startTestApp, type RunningApp } from "../helpers/http.js";
import { testConfig, testDatabase, testDeps } from "../helpers/service.js";

/**
 * `/sendings` over a real socket.
 *
 * Two decisions are asserted here and they pull in opposite directions, which
 * is the whole shape of this route since the Commander's ruling of 2026-08-11:
 *
 * **A render that is not finished is a `4xx`, and nothing is written.** Her
 * words and the notification used to go out first and the video was chased
 * behind them, so a `201` could describe a video that did not exist. Now the
 * render is resolved before anything is appended, and a refusal costs nothing
 * and reaches nobody.
 *
 * **A COMPRESSION that fails is still a `201`.** Everything after the render
 * gate is the old rule exactly: her words have already been said, so answering
 * `4xx` because the derived copy could not be made would throw away a delivered
 * message to complain about a decoration.
 *
 * Nothing here reaches Runway or ffmpeg: the render source and the compressor
 * are both doubles.
 */

interface Envelope<T> {
  readonly success: boolean;
  readonly data?: T;
  readonly error?: ApiError;
}

/** A real JPEG, small enough to be kept as a poster. */
function jpeg(): Buffer {
  const out = Buffer.alloc(32);
  out.writeUInt16BE(0xffd8, 0);
  out.writeUInt16BE(0xffe0, 2);
  out.writeUInt16BE(16, 4);
  out.write("JFIF\0", 6, "ascii");
  out.writeUInt16BE(0xffc0, 20);
  out.writeUInt16BE(11, 22);
  out[24] = 8;
  out.writeUInt16BE(480, 25);
  out.writeUInt16BE(320, 27);
  out[29] = 3;
  return out;
}

function mp4(bytes = 64 * 1024): Buffer {
  const head = Buffer.alloc(24);
  head.writeUInt32BE(24, 0);
  head.write("ftyp", 4, "ascii");
  head.write("isom", 8, "ascii");
  head.writeUInt32BE(512, 12);
  head.write("isomiso2", 16, "ascii");
  return Buffer.concat([head, Buffer.alloc(bytes - 24)]);
}

const READY_RENDER = {
  name: "syl-20260811t090000z-close",
  status: "ready",
  renderedAt: "2026-08-11T09:02:00.000Z",
  taskId: "task-1",
  model: "seedance2",
  ratio: "720:1280",
  duration: 15,
  reference: "reference/syl.png",
  framing: "close_portrait",
  prompt: "a luminous spirit woman…",
  scene: "turning once as the light runs down her arm",
  holdsLikeness: true,
  because: "he wanted to know what I look like",
  startedAt: "2026-08-11T09:00:00.000Z",
  reason: null,
  credits: 600,
  usd: 6,
  video: "/studio/videos/syl-20260811t090000z-close.mp4",
} as RenderRecord;

let db: SylDatabase;
let deps: AppDependencies;
let running: RunningApp;
let token: string;
let workDir: string;
let keyCounter = 0;

/** Build the app with a composer whose render source and compressor are ours. */
async function boot(options: {
  readonly renders?: RenderSource;
  readonly compressOk?: boolean;
} = {}): Promise<void> {
  const base = testDeps(db);
  const renders: RenderSource = options.renders ?? {
    get: () => READY_RENDER,
    latest: () => READY_RENDER,
  };

  const composer = new SendingService({
    sendings: base.sendings,
    chat: base.chat,
    attachments: base.attachments,
    outbox: base.outbox,
    renders,
    workDir,
    log: () => undefined,
    compress: async () => {
      if (options.compressOk !== true) {
        return { ok: false, reason: "There is no ffmpeg on this machine." };
      }
      const path = join(workDir, "sending.mp4");
      writeFileSync(path, mp4());
      return {
        ok: true,
        path,
        bytes: mp4().length,
        width: 484,
        height: 720,
        durationMs: 15_040,
        poster: jpeg(),
      };
    },
  });

  deps = { ...base, composer };
  running = await startTestApp(createApp(testConfig(), deps));
  token = deps.keys.pair(deps.keys.issuePairingCode().code, "Commander's iPhone").token;
}

beforeEach(() => {
  workDir = mkdtempSync(join(tmpdir(), "syl-sendings-route-"));
  db = testDatabase();
  keyCounter = 0;
});

afterEach(async () => {
  await running.close();
  db.close();
  rmSync(workDir, { recursive: true, force: true });
});

async function api(
  path: string,
  init: RequestInit & { readonly anonymous?: boolean } = {},
): Promise<Response> {
  const { anonymous, ...rest } = init;
  keyCounter += 1;
  return fetch(`${running.baseUrl}/api/v1${path}`, {
    ...rest,
    headers: {
      "content-type": "application/json",
      ...(anonymous === true ? {} : { authorization: `Bearer ${token}` }),
      "Idempotency-Key": `key-${String(keyCounter)}`,
      ...(rest.headers ?? {}),
    },
  });
}

const ASK = JSON.stringify({
  words: "The light came through the window at the angle you like.",
  because: "He said the winter makes him forget the sky has colours.",
  renderName: "latest",
});

describe("POST /sendings", () => {
  it("should answer 201 as soon as the words are his, with the video still pending", async () => {
    await boot({ compressOk: true });
    const response = await api("/sendings", { method: "POST", body: ASK });
    const body = (await response.json()) as Envelope<Sending>;

    expect(response.status).toBe(201);
    expect(body.data?.words).toBe("The light came through the window at the angle you like.");
    expect(body.data?.messageId).toMatch(/^syl:message:/);
    // `201` means the words are delivered, never that the video is ready.
    expect(body.data?.state).toBe("pending");
    expect(body.data?.video).toBeNull();
  });

  it("should put her words in the conversation, reachable from the message id", async () => {
    await boot({ compressOk: true });
    const created = (await (await api("/sendings", { method: "POST", body: ASK })).json()) as Envelope<Sending>;

    const message = deps.messages.get(created.data?.messageId ?? "");
    expect(message?.role).toBe("assistant");
    expect(message?.text).toBe("The light came through the window at the angle you like.");
  });

  it("should enqueue a notification carrying her sentence and not a notice about the app", async () => {
    await boot({ compressOk: true });
    await api("/sendings", { method: "POST", body: ASK });

    const delivery = deps.outbox.list().items[0];
    expect(delivery?.payload.body).toBe("The light came through the window at the angle you like.");
    expect(delivery?.payload.body).not.toMatch(/sent you a video/i);
  });

  it("should refuse when the render does not exist, without writing anything", async () => {
    // The reversal. This used to answer 201 with `state: "failed"` on the row —
    // which meant a message in his conversation and a notification on his phone
    // about a video nobody could ever have found. The refusal names the render
    // rather than the words, because the words were fine.
    await boot({ renders: { get: () => null, latest: () => null } });
    const before = deps.sendings.list().items.length;
    const response = await api("/sendings", {
      method: "POST",
      body: JSON.stringify({ words: "Hello.", because: "b", renderName: "syl-nope" }),
    });

    expect(response.status).toBe(400);
    const body = (await response.json()) as {
      readonly error?: { readonly code: string; readonly details?: { readonly field?: string } };
    };
    expect(body.error?.code).toBe("VALIDATION_FAILED");
    expect(body.error?.details?.field).toBe("renderName");
    expect(deps.sendings.list().items).toHaveLength(before);
  });

  it("should refuse a render that is still going, so no notification runs ahead of it", async () => {
    // The case the Commander actually hit: `show_him` on a clip that was two
    // minutes from finishing. A buzz that leads to a pending video is worse
    // than a buzz two minutes later that leads to a finished one.
    await boot({
      renders: {
        get: () => ({ ...READY_RENDER, status: "rendering", video: null, renderedAt: null }),
        latest: () => ({ ...READY_RENDER, status: "rendering", video: null, renderedAt: null }),
      },
    });
    const response = await api("/sendings", {
      method: "POST",
      body: JSON.stringify({ words: "Hello.", because: "b", renderName: "latest" }),
    });

    expect(response.status).toBe(400);
    expect(deps.sendings.list().items).toHaveLength(0);
  });

  it("should still answer 201 when there is no ffmpeg to compress with", async () => {
    await boot();
    const response = await api("/sendings", { method: "POST", body: ASK });
    expect(response.status).toBe(201);

    await deps.composer.drain();
    const id = ((await response.json()) as Envelope<Sending>).data?.id ?? "";
    expect(deps.sendings.get(id)?.state).toBe("failed");
    expect(deps.sendings.get(id)?.reason).toMatch(/ffmpeg/i);
  });

  it("should attach the video with a poster once the work finishes", async () => {
    await boot({ compressOk: true });
    const created = (await (await api("/sendings", { method: "POST", body: ASK })).json()) as Envelope<Sending>;
    await deps.composer.drain();

    const settled = (await (await api(`/sendings/${created.data?.id ?? ""}`)).json()) as Envelope<Sending>;
    expect(settled.data?.state).toBe("ready");
    expect(settled.data?.video?.kind).toBe("video");
    // Gap 3. Without this the list has no face on it and the phone fetches the
    // whole clip to draw a play triangle.
    expect(settled.data?.video?.hasThumbnail).toBe(true);
  });

  it("should refuse words that say nothing", async () => {
    await boot();
    const response = await api("/sendings", {
      method: "POST",
      body: JSON.stringify({ words: "   ", because: "b", renderName: "latest" }),
    });
    const body = (await response.json()) as Envelope<never>;

    expect(response.status).toBe(400);
    expect(body.error?.code).toBe("VALIDATION_FAILED");
  });

  it("should refuse a sending with no reason for existing", async () => {
    await boot();
    const response = await api("/sendings", {
      method: "POST",
      body: JSON.stringify({ words: "Hello.", because: "", renderName: "latest" }),
    });
    expect(response.status).toBe(400);
  });

  it("should refuse a sending that names no render", async () => {
    await boot();
    const response = await api("/sendings", {
      method: "POST",
      body: JSON.stringify({ words: "Hello.", because: "b" }),
    });
    expect(response.status).toBe(400);
  });

  it("should answer a replayed Idempotency-Key from the ledger rather than sending twice", async () => {
    await boot({ compressOk: true });
    const first = await fetch(`${running.baseUrl}/api/v1/sendings`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        authorization: `Bearer ${token}`,
        "Idempotency-Key": "the-same-key",
      },
      body: ASK,
    });
    const second = await fetch(`${running.baseUrl}/api/v1/sendings`, {
      method: "POST",
      headers: {
        "content-type": "application/json",
        authorization: `Bearer ${token}`,
        "Idempotency-Key": "the-same-key",
      },
      body: ASK,
    });

    const a = (await first.json()) as Envelope<Sending>;
    const b = (await second.json()) as Envelope<Sending>;
    expect(a.data?.id).toBe(b.data?.id);
    expect(deps.sendings.list().items).toHaveLength(1);
    // And one notification, not two buzzes for one sentence.
    expect(deps.outbox.list().items).toHaveLength(1);
  });

  it("should refuse an anonymous caller", async () => {
    await boot();
    const response = await api("/sendings", { method: "POST", body: ASK, anonymous: true });
    expect(response.status).toBe(401);
  });
});

describe("GET /sendings", () => {
  it("should answer newest first, which is what the surface opens to", async () => {
    await boot({ compressOk: true });
    await api("/sendings", {
      method: "POST",
      body: JSON.stringify({ words: "First.", because: "a", renderName: "latest" }),
    });
    await api("/sendings", {
      method: "POST",
      body: JSON.stringify({ words: "Second.", because: "b", renderName: "latest" }),
    });

    const body = (await (await api("/sendings")).json()) as Envelope<{
      items: Sending[];
      hasMore: boolean;
    }>;
    expect(body.data?.items.map((s) => s.words)).toEqual(["Second.", "First."]);
    expect(body.data?.hasMore).toBe(false);
  });

  it("should refuse a cursor it did not issue", async () => {
    await boot();
    const response = await api("/sendings?cursor=nonsense");
    const body = (await response.json()) as Envelope<never>;

    expect(response.status).toBe(400);
    expect(body.error?.code).toBe("VALIDATION_FAILED");
  });

  it("should refuse an anonymous caller", async () => {
    await boot();
    expect((await api("/sendings", { anonymous: true })).status).toBe(401);
  });
});

describe("a sending's title", () => {
  // The grid tile's label (`0038`). Required-and-nullable on the wire, like
  // `renderName`: present on every sending, null until the titling pass has
  // named it — and a client must be able to tell "untitled" from "a server
  // that does not know the field" by the key being there at all.
  it("should be on every sending, and null until it has been named", async () => {
    await boot({ compressOk: true });
    const created = (await (await api("/sendings", { method: "POST", body: ASK })).json()) as Envelope<Sending>;
    expect(created.data).toHaveProperty("title", null);

    const listed = (await (await api("/sendings")).json()) as Envelope<{ items: Sending[] }>;
    expect(listed.data?.items[0]).toHaveProperty("title", null);
  });

  it("should carry the title once it has been named, on the list and on the one", async () => {
    await boot({ compressOk: true });
    const created = (await (await api("/sendings", { method: "POST", body: ASK })).json()) as Envelope<Sending>;
    const id = created.data?.id ?? "";
    deps.sendings.setTitle(id, "Light through the window");

    const one = (await (await api(`/sendings/${id}`)).json()) as Envelope<Sending>;
    const listed = (await (await api("/sendings")).json()) as Envelope<{ items: Sending[] }>;

    expect(one.data?.title).toBe("Light through the window");
    expect(listed.data?.items.find((s) => s.id === id)?.title).toBe("Light through the window");
  });

  it("should reach a phone that synced the sending before it had one", async () => {
    await boot({ compressOk: true });
    const created = (await (await api("/sendings", { method: "POST", body: ASK })).json()) as Envelope<Sending>;
    await deps.composer.drain();
    deps.sendings.setTitle(created.data?.id ?? "", "Light through the window");

    const body = (await (await api("/sync?types=sending")).json()) as Envelope<{
      changes: { id: string; resource: Sending | null }[];
    }>;
    const mine = body.data?.changes.filter((c) => c.id === created.data?.id) ?? [];
    expect(mine.at(-1)?.resource?.title).toBe("Light through the window");
  });
});

describe("GET /sendings/{sendingId}", () => {
  it("should answer the sending", async () => {
    await boot({ compressOk: true });
    const created = (await (await api("/sendings", { method: "POST", body: ASK })).json()) as Envelope<Sending>;

    const response = await api(`/sendings/${created.data?.id ?? ""}`);
    const body = (await response.json()) as Envelope<Sending>;

    expect(response.status).toBe(200);
    expect(body.data?.id).toBe(created.data?.id);
    expect(body.data?.because).toBe("He said the winter makes him forget the sky has colours.");
  });

  it("should answer 404 for an id that names nothing", async () => {
    await boot();
    const response = await api("/sendings/syl:sending:00000000-0000-7000-8000-0000000000ff");
    expect(response.status).toBe(404);
  });

  it("should answer 404 for something that is not a sending id at all", async () => {
    await boot();
    expect((await api("/sendings/not-an-id")).status).toBe(404);
  });
});

describe("the sync feed", () => {
  it("should carry a sending so the phone learns about it without polling", async () => {
    await boot({ compressOk: true });
    const created = (await (await api("/sendings", { method: "POST", body: ASK })).json()) as Envelope<Sending>;
    await deps.composer.drain();

    const body = (await (await api("/sync?types=sending")).json()) as Envelope<{
      changes: { type: string; id: string; resource: Sending | null }[];
    }>;

    const mine = body.data?.changes.filter((c) => c.id === created.data?.id) ?? [];
    expect(mine.length).toBeGreaterThan(0);
    // The LAST one carries the video: a device that had already synced the
    // words has to learn the video arrived, and nothing about the message
    // changes when it does.
    expect(mine.at(-1)?.resource?.state).toBe("ready");
    expect(mine.at(-1)?.resource?.video?.hasThumbnail).toBe(true);
  });
});
