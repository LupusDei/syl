import { describe, expect, it } from "vitest";

import {
  findCommanderNode,
  groupIdentities,
  isCommanderNode,
  normaliseName,
  parseLabel,
  proposeFromProse,
  PROSE_CONFIDENCE,
  RESOLVABLE_KIND,
} from "../../src/memory/entities.js";
import type { MemoryNode } from "../../src/memory/graph.js";
import {
  isMemoryNodeId,
  isMemorySubjectId,
  newMemoryNodeId,
  newMemorySubjectId,
} from "../../src/memory/schema.js";
import { isId } from "../../src/services/id.js";

/**
 * Who is who, read out of the graph's own labels.
 *
 * Every fixture here has the SHAPE of the live graph, not its real facts. That
 * matters twice: the duplicate wife is the defect being fixed, and the shared
 * surname is the trap that a naive fix walks into.
 */

let counter = 0;

function node(over: Partial<MemoryNode> & { readonly label: string }): MemoryNode {
  counter += 1;
  const suffix = String(counter).padStart(12, "0");
  return {
    id: `syl:memory_node:01991b2f-0000-7000-8000-${suffix}`,
    tier: "hot",
    kind: "person",
    body: null,
    subjectId: null,
    createdAt: "2026-08-10T09:00:00.000Z",
    updatedAt: "2026-08-10T09:00:00.000Z",
    ...over,
  };
}

/** The Commander's own node, as the extractor actually wrote it. */
function commander(): MemoryNode {
  return node({ label: "Justin Martin", body: "The Commander." });
}

describe("the identity namespace", () => {
  it("should mint an id that is an ENTITY and not a node", () => {
    const id = newMemorySubjectId();
    expect(isMemorySubjectId(id)).toBe(true);
    expect(isId(id, "memory_subject")).toBe(true);
    // The distinction the namespace exists to keep: `subject_id` holding a node
    // id would say "this node is a handle for that node", which is a different
    // claim from "these nodes are the same thing" and one `projection.ts` owns.
    expect(isMemoryNodeId(id)).toBe(false);
    expect(isMemorySubjectId(newMemoryNodeId())).toBe(false);
  });

  it("should mint a fresh identity every time", () => {
    expect(newMemorySubjectId()).not.toBe(newMemorySubjectId());
  });

  it("should satisfy the column's own CHECK", () => {
    // `memory_nodes.subject_id` CHECKs `GLOB 'syl:*:*'`, so an id that does not
    // match would be refused by SQLite rather than by anything in TypeScript.
    expect(newMemorySubjectId()).toMatch(/^syl:[a-z_]+:[0-9a-f-]+$/u);
  });
});

describe("reading a label the extractor wrote", () => {
  it("should split the descriptor the extractor appended from the name itself", () => {
    expect(parseLabel("Ada — his wife")).toEqual({ name: "Ada", descriptor: "his wife" });
    expect(parseLabel("Theo — his son")).toEqual({ name: "Theo", descriptor: "his son" });
    expect(parseLabel("Mira — his daughter")).toEqual({ name: "Mira", descriptor: "his daughter" });
  });

  it("should read a bare name as a name with no descriptor", () => {
    expect(parseLabel("Ada")).toEqual({ name: "Ada", descriptor: null });
  });

  it("should accept the hyphen and en-dash spellings, which the same model emits", () => {
    expect(parseLabel("Theo - his son").descriptor).toBe("his son");
    expect(parseLabel("Theo – his son").descriptor).toBe("his son");
  });

  it("should keep a parenthetical nickname with the NAME, not treat it as a descriptor", () => {
    const parsed = parseLabel('Edward C. Martin ("Uncle Ned") — his father');
    expect(parsed.name).toBe('Edward C. Martin ("Uncle Ned")');
    expect(parsed.descriptor).toBe("his father");
  });

  it("should not mistake a hyphenated name for a name and a descriptor", () => {
    // No spaces around the hyphen, so there is nothing to split on.
    expect(parseLabel("Anne-Marie")).toEqual({ name: "Anne-Marie", descriptor: null });
  });
});

describe("normalising a name for comparison", () => {
  it("should make two spellings of one woman compare equal", () => {
    expect(normaliseName(parseLabel("Ada — his wife").name)).toBe(
      normaliseName(parseLabel("Ada").name),
    );
  });

  it("should NOT merge the Commander with his father, who shares his surname", () => {
    // THE TRAP, live in the data on 2026-08-11. Any rule that matches on a
    // shared token — surname, substring, longest common suffix — collapses
    // these two, and a wrong merge is not demotable the way an edge is.
    const him = normaliseName(parseLabel("Justin Martin").name);
    const father = normaliseName(parseLabel('Edward C. Martin ("Uncle Ned") — his father').name);

    expect(him).not.toBe(father);
    expect(him.includes(father)).toBe(false);
    expect(father.includes(him)).toBe(false);
  });

  it("should fold case, punctuation and accents, which are spellings and not identities", () => {
    expect(normaliseName("ADA")).toBe(normaliseName("Ada"));
    expect(normaliseName("Edward C. Martin")).toBe(normaliseName("Edward C Martin"));
    expect(normaliseName("Áda")).toBe(normaliseName("Ada"));
    expect(normaliseName("  Ada   Marin ")).toBe(normaliseName("Ada Marin"));
  });

  it("should refuse a name too short to identify anybody", () => {
    // A one-character name would group every initial in the graph together.
    expect(normaliseName("E")).toBe("");
    expect(normaliseName("  ")).toBe("");
    expect(normaliseName("—")).toBe("");
  });
});

describe("grouping two mentions into one identity", () => {
  it("should resolve the two Elas to one identity", () => {
    const wife = node({ label: "Ada — his wife", body: "His wife Ada." });
    const bare = node({ label: "Ada", body: "Ada wants an apartment back home." });

    const groups = groupIdentities([commander(), wife, bare]);

    expect(groups).toHaveLength(1);
    const group = groups[0];
    expect(group?.verdict).toBe("merge");
    expect([...(group?.nodeIds ?? [])].sort()).toEqual([wife.id, bare.id].sort());
    expect(group?.reasoning).toContain("Ada");
  });

  it("should provably NOT propose merging the Commander with his father", () => {
    const groups = groupIdentities([
      commander(),
      node({ label: 'Edward C. Martin ("Uncle Ned") — his father', body: "His father." }),
    ]);

    expect(groups).toEqual([]);
  });

  it("should PROPOSE rather than apply when two mentions describe different people", () => {
    // Two Elas whose descriptors disagree are not evidence of one woman, they
    // are evidence of two. Auto-merging on the name alone is the mirror image
    // of the Uncle Ned trap and it costs the same to unpick.
    const wife = node({ label: "Ada — his wife" });
    const colleague = node({ label: "Ada — his colleague" });

    const groups = groupIdentities([wife, colleague]);

    expect(groups).toHaveLength(1);
    expect(groups[0]?.verdict).toBe("propose");
    expect(groups[0]?.confidence).toBeLessThan(0.5);
  });

  it("should adopt an identity a node already carries rather than minting a rival", () => {
    const existing = "syl:memory_subject:01991b2f-0000-7000-8000-0000000000ff";
    const wife = node({ label: "Ada — his wife", subjectId: existing });
    const bare = node({ label: "Ada" });

    const groups = groupIdentities([wife, bare]);

    expect(groups[0]?.verdict).toBe("merge");
    expect(groups[0]?.subjectId).toBe(existing);
    // Only the node that lacks one needs writing; re-stamping the other would
    // bump `updated_at` on every pass and make idempotence unobservable.
    expect(groups[0]?.nodeIds).toEqual([bare.id]);
  });

  it("should PROPOSE when two nodes already claim two different identities", () => {
    const wife = node({
      label: "Ada — his wife",
      subjectId: "syl:memory_subject:01991b2f-0000-7000-8000-0000000000f1",
    });
    const bare = node({
      label: "Ada",
      subjectId: "syl:memory_subject:01991b2f-0000-7000-8000-0000000000f2",
    });

    const groups = groupIdentities([wife, bare]);

    expect(groups[0]?.verdict).toBe("propose");
  });

  it("should say nothing at all about a node that already agrees", () => {
    const shared = "syl:memory_subject:01991b2f-0000-7000-8000-0000000000fa";
    const groups = groupIdentities([
      node({ label: "Ada — his wife", subjectId: shared }),
      node({ label: "Ada", subjectId: shared }),
    ]);

    expect(groups).toEqual([]);
  });

  it("should resolve people and nothing else", () => {
    // `memory_nodes_handle_idx` is UNIQUE on (subject_id, kind) for `goal` and
    // `source`, so two goals sharing an identity is a constraint violation and
    // not merely a bad idea. Identity is a claim about entities; `person` is
    // the kind that has them.
    expect(RESOLVABLE_KIND).toBe("person");

    const groups = groupIdentities([
      node({ kind: "fact", label: "Ada — his wife" }),
      node({ kind: "fact", label: "Ada" }),
      node({ kind: "goal", label: "Ada" }),
    ]);

    expect(groups).toEqual([]);
  });

  it("should ignore anything outside the scanned tier", () => {
    // A superseded or suppressed node was set aside on purpose. Pulling it into
    // a live identity would quietly resurrect what a correction retired.
    const groups = groupIdentities([
      node({ label: "Ada — his wife" }),
      node({ label: "Ada", tier: "suppressed" }),
    ]);

    expect(groups).toEqual([]);
  });
});

describe("finding the Commander in his own graph", () => {
  it("should recognise the node the extractor marked as him", () => {
    expect(isCommanderNode(commander())).toBe(true);
    expect(isCommanderNode(node({ label: "Ada — his wife", body: "His wife Ada." }))).toBe(false);
  });

  it("should decline rather than guess when nobody is marked", () => {
    expect(findCommanderNode([node({ label: "Ada — his wife" })])).toBeNull();
  });

  it("should decline rather than guess when two nodes claim to be him", () => {
    expect(findCommanderNode([commander(), commander()])).toBeNull();
  });
});

describe("moving a relationship out of the label and into the column", () => {
  it("should read `his wife` as a spouse edge to the Commander", () => {
    const him = commander();
    const wife = node({ label: "Ada — his wife", body: "His wife Ada." });

    const edges = proposeFromProse([him, wife]);

    expect(edges).toHaveLength(1);
    expect(edges[0]?.sourceNode).toBe(wife.id);
    expect(edges[0]?.targetNode).toBe(him.id);
    expect(edges[0]?.relation).toBe("spouse_of");
    expect(edges[0]?.confidence).toBe(PROSE_CONFIDENCE);
  });

  it("should quote the phrase it read, so the edge can be audited", () => {
    const edges = proposeFromProse([commander(), node({ label: "Ada — his wife" })]);
    expect(edges[0]?.reasoning).toContain("Ada — his wife");
    expect(edges[0]?.reasoning).toContain("his wife");
  });

  it("should read the children and the father in the directions they actually go", () => {
    const him = commander();
    const son = node({ label: "Theo — his son" });
    const daughter = node({ label: "Mira — his daughter" });
    const father = node({ label: 'Edward C. Martin ("Uncle Ned") — his father' });

    const edges = proposeFromProse([him, son, daughter, father]);
    const by = (id: string) => edges.find((edge) => edge.sourceNode === id);

    expect(by(son.id)?.relation).toBe("child_of");
    expect(by(daughter.id)?.relation).toBe("child_of");
    expect(by(father.id)?.relation).toBe("parent_of");
    for (const edge of edges) expect(edge.targetNode).toBe(him.id);
  });

  it("should write NOTHING when it cannot name the relation", () => {
    // The whole discipline in one test. "his colleague", "his old friend from
    // school" — real relationships with no name in the closed vocabulary. An
    // `about` edge here would be the escape hatch used as a shrug.
    const edges = proposeFromProse([
      commander(),
      node({ label: "Ada — his colleague" }),
      node({ label: "Sam — his old friend from school" }),
      node({ label: "Kit — someone he mentioned" }),
    ]);

    expect(edges).toEqual([]);
  });

  it("should refuse a descriptor that is not about HIM", () => {
    // "the wife of the chief executive" inside a pasted article is not his
    // wife. The possessive is what makes the descriptor a claim about the
    // Commander, so it is required rather than inferred.
    const edges = proposeFromProse([
      commander(),
      node({ label: "Marta — the wife of the chief executive" }),
      node({ label: "Nia — her daughter" }),
    ]);

    expect(edges).toEqual([]);
  });

  it("should write nothing at all when it cannot tell which node is the Commander", () => {
    const edges = proposeFromProse([node({ label: "Ada — his wife" }), node({ label: "Theo — his son" })]);
    expect(edges).toEqual([]);
  });

  it("should never propose an edge from the Commander to himself", () => {
    const him = commander();
    const alsoHim = node({ label: "Justin Martin — his own name", body: "The Commander." });

    for (const edge of proposeFromProse([him, alsoHim])) {
      expect(edge.sourceNode).not.toBe(edge.targetNode);
    }
  });
});

/**
 * The anchor, against the labels the extractor ACTUALLY produces (`syl-zdf.15`).
 *
 * Every one of these six labels and bodies has the live graph's shape on 2026-08-11,
 * facts changed. The original acceptance fixture gave the Commander
 * the body `"The Commander."`, which satisfied the marker; the real extractor
 * has never once used that phrase, so `findCommanderNode` declined on the live
 * data and `proposeFromProse` returned nothing at all. Four correct kinship
 * descriptors were parsed and then dropped for want of something to attach to.
 *
 * That is the second time this subsystem has been green against a fixture that
 * did not match reality — `syl-5co` recorded the first. So this block exists to
 * hold the anchor against captured shapes rather than expected ones.
 */
describe("finding the Commander in the graph as it really is", () => {
  const live = (label: string, body: string): MemoryNode =>
    node({ kind: "person", label, body });

  const liveNodes = (): MemoryNode[] => [
    live(
      "Justin Martin",
      "He is Justin Martin, an engineering leader and entrepreneur, born January 5th 1985.",
    ),
    live("Ada — his wife", "His wife Ada, born March 12th 1991, is a fiery potter."),
    live("Ada", "Ada wants an apartment back in the old state."),
    live("Mira — his daughter", "His daughter Mira."),
    live("Theo — his son", "His son Theo."),
    live(
      'Edward C. Martin ("Uncle Ned") — his father',
      "His father is Edward C. Martin, widely known as Uncle Ned.",
    ),
  ];

  it("should find him among the real labels, where nothing says 'the commander'", () => {
    const found = findCommanderNode(liveNodes());

    expect(found).not.toBeNull();
    expect(found?.label).toBe("Justin Martin");
  });

  it("should connect his wife, children and father from those same labels", () => {
    const nodes = liveNodes();
    const relations = proposeFromProse(nodes).map((edge) => edge.relation);

    expect(relations).toContain("spouse_of");
    expect(relations).toContain("child_of");
    expect(relations).toContain("parent_of");
  });

  it("should still decline rather than guess when two people are equally unmarked", () => {
    // A colleague mentioned by bare name is not an anchor, and picking either
    // would hang his whole family off a stranger. Declining costs one quiet
    // pass; guessing corrupts the graph in a way no demotion undoes.
    const nodes = [...liveNodes(), live("Sarah Chen", "A colleague at Quill.")];

    expect(findCommanderNode(nodes)).toBeNull();
  });
});
