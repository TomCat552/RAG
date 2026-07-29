import { useEffect, useMemo, useState } from "react";
import { api } from "../api";
import type { GraphEntityDetail, GraphNode, GraphOverview, Space } from "../types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Button } from "../components/ui/button";
import { FolderOpen, GitBranch, Network, RefreshCw, Sparkles, FileText, Link2, ScanSearch } from "lucide-react";

type GraphPageProps = {
  selectedSpace: Space | null;
  token: string;
};

function colorForType(type: string): string {
  const palette: Record<string, string> = {
    Person: "bg-blue-100 text-blue-700 dark:bg-blue-900/30 dark:text-blue-300",
    Organization: "bg-emerald-100 text-emerald-700 dark:bg-emerald-900/30 dark:text-emerald-300",
    Technology: "bg-purple-100 text-purple-700 dark:bg-purple-900/30 dark:text-purple-300",
    Project: "bg-amber-100 text-amber-700 dark:bg-amber-900/30 dark:text-amber-300",
    Concept: "bg-slate-100 text-slate-700 dark:bg-slate-800 dark:text-slate-300",
  };
  return palette[type] || palette.Concept;
}

export function GraphPage({ selectedSpace, token }: GraphPageProps) {
  const [overview, setOverview] = useState<GraphOverview | null>(null);
  const [detail, setDetail] = useState<GraphEntityDetail | null>(null);
  const [selectedEntityId, setSelectedEntityId] = useState<string>("");
  const [loading, setLoading] = useState(false);
  const [detailLoading, setDetailLoading] = useState(false);
  const [normalizing, setNormalizing] = useState(false);

  const loadOverview = async () => {
    if (!selectedSpace) return;
    setLoading(true);
    try {
      const data = await api.getSpaceGraph(token, selectedSpace.id, 24);
      setOverview(data);
      setSelectedEntityId((prev) => prev || data.top_entities[0]?.id || "");
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    if (!selectedSpace) {
      setOverview(null);
      setDetail(null);
      setSelectedEntityId("");
      return;
    }

    void loadOverview();
  }, [selectedSpace, token]);

  useEffect(() => {
    if (!selectedSpace || !selectedEntityId) {
      setDetail(null);
      return;
    }

    setDetailLoading(true);
    api.getEntityGraphDetail(token, selectedSpace.id, selectedEntityId, 20)
      .then(setDetail)
      .finally(() => setDetailLoading(false));
  }, [selectedSpace, selectedEntityId, token]);

  const nodeLookup = useMemo(() => {
    const map = new Map<string, GraphNode>();
    overview?.top_entities.forEach((node) => map.set(node.id, node));
    return map;
  }, [overview]);

  if (!selectedSpace) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
        <div className="bg-primary/10 p-6 rounded-full mb-6">
          <FolderOpen className="w-12 h-12 text-primary" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">请先选择一个空间</h2>
        <p className="text-muted-foreground max-w-sm">选择空间后即可查看该空间的知识图谱。</p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between gap-4 flex-wrap">
        <div className="flex flex-col gap-1">
          <h1 className="text-3xl font-bold tracking-tight">知识图谱</h1>
          <p className="text-muted-foreground">查看实体、关系、抽取状态和文档片段来源。实体归一化改为手动触发。</p>
        </div>
        <div className="flex items-center gap-2">
          <Button
            onClick={async () => {
              if (!selectedSpace) return;
              setNormalizing(true);
              try {
                const result = await api.normalizeSpaceGraph(token, selectedSpace.id);
                alert(`AI 归一化完成\n合并组数: ${result.merged_groups}\n影响实体数: ${result.affected_entities}`);
                await loadOverview();
              } catch (error) {
                alert(error instanceof Error ? error.message : "AI 归一化失败");
              } finally {
                setNormalizing(false);
              }
            }}
            disabled={normalizing}
          >
            {normalizing ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <Sparkles className="w-4 h-4 mr-2" />}
            {normalizing ? "归一化中..." : "AI 归一化"}
          </Button>
          <Button variant="outline" onClick={() => void loadOverview()}>
            <RefreshCw className="w-4 h-4 mr-2" /> 刷新图谱
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 xl:grid-cols-4 gap-4">
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-muted-foreground">实体数</div>
            <div className="text-3xl font-bold mt-2">{overview?.entity_count ?? 0}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-muted-foreground">关系数</div>
            <div className="text-3xl font-bold mt-2">{overview?.relation_count ?? 0}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-muted-foreground">Chunk 数</div>
            <div className="text-3xl font-bold mt-2">{overview?.chunk_count ?? 0}</div>
          </CardContent>
        </Card>
        <Card>
          <CardContent className="pt-6">
            <div className="text-sm text-muted-foreground">文档数</div>
            <div className="text-3xl font-bold mt-2">{overview?.document_count ?? 0}</div>
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[1.2fr_0.8fr] gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Network className="w-5 h-5 text-primary" /> 核心实体</CardTitle>
            <CardDescription>按关联度和文档覆盖排序的高频实体</CardDescription>
          </CardHeader>
          <CardContent>
            {loading ? (
              <div className="py-10 text-center text-muted-foreground">加载中...</div>
            ) : !overview || overview.top_entities.length === 0 ? (
              <div className="py-10 text-center text-muted-foreground">当前空间还没有图谱实体</div>
            ) : (
              <div className="space-y-3">
                {overview.top_entities.map((node) => (
                  <button
                    key={node.id}
                    type="button"
                    onClick={() => setSelectedEntityId(node.id)}
                    className={`w-full text-left rounded-xl border p-4 transition ${selectedEntityId === node.id ? "border-primary bg-primary/5" : "hover:bg-muted/40"}`}
                  >
                    <div className="flex items-start justify-between gap-3">
                      <div>
                        <div className="font-semibold text-base">{node.label}</div>
                        <div className="mt-2 flex items-center gap-2 flex-wrap">
                          <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${colorForType(node.node_type)}`}>{node.node_type}</span>
                          <span className="text-xs text-muted-foreground">关联 {node.degree} 条边</span>
                          <span className="text-xs text-muted-foreground">命中 {node.document_count} 个片段</span>
                        </div>
                      </div>
                      <Sparkles className="w-4 h-4 text-primary shrink-0" />
                    </div>
                    {node.description && <p className="text-sm text-muted-foreground mt-3 line-clamp-2">{node.description}</p>}
                    {node.aliases.length > 1 && <p className="text-xs text-muted-foreground mt-2">别名: {node.aliases.join(" / ")}</p>}
                  </button>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><GitBranch className="w-5 h-5 text-primary" /> 实体关系</CardTitle>
            <CardDescription>当前概览中的高频关系边</CardDescription>
          </CardHeader>
          <CardContent>
            {!overview || overview.edges.length === 0 ? (
              <div className="py-10 text-center text-muted-foreground">暂无关系数据</div>
            ) : (
              <div className="space-y-3">
                {overview.edges.map((edge, index) => (
                  <div key={`${edge.source}-${edge.target}-${index}`} className="rounded-xl border p-4 bg-muted/20">
                    <div className="font-medium text-sm">
                      {nodeLookup.get(edge.source)?.label || edge.source} <span className="text-primary">[{edge.relation_type}]</span> {nodeLookup.get(edge.target)?.label || edge.target}
                    </div>
                    <div className="text-xs text-muted-foreground mt-2">权重 {edge.weight}</div>
                    {edge.description && <div className="text-sm text-muted-foreground mt-2">{edge.description}</div>}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>
      </div>

      <div className="grid grid-cols-1 xl:grid-cols-[0.9fr_1.1fr] gap-6">
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><ScanSearch className="w-5 h-5 text-primary" /> 抽取状态</CardTitle>
            <CardDescription>每个文档的图谱抽取任务状态</CardDescription>
          </CardHeader>
          <CardContent>
            {!overview || overview.jobs.length === 0 ? (
              <div className="py-10 text-center text-muted-foreground">暂无抽取任务记录</div>
            ) : (
              <div className="space-y-3">
                {overview.jobs.map((job) => (
                  <div key={job.document_id} className="rounded-xl border p-4">
                    <div className="flex items-center justify-between gap-3 flex-wrap">
                      <div className="text-sm font-medium">文档 {job.document_id.slice(0, 8)}</div>
                      <span className="text-xs px-2.5 py-1 rounded-full bg-muted">{job.status}</span>
                    </div>
                    <div className="grid grid-cols-2 gap-2 mt-3 text-xs text-muted-foreground">
                      <div>Chunks: {job.chunk_count}</div>
                      <div>实体: {job.entity_count}</div>
                      <div>关系: {job.relation_count}</div>
                      <div>别名合并: {job.aliases_merged}</div>
                    </div>
                    {job.error_message && <div className="text-xs text-red-500 mt-2">{job.error_message}</div>}
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2"><Link2 className="w-5 h-5 text-primary" /> 实体详情</CardTitle>
            <CardDescription>查看邻居关系与文档来源片段</CardDescription>
          </CardHeader>
          <CardContent>
            {detailLoading ? (
              <div className="py-10 text-center text-muted-foreground">加载实体详情中...</div>
            ) : !detail ? (
              <div className="py-10 text-center text-muted-foreground">选择左侧实体查看详情</div>
            ) : (
              <div className="space-y-5">
                <div className="rounded-xl border p-4 bg-muted/20">
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-xl font-semibold">{detail.entity.label}</h3>
                    <span className={`px-2.5 py-1 rounded-full text-xs font-medium ${colorForType(detail.entity.node_type)}`}>{detail.entity.node_type}</span>
                  </div>
                  {detail.entity.description && <p className="text-sm text-muted-foreground mt-3">{detail.entity.description}</p>}
                  {detail.entity.aliases.length > 1 && <p className="text-xs text-muted-foreground mt-3">别名: {detail.entity.aliases.join(" / ")}</p>}
                </div>

                <div>
                  <h4 className="font-semibold mb-3">邻居实体</h4>
                  <div className="flex flex-wrap gap-2">
                    {detail.neighbors.map((neighbor) => (
                      <button
                        key={neighbor.id}
                        type="button"
                        onClick={() => setSelectedEntityId(neighbor.id)}
                        className={`px-3 py-2 rounded-full text-sm border ${colorForType(neighbor.node_type)}`}
                      >
                        {neighbor.label}
                      </button>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="font-semibold mb-3">关系</h4>
                  <div className="space-y-3">
                    {detail.relations.map((relation, index) => (
                      <div key={`${relation.source}-${relation.target}-${index}`} className="rounded-xl border p-3">
                        <div className="text-sm font-medium">{relation.relation_type}</div>
                        {relation.description && <div className="text-sm text-muted-foreground mt-1">{relation.description}</div>}
                      </div>
                    ))}
                  </div>
                </div>

                <div>
                  <h4 className="font-semibold mb-3">来源片段</h4>
                  <div className="space-y-3">
                    {detail.documents.map((doc) => (
                      <div key={`${doc.document_id}-${doc.chunk_index}`} className="rounded-xl border p-4">
                        <div className="flex items-center gap-2 text-sm font-medium mb-2">
                          <FileText className="w-4 h-4 text-primary" />
                          {doc.filename}
                          <span className="text-xs text-muted-foreground">Chunk {doc.chunk_index}</span>
                        </div>
                        <pre className="whitespace-pre-wrap text-sm text-muted-foreground font-mono">{doc.content}</pre>
                      </div>
                    ))}
                  </div>
                </div>
              </div>
            )}
          </CardContent>
        </Card>
      </div>
    </div>
  );
}
