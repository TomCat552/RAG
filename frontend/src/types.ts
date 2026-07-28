export type User = {
  id: string;
  username: string;
  role: string;
  status: string;
  created_at: string;
};

export type Space = {
  id: string;
  name: string;
  owner_id: string;
  is_shared: boolean;
  status: string;
  role: string;
  created_at: string;
};

export type DocumentResult = {
  id: string;
  space_id: string;
  filename: string;
  chunk_count: number;
  status: string;
  created_at: string;
  progress: {
    stage: string;
    attempt: number;
    max_attempts: number;
    message: string | null;
    last_error: string | null;
  } | null;
};

export type DocumentListResponse = {
  items: DocumentResult[];
  total: number;
  page: number;
  page_size: number;
  total_pages: number;
};

export type QueryHit = {
  document_id: string;
  filename: string;
  chunk_index: number;
  content: string;
  score: number;
};

export type DocumentPreview = {
  document_id: string;
  filename: string;
  content: string;
};

export type Member = {
  user_id: string;
  username: string;
  role: string;
  status: string;
  assigned_at: string;
};

export type SystemConfig = {
  id: string;
  config_key: string;
  config_value: string | null;
  description: string | null;
  updated_at: string | null;
};
