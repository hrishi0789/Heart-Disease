export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp: string;
}

export interface ChatResponse {
  response: string;
  intent?: string;
  confidence?: number;
  suggestions?: string[];
}
