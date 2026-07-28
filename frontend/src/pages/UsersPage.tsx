import { FormEvent, useEffect, useState } from "react";
import type { User } from "../types";
import { Card, CardContent, CardHeader, CardTitle, CardDescription } from "../components/ui/card";
import { Input } from "../components/ui/input";
import { Button } from "../components/ui/button";
import { ShieldCheck, Plus, RefreshCw, User as UserIcon, Shield, Trash2, Edit2, Check, X, KeySquare } from "lucide-react";

type UsersPageProps = {
  token: string;
  currentUser: User;
};

export function UsersPage({ token, currentUser }: UsersPageProps) {
  const [users, setUsers] = useState<User[]>([]);
  const [loading, setLoading] = useState(false);
  const [showCreateForm, setShowCreateForm] = useState(false);
  const [newUsername, setNewUsername] = useState("");
  const [newPassword, setNewPassword] = useState("");
  const [newRole, setNewRole] = useState("USER");
  const [creating, setCreating] = useState(false);
  const [editingUser, setEditingUser] = useState<string | null>(null);
  const [editRole, setEditRole] = useState("");
  const [editStatus, setEditStatus] = useState("");
  const [deleting, setDeleting] = useState<string | null>(null);
  const [syncing, setSyncing] = useState(false);
  const [showPasswordForm, setShowPasswordForm] = useState<string | null>(null);
  const [newPasswordValue, setNewPasswordValue] = useState("");
  const [updatingPassword, setUpdatingPassword] = useState(false);

  const isSuperAdmin = currentUser.role === "SUPER_ADMIN";

  useEffect(() => {
    loadUsers();
  }, [token]);

  const loadUsers = async () => {
    setLoading(true);
    try {
      const response = await fetch("http://127.0.0.1:8001/api/v1/users", {
        headers: { Authorization: `Bearer ${token}` },
      });
      if (response.ok) {
        const data = await response.json();
        setUsers(data);
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "加载失败");
    } finally {
      setLoading(false);
    }
  };

  const handleCreateUser = async (e: FormEvent) => {
    e.preventDefault();
    if (!newUsername || !newPassword) return;

    setCreating(true);
    try {
      const response = await fetch("http://127.0.0.1:8001/api/v1/users", {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          username: newUsername,
          password: newPassword,
          role: newRole,
        }),
      });
      
      if (response.ok) {
        setShowCreateForm(false);
        setNewUsername("");
        setNewPassword("");
        setNewRole("USER");
        await loadUsers();
      } else {
        const error = await response.json();
        alert(error.detail || "创建失败");
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "创建失败");
    } finally {
      setCreating(false);
    }
  };

  const handleUpdateUser = async (userId: string) => {
    try {
      const response = await fetch(`http://127.0.0.1:8001/api/v1/users/${userId}`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          role: editRole || undefined,
          status: editStatus || undefined,
        }),
      });
      
      if (response.ok) {
        setEditingUser(null);
        await loadUsers();
      } else {
        const error = await response.json();
        alert(error.detail || "更新失败");
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "更新失败");
    }
  };

  const handleUpdatePassword = async (userId: string) => {
    if (!newPasswordValue || newPasswordValue.length < 8) {
      alert("密码长度至少8个字符");
      return;
    }

    setUpdatingPassword(true);
    try {
      const response = await fetch(`http://127.0.0.1:8001/api/v1/users/${userId}/password`, {
        method: "PUT",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({ new_password: newPasswordValue }),
      });
      
      if (response.ok) {
        setShowPasswordForm(null);
        setNewPasswordValue("");
        alert("密码修改成功");
      } else {
        const error = await response.json();
        alert(error.detail || "修改失败");
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "修改失败");
    } finally {
      setUpdatingPassword(false);
    }
  };

  const handleDeleteUser = async (userId: string, username: string) => {
    const confirmMessage = `确定要删除用户 "${username}" 吗？\n\n注意：该用户拥有的所有空间将被归档删除！`;
    if (!confirm(confirmMessage)) return;

    setDeleting(userId);
    try {
      const response = await fetch(`http://127.0.0.1:8001/api/v1/users/${userId}`, {
        method: "DELETE",
        headers: { Authorization: `Bearer ${token}` },
      });
      
      if (response.ok) {
        const result = await response.json();
        if (result.spaces_count > 0) {
          alert(`已删除用户 "${result.deleted_user}"\n\n同时归档了 ${result.spaces_count} 个空间：\n${result.deleted_spaces.join('\n')}`);
        } else {
          alert(`已删除用户 "${result.deleted_user}"`);
        }
        await loadUsers();
      } else {
        const error = await response.json();
        alert(error.detail || "删除失败");
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "删除失败");
    } finally {
      setDeleting(null);
    }
  };

  const handleSyncSharedSpaces = async () => {
    setSyncing(true);
    try {
      const response = await fetch("http://127.0.0.1:8001/api/v1/users/sync-shared-spaces", {
        method: "POST",
        headers: { Authorization: `Bearer ${token}` },
      });
      
      if (response.ok) {
        const result = await response.json();
        alert(`同步完成：${result.users_count} 个用户，${result.shared_spaces_count} 个共享空间，新增 ${result.members_added} 个成员`);
      } else {
        const error = await response.json();
        alert(error.detail || "同步失败");
      }
    } catch (err) {
      alert(err instanceof Error ? err.message : "同步失败");
    } finally {
      setSyncing(false);
    }
  };

  const startEdit = (user: User) => {
    setEditingUser(user.id);
    setEditRole(user.role);
    setEditStatus(user.status);
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4">
        <div className="flex flex-col gap-1">
          <h1 className="text-3xl font-bold tracking-tight flex items-center gap-2">
            <ShieldCheck className="w-8 h-8" />
            {isSuperAdmin ? "用户管理" : "我的账户"}
          </h1>
          <p className="text-muted-foreground">
            {isSuperAdmin ? "管理系统用户和全局权限" : "管理您的账户信息"}
          </p>
        </div>
        
        {isSuperAdmin && (
          <div className="flex flex-wrap items-center gap-2">
            <Button 
              variant={showCreateForm ? "outline" : "default"} 
              onClick={() => setShowCreateForm(!showCreateForm)}
              className="flex items-center gap-2"
            >
              {showCreateForm ? (
                <>取消</>
              ) : (
                <><Plus className="w-4 h-4" /> 创建用户</>
              )}
            </Button>
            <Button 
              variant="outline" 
              onClick={handleSyncSharedSpaces} 
              disabled={syncing}
              className="flex items-center gap-2"
            >
              <RefreshCw className={`w-4 h-4 ${syncing ? 'animate-spin' : ''}`} /> 
              同步共享空间
            </Button>
            <Button 
              variant="outline" 
              size="icon"
              onClick={loadUsers} 
              disabled={loading}
              title="刷新列表"
            >
              <RefreshCw className={`w-4 h-4 ${loading ? 'animate-spin' : ''}`} />
            </Button>
          </div>
        )}
      </div>

      {showCreateForm && isSuperAdmin && (
        <Card className="border-primary/20 shadow-md">
          <CardHeader>
            <CardTitle>创建新用户</CardTitle>
            <CardDescription>创建系统用户，新用户将自动添加到所有共享空间中。</CardDescription>
          </CardHeader>
          <CardContent>
            <form className="space-y-4" onSubmit={handleCreateUser}>
              <div className="grid gap-4 md:grid-cols-3">
                <div className="space-y-2">
                  <label className="text-sm font-medium">用户名</label>
                  <Input
                    type="text"
                    value={newUsername}
                    onChange={(e) => setNewUsername(e.target.value)}
                    placeholder="输入用户名（至少3个字符）"
                    minLength={3}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">初始密码</label>
                  <Input
                    type="password"
                    value={newPassword}
                    onChange={(e) => setNewPassword(e.target.value)}
                    placeholder="输入密码（至少8个字符）"
                    minLength={8}
                    required
                  />
                </div>
                <div className="space-y-2">
                  <label className="text-sm font-medium">角色权限</label>
                  <select 
                    value={newRole} 
                    onChange={(e) => setNewRole(e.target.value)} 
                    className="flex h-10 w-full rounded-md border border-input bg-background px-3 py-2 text-sm ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2"
                  >
                    <option value="USER">普通用户</option>
                    <option value="SUPER_ADMIN">超级管理员</option>
                  </select>
                </div>
              </div>
              <Button type="submit" disabled={creating || !newUsername || newPassword.length < 8} className="w-full md:w-auto">
                {creating ? "创建中..." : "确认创建用户"}
              </Button>
            </form>
          </CardContent>
        </Card>
      )}

      <Card>
        <CardHeader className="pb-4 border-b">
          <CardTitle className="text-lg">
            {isSuperAdmin ? `用户列表 (${users.length})` : "账户详情"}
          </CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          {loading ? (
            <div className="flex flex-col items-center justify-center py-12 text-muted-foreground">
              <RefreshCw className="w-8 h-8 animate-spin mb-4 text-primary/50" />
              <p>加载用户数据中...</p>
            </div>
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left">
                <thead className="text-xs text-muted-foreground uppercase bg-muted/50">
                  <tr>
                    <th className="px-6 py-4 font-medium">用户信息</th>
                    <th className="px-6 py-4 font-medium">全局角色</th>
                    <th className="px-6 py-4 font-medium">账户状态</th>
                    <th className="px-6 py-4 font-medium">创建时间</th>
                    <th className="px-6 py-4 font-medium text-right">操作</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-border">
                  {users.map((user) => (
                    <tr key={user.id} className="hover:bg-muted/50 transition-colors">
                      <td className="px-6 py-4">
                        <div className="flex items-center gap-3">
                          <div className="w-8 h-8 rounded-full bg-primary/10 text-primary flex items-center justify-center font-bold text-xs shrink-0">
                            {user.username[0].toUpperCase()}
                          </div>
                          <div className="flex items-center gap-2">
                            <span className="font-medium">{user.username}</span>
                            {user.id === currentUser.id && (
                              <span className="px-1.5 py-0.5 rounded text-[10px] font-medium bg-muted text-muted-foreground border">
                                当前
                              </span>
                            )}
                          </div>
                        </div>
                      </td>
                      <td className="px-6 py-4">
                        {editingUser === user.id && isSuperAdmin ? (
                          <select
                            value={editRole}
                            onChange={(e) => setEditRole(e.target.value)}
                            className="h-8 rounded-md border border-input bg-background px-2 py-1 text-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                          >
                            <option value="USER">普通用户</option>
                            <option value="SUPER_ADMIN">超级管理员</option>
                          </select>
                        ) : (
                          <span className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium ${
                            user.role === "SUPER_ADMIN" 
                              ? "bg-purple-50 text-purple-700 dark:bg-purple-900/20 dark:text-purple-400 border border-purple-200 dark:border-purple-800/30" 
                              : "bg-blue-50 text-blue-700 dark:bg-blue-900/20 dark:text-blue-400 border border-blue-200 dark:border-blue-800/30"
                          }`}>
                            {user.role === "SUPER_ADMIN" ? <Shield className="w-3 h-3" /> : <UserIcon className="w-3 h-3" />}
                            {user.role === "SUPER_ADMIN" ? "超级管理员" : "普通用户"}
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-4">
                        {editingUser === user.id && isSuperAdmin ? (
                          <select
                            value={editStatus}
                            onChange={(e) => setEditStatus(e.target.value)}
                            className="h-8 rounded-md border border-input bg-background px-2 py-1 text-xs focus-visible:outline-none focus-visible:ring-1 focus-visible:ring-primary"
                          >
                            <option value="ACTIVE">活跃</option>
                            <option value="DISABLED">禁用</option>
                          </select>
                        ) : (
                          <span className={`inline-flex items-center gap-1.5 px-2 py-1 rounded-full text-xs font-medium ${
                            user.status === "ACTIVE"
                              ? "bg-emerald-50 text-emerald-700 dark:bg-emerald-900/20 dark:text-emerald-400"
                              : "bg-zinc-100 text-zinc-600 dark:bg-zinc-800 dark:text-zinc-400"
                          }`}>
                            <div className={`w-1.5 h-1.5 rounded-full ${user.status === "ACTIVE" ? "bg-emerald-500" : "bg-zinc-400"}`} />
                            {user.status === "ACTIVE" ? "活跃" : "禁用"}
                          </span>
                        )}
                      </td>
                      <td className="px-6 py-4 text-muted-foreground text-xs">
                        {new Date(user.created_at).toLocaleString()}
                      </td>
                      <td className="px-6 py-4 text-right">
                        {editingUser === user.id ? (
                          <div className="flex items-center justify-end gap-2">
                            <Button variant="default" size="sm" onClick={() => handleUpdateUser(user.id)} className="h-8 px-2">
                              <Check className="w-4 h-4 mr-1" /> 保存
                            </Button>
                            <Button variant="outline" size="sm" onClick={() => setEditingUser(null)} className="h-8 px-2">
                              <X className="w-4 h-4 mr-1" /> 取消
                            </Button>
                          </div>
                        ) : showPasswordForm === user.id ? (
                          <div className="flex items-center justify-end gap-2 max-w-sm ml-auto">
                            <Input
                              type="password"
                              value={newPasswordValue}
                              onChange={(e) => setNewPasswordValue(e.target.value)}
                              placeholder="新密码"
                              className="h-8 text-xs"
                              minLength={8}
                            />
                            <Button 
                              variant="default" 
                              size="sm" 
                              onClick={() => handleUpdatePassword(user.id)}
                              disabled={updatingPassword || newPasswordValue.length < 8}
                              className="h-8 px-2 shrink-0"
                            >
                              {updatingPassword ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Check className="w-4 h-4" />}
                            </Button>
                            <Button variant="outline" size="sm" onClick={() => {setShowPasswordForm(null); setNewPasswordValue("");}} className="h-8 px-2 shrink-0">
                              <X className="w-4 h-4" />
                            </Button>
                          </div>
                        ) : (
                          <div className="flex items-center justify-end gap-2">
                            {user.id === currentUser.id && (
                              <Button 
                                variant="outline" 
                                size="sm" 
                                onClick={() => {setShowPasswordForm(user.id); setNewPasswordValue("");}}
                                className="h-8 px-2"
                                title="修改密码"
                              >
                                <KeySquare className="w-4 h-4 mr-1" /> 密码
                              </Button>
                            )}
                            {isSuperAdmin && user.id !== currentUser.id && (
                              <>
                                <Button variant="outline" size="sm" onClick={() => startEdit(user)} className="h-8 px-2">
                                  <Edit2 className="w-4 h-4" />
                                </Button>
                                <Button
                                  variant="outline"
                                  size="sm"
                                  onClick={() => handleDeleteUser(user.id, user.username)}
                                  disabled={deleting === user.id}
                                  className="h-8 px-2 text-destructive hover:bg-destructive hover:text-destructive-foreground border-destructive/20"
                                >
                                  {deleting === user.id ? <RefreshCw className="w-4 h-4 animate-spin" /> : <Trash2 className="w-4 h-4" />}
                                </Button>
                              </>
                            )}
                          </div>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </CardContent>
      </Card>
    </div>
  );
}
