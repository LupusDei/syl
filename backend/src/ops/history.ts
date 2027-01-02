import { createHash } from "node:crypto";

/**
 * What the deploy has to ask git when the published history was replaced.
 *
 * Every commit then has a new number, and `main` is no descendant of what she
 * runs from. The new history says itself which commit it carries on from, in a
 * commit message.
 *
 * Apart from `cli/deploy.ts`, which runs the moment it is imported, so that the
 * question can be put to a real repository in a test.
 */

/** Runs git in the checkout and returns what it printed, trimmed. */
export type Git = (...args: readonly string[]) => string;

/** The line that says it: a fingerprint, so that the replaced commit itself is not named. */
export function continuesLine(commit: string): string {
  return `Continues: ${createHash("sha256").update(commit).digest("hex")}`;
}

/** Does a commit in the history of `target` say that it carries on from `commit`? */
export function continuesFrom(git: Git, commit: string, target: string): boolean {
  return git("log", "--fixed-strings", `--grep=${continuesLine(commit)}`, "--format=%H", target) !== "";
}
