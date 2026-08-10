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
  graph_status: string | null;
  graph_error: string | null;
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

export type GraphJob = {
  document_id: string;
  space_id: string;
  status: string;
  model: string | null;
  chunk_count: number;
  entity_count: number;
  relation_count: number;
  aliases_merged: number;
  error_message: string | null;
  updated_at: string;
};

export type GraphNode = {
  id: string;
  label: string;
  node_type: string;
  degree: number;
  description: string | null;
  document_count: number;
  aliases: string[];
};

export type GraphEdge = {
  source: string;
  target: string;
  relation_type: string;
  description: string | null;
  weight: number;
};

export type GraphOverview = {
  space_id: string;
  entity_count: number;
  relation_count: number;
  chunk_count: number;
  document_count: number;
  jobs: GraphJob[];
  top_entities: GraphNode[];
  edges: GraphEdge[];
};

export type GraphEntityDetail = {
  entity: GraphNode;
  neighbors: GraphNode[];
  relations: GraphEdge[];
  documents: {
    document_id: string;
    filename: string;
    chunk_index: number;
    content: string;
  }[];
};
