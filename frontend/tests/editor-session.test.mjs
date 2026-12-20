import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { editorShouldClose, formatIdleCountdown, rulesForEditedFile } from "../src/lib/editor-session.ts";

describe("formatIdleCountdown", () => {
  it("shows minutes and padded seconds", () => {
    assert.equal(formatIdleCountdown(65), "Đóng sau 1:05");
    assert.equal(formatIdleCountdown(60), "Đóng sau 1:00");
    assert.equal(formatIdleCountdown(0), "Đóng sau 0:00");
    assert.equal(formatIdleCountdown(59.1), "Đóng sau 1:00");
    assert.equal(formatIdleCountdown(-4), "Đóng sau 0:00");
  });
});

describe("editorShouldClose", () => {
  it("closes only when the server says the idle timer is due or already closed", () => {
    assert.equal(editorShouldClose("due"), true);
    assert.equal(editorShouldClose("closed"), true);
    assert.equal(editorShouldClose("warning"), false);
    assert.equal(editorShouldClose("open"), false);
  });
});

describe("rulesForEditedFile", () => {
  it("keeps the selected rules so the edited file can go through chuẩn hóa", () => {
    assert.deepEqual(
      rulesForEditedFile(["margin_left", "font_name", "gone"], ["font_name", "font_size"], true),
      ["font_name"],
    );
  });

  it("does not normalize when every rule was turned off", () => {
    assert.deepEqual(rulesForEditedFile([], ["font_name"], true), []);
  });

  it("normalizes fixable rules when this file was not analyzed yet", () => {
    assert.deepEqual(rulesForEditedFile([], ["font_name", "font_name"], false), ["font_name"]);
  });
});
