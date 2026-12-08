import { DOCX_MIME } from "@/lib/plain-docx";

export async function asDocx(file: File, apiBase: string): Promise<{ file: File; warning: string | null }> {
  const lower = file.name.toLowerCase();
  if (lower.endsWith(".docx") || !lower.endsWith(".doc")) return { file, warning: null };
  const form = new FormData();
  form.append("file", file);
  const res = await fetch(`${apiBase}/api/convert`, { method: "POST", body: form });
  if (!res.ok) {
    const data = await res.json().catch(() => null);
    const detail = data && typeof data.detail === "string" ? data.detail : "Chưa chuyển được file .doc.";
    throw new Error(detail);
  }
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("json")) {
    const data = await res.json().catch(() => null);
    const warning = data && typeof data.warning === "string" ? data.warning : "Chưa chuyển được file .doc.";
    return { file, warning };
  }
  const buffer = await res.arrayBuffer();
  const stem = file.name.replace(/\.doc$/i, "") || "vanban";
  return { file: new File([buffer], `${stem}.docx`, { type: DOCX_MIME }), warning: null };
}
