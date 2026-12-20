"use client";

import { useEffect, useRef } from "react";

const HIDDEN = [
  "print",
  "printpreview",
  "saveas",
  "shareas",
  "exportpdf",
  "exportdirectpdf",
  "insertcomment",
  "about",
  "keyboardshortcuts",
  "serveraudit",
  "help",
  "changesmenu",
  "trackchanges",
];

const ACTIVITY = new Set([
  "Doc_ModifiedStatus",
  "UI_Save",
  "Clicked_Button",
  "Cell_Cursor",
  "View_Cursor_Visible",
]);

type CoolMessage = {
  MessageId?: string;
  Values?: {
    Status?: string;
    id?: string;
    success?: boolean;
    result?: string;
  };
};

type Purpose = "none" | "autosave" | "flush" | "reanalyze";

function frameOrigin(src: string): string {
  if (src.startsWith("/")) return window.location.origin;
  try {
    return new URL(src, window.location.href).origin;
  } catch {
    return window.location.origin;
  }
}

export function CollaboraEditor({
  src,
  autosaveSeconds,
  flushId,
  onReanalyze,
  onClose,
  onFail,
  onActivity,
  onFlushed,
}: {
  src: string;
  autosaveSeconds: number;
  flushId: number;
  onReanalyze: () => void;
  onClose: () => void;
  onFail: (message: string) => void;
  onActivity: () => void;
  onFlushed: (ok: boolean) => void;
}) {
  const frameRef = useRef<HTMLIFrameElement>(null);
  const armed = useRef(false);
  const purpose = useRef<Purpose>("none");
  const queued = useRef<Purpose>("none");
  const activeFlush = useRef(0);
  const sendRef = useRef<(kind: Purpose) => void>(() => {});
  const onReanalyzeRef = useRef(onReanalyze);
  const onCloseRef = useRef(onClose);
  const onFailRef = useRef(onFail);
  const onActivityRef = useRef(onActivity);
  const onFlushedRef = useRef(onFlushed);
  onReanalyzeRef.current = onReanalyze;
  onCloseRef.current = onClose;
  onFailRef.current = onFail;
  onActivityRef.current = onActivity;
  onFlushedRef.current = onFlushed;

  useEffect(() => {
    armed.current = false;
    purpose.current = "none";
    queued.current = "none";
    const origin = frameOrigin(src);

    function post(message: { MessageId: string; Values?: Record<string, unknown> }) {
      frameRef.current?.contentWindow?.postMessage(
        JSON.stringify({ ...message, SendTime: Date.now() }),
        origin,
      );
    }

    function send(kind: Purpose) {
      if (kind === "none") return;
      purpose.current = kind;
      post({
        MessageId: "Action_Save",
        Values: { Notify: true, DontTerminateEdit: true, DontSaveIfUnmodified: true },
      });
    }

    sendRef.current = send;

    function customize() {
      if (armed.current) return;
      armed.current = true;
      for (const id of HIDDEN) {
        post({ MessageId: "Hide_Button", Values: { id } });
        post({ MessageId: "Hide_Menu_Item", Values: { id } });
      }
      post({
        MessageId: "Insert_Button",
        Values: {
          id: "vanban-reanalyze",
          label: "Phân tích lại",
          hint: "Phân tích lại",
          mobile: true,
          insertBefore: "save",
          imgurl: `${window.location.origin}/editor-reanalyze.svg`,
        },
      });
    }

    function onMessage(event: MessageEvent) {
      if (event.origin !== origin) return;
      let data: CoolMessage | null = null;
      if (typeof event.data === "string") {
        try {
          data = JSON.parse(event.data) as CoolMessage;
        } catch {
          return;
        }
      } else if (event.data && typeof event.data === "object") {
        data = event.data as CoolMessage;
      }
      if (!data?.MessageId) return;
      if (ACTIVITY.has(data.MessageId)) onActivityRef.current();
      if (data.MessageId === "App_LoadingStatus") {
        post({ MessageId: "Host_PostmessageReady" });
        if (data.Values?.Status === "Document_Loaded") customize();
      } else if (data.MessageId === "Clicked_Button" && data.Values?.id === "vanban-reanalyze") {
        if (purpose.current === "none") send("reanalyze");
        else if (queued.current !== "flush") queued.current = "reanalyze";
      } else if (data.MessageId === "Action_Save_Resp") {
        const kind = purpose.current;
        const failed = data.Values?.success === false && data.Values?.result !== "unmodified";
        purpose.current = "none";
        const next = queued.current;
        queued.current = "none";
        if (kind === "flush") {
          activeFlush.current = 0;
          onFlushedRef.current(!failed);
        } else if (kind === "reanalyze") {
          if (failed) onFailRef.current("Không lưu được bản sửa.");
          else onReanalyzeRef.current();
        }
        if (next !== "none") send(next);
      } else if (data.MessageId === "UI_Close") {
        onCloseRef.current();
      }
    }

    window.addEventListener("message", onMessage);
    return () => window.removeEventListener("message", onMessage);
  }, [src]);

  useEffect(() => {
    if (!autosaveSeconds || autosaveSeconds < 15) return;
    const timer = window.setInterval(() => {
      if (purpose.current !== "none" || queued.current !== "none" || activeFlush.current !== 0) return;
      sendRef.current("autosave");
    }, autosaveSeconds * 1000);
    return () => window.clearInterval(timer);
  }, [autosaveSeconds, src]);

  useEffect(() => {
    if (flushId === 0) return;
    activeFlush.current = flushId;
    if (purpose.current === "none") sendRef.current("flush");
    else queued.current = "flush";
    const token = flushId;
    const timer = window.setTimeout(() => {
      if (activeFlush.current !== token) return;
      activeFlush.current = 0;
      if (purpose.current === "flush") purpose.current = "none";
      if (queued.current === "flush") queued.current = "none";
      onFlushedRef.current(false);
    }, 4000);
    return () => window.clearTimeout(timer);
  }, [flushId]);

  return (
    <iframe
      ref={frameRef}
      className="editor-frame"
      title="Soạn thảo"
      src={src}
      onFocus={() => onActivityRef.current()}
    />
  );
}
