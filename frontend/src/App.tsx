import { useEffect, useState } from "react";
import { Navigate, Route, Routes, useNavigate } from "react-router-dom";

import { api } from "./api";
import type { Space, User } from "./types";
import { LoginPage } from "./pages/LoginPage";
import { Layout } from "./components/Layout";
import { DashboardPage } from "./pages/DashboardPage";
import { DocumentsPage } from "./pages/DocumentsPage";
import { GraphPage } from "./pages/GraphPage";
import { QueryPage } from "./pages/QueryPage";
import { MembersPage } from "./pages/MembersPage";
import { SettingsPage } from "./pages/SettingsPage";
import { SystemPage } from "./pages/SystemPage";
import { UsersPage } from "./pages/UsersPage";

const TOKEN_KEY = "lightrag-token";

export function App() {
  const [token, setToken] = useState<string | null>(() => localStorage.getItem(TOKEN_KEY));
  const [user, setUser] = useState<User | null>(null);
  const [spaces, setSpaces] = useState<Space[]>([]);
  const [selectedSpaceId, setSelectedSpaceId] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const navigate = useNavigate();

  useEffect(() => {
    if (!token) {
      setUser(null);
      setSpaces([]);
      setSelectedSpaceId("");
      setLoading(false);
      return;
    }

    const activeToken = token;
    let cancelled = false;
    async function load() {
      try {
        const [currentUser, fetchedSpaces] = await Promise.all([api.me(activeToken), api.listSpaces(activeToken)]);
        if (cancelled) return;
        setUser(currentUser);
        setSpaces(fetchedSpaces);
        if (!selectedSpaceId && fetchedSpaces.length > 0) {
          setSelectedSpaceId(fetchedSpaces[0].id);
        }
      } catch {
        if (!cancelled) {
          localStorage.removeItem(TOKEN_KEY);
          setToken(null);
        }
      } finally {
        if (!cancelled) setLoading(false);
      }
    }

    void load();
    return () => { cancelled = true; };
  }, [token]);

  const handleLogin = (newToken: string) => {
    localStorage.setItem(TOKEN_KEY, newToken);
    setToken(newToken);
    navigate("/");
  };

  const handleLogout = () => {
    localStorage.removeItem(TOKEN_KEY);
    setToken(null);
    setUser(null);
    setSpaces([]);
    setSelectedSpaceId("");
    navigate("/login");
  };

  const handleSpaceChange = (spaceId: string) => {
    setSelectedSpaceId(spaceId);
  };

  const handleSpaceCreated = (space: Space) => {
    setSpaces(prev => [space, ...prev]);
    setSelectedSpaceId(space.id);
  };

  const handleSpaceDeleted = () => {
    setSpaces(prev => prev.filter(s => s.id !== selectedSpaceId));
    setSelectedSpaceId("");
  };

  if (loading) {
    return (
      <div className="loading-screen">
        <div className="loading-spinner" />
        <p>加载中...</p>
      </div>
    );
  }

  if (!token || !user) {
    return <LoginPage onLogin={handleLogin} />;
  }

  const selectedSpace = spaces.find(s => s.id === selectedSpaceId) || null;
  const userRole = selectedSpace?.role || "READONLY";

  return (
    <Routes>
      <Route
        path="/"
        element={
          <Layout
            user={user}
            spaces={spaces}
            selectedSpaceId={selectedSpaceId}
            onSpaceChange={handleSpaceChange}
            onLogout={handleLogout}
          />
        }
      >
        <Route index element={<DashboardPage selectedSpace={selectedSpace} token={token} />} />
        <Route
          path="documents"
          element={<DocumentsPage selectedSpace={selectedSpace} token={token} userRole={userRole} />}
        />
        <Route
          path="query"
          element={<QueryPage selectedSpace={selectedSpace} token={token} />}
        />
        <Route
          path="graph"
          element={<GraphPage selectedSpace={selectedSpace} token={token} />}
        />
        <Route
          path="members"
          element={<MembersPage selectedSpace={selectedSpace} token={token} userRole={userRole} />}
        />
        <Route
          path="settings"
          element={
            <SettingsPage
              selectedSpace={selectedSpace}
              token={token}
              userRole={userRole}
              onSpaceCreated={handleSpaceCreated}
              onSpaceDeleted={handleSpaceDeleted}
            />
          }
        />
        <Route
          path="system"
          element={<SystemPage token={token} user={user} />}
        />
        <Route
          path="users"
          element={<UsersPage token={token} currentUser={user} />}
        />
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  );
}
