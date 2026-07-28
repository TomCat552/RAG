import { FormEvent, useState } from "react";
import { useNavigate } from "react-router-dom";
import { api } from "../api";
import type { Space } from "../types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription, CardFooter } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Button } from "../components/ui/button";
import { Settings, Plus, Trash2, Globe, Lock, Shield, User, Eye, Layers, Zap, Search, BarChart3, Info, FileText, AlertCircle } from "lucide-react";

type SettingsPageProps = {
  selectedSpace: Space | null;
  token: string;
  userRole?: string;
  onSpaceCreated: (space: Space) => void;
  onSpaceDeleted?: () => void;
};

export function SettingsPage({ selectedSpace, token, userRole, onSpaceCreated, onSpaceDeleted }: SettingsPageProps) {
  const [newSpaceName, setNewSpaceName] = useState("");
  const [isShared, setIsShared] = useState(false);
  const [creating, setCreating] = useState(false);
  const [deleting, setDeleting] = useState(false);
  const navigate = useNavigate();

  const isAdmin = userRole === "ADMIN";

  const handleCreateSpace = async (e: FormEvent) => {
    e.preventDefault();
    if (!newSpaceName.trim()) return;

    setCreating(true);
    try {
      const space = await api.createSpace(token, newSpaceName.trim(), isShared);
      onSpaceCreated(space);
      setNewSpaceName("");
      setIsShared(false);
      alert(`空间 "${space.name}" 创建成功！${space.is_shared ? " (共享空间)" : ""}`);
    } catch (err) {
      alert(err instanceof Error ? err.message : "创建失败");
    } finally {
      setCreating(false);
    }
  };

  const handleDeleteSpace = async () => {
    if (!selectedSpace) return;
    if (!confirm(`确定要删除空间 "${selectedSpace.name}" 吗？\n\n删除后将同时删除：\n- 所有文档\n- 所有向量数据\n- 所有成员关系\n\n此操作不可恢复！`)) {
      return;
    }

    setDeleting(true);
    try {
      await api.deleteSpace(token, selectedSpace.id);
      alert("空间已删除");
      if (onSpaceDeleted) {
        onSpaceDeleted();
      }
      navigate("/");
    } catch (err) {
      alert(err instanceof Error ? err.message : "删除失败");
    } finally {
      setDeleting(false);
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight">空间设置</h1>
        <p className="text-muted-foreground">管理空间配置和创建新空间</p>
      </div>

      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        <div className="space-y-6">
          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Plus className="w-5 h-5 text-primary" />
                创建新空间
              </CardTitle>
              <CardDescription>创建一个新的知识库空间，每个空间拥有独立的数据隔离。</CardDescription>
            </CardHeader>
            <CardContent>
              <form className="space-y-4" onSubmit={handleCreateSpace}>
                <div className="space-y-2">
                  <label htmlFor="spaceName" className="text-sm font-medium leading-none">
                    空间名称
                  </label>
                  <Input
                    id="spaceName"
                    type="text"
                    value={newSpaceName}
                    onChange={(e) => setNewSpaceName(e.target.value)}
                    placeholder="输入空间名称"
                  />
                </div>
                <div className="flex items-center space-x-2 border rounded-md p-4 bg-muted/30">
                  <input
                    type="checkbox"
                    id="isShared"
                    checked={isShared}
                    onChange={(e) => setIsShared(e.target.checked)}
                    className="w-4 h-4 rounded border-gray-300 text-primary focus:ring-primary"
                  />
                  <div className="space-y-1 leading-none">
                    <label htmlFor="isShared" className="text-sm font-medium cursor-pointer">
                      设为共享空间
                    </label>
                    <p className="text-xs text-muted-foreground">
                      {isShared ? "共享空间对所有系统用户可见，支持只读访问。" : "私有空间仅对您添加的成员可见。"}
                    </p>
                  </div>
                </div>
                <Button type="submit" className="w-full" disabled={creating || !newSpaceName.trim()}>
                  {creating ? "创建中..." : "创建空间"}
                </Button>
              </form>
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle className="flex items-center gap-2">
                <Layers className="w-5 h-5 text-primary" />
                系统架构
              </CardTitle>
              <CardDescription>LightRAG 处理流程</CardDescription>
            </CardHeader>
            <CardContent>
              <div className="grid grid-cols-2 gap-4">
                <div className="bg-muted/30 p-4 rounded-lg border text-center flex flex-col items-center gap-2">
                  <FileText className="w-6 h-6 text-blue-500" />
                  <div className="text-sm font-medium">文档解析</div>
                  <div className="text-xs text-muted-foreground">MinerU 解析各种格式文档</div>
                </div>
                <div className="bg-muted/30 p-4 rounded-lg border text-center flex flex-col items-center gap-2">
                  <Zap className="w-6 h-6 text-yellow-500" />
                  <div className="text-sm font-medium">向量化</div>
                  <div className="text-xs text-muted-foreground">DashScope Embedding 生成向量</div>
                </div>
                <div className="bg-muted/30 p-4 rounded-lg border text-center flex flex-col items-center gap-2">
                  <Search className="w-6 h-6 text-emerald-500" />
                  <div className="text-sm font-medium">向量检索</div>
                  <div className="text-xs text-muted-foreground">pgvector 相似度召回</div>
                </div>
                <div className="bg-muted/30 p-4 rounded-lg border text-center flex flex-col items-center gap-2">
                  <BarChart3 className="w-6 h-6 text-purple-500" />
                  <div className="text-sm font-medium">重排序</div>
                  <div className="text-xs text-muted-foreground">qwen3-rerank 精排</div>
                </div>
              </div>
            </CardContent>
          </Card>
        </div>

        <div className="space-y-6">
          {selectedSpace ? (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2">
                  <Settings className="w-5 h-5 text-primary" />
                  当前空间信息
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="space-y-4">
                  <div className="flex justify-between items-center py-2 border-b">
                    <span className="text-sm text-muted-foreground">空间名称</span>
                    <span className="font-medium">{selectedSpace.name}</span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b">
                    <span className="text-sm text-muted-foreground">空间类型</span>
                    <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-blue-50 text-blue-700 dark:bg-blue-900/20 dark:text-blue-400">
                      {selectedSpace.is_shared ? <Globe className="w-3.5 h-3.5" /> : <Lock className="w-3.5 h-3.5" />}
                      {selectedSpace.is_shared ? "共享空间" : "私有空间"}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b">
                    <span className="text-sm text-muted-foreground">空间 ID</span>
                    <span className="text-xs font-mono bg-muted/50 px-2 py-1 rounded truncate max-w-[150px] md:max-w-[200px]">
                      {selectedSpace.id}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-2 border-b">
                    <span className="text-sm text-muted-foreground">您的角色</span>
                    <span className="flex items-center gap-1.5 px-2.5 py-1 rounded-full text-xs font-medium bg-purple-50 text-purple-700 dark:bg-purple-900/20 dark:text-purple-400">
                      {userRole === "ADMIN" ? <Shield className="w-3.5 h-3.5" /> : userRole === "MEMBER" ? <User className="w-3.5 h-3.5" /> : <Eye className="w-3.5 h-3.5" />}
                      {userRole === "ADMIN" ? "管理员" : userRole === "MEMBER" ? "成员" : "只读"}
                    </span>
                  </div>
                  <div className="flex justify-between items-center py-2">
                    <span className="text-sm text-muted-foreground">创建时间</span>
                    <span className="text-sm">{new Date(selectedSpace.created_at).toLocaleDateString()}</span>
                  </div>
                </div>
              </CardContent>
              {isAdmin && (
                <CardFooter className="bg-destructive/5 border-t border-destructive/10 pt-4 flex flex-col items-start gap-3 rounded-b-lg">
                  <div className="flex items-center gap-2 text-destructive font-semibold text-sm">
                    <AlertCircle className="w-4 h-4" />
                    危险操作
                  </div>
                  <p className="text-xs text-muted-foreground">
                    删除空间将同时删除该空间下的所有文档、向量数据和成员关系。此操作不可恢复。
                  </p>
                  <Button 
                    variant="destructive" 
                    size="sm" 
                    className="w-full mt-2" 
                    onClick={handleDeleteSpace}
                    disabled={deleting}
                  >
                    {deleting ? "删除中..." : <><Trash2 className="w-4 h-4 mr-2" /> 删除此空间</>}
                  </Button>
                </CardFooter>
              )}
            </Card>
          ) : (
            <Card className="border-dashed bg-zinc-50 dark:bg-zinc-900/20">
              <CardContent className="flex flex-col items-center justify-center h-[300px] text-muted-foreground">
                <Info className="w-10 h-10 mb-4 opacity-20" />
                <p>未选择空间，无法查看详情和管理操作。</p>
              </CardContent>
            </Card>
          )}

          {selectedSpace && !isAdmin && (
            <Card>
              <CardHeader>
                <CardTitle className="flex items-center gap-2 text-base">
                  <Shield className="w-4 h-4 text-primary" />
                  权限说明
                </CardTitle>
              </CardHeader>
              <CardContent>
                <div className="bg-muted/30 p-4 rounded-lg border text-sm">
                  <p className="mb-3 font-medium">您当前的角色是：<span className="text-primary">{userRole === "MEMBER" ? "成员" : "只读"}</span></p>
                  <ul className="space-y-2">
                    {userRole === "MEMBER" && (
                      <>
                        <li className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400"><div className="w-1.5 h-1.5 rounded-full bg-current" /> 可以上传文档</li>
                        <li className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400"><div className="w-1.5 h-1.5 rounded-full bg-current" /> 可以查看文档和查询</li>
                        <li className="flex items-center gap-2 text-muted-foreground"><div className="w-1.5 h-1.5 rounded-full border border-current" /> 不能删除文档</li>
                        <li className="flex items-center gap-2 text-muted-foreground"><div className="w-1.5 h-1.5 rounded-full border border-current" /> 不能管理成员</li>
                        <li className="flex items-center gap-2 text-muted-foreground"><div className="w-1.5 h-1.5 rounded-full border border-current" /> 不能删除空间</li>
                      </>
                    )}
                    {userRole === "READONLY" && (
                      <>
                        <li className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400"><div className="w-1.5 h-1.5 rounded-full bg-current" /> 可以查看文档</li>
                        <li className="flex items-center gap-2 text-emerald-600 dark:text-emerald-400"><div className="w-1.5 h-1.5 rounded-full bg-current" /> 可以查询知识库</li>
                        <li className="flex items-center gap-2 text-muted-foreground"><div className="w-1.5 h-1.5 rounded-full border border-current" /> 不能上传文档</li>
                        <li className="flex items-center gap-2 text-muted-foreground"><div className="w-1.5 h-1.5 rounded-full border border-current" /> 不能删除文档</li>
                        <li className="flex items-center gap-2 text-muted-foreground"><div className="w-1.5 h-1.5 rounded-full border border-current" /> 不能管理成员</li>
                        <li className="flex items-center gap-2 text-muted-foreground"><div className="w-1.5 h-1.5 rounded-full border border-current" /> 不能删除空间</li>
                      </>
                    )}
                  </ul>
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      </div>
    </div>
  );
}
