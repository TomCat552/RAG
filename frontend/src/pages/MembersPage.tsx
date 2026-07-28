import { FormEvent, useEffect, useState } from "react";
import { api } from "../api";
import type { Member, Space } from "../types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Button } from "../components/ui/button";
import { Users, UserPlus, Shield, User, Eye, RefreshCw, Edit2, Trash2, Check, X, AlertCircle } from "lucide-react";

type MembersPageProps = {
  selectedSpace: Space | null;
  token: string;
  userRole?: string;
};

export function MembersPage({ selectedSpace, token, userRole }: MembersPageProps) {
  const [members, setMembers] = useState<Member[]>([]);
  const [loading, setLoading] = useState(false);
  const [username, setUsername] = useState("");
  const [role, setRole] = useState("MEMBER");
  const [adding, setAdding] = useState(false);
  const [editingMember, setEditingMember] = useState<string | null>(null);
  const [editRole, setEditRole] = useState("");
  const [removing, setRemoving] = useState<string | null>(null);

  const isAdmin = userRole === "ADMIN";

  useEffect(() => {
    if (!selectedSpace) {
      setMembers([]);
      return;
    }

    loadMembers();
  }, [selectedSpace, token]);

  const loadMembers = async () => {
    if (!selectedSpace) return;
    setLoading(true);
    try {
      const data = await api.listMembers(token, selectedSpace.id);
      setMembers(data);
    } catch {
      setMembers([]);
    } finally {
      setLoading(false);
    }
  };

  const handleAddMember = async (e: FormEvent) => {
    e.preventDefault();
    if (!selectedSpace || !username.trim()) return;

    setAdding(true);
    try {
      const newMember = await api.addMember(token, selectedSpace.id, username.trim(), role);
      setMembers(prev => {
        const filtered = prev.filter(m => m.user_id !== newMember.user_id);
        return [...filtered, newMember];
      });
      setUsername("");
    } catch (err) {
      alert(err instanceof Error ? err.message : "添加失败");
    } finally {
      setAdding(false);
    }
  };

  const handleUpdateRole = async (userId: string) => {
    if (!selectedSpace) return;

    try {
      const updated = await api.updateMemberRole(token, selectedSpace.id, userId, editRole);
      setMembers(prev => prev.map(m => m.user_id === userId ? updated : m));
      setEditingMember(null);
    } catch (err) {
      alert(err instanceof Error ? err.message : "修改失败");
    }
  };

  const handleRemoveMember = async (userId: string, username: string) => {
    if (!selectedSpace) return;
    if (!confirm(`确定要移除成员 "${username}" 吗？`)) {
      return;
    }

    setRemoving(userId);
    try {
      await api.removeMember(token, selectedSpace.id, userId);
      setMembers(prev => prev.filter(m => m.user_id !== userId));
    } catch (err) {
      alert(err instanceof Error ? err.message : "移除失败");
    } finally {
      setRemoving(null);
    }
  };

  const startEdit = (member: Member) => {
    setEditingMember(member.user_id);
    setEditRole(member.role);
  };

  const getRoleIcon = (roleName: string) => {
    switch(roleName) {
      case "ADMIN": return <Shield className="w-3.5 h-3.5" />;
      case "MEMBER": return <User className="w-3.5 h-3.5" />;
      case "READONLY": return <Eye className="w-3.5 h-3.5" />;
      default: return <User className="w-3.5 h-3.5" />;
    }
  };

  const getRoleBadgeClass = (roleName: string) => {
    switch(roleName) {
      case "ADMIN": return "bg-purple-50 text-purple-700 dark:bg-purple-900/20 dark:text-purple-400 border-purple-200 dark:border-purple-800/30";
      case "MEMBER": return "bg-blue-50 text-blue-700 dark:bg-blue-900/20 dark:text-blue-400 border-blue-200 dark:border-blue-800/30";
      case "READONLY": return "bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-400 border-zinc-200 dark:border-zinc-700";
      default: return "bg-zinc-100 text-zinc-700 dark:bg-zinc-800 dark:text-zinc-400 border-zinc-200 dark:border-zinc-700";
    }
  };

  const getRoleLabel = (roleName: string) => {
    switch(roleName) {
      case "ADMIN": return "管理员";
      case "MEMBER": return "成员";
      case "READONLY": return "只读";
      default: return roleName;
    }
  };

  if (!selectedSpace) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[400px] text-center">
        <div className="bg-primary/10 p-6 rounded-full mb-6">
          <Users className="w-12 h-12 text-primary" />
        </div>
        <h2 className="text-2xl font-bold tracking-tight mb-2">请先选择一个空间</h2>
        <p className="text-muted-foreground max-w-sm">
          选择空间后即可查看和管理该空间的成员。
        </p>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-col gap-1">
        <h1 className="text-3xl font-bold tracking-tight">成员管理</h1>
        <p className="text-muted-foreground">
          {isAdmin ? "管理当前空间的成员和权限" : "查看当前空间成员"}
        </p>
      </div>

      {isAdmin && (
        <Card className="border-primary/20 shadow-sm">
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <UserPlus className="w-5 h-5 text-primary" />
              添加成员
            </CardTitle>
            <CardDescription>向当前空间添加新成员并分配权限角色。</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="flex flex-col sm:flex-row gap-4" onSubmit={handleAddMember}>
              <div className="flex-1">
                <Input
                  type="text"
                  value={username}
                  onChange={(e) => setUsername(e.target.value)}
                  placeholder="输入已注册用户的用户名"
                  required
                />
              </div>
              <div className="sm:w-48">
                <select 
                  value={role} 
                  onChange={(e) => setRole(e.target.value)} 
                  className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                >
                  <option value="ADMIN">管理员</option>
                  <option value="MEMBER">成员</option>
                  <option value="READONLY">只读</option>
                </select>
              </div>
              <Button type="submit" disabled={adding || !username.trim()} className="sm:w-32">
                {adding ? (
                  <><RefreshCw className="w-4 h-4 mr-2 animate-spin" /> 添加中</>
                ) : (
                  <><UserPlus className="w-4 h-4 mr-2" /> 添加成员</>
                )}
              </Button>
            </form>
            <div className="mt-4 flex gap-4 text-xs text-muted-foreground bg-zinc-50 dark:bg-zinc-900/50 p-3 rounded-md border">
              <div className="flex items-center gap-1.5"><Shield className="w-3.5 h-3.5" /> 管理员：完全控制空间</div>
              <div className="flex items-center gap-1.5"><User className="w-3.5 h-3.5" /> 成员：可上传和管理文档</div>
              <div className="flex items-center gap-1.5"><Eye className="w-3.5 h-3.5" /> 只读：仅查看文档和查询</div>
            </div>
          </CardContent>
        </Card>
      )}

      {!isAdmin && (
        <div className="bg-blue-50 dark:bg-blue-900/20 border border-blue-200 dark:border-blue-800 text-blue-800 dark:text-blue-400 p-4 rounded-lg flex items-start gap-3">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <div>
            <h3 className="font-semibold text-sm">权限提示</h3>
            <p className="text-sm mt-1">仅空间管理员可以添加或管理成员，您当前只有查看权限。</p>
          </div>
        </div>
      )}

      <Card>
        <CardHeader className="pb-4 border-b">
          <div className="flex items-center justify-between">
            <div>
              <CardTitle>成员列表</CardTitle>
              <CardDescription>当前空间共有 {members.length} 名成员</CardDescription>
            </div>
            <Button variant="outline" size="icon" onClick={loadMembers} disabled={loading} title="刷新">
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </Button>
          </div>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
              <RefreshCw className="w-8 h-8 animate-spin mb-4 text-primary/50" />
              <p>加载成员数据中...</p>
            </div>
          ) : members.length === 0 ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
              <Users className="w-12 h-12 mb-4 opacity-20" />
              <p>暂无成员记录</p>
            </div>
          ) : (
            <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4 p-4">
              {members.map((member) => (
                <div key={member.user_id} className="flex flex-col p-4 border rounded-xl bg-zinc-50/50 dark:bg-zinc-900/30 hover:border-primary/30 transition-colors">
                  <div className="flex items-center justify-between mb-4">
                    <div className="flex items-center gap-3">
                      <div className="w-10 h-10 rounded-full bg-primary/10 text-primary flex items-center justify-center font-bold text-sm shrink-0 border border-primary/20">
                        {member.username[0].toUpperCase()}
                      </div>
                      <div>
                        <div className="font-medium">{member.username}</div>
                        <div className="flex items-center gap-1.5 text-xs text-muted-foreground mt-0.5">
                          <div className={`w-1.5 h-1.5 rounded-full ${member.status === "ACTIVE" ? "bg-emerald-500" : "bg-zinc-400"}`} />
                          {member.status === "ACTIVE" ? "活跃用户" : "已禁用账户"}
                        </div>
                      </div>
                    </div>
                  </div>
                  
                  <div className="flex items-center justify-between mt-auto pt-4 border-t border-zinc-200 dark:border-zinc-800">
                    {editingMember === member.user_id ? (
                      <div className="flex items-center gap-2 w-full">
                        <select
                          value={editRole}
                          onChange={(e) => setEditRole(e.target.value)}
                          className="h-8 rounded-md border border-input bg-background px-2 py-1 text-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary flex-1"
                        >
                          <option value="ADMIN">管理员</option>
                          <option value="MEMBER">成员</option>
                          <option value="READONLY">只读</option>
                        </select>
                        <Button variant="default" size="icon" className="h-8 w-8" onClick={() => handleUpdateRole(member.user_id)}>
                          <Check className="w-4 h-4" />
                        </Button>
                        <Button variant="outline" size="icon" className="h-8 w-8" onClick={() => setEditingMember(null)}>
                          <X className="w-4 h-4" />
                        </Button>
                      </div>
                    ) : (
                      <>
                        <span className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-md text-xs font-medium border ${getRoleBadgeClass(member.role)}`}>
                          {getRoleIcon(member.role)}
                          {getRoleLabel(member.role)}
                        </span>
                        
                        {isAdmin && (
                          <div className="flex gap-1.5">
                            <Button
                              variant="outline"
                              size="icon"
                              className="h-7 w-7 text-muted-foreground hover:text-primary"
                              onClick={() => startEdit(member)}
                              title="修改权限"
                            >
                              <Edit2 className="w-3.5 h-3.5" />
                            </Button>
                            <Button
                              variant="outline"
                              size="icon"
                              className="h-7 w-7 text-muted-foreground hover:text-destructive hover:bg-destructive/10 hover:border-destructive/30"
                              onClick={() => handleRemoveMember(member.user_id, member.username)}
                              disabled={removing === member.user_id}
                              title="移除成员"
                            >
                              {removing === member.user_id ? (
                                <RefreshCw className="w-3.5 h-3.5 animate-spin" />
                              ) : (
                                <Trash2 className="w-3.5 h-3.5" />
                              )}
                            </Button>
                          </div>
                        )}
                      </>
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
