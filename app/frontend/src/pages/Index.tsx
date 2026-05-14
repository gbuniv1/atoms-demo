import { useState, useCallback, useEffect } from "react";
import ChatPanel from "@/components/ChatPanel";
import AppManager from "@/components/AppManager";
import PreviewPanel from "@/components/PreviewPanel";
import { deleteApp as apiDeleteApp, fetchApps } from "@/services/api";
import type { AppInfo } from "@/services/api";
import {
  ResizableHandle,
  ResizablePanel,
  ResizablePanelGroup,
} from "@/components/ui/resizable";
import { Tabs, TabsContent, TabsList, TabsTrigger } from "@/components/ui/tabs";
import { MessageSquare, LayoutGrid, Monitor } from "lucide-react";

export default function Index() {
  const [apps, setApps] = useState<AppInfo[]>([]);
  const [selectedApp, setSelectedApp] = useState<AppInfo | null>(null);
  const [activeTab, setActiveTab] = useState<string>("chat");

  // Load persisted apps from backend on page load
  useEffect(() => {
    fetchApps()
      .then((loadedApps) => {
        setApps(loadedApps);
      })
      .catch(() => {
        // Backend might not be running, ignore
      });
  }, []);

  const handleAppGenerated = useCallback((appInfo: AppInfo) => {
    setApps((prev) => [appInfo, ...prev]);
    setSelectedApp(appInfo);
    setActiveTab("preview");
  }, []);

  const handleSelectApp = useCallback((app: AppInfo) => {
    setSelectedApp(app);
    setActiveTab("preview");
  }, []);

  const handleDeleteApp = useCallback(
    async (appId: string) => {
      try {
        await apiDeleteApp(appId);
      } catch {
        // API might fail if backend is not running, still remove from local state
      }
      setApps((prev) => prev.filter((a) => a.id !== appId));
      if (selectedApp?.id === appId) {
        setSelectedApp(null);
      }
    },
    [selectedApp]
  );

  const handleClosePreview = useCallback(() => {
    setSelectedApp(null);
    setActiveTab("chat");
  }, []);

  return (
    <div className="h-screen w-screen bg-slate-950 overflow-hidden">
      {/* Desktop Layout */}
      <div className="hidden md:block h-full">
        <ResizablePanelGroup direction="horizontal">
          {/* Left: Chat */}
          <ResizablePanel defaultSize={35} minSize={25} maxSize={50}>
            <ChatPanel
              onAppGenerated={handleAppGenerated}
              onPreviewApp={handleSelectApp}
            />
          </ResizablePanel>

          <ResizableHandle className="w-px bg-slate-700/50 hover:bg-indigo-500/50 transition-colors" />

          {/* Middle: App Manager */}
          <ResizablePanel defaultSize={20} minSize={15} maxSize={30}>
            <AppManager
              apps={apps}
              selectedAppId={selectedApp?.id || null}
              onSelectApp={handleSelectApp}
              onDeleteApp={handleDeleteApp}
            />
          </ResizablePanel>

          <ResizableHandle className="w-px bg-slate-700/50 hover:bg-indigo-500/50 transition-colors" />

          {/* Right: Preview */}
          <ResizablePanel defaultSize={45} minSize={30}>
            <PreviewPanel app={selectedApp} onClose={handleClosePreview} />
          </ResizablePanel>
        </ResizablePanelGroup>
      </div>

      {/* Mobile Layout */}
      <div className="md:hidden h-full">
        <Tabs
          value={activeTab}
          onValueChange={setActiveTab}
          className="flex flex-col h-full"
        >
          <div className="flex-1 overflow-hidden">
            <TabsContent value="chat" className="h-full m-0">
              <ChatPanel
                onAppGenerated={handleAppGenerated}
                onPreviewApp={handleSelectApp}
              />
            </TabsContent>
            <TabsContent value="apps" className="h-full m-0">
              <AppManager
                apps={apps}
                selectedAppId={selectedApp?.id || null}
                onSelectApp={handleSelectApp}
                onDeleteApp={handleDeleteApp}
              />
            </TabsContent>
            <TabsContent value="preview" className="h-full m-0">
              <PreviewPanel app={selectedApp} onClose={handleClosePreview} />
            </TabsContent>
          </div>

          <TabsList className="w-full rounded-none bg-slate-800 border-t border-slate-700/50 h-14 px-2">
            <TabsTrigger
              value="chat"
              className="flex-1 data-[state=active]:bg-indigo-500/20 data-[state=active]:text-indigo-400 text-slate-400"
            >
              <div className="flex flex-col items-center gap-0.5">
                <MessageSquare className="w-4 h-4" />
                <span className="text-[10px]">聊天</span>
              </div>
            </TabsTrigger>
            <TabsTrigger
              value="apps"
              className="flex-1 data-[state=active]:bg-indigo-500/20 data-[state=active]:text-indigo-400 text-slate-400"
            >
              <div className="flex flex-col items-center gap-0.5">
                <LayoutGrid className="w-4 h-4" />
                <span className="text-[10px]">应用</span>
              </div>
            </TabsTrigger>
            <TabsTrigger
              value="preview"
              className="flex-1 data-[state=active]:bg-indigo-500/20 data-[state=active]:text-indigo-400 text-slate-400"
            >
              <div className="flex flex-col items-center gap-0.5">
                <Monitor className="w-4 h-4" />
                <span className="text-[10px]">预览</span>
              </div>
            </TabsTrigger>
          </TabsList>
        </Tabs>
      </div>
    </div>
  );
}