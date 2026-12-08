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

type CoolMessage = {
  MessageId?: string;
  Values?: {
    Status?: string;
    id?: string;
    success?: boolean;
    result?: string;
  };
};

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
  onReanalyze,
  onClose,
  onFail,
}: {
  src: string;
  onReanalyze: () => void;
  onClose: () => void;
  onFail: (message: string) => void;
}) {
  const frameRef = useRef<HTMLIFrameElement>(null);
  const armed = useRef(false);
  const pending = useRef(false);
  const onReanalyzeRef = useRef(onReanalyze);
  const onCloseRef = useRef(onClose);
  const onFailRef = useRef(onFail);
  onReanalyzeRef.current = onReanalyze;
  onCloseRef.current = onClose;
  onFailRef.current = onFail;

  useEffect(() => {
    armed.current = false;
    pending.current = false;
    const origin = frameOrigin(src);

    function post(message: { MessageId: string; Values?: Record<string, unknown> }) {
      frameRef.current?.contentWindow?.postMessage(
        JSON.stringify({ ...message, SendTime: Date.now() }),
        origin,
      );
    }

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
      if (data.MessageId === "App_LoadingStatus") {
        post({ MessageId: "Host_PostmessageReady" });
        if (data.Values?.Status === "Document_Loaded") customize();
      } else if (data.MessageId === "Clicked_Button" && data.Values?.id === "vanban-reanalyze") {
        pending.current = true;
        post({
          MessageId: "Action_Save",
          Values: { Notify: true, DontTerminateEdit: true, DontSaveIfUnmodified: true },
        });
      } else if (data.MessageId === "Action_Save_Resp" && pending.current) {
        pending.current = false;
        const failed = data.Values?.success === false && data.Values?.result !== "unmodified";
        if (failed) onFailRef.current("Không lưu được bản sửa.");
        else onReanalyzeRef.current();
      } else if (data.MessageId === "UI_Close") {
        onCloseRef.current();
      }
    }

    window.addEventListener("message", onMessage);
    return () => window.removeEventListener("message", onMessage);
  }, [src]);

  return (
    <iframe
      ref={frameRef}
      className="editor-frame"
      title="Soạn thảo"
      src={src}
    />
  );
}
