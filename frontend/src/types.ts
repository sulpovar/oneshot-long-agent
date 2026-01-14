export interface Message {
  id: number;
  role: string;
  content: string;
  created_at: string;
  is_compacted: boolean;
}

export interface Artifact {
  id: number;
  title: string;
  content: string;
  artifact_type: string;
  language?: string;
  created_at: string;
  is_current: boolean;
}

export interface Conversation {
  id: number;
  title: string;
  created_at: string;
  updated_at: string;
  compacted_at?: string;
  messages?: Message[];
  artifacts?: Artifact[];
}

export interface ChatResponse {
  message: Message;
  artifact?: Artifact;
  compaction_occurred: boolean;
}
