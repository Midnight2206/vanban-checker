import assert from "node:assert/strict";
import { describe, it } from "node:test";
import { issueListCopy } from "../src/lib/analysis.ts";

function issue(overrides) {
  return {
    id: "ISS-0001",
    rule_id: "body_alignment",
    category: "paragraph",
    severity: "warning",
    title: "Đoạn nội dung chưa căn đều hai bên",
    message: "Đoạn nên căn đều hai bên.",
    location: "Đoạn 3",
    current_value: "LEFT",
    expected_value: "JUSTIFY",
    reference: "Phụ lục I",
    auto_fixable: true,
    paragraph_index: 2,
    section_index: 0,
    start: 0,
    end: 12,
    ...overrides,
  };
}

function visible(copy) {
  return Object.values(copy).join("\n");
}

describe("issueListCopy", () => {
  it("shows the Vietnamese finding and leaves the rule id out", () => {
    const text = visible(issueListCopy(issue({ rule_id: "body_alignment" })));
    assert.match(text, /Đoạn nội dung chưa căn đều hai bên/);
    assert.match(text, /Đoạn nên căn đều hai bên/);
    assert.match(text, /Đoạn 3/);
    assert.doesNotMatch(text, /body_alignment/);
  });

  it("leaves a component code such as national_name out of the list", () => {
    const text = visible(
      issueListCopy(
        issue({
          rule_id: "national_name",
          category: "component",
          severity: "error",
          title: "Thiếu quốc hiệu",
          message: "Văn bản chưa có quốc hiệu.",
          location: "Toàn văn bản",
          current_value: "Không có",
          expected_value: "Có thành phần này",
          paragraph_index: null,
          component: "national_name",
        }),
      ),
    );
    assert.match(text, /Thiếu quốc hiệu/);
    assert.match(text, /Văn bản chưa có quốc hiệu/);
    assert.doesNotMatch(text, /national_name/);
  });
});
