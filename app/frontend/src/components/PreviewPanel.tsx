import { Button } from "@/components/ui/button";
import {
  ExternalLink,
  Maximize2,
  Monitor,
  Smartphone,
  Tablet,
  X,
} from "lucide-react";
import { useState } from "react";
import type { AppInfo } from "@/services/api";
import { getPreviewUrl } from "@/services/api";

interface PreviewPanelProps {
  app: AppInfo | null;
  onClose: () => void;
}

type DeviceMode = "desktop" | "tablet" | "mobile";

export default function PreviewPanel({ app, onClose }: PreviewPanelProps) {
  const [deviceMode, setDeviceMode] = useState<DeviceMode>("desktop");

  if (!app) {
    return (
      <div className="flex flex-col items-center justify-center h-full bg-slate-900 text-slate-500">
        <Monitor className="w-16 h-16 mb-4 opacity-20" />
        <p className="text-sm">选择一个应用进行预览</p>
        <p className="text-xs mt-1 text-slate-600">
          或通过聊天生成新的应用
        </p>
      </div>
    );
  }

  const previewUrl = getPreviewUrl(app.id);

  const getIframeStyle = (): React.CSSProperties => {
    switch (deviceMode) {
      case "mobile":
        return {
          width: "375px",
          height: "667px",
          maxHeight: "100%",
          borderRadius: "24px",
          border: "4px solid #334155",
        };
      case "tablet":
        return {
          width: "768px",
          height: "1024px",
          maxHeight: "100%",
          maxWidth: "100%",
          borderRadius: "16px",
          border: "4px solid #334155",
        };
      default:
        return {
          width: "100%",
          height: "100%",
        };
    }
  };

  return (
    <div className="flex flex-col h-full bg-slate-900">
      {/* Header */}
      <div className="flex items-center justify-between px-4 py-3 border-b border-slate-700/50 bg-slate-800/50 backdrop-blur-sm">
        <div className="flex items-center gap-3 min-w-0">
          <div className="w-2 h-2 rounded-full bg-green-400" />
          <span className="text-sm font-medium text-slate-200 truncate">
            {app.name}
          </span>
        </div>

        <div className="flex items-center gap-1">
          {/* Device toggles */}
          <div className="flex items-center bg-slate-800 rounded-lg p-0.5 mr-2">
            <Button
              size="icon"
              variant="ghost"
              className={`w-7 h-7 ${
                deviceMode === "desktop"
                  ? "bg-slate-700 text-slate-200"
                  : "text-slate-500 hover:text-slate-300"
              }`}
              onClick={() => setDeviceMode("desktop")}
            >
              <Monitor className="w-3.5 h-3.5" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              className={`w-7 h-7 ${
                deviceMode === "tablet"
                  ? "bg-slate-700 text-slate-200"
                  : "text-slate-500 hover:text-slate-300"
              }`}
              onClick={() => setDeviceMode("tablet")}
            >
              <Tablet className="w-3.5 h-3.5" />
            </Button>
            <Button
              size="icon"
              variant="ghost"
              className={`w-7 h-7 ${
                deviceMode === "mobile"
                  ? "bg-slate-700 text-slate-200"
                  : "text-slate-500 hover:text-slate-300"
              }`}
              onClick={() => setDeviceMode("mobile")}
            >
              <Smartphone className="w-3.5 h-3.5" />
            </Button>
          </div>

          <Button
            size="icon"
            variant="ghost"
            className="w-7 h-7 text-slate-400 hover:text-cyan-400"
            onClick={() => window.open(previewUrl, "_blank")}
            title="新窗口打开"
          >
            <ExternalLink className="w-3.5 h-3.5" />
          </Button>
          <Button
            size="icon"
            variant="ghost"
            className="w-7 h-7 text-slate-400 hover:text-slate-200"
            onClick={onClose}
            title="关闭预览"
          >
            <X className="w-3.5 h-3.5" />
          </Button>
        </div>
      </div>

      {/* Preview Area */}
      <div className="flex-1 flex items-center justify-center bg-slate-950/50 p-4 overflow-auto">
        <iframe
          key={app.id + deviceMode}
          src={previewUrl}
          style={getIframeStyle()}
          className="bg-white shadow-2xl"
          title={`Preview: ${app.name}`}
          sandbox="allow-scripts allow-same-origin allow-forms allow-popups"
        />
      </div>
    </div>
  );
}