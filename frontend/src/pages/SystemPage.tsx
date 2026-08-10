import { useEffect, useState } from "react";
import { api } from "../api";
import type { SystemConfig, User } from "../types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Button } from "../components/ui/button";
import { 
  Settings2, Search, RefreshCw, Edit2, Check, X, Trash2, 
  Image as ImageIcon, Lock,
  Database, Brain, Network
} from "lucide-react";

type SystemPageProps = {
  token: string;
  user: User;
};

type TabKey = "database" | "ai" | "image";

const tabs: { key: TabKey; label: string; icon: React.ReactNode; description: string }[] = [
  { 
    key: "database", 
    label: "数据库", 
    icon: <Database className="w-4 h-4" />,
    description: "PostgreSQL、Redis、Neo4j 连接配置"
  },
  { 
    key: "ai", 
    label: "AI 解析配置", 
    icon: <Brain className="w-4 h-4" />,
    description: "Embedding、Reranker、图谱抽取、MinerU"
  },
  { 
    key: "image", 
    label: "图床", 
    icon: <ImageIcon className="w-4 h-4" />,
    description: "Lsky Pro 图床配置"
  },
];

const databaseKeys = [
  "PGHOST", "PGPORT", "PGDATABASE", "PGUSER", "PGPASSWORD",
  "REDIS_HOST", "REDIS_PORT", "REDIS_DB", "REDIS_PASSWORD",
  "NEO4J_URI", "NEO4J_USER", "NEO4J_PASSWORD",
];

const aiKeys = [
  "EMBEDDING_API_URL", "EMBEDDING_API_KEY", "EMBEDDING_MODEL", "EMBEDDING_DIMENSION",
  "RERANKER_API_URL", "RERANKER_API_KEY", "RERANKER_MODEL", "RERANKER_TOP_N", "RERANKER_TIMEOUT_SECONDS",
  "GRAPH_API_URL", "GRAPH_API_KEY", "GRAPH_MODEL", "GRAPH_TIMEOUT_SECONDS", "GRAPH_MAX_ENTITIES_PER_CHUNK",
  "GRAPH_ENTITY_TYPES", "GRAPH_RELATION_TYPES", "GRAPH_CONCURRENCY",
  "MINERU_API_URL", "MINERU_API_KEY", "MINERU_MODEL_VERSION", "MINERU_LANGUAGE",
];

const imageKeys = [
  "LSKY_API_URL", "LSKY_API_TOKEN",
];

export function SystemPage({ token, user }: SystemPageProps) {
  const [configs, setConfigs] = useState<SystemConfig[]>([]);
  const [loading, setLoading] = useState(false);
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [editValue, setEditValue] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [filter, setFilter] = useState("");
  const [syncingGraph, setSyncingGraph] = useState(false);
  const [activeTab, setActiveTab] = useState<TabKey>("database");

  useEffect(() => {
    if (user.role !== "SUPER_ADMIN") {
      return;
    }
    loadConfigs();
  }, [token, user]);

  const loadConfigs = async () => {
    setLoading(true);
    try {
      const data = await api.listConfigs(token);
      setConfigs(data);
    } catch (err) {
      alert(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  };

  const handleEdit = (config: SystemConfig) => {
    setEditingKey(config.config_key);
    setEditValue(config.config_value || "");
    setEditDescription(config.description || "");
  };

  const handleSave = async () => {
    if (!editingKey) return;

    setSaving(true);
    try {
      await api.updateConfig(token, editingKey, editValue, editDescription);
      setEditingKey(null);
      await loadConfigs();
    } catch (err) {
      alert(err instanceof Error ? err.message : "保存失败");
    } finally {
      setSaving(false);
    }
  };

  const handleCancel = () => {
    setEditingKey(null);
    setEditValue("");
    setEditDescription("");
  };

  const handleDelete = async (configKey: string) => {
    if (!confirm(`确定要删除配置项 "${configKey}" 吗？`)) {
      return;
    }

    try {
      await api.deleteConfig(token, configKey);
      await loadConfigs();
    } catch (err) {
      alert(err instanceof Error ? err.message : "删除失败");
    }
  };

  const handleSyncGraph = async () => {
    setSyncingGraph(true);
    try {
      const result = await api.syncGraph(token);
      alert(`图谱同步完成\n用户: ${result.synced_users}\n空间: ${result.synced_spaces}\n文档: ${result.synced_documents}\nChunk: ${result.synced_chunks}\n实体: ${result.synced_entities}\n关系: ${result.synced_relations}`);
    } catch (err) {
      alert(err instanceof Error ? err.message : "图谱同步失败");
    } finally {
      setSyncingGraph(false);
    }
  };

  if (user.role !== "SUPER_ADMIN") {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
        <div className="bg-destructive/10 p-6 rounded-full mb-6">
          <Lock className="w-12 h-12 text-destructive" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">权限不足</h2>
        <p className="text-muted-foreground max-w-sm">
          仅超级管理员可以访问系统配置。
        </p>
      </div>
    );
  }

  const getFilteredConfigs = () => {
    let keys: string[] = [];
    switch (activeTab) {
      case "database":
        keys = databaseKeys;
        break;
      case "ai":
        keys = aiKeys;
        break;
      case "image":
        keys = imageKeys;
        break;
    }

    return configs.filter(config => {
      const matchTab = keys.includes(config.config_key);
      const matchFilter = !filter || 
        config.config_key.toLowerCase().includes(filter.toLowerCase()) ||
        config.description?.toLowerCase().includes(filter.toLowerCase());
      return matchTab && matchFilter;
    });
  };

  const filteredConfigs = getFilteredConfigs();

  const renderConfigTable = () => (
    <div className="overflow-x-auto">
      <table className="w-full min-w-[980px] text-sm text-left">
        <thead className="text-xs text-muted-foreground uppercase bg-muted/50">
          <tr>
            <th className="px-6 py-4 font-medium">配置项 (Key)</th>
            <th className="px-6 py-4 font-medium">值 (Value)</th>
            <th className="px-6 py-4 font-medium">描述</th>
            <th className="px-6 py-4 font-medium">更新时间</th>
            <th className="sticky right-0 z-10 px-6 py-4 font-medium text-right bg-muted/50">操作</th>
          </tr>
        </thead>
        <tbody className="divide-y divide-border">
          {loading ? (
            <tr>
              <td colSpan={5} className="px-6 py-12 text-center text-muted-foreground">
                <RefreshCw className="w-6 h-6 animate-spin mx-auto mb-2 opacity-50" />
                加载中...
              </td>
            </tr>
          ) : filteredConfigs.length === 0 ? (
            <tr>
              <td colSpan={5} className="px-6 py-12 text-center text-muted-foreground">
                {filter ? "没有找到匹配的配置项" : "暂无配置项"}
              </td>
            </tr>
          ) : (
            filteredConfigs.map((config) => {
              const isEditing = editingKey === config.config_key;
              const isSecret = config.config_key.toLowerCase().includes("password") || 
                               config.config_key.toLowerCase().includes("token") ||
                               config.config_key.toLowerCase().includes("key");
              
              return (
                <tr 
                  key={config.id} 
                  className="group hover:bg-muted/50 transition-colors"
                >
                  <td className="px-6 py-4 font-mono text-xs font-medium text-primary">
                    {config.config_key}
                  </td>
                  <td className="px-6 py-4">
                    {isEditing ? (
                      <Input
                        type={isSecret ? "password" : "text"}
                        value={editValue}
                        onChange={(e) => setEditValue(e.target.value)}
                        className="h-8 max-w-[300px]"
                      />
                    ) : (
                      <div className={`max-w-[300px] truncate ${isSecret && config.config_value ? 'text-muted-foreground tracking-[0.2em] font-mono' : ''}`}>
                        {isSecret && config.config_value ? '••••••••••••••••' : (config.config_value || <span className="text-muted-foreground italic">空</span>)}
                      </div>
                    )}
                  </td>
                  <td className="px-6 py-4">
                    {isEditing ? (
                      <Input
                        type="text"
                        value={editDescription}
                        onChange={(e) => setEditDescription(e.target.value)}
                        className="h-8 max-w-[300px]"
                      />
                    ) : (
                      <span className="text-muted-foreground">{config.description || "-"}</span>
                    )}
                  </td>
                  <td className="px-6 py-4 text-muted-foreground text-xs">
                    {config.updated_at ? new Date(config.updated_at).toLocaleString() : "-"}
                  </td>
                  <td className="sticky right-0 px-6 py-4 text-right bg-background group-hover:bg-muted/50">
                    {isEditing ? (
                      <div className="flex items-center justify-end gap-2">
                        <Button variant="default" size="sm" onClick={handleSave} disabled={saving} className="h-8 px-2">
                          {saving ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4 mr-1" />}
                          保存
                        </Button>
                        <Button variant="outline" size="sm" onClick={handleCancel} className="h-8 px-2">
                          <X className="w-4 h-4 mr-1" />
                          取消
                        </Button>
                      </div>
                    ) : (
                      <div className="flex items-center justify-end gap-2">
                        <Button variant="outline" size="sm" onClick={() => handleEdit(config)} className="h-8 px-2">
                          <Edit2 className="w-4 h-4" />
                        </Button>
                        <Button 
                          variant="outline" 
                          size="sm" 
                          onClick={() => handleDelete(config.config_key)}
                          className="h-8 px-2 text-destructive hover:bg-destructive hover:text-destructive-foreground border-destructive/20"
                        >
                          <Trash2 className="w-4 h-4" />
                        </Button>
                      </div>
                    )}
                  </td>
                </tr>
              );
            })
          )}
        </tbody>
      </table>
    </div>
  );

  const getTabConfigCount = (tabKey: TabKey) => {
    let keys: string[] = [];
    switch (tabKey) {
      case "database":
        keys = databaseKeys;
        break;
      case "ai":
        keys = aiKeys;
        break;
      case "image":
        keys = imageKeys;
        break;
    }
    return configs.filter(c => keys.includes(c.config_key)).length;
  };

  const getTabConfiguredCount = (tabKey: TabKey) => {
    let keys: string[] = [];
    switch (tabKey) {
      case "database":
        keys = databaseKeys;
        break;
      case "ai":
        keys = aiKeys;
        break;
      case "image":
        keys = imageKeys;
        break;
    }
    return configs.filter(c => keys.includes(c.config_key) && c.config_value).length;
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
          <Settings2 className="w-8 h-8" />
          系统管理
        </h1>
        <p className="text-muted-foreground">管理系统级别的配置参数和外部服务集成</p>
      </div>

      {/* 图谱同步卡片 */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <Network className="w-5 h-5 text-primary" />
            知识图谱同步
          </CardTitle>
          <CardDescription>将 PostgreSQL 中已有文档及 chunk 重新抽取并同步到 Neo4j。</CardDescription>
        </CardHeader>
        <CardContent className="flex items-center justify-between gap-4 flex-wrap">
          <div className="text-sm text-muted-foreground">
            适用于历史文档补录、配置变更后重建图谱、以及实体归一化策略更新后的刷新。
          </div>
          <Button onClick={handleSyncGraph} disabled={syncingGraph}>
            {syncingGraph ? <RefreshCw className="w-4 h-4 mr-2 animate-spin" /> : <RefreshCw className="w-4 h-4 mr-2" />}
            {syncingGraph ? "同步中..." : "同步图谱"}
          </Button>
        </CardContent>
      </Card>

      {/* Tab 分页配置 */}
      <Card>
        <CardHeader className="pb-0">
          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div className="relative flex-1 md:w-64">
              <Search className="w-4 h-4 absolute left-3 top-1/2 -translate-y-1/2 text-muted-foreground" />
              <Input
                type="text"
                placeholder="搜索配置项..."
                value={filter}
                onChange={(e) => setFilter(e.target.value)}
                className="pl-9 w-full"
              />
            </div>
            <Button variant="outline" size="icon" onClick={loadConfigs} disabled={loading} title="刷新">
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </Button>
          </div>
        </CardHeader>
        <CardContent className="pt-6">
          {/* Tab 按钮 */}
          <div className="flex flex-wrap gap-2 mb-6 border-b pb-4">
            {tabs.map((tab) => {
              const count = getTabConfigCount(tab.key);
              const configured = getTabConfiguredCount(tab.key);
              return (
                <button
                  key={tab.key}
                  onClick={() => {
                    setActiveTab(tab.key);
                    setFilter("");
                  }}
                  className={`flex items-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all ${
                    activeTab === tab.key
                      ? "bg-primary text-primary-foreground shadow-sm"
                      : "bg-muted/50 text-muted-foreground hover:bg-muted hover:text-foreground"
                  }`}
                >
                  {tab.icon}
                  <span>{tab.label}</span>
                  <span className={`text-xs px-1.5 py-0.5 rounded-full ${
                    activeTab === tab.key
                      ? "bg-primary-foreground/20 text-primary-foreground"
                      : "bg-muted text-muted-foreground"
                  }`}>
                    {configured}/{count}
                  </span>
                </button>
              );
            })}
          </div>

          {/* Tab 描述 */}
          <div className="mb-4">
            <p className="text-sm text-muted-foreground">
              {tabs.find(t => t.key === activeTab)?.description}
            </p>
          </div>

          {/* 配置表格 */}
          {renderConfigTable()}
        </CardContent>
      </Card>
    </div>
  );
}
