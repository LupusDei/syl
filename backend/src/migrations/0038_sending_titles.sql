-- 0038_sending_titles.sql — a name short enough to sit under a still.
--
-- ## Why this exists
--
-- "From Syl" is becoming a grid: one tile per sending, the date and a few
-- words saying what it is about — *"How airplanes fly"*, *"Theo's black
-- widow"*. A sending had nothing that short. `words` is her whole message
-- (median about a thousand characters on 2026-10-15) and `because` is a
-- sentence about why she made it, so a tile could only show the first line of
-- a paragraph cut off mid-word, which is a preview, not a name.
--
-- `title` is that name: two to six words, at most forty characters, written
-- AFTER the sending exists by a sealed reader turn
-- (`jobs/sending-title-job.ts`). It is never part of the act of sending.
--
-- ## NULL is a real state, forever
--
-- Every row that predates this file has none, and a row whose titling turn
-- keeps producing something unusable may never get one. That is fine. A
-- sending is complete without a title — the words, the reason and the video
-- are the thing; the title is a label on the drawer — so the column is
-- nullable, the wire field is required-and-nullable, and a client renders the
-- date alone when it is null. Nothing waits on it and nothing fails without it.
--
-- ## Why a column and not a side table
--
-- A side table (`sending_titles (sending_id PRIMARY KEY, title)`) was the
-- other option, and it was weighed because it would leave `sendings` and its
-- guard triggers byte-for-byte untouched. It loses on three counts:
--
-- 1. **The sync feed.** `sync_sendings_au` already logs a `sending` change on
--    every UPDATE of this table, so a title written into a COLUMN reaches a
--    phone that synced the sending hours ago with no new trigger at all. A side
--    table would need its own `sync_log` trigger emitting `type = 'sending'`
--    for a row in a different table — a second author of one resource's
--    changes, which is the drift `sync-service.ts` exists to avoid.
-- 2. **The read.** Every read of a sending would become a join or a second
--    lookup, for a value that is one short string with a one-to-one lifetime.
-- 3. **The guard.** The rule that matters — once written, never silently
--    rewritten — is exactly the rule `render_name` and `attachment_id` already
--    live under, in a trigger that already exists. On a column it is one more
--    line in that trigger. On a side table it is a second pair of triggers
--    that has to be remembered as part of "a sending cannot be rewritten".
--
-- `ALTER TABLE ... ADD COLUMN` is the precedent (`0022`, `0034`, `0037`).
-- STRICT is preserved: the added column is declared `TEXT`.
--
-- ## The CHECK is a backstop, not the rule
--
-- The forty-character rule is enforced in TypeScript (`cleanTitle`, and again
-- in `SendingStore.setTitle`), because that is where a rejected title becomes
-- "try again later" instead of a constraint violation. The database only
-- refuses what is unambiguously not a title: an empty string, and anything
-- longer than a hundred characters. It is wider than the application's limit
-- on purpose — a later decision to allow forty-five characters should be a
-- code change, not a table rebuild, and SQLite cannot widen a CHECK in place.
-- ---------------------------------------------------------------------------

ALTER TABLE sendings ADD COLUMN title TEXT
  CHECK (title IS NULL OR (length(trim(title)) > 0 AND length(title) <= 100));

-- ---------------------------------------------------------------------------
-- Once a title is written, nothing rewrites it.
--
-- `0024`'s trigger, recreated with one more condition. The others are its,
-- verbatim and in order. The sentence it raises gains three words, because
-- "only the video may be filled in" stopped being true the moment a title
-- could be; it still opens "a sending is never rewritten", which is what every
-- caller and test matches on.
--
-- The new line is the `render_name`/`attachment_id` shape: NULL → value is
-- filling in what was not known yet, and is allowed; value → anything else is
-- a rewrite, and is refused. That includes value → NULL. A title the titling
-- job wrote is not something a later automatic pass gets to second-guess, and
-- a grid whose tiles silently renamed themselves overnight would be a surface
-- he could not trust to stay where he left it.
--
-- `0024_sendings.sql` itself is not edited. Its contents are checksummed into
-- `schema_migrations` and `applyMigrations` refuses to boot a database whose
-- ledger disagrees with the file, so the change lives here — drop and recreate
-- under the same name, in the same transaction as the column it guards.
-- ---------------------------------------------------------------------------

DROP TRIGGER sendings_never_rewritten;

CREATE TRIGGER sendings_never_rewritten
BEFORE UPDATE ON sendings
WHEN OLD.id <> NEW.id
  OR OLD.words <> NEW.words
  OR OLD.because <> NEW.because
  OR OLD.message_id <> NEW.message_id
  OR OLD.created_at <> NEW.created_at
  OR (OLD.render_name IS NOT NULL AND OLD.render_name IS NOT NEW.render_name)
  OR (OLD.attachment_id IS NOT NULL AND OLD.attachment_id IS NOT NEW.attachment_id)
  OR (OLD.title IS NOT NULL AND OLD.title IS NOT NEW.title)
BEGIN
  SELECT RAISE(
    ABORT,
    'a sending is never rewritten: only the video it was still waiting for, or its title, may be filled in'
  );
END;

-- "Which sendings still have no title", asked by the titling job on every
-- pass. Partial, so it holds exactly the rows the question is about and
-- shrinks to nothing once the backlog is done.
CREATE INDEX sendings_untitled_idx
  ON sendings (created_at DESC, id DESC) WHERE title IS NULL;
