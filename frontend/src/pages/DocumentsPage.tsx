import { FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import type { DocumentPreview, DocumentResult, Space } from "../types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Button } from "../components/ui/button";
import { 
  FileText, Upload, Trash2, Search, RefreshCw, X, 
  CheckCircle2, Clock, AlertTriangle, Eye, AlertCircle, Network
} from "lucide-react";

type DocumentsPageProps = {
  selectedSpace: Space | null;
  token: string;
  userRole?: string;
};

export function DocumentsPage({ selectedSpace, token, userRole }: DocumentsPageProps) {
  const [documents, setDocuments] = useState<DocumentResult[]>([]);
  const [total, setTotal] = useState(0);
  const [totalPages, setTotalPages] = useState(0);
  const [currentPage, setCurrentPage] = useState(1);
  const [pageSize] = useState(20);
  const [keyword, setKeyword] = useState("");
  const [loading, setLoading] = useState(false);
  const [files, setFiles] = useState<File[]>([]);
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState<{ current: number; total: number } | null>(null);
  const [preview, setPreview] = useState<DocumentPreview | null>(null);
  const [previewLoading, setPreviewLoading] = useState<string | null>(null);
  const [deleting, setDeleting] = useState<string | null>(null);
  const [selectedDocs, setSelectedDocs] = useState<Set<string>>(new Set());
  const [batchDeleting, setBatchDeleting] = useState(false);
  const [resyncing, setResyncing] = useState<string | null>(null);

  const isAdmin = userRole === "ADMIN";
  const isReadonly = userRole === "READONLY";
  const canUpload = !isReadonly;
  const canDelete = isAdmin;

  useEffect(() => {
    if (!selectedSpace) {
      resetState();
      return;
    }

    loadDocuments();
    const interval = setInterval(loadDocuments, 10000);
    return () => clearInterval(interval);
  }, [selectedSpace, token, currentPage, keyword]);

  const resetState = () => {
    setDocuments([]);
    setTotal(0);
    setTotalPages(0);
    setCurrentPage(1);
    setSelectedDocs(new Set());
  };

  const loadDocuments = async () => {
    if (!selectedSpace) return;
    setLoading(true);
    try {
      const result = await api.listDocuments(token, selectedSpace.id, currentPage, pageSize, keyword || undefined);
      setDocuments(result.items);
      setTotal(result.total);
      setTotalPages(result.total_pages);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  };

  const handleUpload = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedSpace || files.length === 0) return;

    setUploading(true);
    setUploadProgress({ current: 0, total: files.length });

    try {
      const result = await api.batchUploadDocuments(token, selectedSpace.id, files);
      
      if (result.failed_count > 0) {
        alert(`上传完成：${result.success_count} 个成功，${result.failed_count} 个失败\n失败文件：${result.failed_files.join(", ")}`);
      } else {
        alert(`成功上传 ${result.success_count} 个文件`);
      }
      
      setFiles([]);
      await loadDocuments();
    } catch (err) {
      alert(err instanceof Error ? err.message : "上传失败");
    } finally {
      setUploading(false);
      setUploadProgress(null);
    }
  };

  const handleDelete = async (documentId: string, filename: string) => {
    if (!selectedSpace) return;
    if (!confirm(`确定要删除文档 "${filename}" 吗？\n\n删除后将同时删除所有向量数据，此操作不可恢复。`)) {
      return;
    }

    setDeleting(documentId);
    try {
      await api.deleteDocument(token, selectedSpace.id, documentId);
      await loadDocuments();
      if (preview?.document_id === documentId) {
        setPreview(null);
      }
      setSelectedDocs(prev => {
        const next = new Set(prev);
        next.delete(documentId);
        return next;
      });
    } catch (err) {
      alert(err instanceof Error ? err.message : "删除失败");
    } finally {
      setDeleting(null);
    }
  };

  const handleBatchDelete = async () => {
    if (!selectedSpace || selectedDocs.size === 0) return;
    if (!confirm(`确定要删除选中的 ${selectedDocs.size} 个文档吗？\n\n此操作不可恢复。`)) {
      return;
    }

    setBatchDeleting(true);
    try {
      const result = await api.batchDeleteDocuments(token, selectedSpace.id, Array.from(selectedDocs));
      if (result.failed_count > 0) {
        alert(`成功删除 ${result.deleted_count} 个文档，${result.failed_count} 个删除失败`);
      } else {
        alert(`成功删除 ${result.deleted_count} 个文档`);
      }
      setSelectedDocs(new Set());
      await loadDocuments();
    } catch (err) {
      alert(err instanceof Error ? err.message : "批量删除失败");
    } finally {
      setBatchDeleting(false);
    }
  };

  const handleResync = async (documentId: string, filename: string) => {
    if (!selectedSpace) return;
    if (!confirm(`确定要重新同步文档 "${filename}" 的知识图谱吗？\n\n此操作会重新调用 AI 抽取实体和关系。`)) {
      return;
    }

    setResyncing(documentId);
    try {
      const result = await api.resyncDocumentGraph(token, selectedSpace.id, documentId);
      if (result.success) {
        alert(`图谱同步完成：${result.entity_count} 个实体，${result.relation_count} 个关系`);
      } else {
        alert(`图谱同步失败：${result.error_message || "未知错误"}`);
      }
      await loadDocuments();
    } catch (err) {
      alert(err instanceof Error ? err.message : "图谱同步失败");
    } finally {
      setResyncing(null);
    }
  };

  const handlePreview = async (documentId: string) => {
    if (!selectedSpace) return;
    setPreviewLoading(documentId);
    try {
      const result = await api.getDocumentPreview(token, selectedSpace.id, documentId);
      setPreview(result);
    } catch (err) {
      alert(err instanceof Error ? err.message : "获取预览失败");
    } finally {
      setPreviewLoading(null);
    }
  };

  const toggleSelectDoc = (docId: string) => {
    setSelectedDocs(prev => {
      const next = new Set(prev);
      if (next.has(docId)) {
        next.delete(docId);
      } else {
        next.add(docId);
      }
      return next;
    });
  };

  const toggleSelectAll = () => {
    if (selectedDocs.size === documents.length) {
      setSelectedDocs(new Set());
    } else {
      setSelectedDocs(new Set(documents.map(d => d.id)));
    }
  };

  const handleSearch = (e: FormEvent) => {
    e.preventDefault();
    setCurrentPage(1);
    loadDocuments();
  };

  if (!selectedSpace) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
        <div className="bg-primary/10 p-6 rounded-full mb-6">
          <FileText className="w-12 h-12 text-primary" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">请先选择一个空间</h2>
        <p className="text-muted-foreground max-w-sm">
          选择空间后即可查看和管理其中的文档。
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight">文档管理</h1>
        <p className="text-muted-foreground">
          {isReadonly ? "当前为只读权限" : "上传和管理知识库文档"}
        </p>
      </div>

      {canUpload && (
        <Card>
          <CardHeader>
            <CardTitle>上传文档</CardTitle>
            <CardDescription>支持 TXT、Markdown、PDF、Word、PPT、Excel、图片等格式</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="flex items-center gap-4" onSubmit={handleUpload}>
              <div className="flex-1 relative">
                <input
                  type="file"
                  id="file-input"
                  multiple
                  onChange={(e) => {
                    const fileList = e.target.files;
                    if (fileList) {
                      setFiles(Array.from(fileList));
                    }
                  }}
                  accept=".txt,.md,.pdf,.doc,.docx,.ppt,.pptx,.xls,.xlsx,.png,.jpg,.jpeg"
                  className="absolute inset-0 w-full h-full opacity-0 cursor-pointer"
                />
                <div className={`flex items-center justify-center h-12 px-4 rounded-md border-2 border-dashed transition-colors ${files.length > 0 ? 'border-primary bg-primary/5 text-primary' : 'border-input hover:border-primary/50 text-muted-foreground'}`}>
                  {files.length > 0 ? (
                    <span className="flex items-center gap-2 font-medium">
                      <FileText className="w-4 h-4" />
                      已选择 {files.length} 个文件
                    </span>
                  ) : (
                    <span className="flex items-center gap-2">
                      <Upload className="w-4 h-4" />
                      点击选择或拖拽文件到此处（支持多选）
                    </span>
                  )}
                </div>
              </div>
              <Button type="submit" disabled={files.length === 0 || uploading} className="h-12 px-8">
                {uploading ? (
                  <>
                    <RefreshCw className="w-4 h-4 mr-2 animate-spin" />
                    {uploadProgress ? `上传中 ${uploadProgress.current}/${uploadProgress.total}` : "上传中..."}
                  </>
                ) : (
                  <>
                    <Upload className="w-4 h-4 mr-2" />
                    上传文档
                  </>
                )}
              </Button>
            </form>
            {files.length > 0 && !uploading && (
              <div className="mt-3 flex flex-wrap gap-2">
                {files.map((f, index) => (
                  <span key={index} className="inline-flex items-center gap-1 text-xs bg-primary/10 text-primary px-2 py-1 rounded">
                    <FileText className="w-3 h-3" />
                    {f.name}
                    <button
                      type="button"
                      onClick={() => setFiles(prev => prev.filter((_, i) => i !== index))}
                      className="ml-1 hover:text-destructive"
                    >
                      <X className="w-3 h-3" />
                    </button>
                  </span>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      )}

      {isReadonly && (
        <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 text-blue-800 dark:text-blue-400 p-4 rounded-lg flex items-start gap-3">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-semibold text-sm">权限提示</h3>
            <p className="text-sm mt-1">您当前为只读权限，无法上传或删除文档。</p>
          </div>
        </div>
      )}

      <Card>
        <CardHeader className="pb-4">
          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div>
              <CardTitle>文档列表</CardTitle>
              <CardDescription>共 {total} 个文档</CardDescription>
            </div>
            <div className="flex items-center gap-3 w-full md:w-auto">
              <form className="flex-1 md:w-64 relative" onSubmit={handleSearch}>
                <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
                <Input
                  type="text"
                  placeholder="搜索文档..."
                  value={keyword}
                  onChange={(e) => setKeyword(e.target.value)}
                  className="pl-9 h-10 w-full"
                />
              </form>
              <Button variant="outline" size="icon" onClick={loadDocuments} disabled={loading} title="刷新">
                <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
              </Button>
            </div>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          {canDelete && selectedDocs.size > 0 && (
            <div className="bg-blue-50 dark:bg-blue-900/20 px-6 py-3 border-y border-blue-100 dark:border-blue-900 flex items-center justify-between">
              <span className="text-sm text-blue-800 dark:text-blue-400 font-medium">
                已选择 {selectedDocs.size} 个文档
              </span>
              <div className="flex gap-2">
                <Button variant="ghost" size="sm" onClick={() => setSelectedDocs(new Set())} className="h-8">
                  取消
                </Button>
                <Button 
                  variant="destructive" 
                  size="sm" 
                  onClick={handleBatchDelete}
                  disabled={batchDeleting}
                  className="h-8"
                >
                  {batchDeleting ? "删除中..." : "批量删除"}
                </Button>
              </div>
            </div>
          )}

          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-muted-foreground uppercase bg-zinc-50/50 dark:bg-zinc-900/50">
                <tr>
                  {canDelete && (
                    <th className="px-6 py-4 w-12 text-center">
                      <input
                        type="checkbox"
                        checked={documents.length > 0 && selectedDocs.size === documents.length}
                        onChange={toggleSelectAll}
                        className="rounded border-input text-primary focus:ring-primary cursor-pointer"
                      />
                    </th>
                  )}
                  <th className="px-6 py-4 font-medium">文件名</th>
                  <th className="px-6 py-4 font-medium">片段数</th>
                  <th className="px-6 py-4 font-medium">状态</th>
                  <th className="px-6 py-4 font-medium">进度</th>
                  <th className="px-6 py-4 font-medium">创建时间</th>
                  <th className="px-6 py-4 font-medium text-right">操作</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-border">
                {documents.length === 0 ? (
                  <tr>
                    <td colSpan={canDelete ? 7 : 6} className="px-6 py-12 text-center text-muted-foreground">
                      {keyword ? "没有找到匹配的文档" : "暂无文档，请上传"}
                    </td>
                  </tr>
                ) : (
                  documents.map((doc) => (
                    <tr 
                      key={doc.id} 
                      className={`hover:bg-muted/50 transition-colors ${selectedDocs.has(doc.id) ? 'bg-blue-50/50 dark:bg-blue-900/10' : ''}`}
                    >
                      {canDelete && (
                        <td className="px-6 py-4 text-center">
                          <input
                            type="checkbox"
                            checked={selectedDocs.has(doc.id)}
                            onChange={() => toggleSelectDoc(doc.id)}
                            className="rounded border-input text-primary focus:ring-primary cursor-pointer"
                          />
                        </td>
                      )}
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-2">
                          <div className="bg-blue-50 dark:bg-blue-900/20 p-1.5 rounded">
                            <FileText className="w-4 h-4 text-blue-500 shrink-0" />
                          </div>
                          <span className="font-medium truncate max-w-[200px] md:max-w-xs">{doc.filename}</span>
                        </div>
                      </td>
                      <td className="px-6 py-4">{doc.chunk_count}</td>
                      <td className="px-6 py-4">
                        {doc.status === "COMPLETED" && (
                          <span className="inline-flex items-center gap-1.5 text-emerald-600 dark:text-emerald-400">
                            <CheckCircle2 className="w-4 h-4" /> <span className="text-xs font-medium">已完成</span>
                          </span>
                        )}
                        {doc.status === "PROCESSING" && (
                          <span className="inline-flex items-center gap-1.5 text-blue-600 dark:text-blue-400">
                            <Clock className="w-4 h-4" /> <span className="text-xs font-medium">处理中</span>
                          </span>
                        )}
                        {doc.status === "FAILED" && (
                          <span className="inline-flex items-center gap-1.5 text-red-600 dark:text-red-400">
                            <AlertTriangle className="w-4 h-4" /> <span className="text-xs font-medium">失败</span>
                          </span>
                        )}
                        {doc.graph_status && doc.status === "COMPLETED" && (
                          <div className="mt-1">
                            {doc.graph_status === "COMPLETED" && (
                              <span className="inline-flex items-center gap-1 text-xs text-emerald-500 dark:text-emerald-400">
                                <Network className="w-3 h-3" /> 图谱已同步
                              </span>
                            )}
                            {doc.graph_status === "FAILED" && (
                              <span className="inline-flex items-center gap-1 text-xs text-orange-500 dark:text-orange-400" title={doc.graph_error || undefined}>
                                <AlertTriangle className="w-3 h-3" /> 图谱失败
                              </span>
                            )}
                            {doc.graph_status === "PROCESSING" && (
                              <span className="inline-flex items-center gap-1 text-xs text-blue-500 dark:text-blue-400">
                                <RefreshCw className="w-3 h-3 animate-spin" /> 图谱处理中
                              </span>
                            )}
                            {doc.graph_status === "PENDING" && (
                              <span className="inline-flex items-center gap-1 text-xs text-muted-foreground">
                                <Clock className="w-3 h-3" /> 图谱等待中
                              </span>
                            )}
                          </div>
                        )}
                      </td>
                      <td className="px-6 py-4 text-muted-foreground">
                        {doc.progress ? (
                          <span>
                            {doc.progress.stage} ({doc.progress.attempt}/{doc.progress.max_attempts})
                          </span>
                        ) : (
                          "-"
                        )}
                      </td>
                      <td className="px-6 py-4 text-muted-foreground">
                        {new Date(doc.created_at).toLocaleString()}
                      </td>
                      <td className="px-6 py-4 text-right">
                        <div className="flex items-center justify-end gap-2">
                          <Button
                            variant="outline"
                            size="sm"
                            onClick={() => handlePreview(doc.id)}
                            disabled={previewLoading === doc.id || doc.status !== "COMPLETED"}
                          >
                            {previewLoading === doc.id ? (
                              <RefreshCw className="w-4 h-4 animate-spin" />
                            ) : (
                              <Eye className="w-4 h-4" />
                            )}
                          </Button>
                          {canDelete && doc.status === "COMPLETED" && doc.graph_status === "FAILED" && (
                            <Button
                              variant="outline"
                              size="sm"
                              onClick={() => handleResync(doc.id, doc.filename)}
                              disabled={resyncing === doc.id}
                              title={`图谱同步失败：${doc.graph_error || "未知错误"}，点击重新同步`}
                              className="border-orange-300 text-orange-600 hover:bg-orange-50 dark:border-orange-700 dark:text-orange-400 dark:hover:bg-orange-900/20"
                            >
                              {resyncing === doc.id ? (
                                <RefreshCw className="w-4 h-4 animate-spin" />
                              ) : (
                                <Network className="w-4 h-4" />
                              )}
                            </Button>
                          )}
                          {canDelete && (
                            <Button
                              variant="outline"
                              size="sm"
                              className="text-destructive hover:bg-destructive hover:text-destructive-foreground border-destructive/20"
                              onClick={() => handleDelete(doc.id, doc.filename)}
                              disabled={deleting === doc.id}
                            >
                              {deleting === doc.id ? (
                                <RefreshCw className="w-4 h-4 animate-spin" />
                              ) : (
                                <Trash2 className="w-4 h-4" />
                              )}
                            </Button>
                          )}
                        </div>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
          
          {totalPages > 1 && (
            <div className="flex items-center justify-between px-6 py-4 border-t">
              <span className="text-sm text-muted-foreground">
                第 {currentPage} 页，共 {totalPages} 页
              </span>
              <div className="flex gap-2">
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(p => Math.max(1, p - 1))}
                  disabled={currentPage === 1}
                >
                  上一页
                </Button>
                <Button
                  variant="outline"
                  size="sm"
                  onClick={() => setCurrentPage(p => Math.min(totalPages, p + 1))}
                  disabled={currentPage === totalPages}
                >
                  下一页
                </Button>
              </div>
            </div>
          )}
        </CardContent>
      </Card>

      {preview && (
        <Card className="border-primary/20 shadow-md">
          <CardHeader className="flex flex-row items-center justify-between border-b pb-4 bg-muted/50 rounded-t-lg">
            <CardTitle className="text-base flex items-center gap-2">
              <Eye className="w-4 h-4 text-primary" />
              预览: {preview.filename}
            </CardTitle>
            <Button variant="ghost" size="icon" onClick={() => setPreview(null)} className="h-8 w-8 -mr-2">
              <X className="w-4 h-4" />
            </Button>
          </CardHeader>
          <CardContent className="p-0">
            <pre className="p-6 overflow-auto max-h-[500px] text-sm font-mono whitespace-pre-wrap leading-relaxed text-foreground/80">
              {preview.content}
            </pre>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
