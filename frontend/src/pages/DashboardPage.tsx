import { useEffect, useState } from "react";
import { api } from "../api";
import type { DocumentResult, Space } from "../types";
import { Card, CardContent, CardHeader, CardTitle } from "../components/ui/card";
import { FileText, CheckCircle2, Clock, Puzzle, AlertTriangle, FolderOpen } from "lucide-react";

type DashboardPageProps = {
  selectedSpace: Space | null;
  token: string;
};

export function DashboardPage({ selectedSpace, token }: DashboardPageProps) {
  const [documents, setDocuments] = useState<DocumentResult[]>([]);
  const [stats, setStats] = useState({
    total: 0,
    completed: 0,
    processing: 0,
    failed: 0,
    total_chunks: 0,
  });
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    if (!selectedSpace) {
      setDocuments([]);
      setStats({ total: 0, completed: 0, processing: 0, failed: 0, total_chunks: 0 });
      return;
    }

    setLoading(true);
    // 同时获取统计数据和最近文档列表
    Promise.all([
      api.getDocumentStats(token, selectedSpace.id),
      api.listDocuments(token, selectedSpace.id, 1, 5), // 只获取最近5条
    ])
      .then(([statsData, docsData]) => {
        setStats(statsData);
        setDocuments(docsData.items);
      })
      .catch(() => {
        setDocuments([]);
        setStats({ total: 0, completed: 0, processing: 0, failed: 0, total_chunks: 0 });
      })
      .finally(() => setLoading(false));
  }, [selectedSpace, token]);

  if (!selectedSpace) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
        <div className="bg-primary/10 p-6 rounded-full mb-6">
          <FolderOpen className="w-12 h-12 text-primary" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">请先选择一个空间</h2>
        <p className="text-muted-foreground max-w-sm">
          从左侧边栏顶部的下拉菜单中选择一个已有的空间，或前往系统设置创建一个新空间。
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight">仪表盘</h1>
        <p className="text-muted-foreground">当前空间：{selectedSpace.name}</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-4">
        <Card className="border-l-4 border-l-primary">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">文档总数</CardTitle>
            <div className="bg-primary/10 p-2 rounded-lg">
              <FileText className="w-4 h-4 text-primary" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-primary">{stats.total}</div>
          </CardContent>
        </Card>
        <Card className="border-l-4 border-l-emerald-500">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">已完成</CardTitle>
            <div className="bg-emerald-50 dark:bg-emerald-900/20 p-2 rounded-lg">
              <CheckCircle2 className="w-4 h-4 text-emerald-500" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-emerald-600">{stats.completed}</div>
          </CardContent>
        </Card>
        <Card className="border-l-4 border-l-blue-500">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">处理中</CardTitle>
            <div className="bg-blue-50 dark:bg-blue-900/20 p-2 rounded-lg">
              <Clock className="w-4 h-4 text-blue-500" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-blue-600">{stats.processing}</div>
          </CardContent>
        </Card>
        <Card className="border-l-4 border-l-purple-500">
          <CardHeader className="flex flex-row items-center justify-between pb-2">
            <CardTitle className="text-sm font-medium text-muted-foreground">知识片段</CardTitle>
            <div className="bg-purple-50 dark:bg-purple-900/20 p-2 rounded-lg">
              <Puzzle className="w-4 h-4 text-purple-500" />
            </div>
          </CardHeader>
          <CardContent>
            <div className="text-3xl font-bold text-purple-600">{stats.total_chunks}</div>
          </CardContent>
        </Card>
      </div>

      {stats.failed > 0 && (
        <div className="bg-amber-50 dark:bg-amber-900/20 border border-amber-200 dark:border-amber-800 text-amber-800 dark:text-amber-400 p-4 rounded-lg flex items-start gap-3">
          <AlertTriangle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-semibold text-sm">处理失败警告</h3>
            <p className="text-sm mt-1">有 {stats.failed} 个文档处理失败，请前往"文档管理"页面查看详情或重试。</p>
          </div>
        </div>
      )}

      <Card>
        <CardHeader>
          <CardTitle>最近文档</CardTitle>
        </CardHeader>
        <CardContent>
          {loading ? (
            <div className="py-8 text-center text-muted-foreground">加载中...</div>
          ) : documents.length === 0 ? (
            <div className="py-8 text-center text-muted-foreground">
              暂无文档，前往<span className="text-primary font-medium mx-1">文档管理</span>页面上传
            </div>
          ) : (
            <div className="space-y-4">
              {documents.slice(0, 5).map((doc) => (
                <div key={doc.id} className="flex items-center justify-between p-4 rounded-lg border bg-muted/30">
                  <div className="flex items-center gap-4">
                    <div className="bg-background p-2 rounded shadow-sm border">
                      <FileText className="w-5 h-5 text-primary" />
                    </div>
                    <div>
                      <h4 className="font-medium text-sm">{doc.filename}</h4>
                      <p className="text-xs text-muted-foreground mt-1">{doc.chunk_count} 个片段</p>
                    </div>
                  </div>
                  <div>
                    {doc.status === "COMPLETED" && (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-emerald-50 text-emerald-700 dark:bg-emerald-900/20 dark:text-emerald-400 border border-emerald-200 dark:border-emerald-800/30">
                        <CheckCircle2 className="w-3.5 h-3.5" /> 已完成
                      </span>
                    )}
                    {doc.status === "PROCESSING" && (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-blue-50 text-blue-700 dark:bg-blue-900/20 dark:text-blue-400 border border-blue-200 dark:border-blue-800/30">
                        <Clock className="w-3.5 h-3.5" /> 处理中
                      </span>
                    )}
                    {doc.status === "FAILED" && (
                      <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-red-50 text-red-700 dark:bg-red-900/20 dark:text-red-400 border border-red-200 dark:border-red-800/30">
                        <AlertTriangle className="w-3.5 h-3.5" /> 失败
                      </span>
                    )}
                  </div>
                </div>
              ))}
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
