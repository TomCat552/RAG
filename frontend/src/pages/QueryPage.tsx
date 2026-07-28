import { FormEvent, useState } from "react";
import { api } from "../api";
import type { QueryHit, Space } from "../types";
import { Card, CardContent } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { Textarea } from "../components/ui/textarea";
import { Search, FolderOpen, AlertCircle, Database, FileText, LayoutList } from "lucide-react";

type QueryPageProps = {
  selectedSpace: Space | null;
  token: string;
};

export function QueryPage({ selectedSpace, token }: QueryPageProps) {
  const [question, setQuestion] = useState("");
  const [topK, setTopK] = useState(5);
  const [hits, setHits] = useState<QueryHit[]>([]);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [hasSearched, setHasSearched] = useState(false);

  const handleQuery = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedSpace || !question.trim()) return;

    setLoading(true);
    setError("");
    setHasSearched(true);

    try {
      const result = await api.querySpace(token, selectedSpace.id, question.trim(), topK);
      setHits(result.hits);
    } catch (err) {
      setError(err instanceof Error ? err.message : "查询失败");
      setHits([]);
    } finally {
      setLoading(false);
    }
  };

  if (!selectedSpace) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
        <div className="bg-primary/10 p-6 rounded-full mb-6">
          <FolderOpen className="w-12 h-12 text-primary" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">请先选择一个空间</h2>
        <p className="text-muted-foreground max-w-sm">
          选择空间后即可在此搜索和查询相关的知识库内容。
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight">知识查询</h1>
        <p className="text-muted-foreground">基于向量检索和重排序的知识库问答</p>
      </div>

      <Card className="border-primary/20 shadow-sm">
        <CardContent className="pt-6">
          <form className="space-y-4" onSubmit={handleQuery}>
            <div className="relative">
              <Textarea
                className="min-h-[120px] resize-y text-base p-4 focus-visible:ring-primary"
                value={question}
                onChange={(e) => setQuestion(e.target.value)}
                placeholder="在此输入您的问题，例如：'如何配置系统的数据库连接？'"
              />
            </div>
            
            <div className="flex flex-col sm:flex-row justify-between items-center gap-4">
              <div className="flex items-center gap-2 text-sm text-muted-foreground w-full sm:w-auto">
                <LayoutList className="w-4 h-4" />
                <label>返回条数:</label>
                <select 
                  className="bg-zinc-100 dark:bg-zinc-800 border-none rounded px-2 py-1 focus:ring-1 focus:ring-primary"
                  value={topK} 
                  onChange={(e) => setTopK(Number(e.target.value))}
                >
                  {[1, 3, 5, 10, 20].map(n => (
                    <option key={n} value={n}>{n} 条结果</option>
                  ))}
                </select>
              </div>
              
              <Button 
                type="submit" 
                size="lg" 
                disabled={loading || !question.trim()}
                className="w-full sm:w-auto px-8"
              >
                {loading ? (
                  <span className="flex items-center gap-2">
                    <Search className="w-4 h-4 animate-spin" />
                    查询中...
                  </span>
                ) : (
                  <span className="flex items-center gap-2">
                    <Search className="w-4 h-4" />
                    立即查询
                  </span>
                )}
              </Button>
            </div>
          </form>
          
          <div className="mt-4 pt-4 border-t flex items-center justify-center gap-2 text-xs text-muted-foreground">
            <Database className="w-3.5 h-3.5" />
            <span>检索流程：问题向量化 → pgvector 召回 → qwen3-rerank 重排 → 结果展示</span>
          </div>
        </CardContent>
      </Card>

      {error && (
        <div className="bg-destructive/10 text-destructive p-4 rounded-lg flex items-start gap-3 border border-destructive/20">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-semibold text-sm">查询出错了</h3>
            <p className="text-sm mt-1">{error}</p>
          </div>
        </div>
      )}

      <div className="min-h-[200px]">
        {loading ? (
          <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
            <Search className="w-8 h-8 animate-pulse mb-4 text-primary/50" />
            <p>正在分析和检索知识库内容...</p>
          </div>
        ) : !hasSearched ? (
          <div className="flex flex-col items-center justify-center py-12 text-center text-muted-foreground border-2 border-dashed rounded-lg">
            <Search className="w-10 h-10 mb-4 opacity-20" />
            <h3 className="text-lg font-medium mb-1">输入问题开始查询</h3>
            <p className="text-sm">系统将从空间中提取最相关的内容片段</p>
          </div>
        ) : hits.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-12 text-center text-muted-foreground border-2 border-dashed rounded-lg">
            <AlertCircle className="w-10 h-10 mb-4 opacity-20" />
            <h3 className="text-lg font-medium mb-1">未找到相关结果</h3>
            <p className="text-sm">尝试换个问法，或检查相关文档是否已上传并处理成功</p>
          </div>
        ) : (
          <div className="space-y-4">
            <div className="flex items-center justify-between pb-2 border-b">
              <h2 className="text-xl font-semibold">查询结果</h2>
              <span className="text-sm text-muted-foreground px-2 py-1 bg-zinc-100 dark:bg-zinc-800 rounded-full">
                共召回 {hits.length} 条内容
              </span>
            </div>
            
            <div className="space-y-6 mt-4">
              {hits.map((hit, index) => {
                const rankColors = [
                  'bg-yellow-500', 'bg-gray-400', 'bg-amber-600',
                  'bg-blue-500', 'bg-purple-500', 'bg-pink-500',
                  'bg-indigo-500', 'bg-teal-500', 'bg-cyan-500', 'bg-emerald-500'
                ];
                return (
                  <Card key={`${hit.document_id}-${hit.chunk_index}`} className="overflow-hidden border-border hover:border-primary/30 hover:shadow-md transition-all">
                    <div className="bg-muted/30 px-4 py-3 border-b flex items-center justify-between gap-4 flex-wrap">
                      <div className="flex items-center gap-3">
                        <span className={`flex items-center justify-center w-7 h-7 rounded-full ${rankColors[index] || 'bg-gray-500'} text-white text-xs font-bold shrink-0 shadow-sm`}>
                          {index + 1}
                        </span>
                        <div className="flex items-center gap-2 min-w-0">
                          <div className="bg-blue-50 dark:bg-blue-900/20 p-1 rounded">
                            <FileText className="w-4 h-4 text-blue-500 shrink-0" />
                          </div>
                          <span className="font-medium text-sm truncate" title={hit.filename}>{hit.filename}</span>
                        </div>
                      </div>
                      <div className="flex items-center gap-4 text-xs">
                        <span className="text-muted-foreground">
                          片段 <span className="font-mono bg-muted px-1.5 py-0.5 rounded text-[10px]">{hit.chunk_index}</span>
                        </span>
                        <span className="inline-flex items-center gap-1 text-emerald-600 dark:text-emerald-400 font-medium">
                          相关度: {(hit.score * 100).toFixed(1)}%
                          <div className="w-16 h-1.5 bg-muted rounded-full overflow-hidden ml-1 hidden sm:block">
                            <div className="h-full bg-emerald-500 rounded-full" style={{ width: `${hit.score * 100}%` }} />
                          </div>
                        </span>
                      </div>
                    </div>
                    <CardContent className="p-0">
                      <pre className="p-4 m-0 text-sm font-mono whitespace-pre-wrap leading-relaxed text-foreground/80">
                        {hit.content}
                      </pre>
                    </CardContent>
                  </Card>
                );
              })}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
