import { useEffect, useState } from "react";
import { api } from "../api";
import type { SystemConfig, User } from "../types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Button } from "../components/ui/button";
import { Settings2, Search, RefreshCw, Edit2, Check, X, Trash2, Image as ImageIcon, Lock, CheckCircle2, AlertCircle } from "lucide-react";

type SystemPageProps = {
  token: string;
  user: User;
};

export function SystemPage({ token, user }: SystemPageProps) {
  const [configs, setConfigs] = useState<SystemConfig[]>([]);
  const [loading, setLoading] = useState(false);
  const [editingKey, setEditingKey] = useState<string | null>(null);
  const [editValue, setEditValue] = useState("");
  const [editDescription, setEditDescription] = useState("");
  const [saving, setSaving] = useState(false);
  const [filter, setFilter] = useState("");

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

  const lskyApiUrl = configs.find(c => c.config_key === 'LSKY_API_URL')?.config_value;
  const lskyToken = configs.find(c => c.config_key === 'LSKY_API_TOKEN')?.config_value;

  const filteredConfigs = configs.filter(
    (config) =>
      config.config_key.toLowerCase().includes(filter.toLowerCase()) ||
      config.description?.toLowerCase().includes(filter.toLowerCase())
  );

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
          <Settings2 className="w-8 h-8" />
          系统管理
        </h1>
        <p className="text-muted-foreground">管理系统级别的配置参数和外部服务集成</p>
      </div>

      <Card className={lskyApiUrl && lskyToken ? "border-emerald-200 dark:border-emerald-800/30 bg-emerald-50/30 dark:bg-emerald-900/10" : ""}>
        <CardHeader>
          <CardTitle className="flex items-center gap-2 text-lg">
            <ImageIcon className="w-5 h-5 text-primary" />
            Lsky Pro 图床配置
          </CardTitle>
          <CardDescription>
            配置 Lsky Pro 图床后，系统在解析文档时会自动将提取的图片上传到图床并替换为在线链接。
          </CardDescription>
        </CardHeader>
        <CardContent>
          <div className="grid gap-4 md:grid-cols-2">
            <div className="flex flex-col gap-1.5 p-4 rounded-lg bg-muted/30 border">
              <span className="text-sm font-medium text-muted-foreground">API 地址</span>
              <div className="flex items-center justify-between">
                <span className={`text-sm ${lskyApiUrl ? "font-medium" : "text-muted-foreground italic"}`}>
                  {lskyApiUrl || "未配置"}
                </span>
                {lskyApiUrl && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
              </div>
            </div>
            <div className="flex flex-col gap-1.5 p-4 rounded-lg bg-muted/30 border">
              <span className="text-sm font-medium text-muted-foreground">API Token</span>
              <div className="flex items-center justify-between">
                <span className={`text-sm ${lskyToken ? "font-medium text-emerald-600 dark:text-emerald-400" : "text-muted-foreground italic"}`}>
                  {lskyToken ? "已配置" : "未配置"}
                </span>
                {lskyToken && <CheckCircle2 className="w-4 h-4 text-emerald-500" />}
              </div>
            </div>
          </div>
          
          {(!lskyApiUrl || !lskyToken) && (
            <div className="mt-4 flex items-start gap-2 text-sm text-amber-600 dark:text-amber-400 bg-amber-50 dark:bg-amber-900/20 p-3 rounded-md border border-amber-200 dark:border-amber-800/30">
              <AlertCircle className="w-4 h-4 shrink-0 mt-0.5" />
              <p>请在下方配置列表中搜索 "LSKY" 并编辑填写对应的值，以启用图床功能。</p>
            </div>
          )}
        </CardContent>
      </Card>

      <Card>
        <CardHeader className="pb-4">
          <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
            <div>
              <CardTitle>系统配置列表</CardTitle>
              <CardDescription>管理全局环境变量和系统参数</CardDescription>
            </div>
            <div className="flex items-center gap-3 w-full md:w-auto">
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
          </div>
        </CardHeader>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left">
              <thead className="text-xs text-muted-foreground uppercase bg-muted/50">
                <tr>
                  <th className="px-6 py-4 font-medium">配置项 (Key)</th>
                  <th className="px-6 py-4 font-medium">值 (Value)</th>
                  <th className="px-6 py-4 font-medium">描述</th>
                  <th className="px-6 py-4 font-medium">更新时间</th>
                  <th className="px-6 py-4 font-medium text-right">操作</th>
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
                      没有找到匹配的配置项
                    </td>
                  </tr>
                ) : (
                  filteredConfigs.map((config) => {
                    const isEditing = editingKey === config.config_key;
                    const isSecret = config.config_key.toLowerCase().includes("password") || 
                                     config.config_key.toLowerCase().includes("token");
                    const isLsky = config.config_key.startsWith('LSKY');
                    
                    return (
                      <tr 
                        key={config.id} 
                        className={`hover:bg-muted/50 transition-colors ${isLsky ? 'bg-blue-50/30 dark:bg-blue-900/10' : ''}`}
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
                        <td className="px-6 py-4 text-right">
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
        </CardContent>
      </Card>
    </div>
  );
}
