import { describe, expect, it } from "vitest";

import { monthCells } from "./heatmap-cells";

describe("monthCells", () => {
  it("marca como fora do período os dias fora do range (sem valor)", () => {
    const values = new Map([
      ["2026-10-24", 50],
      ["2026-10-25", 30],
    ]);
    // Outubro/2026 (month 0-based = 9) no ciclo 25/10–24/11.
    const cells = monthCells(2026, 9, values, "2026-10-25", "2026-11-24");
    const byKey = new Map(cells.filter((c) => c !== null).map((c) => [c!.key, c!]));

    expect(byKey.get("2026-10-24")).toMatchObject({ inRange: false });
    expect(byKey.get("2026-10-25")).toMatchObject({ inRange: true, value: 30 });
  });
});
