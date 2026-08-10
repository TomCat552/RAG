import type { DocumentListResponse, DocumentPreview, DocumentResult, GraphEntityDetail, GraphJob, GraphOverview, Member, QueryHit, Space, SystemConfig, User } from "./types";

const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined) ?? "/api/v1";

type RequestOptions = {
  method?: string;
  token?: string | null;
  body?: BodyInit | null;
  headers?: Record<string, string>;
};

async function request<T>(path: string, options: RequestOptions = {}): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, {
    method: options.method ?? "GET",
    headers: {
      ...(options.body instanceof FormData ? {} : { "Content-Type": "application/json" }),
      ...(options.token ? { Authorization: `Bearer ${options.token}` } : {}),
      ...(options.headers ?? {}),
    },
    body: options.body ?? null,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Request failed: ${response.status}`);
  }

  // Handle 204 No Content responses
  if (response.status === 204) {
    return null as T;
  }

  return (await response.json()) as T;
}

export const api = {
  register(username: string, password: string) {
    return request<User>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },
  login(username: string, password: string) {
    return request<{ access_token: string; token_type: string }>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ username, password }),
    });
  },
  me(token: string) {
    return request<User>("/auth/me", { token });
  },
  listSpaces(token: string) {
    return request<Space[]>("/spaces", { token });
  },
  listSharedSpaces(token: string) {
    return request<Space[]>("/spaces/shared", { token });
  },
  createSpace(token: string, name: string, isShared: boolean = false) {
    return request<Space>("/spaces", {
      method: "POST",
      token,
      body: JSON.stringify({ name, is_shared: isShared }),
    });
  },
  uploadDocument(token: string, spaceId: string, file: File) {
    const formData = new FormData();
    formData.append("file", file);
    return request<DocumentResult>(`/spaces/${spaceId}/documents`, {
      method: "POST",
      token,
      body: formData,
    });
  },
  batchUploadDocuments(token: string, spaceId: string, files: File[]) {
    const formData = new FormData();
    files.forEach(file => {
      formData.append("files", file);
    });
    return request<{ success_count: number; failed_count: number; failed_files: string[]; results: DocumentResult[] }>(
      `/spaces/${spaceId}/documents/batch-upload`,
      {
        method: "POST",
        token,
        body: formData,
      }
    );
  },
  getDocumentStats(token: string, spaceId: string) {
    return request<{
      total: number;
      completed: number;
      processing: number;
      failed: number;
      total_chunks: number;
    }>(`/spaces/${spaceId}/documents/stats`, { token });
  },
  listDocuments(token: string, spaceId: string, page: number = 1, pageSize: number = 20, keyword?: string) {
    const params = new URLSearchParams({
      page: String(page),
      page_size: String(pageSize),
    });
    if (keyword) params.append("keyword", keyword);
    return request<DocumentListResponse>(`/spaces/${spaceId}/documents?${params}`, { token });
  },
  getDocumentPreview(token: string, spaceId: string, documentId: string) {
    return request<DocumentPreview>(`/spaces/${spaceId}/documents/${documentId}/preview`, { token });
  },
  querySpace(token: string, spaceId: string, question: string, topK: number) {
    return request<{ hits: QueryHit[] }>(`/spaces/${spaceId}/query`, {
      method: "POST",
      token,
      body: JSON.stringify({ question, top_k: topK }),
    });
  },
  listMembers(token: string, spaceId: string) {
    return request<Member[]>(`/spaces/${spaceId}/members`, { token });
  },
  addMember(token: string, spaceId: string, username: string, role: string) {
    return request<Member>(`/spaces/${spaceId}/members`, {
      method: "POST",
      token,
      body: JSON.stringify({ username, role }),
    });
  },
  updateMemberRole(token: string, spaceId: string, userId: string, role: string) {
    return request<Member>(`/spaces/${spaceId}/members/${userId}`, {
      method: "PUT",
      token,
      body: JSON.stringify({ role }),
    });
  },
  removeMember(token: string, spaceId: string, userId: string) {
    return request<void>(`/spaces/${spaceId}/members/${userId}`, {
      method: "DELETE",
      token,
    });
  },
  deleteSpace(token: string, spaceId: string) {
    return request<void>(`/spaces/${spaceId}`, {
      method: "DELETE",
      token,
    });
  },
  deleteDocument(token: string, spaceId: string, documentId: string) {
    return request<void>(`/spaces/${spaceId}/documents/${documentId}`, {
      method: "DELETE",
      token,
    });
  },
  batchDeleteDocuments(token: string, spaceId: string, documentIds: string[]) {
    return request<{ deleted_count: number; failed_count: number; failed_ids: string[] }>(
      `/spaces/${spaceId}/documents/batch-delete`,
      {
        method: "POST",
        token,
        body: JSON.stringify({ document_ids: documentIds }),
      }
    );
  },
  listConfigs(token: string) {
    return request<SystemConfig[]>("/system/configs", { token });
  },
  updateConfig(token: string, configKey: string, configValue: string, description?: string) {
    return request<SystemConfig>(`/system/configs/${configKey}`, {
      method: "PUT",
      token,
      body: JSON.stringify({ config_value: configValue, description }),
    });
  },
  deleteConfig(token: string, configKey: string) {
    return request<void>(`/system/configs/${configKey}`, {
      method: "DELETE",
      token,
    });
  },
  syncGraph(token: string) {
    return request<{
      synced_users: number;
      synced_spaces: number;
      synced_memberships: number;
      synced_documents: number;
      synced_chunks: number;
      synced_entities: number;
      synced_relations: number;
    }>("/graph/sync", {
      method: "POST",
      token,
    });
  },
  getSpaceGraph(token: string, spaceId: string, limit: number = 20) {
    return request<GraphOverview>(`/graph/spaces/${spaceId}?limit=${limit}`, { token });
  },
  listGraphJobs(token: string, spaceId: string) {
    return request<GraphJob[]>(`/graph/spaces/${spaceId}/jobs`, { token });
  },
  getEntityGraphDetail(token: string, spaceId: string, entityId: string, limit: number = 20) {
    return request<GraphEntityDetail>(`/graph/spaces/${spaceId}/entities/${entityId}?limit=${limit}`, { token });
  },
  normalizeSpaceGraph(token: string, spaceId: string) {
    return request<{ merged_groups: number; affected_entities: number }>(`/graph/spaces/${spaceId}/normalize`, {
      method: "POST",
      token,
    });
  },
  resyncDocumentGraph(token: string, spaceId: string, documentId: string) {
    return request<{ document_id: string; filename: string; success: boolean; chunk_count: number; entity_count: number; relation_count: number; error_message: string | null }>(
      `/graph/spaces/${spaceId}/documents/${documentId}/resync`,
      {
        method: "POST",
        token,
      }
    );
  },
};
