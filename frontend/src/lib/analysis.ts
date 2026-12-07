export interface StandardItem {
  id: string;
  name: string;
  short_name: string;
  reference: string;
  description: string;
}

export interface IssueItem {
  id: string;
  rule_id: string;
  category: string;
  severity: "error" | "warning";
  title: string;
  message: string;
  location: string;
  current_value: string;
  expected_value: string;
  reference: string;
  auto_fixable: boolean;
  component?: string | null;
  paragraph_index: number | null;
  section_index: number | null;
  start: number | null;
  end: number | null;
}

export interface PageStart {
  page: number;
  paragraph_index: number;
  start: number;
  section_index: number | null;
}

export interface SectionLayout {
  section_index: number;
  width_mm: number | null;
  height_mm: number | null;
  top_mm: number | null;
  right_mm: number | null;
  bottom_mm: number | null;
  left_mm: number | null;
}

export interface AnalysisResult {
  filename: string;
  standard_id: string;
  standard_name: string;
  page_count?: number;
  pages?: PageStart[];
  sections?: SectionLayout[];
  roles?: string[];
  summary: {
    total_issues: number;
    errors: number;
    warnings: number;
    auto_fixable: number;
    paragraph_count: number;
    section_count: number;
  };
  issues: IssueItem[];
}

export const COMPONENT_LABELS: Record<string, string> = {
  national_name: "Quốc hiệu",
  national_motto: "Tiêu ngữ",
  issuing_agency: "Cơ quan ban hành",
  document_symbol: "Số, ký hiệu",
  place_and_date: "Địa danh và ngày",
  document_title: "Trích yếu",
  recipients: "Nơi nhận",
  signature: "Chữ ký",
};

const COMPONENT_ORDER = Object.keys(COMPONENT_LABELS);

export interface ChecklistRow {
  id: string;
  label: string;
  ok: boolean;
  reason: string;
}

export function isMissingComponent(issue: {
  component?: string | null;
  paragraph_index: number | null;
  current_value: string;
}): boolean {
  return issue.paragraph_index == null && Boolean(issue.component) && issue.current_value === "Không có";
}

export function componentChecklist(
  roles: string[] | undefined,
  issues: IssueItem[],
): ChecklistRow[] {
  const present = new Set((roles ?? []).filter((role) => role in COMPONENT_LABELS));
  const byComponent = new Map<string, IssueItem[]>();
  for (const issue of issues) {
    if (!issue.component || !(issue.component in COMPONENT_LABELS)) continue;
    const list = byComponent.get(issue.component) ?? [];
    list.push(issue);
    byComponent.set(issue.component, list);
  }
  return COMPONENT_ORDER.filter((id) => present.has(id) || byComponent.has(id)).map((id) => {
    const related = byComponent.get(id) ?? [];
    const problem = related.find((issue) => isMissingComponent(issue)) ?? related[0];
    return {
      id,
      label: COMPONENT_LABELS[id],
      ok: !problem,
      reason: problem?.title ?? "",
    };
  });
}

const GROUP_LABELS: Record<string, string> = {
  component: "Thành phần",
  page_layout: "Trang và lề",
  typography: "Phông và cỡ chữ",
  paragraph: "Đoạn văn",
  administrative: "Thể thức hành chính",
  other: "Khác",
};

const GROUP_ORDER = ["component", "page_layout", "typography", "paragraph", "administrative", "other"];

export interface IssueListCopy {
  title: string;
  message: string;
  excerpt: string;
  suggestion: string;
  location: string;
}

export function issueListCopy(issue: IssueItem): IssueListCopy {
  const excerpt =
    issue.current_value && issue.current_value !== issue.title && issue.current_value !== "Không có"
      ? issue.current_value
      : "";
  return {
    title: issue.title,
    message: issue.message !== issue.title ? issue.message : "",
    excerpt,
    suggestion: issue.expected_value ? `Đề xuất: ${issue.expected_value}` : "",
    location: issue.location,
  };
}

export function groupIssues(issues: IssueItem[]): { id: string; label: string; items: IssueItem[] }[] {
  const buckets = new Map<string, IssueItem[]>();
  for (const issue of issues) {
    const key = issue.category in GROUP_LABELS ? issue.category : "other";
    const list = buckets.get(key) ?? [];
    list.push(issue);
    buckets.set(key, list);
  }
  return GROUP_ORDER.filter((id) => buckets.has(id)).map((id) => ({
    id,
    label: GROUP_LABELS[id],
    items: buckets.get(id) ?? [],
  }));
}
