import { NavLink, Outlet } from "react-router-dom";
import type { Space, User } from "../types";
import { LayoutDashboard, FileText, Search, Users, Settings, LogOut, Brain, Settings2, ShieldCheck, Globe, Network } from "lucide-react";

type LayoutProps = {
  user: User;
  spaces: Space[];
  selectedSpaceId: string;
  onSpaceChange: (spaceId: string) => void;
  onLogout: () => void;
};

const baseNavItems = [
  { path: "/", label: "仪表盘", icon: LayoutDashboard, color: "text-blue-600 dark:text-blue-400", bgColor: "bg-blue-50 dark:bg-blue-900/20" },
  { path: "/documents", label: "文档管理", icon: FileText, color: "text-emerald-600 dark:text-emerald-400", bgColor: "bg-emerald-50 dark:bg-emerald-900/20" },
  { path: "/query", label: "知识查询", icon: Search, color: "text-purple-600 dark:text-purple-400", bgColor: "bg-purple-50 dark:bg-purple-900/20" },
  { path: "/graph", label: "知识图谱", icon: Network, color: "text-cyan-600 dark:text-cyan-400", bgColor: "bg-cyan-50 dark:bg-cyan-900/20" },
  { path: "/members", label: "成员管理", icon: Users, color: "text-amber-600 dark:text-amber-400", bgColor: "bg-amber-50 dark:bg-amber-900/20" },
  { path: "/settings", label: "空间设置", icon: Settings, color: "text-slate-600 dark:text-slate-400", bgColor: "bg-slate-50 dark:bg-slate-900/20" },
];

const adminNavItem = { path: "/system", label: "系统管理", icon: Settings2, color: "text-rose-600 dark:text-rose-400", bgColor: "bg-rose-50 dark:bg-rose-900/20" };
const usersNavItem = { path: "/users", label: "用户管理", icon: ShieldCheck, color: "text-indigo-600 dark:text-indigo-400", bgColor: "bg-indigo-50 dark:bg-indigo-900/20" };

export function Layout({ user, spaces, selectedSpaceId, onSpaceChange, onLogout }: LayoutProps) {
  const privateSpaces = spaces.filter(s => !s.is_shared);
  const sharedSpaces = spaces.filter(s => s.is_shared);
  const navItems = user.role === "SUPER_ADMIN" 
    ? [...baseNavItems, adminNavItem, usersNavItem] 
    : baseNavItems;

  return (
    <div className="flex h-screen bg-zinc-50 dark:bg-zinc-950 overflow-hidden">
      <aside className="w-64 bg-white dark:bg-zinc-900 border-r flex flex-col shrink-0">
        <div className="p-4 border-b flex items-center gap-2">
          <div className="bg-primary/10 p-2 rounded-lg">
            <Brain className="w-6 h-6 text-primary" />
          </div>
          <div>
            <h1 className="font-bold text-lg leading-tight tracking-tight">LightRAG</h1>
            <p className="text-xs text-muted-foreground">多租户知识库管理</p>
          </div>
        </div>

        <div className="p-4 border-b space-y-2">
          <label className="text-xs font-semibold text-muted-foreground uppercase tracking-wider">
            当前空间
          </label>
          <div className="relative">
            <select
              className="w-full h-10 px-3 bg-muted/50 border border-transparent rounded-md text-sm focus:border-primary focus:ring-1 focus:ring-primary appearance-none cursor-pointer"
              value={selectedSpaceId}
              onChange={(e) => onSpaceChange(e.target.value)}
            >
              {spaces.length === 0 && <option value="">暂无空间</option>}
              
              {privateSpaces.length > 0 && (
                <optgroup label="私有空间">
                  {privateSpaces.map((space) => (
                    <option key={space.id} value={space.id}>
                      {space.name}
                    </option>
                  ))}
                </optgroup>
              )}
              
              {sharedSpaces.length > 0 && (
                <optgroup label="共享空间">
                  {sharedSpaces.map((space) => (
                    <option key={space.id} value={space.id}>
                      🌐 {space.name}
                    </option>
                  ))}
                </optgroup>
              )}
            </select>
          </div>
          {selectedSpaceId && spaces.find(s => s.id === selectedSpaceId)?.is_shared && (
            <div className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 text-xs font-medium w-full justify-center">
              <Globe className="w-3.5 h-3.5" />
              共享空间 - 只读
            </div>
          )}
        </div>

        <nav className="flex-1 overflow-y-auto p-3 space-y-1">
          {navItems.map((item) => {
            const Icon = item.icon;
            return (
              <NavLink
                key={item.path}
                to={item.path}
                end={item.path === "/"}
                className={({ isActive }) =>
                  `flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-all ${
                    isActive
                      ? `${item.bgColor} ${item.color} shadow-sm`
                      : "text-muted-foreground hover:bg-muted/50 hover:text-foreground"
                  }`
                }
              >
                {({ isActive }) => (
                  <>
                    <div className={`p-1 rounded-md ${isActive ? item.bgColor : ''}`}>
                      <Icon className="w-4 h-4 shrink-0" />
                    </div>
                    {item.label}
                  </>
                )}
              </NavLink>
            );
          })}
        </nav>

        <div className="p-4 border-t flex items-center justify-between">
          <div className="flex items-center gap-3 min-w-0">
            <div className="w-9 h-9 rounded-full bg-primary/10 text-primary flex items-center justify-center font-semibold shrink-0">
              {user.username[0].toUpperCase()}
            </div>
            <div className="flex flex-col min-w-0">
              <span className="text-sm font-medium truncate">{user.username}</span>
              <span className="text-xs text-muted-foreground truncate">
                {user.role === "SUPER_ADMIN" ? "超级管理员" : user.role}
              </span>
            </div>
          </div>
          <button
            className="p-2 rounded-md text-muted-foreground hover:bg-muted hover:text-foreground transition-colors shrink-0"
            onClick={onLogout}
            title="退出登录"
          >
            <LogOut className="w-5 h-5" />
          </button>
        </div>
      </aside>

      <main className="flex-1 flex flex-col min-w-0 bg-background dark:bg-zinc-950 overflow-y-auto">
        <div className="flex-1 max-w-[1200px] w-full mx-auto p-6">
          <Outlet />
        </div>
      </main>
    </div>
  );
}
