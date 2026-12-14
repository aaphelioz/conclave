import test from "node:test";
import assert from "node:assert/strict";
import { accepted, id, reason, actions } from "./ui.ts";
test("ordem", () => {
  for (const rev of [1, 2]) assert.equal(accepted({ rev: 2 }, { rev }), false);
  assert.ok(accepted({ rev: 2 }, { rev: 3 }));
});
test("custos e blefes", () => {
  assert.equal(actions.filter((_, i) => !reason(i, 7)).length, 7);
  assert.ok(reason(2, 6));
  assert.ok(reason(4, 2));
  assert.deepEqual(
    actions.filter((_, i) => !reason(i, 10)),
    ["Golpe"],
  );
});
test("eventos", () =>
  assert.equal(new Set(Array.from({ length: 500 }, id)).size, 500));
