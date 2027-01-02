import { execFileSync } from "node:child_process";
import { mkdtempSync, rmSync } from "node:fs";
import { tmpdir } from "node:os";
import { join } from "node:path";

import { afterEach, beforeEach, describe, expect, it } from "vitest";

import { continuesFrom, continuesLine, type Git } from "../../src/ops/history.js";

/**
 * Whether a replaced history carries on from the commit she runs, asked of real git.
 *
 * The updater's own tests simulate the answer. This is where the question itself
 * is checked, because a wrong `true` here would let the deploy move the checkout
 * onto a line of history nobody meant for her.
 */

let repo: string;
let git: Git;

beforeEach(() => {
  repo = mkdtempSync(join(tmpdir(), "syl-history-"));
  git = (...args) =>
    execFileSync("git", ["-C", repo, "-c", "user.name=Test", "-c", "user.email=test@example.com", ...args], {
      encoding: "utf8",
    }).trim();
  git("init", "--quiet", "--initial-branch=main");
});

afterEach(() => {
  rmSync(repo, { recursive: true, force: true });
});

/** A commit on the line that is checked out. */
function commit(message: string): string {
  git("commit", "--quiet", "--allow-empty", "--message", message);
  return git("rev-parse", "HEAD");
}

/** Start a line of history that shares nothing with the one before. */
function newLine(name: string): void {
  git("checkout", "--quiet", "--orphan", name);
}

describe("continuesFrom", () => {
  it("should recognise a history that carries on from her commit", () => {
    const running = commit("what she runs");
    newLine("replaced");
    const target = commit(`the same work again\n\n${continuesLine(running)}`);

    expect(continuesFrom(git, running, target)).toBe(true);
  });

  it("should still recognise it when more work has landed on top", () => {
    const running = commit("what she runs");
    newLine("replaced");
    commit(`the same work again\n\n${continuesLine(running)}`);

    expect(continuesFrom(git, running, commit("the next piece of work"))).toBe(true);
  });

  it("should say no when the history carries on from some other commit", () => {
    const earlier = commit("an earlier build");
    const running = commit("what she runs");
    newLine("replaced");
    const target = commit(`the same work again\n\n${continuesLine(earlier)}`);

    expect(continuesFrom(git, running, target)).toBe(false);
  });

  it("should say no when the history says nothing about it", () => {
    const running = commit("what she runs");
    newLine("unrelated");

    expect(continuesFrom(git, running, commit("something else"))).toBe(false);
  });
});

describe("continuesLine", () => {
  it("should not name the commit itself", () => {
    const commit = "1111111111111111111111111111111111111111";

    expect(continuesLine(commit)).toMatch(/^Continues: [0-9a-f]{64}$/);
    expect(continuesLine(commit)).not.toContain(commit);
  });
});
