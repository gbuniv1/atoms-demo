import { Button } from "@/components/ui/button";
import { ScrollArea } from "@/components/ui/scroll-area";
import {
  LayoutGrid,
  ExternalLink,
  Trash2,
  Clock,
  FileCode,
  FolderOpen,
} from "lucide-react";
import type { AppInfo } from "@/services/api";
import { getPreviewUrl } from "@/services/api";

interface AppManagerProps {
  apps: AppInfo[];
  selectedAppId: string | null;
  onSelectApp: (app: AppInfo) => void;
  onDeleteApp: (appId: string) => void;
}

export default function AppManager({
  apps = [],
  selectedAppId,
  onSelectApp,
  onDeleteApp,
}: AppManagerProps) {
  const handleOpenInNewWindow = (app: AppInfo) => {
    window.open(getPreviewUrl(app.id), "_blank");
  };

  const formatDate = (dateStr: string) => {
    const date = new Date(dateStr);
    return date.toLocaleString("zh-CN", {
      month: "2-digit",
      day: "2-digit",
      hour: "2-digit",
      minute: "2-digit",
    });
  };

  return (
    <div className="flex flex-col h-full bg-slate-900">
      {/* Header */}
      <div className="flex items-center gap-3 px-5 py-4 border-b border-slate-700/50 bg-slate-800/50 backdrop-blur-sm">
        <div className="flex items-center justify-center w-9 h-9 rounded-xl bg-cyan-500/20">
          <LayoutGrid className="w-5 h-5 text-cyan-400" />
        </div>
        <div>
          <h2 className="text-base font-semibold text-slate-100">应用管理</h2>
          <p className="text-xs text-slate-400">{apps.length} 个应用</p>
        </div>
      </div>

      {/* App List */}
      <ScrollArea className="flex-1 px-3 py-3">
        {apps.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-48 text-slate-500">
            <FolderOpen className="w-12 h-12 mb-3 opacity-30" />
            <p className="text-sm">暂无应用</p>
            <p className="text-xs mt-1">通过聊天生成你的第一个应用</p>
          </div>
        ) : (
          <div className="space-y-2">
            {apps.map((app) => (
              <div
                key={app.id}
                className={`group relative rounded-xl border p-3 cursor-pointer transition-all duration-200 ${
                  selectedAppId === app.id
                    ? "bg-indigo-500/10 border-indigo-500/40 shadow-lg shadow-indigo-500/5"
                    : "bg-slate-800/50 border-slate-700/30 hover:bg-slate-800 hover:border-slate-600/50"
                }`}
                onClick={() => onSelectApp(app)}
              >
                <div className="flex items-start gap-3">
                  <div className="flex-shrink-0 w-10 h-10 rounded-lg bg-gradient-to-br from-indigo-500/20 to-cyan-500/20 flex items-center justify-center">
                    <FileCode className="w-5 h-5 text-indigo-400" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <h3 className="text-sm font-medium text-slate-200 truncate">
                      {app.name}
                    </h3>
                    <p className="text-xs text-slate-500 truncate mt-0.5">
                      {app.description}
                    </p>
                    <div className="flex items-center gap-1 mt-1.5 text-xs text-slate-600">
                      <Clock className="w-3 h-3" />
                      <span>{formatDate(app.created_at)}</span>
                    </div>
                  </div>
                </div>

                {/* Action buttons */}
                <div className="absolute top-2 right-2 flex gap-1 opacity-0 group-hover:opacity-100 transition-opacity">
                  <Button
                    size="icon"
                    variant="ghost"
                    className="w-7 h-7 text-slate-400 hover:text-cyan-400 hover:bg-cyan-500/10"
                    onClick={(e) => {
                      e.stopPropagation();
                      handleOpenInNewWindow(app);
                    }}
                    title="新窗口打开"
                  >
                    <ExternalLink className="w-3.5 h-3.5" />
                  </Button>
                  <Button
                    size="icon"
                    variant="ghost"
                    className="w-7 h-7 text-slate-400 hover:text-red-400 hover:bg-red-500/10"
                    onClick={(e) => {
                      e.stopPropagation();
                      onDeleteApp(app.id);
                    }}
                    title="删除"
                  >
                    <Trash2 className="w-3.5 h-3.5" />
                  </Button>
                </div>
              </div>
            ))}
          </div>
        )}
      </ScrollArea>
    </div>
  );
}